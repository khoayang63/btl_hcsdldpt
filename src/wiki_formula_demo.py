"""
src/wiki_formula_demo.py — Trích xuất ví dụ sống & ảnh minh họa từng bước cho Trang Công thức Wiki.

Mọi số liệu và ảnh minh họa đều tính trực tiếp từ ảnh lá thật trong SQLite + Cache
(không hardcode dữ liệu giả), giúp giải thích tường minh từ pixel gốc -> công thức -> con số cuối cùng.
"""

import os
import math
import cv2
import numpy as np
from skimage.feature import hog as skimage_hog

from src.feature_extractor import extract_leaf_features, _segment_otsu, CORE_FEATURE_NAMES, CORE_FEATURE_LABELS
from src.search_engine import (
    IDX_COLOR,
    IDX_SHAPE,
    IDX_TEXTURE,
    DEFAULT_BLOCK_WEIGHTS,
    BLOCK_META,
    build_leaf_visuals,
    l2_normalize_block,
    _encode_png_b64,
    _compute_histogram_distances,
)


def _find_leaf_index(engine, leaf_id):
    if not leaf_id:
        return None
    matches = np.where(engine.leaf_ids == leaf_id)[0]
    return int(matches[0]) if matches.size > 0 else None


def get_wiki_sample_catalog(engine):
    """Lấy danh sách động 2 mẫu đại diện/loài từ CSDL hiện có (không hardcode Leaf_ID)."""
    catalog = []
    seen_codes = []
    for code in engine.species_codes:
        sc = str(code)
        if sc not in seen_codes:
            seen_codes.append(sc)
    seen_codes.sort()

    for code in seen_codes:
        idxs = np.where(engine.species_codes == code)[0]
        if idxs.size == 0:
            continue
        picks = [int(idxs[0])]
        if idxs.size > 1:
            picks.append(int(idxs[min(idxs.size // 3, idxs.size - 1)]))
        for idx in picks:
            catalog.append({
                "leaf_id": str(engine.leaf_ids[idx]),
                "species_code": str(engine.species_codes[idx]),
                "species_name_vi": str(engine.species_names_vi[idx]),
                "species_name_en": str(engine.species_names_en[idx]),
                "image_url": f"/dataset/{engine.image_paths[idx]}",
            })
    return catalog


def _load_leaf_image_and_mask(engine, dataset_dir, idx):
    img_path = os.path.join(dataset_dir, str(engine.image_paths[idx]))
    img_bgr = cv2.imread(img_path)
    if img_bgr is None:
        raise FileNotFoundError(f"Không tìm thấy ảnh lá: {img_path}")
    mask_rel = str(engine.mask_paths[idx]) if engine.mask_paths[idx] else ""
    mask_img = None
    if mask_rel:
        mask_path = os.path.join(dataset_dir, mask_rel)
        if os.path.exists(mask_path):
            mask_img = cv2.imread(mask_path, cv2.IMREAD_GRAYSCALE)
    return img_bgr, mask_img


def _build_otsu_demo(img_bgr, final_mask):
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    t_val, otsu_inv = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    t_star = int(round(float(t_val)))

    hist_256 = cv2.calcHist([blur], [0], None, [256], [0, 256]).flatten().astype(np.float64)
    total = float(hist_256.sum()) or 1.0
    probs = hist_256 / total
    levels = np.arange(256, dtype=np.float64)

    # OpenCV THRESH_OTSU chia lớp 0: [0..t_star], lớp 1: [t_star+1..255]
    p0 = probs[: t_star + 1]
    p1 = probs[t_star + 1 :]
    w0 = float(p0.sum())
    w1 = float(p1.sum())
    mu0 = float(np.sum(levels[: t_star + 1] * p0) / max(w0, 1e-12))
    mu1 = float(np.sum(levels[t_star + 1 :] * p1) / max(w1, 1e-12))
    sigma_b2 = w0 * w1 * ((mu0 - mu1) ** 2)

    # Nén 256 mức về 64 cột (mỗi cột gộp 4 mức xám) để vẽ biểu đồ rõ nét
    hist_64 = [int(hist_256[k * 4 : (k + 1) * 4].sum()) for k in range(64)]

    # Màu nền trung vị dọc 4 viền (cho mục 1.1 chuẩn hóa ảnh)
    border_px = np.concatenate([
        img_bgr[0, :, :], img_bgr[-1, :, :],
        img_bgr[:, 0, :], img_bgr[:, -1, :],
    ], axis=0)
    bg_bgr = np.median(border_px, axis=0).astype(int)

    # Chạy đúng hàm _segment_otsu thực tế trong src/feature_extractor.py (Otsu + Sat>25 + Morph + Contour)
    otsu_final_mask, _ = _segment_otsu(img_bgr)

    return {
        "img_w": int(img_bgr.shape[1]),
        "img_h": int(img_bgr.shape[0]),
        "bg_rgb": [int(bg_bgr[2]), int(bg_bgr[1]), int(bg_bgr[0])],
        "t_star": t_star,
        "w0": round(w0, 4),
        "w1": round(w1, 4),
        "mu0": round(mu0, 2),
        "mu1": round(mu1, 2),
        "sigma_b2": round(sigma_b2, 2),
        "hist_64": hist_64,
        "t_star_bin64": min(63, t_star // 4),
        "gray_b64": _encode_png_b64(cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)),
        "otsu_b64": _encode_png_b64(cv2.cvtColor(otsu_inv, cv2.COLOR_GRAY2BGR)),
        "otsu_final_b64": _encode_png_b64(cv2.cvtColor(otsu_final_mask, cv2.COLOR_GRAY2BGR)),
        "final_mask_b64": _encode_png_b64(cv2.cvtColor(final_mask, cv2.COLOR_GRAY2BGR)),
    }


def _build_color_demo(img_bgr, mask, feat_res):
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
    ys, xs = np.where(mask > 0)
    n_px = int(ys.size)

    # Lấy 6 pixel mẫu phân bố đều bên trong phiến lá
    sample_pixels = []
    if n_px > 0:
        pick_ids = np.linspace(0, n_px - 1, min(6, n_px), dtype=int)
        for pid in pick_ids:
            y, x = int(ys[pid]), int(xs[pid])
            b, g, r = [int(v) for v in img_bgr[y, x]]
            h, s, v = [int(v) for v in hsv[y, x]]
            sample_pixels.append({
                "x": x, "y": y,
                "h": h, "s": s, "v": v,
                "r": r, "g": g, "b": b,
            })

    # Tạo 3 ảnh kênh H, S, V tách riêng trên vùng lá
    h_vis = cv2.bitwise_and(
        cv2.applyColorMap((hsv[:, :, 0] * 1.4).clip(0, 255).astype(np.uint8), cv2.COLORMAP_HSV),
        cv2.applyColorMap((hsv[:, :, 0] * 1.4).clip(0, 255).astype(np.uint8), cv2.COLORMAP_HSV),
        mask=mask,
    )
    s_vis = cv2.bitwise_and(cv2.cvtColor(hsv[:, :, 1], cv2.COLOR_GRAY2BGR), cv2.cvtColor(hsv[:, :, 1], cv2.COLOR_GRAY2BGR), mask=mask)
    v_vis = cv2.bitwise_and(cv2.cvtColor(hsv[:, :, 2], cv2.COLOR_GRAY2BGR), cv2.cvtColor(hsv[:, :, 2], cv2.COLOR_GRAY2BGR), mask=mask)

    hue_hist = feat_res["hue_hist_180d"]
    hue_peak_bin = int(np.argmax(hue_hist))
    hue_peak_prob = float(hue_hist[hue_peak_bin])
    hue_peak_count = int(round(hue_peak_prob * n_px))

    rgb_96 = feat_res["rgb_hist_96d"]
    rgb_peaks = {}
    for idx_ch, ch_name in enumerate(("r", "g", "b")):
        sl = rgb_96[idx_ch * 32 : (idx_ch + 1) * 32]
        pk = int(np.argmax(sl))
        rgb_peaks[ch_name] = {
            "bin": pk,
            "range": f"{pk * 8}–{pk * 8 + 7}",
            "prob": round(float(sl[pk]), 4),
        }

    c_dict = feat_res["features_dict"]["color"]
    return {
        "n_pixels": n_px,
        "moments": {k: round(float(v), 4) for k, v in c_dict.items()},
        "sample_pixels": sample_pixels,
        "h_channel_b64": _encode_png_b64(h_vis),
        "s_channel_b64": _encode_png_b64(s_vis),
        "v_channel_b64": _encode_png_b64(v_vis),
        "hue_peak_bin": hue_peak_bin,
        "hue_peak_deg": hue_peak_bin * 2,
        "hue_peak_count": hue_peak_count,
        "hue_peak_prob": round(hue_peak_prob, 5),
        "rgb_peaks": rgb_peaks,
    }


def _build_shape_demo(contour, feat_res):
    area = float(cv2.contourArea(contour))
    perimeter = float(cv2.arcLength(contour, True))
    hull = cv2.convexHull(contour)
    hull_area = float(cv2.contourArea(hull))
    _, _, bw, bh = cv2.boundingRect(contour)
    major, minor = 0.0, 0.0
    if len(contour) >= 5:
        ell = cv2.fitEllipse(contour)
        major, minor = float(max(ell[1])), float(min(ell[1]))

    s_dict = feat_res["features_dict"]["shape"]
    return {
        "area": round(area, 1),
        "perimeter": round(perimeter, 1),
        "hull_area": round(hull_area, 1),
        "bbox_w": int(bw),
        "bbox_h": int(bh),
        "bbox_area": int(bw * bh),
        "ellipse_major": round(major, 2),
        "ellipse_minor": round(minor, 2),
        "aspect_ratio": round(float(s_dict["aspect_ratio"]), 4),
        "circularity": round(float(s_dict["circularity"]), 4),
        "solidity": round(float(s_dict["solidity"]), 4),
        "extent": round(float(s_dict["extent"]), 4),
        "eccentricity": round(float(s_dict["eccentricity"]), 4),
    }


def _compute_hog_cell_hists_8x8(small):
    """Tính histogram 9 bin góc [0°–180°) cho toàn bộ lưới 8×8 cell trên ảnh 64×64 (khớp skimage.feature.hog)."""
    gx = np.zeros_like(small, dtype=np.float32)
    gy = np.zeros_like(small, dtype=np.float32)
    gx[:, 1:-1] = small[:, 2:].astype(np.float32) - small[:, :-2].astype(np.float32)
    gy[1:-1, :] = small[2:, :].astype(np.float32) - small[:-2, :].astype(np.float32)
    mag = np.sqrt(gx * gx + gy * gy)
    theta = np.degrees(np.arctan2(gy, gx)) % 180.0
    bins = np.minimum(8, (theta // 20.0).astype(np.int32))

    grid = []
    for r in range(8):
        row_list = []
        for c in range(8):
            m_cell = mag[r * 8 : (r + 1) * 8, c * 8 : (c + 1) * 8]
            b_cell = bins[r * 8 : (r + 1) * 8, c * 8 : (c + 1) * 8]
            h9 = [round(float(m_cell[b_cell == k].sum()) / 64.0, 2) for k in range(9)]
            row_list.append(h9)
        grid.append(row_list)
    return grid


def _compute_hog_at(small, px, py, cell_grid=None):
    px = max(1, min(62, int(px)))
    py = max(1, min(62, int(py)))
    i_right = int(small[py, px + 1])
    i_left = int(small[py, px - 1])
    i_down = int(small[py + 1, px])
    i_up = int(small[py - 1, px])
    i_center = int(small[py, px])
    gx_v = float(i_right - i_left)
    gy_v = float(i_down - i_up)
    mag_v = math.sqrt(gx_v * gx_v + gy_v * gy_v)
    theta_deg = (math.degrees(math.atan2(gy_v, gx_v)) % 180.0)
    bin_idx = min(8, int(theta_deg // 20.0))
    cell_col, cell_row = px // 8, py // 8
    if cell_grid is None:
        cell_grid = _compute_hog_cell_hists_8x8(small)
    return {
        "pixel_x": px,
        "pixel_y": py,
        "cell_col": cell_col,
        "cell_row": cell_row,
        "i_center": i_center,
        "i_left": i_left,
        "i_right": i_right,
        "i_up": i_up,
        "i_down": i_down,
        "gx": round(gx_v, 1),
        "gy": round(gy_v, 1),
        "magnitude": round(mag_v, 2),
        "theta_deg": round(theta_deg, 1),
        "bin_idx": bin_idx,
        "bin_range": f"[{bin_idx * 20}°, {(bin_idx + 1) * 20}°)",
        "cell_hist_9": cell_grid[cell_row][cell_col],
    }


def _compute_glcm_patch_at(gray, mask, cx, cy):
    cx = max(2, min(gray.shape[1] - 3, int(cx)))
    cy = max(2, min(gray.shape[0] - 3, int(cy)))
    patch5_raw = gray[cy - 2 : cy + 3, cx - 2 : cx + 3]
    patch5_q = (patch5_raw // 8).astype(int)
    pair_counts = {}
    diff_sq_sum = 0
    for r in range(5):
        for c in range(4):
            a, b = int(patch5_q[r, c]), int(patch5_q[r, c + 1])
            key = (min(a, b), max(a, b))
            pair_counts[key] = pair_counts.get(key, 0) + 1
            diff_sq_sum += (a - b) ** 2
    top_pairs = [
        {"i": k[0], "j": k[1], "count": cnt, "diff_sq": (k[0] - k[1]) ** 2}
        for k, cnt in sorted(pair_counts.items(), key=lambda x: (-x[1], x[0]))[:4]
    ]
    return {
        "patch_x": cx,
        "patch_y": cy,
        "in_mask": bool(mask[cy, cx] > 0) if mask is not None else True,
        "patch5_q": patch5_q.tolist(),
        "top_pairs": top_pairs,
        "local_contrast": round(diff_sq_sum / 20.0, 3),
    }


def _compute_lbp_at(gray, mask, px, py):
    px = max(1, min(gray.shape[1] - 2, int(px)))
    py = max(1, min(gray.shape[0] - 2, int(py)))
    p3 = gray[py - 1 : py + 2, px - 1 : px + 2].astype(int)
    gc = int(p3[1, 1])
    ring_coords = [(0, 0), (0, 1), (0, 2), (1, 2), (2, 2), (2, 1), (2, 0), (1, 0)]
    ring_vals = [int(p3[r, c]) for r, c in ring_coords]
    bits = [1 if v >= gc else 0 for v in ring_vals]
    transitions = sum(1 for k in range(8) if bits[k] != bits[(k + 1) % 8])
    is_uniform = transitions <= 2
    riu2_code = sum(bits) if is_uniform else 9
    raw_8bit_val = sum(b * (1 << idx) for idx, b in enumerate(bits))
    return {
        "pixel_x": px,
        "pixel_y": py,
        "in_mask": bool(mask[py, px] > 0) if mask is not None else True,
        "patch3": p3.tolist(),
        "center_val": gc,
        "ring_vals": ring_vals,
        "bits": bits,
        "bit_string": "".join(str(b) for b in bits),
        "transitions": transitions,
        "is_uniform": is_uniform,
        "riu2_code": riu2_code,
        "raw_8bit_val": raw_8bit_val,
    }


def _build_hog_demo(img_bgr, mask, feat_res):
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    leaf_only = cv2.bitwise_and(gray, gray, mask=mask)
    small = cv2.resize(leaf_only, (64, 64), interpolation=cv2.INTER_AREA)

    gx = np.zeros_like(small, dtype=np.float32)
    gy = np.zeros_like(small, dtype=np.float32)
    gx[:, 1:-1] = small[:, 2:].astype(np.float32) - small[:, :-2].astype(np.float32)
    gy[1:-1, :] = small[2:, :].astype(np.float32) - small[:-2, :].astype(np.float32)
    mag = np.sqrt(gx * gx + gy * gy)

    inner_mag = mag[8:56, 8:56]
    rel_y, rel_x = np.unravel_index(int(np.argmax(inner_mag)), inner_mag.shape)
    py, px = int(rel_y + 8), int(rel_x + 8)
    cell_grid = _compute_hog_cell_hists_8x8(small)
    pt = _compute_hog_at(small, px, py, cell_grid=cell_grid)

    grid_clean = cv2.resize(cv2.cvtColor(small, cv2.COLOR_GRAY2BGR), (256, 256), interpolation=cv2.INTER_NEAREST)
    for step in range(32, 256, 32):
        cv2.line(grid_clean, (step, 0), (step, 255), (90, 110, 130), 1)
        cv2.line(grid_clean, (0, step), (255, step), (90, 110, 130), 1)

    grid_vis = grid_clean.copy()
    cx0, cy0 = (px // 8) * 32, (py // 8) * 32
    cv2.rectangle(grid_vis, (cx0, cy0), (cx0 + 32, cy0 + 32), (0, 200, 255), 2)
    cv2.circle(grid_vis, (px * 4 + 2, py * 4 + 2), 4, (60, 60, 255), -1)

    # Ảnh trực quan HOG đúng lưới 8×8 cell (32×32 px/cell trên 256×256) khớp 1-1 với ảnh trái
    _, hog_8x8 = skimage_hog(leaf_only, orientations=9, pixels_per_cell=(32, 32), cells_per_block=(2, 2), visualize=True)
    hog_8x8_cm = cv2.applyColorMap((hog_8x8 / (hog_8x8.max() + 1e-10) * 255.0).astype(np.uint8), cv2.COLORMAP_INFERNO)
    for step in range(32, 256, 32):
        cv2.line(hog_8x8_cm, (step, 0), (step, 255), (55, 65, 80), 1)
        cv2.line(hog_8x8_cm, (0, step), (255, step), (55, 65, 80), 1)

    hog_vec = feat_res["hog_1764d"]
    pt.update({
        "grid_b64": _encode_png_b64(grid_vis),
        "grid_clean_b64": _encode_png_b64(grid_clean),
        "hog_vis_8x8_b64": _encode_png_b64(hog_8x8_cm),
        "cell_hists_8x8x9": cell_grid,
        "dims": int(hog_vec.size),
        "mean": round(float(hog_vec.mean()), 4),
        "std": round(float(hog_vec.std()), 4),
        "max": round(float(hog_vec.max()), 4),
        "energy": round(float(np.sum(hog_vec * hog_vec)), 2),
    })
    return pt


def _build_glcm_and_lbp_demo(img_bgr, mask, feat_res):
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    gray_leaf = cv2.bitwise_and(gray, gray, mask=mask)
    gray_quant_vis = ((gray_leaf // 8) * 8).astype(np.uint8)
    ys, xs = np.where(mask > 0)

    cy, cx = int(np.median(ys)), int(np.median(xs))
    if mask[cy, cx] == 0 and ys.size > 0:
        cy, cx = int(ys[ys.size // 2]), int(xs[xs.size // 2])
    glcm_pt = _compute_glcm_patch_at(gray_leaf, mask, cx, cy)

    best_y, best_x = glcm_pt["patch_y"], glcm_pt["patch_x"]
    best_score = -1
    for dy in range(-18, 19, 3):
        for dx in range(-18, 19, 3):
            ny, nx = best_y + dy, best_x + dx
            if 2 <= ny < gray.shape[0] - 2 and 2 <= nx < gray.shape[1] - 2 and mask[ny, nx] > 0:
                p3 = gray[ny - 1 : ny + 2, nx - 1 : nx + 2]
                gc = int(p3[1, 1])
                ring = [int(p3[0, 0]), int(p3[0, 1]), int(p3[0, 2]), int(p3[1, 2]),
                        int(p3[2, 2]), int(p3[2, 1]), int(p3[2, 0]), int(p3[1, 0])]
                bits = [1 if v >= gc else 0 for v in ring]
                ones = sum(bits)
                trans = sum(1 for k in range(8) if bits[k] != bits[(k + 1) % 8])
                if 2 <= ones <= 6 and trans == 2:
                    spread = max(ring) - min(ring)
                    if spread > best_score:
                        best_score = spread
                        best_y, best_x = ny, nx

    lbp_pt = _compute_lbp_at(gray, mask, best_x, best_y)
    lbp_hist = feat_res["lbp_59d"]
    active_10 = [round(float(lbp_hist[k]), 4) for k in range(10)]
    t_dict = feat_res["features_dict"]["texture"]

    glcm_pt["props"] = {k: round(float(v), 4) for k, v in t_dict.items()}
    glcm_pt["gray_quant_b64"] = _encode_png_b64(cv2.cvtColor(gray_quant_vis, cv2.COLOR_GRAY2BGR))

    lbp_pt.update({
        "gray_leaf_b64": _encode_png_b64(cv2.cvtColor(gray_leaf, cv2.COLOR_GRAY2BGR)),
        "active_10_bins": active_10,
        "sum_active_10": round(float(np.sum(lbp_hist[:10])), 4),
        "sum_rest_49": round(float(np.sum(lbp_hist[10:])), 4),
        "peak_bin": int(np.argmax(lbp_hist[:10])),
        "peak_prob": round(float(np.max(lbp_hist[:10])), 4),
    })
    return {"glcm": glcm_pt, "lbp": lbp_pt}


def _build_norm_and_pca_demo(engine, idx_a):
    raw_16 = engine.core_raw[idx_a]
    mean_16 = engine.core_mean
    std_16 = engine.core_std
    z_16 = engine.core_norm[idx_a]

    # 6 chỉ số tiêu biểu cho bảng thế số Z-Score
    pick_indices = [0, 2, 7, 8, 10, 12]
    zscore_rows = []
    for fi in pick_indices:
        fname = CORE_FEATURE_NAMES[fi]
        zscore_rows.append({
            "label": CORE_FEATURE_LABELS.get(fname, fname),
            "raw": round(float(raw_16[fi]), 4),
            "mean": round(float(mean_16[fi]), 4),
            "std": round(float(std_16[fi]), 4),
            "z": round(float(z_16[fi]), 4),
        })

    # Block L2-Norm cho Bộ 2C (5 khối)
    weights = DEFAULT_BLOCK_WEIGHTS["ext_pca_95"]
    block_rows = []
    total_raw_dims = sum(BLOCK_META[k]["dims"] for k in weights)
    for k, w in weights.items():
        z_vec = engine.db_blocks[k][idx_a]
        raw_norm = float(np.linalg.norm(z_vec))
        unit_vec = l2_normalize_block(z_vec)
        weighted_vec = unit_vec * math.sqrt(float(w))
        post_norm = float(np.linalg.norm(weighted_vec))
        block_rows.append({
            "key": k,
            "label": BLOCK_META[k]["label"],
            "dims": int(BLOCK_META[k]["dims"]),
            "raw_dim_pct": round(100.0 * BLOCK_META[k]["dims"] / float(total_raw_dims), 1),
            "raw_norm": round(raw_norm, 4),
            "weight": round(float(w), 2),
            "weight_pct": round(float(w) * 100.0, 0),
            "sqrt_w": round(math.sqrt(float(w)), 4),
            "post_norm": round(post_norm, 4),
            "contrib_sq": round(post_norm * post_norm, 4),
        })

    pca_95_dims = int(engine.ext_pca_95.shape[1])
    pca_95_var = round(float(np.sum(engine.pca_95_evr)) * 100.0, 2)
    pca_vis = engine.pca_vis_coords[idx_a]
    return {
        "zscore_rows": zscore_rows,
        "block_rows": block_rows,
        "pca": {
            "input_dims": int(total_raw_dims),
            "output_dims": pca_95_dims,
            "reduction_pct": round((1.0 - pca_95_dims / float(total_raw_dims)) * 100.0, 1),
            "retained_var_pct": pca_95_var,
            "pc_coords": [round(float(pca_vis[0]), 4), round(float(pca_vis[1]), 4), round(float(pca_vis[2]), 4)],
            "first_5_pca95": [round(float(x), 4) for x in engine.ext_pca_95[idx_a][:5]],
        },
    }


def _build_metrics_ab_demo(engine, idx_a, idx_b):
    weights = DEFAULT_BLOCK_WEIGHTS["ext_pca_95"]

    # 1. Cosine trên Bộ 2C PCA 225D (đúng cấu hình tốt nhất mAP@5 = 82.76%)
    u_pca = engine.ext_pca_95[idx_a].astype(np.float64)
    v_pca = engine.ext_pca_95[idx_b].astype(np.float64)
    dot_uv = float(np.dot(u_pca, v_pca))
    norm_u = float(np.linalg.norm(u_pca)) or 1.0
    norm_v = float(np.linalg.norm(v_pca)) or 1.0
    cos_val = float(np.clip(dot_uv / (norm_u * norm_v), -1.0, 1.0))
    d_cos = max(0.0, 1.0 - cos_val)
    sim_cos = float(np.clip(cos_val * 100.0, 0.0, 100.0))
    cos_preview = [
        {"dim": f"PC{k + 1}", "u": round(float(u_pca[k]), 4), "v": round(float(v_pca[k]), 4), "prod": round(float(u_pca[k] * v_pca[k]), 5)}
        for k in range(4)
    ]

    # 2 & 3. Euclidean (L2) và Manhattan (L1) trên 5 khối Block L2-Norm
    l2_blocks = []
    l1_blocks = []
    sum_l2_sq = 0.0
    sum_l1 = 0.0
    for k, w in weights.items():
        ua = l2_normalize_block(engine.db_blocks[k][idx_a]).astype(np.float64)
        vb = l2_normalize_block(engine.db_blocks[k][idx_b]).astype(np.float64)
        diff = ua - vb
        sq_k = float(np.sum(diff * diff))
        w_sq_k = float(w) * sq_k
        sum_l2_sq += w_sq_k
        l2_blocks.append({
            "label": BLOCK_META[k]["label"],
            "weight": round(float(w), 2),
            "raw_sq": round(sq_k, 4),
            "weighted_sq": round(w_sq_k, 4),
        })

        l1_k = float(np.sum(np.abs(diff)) / math.sqrt(float(ua.size)))
        w_l1_k = float(w) * l1_k
        sum_l1 += w_l1_k
        l1_blocks.append({
            "label": BLOCK_META[k]["label"],
            "dims": int(ua.size),
            "weight": round(float(w), 2),
            "norm_l1": round(l1_k, 4),
            "weighted_l1": round(w_l1_k, 4),
        })

    d_l2 = math.sqrt(max(0.0, sum_l2_sq))
    sim_l2 = float(np.clip(100.0 * math.exp(-d_l2 / 1.1), 0.0, 100.0))
    d_l1 = sum_l1
    sim_l1 = float(np.clip(100.0 * math.exp(-d_l1 / 0.9), 0.0, 100.0))

    # 4, 5, 6. Chi-Square, Histogram Intersection, Bhattacharyya trên Hue Histogram (180D)
    ha = engine.hue_hist[idx_a].astype(np.float64)
    hb = engine.hue_hist[idx_b].astype(np.float64)
    d_chi_arr, s_chi_arr = _compute_histogram_distances(ha[None, :], hb, "chi_square")
    d_int_arr, s_int_arr = _compute_histogram_distances(ha[None, :], hb, "intersection")
    d_bha_arr, s_bha_arr = _compute_histogram_distances(ha[None, :], hb, "bhattacharyya")

    chi_terms = 0.5 * ((ha - hb) ** 2) / (ha + hb + 1e-8)
    min_terms = np.minimum(ha, hb)
    bc_terms = np.sqrt(np.maximum(ha * hb, 0.0))

    top_chi_bins = [
        {"bin": int(b), "deg": int(b * 2), "p": round(float(ha[b]), 4), "q": round(float(hb[b]), 4), "term": round(float(chi_terms[b]), 5)}
        for b in np.argsort(chi_terms)[::-1][:5]
    ]
    top_int_bins = [
        {"bin": int(b), "deg": int(b * 2), "p": round(float(ha[b]), 4), "q": round(float(hb[b]), 4), "min_pq": round(float(min_terms[b]), 4)}
        for b in np.argsort(min_terms)[::-1][:5]
    ]
    top_bha_bins = [
        {"bin": int(b), "deg": int(b * 2), "p": round(float(ha[b]), 4), "q": round(float(hb[b]), 4), "sqrt_pq": round(float(bc_terms[b]), 4)}
        for b in np.argsort(bc_terms)[::-1][:5]
    ]

    return {
        "same_species": bool(engine.species_codes[idx_a] == engine.species_codes[idx_b]),
        "cosine": {
            "dims": int(u_pca.size),
            "dot": round(dot_uv, 4),
            "norm_u": round(norm_u, 4),
            "norm_v": round(norm_v, 4),
            "cos_theta": round(cos_val, 4),
            "distance": round(d_cos, 4),
            "sim_pct": round(sim_cos, 2),
            "preview": cos_preview,
        },
        "euclidean": {
            "blocks": l2_blocks,
            "sum_sq": round(sum_l2_sq, 4),
            "distance": round(d_l2, 4),
            "tau": 1.1,
            "sim_pct": round(sim_l2, 2),
        },
        "manhattan": {
            "blocks": l1_blocks,
            "distance": round(d_l1, 4),
            "tau": 0.9,
            "sim_pct": round(sim_l1, 2),
        },
        "chi_square": {
            "distance": round(float(d_chi_arr[0]), 4),
            "tau": 0.45,
            "sim_pct": round(float(s_chi_arr[0]), 2),
            "top_bins": top_chi_bins,
        },
        "intersection": {
            "overlap": round(float(np.sum(min_terms)), 4),
            "distance": round(float(d_int_arr[0]), 4),
            "sim_pct": round(float(s_int_arr[0]), 2),
            "top_bins": top_int_bins,
        },
        "bhattacharyya": {
            "bc": round(float(np.sum(bc_terms)), 4),
            "distance": round(float(d_bha_arr[0]), 4),
            "sim_pct": round(float(s_bha_arr[0]), 2),
            "top_bins": top_bha_bins,
        },
        "hue_a_180d": [round(float(x), 5) for x in ha],
        "hue_b_180d": [round(float(x), 5) for x in hb],
    }


def build_formula_walkthrough(engine, dataset_dir, leaf_a_id=None, leaf_b_id=None):
    """Tạo trọn bộ dữ liệu giải thích 14 công thức (ảnh minh họa + số liệu thật) cho Lá A & Lá B."""
    catalog = get_wiki_sample_catalog(engine)
    idx_a = _find_leaf_index(engine, leaf_a_id)
    if idx_a is None:
        # Mặc định chọn lá đầu tiên có loài tách biệt rõ (ưu tiên POTA nếu có, không thì 0)
        pota_idxs = np.where(engine.species_codes == "POTA")[0]
        idx_a = int(pota_idxs[0]) if pota_idxs.size > 0 else 0

    idx_b = _find_leaf_index(engine, leaf_b_id)
    if idx_b is None:
        # Mặc định chọn 1 lá khác loài để minh họa độ lệch rõ (ưu tiên TOMA hoặc loài khác idx_a)
        sp_a = str(engine.species_codes[idx_a])
        toma_idxs = np.where(engine.species_codes == "TOMA")[0]
        if sp_a != "TOMA" and toma_idxs.size > 0:
            idx_b = int(toma_idxs[0])
        else:
            diff_idxs = np.where(engine.species_codes != sp_a)[0]
            idx_b = int(diff_idxs[0]) if diff_idxs.size > 0 else min(1, len(engine.leaf_ids) - 1)

    img_a, mask_a = _load_leaf_image_and_mask(engine, dataset_dir, idx_a)
    feat_a = extract_leaf_features(img_a, seg_method="birefnet", provided_mask=mask_a)
    vis_a = build_leaf_visuals(feat_a)

    meta_a = {
        "leaf_id": str(engine.leaf_ids[idx_a]),
        "species_code": str(engine.species_codes[idx_a]),
        "species_name_vi": str(engine.species_names_vi[idx_a]),
        "species_name_en": str(engine.species_names_en[idx_a]),
        "scientific_name": str(engine.scientific_names[idx_a]),
        "image_url": f"/dataset/{engine.image_paths[idx_a]}",
    }
    meta_b = {
        "leaf_id": str(engine.leaf_ids[idx_b]),
        "species_code": str(engine.species_codes[idx_b]),
        "species_name_vi": str(engine.species_names_vi[idx_b]),
        "species_name_en": str(engine.species_names_en[idx_b]),
        "scientific_name": str(engine.scientific_names[idx_b]),
        "image_url": f"/dataset/{engine.image_paths[idx_b]}",
    }

    norm_bgr = feat_a["normalized_bgr"]
    glcm_lbp = _build_glcm_and_lbp_demo(norm_bgr, feat_a["mask"], feat_a)

    return {
        "catalog": catalog,
        "leaf_a": meta_a,
        "leaf_b": meta_b,
        "visuals_a": vis_a["visuals"],
        "color_swatch_hex": vis_a["color_swatch_hex"],
        "hue_hist_180d": vis_a["hue_hist_180d"],
        "rgb_hist_channels": vis_a["rgb_hist_channels"],
        "preprocess_otsu": _build_otsu_demo(norm_bgr, feat_a["mask"]),
        "color": _build_color_demo(norm_bgr, feat_a["mask"], feat_a),
        "shape": _build_shape_demo(feat_a["contour"], feat_a),
        "hog": _build_hog_demo(norm_bgr, feat_a["mask"], feat_a),
        "glcm": glcm_lbp["glcm"],
        "lbp": glcm_lbp["lbp"],
        "normalization": _build_norm_and_pca_demo(engine, idx_a),
        "metrics_ab": _build_metrics_ab_demo(engine, idx_a, idx_b),
    }


def inspect_formula_point(engine, dataset_dir, leaf_id, mode, x, y):
    """Tính trực tiếp LBP (3×3), GLCM (5×5) hoặc HOG (64×64) tại tọa độ pixel (x, y) người dùng vừa click."""
    mode = str(mode or "").lower().strip()
    if mode not in ("lbp", "glcm", "hog"):
        raise ValueError("mode phải là một trong: lbp, glcm, hog")

    idx = _find_leaf_index(engine, leaf_id)
    if idx is None:
        raise ValueError(f"Không tìm thấy Leaf_ID: {leaf_id}")

    img_bgr, mask_img = _load_leaf_image_and_mask(engine, dataset_dir, idx)
    if mask_img is None:
        mask_img = np.full(img_bgr.shape[:2], 255, dtype=np.uint8)
    else:
        if mask_img.shape[:2] != img_bgr.shape[:2]:
            mask_img = cv2.resize(mask_img, (img_bgr.shape[1], img_bgr.shape[0]), interpolation=cv2.INTER_NEAREST)
        mask_img = (mask_img > 127).astype(np.uint8) * 255

    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    gray_leaf = cv2.bitwise_and(gray, gray, mask=mask_img)
    if mode == "lbp":
        res = _compute_lbp_at(gray, mask_img, x, y)
    elif mode == "glcm":
        res = _compute_glcm_patch_at(gray_leaf, mask_img, x, y)
    else:
        leaf_only = cv2.bitwise_and(gray, gray, mask=mask_img)
        small = cv2.resize(leaf_only, (64, 64), interpolation=cv2.INTER_AREA)
        res = _compute_hog_at(small, x, y)
        res["in_mask"] = bool(small[res["pixel_y"], res["pixel_x"]] > 0)

    res["leaf_id"] = str(engine.leaf_ids[idx])
    res["mode"] = mode
    return res
