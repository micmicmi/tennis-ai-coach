"""Export rfdetr_small_hard_frames_v2 weights.pt to ONNX with SHA256 metadata (Stage C1)."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--weights",
        type=Path,
        default=Path("models/rfdetr_small_hard_frames_v2/weights.pt"),
        help="Path to PyTorch RF-DETR Small checkpoint",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("models/rfdetr_small_hard_frames_v2"),
        help="Directory for exported ONNX model and metadata",
    )
    parser.add_argument("--opset", type=int, default=17, help="ONNX opset version")
    parser.add_argument(
        "--onnx-name",
        type=str,
        default="rfdetr_small_v2.onnx",
        help="Target ONNX filename inside --output-dir",
    )
    args = parser.parse_args()

    from rfdetr import RFDETRSmall

    weights_path = args.weights.resolve()
    out_dir = args.output_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    model = RFDETRSmall(pretrain_weights=str(weights_path), num_classes=3, device="cpu")
    exported_path = Path(model.export(output_dir=str(out_dir), opset_version=args.opset))

    target_onnx = out_dir / args.onnx_name
    if exported_path.resolve() != target_onnx.resolve():
        exported_path.replace(target_onnx)

    with target_onnx.open("rb") as fh:
        sha256 = hashlib.file_digest(fh, "sha256").hexdigest()

    meta = {
        "source_weights": str(args.weights),
        "onnx_file": target_onnx.name,
        "sha256": sha256,
        "opset": args.opset,
        "input_size": 512,
        "class_id_offset": 1,
    }
    meta_path = out_dir / "onnx_metadata.json"
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Exported ONNX to {target_onnx} (sha256={sha256[:12]}...)")


if __name__ == "__main__":
    main()
