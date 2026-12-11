"""
CLI Benchmark đầy đủ cho hệ thống CBLIR (40 ảnh truy vấn độc lập × 1.200 ảnh CSDL).

Bao gồm đầy đủ:
  - Bộ 1 (Core 16D): Euclidean, Manhattan, Cosine
  - Bộ 2A (Core + LBP 75D): Block L2 (Cosine, Euclidean, Manhattan) & Z-Score thuần (Cosine)
  - Bộ 2B (Core + HOG 1780D): Block L2 (Cosine, Euclidean, Manhattan) & Z-Score thuần (Cosine)
  - Bộ 2C-Raw (Full 1839D — KHÔNG PCA): Block L2 (Cosine, Euclidean, Manhattan) & Z-Score thuần (Cosine)
  - Bộ 2C (Full + PCA 95% — 225D): Block L2 (Cosine, Euclidean)
  - Hue Histogram (180D): Chi-Square, Histogram Intersection, Bhattacharyya
  - RGB Histogram (96D): Chi-Square, Histogram Intersection, Bhattacharyya

Ví dụ chạy CLI:
  .\\venv\\Scripts\\python.exe scripts\\benchmark.py
  .\\venv\\Scripts\\python.exe scripts\\benchmark.py --sort-by map
  .\\venv\\Scripts\\python.exe scripts\\benchmark.py --seg-method otsu --out db\\benchmark_full.json
"""

import argparse
import json
import os
import sys
import time
import numpy as np

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.feature_extractor import extract_leaf_features
from src.search_engine import (
    CACHE_FILE,
    DEFAULT_BLOCK_WEIGHTS,
    LeafSearchEngine,
    _compute_vector_distances,
    compose_block_weighted,
)

TEST_QUERIES_META = os.path.join(PROJECT_ROOT, "data", "test_queries_metadata.json")

EN_TO_CODE = {
    "apple": "APPL",
    "bell_pepper": "PEPP",
    "cherry": "CHER",
    "grape": "GRAP",
    "peach": "PEAC",
    "potato": "POTA",
    "strawberry": "STRA",
    "tomato": "TOMA",
}

BENCHMARK_CONFIGS = [
    # Bộ 1 — Core (16D)
    ("core_16d", "euclidean", "balanced", "Bộ 1 — Core (16D) [Block L2]", "Euclidean"),
    ("core_16d", "manhattan", "balanced", "Bộ 1 — Core (16D) [Block L2]", "Manhattan"),
    ("core_16d", "cosine", "balanced", "Bộ 1 — Core (16D) [Block L2]", "Cosine"),
    # Bộ 2A — Core + LBP (75D)
    ("ext_lbp_75d", "cosine", "balanced", "Bộ 2A — Core + LBP (75D) [Block L2]", "Cosine"),
    ("ext_lbp_75d", "euclidean", "balanced", "Bộ 2A — Core + LBP (75D) [Block L2]", "Euclidean"),
    ("ext_lbp_75d", "manhattan", "balanced", "Bộ 2A — Core + LBP (75D) [Block L2]", "Manhattan"),
    ("ext_lbp_75d", "cosine", "raw_zscore", "Bộ 2A — Core + LBP (75D) [Z-Score thuần]", "Cosine"),
    # Bộ 2B — Core + HOG (1780D)
    ("ext_hog_1780d", "cosine", "balanced", "Bộ 2B — Core + HOG (1780D) [Block L2]", "Cosine"),
    ("ext_hog_1780d", "euclidean", "balanced", "Bộ 2B — Core + HOG (1780D) [Block L2]", "Euclidean"),
    ("ext_hog_1780d", "manhattan", "balanced", "Bộ 2B — Core + HOG (1780D) [Block L2]", "Manhattan"),
    ("ext_hog_1780d", "cosine", "raw_zscore", "Bộ 2B — Core + HOG (1780D) [Z-Score thuần]", "Cosine"),
    # Bộ 2C-Raw — Full (1839D, KHÔNG PCA)
    ("ext_full_1839d", "cosine", "balanced", "Bộ 2C-Raw — Full (1839D, không PCA) [Block L2]", "Cosine"),
    ("ext_full_1839d", "euclidean", "balanced", "Bộ 2C-Raw — Full (1839D, không PCA) [Block L2]", "Euclidean"),
    ("ext_full_1839d", "manhattan", "balanced", "Bộ 2C-Raw — Full (1839D, không PCA) [Block L2]", "Manhattan"),
    ("ext_full_1839d", "cosine", "raw_zscore", "Bộ 2C-Raw — Full (1839D, không PCA) [Z-Score thuần]", "Cosine"),
    # Bộ 2C — Full + PCA (95% var)
    ("ext_pca_95", "cosine", "balanced", "Bộ 2C — Full + PCA (95% var) [Block L2]", "Cosine"),
    ("ext_pca_95", "euclidean", "balanced", "Bộ 2C — Full + PCA (95% var) [Block L2]", "Euclidean"),
    # Histogram màu (đầy đủ Chi-Square, Intersection, Bhattacharyya)
    ("hue_hist_180d", "chi_square", "balanced", "Hue Histogram (180D)", "Chi-Square"),
    ("hue_hist_180d", "intersection", "balanced", "Hue Histogram (180D)", "Histogram Intersection"),
    ("hue_hist_180d", "bhattacharyya", "balanced", "Hue Histogram (180D)", "Bhattacharyya"),
    ("rgb_hist_96d", "chi_square", "balanced", "RGB Histogram (96D)", "Chi-Square"),
    ("rgb_hist_96d", "intersection", "balanced", "RGB Histogram (96D)", "Histogram Intersection"),
    ("rgb_hist_96d", "bhattacharyya", "balanced", "RGB Histogram (96D)", "Bhattacharyya"),
]


