"""
extract_features.py — Nạp 1.200 ảnh chuẩn hóa (256×256) & Metadata từ dataset/ vào SQLite,
trích xuất 100% các đặc trưng theo Báo cáo CBLIR (Bộ 1 16D, LBP 59D, HOG 1764D, Hue 180D, RGB 96D),
tính PCA (2D/3D & giữ 95% phương sai), ngưỡng OOD thực nghiệm và chạy benchmark Precision@K.

Chạy: venv/Scripts/python extract_features.py
"""
import os
import sys
import json
import time
import cv2
import numpy as np
from sklearn.decomposition import PCA

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from src import database
from src.feature_extractor import extract_leaf_features

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
DATASET_DIR = os.path.join(PROJECT_ROOT, "dataset")
METADATA_JSON = os.path.join(DATASET_DIR, "metadata", "Metadata_CSDL_AnhLaCay.json")
TEST_QUERIES_META = os.path.join(PROJECT_ROOT, "data", "test_queries_metadata.json")
DB_DIR = os.path.join(PROJECT_ROOT, "db")
DB_PATH = os.path.join(DB_DIR, "leaf_database.db")
CACHE_PATH = os.path.join(DB_DIR, "feature_cache.npz")
EVAL_JSON_PATH = os.path.join(DB_DIR, "evaluation_results.json")

# Ánh xạ thông tin hình thái đầy đủ theo Bảng 1 & Bảng 4 Báo cáo
SPECIES_CATALOG = {
    "APPL": ("Táo tây", "Apple", "Malus domestica", "Rosaceae", "Hình bầu dục / trứng (Oval / Ovate)", "Răng cưa nhỏ mịn (Serrulate)", "Gân lông chim (Pinnate)"),
    "CHER": ("Anh đào", "Cherry", "Prunus avium", "Rosaceae", "Bầu dục thuôn dài (Elliptic to obovate)", "Răng cưa kép nhỏ mịn (Doubly serrate)", "Gân lông chim (Pinnate)"),
    "GRAP": ("Nho", "Grape", "Vitis vinifera", "Vitaceae", "Gốc tim, xẻ thùy chân vịt 3–5 thùy (Palmate-lobed)", "Răng cưa thô to góc cạnh (Coarsely serrate)", "Gân chân vịt lan tỏa (Palmate)"),
    "PEAC": ("Đào", "Peach", "Prunus persica", "Rosaceae", "Hình mũi mác thon dài (Lanceolate)", "Răng cưa nhỏ mịn (Finely serrate)", "Gân lông chim (Pinnate)"),
    "PEPP": ("Ớt chuông", "Pepper", "Capsicum annuum", "Solanaceae", "Bầu dục thuôn đỉnh nhọn (Acuminate tip)", "Mép trơn nguyên vẹn 100% (Entire margin)", "Gân lông chim, gân phụ mờ"),
    "POTA": ("Khoai tây", "Potato", "Solanum tuberosum", "Solanaceae", "Hình trứng rộng / bầu dục (Broadly ovate)", "Mép trơn hoặc lượn sóng nhẹ (Entire to undulate)", "Gân lông chim phân nhánh (Pinnate-reticulate)"),
    "STRA": ("Dâu tây", "Strawberry", "Fragaria × ananassa", "Rosaceae", "Hình trứng ngược / thoi (Obovate to oval)", "Răng cưa to thô nhọn (Coarsely serrate)", "Gân lông chim nổi cộm (Pinnate-reticulate)"),
    "TOMA": ("Cà chua", "Tomato", "Solanum lycopersicum", "Solanaceae", "Xẻ thùy sâu dạng lá phức (Deeply lobed / pinnatifid)", "Khía răng nhọn hoặc xẻ rãnh (Dentate to lobed)", "Gân lông chim phân nhánh phức tạp (Pinnate-reticulate)"),
}

EN_TO_CODE = {v[1].lower(): k for k, v in SPECIES_CATALOG.items()}


