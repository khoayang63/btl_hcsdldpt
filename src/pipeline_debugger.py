"""
src/pipeline_debugger.py — Bộ máy thực thi & gỡ lỗi từng bước (Step-by-Step Pipeline Debugger)

Cho phép chạy từng bước độc lập (chỉ khi người dùng nhấn chạy bước k thì backend mới thực thi bước k):
  Bước 1: Chuẩn hóa ảnh 256×256 bảo toàn tỷ lệ (padding màu nền trung vị)
  Bước 2: Tách nền & Đường bao (BiRefNet_lite kèm Probability Map, hoặc Otsu kèm 7 ảnh trung gian cv2)
  Bước 3: Trích rút 7 đặc trưng (Color 6D/180D/96D, Shape 4D/HOG 1764D, Texture GLCM 6D/LBP 59D)
  Bước 4: Chuẩn hóa Z-Score, Cân bằng khối Block L2-Norm & Chiếu PCA
  Bước 5: Tính khoảng cách với toàn bộ CSDL (1.200 ảnh) & Xếp hạng Top-K
  Bước 6: Đánh giá độ tin cậy OOD (so ngưỡng P95) & Xuất kết quả Top-K
"""

import time
import uuid
from collections import OrderedDict
import cv2
import numpy as np
from PIL import Image

from src.feature_extractor import (
    STANDARD_IMAGE_SIZE,
    CORE_FEATURE_NAMES,
    CORE_FEATURE_LABELS,
    normalize_leaf_image,
    _largest_contour_from_mask,
    _get_birefnet_model,
    extract_color_moments,
    extract_hue_histogram,
    extract_rgb_histogram_96d,
    extract_geometric_morphology,
    extract_hog_features,
    extract_glcm_features,
    extract_lbp_features,
)
from src.search_engine import (
    IDX_COLOR,
    IDX_SHAPE,
    IDX_TEXTURE,
    FEATURE_SET_META,
    METRIC_LABELS,
    WEIGHT_MODE_LABELS,
    resolve_block_weights,
    compose_block_weighted,
    _encode_png_b64,
    _compute_vector_distances,
    _compute_block_manhattan,
    _compute_histogram_distances,
    build_leaf_visuals,
)

MAX_SESSIONS = 16


