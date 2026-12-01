"""
src/feature_extractor.py — Trích xuất đặc trưng chuẩn hóa 100% theo Báo cáo CBLIR (Nhóm 1 - Lớp 2)

Chỉ giữ lại các nhóm đặc trưng xuất hiện trong Báo cáo (Bảng 5 & Mục 3.1–3.4):
  1. Màu sắc (3.1):
     - HSV Color Moments 6D (H/S/V Mean, Std) + Skewness 9D tham khảo
     - Hue Histogram 180D (L1-normalized, thang OpenCV 0–180)
     - RGB Histogram 96D (32 bins × 3 kênh, L1-normalized)
  2. Kết cấu & gân lá (3.2):
     - GLCM 6D (Contrast, Dissimilarity, Homogeneity, ASM, Energy, Correlation)
     - Uniform LBP Histogram 59D (P=8, R=1, method='uniform')
  3. Hình dạng & mép lá (3.3):
     - Chỉ số hình thái học 4D (Aspect Ratio, Circularity, Solidity, Extent)
       + Eccentricity tham khảo (Mục 3.3.1e)
     - HOG 1764D (ảnh 64×64, cell 8×8, block 2×2, 9 hướng, chuẩn L2-Hys)

Các bộ vector tổng hợp (Mục 3.4):
  - Bộ 1 (Core Handcrafted - 16D): Color 6D + Shape 4D + Texture 6D
  - Bộ 2A (Extended LBP - 75D): Bộ 1 (16D) + Uniform LBP (59D)
  - Bộ 2B (Extended HOG - 1780D): Bộ 1 (16D) + HOG (1764D)

Phân đoạn ảnh truy vấn:
  - Mặc định: BiRefNet_lite (tách viền chính xác, tự động fallback về Otsu nếu lỗi)
  - Tùy chọn thứ 2: Otsu + Saturation + Hình thái học (Morphology)
"""

import os
import cv2
import numpy as np
from PIL import Image
from skimage.feature import graycomatrix, graycoprops, local_binary_pattern, hog

# ─── HẰNG SỐ ĐẶC TRƯNG CỐT LÕI (BỘ 1 - 16 CHIỀU) ───
CORE_FEATURE_NAMES = [
    # Color (6D: index 0..6)
    "color_h_mean",
    "color_h_std",
    "color_s_mean",
    "color_s_std",
    "color_v_mean",
    "color_v_std",
    # Shape (4D: index 6..10)
    "aspect_ratio",
    "circularity",
    "solidity",
    "extent",
    # Texture GLCM (6D: index 10..16)
    "glcm_contrast",
    "glcm_dissimilarity",
    "glcm_homogeneity",
    "glcm_asm",
    "glcm_energy",
    "glcm_correlation",
]

CORE_FEATURE_LABELS = {
    "color_h_mean": ("H Mean", "Color", "Sắc độ trung bình (0–180)"),
    "color_h_std": ("H Std", "Color", "Độ lệch chuẩn sắc độ"),
    "color_s_mean": ("S Mean", "Color", "Độ bão hòa màu trung bình"),
    "color_s_std": ("S Std", "Color", "Độ lệch chuẩn độ bão hòa"),
    "color_v_mean": ("V Mean", "Color", "Độ sáng trung bình"),
    "color_v_std": ("V Std", "Color", "Độ lệch chuẩn độ sáng"),
    "aspect_ratio": ("Aspect Ratio", "Shape", "Tỷ lệ khung bao W / H"),
    "circularity": ("Circularity", "Shape", "Độ tròn 4πA / P²"),
    "solidity": ("Solidity", "Shape", "Độ đặc lồi Area / ConvexHull"),
    "extent": ("Extent", "Shape", "Độ lấp đầy khung bao"),
    "glcm_contrast": ("GLCM Contrast", "Texture", "Độ tương phản gân lá"),
    "glcm_dissimilarity": ("GLCM Dissimilarity", "Texture", "Độ khác biệt mức xám"),
    "glcm_homogeneity": ("GLCM Homogeneity", "Texture", "Độ đồng nhất bề mặt"),
    "glcm_asm": ("GLCM ASM", "Texture", "Angular Second Moment"),
    "glcm_energy": ("GLCM Energy", "Texture", "Năng lượng kết cấu √ASM"),
    "glcm_correlation": ("GLCM Correlation", "Texture", "Độ tương quan hướng gân"),
}

