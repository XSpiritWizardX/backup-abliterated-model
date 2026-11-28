#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
get() {
  if [[ -f "$2" ]] && echo "$3  $2" | sha256sum -c --status; then return; fi
  curl -fLsS --retry 3 "$1" -o "$2.partial"
  echo "$3  $2.partial" | sha256sum -c -
  mv "$2.partial" "$2"
}
url=https://github.com/k2-fsa/sherpa-onnx/releases/download
get "$url/tts-models/kokoro-en-v0_19.tar.bz2" kokoro-en-v0_19.tar.bz2 912804855a04745fa77a30be545b3f9a5d15c4d66db00b88cbcd4921df605ac7
get "$url/tts-models/sherpa-onnx-zipvoice-distill-int8-zh-en-emilia.tar.bz2" sherpa-onnx-zipvoice-distill-int8-zh-en-emilia.tar.bz2 77219c8b40f4ee8d73a7f902305ff6c1128ef9b54461c41b4ca6ed890b6c2803
get "$url/tts-models/lexicon-en-us.txt" lexicon-en-us.txt 8b67ae549a465eee78f92ecb74644ad90c3c58ce65f19c68baf85878a10ef73a
get "$url/vocoder-models/vocos_24khz.onnx" vocos_24khz.onnx bcb3b970e384161c4d634f0bb9e999ff1c471b34c9bc0b1049a5014065ed3cc0
mkdir -p whisper SmolVLM
base=https://huggingface.co/Systran/faster-whisper-base.en/resolve/3d3d5dee26484f91867d81cb899cfcf72b96be6c
get "$base/model.bin" whisper/model.bin 2a166925539a16005f14ff328359f9b9adb9dc4fb631bb3b227526862e93e2ef
for file in config.json tokenizer.json vocabulary.txt; do curl -fLsS --retry 3 "$base/$file" -o "whisper/$file"; done
base=https://huggingface.co/ggml-org/SmolVLM-500M-Instruct-GGUF/resolve/72e986006ef53e37cdd3f6d4241c90b0f01df376
get "$base/SmolVLM-500M-Instruct-Q8_0.gguf" SmolVLM/SmolVLM-500M-Instruct-Q8_0.gguf 9d4612de6a42214499e301494a3ecc2be0abdd9de44e663bda63f1152fad1bf4
get "$base/mmproj-SmolVLM-500M-Instruct-Q8_0.gguf" SmolVLM/mmproj-SmolVLM-500M-Instruct-Q8_0.gguf d1eb8b6b23979205fdf63703ed10f788131a3f812c7b1f72e0119d5d81295150
python3.12 -m pip download --only-binary=:all: -r requirements.txt -d wheels