def _segment_otsu_with_debug(img_bgr):
    """Chạy thuật toán Otsu + Saturation + Morphology và ghi lại đầy đủ 7 ảnh trung gian OpenCV."""
    h, w = img_bgr.shape[:2]
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    otsu_val, otsu_inv = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

    sat = hsv[:, :, 1]
    _, sat_mask = cv2.threshold(sat, 25, 255, cv2.THRESH_BINARY)
    combined = cv2.bitwise_and(otsu_inv, sat_mask)

    kernel_close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    kernel_open = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    morph_close = cv2.morphologyEx(combined, cv2.MORPH_CLOSE, kernel_close)
    morph_open = cv2.morphologyEx(morph_close, cv2.MORPH_OPEN, kernel_open)

    raw_contours, _ = cv2.findContours(morph_open, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    num_raw_contours = len(raw_contours)

    mask, contour = _largest_contour_from_mask(morph_open, h, w)
    fallback_stage = "morph_open"
    if mask is None or cv2.contourArea(contour) < 500:
        mask, contour = _largest_contour_from_mask(sat_mask, h, w)
        fallback_stage = "sat_mask"
    if mask is None or cv2.contourArea(contour) < 500:
        fb = np.zeros((h, w), dtype=np.uint8)
        fb[int(h * 0.1):int(h * 0.9), int(w * 0.1):int(w * 0.9)] = 255
        mask, contour = _largest_contour_from_mask(fb, h, w)
        fallback_stage = "center_box_fallback"

    substeps = [
        {"key": "gray", "title": "1. Grayscale", "fn": "cv2.cvtColor(BGR2GRAY)", "image": _encode_png_b64(gray)},
        {"key": "blur", "title": "2. Gaussian Blur (5×5)", "fn": "cv2.GaussianBlur(5×5)", "image": _encode_png_b64(blur)},
        {"key": "otsu_inv", "title": f"3. Otsu Inverse (t*={int(otsu_val)})", "fn": "cv2.threshold(OTSU)", "image": _encode_png_b64(otsu_inv)},
        {"key": "sat_mask", "title": "4. Saturation (S > 25)", "fn": "cv2.threshold(S, 25)", "image": _encode_png_b64(sat_mask)},
        {"key": "combined", "title": "5. Combined (Otsu ∧ Sat)", "fn": "cv2.bitwise_and()", "image": _encode_png_b64(combined)},
        {"key": "morph_close", "title": "6. Morph Close (7×7)", "fn": "morphologyEx(CLOSE)", "image": _encode_png_b64(morph_close)},
        {"key": "morph_open", "title": "7. Morph Open (5×5)", "fn": "morphologyEx(OPEN)", "image": _encode_png_b64(morph_open)},
    ]

    meta = {
        "otsu_threshold": round(float(otsu_val), 1),
        "sat_threshold": 25,
        "num_raw_contours": int(num_raw_contours),
        "stage_used": fallback_stage,
    }
    return mask, contour, substeps, meta


def _segment_birefnet_with_debug(img_bgr):
    """Chạy BiRefNet_lite và ghi lại bản đồ xác suất sigmoid trước ngưỡng 0.5."""
    import torch
    from torchvision import transforms

    h, w = img_bgr.shape[:2]
    model, device, tf = _get_birefnet_model()
    rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
    pil_img = Image.fromarray(rgb)
    inp = tf(pil_img).unsqueeze(0).to(device)
    with torch.no_grad():
        preds = model(inp)[-1].sigmoid().cpu()

    pred = preds[0].squeeze()
    pred_pil = transforms.ToPILImage()(pred).resize((w, h), Image.BILINEAR)
    prob_u8 = np.array(pred_pil, dtype=np.uint8)
    prob_heatmap = cv2.applyColorMap(prob_u8, cv2.COLORMAP_INFERNO)
    raw_binary = (prob_u8 > 128).astype(np.uint8) * 255

    raw_contours, _ = cv2.findContours(raw_binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    mask, contour = _largest_contour_from_mask(raw_binary, h, w)
    if mask is None:
        raise RuntimeError("BiRefNet_lite did not detect a valid leaf contour.")

    substeps = [
        {"key": "prob_map", "title": "1. Sigmoid Probability Map", "fn": "BiRefNet_lite (1024→256)", "image": _encode_png_b64(prob_heatmap)},
        {"key": "raw_binary", "title": "2. Threshold (p > 0.50)", "fn": "prob > 128", "image": _encode_png_b64(raw_binary)},
    ]
    meta = {
        "device": str(device),
        "input_resolution": "1024×1024",
        "num_raw_contours": int(len(raw_contours)),
        "stage_used": "birefnet_sigmoid",
    }
    return mask, contour, substeps, meta


class PipelineSessionManager:
    """Quản lý các phiên debug pipeline trên RAM (LRU giới hạn MAX_SESSIONS)."""

    def __init__(self, max_sessions=MAX_SESSIONS):
        self.max_sessions = max_sessions
        self._sessions = OrderedDict()

    def create_session(self, raw_bgr, query_label, exclude_leaf_id=None):
        sid = uuid.uuid4().hex[:12]
        h, w = raw_bgr.shape[:2]
        self._sessions[sid] = {
            "created_at": time.time(),
            "query_label": query_label,
            "raw_bgr": raw_bgr.copy(),
            "exclude_leaf_id": exclude_leaf_id,
            "steps": {},
        }
        while len(self._sessions) > self.max_sessions:
            self._sessions.popitem(last=False)

        preview_bgr = raw_bgr
        if max(h, w) > 360:
            s = 360.0 / float(max(h, w))
            preview_bgr = cv2.resize(raw_bgr, (max(1, int(w * s)), max(1, int(h * s))), interpolation=cv2.INTER_AREA)

        return {
            "session_id": sid,
            "query_label": query_label,
            "orig_width": int(w),
            "orig_height": int(h),
            "channels": int(raw_bgr.shape[2]) if raw_bgr.ndim == 3 else 1,
            "raw_preview_b64": _encode_png_b64(preview_bgr),
        }

    def _get_session(self, sid):
        sess = self._sessions.get(sid)
        if sess is None:
            raise KeyError("Phiên debug đã hết hạn hoặc không tồn tại. Vui lòng chọn lại ảnh đầu vào.")
        self._sessions.move_to_end(sid)
        return sess

    def _invalidate_from(self, sess, start_step):
        for k in range(start_step, 7):
            sess["steps"].pop(k, None)

    def run_step(self, sid, step_num, engine, params=None):
        sess = self._get_session(sid)
        params = params or {}
        step_num = int(step_num)
        if step_num < 1 or step_num > 6:
            raise ValueError("Số bước pipeline phải nằm trong khoảng 1..6.")

        if step_num > 1 and (step_num - 1) not in sess["steps"]:
            raise ValueError(f"Cần chạy Bước {step_num - 1} trước khi thực thi Bước {step_num}.")

        self._invalidate_from(sess, step_num)

        if step_num == 1:
            return self._exec_step1(sess)
        if step_num == 2:
            return self._exec_step2(sess, params)
        if step_num == 3:
            return self._exec_step3(sess)
        if step_num == 4:
            return self._exec_step4(sess, engine, params)
        if step_num == 5:
            return self._exec_step5(sess, engine, params)
        return self._exec_step6(sess, engine)

    # ── BƯỚC 1: CHUẨN HÓA ẢNH 256×256 ──
    def _exec_step1(self, sess):
        t0 = time.perf_counter()
        raw_bgr = sess["raw_bgr"]
        h, w = raw_bgr.shape[:2]
        scale = STANDARD_IMAGE_SIZE / float(max(h, w))
        new_w = max(1, int(round(w * scale)))
        new_h = max(1, int(round(h * scale)))

        norm_bgr = normalize_leaf_image(raw_bgr, STANDARD_IMAGE_SIZE)
        gray = cv2.cvtColor(norm_bgr, cv2.COLOR_BGR2GRAY)

        border_pixels = np.concatenate([
            norm_bgr[0, :, :], norm_bgr[-1, :, :],
            norm_bgr[:, 0, :], norm_bgr[:, -1, :],
        ], axis=0)
        bg = np.median(border_pixels, axis=0).astype(np.uint8)
        bg_hex = "#{:02x}{:02x}{:02x}".format(int(bg[2]), int(bg[1]), int(bg[0]))
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        sess["steps"][1] = {
            "normalized_bgr": norm_bgr,
            "gray": gray,
            "latency_ms": latency_ms,
        }

        raw_vis = raw_bgr
        if max(h, w) > 416:
            rs = 416.0 / float(max(h, w))
            raw_vis = cv2.resize(raw_bgr, (max(1, int(round(w * rs))), max(1, int(round(h * rs)))), interpolation=cv2.INTER_AREA)

        return {
            "step": 1,
            "title": "Chuẩn hóa kích thước 256×256",
            "latency_ms": latency_ms,
            "metrics": {
                "orig_w": int(w),
                "orig_h": int(h),
                "target_px": int(STANDARD_IMAGE_SIZE),
                "orig_size": f"{w}×{h} px",
                "target_size": f"{STANDARD_IMAGE_SIZE}×{STANDARD_IMAGE_SIZE} px",
                "scaled_content": f"{new_w}×{new_h} px",
                "scale_factor": round(scale, 4),
                "pad_x": int((STANDARD_IMAGE_SIZE - new_w) // 2),
                "pad_y": int((STANDARD_IMAGE_SIZE - new_h) // 2),
                "bg_color_hex": bg_hex,
                "interpolation": "INTER_AREA" if scale < 1.0 else ("COPY" if (h == 256 and w == 256) else "INTER_LINEAR"),
            },
            "visuals": {
                "raw": _encode_png_b64(raw_vis),
                "normalized": _encode_png_b64(norm_bgr),
            },
        }

    # ── BƯỚC 2: TÁCH NỀN & ĐƯỜNG BAO (EXTRACT MASK) ──
    def _exec_step2(self, sess, params):
        t0 = time.perf_counter()
        seg_method = params.get("seg_method", "birefnet")
        if seg_method not in ("birefnet", "otsu"):
            seg_method = "birefnet"

        norm_bgr = sess["steps"][1]["normalized_bgr"]
        used_method = seg_method
        if seg_method == "birefnet":
            try:
                mask, contour, substeps, seg_meta = _segment_birefnet_with_debug(norm_bgr)
            except Exception as exc:
                mask, contour, substeps, seg_meta = _segment_otsu_with_debug(norm_bgr)
                used_method = "otsu_fallback"
                seg_meta["fallback_reason"] = str(exc)
        else:
            mask, contour, substeps, seg_meta = _segment_otsu_with_debug(norm_bgr)

        vis_contour = norm_bgr.copy()
        cv2.drawContours(vis_contour, [contour], -1, (0, 220, 120), 2)
        vis_cutout = cv2.bitwise_and(norm_bgr, norm_bgr, mask=mask)

        area_px = float(cv2.contourArea(contour))
        perimeter_px = float(cv2.arcLength(contour, True))
        fg_pct = round(float(np.count_nonzero(mask)) / float(mask.size) * 100.0, 2)
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        sess["steps"][2] = {
            "seg_method_requested": seg_method,
            "seg_method_used": used_method,
            "mask": mask,
            "contour": contour,
            "latency_ms": latency_ms,
        }

        return {
            "step": 2,
            "title": "Tách nền & Đường bao (Extract Mask)",
            "latency_ms": latency_ms,
            "seg_method_requested": seg_method,
            "seg_method_used": used_method,
            "metrics": {
                "area_px": round(area_px, 1),
                "perimeter_px": round(perimeter_px, 1),
                "foreground_pct": fg_pct,
                **seg_meta,
            },
            "substeps": substeps,
            "visuals": {
                "mask": _encode_png_b64(mask),
                "contour": _encode_png_b64(vis_contour),
                "masked_crop": _encode_png_b64(vis_cutout),
            },
        }

    # ── BƯỚC 3: TRÍCH RÚT 7 ĐẶC TRƯNG ──
    def _exec_step3(self, sess):
        t0 = time.perf_counter()
        norm_bgr = sess["steps"][1]["normalized_bgr"]
        gray = sess["steps"][1]["gray"]
        mask = sess["steps"][2]["mask"]
        contour = sess["steps"][2]["contour"]
        used_method = sess["steps"][2]["seg_method_used"]

        tc0 = time.perf_counter()
        color_6d, color_detail = extract_color_moments(norm_bgr, mask)
        hue_180d = extract_hue_histogram(norm_bgr, mask)
        rgb_96d = extract_rgb_histogram_96d(norm_bgr, mask)
        color_ms = round((time.perf_counter() - tc0) * 1000.0, 2)

        ts0 = time.perf_counter()
        shape_4d, shape_detail = extract_geometric_morphology(contour)
        hog_1764d = extract_hog_features(gray, mask)
        shape_ms = round((time.perf_counter() - ts0) * 1000.0, 2)

        tt0 = time.perf_counter()
        glcm_6d = extract_glcm_features(gray, mask)
        lbp_59d, lbp_map = extract_lbp_features(gray, mask)
        texture_ms = round((time.perf_counter() - tt0) * 1000.0, 2)

        core_16d = np.concatenate([color_6d, shape_4d, glcm_6d], axis=0).astype(np.float32)
        ext_lbp_75d = np.concatenate([core_16d, lbp_59d], axis=0).astype(np.float32)
        ext_hog_1780d = np.concatenate([core_16d, hog_1764d], axis=0).astype(np.float32)

        hog_stats = {
            "dim": int(len(hog_1764d)),
            "mean": round(float(np.mean(hog_1764d)), 4),
            "std": round(float(np.std(hog_1764d)), 4),
            "max": round(float(np.max(hog_1764d)), 4),
            "energy": round(float(np.sum(hog_1764d ** 2)), 4),
            "orientations": 9,
            "cell_size": "8×8 px",
            "block_size": "2×2 cells",
            "input_size": "64×64 px",
        }
        lbp_stats = {
            "dim": int(len(lbp_59d)),
            "entropy": round(float(-np.sum(lbp_59d * np.log2(lbp_59d + 1e-12))), 4),
            "uniform_peak_bin": int(np.argmax(lbp_59d)),
            "uniform_peak_val": round(float(np.max(lbp_59d)), 4),
            "params": "P=8, R=1 (Uniform)",
        }
        features_dict = {
            "color": color_detail,
            "shape": shape_detail,
            "texture": {
                "glcm_contrast": float(glcm_6d[0]),
                "glcm_dissimilarity": float(glcm_6d[1]),
                "glcm_homogeneity": float(glcm_6d[2]),
                "glcm_asm": float(glcm_6d[3]),
                "glcm_energy": float(glcm_6d[4]),
                "glcm_correlation": float(glcm_6d[5]),
            },
            "hog_stats": hog_stats,
            "lbp_stats": lbp_stats,
        }

        feat_res = {
            "normalized_bgr": norm_bgr,
            "mask": mask,
            "contour": contour,
            "seg_method_used": used_method,
            "width": STANDARD_IMAGE_SIZE,
            "height": STANDARD_IMAGE_SIZE,
            "core_16d": core_16d,
            "lbp_59d": lbp_59d,
            "hog_1764d": hog_1764d,
            "hue_hist_180d": hue_180d,
            "rgb_hist_96d": rgb_96d,
            "ext_lbp_75d": ext_lbp_75d,
            "ext_hog_1780d": ext_hog_1780d,
            "features_dict": features_dict,
            "lbp_map": lbp_map,
        }

        vis_bundle = build_leaf_visuals(feat_res)
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        sess["steps"][3] = {
            "feat_res": feat_res,
            "vis_bundle": vis_bundle,
            "latency_ms": latency_ms,
        }

        core_summary = [
            {
                "index": i + 1,
                "key": k,
                "label": CORE_FEATURE_LABELS[k][0],
                "group": CORE_FEATURE_LABELS[k][1],
                "raw": round(float(core_16d[i]), 4),
            }
            for i, k in enumerate(CORE_FEATURE_NAMES)
        ]

        return {
            "step": 3,
            "title": "Trích rút 7 đặc trưng thị giác",
            "latency_ms": latency_ms,
            "group_timings_ms": {
                "color": color_ms,
                "shape": shape_ms,
                "texture": texture_ms,
            },
            "core_16d_summary": core_summary,
            "features_dict": features_dict,
            "color_swatch_hex": vis_bundle["color_swatch_hex"],
            "hue_hist_180d": vis_bundle["hue_hist_180d"],
            "rgb_hist_channels": vis_bundle["rgb_hist_channels"],
            "lbp_59d": vis_bundle["lbp_59d"],
            "visuals": {
                "shape_overlay": vis_bundle["visuals"]["shape_overlay"],
                "hog_overlay": vis_bundle["visuals"]["hog_overlay"],
                "hue_heatmap": vis_bundle["visuals"]["hue_heatmap"],
                "glcm_heatmap": vis_bundle["visuals"]["glcm_heatmap"],
                "lbp_map": vis_bundle["visuals"]["lbp_map"],
            },
        }

    # ── BƯỚC 4: CHUẨN HÓA Z-SCORE, BLOCK L2-NORM & CHIẾU PCA ──
    def _exec_step4(self, sess, engine, params):
        t0 = time.perf_counter()
        feature_set = params.get("feature_set", "ext_pca_95")
        if feature_set not in FEATURE_SET_META:
            feature_set = "ext_pca_95"
        weight_mode = params.get("weight_mode", "balanced")
        if weight_mode not in WEIGHT_MODE_LABELS:
            weight_mode = "balanced"
        custom_weights = params.get("weights") if weight_mode == "custom" else None

        feat_res = sess["steps"][3]["feat_res"]
        norm_q = engine._normalize_query(feat_res)
        active_weights = resolve_block_weights(feature_set, weight_mode, custom_weights)
        weight_info = engine._build_weight_info(feature_set, weight_mode, active_weights)

        if feature_set in ("core_16d", "ext_lbp_75d", "ext_hog_1780d"):
            if weight_mode == "raw_zscore":
                if feature_set == "core_16d":
                    q_vec = norm_q["core_norm"]
                elif feature_set == "ext_lbp_75d":
                    q_vec = norm_q["ext_lbp_raw"]
                else:
                    q_vec = norm_q["ext_hog_raw"]
            else:
                q_vec = compose_block_weighted(norm_q["blocks"], active_weights)
            raw_dim = int(q_vec.shape[0])
        elif feature_set == "ext_pca_95":
            q_vec = norm_q["pca_95"]
            raw_dim = 1839
        elif feature_set == "hue_hist_180d":
            q_vec = feat_res["hue_hist_180d"]
            raw_dim = 180
        else:
            q_vec = feat_res["rgb_hist_96d"]
            raw_dim = 96

        core_rows = []
        for idx, name in enumerate(CORE_FEATURE_NAMES):
            label, group, desc = CORE_FEATURE_LABELS[name]
            core_rows.append({
                "index": idx + 1,
                "key": name,
                "label": label,
                "group": group,
                "raw": round(float(feat_res["core_16d"][idx]), 4),
                "db_mean": round(float(engine.core_mean[idx]), 4),
                "db_std": round(float(engine.core_std[idx]), 4),
                "zscore": round(float(norm_q["core_norm"][idx]), 4),
            })

        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        sess["steps"][4] = {
            "feature_set": feature_set,
            "weight_mode": weight_mode,
            "active_weights": active_weights,
            "weight_info": weight_info,
            "norm_q": norm_q,
            "q_vec": q_vec,
            "core_rows": core_rows,
            "latency_ms": latency_ms,
        }

        return {
            "step": 4,
            "title": "Chuẩn hóa Z-Score, Block L2-Norm & PCA",
            "latency_ms": latency_ms,
            "feature_set": feature_set,
            "feature_set_label": FEATURE_SET_META[feature_set]["label"],
            "weight_info": weight_info,
            "vector_stats": {
                "raw_dim": raw_dim,
                "active_dim": int(q_vec.shape[0]),
                "l2_norm": round(float(np.linalg.norm(q_vec)), 4),
                "min_val": round(float(np.min(q_vec)), 4),
                "max_val": round(float(np.max(q_vec)), 4),
                "sample_head": [round(float(x), 4) for x in q_vec[:12]],
            },
            "query_pca_3d": [round(float(x), 4) for x in norm_q["pca_vis_3d"]],
            "core_16d_rows": core_rows,
        }

    # ── BƯỚC 5: TÍNH KHOẢNG CÁCH & XẾP HẠNG TOP-K ──
    def _exec_step5(self, sess, engine, params):
        t0 = time.perf_counter()
        s3 = sess["steps"][3]
        s4 = sess["steps"][4]
        feat_res = s3["feat_res"]
        feature_set = s4["feature_set"]
        weight_mode = s4["weight_mode"]
        active_weights = s4["active_weights"]
        norm_q = s4["norm_q"]
        q_core = norm_q["core_norm"]
        q_blocks = norm_q["blocks"]

        is_hist = FEATURE_SET_META[feature_set]["kind"] == "histogram"
        allowed_metrics = (
            ("chi_square", "intersection", "bhattacharyya", "cosine", "euclidean")
            if is_hist
            else ("cosine", "euclidean", "manhattan")
        )
        default_metric = "chi_square" if is_hist else "cosine"
        metric = params.get("metric", default_metric)
        if metric not in allowed_metrics:
            metric = default_metric
        top_k = max(1, min(20, int(params.get("top_k", 5))))

        d_color = np.linalg.norm(engine.core_norm[:, IDX_COLOR] - q_core[IDX_COLOR], axis=1) / np.sqrt(6.0)
        d_shape = np.linalg.norm(engine.core_norm[:, IDX_SHAPE] - q_core[IDX_SHAPE], axis=1) / np.sqrt(4.0)
        d_texture = np.linalg.norm(engine.core_norm[:, IDX_TEXTURE] - q_core[IDX_TEXTURE], axis=1) / np.sqrt(6.0)
        d_lbp = np.linalg.norm(engine.lbp_norm - norm_q["lbp_norm"], axis=1) / np.sqrt(59.0)
        d_hog = np.linalg.norm(engine.hog_norm - norm_q["hog_norm"], axis=1) / np.sqrt(1764.0)
        core_raw_euc_all = np.linalg.norm(engine.core_norm - q_core, axis=1) / np.sqrt(16.0)

        if feature_set in ("core_16d", "ext_lbp_75d", "ext_hog_1780d"):
            if weight_mode == "raw_zscore":
                db_m = engine.core_norm if feature_set == "core_16d" else (
                    engine.ext_lbp_raw_norm if feature_set == "ext_lbp_75d" else engine.ext_hog_raw_norm
                )
                total_dists, sim_scores = _compute_vector_distances(db_m, s4["q_vec"], metric, unit_blocks=False)
            elif metric == "manhattan":
                total_dists, sim_scores = _compute_block_manhattan(engine.db_blocks, q_blocks, active_weights)
            else:
                db_m = compose_block_weighted(engine.db_blocks, active_weights)
                total_dists, sim_scores = _compute_vector_distances(db_m, s4["q_vec"], metric, unit_blocks=True)
        elif feature_set == "ext_pca_95":
            total_dists, sim_scores = _compute_vector_distances(engine.ext_pca_95, s4["q_vec"], metric, unit_blocks=False)
        elif feature_set == "hue_hist_180d":
            total_dists, sim_scores = _compute_histogram_distances(engine.hue_hist, feat_res["hue_hist_180d"], metric)
        else:
            total_dists, sim_scores = _compute_histogram_distances(engine.rgb_hist, feat_res["rgb_hist_96d"], metric)

        valid_mask = np.ones(len(engine.leaf_ids), dtype=bool)
        exclude_leaf_id = sess.get("exclude_leaf_id")
        if exclude_leaf_id:
            exclude_mask = engine.leaf_ids == str(exclude_leaf_id)
            if np.any(exclude_mask):
                total_dists = total_dists.copy()
                core_raw_euc_all = core_raw_euc_all.copy()
                total_dists[exclude_mask] = np.inf
                core_raw_euc_all[exclude_mask] = np.inf
                valid_mask = ~exclude_mask

        finite_dists = total_dists[valid_mask]
        top_indices = np.argsort(total_dists)[:top_k]
        results = []
        for rank, idx in enumerate(top_indices, start=1):
            results.append({
                "rank": rank,
                "leaf_id": str(engine.leaf_ids[idx]),
                "filename": str(engine.filenames[idx]),
                "image_path": str(engine.image_paths[idx]),
                "image_url": f"/dataset/{engine.image_paths[idx]}",
                "species_code": str(engine.species_codes[idx]),
                "species_name_vi": str(engine.species_names_vi[idx]),
                "species_name_en": str(engine.species_names_en[idx]),
                "scientific_name": str(engine.scientific_names[idx]),
                "similarity_pct": round(float(sim_scores[idx]), 2),
                "total_dist": round(float(total_dists[idx]), 4),
                "dist_color": round(float(d_color[idx]), 4),
                "dist_shape": round(float(d_shape[idx]), 4),
                "dist_texture": round(float(d_texture[idx]), 4),
                "dist_lbp": round(float(d_lbp[idx]), 4),
                "dist_hog": round(float(d_hog[idx]), 4),
            })

        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        sess["steps"][5] = {
            "metric": metric,
            "top_k": top_k,
            "top1_dist": float(total_dists[top_indices[0]]),
            "core_raw_euc_min": float(np.min(core_raw_euc_all)),
            "results": results,
            "latency_ms": latency_ms,
        }

        return {
            "step": 5,
            "title": "Tính khoảng cách & Xếp hạng Top-K",
            "latency_ms": latency_ms,
            "metric": metric,
            "metric_label": METRIC_LABELS.get(metric, metric),
            "top_k": top_k,
            "scan_stats": {
                "scanned_images": int(np.count_nonzero(valid_mask)),
                "min_dist": round(float(np.min(finite_dists)), 4),
                "median_dist": round(float(np.median(finite_dists)), 4),
                "max_dist": round(float(np.max(finite_dists)), 4),
            },
            "results": results,
        }

    # ── BƯỚC 6: KIỂM ĐỊNH OOD & XUẤT KẾT QUẢ CUỐI CÙNG ──
    def _exec_step6(self, sess, engine):
        t0 = time.perf_counter()
        s3 = sess["steps"][3]
        s4 = sess["steps"][4]
        s5 = sess["steps"][5]

        ood_info = engine._assess_ood(
            feature_set=s4["feature_set"],
            metric=s5["metric"],
            weight_mode=s4["weight_mode"],
            top1_dist=s5["top1_dist"],
            core_raw_euc_min=s5["core_raw_euc_min"],
            top_species_codes=[r["species_code"] for r in s5["results"]],
        )
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        sess["steps"][6] = {"ood_info": ood_info, "latency_ms": latency_ms}

        timings = {f"step{k}": sess["steps"][k]["latency_ms"] for k in range(1, 7)}
        total_ms = round(sum(timings.values()), 2)

        # Gói intermediate chuẩn để nút "Đối chiếu Side-by-Side" ở Bước 6 mở được ngay modal 4 tab
        vis_bundle = s3["vis_bundle"]
        feat_res = s3["feat_res"]
        intermediate = {
            "feature_set": s4["feature_set"],
            "feature_set_label": FEATURE_SET_META[s4["feature_set"]]["label"],
            "feature_dim": int(s4["q_vec"].shape[0]),
            "metric": s5["metric"],
            "metric_label": METRIC_LABELS.get(s5["metric"], s5["metric"]),
            "seg_method_used": feat_res["seg_method_used"],
            "weight_info": s4["weight_info"],
            "ood": ood_info,
            "features_dict": feat_res["features_dict"],
            "core_16d_rows": s4["core_rows"],
            "lbp_59d": vis_bundle["lbp_59d"],
            "hue_hist_180d": vis_bundle["hue_hist_180d"],
            "rgb_hist_channels": vis_bundle["rgb_hist_channels"],
            "radar": vis_bundle["radar"],
            "color_swatch_hex": vis_bundle["color_swatch_hex"],
            "visuals": vis_bundle["visuals"],
        }

        return {
            "step": 6,
            "title": "Kiểm định OOD & Xuất kết quả Top-K",
            "latency_ms": latency_ms,
            "total_pipeline_ms": total_ms,
            "step_timings_ms": timings,
            "ood": ood_info,
            "results": s5["results"],
            "intermediate": intermediate,
        }