STANDARD_IMAGE_SIZE = 256
HOG_TARGET_SIZE = (64, 64)
GLCM_LEVELS = 32
GLCM_DISTANCES = [1, 3]
GLCM_ANGLES = [0.0, np.pi / 4.0, np.pi / 2.0, 3.0 * np.pi / 4.0]
LBP_POINTS = 8
LBP_RADIUS = 1
LBP_UNIFORM_BINS = LBP_POINTS * (LBP_POINTS - 1) + 3  # 59 bins
HUE_BINS = 180
RGB_BINS_PER_CHANNEL = 32  # 32 x 3 = 96D

# ─── BIREFNET SINGLETON (LAZY LOADED) ───
_BIREFNET_MODEL = None
_BIREFNET_DEVICE = None
_BIREFNET_TRANSFORM = None


def _get_birefnet_model():
    """Tải một lần duy nhất mô hình BiRefNet_lite vào GPU/CPU."""
    global _BIREFNET_MODEL, _BIREFNET_DEVICE, _BIREFNET_TRANSFORM
    if _BIREFNET_MODEL is None:
        import torch
        from torchvision import transforms
        from transformers import AutoModelForImageSegmentation

        _BIREFNET_DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
        _BIREFNET_TRANSFORM = transforms.Compose([
            transforms.Resize((1024, 1024)),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
        ])
        model = AutoModelForImageSegmentation.from_pretrained(
            "ZhengPeng7/BiRefNet_lite",
            trust_remote_code=True,
        )
        model.to(_BIREFNET_DEVICE)
        model.eval()
        _BIREFNET_MODEL = model
    return _BIREFNET_MODEL, _BIREFNET_DEVICE, _BIREFNET_TRANSFORM


def normalize_leaf_image(img_bgr, target_size=STANDARD_IMAGE_SIZE):
    """
    Chuẩn hóa ảnh về kích thước vuông target_size × target_size (256×256)
    bảo toàn tỷ lệ khung hình bằng đệm nền (Báo cáo Mục 1.3.2).
    """
    h, w = img_bgr.shape[:2]
    if h == target_size and w == target_size:
        return img_bgr.copy()

    scale = target_size / float(max(h, w))
    new_w = max(1, int(round(w * scale)))
    new_h = max(1, int(round(h * scale)))
    interp = cv2.INTER_AREA if scale < 1.0 else cv2.INTER_LINEAR
    resized = cv2.resize(img_bgr, (new_w, new_h), interpolation=interp)

    # Lấy màu nền trung vị dọc 4 cạnh ảnh để đệm tự nhiên
    border_pixels = np.concatenate([
        resized[0, :, :],
        resized[-1, :, :],
        resized[:, 0, :],
        resized[:, -1, :],
    ], axis=0)
    bg_color = np.median(border_pixels, axis=0).astype(np.uint8)

    canvas = np.empty((target_size, target_size, 3), dtype=np.uint8)
    canvas[:, :] = bg_color
    y_off = (target_size - new_h) // 2
    x_off = (target_size - new_w) // 2
    canvas[y_off:y_off + new_h, x_off:x_off + new_w] = resized
    return canvas


def _largest_contour_from_mask(binary_mask, h, w):
    contours, _ = cv2.findContours(binary_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if contours:
        largest = max(contours, key=cv2.contourArea)
        if cv2.contourArea(largest) > 100:
            clean = np.zeros((h, w), dtype=np.uint8)
            cv2.drawContours(clean, [largest], -1, 255, thickness=cv2.FILLED)
            return clean, largest
    return None, None


def _segment_otsu(img_bgr):
    """Thuật toán tách nền truyền thống: Otsu + Saturation + Morphology (Báo cáo Mục III)."""
    h, w = img_bgr.shape[:2]
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    _, otsu_inv = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

    sat = hsv[:, :, 1]
    _, sat_mask = cv2.threshold(sat, 25, 255, cv2.THRESH_BINARY)
    combined = cv2.bitwise_and(otsu_inv, sat_mask)

    kernel_close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    kernel_open = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    cleaned = cv2.morphologyEx(combined, cv2.MORPH_CLOSE, kernel_close)
    cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_OPEN, kernel_open)

    mask, contour = _largest_contour_from_mask(cleaned, h, w)
    if mask is not None and cv2.contourArea(contour) >= 500:
        return mask, contour

    mask, contour = _largest_contour_from_mask(sat_mask, h, w)
    if mask is not None and cv2.contourArea(contour) >= 500:
        return mask, contour

    fallback = np.zeros((h, w), dtype=np.uint8)
    fallback[int(h * 0.1):int(h * 0.9), int(w * 0.1):int(w * 0.9)] = 255
    mask, contour = _largest_contour_from_mask(fallback, h, w)
    return mask, contour


