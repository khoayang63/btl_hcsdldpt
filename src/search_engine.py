"""
src/search_engine.py — Bộ máy truy vấn ảnh lá cây tương đồng Top-K chuẩn Báo cáo CBLIR

Hỗ trợ đầy đủ các bộ đặc trưng & độ đo theo Báo cáo (Mục 3.1–3.4 & Kết luận):
  - Bộ 1: Core Handcrafted (16D) [Color 6D + Shape 4D + Texture GLCM 6D]
  - Bộ 2A: Extended LBP (75D) [Core 16D + Uniform LBP 59D]
  - Bộ 2B: Extended HOG (1780D) [Core 16D + HOG 1764D]
  - Bộ 2C: Full Extended chiếu PCA (giữ 95% phương sai trên ma trận cân bằng khối)
  - Hue Histogram (180D) & RGB Histogram (96D)

Nâng cấp thuật toán:
  - Chuẩn hóa góc xoay trục chính phiến lá về 0° (Orientation Alignment) + trả ảnh Trước/Sau xoay.
  - Cân bằng trọng số theo khối bằng Block L2-Normalization (nhân √w_k cho Cosine/L2, tuyến tính w_k cho L1)
    kèm tùy chọn chuyển đổi sang Z-Score thuần (không cân bằng) hoặc Preset / Custom Slider.
  - Phát hiện loài ngoài CSDL (OOD) theo ngưỡng P95 thực nghiệm.
"""

import os
import json
import base64
from collections import Counter
import cv2
import numpy as np
from skimage.feature import graycomatrix, hog

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE_FILE = os.path.join(PROJECT_ROOT, "db", "feature_cache.npz")

from src.feature_extractor import (
    extract_leaf_features,
    CORE_FEATURE_NAMES,
    CORE_FEATURE_LABELS,
)

# Ánh xạ nhóm chỉ số trong Bộ 1 (16D)
IDX_COLOR = slice(0, 6)
IDX_SHAPE = slice(6, 10)
IDX_TEXTURE = slice(10, 16)

# Cấu hình trọng số khối mặc định tập trung tại 1 nguồn duy nhất (No Hardcoding rải rác)
DEFAULT_BLOCK_WEIGHTS = {
    "core_16d": {"shape": 0.45, "texture": 0.35, "color": 0.20},
    "ext_lbp_75d": {"shape": 0.30, "texture": 0.20, "color": 0.15, "lbp": 0.35},
    "ext_hog_1780d": {"shape": 0.25, "texture": 0.20, "color": 0.15, "hog": 0.40},
    "ext_pca_95": {"shape": 0.20, "texture": 0.15, "color": 0.10, "lbp": 0.25, "hog": 0.30},
}

BLOCK_META = {
    "shape": {"label": "Shape (4D)", "dims": 4, "color_token": "--chart-1"},
    "texture": {"label": "GLCM (6D)", "dims": 6, "color_token": "--chart-2"},
    "color": {"label": "Color HSV (6D)", "dims": 6, "color_token": "--chart-3"},
    "lbp": {"label": "Uniform LBP (59D)", "dims": 59, "color_token": "--chart-5"},
    "hog": {"label": "HOG (1764D)", "dims": 1764, "color_token": "--chart-6"},
}

WEIGHT_MODE_LABELS = {
    "balanced": "Cân bằng theo khối (Block L2-Norm)",
    "raw_zscore": "Z-Score thuần (Không cân bằng)",
    "shape_priority": "Ưu tiên Hình dạng",
    "texture_priority": "Ưu tiên Kết cấu",
    "color_priority": "Ưu tiên Màu sắc",
    "custom": "Tùy chỉnh Slider",
}

FEATURE_SET_META = {
    "core_16d": {"label": "Bộ 1 — Core Handcrafted (16D)", "dim": 16, "kind": "vector"},
    "ext_lbp_75d": {"label": "Bộ 2A — Core + Uniform LBP (75D)", "dim": 75, "kind": "vector"},
    "ext_hog_1780d": {"label": "Bộ 2B — Core + HOG (1780D)", "dim": 1780, "kind": "vector"},
    "ext_pca_95": {"label": "Bộ 2C — Full + PCA (95% phương sai)", "dim": None, "kind": "vector"},
    "hue_hist_180d": {"label": "Hue Histogram (180D)", "dim": 180, "kind": "histogram"},
    "rgb_hist_96d": {"label": "RGB Histogram (96D)", "dim": 96, "kind": "histogram"},
}

