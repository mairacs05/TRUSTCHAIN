"""Download the pretrained detection models (about 510 MB) into models/.

Licences: CommunityForensics and TMR are MIT, the SwinV2 detector is
Apache 2.0, and SMOGY is CC BY-NC 4.0 (non-commercial use only).
Run once: python scripts/download_models.py
"""
from pathlib import Path
import shutil

from huggingface_hub import hf_hub_download

ROOT = Path(__file__).resolve().parent.parent / "models"

FILES = [
    # (repository, pinned revision, file in repository, local path)
    ("buildborderless/CommunityForensics-DeepfakeDet-ViT",
     "ac6ee457bea904a373065754107451793b56db00",
     "onnx/model.onnx", "image/community.onnx"),
    ("onnx-community/SMOGY-Ai-images-detector-ONNX",
     "3c65d8c3464715af0ae7bcd776740935a7d6217d",
     "onnx/model_int8.onnx", "image/smogy.onnx"),
    ("SoldadoXara/ai-image-detector-deploy-ONNX",
     "0df8696b5db0ab5bd72baeab571fec55d65128e7",
     "onnx/model_uint8.onnx", "image/swinv2.onnx"),
    ("onnx-community/tmr-ai-text-detector-ONNX",
     "b9aa251e5bcda7e429fcc936767d921435945b60",
     "onnx/model_int8.onnx", "text/model_int8.onnx"),
    ("onnx-community/tmr-ai-text-detector-ONNX",
     "b9aa251e5bcda7e429fcc936767d921435945b60",
     "tokenizer.json", "text/tokenizer.json"),
    ("onnx-community/tmr-ai-text-detector-ONNX",
     "b9aa251e5bcda7e429fcc936767d921435945b60",
     "config.json", "text/config.json"),
]


def main():
    for repo, revision, remote, local in FILES:
        target = ROOT / local
        if target.exists():
            print("already present:", local)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        print("downloading:", repo, remote)
        downloaded = hf_hub_download(
            repo, remote, revision=revision,
            local_dir=ROOT / ".download")
        shutil.move(downloaded, target)
    shutil.rmtree(ROOT / ".download", ignore_errors=True)
    print("Models ready in", ROOT)


if __name__ == "__main__":
    main()