def segment_leaf(img_bgr, method="birefnet", provided_mask=None):
    """
    Phân đoạn phiến lá trả về (binary_mask, largest_contour, used_method).
    - provided_mask: dùng trực tiếp mask nhị phân có sẵn (nạp dataset chuẩn).
    - method='birefnet' (mặc định): dùng BiRefNet_lite, tự fallback về Otsu nếu lỗi.
    - method='otsu': dùng thuật toán truyền thống Otsu + Saturation + Morphology.
    """
    h, w = img_bgr.shape[:2]

    if provided_mask is not None:
        m = provided_mask
        if m.ndim == 3:
            m = cv2.cvtColor(m, cv2.COLOR_BGR2GRAY)
        if m.shape[:2] != (h, w):
            m = cv2.resize(m, (w, h), interpolation=cv2.INTER_NEAREST)
        bin_m = (m > 127).astype(np.uint8) * 255
        mask, contour = _largest_contour_from_mask(bin_m, h, w)
        if mask is not None:
            return mask, contour, "precomputed"

    if method == "birefnet":
        try:
            import torch
            from torchvision import transforms

            model, device, tf = _get_birefnet_model()
            rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
            pil_img = Image.fromarray(rgb)
            inp = tf(pil_img).unsqueeze(0).to(device)
            with torch.no_grad():
                preds = model(inp)[-1].sigmoid().cpu()
            pred = preds[0].squeeze()
            pred_pil = transforms.ToPILImage()(pred).resize((w, h), Image.BILINEAR)
            binary_mask = (np.array(pred_pil) > 128).astype(np.uint8) * 255
            mask, contour = _largest_contour_from_mask(binary_mask, h, w)
            if mask is not None:
                return mask, contour, "birefnet"
        except Exception as exc:
            print(f"[Warning] BiRefNet_lite unavailable ({exc}); falling back to Otsu.")
            mask, contour = _segment_otsu(img_bgr)
            return mask, contour, "otsu_fallback"

    mask, contour = _segment_otsu(img_bgr)
    return mask, contour, "otsu"


# =========================================================================
# 3.1 NHÓM ĐẶC TRƯNG MÀU SẮC (COLOR FEATURES)
# =========================================================================

def extract_color_moments(img_bgr, mask=None):
    """
    Mục 3.1.2: HSV Color Moments.
    Trả về (moments_6d, moments_9d_dict):
      - 6D cốt lõi (Bộ 1): H_mean, H_std, S_mean, S_std, V_mean, V_std
      - Skewness bổ sung tham khảo (m3 = sign(E[(x-mu)^3]) * |E[(x-mu)^3]|^(1/3))
    """
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
    if mask is not None and np.count_nonzero(mask) > 0:
        pixels = hsv[mask > 0].astype(np.float32)
    else:
        pixels = hsv.reshape(-1, 3).astype(np.float32)

    h, s, v = pixels[:, 0], pixels[:, 1], pixels[:, 2]
    h_mean, h_std = float(np.mean(h)), float(np.std(h))
    s_mean, s_std = float(np.mean(s)), float(np.std(s))
    v_mean, v_std = float(np.mean(v)), float(np.std(v))

    def _skew(vals, mu):
        m3 = float(np.mean((vals - mu) ** 3))
        return float(np.sign(m3) * (abs(m3) ** (1.0 / 3.0)))

    moments_6d = np.array([h_mean, h_std, s_mean, s_std, v_mean, v_std], dtype=np.float32)
    detail = {
        "h_mean": h_mean,
        "h_std": h_std,
        "h_skew": _skew(h, h_mean),
        "s_mean": s_mean,
        "s_std": s_std,
        "s_skew": _skew(s, s_mean),
        "v_mean": v_mean,
        "v_std": v_std,
        "v_skew": _skew(v, v_mean),
    }
    return moments_6d, detail


