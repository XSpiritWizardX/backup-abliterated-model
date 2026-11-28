#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
root=${STANDBY_AVATAR_HOME:-${XDG_DATA_HOME:-$HOME/.local/share}/standby-ai/avatar}
device=${1:-cpu}
case "$device" in cpu) index=cpu;; cuda) index=cu121;; *) echo "Choose cpu or cuda"; exit 2;; esac
mkdir -p "$root"
if [[ ! -d "$root/SadTalker/.git" ]]; then git clone https://github.com/OpenTalker/SadTalker.git "$root/SadTalker"; fi
git -C "$root/SadTalker" checkout --detach cd4c0465ae0b54a6f85af57f5c65fec9fe23e7f8
command -v ffmpeg >/dev/null
command -v uv >/dev/null
uv venv --allow-existing --python 3.10 "$root/env-$device"
py="$root/env-$device/bin/python"
uv pip install --python "$py" --index-url "https://download.pytorch.org/whl/$index" torch==2.2.2 torchvision==0.17.2
uv pip install --python "$py" 'setuptools<81' wheel 'numpy==1.23.5' cython
uv pip install --no-build-isolation --python "$py" 'torch==2.2.2' 'torchvision==0.17.2' 'numpy==1.23.5' 'numba==0.59.1' 'opencv-python==4.10.0.84' 'scipy==1.10.1' 'pillow==9.5.0' 'setuptools<81' 'librosa==0.9.2' 'scikit-image==0.19.3' 'face_alignment==1.3.5' 'imageio==2.19.3' imageio-ffmpeg 'resampy==0.3.1' pydub 'kornia==0.6.8' yacs pyyaml 'joblib==1.1.0' 'basicsr==1.4.2' 'facexlib==0.3.0' gfpgan av safetensors flask
# BasicSR 1.4.2 imports the pre-0.17 torchvision module name.
"$py" - <<'PYCOMPAT'
import sysconfig
from pathlib import Path
p = Path(sysconfig.get_paths()["purelib"])/"basicsr/data/degradations.py"
s = p.read_text()
p.write_text(s.replace("from torchvision.transforms.functional_tensor import rgb_to_grayscale",
                       "from torchvision.transforms.functional import rgb_to_grayscale"))
PYCOMPAT
cd "$root/SadTalker"
mkdir -p checkpoints gfpgan/weights
get() {
  if [[ ! -s "$2" ]]; then
    curl -fLsS --retry 3 "$1" -o "$2.partial"
    mv "$2.partial" "$2"
  fi
}
base=https://github.com/OpenTalker/SadTalker/releases/download/v0.0.2-rc
for f in SadTalker_V0.0.2_256.safetensors mapping_00229-model.pth.tar; do get "$base/$f" "checkpoints/$f"; done
for f in alignment_WFLW_4HG.pth detection_Resnet50_Final.pth; do get "https://github.com/xinntao/facexlib/releases/download/v0.1.0/$f" "gfpgan/weights/$f"; done
sha256sum -c <<'SUMS'
c211f5d6de003516bf1bbda9f47049a4c9c99133b1ab565c6961e5af16477bff  checkpoints/SadTalker_V0.0.2_256.safetensors
62a1e06006cc963220f6477438518ed86e9788226c62ae382ddc42fbcefb83f1  checkpoints/mapping_00229-model.pth.tar
bbfd137307a4c7debd5c283b9b0ce539466cee417ac0a155e184d857f9f2899c  gfpgan/weights/alignment_WFLW_4HG.pth
6d1de9c2944f2ccddca5f5e010ea5ae64a39845a86311af6fdf30841b0a5a16d  gfpgan/weights/detection_Resnet50_Final.pth
SUMS
