# Offline AI kit for Ubuntu and WSL2 x86-64

Download **all assets** from the [offline kit release](https://github.com/XSpiritWizardX/backup-abliterated-model/releases/tag/offline-ai-v1) to an empty directory. Store that directory on your own drive. The original Huihui model has a separate release. These two official Qwen models are Apache-2.0 licensed. The archive includes llama.cpp CPU binaries and Qwen's license. Python 3 is needed for the example agent.

In that directory:

```bash
cat Qwen3-4B-Q4_K_M.gguf.part00 Qwen3-4B-Q4_K_M.gguf.part01 > Qwen3-4B-Q4_K_M.gguf
sha256sum -c SHA256SUMS
mkdir -p runtime
tar -xzf llama-b12823-bin-ubuntu-x64.tar.gz -C runtime
server=$(find runtime -type f -name llama-server -print -quit)
"$server" -m Qwen3-4B-Q4_K_M.gguf --jinja -c 4096 --host 127.0.0.1 --port 8080
```

Open http://127.0.0.1:8080 and ask, for example, “I have one hour. Task A takes 50 minutes and unlocks tomorrow’s delivery. Task B takes 30 minutes and has no deadline. Which should I do first and what assumption would change your answer?” Use the 4B model for deliberation. Supply the choices and constraints and check its arithmetic.

For a lighter tool-using assistant, stop the server with Ctrl+C, then use the same terminal:

```bash
"$server" -m Qwen3-1.7B-Q8_0.gguf --jinja -c 4096 --host 127.0.0.1 --port 8080
```

In a second terminal in the download directory:

```bash
python3 agent.py "Use the clock to find the current UTC date and tell me the year."
```

The agent prints the actual clock result to stderr, sends that result back to the model, and prints its answer. You can also run it against the 4B server. Once the files and system dependencies are present, both examples run without accounts, API keys, or internet access.