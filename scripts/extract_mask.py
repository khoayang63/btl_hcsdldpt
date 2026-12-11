"""
scripts/extract_mask.py — CLI tách nền (BiRefNet_lite / Otsu) & trích xuất đặc trưng cho 1 ảnh lá bất kỳ.

Cách dùng:
    .\\venv\\Scripts\\python.exe scripts\\extract_mask.py path\\to\\leaf.jpg
    .\\venv\\Scripts\\python.exe scripts\\extract_mask.py path\\to\\leaf.jpg --method otsu
    .\\venv\\Scripts\\python.exe scripts\\extract_mask.py path\\to\\leaf.jpg --keep-size --features --out-dir temp\\my_out
"""

import os
import sys
import json
import time
import argparse
import cv2
import numpy as np

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.feature_extractor import (
    STANDARD_IMAGE_SIZE,
    normalize_leaf_image,
    segment_leaf,
    extract_leaf_features,
)

DEFAULT_OUT_DIR = os.path.join(PROJECT_ROOT, "temp", "extracted_masks")


def extract_single_image(
    input_path,
    out_dir=DEFAULT_OUT_DIR,
    method="birefnet",
    keep_size=False,
    export_features=False,
):
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Không tìm thấy file ảnh: {input_path}")

    raw_bgr = cv2.imread(input_path)
    if raw_bgr is None:
        raise ValueError(f"Không thể đọc ảnh (định dạng không hợp lệ): {input_path}")

    t0 = time.perf_counter()
    work_bgr = raw_bgr if keep_size else normalize_leaf_image(raw_bgr, target_size=STANDARD_IMAGE_SIZE)
    mask, contour, used_method = segment_leaf(work_bgr, method=method)

    os.makedirs(out_dir, exist_ok=True)
    stem = os.path.splitext(os.path.basename(input_path))[0]

    # 1. Mặt nạ nhị phân (PNG lossless)
    mask_path = os.path.join(out_dir, f"{stem}_mask.png")
    cv2.imwrite(mask_path, mask)

    # 2. Ảnh lá tách nền trong suốt (RGBA PNG)
    cutout_bgra = cv2.cvtColor(work_bgr, cv2.COLOR_BGR2BGRA)
    cutout_bgra[:, :, 3] = mask
    cutout_path = os.path.join(out_dir, f"{stem}_cutout.png")
    cv2.imwrite(cutout_path, cutout_bgra)

    # 3. Ảnh đối chiếu đường viền contour trên ảnh gốc
    overlay = work_bgr.copy()
    if contour is not None:
        cv2.drawContours(overlay, [contour], -1, (0, 220, 90), 2)
    overlay_path = os.path.join(out_dir, f"{stem}_overlay.png")
    cv2.imwrite(overlay_path, overlay)

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    leaf_pixels = int(np.count_nonzero(mask))
    total_pixels = int(mask.shape[0] * mask.shape[1])
    area_pct = (leaf_pixels / float(total_pixels)) * 100.0 if total_pixels > 0 else 0.0

    print(f"[OK] {os.path.basename(input_path)} ({work_bgr.shape[1]}x{work_bgr.shape[0]})")
    print(f"  - Method:      {used_method} ({elapsed_ms:.1f} ms)")
    print(f"  - Leaf area:   {leaf_pixels:,} / {total_pixels:,} px ({area_pct:.1f}%)")
    print(f"  - Mask PNG:    {mask_path}")
    print(f"  - Cutout RGBA: {cutout_path}")
    print(f"  - Overlay PNG: {overlay_path}")

    if export_features:
        feat_res = extract_leaf_features(work_bgr, seg_method=used_method, provided_mask=mask)
        feat_json_path = os.path.join(out_dir, f"{stem}_features.json")
        summary = {
            "input": os.path.abspath(input_path),
            "size": [int(work_bgr.shape[1]), int(work_bgr.shape[0])],
            "seg_method_used": feat_res["seg_method_used"],
            "leaf_pixels": leaf_pixels,
            "area_pct": round(area_pct, 2),
            "features_dict": feat_res["features_dict"],
            "dims": {
                "core_16d": int(feat_res["core_16d"].size),
                "lbp_59d": int(feat_res["lbp_59d"].size),
                "hog_1764d": int(feat_res["hog_1764d"].size),
                "hue_hist_180d": int(feat_res["hue_hist_180d"].size),
                "rgb_hist_96d": int(feat_res["rgb_hist_96d"].size),
            },
        }
        with open(feat_json_path, "w", encoding="utf-8") as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)
        print(f"  - Features:    {feat_json_path}")


def main():
    parser = argparse.ArgumentParser(
        description="CLI tách nền lá (BiRefNet_lite / Otsu) và trích xuất đặc trưng cho 1 ảnh bất kỳ."
    )
    parser.add_argument("input", help="Đường dẫn tới tệp ảnh đầu vào (JPG, PNG, ...)")
    parser.add_argument(
        "--method",
        default="birefnet",
        choices=["birefnet", "otsu"],
        help="Thuật toán tách nền (mặc định: birefnet)",
    )
    parser.add_argument(
        "--out-dir",
        default=DEFAULT_OUT_DIR,
        help="Thư mục lưu kết quả (mặc định: temp/extracted_masks)",
    )
    parser.add_argument(
        "--keep-size",
        action="store_true",
        help="Giữ nguyên kích thước ảnh gốc thay vì chuẩn hóa 256×256",
    )
    parser.add_argument(
        "--features",
        action="store_true",
        help="Trích xuất thêm toàn bộ vector đặc trưng và xuất file JSON tóm tắt",
    )
    args = parser.parse_args()
    extract_single_image(
        input_path=args.input,
        out_dir=args.out_dir,
        method=args.method,
        keep_size=args.keep_size,
        export_features=args.features,
    )


if __name__ == "__main__":
    main()
