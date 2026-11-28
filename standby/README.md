# Standby Chat for Ubuntu / WSL2 x86-64

Open WebUI provides local chat history, a model picker, streaming chat, file attachments, and optional tool servers. This kit runs on demand using Podman or Linux Docker Engine. CPU inference is supported. First-time dependencies: Python 3, python3-defusedxml, curl, tar, Podman, and optionally LibreOffice and GitHub CLI. Install on Ubuntu while online:

    sudo apt install podman python3-defusedxml libreoffice curl

## Prepare once

Download all assets of the standby-chat-v1 and offline-ai-v1 releases into **separate folders**. Download the original q4-k-m-c9e9066 release too for the Huihui model. GitHub's source-code ZIP alone omits the model and image assets. Example:

    repo=XSpiritWizardX/backup-abliterated-model
    gh release download standby-chat-v1 -R "$repo" -D standby
    gh release download offline-ai-v1 -R "$repo" -D offline
    gh release download q4-k-m-c9e9066 -R "$repo" -D huihui
    (cd standby && sha256sum -c SHA256SUMS)
    (cd offline && cat *.part00 *.part01 > Qwen3-4B-Q4_K_M.gguf && sha256sum -c SHA256SUMS)
    (cd huihui && cat *.part00 *.part01 > Huihui-Qwen3-4B-Instruct-2507-abliterated.Q4_K_M.gguf && sha256sum -c SHA256SUMS)
    mkdir -p models runtime
    cp standby/*.gguf offline/*.gguf huihui/*.gguf models/
    tar -xzf offline/llama-*-ubuntu-x64.tar.gz -C runtime
    bash standby/start.sh "$PWD/models" "$(find "$PWD/runtime" -name llama-server -type f -print -quit)"

Open http://127.0.0.1:3000 and create your local administrator account. Select a model in the chat header. Use the 4B Qwen3 for decisions, Qwen3-1.7B for tools, Qwen2.5-Coder for code, Qwen3-0.6B for very low memory, SmolLM2 for general English text, or Huihui for abliterated chat. The launcher loads at most one model at once. Plain text attachments work best offline; embedding-dependent document search requires separate cached embedding models. Stop with Ctrl+C. Subsequent launches use the same command. Nothing is scheduled.

## LibreOffice

In a chat, enable LibreOffice from the tools menu. Ask “Create budget.ods with columns Item and Dollars, and rows Cable 12 and Stand 25” or “Create summary.odt containing a short recap.” Open the resulting file from ~/.local/share/standby-ai/documents (or the equivalent under XDG_DATA_HOME). Put an existing .odt or .ods there to request a text preview. The tool creates new files and refuses overwrites. Calc preview exposes cell text; it does not preserve sheet layout. The preview and creation tools run locally; opening the result uses your installed LibreOffice. For best results use native function calling in the model's advanced settings. If discovery needs manual setup, add an OpenAPI server under Admin Settings → External Tools with URL http://127.0.0.1:8765 and bearer key from the local office.key file.

## Optional online tools

In Admin Settings → External Tools add an MCP Streamable HTTP connection, then select its tools in the chat. Each connection needs provider authorization. Use the provider setup links for required app registration and scopes.

| Provider | Endpoint | Authorization |
|---|---|---|
| Gmail | https://gmailmcp.googleapis.com/mcp/v1 | [Google setup](https://developers.google.com/workspace/gmail/api/guides/configure-mcp-server); enable the API and configure a user-delegated OAuth client and the callback URL shown by the UI. |
| Drive | https://drivemcp.googleapis.com/mcp/v1 | [Google setup](https://developers.google.com/workspace/drive/api/guides/configure-mcp-server); configure the corresponding Drive API and OAuth scopes. |
| GitHub | https://api.githubcopilot.com/mcp/readonly | Use a GitHub token scoped to the repositories you want to read. |
| Render | https://mcp.render.com/mcp | Use a Render API key as a bearer token and select the intended workspace. |
| Additional tools | Your server URL | Use MCP Streamable HTTP or OpenAPI according to the server documentation. |

Start a fresh chat and test each connection with a read, such as listing files or services. External calls send the tool arguments to the respective provider. The local Office bridge works without these connections. OFFLINE_MODE prevents automatic model downloads; external tools still require network access.

## Preserve your setup

With Standby Chat stopped, back up the release folders, models, extracted runtime, and the entire standby-ai state folder to your own drive. State includes private chat history, account settings, and potentially tool credentials, so keep it out of GitHub. Your existing ChatGPT account, subscription, hosted models, and connector authorizations are separate. To keep a personal copy of eligible ChatGPT conversations, use ChatGPT Settings → Data Controls → Export Data and save the export privately. This kit does not automatically import it.

## Measure inference speed on your machine

The bundled runner uses the CPU. To tune it for your installed GGUF models, stop other inference jobs, then run this from the repository with the absolute paths to your models directory and the **llama-bench binary from the same runtime as llama-server**:

    profile="$HOME/.local/share/standby-ai/cpu-profile"
    python3 standby/tune.py /absolute/path/to/models /absolute/path/to/llama-bench "$profile"

The tuner processes one model at a time. It measures prompt ingestion and token generation at the runtime default and up to two other CPU thread counts. It uses three warm repetitions per configuration by default. It writes measurements.json and a llama.cpp profile.ini only after the entire run succeeds. The score estimates inference time for a 128-token input and 24-token reply; it excludes loading, UI, speech, and vision encoding. The tuner keeps the runtime defaults when timing ranges overlap or the estimated improvement is under 7%. The original quantization and context length are preserved.

The updated launcher picks up the profile automatically from the standby-ai state folder. For the original release launcher or a custom location, use:

    export LLAMA_ARG_MODELS_PRESET="$profile/profile.ini"
    bash /path/to/standby/start.sh /absolute/path/to/models /absolute/path/to/llama-server

To return to defaults, move profile.ini out of the state folder and unset LLAMA_ARG_MODELS_PRESET. Retune after changing hardware, model files, or runtime. A CPU profile is specific to this machine; a GPU-enabled runtime needs its own measurements.