def extract_hue_histogram(img_bgr, mask=None, bins=HUE_BINS):
    """Mục 3.1.2: Hue Histogram 180 bins chuẩn hóa L1 (tổng = 1.0)."""
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
    hist = cv2.calcHist([hsv], [0], mask, [bins], [0, bins]).flatten().astype(np.float32)
    total = float(np.sum(hist))
    if total > 0:
        hist /= total
    return hist


def extract_rgb_histogram_96d(img_bgr, mask=None, bins_per_channel=RGB_BINS_PER_CHANNEL):
    """Mục 3.1.1: RGB Histogram 96D (32 bins × 3 kênh R, G, B), chuẩn hóa L1 từng kênh."""
    rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
    parts = []
    for ch in range(3):
        h_ch = cv2.calcHist([rgb], [ch], mask, [bins_per_channel], [0, 256]).flatten().astype(np.float32)
        s = float(np.sum(h_ch))
        if s > 0:
            h_ch /= s
        parts.append(h_ch)
    combined = np.concatenate(parts, axis=0)
    # Chuẩn hóa tổng toàn vector = 1.0 để khớp công thức Histogram Intersection / Chi-Square
    total = float(np.sum(combined))
    if total > 0:
        combined /= total
    return combined.astype(np.float32)


# =========================================================================
# 3.2 NHÓM ĐẶC TRƯNG KẾT CẤU & GÂN LÁ (TEXTURE FEATURES)
# =========================================================================

