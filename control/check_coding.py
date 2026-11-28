"""Exercise coding jobs against a temporary bare Git remote and a simulated PR API."""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import coding

class CodingChecks(unittest.TestCase):
    def test_ambiguous_and_escaping_edits(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree=Path(tmp)
            subprocess.run(["git","init","-q",tmp],check=True)
            (tree/"a.py").write_text("x x")
            (tree/"link.py").symlink_to(tree/"a.py")
            for name in ("../a.py",".git/config","link.py"):
                with self.assertRaises(ValueError):
                    coding.source_file(tree,name)
            with self.assertRaisesRegex(ValueError,"Ambiguous"):
                coding.generate(tree,"test","mock",lambda *_:{"edits":[{"old":"x","new":"y"}]},["a.py"])
            self.assertEqual((tree/"a.py").read_text(),"x x")

    @unittest.skipUnless(os.getenv("CODING_INTEGRATION"), "Requires a local test image")
    def test_publish_and_failed_tests(self):
        import center
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            seed=root/"seed"
            subprocess.run(["git","init","-q","-b","main",str(seed)],check=True)
            (seed/"maths.py").write_text("def add(a, b):\n    return a - b\n")
            run=lambda *args: subprocess.check_output(["git","-C",str(seed),*args],text=True)
            run("add",".")
            run("-c","user.name=Test","-c","user.email=test@example.org","commit","-qm","fixture")
            remote=root/"remote.git"
            subprocess.run(["git","clone","--quiet","--bare",str(seed),str(remote)],check=True)
            original=coding.command
            pr_calls=[]
            def fixture_command(args,cwd=None,timeout=180):
                if args[0]=="gh":
                    self.assertEqual(args[:3],["gh","pr","create"])
                    pr_calls.append(args)
                    return "https://github.com/example/test/pull/1\n"
                if "clone" in args and args[-2]=="https://github.com/example/test.git":
                    args=[*args[:-2],str(remote),args[-1]]
                return original(args,cwd,timeout)
            profile={"image":os.environ["TEST_IMAGE"],"test":"""python -c 'from maths import add; assert add(6, 2)==8'"""}
            prompt="Fix the add function in maths.py to return the sum of a and b instead of subtracting."
            with patch.object(coding,"command",side_effect=fixture_command):
                for fail in (True,False):
                    folder=root/("failed" if fail else "passed")
                    folder.mkdir()
                    config=dict(profile,test="exit 7") if fail else profile
                    args=(folder,"example/test",config,prompt,"qwen",["maths.py"],center.infer,lambda _:None)
                    if fail:
                        with self.assertRaisesRegex(RuntimeError,"exited 7"): coding.execute(*args)
                    else:
                        result=coding.execute(*args)
                        self.assertEqual(result["branch"],"standby/passed")
                    self.assertTrue((folder/"change.patch").stat().st_size)
            refs=subprocess.check_output(["git","--git-dir",str(remote),"branch","--list"],text=True)
            self.assertIn("standby/passed",refs)
            self.assertNotIn("standby/failed",refs)
            self.assertEqual(len(pr_calls),1)

if __name__=="__main__":
    unittest.main()
