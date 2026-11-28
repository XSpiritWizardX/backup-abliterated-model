# Standby Control Center

Start Standby Chat with the existing launcher, then run the control center from your clone on Ubuntu or WSL2:

    sudo apt install poppler-utils tesseract-ocr tesseract-ocr-eng
    python3 control/center.py

Open http://127.0.0.1:8770. The model selector uses the running llama-server on port 8080 (set MODEL_PORT if changed). Chat, voice, vision and connected tools remain in Standby Chat. This page runs two local document workflows. No API account is required. Stop it with Ctrl+C after the active run finishes.

- **Compare quotes** takes one USD quote per PDF and a budget. The model identifies evidence in each passage. The runner checks that the evidence occurs on the page, accepts a labeled payable total, and compares amounts with decimal arithmetic. The Calc spreadsheet shows filenames, page numbers, numbers, quoted evidence, missing/conflicting totals and the lowest verified price within budget. Assumes dollar signs mean USD; use comparable all-in quotes in USD only. Review exclusions, tax, and scope yourself.
- **Research a question** searches every page of the supplied PDFs with the selected local model and writes a text brief containing its answers and matching source excerpts. Check important answers against those excerpts.

Text extraction runs locally. Pages without extractable text use English OCR. Mixed pages with both digital text and embedded screenshots use the text layer. The limit per run is eight PDFs of up to twenty pages each. Uploaded files and results are private local files under ~/.local/share/standby-ai/runs (or XDG_DATA_HOME). Use the history menu to reopen or download completed work. Interrupted jobs must be resubmitted; the app runs one workflow at a time. Names of files are retained in the results. No external messages or purchases are made.
