"""Generate, test and publish a change from a local model."""
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path, PurePosixPath

CONFIG = Path(os.getenv("XDG_CONFIG_HOME", Path.home()/".config"))/"standby-ai"/"coding.json"
GIT = ["git", "-c", "core.hooksPath=/dev/null", "-c", "credential.helper=",
       "-c", "credential.https://github.com.helper=!gh auth git-credential"]
ENV = dict(os.environ, GIT_TERMINAL_PROMPT="0", GH_PROMPT_DISABLED="1", GH_HOST="github.com")

def profiles():
    if not CONFIG.exists():
        return {}
    data = json.loads(CONFIG.read_text())
    for repo, profile in data.items():
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo) or any(x in (".","..") for x in repo.split("/")):
            raise ValueError("Expected owner/repository in coding.json")
        if not isinstance(profile.get("test"),str) or not profile["test"].strip():
            raise ValueError(f"Missing test command for {repo}")
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9./:@_-]*", profile.get("image","")):
            raise ValueError(f"Missing local test image for {repo}")
    return data

def command(args, cwd=None, timeout=180):
    proc = subprocess.run(args,cwd=cwd,env=ENV,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=timeout)
    output = proc.stdout.decode(errors="replace")
    if proc.returncode:
        raise RuntimeError(output[-1800:] or f"{args[0]} failed ({proc.returncode})")
    return output

def safe_path(name):
    path = PurePosixPath(name)
    if not name or path.is_absolute() or path.as_posix()!=name or any(
        p.startswith(".") or p==".." or not re.fullmatch(r"[\w +@()-][\w .+@()-]*",p) for p in path.parts
    ):
        raise ValueError(f"Unsupported source path: {name}")
    return name

def source_file(tree, name):
    path = tree/safe_path(name)
    if path.resolve()!=path or (path.exists() and not path.is_file()):
        raise ValueError("Only ordinary source files can be edited")
    return path

def generate(tree, prompt, model, infer, targets):
    tracked = command(GIT+["ls-files","-z"],tree).split("\0")
    if not targets:
        available = []
        for name in filter(None,tracked):
            try:
                path=source_file(tree,name)
                if path.is_file() and path.stat().st_size<=12000:
                    available.append(name)
            except ValueError:
                continue
        words=set(re.findall(r"[a-z0-9]+",prompt.lower()))
        available.sort(key=lambda n:(-len(words.intersection(re.findall(r"[a-z0-9]+",n.lower()))),n))
        plan=infer(model,'Select up to four relevant source paths. Return {"paths":["path"]}. You may select a new path if the task needs a new file.',json.dumps({"task":prompt,"files":available[:180]}))
        targets=plan.get("paths")
    if not isinstance(targets,list) or not 1<=len(targets)<=4 or not all(isinstance(n,str) for n in targets):
        raise ValueError("Choose one to four target files")
    for name in dict.fromkeys(targets):
        path=source_file(tree,name)
        if path.exists() and path.stat().st_size>12000:
            raise ValueError(f"{name} exceeds the current small-model editing limit")
        original=""
        if path.exists():
            with path.open(newline="") as f:
                original=f.read()
        # New files are handled by the same exact-replacement format as existing files.
        edits=infer(model,'Implement the task for the named file. Return {"edits":[{"old":"exact unique substring","new":"replacement"}]}. Use an empty list for no change. To create an empty/missing file use one empty old string. Never abbreviate code.',json.dumps({"task":prompt,"path":name,"content":original,"other_targets":[n for n in targets if n!=name]})).get("edits")
        if not isinstance(edits,list): raise ValueError("Model returned invalid edits")
        updated=original
        for edit in edits:
            old,new=edit["old"],edit["new"]
            if not isinstance(old,str) or not isinstance(new,str) or (old=="" and updated) or (old and updated.count(old)!=1):
                raise ValueError(f"Ambiguous edit in {name}")
            updated=updated.replace(old,new,1)
        if updated!=original:
            path.parent.mkdir(parents=True,exist_ok=True)
            with path.open("w",newline="") as out: out.write(updated)
            command(GIT+["add","--",name],tree)

def test_tree(tree, folder, profile):
    engine=os.getenv("ENGINE","podman")
    staged=folder/"test-input"
    staged.mkdir()
    command(GIT+["checkout-index","--all","--prefix",str(staged)+"/"],tree)
    # Disposable test workspace, with no git metadata, host credential mounts or network.
    name="standby-test-"+folder.name
    args=[engine,"run","--rm","--pull=never","--name",name,"--network=none","--cap-drop=ALL",
          "--security-opt=no-new-privileges","--pids-limit=256","--memory=2g","--cpus=2",
          "-v",f"{staged}:/input:ro","--tmpfs","/work:rw,exec,size=512m","-w","/work",
          "--entrypoint","/bin/sh",profile["image"],"-ec",'cp -R /input/. /work/; '+profile["test"]]
    log=folder/"tests.txt"
    try:
        with log.open("wb") as out:
            done=subprocess.run(args,stdout=out,stderr=subprocess.STDOUT,timeout=300)
        if done.returncode:
            raise RuntimeError(f"Test command exited {done.returncode}. See tests.txt.")
    finally:
        subprocess.run([engine,"rm","-f",name],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=30)

def execute(folder, repo, profile, prompt, model, targets, infer, save):
    branch="standby/"+folder.name
    with tempfile.TemporaryDirectory() as tmp:
        tree=Path(tmp)/"repo"
        save("Cloning "+repo)
        command(GIT+["clone","--quiet","--depth=1","--single-branch","https://github.com/"+repo+".git",str(tree)])
        base=command(GIT+["branch","--show-current"],tree).strip()
        command(GIT+["switch","-c",branch],tree)
        save("Generating exact source edits with "+model)
        generate(tree,prompt,model,infer,targets)
        patch=command(GIT+["diff","--cached","--no-ext-diff","--no-textconv"],tree)
        if not patch: raise ValueError("The model produced no changes")
        (folder/"change.patch").write_text(patch)
        command(GIT+["diff","--cached","--check"],tree)
        save("Running repository tests in isolation")
        test_tree(tree,folder,profile)
        title=" ".join(prompt.split())[:68]
        command(GIT+["-c","user.name=Standby Control Center","-c","user.email=standby@users.noreply.github.com","commit","-m",title],tree)
        sha=command(GIT+["rev-parse","HEAD"],tree).strip()
        save("Publishing "+branch)
        command(GIT+["push","origin","HEAD:refs/heads/"+branch],tree)
        save(f"Pushed {sha} to {branch}")
        body=folder/"pr-body.md"
        body.write_text("## Requested change\n\n"+prompt+"\n\n## Verification\n\nPassed the configured repository test command:\n\n```sh\n"+profile["test"]+"\n```\n")
        args=["gh","pr","create","--repo",repo,"--base",base,"--head",branch,"--title",title,"--body-file",str(body)]
        try:
            url=command(args,tree).strip().splitlines()[-1]
        except RuntimeError:
            url=command(["gh","pr","list","--repo",repo,"--head",branch,"--base",base,"--json","url","--jq",".[0].url"],tree).strip()
            if not url: raise RuntimeError("Branch pushed. Finish the PR at https://github.com/"+repo+"/compare/"+base+"..."+branch+"?expand=1")
        return {"pr":url,"commit":sha,"branch":branch,"result":"Tests passed. Pull request opened.","file":"change.patch"}