METRIC_LABELS = {
    "euclidean": "Khoảng cách Euclidean (L2)",
    "manhattan": "Khoảng cách Manhattan (L1)",
    "cosine": "Độ tương đồng Cosine",
    "chi_square": "Khoảng cách Chi-Square (χ²)",
    "intersection": "Histogram Intersection",
    "bhattacharyya": "Khoảng cách Bhattacharyya",
}


def l2_normalize_block(mat_or_vec):
    """Chuẩn hóa L2 theo từng hàng sao cho chuẩn Euclidean của mọi khối đều bằng 1.0."""
    arr = np.asarray(mat_or_vec, dtype=np.float32)
    if arr.ndim == 1:
        norm = float(np.linalg.norm(arr))
        return (arr / norm).astype(np.float32) if norm > 1e-8 else arr.copy()
    norms = np.linalg.norm(arr, axis=1, keepdims=True)
    norms[norms < 1e-8] = 1.0
    return (arr / norms).astype(np.float32)


def normalize_weight_dict(weights, keys):
    """Chuẩn hóa bộ trọng số về tổng = 1.0 trên đúng các khối thuộc bộ đặc trưng."""
    clean = {k: max(0.0, float(weights.get(k, 0.0))) for k in keys}
    total = sum(clean.values())
    if total <= 1e-9:
        eq = 1.0 / float(len(keys))
        return {k: eq for k in keys}
    return {k: v / total for k, v in clean.items()}


def resolve_block_weights(feature_set, weight_mode="balanced", custom_weights=None):
    """Suy ra trọng số chuẩn hóa cho các khối dựa trên bộ đặc trưng và chế độ trọng số."""
    if feature_set not in DEFAULT_BLOCK_WEIGHTS:
        return None
    defaults = DEFAULT_BLOCK_WEIGHTS[feature_set]
    keys = list(defaults.keys())

    if weight_mode == "custom" and custom_weights:
        return normalize_weight_dict(custom_weights, keys)
    if weight_mode == "shape_priority":
        presets = {
            "core_16d": {"shape": 0.80, "texture": 0.15, "color": 0.05},
            "ext_lbp_75d": {"shape": 0.65, "texture": 0.15, "color": 0.05, "lbp": 0.15},
            "ext_hog_1780d": {"shape": 0.35, "texture": 0.10, "color": 0.05, "hog": 0.50},
            "ext_pca_95": defaults,
        }
        return normalize_weight_dict(presets[feature_set], keys)
    if weight_mode == "texture_priority":
        presets = {
            "core_16d": {"shape": 0.15, "texture": 0.80, "color": 0.05},
            "ext_lbp_75d": {"shape": 0.10, "texture": 0.35, "color": 0.05, "lbp": 0.50},
            "ext_hog_1780d": {"shape": 0.15, "texture": 0.55, "color": 0.10, "hog": 0.20},
            "ext_pca_95": defaults,
        }
        return normalize_weight_dict(presets[feature_set], keys)
    if weight_mode == "color_priority":
        presets = {
            "core_16d": {"shape": 0.15, "texture": 0.15, "color": 0.70},
            "ext_lbp_75d": {"shape": 0.15, "texture": 0.10, "color": 0.60, "lbp": 0.15},
            "ext_hog_1780d": {"shape": 0.15, "texture": 0.10, "color": 0.60, "hog": 0.15},
            "ext_pca_95": defaults,
        }
        return normalize_weight_dict(presets[feature_set], keys)
    return normalize_weight_dict(defaults, keys)


def compose_block_weighted(blocks, weights):
    """
    Ghép các khối đã chuẩn hóa L2 = 1.0 với hệ số √w_k:
      f = [√w_1 · f̂_1, √w_2 · f̂_2, ...]
    Bảo đảm đóng góp vào Cosine Similarity và bình phương Euclidean đúng bằng w_k.
    """
    parts = []
    for key, w in weights.items():
        unit_block = l2_normalize_block(blocks[key])
        parts.append(unit_block * np.sqrt(float(w)))
    axis = 0 if parts[0].ndim == 1 else 1
    return np.concatenate(parts, axis=axis).astype(np.float32)


def _encode_png_b64(img_bgr):
    _, buf = cv2.imencode(".png", img_bgr)
    return base64.b64encode(buf).decode("utf-8")


def draw_shape_overlay(img_bgr, contour):
    """Vẽ Contour, Convex Hull, Bounding Rect và Fitted Ellipse."""
    vis = img_bgr.copy()
    hull = cv2.convexHull(contour)
    cv2.drawContours(vis, [hull], -1, (70, 90, 240), 2)
    cv2.drawContours(vis, [contour], -1, (40, 210, 120), 2)
    bx, by, bw, bh = cv2.boundingRect(contour)
    cv2.rectangle(vis, (bx, by), (bx + bw, by + bh), (235, 195, 50), 2)
    if len(contour) >= 5:
        try:
            cv2.ellipse(vis, cv2.fitEllipse(contour), (220, 90, 220), 2)
        except Exception:
            pass
    return vis