def extract_glcm_features(gray_img, mask=None):
    """
    Mục 3.2.1: GLCM 6 chỉ số cốt lõi (Contrast, Dissimilarity, Homogeneity, ASM, Energy, Correlation).
    Tính trên vùng khung bao lá đã áp dụng mask nhằm giảm nhiễu nền.
    """
    if mask is not None and np.count_nonzero(mask) > 50:
        masked_gray = cv2.bitwise_and(gray_img, gray_img, mask=mask)
        ys, xs = np.where(mask > 0)
        roi = masked_gray[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    else:
        roi = gray_img

    gray_quant = (roi // (256 // GLCM_LEVELS)).astype(np.uint8)
    glcm = graycomatrix(
        gray_quant,
        distances=GLCM_DISTANCES,
        angles=GLCM_ANGLES,
        levels=GLCM_LEVELS,
        symmetric=True,
        normed=True,
    )
    contrast = float(graycoprops(glcm, "contrast").mean())
    dissimilarity = float(graycoprops(glcm, "dissimilarity").mean())
    homogeneity = float(graycoprops(glcm, "homogeneity").mean())
    asm = float(graycoprops(glcm, "ASM").mean())
    energy = float(graycoprops(glcm, "energy").mean())
    correlation = float(graycoprops(glcm, "correlation").mean())

    return np.array(
        [contrast, dissimilarity, homogeneity, asm, energy, correlation],
        dtype=np.float32,
    )


def extract_lbp_features(gray_img, mask=None, P=LBP_POINTS, R=LBP_RADIUS, method="uniform"):
    """
    Mục 3.2.2: Uniform LBP Histogram 59D (P=8, R=1) mô tả vi kết cấu biểu bì lá.
    Trả về (hist_59d L1-normalized, lbp_map).
    """
    lbp_map = local_binary_pattern(gray_img, P=P, R=R, method=method)
    num_bins = P * (P - 1) + 3 if method == "uniform" else 256
    if mask is not None and np.count_nonzero(mask) > 0:
        vals = lbp_map[mask > 0]
    else:
        vals = lbp_map.flatten()

    hist, _ = np.histogram(vals, bins=num_bins, range=(0, num_bins))
    hist = hist.astype(np.float32)
    total = float(np.sum(hist))
    if total > 0:
        hist /= total
    return hist, lbp_map


# =========================================================================
# 3.3 NHÓM ĐẶC TRƯNG HÌNH DẠNG & MÉP LÁ (SHAPE FEATURES)
# =========================================================================

def extract_geometric_morphology(contour):
    """
    Mục 3.3.1: 4 chỉ số hình thái học cốt lõi cho Bộ 1:
      - aspect_ratio, circularity, solidity, extent
    Kèm eccentricity (Mục 3.3.1e), area, perimeter để hiển thị tham khảo.
    """
    area = float(cv2.contourArea(contour))
    perimeter = float(cv2.arcLength(contour, True))
    circularity = float(4.0 * np.pi * area / (perimeter * perimeter + 1e-6))

    hull = cv2.convexHull(contour)
    hull_area = float(cv2.contourArea(hull))
    solidity = float(area / (hull_area + 1e-6))

    _, _, bw, bh = cv2.boundingRect(contour)
    aspect_ratio = float(bw / float(bh)) if bh > 0 else 1.0
    extent = float(area / (float(bw * bh) + 1e-6))

    eccentricity = 0.0
    if len(contour) >= 5:
        try:
            ellipse = cv2.fitEllipse(contour)
            axes = ellipse[1]
            major = max(axes)
            minor = min(axes)
            if major > 0:
                ratio = min(minor / major, 1.0)
                eccentricity = float(np.sqrt(max(0.0, 1.0 - ratio * ratio)))
        except Exception:
            eccentricity = 0.0

    vec_4d = np.array([aspect_ratio, circularity, solidity, extent], dtype=np.float32)
    detail = {
        "aspect_ratio": aspect_ratio,
        "circularity": circularity,
        "solidity": solidity,
        "extent": extent,
        "eccentricity": eccentricity,
        "area": area,
        "perimeter": perimeter,
    }
    return vec_4d, detail


def extract_hog_features(gray_img, mask=None, target_size=HOG_TARGET_SIZE):
    """
    Mục 3.3.2: HOG 1764D (ảnh 64×64, cell 8×8, block 2×2, 9 hướng, chuẩn L2-Hys).
    Áp dụng mask vùng lá trước khi resize để tập trung vào mép và gân lá.
    """
    if mask is not None and np.count_nonzero(mask) > 50:
        leaf_only = cv2.bitwise_and(gray_img, gray_img, mask=mask)
    else:
        leaf_only = gray_img

    resized = cv2.resize(leaf_only, target_size, interpolation=cv2.INTER_AREA)
    feats = hog(
        resized,
        orientations=9,
        pixels_per_cell=(8, 8),
        cells_per_block=(2, 2),
        block_norm="L2-Hys",
    )
    return feats.astype(np.float32)


# =========================================================================
# HÀM TRÍCH XUẤT TỔNG HỢP THEO BÁO CÁO (BỘ 1 & BỘ 2)
# =========================================================================

def extract_leaf_features(image_or_path, seg_method="birefnet", provided_mask=None):
    """
    Trích xuất trọn bộ đặc trưng theo Báo cáo CBLIR cho một ảnh lá cây.
    Đầu vào: đường dẫn ảnh hoặc numpy BGR ndarray.
    Đầu ra: dict chứa:
      - normalized_bgr: ảnh đã chuẩn hóa 256×256
      - mask, contour, seg_method_used
      - core_16d (16D): Bộ 1 [Color 6D, Shape 4D, Texture 6D]
      - lbp_59d (59D), hog_1764d (1764D), hue_hist_180d (180D), rgb_hist_96d (96D)
      - ext_lbp_75d (75D): Bộ 2A [Core 16D + LBP 59D]
      - ext_hog_1780d (1780D): Bộ 2B [Core 16D + HOG 1764D]
      - features_dict: cấu trúc đầy đủ để lưu SQLite và hiển thị UI
      - lbp_map: ảnh bản đồ LBP phục vụ trực quan hóa
    """
    if isinstance(image_or_path, str):
        if not os.path.exists(image_or_path):
            raise FileNotFoundError(f"Image not found: {image_or_path}")
        raw_img = cv2.imread(image_or_path)
    else:
        raw_img = image_or_path.copy()

    if raw_img is None:
        raise ValueError("Failed to decode input image.")

    img_bgr = normalize_leaf_image(raw_img, STANDARD_IMAGE_SIZE)
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    mask, contour, used_method = segment_leaf(img_bgr, method=seg_method, provided_mask=provided_mask)

    color_6d, color_detail = extract_color_moments(img_bgr, mask)
    hue_180d = extract_hue_histogram(img_bgr, mask)
    rgb_96d = extract_rgb_histogram_96d(img_bgr, mask)

    shape_4d, shape_detail = extract_geometric_morphology(contour)
    hog_1764d = extract_hog_features(gray, mask)

    glcm_6d = extract_glcm_features(gray, mask)
    lbp_59d, lbp_map = extract_lbp_features(gray, mask)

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

    return {
        "normalized_bgr": img_bgr,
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
