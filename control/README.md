# Standby Control Center

Start Standby Chat with the existing launcher, then run the control center from your clone on Ubuntu or WSL2:

    sudo apt install poppler-utils tesseract-ocr tesseract-ocr-eng
    python3 control/center.py

Open http://127.0.0.1:8770. The model selector uses the running llama-server on port 8080 (set MODEL_PORT if changed). Chat, voice, vision and connected tools remain in Standby Chat. This page runs two local document workflows. No API account is required. Stop it with Ctrl+C after the active run finishes.

- **Compare quotes** takes one USD quote per PDF and a budget. The model identifies evidence in each passage. The runner checks that the evidence occurs on the page, accepts a labeled payable total, and compares amounts with decimal arithmetic. The Calc spreadsheet shows filenames, page numbers, numbers, quoted evidence, missing/conflicting totals and the lowest verified price within budget. Assumes dollar signs mean USD; use comparable all-in quotes in USD only. Review exclusions, tax, and scope yourself.
- **Research a question** searches every page of the supplied PDFs with the selected local model and writes a text brief containing its answers and matching source excerpts. Check important answers against those excerpts.

Text extraction runs locally. Pages without extractable text use English OCR. Mixed pages with both digital text and embedded screenshots use the text layer. The limit per run is eight PDFs of up to twenty pages each. Uploaded files and results are private local files under ~/.local/share/standby-ai/runs (or XDG_DATA_HOME). Use the history menu to reopen or download completed work. Interrupted jobs must be resubmitted; the app runs one workflow at a time. Names of files are retained in the results. No external messages or purchases are made.

## Commit code and open a pull request

Start Standby Chat and the control center as usual. This workflow uses the local GitHub CLI login separately from the read-only chat connector. On your Ubuntu/WSL2 machine, install Git, GitHub CLI and Podman, then run `gh auth login --hostname github.com` and `gh auth status`. Use an account authorized to push branches and open pull requests on the intended repository. A fine-grained token needs Contents and Pull requests read/write on that repository. Keep credentials in the CLI credential store.

Create `~/.config/standby-ai/coding.json` (or use XDG_CONFIG_HOME). Supply the actual test command and a locally available image for **each** repository. This example assumes a Python project with standard-library unittest tests:

```json
{
  "YOUR-ACCOUNT/YOUR-REPO": {
    "image": "python:3.12-alpine",
    "test": "python -m unittest discover -s tests -v"
  }
}
```

Prepare that image once with `podman pull python:3.12-alpine`. For a project with dependencies, build or pull an image containing the project's test dependencies; the disposable test container runs offline. For a Java project use an image containing the required JDK and build dependencies and set the repository's Java test command. Set ENGINE=docker to use Linux Docker Engine. Refresh the control center after changing profiles.

Choose **Commit code and open a pull request**, pick the repository and model, and enter the requested change. Optionally list target paths, one per line. Otherwise the model selects them. The workflow currently supports small UTF-8 text edits and new files (up to four files, up to 12 KB per existing file). It stages exact replacements, runs the configured tests on a copy of that staged tree, and publishes a new standby/ branch and PR only after tests pass. Test dependencies must be available to the selected shell command in /work. The target branch is the cloned default branch. The run history includes a patch, test log, and PR link. You retain the merge decision. If a push succeeds but GitHub refuses PR creation, the run supplies a compare URL for the already-pushed branch.

The automated integration check uses the archived local model, a real isolated test container and a temporary Git remote. It exercises successful and failing tests; the GitHub PR response is simulated.

The Automatic model option prefers the workflow-tested Qwen3-1.7B for quotes and code, and the standard Qwen3-4B for research briefs. The menu displays the actual model. A manual model choice persists when switching workflows. With other model names, Automatic falls back to the available list; choose a specific model if needed.