def build_leaf_visuals(feat_res):
    """Sinh đầy đủ ảnh trực quan trung gian & biểu đồ đặc trưng cho 1 ảnh lá đã trích rút."""
    orig_bgr = feat_res["normalized_bgr"]
    mask = feat_res["mask"]
    contour = feat_res["contour"]
    fdict = feat_res["features_dict"]

    # 1. Contour overlay
    vis_contour = orig_bgr.copy()
    cv2.drawContours(vis_contour, [contour], -1, (0, 220, 120), 2)

    # 2. Masked crop
    vis_masked = cv2.bitwise_and(orig_bgr, orig_bgr, mask=mask)

    # 3. Shape overlay
    vis_shape = draw_shape_overlay(orig_bgr, contour)

    # 4. Hue heatmap
    hsv_img = cv2.cvtColor(orig_bgr, cv2.COLOR_BGR2HSV)
    hue_colored = cv2.applyColorMap((hsv_img[:, :, 0] * 1.4).clip(0, 255).astype(np.uint8), cv2.COLORMAP_HSV)
    vis_hue = cv2.bitwise_and(hue_colored, hue_colored, mask=mask)

    # 5. GLCM heatmap (loại cặp nền (0,0) & log-scale)
    gray_full = cv2.cvtColor(orig_bgr, cv2.COLOR_BGR2GRAY)
    gray_leaf = cv2.bitwise_and(gray_full, gray_full, mask=mask)
    gray_q = (gray_leaf // 8).astype(np.uint8)
    glcm_mat = graycomatrix(
        gray_q, distances=[1, 3], angles=[0, np.pi / 4, np.pi / 2, 3 * np.pi / 4],
        levels=32, symmetric=True, normed=True,
    ).mean(axis=(2, 3))
    glcm_vis_mat = glcm_mat.copy()
    glcm_vis_mat[0, :] = 0.0
    glcm_vis_mat[:, 0] = 0.0
    glcm_log = np.log1p(glcm_vis_mat * 1000.0)
    glcm_norm = (glcm_log / (glcm_log.max() + 1e-10) * 255.0).astype(np.uint8)
    vis_glcm = cv2.applyColorMap(
        cv2.resize(glcm_norm, (256, 256), interpolation=cv2.INTER_NEAREST), cv2.COLORMAP_INFERNO
    )

    # 6. LBP texture map
    lbp_map = feat_res["lbp_map"]
    lbp_scaled = np.clip((lbp_map / max(float(lbp_map.max()), 1.0)) * 255.0, 0, 255).astype(np.uint8)
    lbp_cm = cv2.applyColorMap(lbp_scaled, cv2.COLORMAP_VIRIDIS)
    vis_lbp = cv2.bitwise_and(lbp_cm, lbp_cm, mask=mask)

    # 7. HOG overlay
    _, hog_img = hog(gray_leaf, orientations=9, pixels_per_cell=(16, 16), cells_per_block=(2, 2), visualize=True)
    vis_hog = cv2.applyColorMap(
        (hog_img / (hog_img.max() + 1e-10) * 255).astype(np.uint8), cv2.COLORMAP_INFERNO
    )

    # 8. Color swatch hex
    swatch_hsv = np.array(
        [[[int(fdict["color"]["h_mean"]), int(fdict["color"]["s_mean"]), int(fdict["color"]["v_mean"])]]],
        dtype=np.uint8,
    )
    swatch_bgr = cv2.cvtColor(swatch_hsv, cv2.COLOR_HSV2BGR)
    swatch_hex = "#{:02x}{:02x}{:02x}".format(
        int(swatch_bgr[0, 0, 2]), int(swatch_bgr[0, 0, 1]), int(swatch_bgr[0, 0, 0])
    )

    # 9. Radar chart values (7 chỉ số cốt lõi thuộc Bộ 1)
    radar = {
        "labels": ["Circularity", "Solidity", "Aspect Ratio", "Extent", "Hue", "GLCM Contrast", "Homogeneity"],
        "values": [
            round(min(fdict["shape"]["circularity"], 1.0), 4),
            round(min(fdict["shape"]["solidity"], 1.0), 4),
            round(min(fdict["shape"]["aspect_ratio"] / 2.0, 1.0), 4),
            round(min(fdict["shape"]["extent"], 1.0), 4),
            round(fdict["color"]["h_mean"] / 180.0, 4),
            round(min(fdict["texture"]["glcm_contrast"] / 15.0, 1.0), 4),
            round(min(fdict["texture"]["glcm_homogeneity"], 1.0), 4),
        ],
    }

    rgb_96 = feat_res["rgb_hist_96d"]
    rgb_hist_channels = {
        "r": [round(float(x), 5) for x in rgb_96[0:32]],
        "g": [round(float(x), 5) for x in rgb_96[32:64]],
        "b": [round(float(x), 5) for x in rgb_96[64:96]],
    }

    return {
        "visuals": {
            "normalized": _encode_png_b64(orig_bgr),
            "mask": _encode_png_b64(mask),
            "contour": _encode_png_b64(vis_contour),
            "masked_crop": _encode_png_b64(vis_masked),
            "shape_overlay": _encode_png_b64(vis_shape),
            "hue_heatmap": _encode_png_b64(vis_hue),
            "glcm_heatmap": _encode_png_b64(vis_glcm),
            "lbp_map": _encode_png_b64(vis_lbp),
            "hog_overlay": _encode_png_b64(vis_hog),
        },
        "color_swatch_hex": swatch_hex,
        "radar": radar,
        "rgb_hist_channels": rgb_hist_channels,
        "hue_hist_180d": [round(float(x), 5) for x in feat_res["hue_hist_180d"]],
        "lbp_59d": [round(float(x), 5) for x in feat_res["lbp_59d"]],
    }


def _compute_vector_distances(db_mat, q_vec, metric, unit_blocks=False):
    """Tính khoảng cách và % tương đồng [0, 100] cho đặc trưng dạng vector."""
    dim = float(db_mat.shape[1])
    if metric == "manhattan":
        dists = np.sum(np.abs(db_mat - q_vec), axis=1) / dim
        sims = 100.0 * np.exp(-dists / 1.2)
    elif metric == "cosine":
        db_norms = np.linalg.norm(db_mat, axis=1)
        db_norms[db_norms < 1e-8] = 1.0
        q_norm = float(np.linalg.norm(q_vec))
        if q_norm < 1e-8:
            q_norm = 1.0
        cos_sim = np.clip((db_mat @ q_vec) / (db_norms * q_norm), -1.0, 1.0)
        dists = 1.0 - cos_sim
        sims = np.clip(cos_sim * 100.0, 0.0, 100.0)
    else:  # euclidean
        if unit_blocks:
            # Vector ghép từ các khối chuẩn L2=1 có độ dài = 1 → khoảng cách L2 nằm trong [0, 2]
            dists = np.linalg.norm(db_mat - q_vec, axis=1)
            sims = 100.0 * np.exp(-dists / 1.1)
        else:
            dists = np.linalg.norm(db_mat - q_vec, axis=1) / np.sqrt(dim)
            sims = 100.0 * np.exp(-dists / 1.5)
    return dists.astype(np.float32), np.clip(sims, 0.0, 100.0).astype(np.float32)


def _compute_block_manhattan(db_blocks, q_blocks, weights):
    """Tổng có trọng số tuyến tính w_k cho khoảng cách Manhattan chuẩn hóa theo từng khối."""
    total = np.zeros(db_blocks[next(iter(weights))].shape[0], dtype=np.float32)
    for k, w in weights.items():
        u_db = l2_normalize_block(db_blocks[k])
        u_q = l2_normalize_block(q_blocks[k])
        d_k = np.sum(np.abs(u_db - u_q), axis=1) / np.sqrt(float(u_db.shape[1]))
        total += float(w) * d_k
    sims = np.clip(100.0 * np.exp(-total / 0.9), 0.0, 100.0)
    return total.astype(np.float32), sims.astype(np.float32)


def _compute_histogram_distances(db_hist, q_hist, metric):
    """Tính khoảng cách & phần trăm tương đồng cho Hue / RGB Histogram (Mục 3.1.1)."""
    if metric == "intersection":
        inter = np.sum(np.minimum(db_hist, q_hist), axis=1)
        dists = np.clip(1.0 - inter, 0.0, 1.0)
        sims = np.clip(inter * 100.0, 0.0, 100.0)
    elif metric == "bhattacharyya":
        bc = np.clip(np.sum(np.sqrt(np.maximum(db_hist * q_hist, 0.0)), axis=1), 0.0, 1.0)
        dists = np.sqrt(np.maximum(1.0 - bc, 0.0))
        sims = bc * 100.0
    elif metric == "cosine":
        return _compute_vector_distances(db_hist, q_hist, "cosine")
    elif metric == "euclidean":
        return _compute_vector_distances(db_hist, q_hist, "euclidean")
    else:  # chi_square
        diff = db_hist - q_hist
        denom = db_hist + q_hist + 1e-8
        dists = 0.5 * np.sum((diff * diff) / denom, axis=1)
        sims = 100.0 * np.exp(-dists / 0.45)
    return dists.astype(np.float32), np.clip(sims, 0.0, 100.0).astype(np.float32)


class LeafSearchEngine:
    def __init__(self, cache_file=CACHE_FILE):
        self.cache_file = cache_file
        self.reload()

    def reload(self):
        if not os.path.exists(self.cache_file):
            raise FileNotFoundError(
                f"Feature cache not found at {self.cache_file}. Run extract_features.py first."
            )
        data = np.load(self.cache_file, allow_pickle=True)
        self.leaf_ids = data["leaf_ids"]
        self.filenames = data["filenames"]
        self.image_paths = data["image_paths"]
        self.mask_paths = data["mask_paths"]
        self.species_codes = data["species_codes"]
        self.species_names_vi = data["species_names_vi"]
        self.species_names_en = data["species_names_en"]
        self.scientific_names = data["scientific_names"]

        self.core_raw = data["core_raw"]
        self.core_norm = data["core_norm"]
        self.core_mean = data["core_mean"]
        self.core_std = data["core_std"]

        self.lbp_raw = data["lbp_raw"]
        self.lbp_norm = data["lbp_norm"]
        self.lbp_mean = data["lbp_mean"]
        self.lbp_std = data["lbp_std"]

        self.hog_raw = data["hog_raw"]
        self.hog_norm = data["hog_norm"]
        self.hog_mean = data["hog_mean"]
        self.hog_std = data["hog_std"]

        self.hue_hist = data["hue_hist"]
        self.rgb_hist = data["rgb_hist"]

        self.pca_vis_coords = data["pca_vis_coords"]
        self.pca_vis_components = data["pca_vis_components"]
        self.pca_vis_mean = data["pca_vis_mean"]
        self.pca_vis_evr = data["pca_vis_evr"]

        self.ext_pca_95 = data["ext_pca_95"]
        self.pca_95_components = data["pca_95_components"]
        self.pca_95_mean = data["pca_95_mean"]
        self.pca_95_evr = data["pca_95_evr"]

        # Các khối Z-Score tách riêng để ghép cân bằng L2 theo thời gian thực
        self.db_blocks = {
            "color": self.core_norm[:, IDX_COLOR],
            "shape": self.core_norm[:, IDX_SHAPE],
            "texture": self.core_norm[:, IDX_TEXTURE],
            "lbp": self.lbp_norm,
            "hog": self.hog_norm,
        }
        self.ext_lbp_raw_norm = np.hstack([self.core_norm, self.lbp_norm]).astype(np.float32)
        self.ext_hog_raw_norm = np.hstack([self.core_norm, self.hog_norm]).astype(np.float32)

        raw_thresh = str(data["ood_thresholds_json"].item())
        self.ood_thresholds = json.loads(raw_thresh)

    def _normalize_query(self, feat_res):
        core_q = ((feat_res["core_16d"] - self.core_mean) / self.core_std).astype(np.float32)
        lbp_q = ((feat_res["lbp_59d"] - self.lbp_mean) / self.lbp_std).astype(np.float32)
        hog_q = ((feat_res["hog_1764d"] - self.hog_mean) / self.hog_std).astype(np.float32)
        q_blocks = {
            "color": core_q[IDX_COLOR],
            "shape": core_q[IDX_SHAPE],
            "texture": core_q[IDX_TEXTURE],
            "lbp": lbp_q,
            "hog": hog_q,
        }
        ext_lbp_bal = compose_block_weighted(q_blocks, DEFAULT_BLOCK_WEIGHTS["ext_lbp_75d"])
        ext_full_bal = compose_block_weighted(q_blocks, DEFAULT_BLOCK_WEIGHTS["ext_pca_95"])
        pca_vis_q = ((ext_lbp_bal - self.pca_vis_mean) @ self.pca_vis_components.T).astype(np.float32)
        pca_95_q = ((ext_full_bal - self.pca_95_mean) @ self.pca_95_components.T).astype(np.float32)
        return {
            "core_norm": core_q,
            "lbp_norm": lbp_q,
            "hog_norm": hog_q,
            "blocks": q_blocks,
            "ext_lbp_raw": np.concatenate([core_q, lbp_q], axis=0),
            "ext_hog_raw": np.concatenate([core_q, hog_q], axis=0),
            "pca_vis_3d": pca_vis_q,
            "pca_95": pca_95_q,
        }

    def _build_weight_info(self, feature_set, weight_mode, active_weights):
        """Tạo metadata minh bạch về tỷ trọng khối thực tế vs tỷ trọng theo số chiều thô."""
        if feature_set not in DEFAULT_BLOCK_WEIGHTS:
            return {
                "mode": "histogram",
                "mode_label": "Phân bố Histogram L1",
                "is_block_balanced": False,
                "blocks": [],
            }
        keys = list(DEFAULT_BLOCK_WEIGHTS[feature_set].keys())
        total_dims = sum(BLOCK_META[k]["dims"] for k in keys)
        is_balanced = weight_mode != "raw_zscore"
        blocks_info = []
        for k in keys:
            meta = BLOCK_META[k]
            raw_pct = round(meta["dims"] * 100.0 / float(total_dims), 1)
            eff_pct = round(active_weights[k] * 100.0, 1) if (is_balanced and active_weights) else raw_pct
            blocks_info.append({
                "key": k,
                "label": meta["label"],
                "dims": meta["dims"],
                "weight_pct": eff_pct,
                "raw_dim_pct": raw_pct,
                "color_token": meta["color_token"],
            })
        return {
            "mode": weight_mode,
            "mode_label": WEIGHT_MODE_LABELS.get(weight_mode, weight_mode),
            "is_block_balanced": is_balanced,
            "blocks": blocks_info,
        }

    def _assess_ood(
        self,
        feature_set,
        metric,
        weight_mode,
        top1_dist,
        core_raw_euc_min,
        top_species_codes,
    ):
        """Đánh giá loài đã biết vs khả năng loài ngoài CSDL dựa trên ngưỡng P95 thực nghiệm."""
        mode_tag = "raw" if weight_mode == "raw_zscore" else "bal"
        thresh_entry = (
            self.ood_thresholds.get(f"{feature_set}:{metric}:{mode_tag}")
            or self.ood_thresholds.get(f"{feature_set}:{metric}")
        )
        ref_dist = float(top1_dist)
        if thresh_entry is None:
            thresh_entry = self.ood_thresholds.get("core_16d:euclidean:raw", {"p95": 1.0, "median": 0.4})
            ref_dist = float(core_raw_euc_min)

        p95 = max(float(thresh_entry["p95"]), 1e-6)
        median_d = max(float(thresh_entry["median"]), 1e-6)
        ratio = ref_dist / p95

        # Kiểm tra thêm biên độ Z-Score gốc (Core 16D chưa ép lên mặt cầu L2=1) để bắt chắc ngoại lai
        raw_entry = self.ood_thresholds.get("core_16d:euclidean:raw")
        if raw_entry is not None:
            raw_p95 = max(float(raw_entry["p95"]), 1e-6)
            raw_ratio = float(core_raw_euc_min) / raw_p95
            if raw_ratio > ratio:
                ratio = raw_ratio
                ref_dist = float(core_raw_euc_min)
                p95 = raw_p95
                median_d = max(float(raw_entry["median"]), 1e-6)

        counts = Counter(top_species_codes)
        top_code, top_cnt = counts.most_common(1)[0]
        consensus = top_cnt / float(len(top_species_codes)) if top_species_codes else 0.0

        if ratio > 1.25 or (ratio > 1.0 and consensus <= 0.4):
            status = "out_of_distribution"
            label = "Cảnh báo: Khả năng thuộc loài ngoài CSDL"
            explanation = (
                f"Khoảng cách gần nhất ({ref_dist:.4f}) vượt ngưỡng P95 nội bộ CSDL ({p95:.4f}, "
                f"tỷ lệ {ratio:.2f}×). Hệ thống hiển thị {len(top_species_codes)} mẫu lá có hình thái gần nhất."
            )
        elif ratio > 0.90 or consensus <= 0.4:
            status = "uncertain"
            label = "Độ tương đồng trung bình — Cần kiểm tra"
            explanation = (
                f"Khoảng cách gần nhất ({ref_dist:.4f}) tiệm cận ngưỡng P95 ({p95:.4f}) hoặc kết quả phân tán "
                f"({int(consensus * 100)}% đồng thuận). Có thể do biến dị sinh trưởng hoặc loài mới."
            )
        else:
            status = "known"
            label = "Khớp tin cậy với loài trong CSDL"
            explanation = (
                f"Khoảng cách gần nhất ({ref_dist:.4f}) nằm trong vùng chuẩn của CSDL "
                f"(trung vị {median_d:.4f} · P95 {p95:.4f}) với mức đồng thuận đạt {int(consensus * 100)}%."
            )

        confidence = float(np.clip((1.0 - min(ratio, 1.8) / 1.8) * 70.0 + consensus * 30.0, 5.0, 99.0))
        return {
            "status": status,
            "label": label,
            "explanation": explanation,
            "nearest_distance": round(ref_dist, 4),
            "threshold_p95": round(p95, 4),
            "threshold_median": round(median_d, 4),
            "distance_ratio": round(ratio, 3),
            "consensus_pct": round(consensus * 100.0, 1),
            "confidence_pct": round(confidence, 1),
            "predicted_species_code": top_code,
        }

    def search_from_extracted(
        self,
        feat_res,
        top_k=5,
        feature_set="ext_lbp_75d",
        metric="cosine",
        weight_mode="balanced",
        weights=None,
        build_visuals=True,
        exclude_leaf_id=None,
    ):
        """Thực hiện truy vấn Top-K từ dict đặc trưng đã trích xuất."""
        if feature_set not in FEATURE_SET_META:
            feature_set = "ext_lbp_75d"
        if weight_mode not in WEIGHT_MODE_LABELS:
            weight_mode = "balanced"

        norm_q = self._normalize_query(feat_res)
        q_core = norm_q["core_norm"]
        q_blocks = norm_q["blocks"]

        # Khoảng cách thành phần từng nhóm (dùng cho bảng phân tích trung gian 4b)
        d_color = np.linalg.norm(self.core_norm[:, IDX_COLOR] - q_core[IDX_COLOR], axis=1) / np.sqrt(6.0)
        d_shape = np.linalg.norm(self.core_norm[:, IDX_SHAPE] - q_core[IDX_SHAPE], axis=1) / np.sqrt(4.0)
        d_texture = np.linalg.norm(self.core_norm[:, IDX_TEXTURE] - q_core[IDX_TEXTURE], axis=1) / np.sqrt(6.0)
        d_lbp = np.linalg.norm(self.lbp_norm - norm_q["lbp_norm"], axis=1) / np.sqrt(59.0)
        d_hog = np.linalg.norm(self.hog_norm - norm_q["hog_norm"], axis=1) / np.sqrt(1764.0)

        active_weights = resolve_block_weights(feature_set, weight_mode, weights)
        core_raw_euc_all = np.linalg.norm(self.core_norm - q_core, axis=1) / np.sqrt(16.0)

        if feature_set in ("core_16d", "ext_lbp_75d", "ext_hog_1780d"):
            if weight_mode == "raw_zscore":
                if feature_set == "core_16d":
                    db_m, q_v = self.core_norm, q_core
                elif feature_set == "ext_lbp_75d":
                    db_m, q_v = self.ext_lbp_raw_norm, norm_q["ext_lbp_raw"]
                else:
                    db_m, q_v = self.ext_hog_raw_norm, norm_q["ext_hog_raw"]
                total_dists, sim_scores = _compute_vector_distances(db_m, q_v, metric, unit_blocks=False)
            else:
                if metric == "manhattan":
                    total_dists, sim_scores = _compute_block_manhattan(self.db_blocks, q_blocks, active_weights)
                else:
                    db_m = compose_block_weighted(self.db_blocks, active_weights)
                    q_v = compose_block_weighted(q_blocks, active_weights)
                    total_dists, sim_scores = _compute_vector_distances(db_m, q_v, metric, unit_blocks=True)
        elif feature_set == "ext_pca_95":
            total_dists, sim_scores = _compute_vector_distances(
                self.ext_pca_95, norm_q["pca_95"], metric, unit_blocks=False
            )
        elif feature_set == "hue_hist_180d":
            total_dists, sim_scores = _compute_histogram_distances(
                self.hue_hist, feat_res["hue_hist_180d"], metric
            )
        elif feature_set == "rgb_hist_96d":
            total_dists, sim_scores = _compute_histogram_distances(
                self.rgb_hist, feat_res["rgb_hist_96d"], metric
            )
        else:
            total_dists, sim_scores = _compute_vector_distances(self.core_norm, q_core, "euclidean")

        if exclude_leaf_id:
            self_mask = self.leaf_ids == exclude_leaf_id
            if np.any(self_mask):
                total_dists = total_dists.copy()
                total_dists[self_mask] = np.inf
                core_raw_euc_all = core_raw_euc_all.copy()
                core_raw_euc_all[self_mask] = np.inf

        available_cnt = int(np.sum(np.isfinite(total_dists)))
        top_k = max(1, min(int(top_k), available_cnt))
        top_indices = np.argsort(total_dists)[:top_k]

        results = []
        for rank, idx in enumerate(top_indices, 1):
            rel_img = str(self.image_paths[idx]).replace("\\", "/")
            results.append({
                "rank": rank,
                "leaf_id": str(self.leaf_ids[idx]),
                "filename": str(self.filenames[idx]),
                "image_path": rel_img,
                "image_url": f"/dataset/{rel_img}",
                "species_code": str(self.species_codes[idx]),
                "species_name_vi": str(self.species_names_vi[idx]),
                "species_name_en": str(self.species_names_en[idx]),
                "scientific_name": str(self.scientific_names[idx]),
                "similarity_pct": round(float(sim_scores[idx]), 2),
                "total_dist": round(float(total_dists[idx]), 4),
                "dist_color": round(float(d_color[idx]), 4),
                "dist_shape": round(float(d_shape[idx]), 4),
                "dist_texture": round(float(d_texture[idx]), 4),
                "dist_lbp": round(float(d_lbp[idx]), 4),
                "dist_hog": round(float(d_hog[idx]), 4),
            })

        ood_info = self._assess_ood(
            feature_set=feature_set,
            metric=metric,
            weight_mode=weight_mode,
            top1_dist=float(total_dists[top_indices[0]]),
            core_raw_euc_min=float(np.min(core_raw_euc_all)),
            top_species_codes=[r["species_code"] for r in results],
        )

        if not build_visuals:
            return results, {"ood": ood_info}

        weight_info = self._build_weight_info(feature_set, weight_mode, active_weights)
        intermediate = self._build_intermediate(
            feat_res=feat_res,
            norm_q=norm_q,
            feature_set=feature_set,
            metric=metric,
            weight_info=weight_info,
            ood_info=ood_info,
        )
        return results, intermediate

    def search(
        self,
        image_or_path,
        top_k=5,
        feature_set="ext_lbp_75d",
        metric="cosine",
        seg_method="birefnet",
        weight_mode="balanced",
        weights=None,
        exclude_leaf_id=None,
    ):
        feat_res = extract_leaf_features(image_or_path, seg_method=seg_method)
        return self.search_from_extracted(
            feat_res=feat_res,
            top_k=top_k,
            feature_set=feature_set,
            metric=metric,
            weight_mode=weight_mode,
            weights=weights,
            build_visuals=True,
            exclude_leaf_id=exclude_leaf_id,
        )

    def _build_intermediate(self, feat_res, norm_q, feature_set, metric, weight_info, ood_info):
        fdict = feat_res["features_dict"]
        vis_bundle = build_leaf_visuals(feat_res)

        core_rows = []
        for idx, name in enumerate(CORE_FEATURE_NAMES):
            label, group, desc = CORE_FEATURE_LABELS[name]
            core_rows.append({
                "index": idx + 1,
                "key": name,
                "label": label,
                "group": group,
                "description": desc,
                "raw": round(float(feat_res["core_16d"][idx]), 4),
                "zscore": round(float(norm_q["core_norm"][idx]), 4),
                "db_mean": round(float(self.core_mean[idx]), 4),
                "db_std": round(float(self.core_std[idx]), 4),
            })

        fmeta = FEATURE_SET_META[feature_set]
        active_dim = int(self.ext_pca_95.shape[1]) if feature_set == "ext_pca_95" else fmeta["dim"]

        return {
            "feature_set": feature_set,
            "feature_set_label": fmeta["label"],
            "feature_dim": active_dim,
            "metric": metric,
            "metric_label": METRIC_LABELS.get(metric, metric),
            "seg_method_used": feat_res["seg_method_used"],
            "weight_info": weight_info,
            "ood": ood_info,
            "features_dict": fdict,
            "core_16d_rows": core_rows,
            "core_16d_raw": [round(float(x), 4) for x in feat_res["core_16d"]],
            "core_16d_zscore": [round(float(x), 4) for x in norm_q["core_norm"]],
            "lbp_59d": vis_bundle["lbp_59d"],
            "hue_hist_180d": vis_bundle["hue_hist_180d"],
            "rgb_hist_channels": vis_bundle["rgb_hist_channels"],
            "radar": vis_bundle["radar"],
            "color_swatch_hex": vis_bundle["color_swatch_hex"],
            "query_pca_3d": [round(float(x), 4) for x in norm_q["pca_vis_3d"]],
            "visuals": vis_bundle["visuals"],
        }