def _search_full_no_pca(engine, db_mat, q_vec, metric, top_k, unit_blocks):
    dists, _ = _compute_vector_distances(db_mat, q_vec, metric, unit_blocks=unit_blocks)
    top_idx = np.argsort(dists)[:top_k]
    return [str(engine.species_codes[i]) for i in top_idx]


def _compute_query_metrics(preds, truth):
    hits = [1 if p == truth else 0 for p in preds]
    p1 = float(hits[0]) if len(hits) >= 1 else 0.0
    p3 = float(sum(hits[:3]) / min(3, len(hits))) if hits else 0.0
    p5 = float(sum(hits[:5]) / min(5, len(hits))) if hits else 0.0

    num_rel = 0
    prec_sum = 0.0
    for rank_idx, h in enumerate(hits[:5], 1):
        if h == 1:
            num_rel += 1
            prec_sum += num_rel / float(rank_idx)
    ap5 = prec_sum / float(num_rel) if num_rel > 0 else 0.0
    return p1, p3, p5, ap5


def run_cli_benchmark(cache_path=CACHE_FILE, seg_method="birefnet", top_k=5, sort_by="default", out_path=None):
    if not os.path.exists(TEST_QUERIES_META):
        raise FileNotFoundError(f"Không tìm thấy metadata truy vấn tại: {TEST_QUERIES_META}")

    with open(TEST_QUERIES_META, "r", encoding="utf-8") as f:
        queries = json.load(f)

    print(f"[CBLIR Benchmark] Loading feature cache: {cache_path}")
    engine = LeafSearchEngine(cache_file=cache_path)

    # Chuẩn bị sẵn ma trận Full 1839D (không PCA) cho cả Block L2 và Z-Score thuần
    db_full_bal = compose_block_weighted(engine.db_blocks, DEFAULT_BLOCK_WEIGHTS["ext_pca_95"])
    db_full_raw = np.hstack([engine.core_norm, engine.lbp_norm, engine.hog_norm]).astype(np.float32)

    print(f"[CBLIR Benchmark] Extracting features for {len(queries)} queries (seg_method={seg_method})...")
    t_ext0 = time.perf_counter()
    q_items = []
    for idx, q in enumerate(queries, 1):
        q_path = os.path.join(PROJECT_ROOT, q["filepath"])
        code = EN_TO_CODE.get(q["category"].lower(), q["category"].upper()[:4])
        feat = extract_leaf_features(q_path, seg_method=seg_method)
        norm_q = engine._normalize_query(feat)
        q_full_bal = compose_block_weighted(norm_q["blocks"], DEFAULT_BLOCK_WEIGHTS["ext_pca_95"])
        q_full_raw = np.concatenate([norm_q["core_norm"], norm_q["lbp_norm"], norm_q["hog_norm"]], axis=0)
        q_items.append({
            "code": code,
            "filename": q["filename"],
            "feat": feat,
            "q_full_bal": q_full_bal,
            "q_full_raw": q_full_raw,
        })
        if idx % 10 == 0 or idx == len(queries):
            print(f"  -> Extracted {idx}/{len(queries)} queries ({time.perf_counter() - t_ext0:.1f}s)")

    dim_map = {
        "core_16d": 16,
        "ext_lbp_75d": 75,
        "ext_hog_1780d": 1780,
        "ext_full_1839d": int(db_full_bal.shape[1]),
        "ext_pca_95": int(engine.ext_pca_95.shape[1]),
        "hue_hist_180d": 180,
        "rgb_hist_96d": 96,
    }

    rows = []
    best_row = None
    best_species_scores = {}

    for fset, metric, wmode, fset_label, metric_label in BENCHMARK_CONFIGS:
        p1_list, p3_list, p5_list, ap5_list, lat_ms_list = [], [], [], [], []
        species_metrics = {}

        for item in q_items:
            t0 = time.perf_counter()
            if fset == "ext_full_1839d":
                if wmode == "balanced":
                    preds = _search_full_no_pca(engine, db_full_bal, item["q_full_bal"], metric, top_k, unit_blocks=True)
                else:
                    preds = _search_full_no_pca(engine, db_full_raw, item["q_full_raw"], metric, top_k, unit_blocks=False)
            else:
                results, _ = engine.search_from_extracted(
                    item["feat"], top_k=top_k, feature_set=fset, metric=metric, weight_mode=wmode, build_visuals=False
                )
                preds = [r["species_code"] for r in results]
            lat_ms_list.append((time.perf_counter() - t0) * 1000.0)

            p1, p3, p5, ap5 = _compute_query_metrics(preds, item["code"])
            p1_list.append(p1)
            p3_list.append(p3)
            p5_list.append(p5)
            ap5_list.append(ap5)
            sp_bucket = species_metrics.setdefault(
                item["code"], {"p1": [], "p3": [], "p5": [], "ap5": []}
            )
            sp_bucket["p1"].append(p1)
            sp_bucket["p3"].append(p3)
            sp_bucket["p5"].append(p5)
            sp_bucket["ap5"].append(ap5)

        per_species = {
            code: {
                "num_queries": len(b["p1"]),
                "p_at_1": round(float(np.mean(b["p1"]) * 100.0), 2),
                "p_at_3": round(float(np.mean(b["p3"]) * 100.0), 2),
                "p_at_5": round(float(np.mean(b["p5"]) * 100.0), 2),
                "map_at_5": round(float(np.mean(b["ap5"]) * 100.0), 2),
            }
            for code, b in sorted(species_metrics.items())
        }

        row = {
            "feature_set": fset,
            "weight_mode": wmode,
            "feature_set_label": fset_label,
            "metric": metric,
            "metric_label": metric_label,
            "dim": dim_map[fset],
            "p_at_1": round(float(np.mean(p1_list) * 100.0), 2),
            "p_at_3": round(float(np.mean(p3_list) * 100.0), 2),
            "p_at_5": round(float(np.mean(p5_list) * 100.0), 2),
            "map_at_5": round(float(np.mean(ap5_list) * 100.0), 2),
            "avg_search_ms": round(float(np.mean(lat_ms_list)), 3),
            "per_species": per_species,
        }
        rows.append(row)

        if best_row is None or row["map_at_5"] > best_row["map_at_5"]:
            best_row = row
            best_species_scores = {
                code: vals["p_at_5"]
                for code, vals in per_species.items()
            }

    display_rows = list(rows)
    if sort_by == "map":
        display_rows.sort(key=lambda r: (r["map_at_5"], r["p_at_1"]), reverse=True)
    elif sort_by == "p1":
        display_rows.sort(key=lambda r: (r["p_at_1"], r["map_at_5"]), reverse=True)
    elif sort_by == "latency":
        display_rows.sort(key=lambda r: r["avg_search_ms"])

    header = (
        f"{'#':>2} | {'Bộ đặc trưng':<50} | {'Độ đo':<22} | {'Dim':>4} | "
        f"{'P@1':>7} | {'P@3':>7} | {'P@5':>7} | {'mAP@5':>7} | {'ms/q':>7}"
    )
    sep = "-" * len(header)
    print("\n" + sep)
    print(header)
    print(sep)
    for i, r in enumerate(display_rows, 1):
        mark = " *" if r is best_row else ""
        print(
            f"{i:>2} | {r['feature_set_label']:<50} | {r['metric_label']:<22} | {r['dim']:>4} | "
            f"{r['p_at_1']:>6.2f}% | {r['p_at_3']:>6.2f}% | {r['p_at_5']:>6.2f}% | "
            f"{r['map_at_5']:>6.2f}% | {r['avg_search_ms']:>6.3f}{mark}"
        )
    print(sep)

    # Đối chiếu nhanh Full không PCA vs Full + PCA (Cosine, Block L2)
    raw_cos = next((r for r in rows if r["feature_set"] == "ext_full_1839d" and r["weight_mode"] == "balanced" and r["metric"] == "cosine"), None)
    pca_cos = next((r for r in rows if r["feature_set"] == "ext_pca_95" and r["metric"] == "cosine"), None)
    if raw_cos and pca_cos:
        dim_drop = (1.0 - pca_cos["dim"] / float(raw_cos["dim"])) * 100.0
        print("\n[So sánh trực tiếp Full không PCA vs Full + PCA (Cosine, Block L2)]")
        print(f"  - Full 1839D (không PCA): P@1={raw_cos['p_at_1']:.2f}%, P@5={raw_cos['p_at_5']:.2f}%, mAP@5={raw_cos['map_at_5']:.2f}%, {raw_cos['avg_search_ms']:.3f} ms/query")
        print(f"  - Full + PCA ({pca_cos['dim']}D):      P@1={pca_cos['p_at_1']:.2f}%, P@5={pca_cos['p_at_5']:.2f}%, mAP@5={pca_cos['map_at_5']:.2f}%, {pca_cos['avg_search_ms']:.3f} ms/query (giảm {dim_drop:.1f}% số chiều)")

    print(f"\n[Cấu hình cao nhất] {best_row['feature_set_label']} · {best_row['metric_label']} (mAP@5 = {best_row['map_at_5']:.2f}%)")
    print("  P@5 theo loài:", " | ".join(f"{k}={v:.1f}%" for k, v in best_species_scores.items()))

    cache_data = np.load(cache_path, allow_pickle=True)
    payload = {
        "num_queries": len(q_items),
        "num_db_images": int(len(engine.leaf_ids)),
        "seg_method": seg_method,
        "pca_95_dims": dim_map["ext_pca_95"],
        "pca_vis_evr": [round(float(x) * 100.0, 2) for x in cache_data["pca_vis_evr"]],
        "pca_vis_cumulative": [round(float(x) * 100.0, 2) for x in np.cumsum(cache_data["pca_vis_evr"])],
        "benchmarks": rows,
        "best_per_species": {
            "config": f"{best_row['feature_set_label']} · {best_row['metric_label']}",
            "scores": best_species_scores,
        },
    }

    if out_path:
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        print(f"\nSaved full benchmark JSON -> {out_path}")

    return payload


def main():
    parser = argparse.ArgumentParser(description="Chạy CLI Benchmark đầy đủ (gồm Full không PCA & Bhattacharyya).")
    parser.add_argument("--cache", default=CACHE_FILE, help="Đường dẫn file feature_cache.npz")
    parser.add_argument("--seg-method", default="birefnet", choices=["birefnet", "otsu"], help="Thuật toán tách nền cho 40 ảnh query")
    parser.add_argument("--top-k", type=int, default=5, help="Top-K đánh giá (mặc định 5)")
    parser.add_argument("--sort-by", default="default", choices=["default", "map", "p1", "latency"], help="Sắp xếp bảng kết quả")
    parser.add_argument("--out", default=None, help="Đường dẫn lưu JSON kết quả (tùy chọn)")
    args = parser.parse_args()

    run_cli_benchmark(
        cache_path=args.cache,
        seg_method=args.seg_method,
        top_k=args.top_k,
        sort_by=args.sort_by,
        out_path=args.out,
    )


if __name__ == "__main__":
    main()