def _zscore_fit(mat):
    mean = np.mean(mat, axis=0).astype(np.float32)
    std = np.std(mat, axis=0).astype(np.float32)
    std[std < 1e-6] = 1.0
    norm = ((mat - mean) / std).astype(np.float32)
    return mean, std, norm


def _l2_normalize_rows(mat):
    norms = np.linalg.norm(mat, axis=1, keepdims=True)
    norms[norms < 1e-8] = 1.0
    return (mat / norms).astype(np.float32)


def _compute_nn_p95_thresholds(mat_dict):
    """
    Tính ngưỡng P95 khoảng cách láng giềng gần nhất (leave-one-out) trên 1.200 ảnh DB
    cho từng bộ đặc trưng × độ đo × chế độ cân bằng (bal/raw) — dùng cho OOD không hardcode.
    """
    thresholds = {}

    def _p95_euclid(X, unit_blocks=False):
        sq = np.sum(X * X, axis=1, keepdims=True)
        d2 = np.maximum(sq + sq.T - 2.0 * (X @ X.T), 0.0)
        d = np.sqrt(d2) if unit_blocks else (np.sqrt(d2) / np.sqrt(float(X.shape[1])))
        np.fill_diagonal(d, np.inf)
        nn = np.min(d, axis=1)
        return float(np.percentile(nn, 95)), float(np.median(nn))

    def _p95_cosine(X):
        Xn = _l2_normalize_rows(X)
        sim = np.clip(Xn @ Xn.T, -1.0, 1.0)
        d = 1.0 - sim
        np.fill_diagonal(d, np.inf)
        nn = np.min(d, axis=1)
        return float(np.percentile(nn, 95)), float(np.median(nn))

    def _p95_chisquare(H):
        n = H.shape[0]
        nn = np.empty(n, dtype=np.float32)
        for i in range(n):
            diff = H - H[i]
            denom = H + H[i] + 1e-8
            d = 0.5 * np.sum((diff * diff) / denom, axis=1)
            d[i] = np.inf
            nn[i] = np.min(d)
        return float(np.percentile(nn, 95)), float(np.median(nn))

    for key, (X, mode_tag, is_unit) in mat_dict["vectors"].items():
        p95_e, med_e = _p95_euclid(X, unit_blocks=is_unit)
        p95_c, med_c = _p95_cosine(X)
        thresholds[f"{key}:euclidean:{mode_tag}"] = {"p95": round(p95_e, 5), "median": round(med_e, 5)}
        thresholds[f"{key}:cosine:{mode_tag}"] = {"p95": round(p95_c, 5), "median": round(med_c, 5)}

    for hkey, H in mat_dict["histograms"].items():
        p95_chi, med_chi = _p95_chisquare(H)
        thresholds[f"{hkey}:chi_square"] = {"p95": round(p95_chi, 5), "median": round(med_chi, 5)}

    return thresholds


