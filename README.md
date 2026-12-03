# Local AI backups

[Create a talking avatar](avatar/README.md) from a webcam snapshot or portrait and your recorded voice. The local renderer saves a downloadable MP4. For live local conversation with the Kurisu-inspired avatar, see [Kurisu Live](avatar/live-README.md).

[Open the orchestration control center](control/README.md) to run local PDF research and vendor quote comparisons with OCR, source evidence, run history and downloadable results.

[Add speech, personal voices and image descriptions](media/README.md) to the existing Standby Chat interface. The guide also shows how to save a reusable model personality.

[Start Standby Chat with LibreOffice](standby/README.md) for a local browser GUI, six model choices across the releases, optional remote tools, and a Writer/Calc document folder.

For decision support and a working tool-calling example, see the [offline reasoning and agent kit](offline/README.md). It includes a Linux x86-64 CPU runtime.

## Huihui Qwen3-4B-Instruct-2507 Abliterated

Q4_K_M GGUF, 2,497,281,312 bytes. [Model card](https://huggingface.co/huihui-ai/Huihui-Qwen3-4B-Instruct-2507-abliterated) · [GGUF by mradermacher](https://huggingface.co/mradermacher/Huihui-Qwen3-4B-Instruct-2507-abliterated-GGUF) · [Apache 2.0 license](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507/blob/main/LICENSE).

## Download from the pinned source

```bash
curl -fL --retry 3 'https://huggingface.co/mradermacher/Huihui-Qwen3-4B-Instruct-2507-abliterated-GGUF/resolve/c9e90669eeb205d5af35c28a3e9983fc9293c2ec/Huihui-Qwen3-4B-Instruct-2507-abliterated.Q4_K_M.gguf' -o 'Huihui-Qwen3-4B-Instruct-2507-abliterated.Q4_K_M.gguf'
echo 'b1324e2f1bd2e0610d591f54f93e38d90b187f69d1f215f4cace349eade678d7  Huihui-Qwen3-4B-Instruct-2507-abliterated.Q4_K_M.gguf' | sha256sum -c -
```

## Restore from the GitHub release

With GitHub CLI installed, run in a new empty directory:

```bash
gh release download q4-k-m-c9e9066 --repo XSpiritWizardX/backup-abliterated-model
cat 'Huihui-Qwen3-4B-Instruct-2507-abliterated.Q4_K_M.gguf.part00' 'Huihui-Qwen3-4B-Instruct-2507-abliterated.Q4_K_M.gguf.part01' > 'Huihui-Qwen3-4B-Instruct-2507-abliterated.Q4_K_M.gguf'
sha256sum -c SHA256SUMS
```

## Run locally with Ollama

After the checksum passes, run in the directory containing the GGUF:

```bash
printf 'FROM ./Huihui-Qwen3-4B-Instruct-2507-abliterated.Q4_K_M.gguf\nPARAMETER num_ctx 4096\n' > Modelfile
ollama create huihui-qwen3-4b -f Modelfile
ollama run huihui-qwen3-4b
```
