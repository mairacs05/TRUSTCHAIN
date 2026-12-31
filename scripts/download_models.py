"""Download the pretrained detection models (about 780 MB) into models/.

Licences: CommunityForensics and Vanguard are MIT, the SwinV2 detector is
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
    ("Frankyharsh08/vanguard-ai-text-detector-ONNX",
     "066a99b878b7370d305039e1d422d27dd3e568af",
     "onnx/model_quantized.onnx", "text/vanguard.onnx"),
    ("Frankyharsh08/vanguard-ai-text-detector-ONNX",
     "066a99b878b7370d305039e1d422d27dd3e568af",
     "tokenizer.json", "text/vanguard_tokenizer.json"),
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