def rebuild_cache_from_db(db_path=DB_PATH, cache_path=CACHE_PATH):
    """Tái lập file cache chuẩn hóa Z-Score, Block L2-Norm, PCA 2D/3D/95% và ngưỡng OOD từ SQLite."""
    from src.search_engine import (
        IDX_COLOR,
        IDX_SHAPE,
        IDX_TEXTURE,
        DEFAULT_BLOCK_WEIGHTS,
        compose_block_weighted,
    )

    mats = database.get_all_feature_matrices(db_path)
    n = len(mats["leaf_ids"])
    if n == 0:
        raise RuntimeError("Database is empty; cannot build feature cache.")

    core_mean, core_std, core_norm = _zscore_fit(mats["core_16d"])
    lbp_mean, lbp_std, lbp_norm = _zscore_fit(mats["lbp_59d"])
    hog_mean, hog_std, hog_norm = _zscore_fit(mats["hog_1764d"])

    db_blocks = {
        "color": core_norm[:, IDX_COLOR],
        "shape": core_norm[:, IDX_SHAPE],
        "texture": core_norm[:, IDX_TEXTURE],
        "lbp": lbp_norm,
        "hog": hog_norm,
    }

    core_bal = compose_block_weighted(db_blocks, DEFAULT_BLOCK_WEIGHTS["core_16d"])
    ext_lbp_bal = compose_block_weighted(db_blocks, DEFAULT_BLOCK_WEIGHTS["ext_lbp_75d"])
    ext_hog_bal = compose_block_weighted(db_blocks, DEFAULT_BLOCK_WEIGHTS["ext_hog_1780d"])
    ext_full_bal = compose_block_weighted(db_blocks, DEFAULT_BLOCK_WEIGHTS["ext_pca_95"])

    ext_lbp_raw = np.hstack([core_norm, lbp_norm]).astype(np.float32)
    ext_hog_raw = np.hstack([core_norm, hog_norm]).astype(np.float32)

    # PCA trực quan hóa (2D/3D trên Bộ 2A cân bằng khối) & PCA nén 95% trên Bộ 2C cân bằng khối
    pca_vis = PCA(n_components=min(10, ext_lbp_bal.shape[1], n - 1), random_state=42)
    pca_vis_coords = pca_vis.fit_transform(ext_lbp_bal).astype(np.float32)
    pca_3d = pca_vis_coords[:, :3]
    database.update_pca_coords_batch(mats["leaf_ids"].tolist(), pca_3d, db_path=db_path)

    pca_95 = PCA(n_components=0.95, svd_solver="full", random_state=42)
    ext_pca_95 = pca_95.fit_transform(ext_full_bal).astype(np.float32)

    ood_thresholds = _compute_nn_p95_thresholds({
        "vectors": {
            "core_16d": (core_bal, "bal", True),
            "ext_lbp_75d": (ext_lbp_bal, "bal", True),
            "ext_hog_1780d": (ext_hog_bal, "bal", True),
            "ext_pca_95": (ext_pca_95, "bal", False),
        },
        "histograms": {
            "hue_hist_180d": mats["hue_hist_180d"],
            "rgb_hist_96d": mats["rgb_hist_96d"],
        },
    })
    raw_thresholds = _compute_nn_p95_thresholds({
        "vectors": {
            "core_16d": (core_norm, "raw", False),
            "ext_lbp_75d": (ext_lbp_raw, "raw", False),
            "ext_hog_1780d": (ext_hog_raw, "raw", False),
        },
        "histograms": {},
    })
    ood_thresholds.update(raw_thresholds)

    np.savez_compressed(
        cache_path,
        leaf_ids=mats["leaf_ids"],
        filenames=mats["filenames"],
        image_paths=mats["image_paths"],
        mask_paths=mats["mask_paths"],
        species_codes=mats["species_codes"],
        species_names_vi=mats["species_names_vi"],
        species_names_en=mats["species_names_en"],
        scientific_names=mats["scientific_names"],
        core_raw=mats["core_16d"],
        core_norm=core_norm,
        core_mean=core_mean,
        core_std=core_std,
        lbp_raw=mats["lbp_59d"],
        lbp_norm=lbp_norm,
        lbp_mean=lbp_mean,
        lbp_std=lbp_std,
        hog_raw=mats["hog_1764d"],
        hog_norm=hog_norm,
        hog_mean=hog_mean,
        hog_std=hog_std,
        hue_hist=mats["hue_hist_180d"],
        rgb_hist=mats["rgb_hist_96d"],
        pca_vis_coords=pca_3d,
        pca_vis_components=pca_vis.components_[:3].astype(np.float32),
        pca_vis_mean=pca_vis.mean_.astype(np.float32),
        pca_vis_evr=pca_vis.explained_variance_ratio_.astype(np.float32),
        ext_pca_95=ext_pca_95,
        pca_95_components=pca_95.components_.astype(np.float32),
        pca_95_mean=pca_95.mean_.astype(np.float32),
        pca_95_evr=pca_95.explained_variance_ratio_.astype(np.float32),
        ood_thresholds_json=np.array(json.dumps(ood_thresholds)),
    )
    return {
        "total_images": n,
        "pca_95_dims": int(ext_pca_95.shape[1]),
        "pca_vis_evr": [round(float(x), 4) for x in pca_vis.explained_variance_ratio_],
        "ood_thresholds": ood_thresholds,
    }


def run_benchmark(cache_path=CACHE_PATH, output_path=EVAL_JSON_PATH):
    """
    Chạy đánh giá định lượng thực tế (Precision@1, Precision@3, Precision@5, mAP@5)
    trên 40 ảnh truy vấn độc lập (data/test_queries) cho từng Bộ đặc trưng × Độ đo của Báo cáo.
    """
    if not os.path.exists(TEST_QUERIES_META):
        print(f"[Info] Test queries metadata not found at {TEST_QUERIES_META}; skipping benchmark.")
        return None

    from src.search_engine import LeafSearchEngine

    with open(TEST_QUERIES_META, "r", encoding="utf-8") as f:
        queries = json.load(f)

    engine = LeafSearchEngine(cache_file=cache_path)

    # Trích xuất đặc trưng một lần cho 40 ảnh query bằng BiRefNet_lite (fallback Otsu)
    print(f"\nRunning benchmark on {len(queries)} independent test queries...")
    q_feats = []
    for q in queries:
        q_path = os.path.join(PROJECT_ROOT, q["filepath"])
        code = EN_TO_CODE.get(q["category"].lower(), q["category"].upper()[:4])
        feat = extract_leaf_features(q_path, seg_method="birefnet")
        q_feats.append({"code": code, "filename": q["filename"], "feat": feat})

    configs = [
        ("core_16d", "euclidean", "balanced", "Bộ 1 — Core (16D) [Block L2]", "Euclidean"),
        ("core_16d", "manhattan", "balanced", "Bộ 1 — Core (16D) [Block L2]", "Manhattan"),
        ("core_16d", "cosine", "balanced", "Bộ 1 — Core (16D) [Block L2]", "Cosine"),
        ("ext_lbp_75d", "cosine", "balanced", "Bộ 2A — Core + LBP (75D) [Block L2]", "Cosine"),
        ("ext_lbp_75d", "euclidean", "balanced", "Bộ 2A — Core + LBP (75D) [Block L2]", "Euclidean"),
        ("ext_lbp_75d", "cosine", "raw_zscore", "Bộ 2A — Core + LBP (75D) [Z-Score thuần]", "Cosine"),
        ("ext_hog_1780d", "cosine", "balanced", "Bộ 2B — Core + HOG (1780D) [Block L2]", "Cosine"),
        ("ext_hog_1780d", "euclidean", "balanced", "Bộ 2B — Core + HOG (1780D) [Block L2]", "Euclidean"),
        ("ext_hog_1780d", "cosine", "raw_zscore", "Bộ 2B — Core + HOG (1780D) [Z-Score thuần]", "Cosine"),
        ("ext_pca_95", "cosine", "balanced", "Bộ 2C — Full + PCA (95% var) [Block L2]", "Cosine"),
        ("hue_hist_180d", "chi_square", "balanced", "Hue Histogram (180D)", "Chi-Square"),
        ("hue_hist_180d", "intersection", "balanced", "Hue Histogram (180D)", "Histogram Intersection"),
        ("rgb_hist_96d", "chi_square", "balanced", "RGB Histogram (96D)", "Chi-Square"),
    ]

    summary_rows = []
    per_species_best = {}
    best_map = -1.0

    for fset, metric, wmode, fset_label, metric_label in configs:
        p1_list, p3_list, p5_list, ap5_list = [], [], [], []
        species_hits = {}

        for item in q_feats:
            results, _ = engine.search_from_extracted(
                item["feat"], top_k=5, feature_set=fset, metric=metric, weight_mode=wmode, build_visuals=False
            )
            preds = [r["species_code"] for r in results]
            truth = item["code"]
            hits = [1 if p == truth else 0 for p in preds]

            p1_list.append(hits[0])
            p3_list.append(sum(hits[:3]) / 3.0)
            p5_list.append(sum(hits[:5]) / 5.0)

            num_rel, prec_sum = 0, 0.0
            for idx_k, h in enumerate(hits, 1):
                if h == 1:
                    num_rel += 1
                    prec_sum += num_rel / float(idx_k)
            ap5 = prec_sum / float(num_rel) if num_rel > 0 else 0.0
            ap5_list.append(ap5)

            species_hits.setdefault(truth, []).append(sum(hits[:5]) / 5.0)

        row = {
            "feature_set": fset,
            "feature_set_label": fset_label,
            "metric": metric,
            "metric_label": metric_label,
            "p_at_1": round(float(np.mean(p1_list) * 100.0), 2),
            "p_at_3": round(float(np.mean(p3_list) * 100.0), 2),
            "p_at_5": round(float(np.mean(p5_list) * 100.0), 2),
            "map_at_5": round(float(np.mean(ap5_list) * 100.0), 2),
        }
        summary_rows.append(row)
        print(f"  {fset_label:30s} | {metric_label:22s} | P@1={row['p_at_1']:5.1f}% | P@3={row['p_at_3']:5.1f}% | P@5={row['p_at_5']:5.1f}% | mAP@5={row['map_at_5']:5.1f}%")

        if row["map_at_5"] > best_map:
            best_map = row["map_at_5"]
            per_species_best = {
                "config": f"{fset_label} · {metric_label}",
                "scores": {
                    code: round(float(np.mean(vals) * 100.0), 2)
                    for code, vals in sorted(species_hits.items())
                },
            }

    cache_data = np.load(cache_path, allow_pickle=True)
    eval_payload = {
        "num_queries": len(q_feats),
        "num_db_images": int(len(cache_data["leaf_ids"])),
        "pca_95_dims": int(cache_data["ext_pca_95"].shape[1]),
        "pca_vis_evr": [round(float(x) * 100.0, 2) for x in cache_data["pca_vis_evr"]],
        "pca_vis_cumulative": [round(float(x) * 100.0, 2) for x in np.cumsum(cache_data["pca_vis_evr"])],
        "benchmarks": summary_rows,
        "best_per_species": per_species_best,
    }
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(eval_payload, f, ensure_ascii=False, indent=2)
    print(f"Saved evaluation results -> {output_path}")
    return eval_payload


def _generate_birefnet_masks_batch(items, batch_size=2, skip_recent_sec=900):
    """Tái tạo toàn bộ mặt nạ nhị phân bằng BiRefNet_lite theo batch nhỏ (vừa VRAM 8GB, FP16)."""
    import torch
    from PIL import Image
    from torchvision import transforms
    from src.feature_extractor import _get_birefnet_model, _largest_contour_from_mask

    now = time.time()
    pending = []
    for item in items:
        out_path = os.path.join(DATASET_DIR, item["Mask_Path"])
        if skip_recent_sec > 0 and os.path.exists(out_path) and (now - os.path.getmtime(out_path)) < skip_recent_sec:
            continue
        pending.append(item)

    if not pending:
        print("All 1200 masks were already freshly generated with BiRefNet_lite.", flush=True)
        return

    model, device, tf = _get_birefnet_model()
    use_amp = device == "cuda"
    total = len(pending)
    print(f"Generating {total} masks with BiRefNet_lite (device={device}, fp16={use_amp}, batch={batch_size})...", flush=True)
    t0 = time.time()

    for start in range(0, total, batch_size):
        chunk = pending[start:start + batch_size]
        tensors = []
        shapes = []
        mask_paths = []
        for item in chunk:
            img_abs = os.path.join(DATASET_DIR, item["Image_Path"])
            img_bgr = cv2.imread(img_abs)
            h, w = img_bgr.shape[:2]
            shapes.append((h, w))
            mask_paths.append(os.path.join(DATASET_DIR, item["Mask_Path"]))
            pil_img = Image.fromarray(cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB))
            tensors.append(tf(pil_img))

        batch_in = torch.stack(tensors, dim=0).to(device)
        with torch.no_grad():
            if use_amp:
                with torch.amp.autocast("cuda", dtype=torch.float16):
                    preds = model(batch_in)[-1].sigmoid().float().cpu()
            else:
                preds = model(batch_in)[-1].sigmoid().cpu()

        for pred, (h, w), out_path in zip(preds, shapes, mask_paths):
            pred_pil = transforms.ToPILImage()(pred.squeeze()).resize((w, h), Image.BILINEAR)
            bin_m = (np.array(pred_pil) > 128).astype(np.uint8) * 255
            clean_m, _ = _largest_contour_from_mask(bin_m, h, w)
            final_m = clean_m if clean_m is not None else bin_m
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            cv2.imwrite(out_path, final_m)

        done = min(start + batch_size, total)
        if done % 100 == 0 or done == total:
            dt = time.time() - t0
            print(f"  [BiRefNet Mask {done:4d}/{total}] {done * 100 // total:3d}% | {done / dt:.1f} img/s", flush=True)


def run_extraction(regen_masks=False):
    print("=" * 68)
    print("  CBLIR — NẠP 1.200 ẢNH CHUẨN HÓA (256×256) & TRÍCH XUẤT ĐẶC TRƯNG")
    print("=" * 68)

    if not os.path.exists(METADATA_JSON):
        raise FileNotFoundError(f"Missing metadata file: {METADATA_JSON}")

    os.makedirs(DB_DIR, exist_ok=True)
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
        print(f"Removed previous SQLite database at {DB_PATH}")

    database.init_db(DB_PATH)

    for code, info in SPECIES_CATALOG.items():
        database.upsert_species({
            "code": code,
            "name_vi": info[0],
            "name_en": info[1],
            "scientific_name": info[2],
            "family": info[3],
            "leaf_shape": info[4],
            "margin_type": info[5],
            "venation_type": info[6],
        }, db_path=DB_PATH)

    with open(METADATA_JSON, "r", encoding="utf-8") as f:
        metadata = json.load(f)

    if regen_masks:
        _generate_birefnet_masks_batch(metadata, batch_size=2)

    total = len(metadata)
    print(f"Ingesting {total} standardized leaves from dataset/processed/...\n")
    t0 = time.time()
    ok = 0

    for idx, item in enumerate(metadata, 1):
        img_abs = os.path.join(DATASET_DIR, item["Image_Path"])
        mask_rel = item.get("Mask_Path", "")
        mask_abs = os.path.join(DATASET_DIR, mask_rel) if mask_rel else ""
        pre_mask = cv2.imread(mask_abs, cv2.IMREAD_GRAYSCALE) if mask_abs and os.path.exists(mask_abs) else None

        feat = extract_leaf_features(img_abs, seg_method="otsu", provided_mask=pre_mask)
        database.insert_leaf_record(
            meta={
                "leaf_id": item["Leaf_ID"],
                "new_name": item["New_Name"],
                "original_name": item.get("Original_Name", item["New_Name"]),
                "species_code": item["Species_Code"],
                "source": "universe.roboflow.com/leaf-w2m9j/leaf-rhr7e",
                "width_px": item.get("Width_px", 256),
                "height_px": item.get("Height_px", 256),
                "file_format": item.get("File_Format", "JPEG"),
                "image_path": item["Image_Path"],
                "mask_path": mask_rel,
            },
            feat_res=feat,
            db_path=DB_PATH,
        )
        ok += 1
        if idx % 200 == 0 or idx == total:
            dt = time.time() - t0
            print(f"  [{idx:4d}/{total}] {idx * 100 // total:3d}% | {idx / dt:.1f} img/s")

    print(f"\nInserted {ok}/{total} leaves in {time.time() - t0:.1f}s.")
    print("Building Z-Score cache, PCA 2D/3D/95%, and OOD thresholds...")
    cache_info = rebuild_cache_from_db(DB_PATH, CACHE_PATH)
    print(f"Cache built: {cache_info['total_images']} leaves | PCA-95% dims = {cache_info['pca_95_dims']}")

    run_benchmark(CACHE_PATH, EVAL_JSON_PATH)
    print("=" * 68)


if __name__ == "__main__":
    run_extraction(regen_masks="--regen-masks" in sys.argv)
