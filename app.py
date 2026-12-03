"""
app.py — Flask Web Application & REST API cho Hệ thống CBLIR (CSDL & Tìm kiếm Ảnh Lá Cây)
Chạy: venv/Scripts/python app.py
Truy cập: http://localhost:5000
"""

import os
import sys
import json
import cv2
import numpy as np
from flask import Flask, render_template, request, jsonify, send_from_directory

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from src import database
from src.feature_extractor import (
    extract_leaf_features,
    CORE_FEATURE_NAMES,
    CORE_FEATURE_LABELS,
)
from src.search_engine import (
    LeafSearchEngine,
    FEATURE_SET_META,
    METRIC_LABELS,
    DEFAULT_BLOCK_WEIGHTS,
    build_leaf_visuals,
)
from src.pipeline_debugger import PipelineSessionManager
from src.wiki_formula_demo import build_formula_walkthrough, inspect_formula_point
from extract_features import rebuild_cache_from_db, DB_PATH, CACHE_PATH, EVAL_JSON_PATH

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
DATASET_DIR = os.path.join(PROJECT_ROOT, "dataset")
DATA_DIR = os.path.join(PROJECT_ROOT, "data")
UPLOAD_DIR = os.path.join(PROJECT_ROOT, "static", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

SPECIES_FOLDER_MAP = {
    "APPL": "01_Apple",
    "CHER": "02_Cherry",
    "GRAP": "03_Grape",
    "PEAC": "04_Peach",
    "PEPP": "05_Pepper",
    "POTA": "06_Potato",
    "STRA": "07_Strawberry",
    "TOMA": "08_Tomato",
}

app = Flask(__name__, template_folder="templates", static_folder="static")
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16MB max upload

engine = LeafSearchEngine(cache_file=CACHE_PATH)
pipeline_mgr = PipelineSessionManager()


def _load_test_samples():
    meta_path = os.path.join(DATA_DIR, "test_queries_metadata.json")
    samples = []
    if os.path.exists(meta_path):
        with open(meta_path, "r", encoding="utf-8") as f:
            meta = json.load(f)
        for item in meta:
            samples.append({
                "filename": item["filename"],
                "category": item["category"],
                "url": f"/data/test_queries/{item['filename']}",
            })
    return samples


def _parse_custom_weights(form):
    """Đọc trọng số slider tùy chỉnh từ request form (dùng khi weight_mode == 'custom')."""
    out = {}
    for field, key in [
        ("w_shape", "shape"),
        ("w_texture", "texture"),
        ("w_color", "color"),
        ("w_lbp", "lbp"),
        ("w_hog", "hog"),
    ]:
        raw = form.get(field)
        if raw is not None and raw != "":
            try:
                out[key] = max(0.0, float(raw))
            except (ValueError, TypeError):
                pass
    return out if out else None


# =========================================================================
# PAGES & STATIC MEDIA ROUTES
# =========================================================================

@app.route("/")
def index():
    stats = database.get_stats(DB_PATH)
    species = database.get_species_list(DB_PATH)
    samples = _load_test_samples()
    return render_template(
        "index.html",
        stats=stats,
        species=species,
        samples=samples,
        feature_sets=FEATURE_SET_META,
        metrics=METRIC_LABELS,
    )


@app.route("/dataset/<path:filename>")
def serve_dataset_media(filename):
    return send_from_directory(DATASET_DIR, filename)


@app.route("/data/test_queries/<path:filename>")
def serve_test_query(filename):
    return send_from_directory(os.path.join(DATA_DIR, "test_queries"), filename)


# =========================================================================
# SEARCH & COMPARISON APIs (Yêu cầu 4, 4b)
# =========================================================================

@app.route("/api/search", methods=["POST"])
def api_search():
    query_path = None
    query_label = ""

    exclude_leaf_id = None
    if "query_image" in request.files and request.files["query_image"].filename:
        f = request.files["query_image"]
        save_path = os.path.join(UPLOAD_DIR, "query_upload.png")
        f.save(save_path)
        query_path = save_path
        query_label = f.filename
    elif request.form.get("sample_name"):
        sample_name = os.path.basename(request.form.get("sample_name"))
        query_path = os.path.join(DATA_DIR, "test_queries", sample_name)
        query_label = sample_name
    elif request.form.get("db_leaf_id"):
        leaf = database.get_leaf_detail(request.form.get("db_leaf_id"), DB_PATH)
        if leaf:
            query_path = os.path.join(DATASET_DIR, leaf["image_path"])
            query_label = leaf["leaf_id"]
            exclude_leaf_id = leaf["leaf_id"]

    if not query_path or not os.path.exists(query_path):
        return jsonify({"error": "Vui lòng tải lên ảnh lá cây hoặc chọn một ảnh mẫu hợp lệ."}), 400

    feature_set = request.form.get("feature_set", "ext_lbp_75d")
    metric = request.form.get("metric", "cosine")
    seg_method = request.form.get("seg_method", "birefnet")
    if seg_method not in ("birefnet", "otsu"):
        seg_method = "birefnet"
    weight_mode = request.form.get("weight_mode", "balanced")

    try:
        top_k = max(1, min(20, int(request.form.get("top_k", 5))))
    except ValueError:
        top_k = 5

    custom_weights = _parse_custom_weights(request.form) if weight_mode == "custom" else None

    try:
        results, intermediate = engine.search(
            query_path,
            top_k=top_k,
            feature_set=feature_set,
            metric=metric,
            seg_method=seg_method,
            weight_mode=weight_mode,
            weights=custom_weights,
            exclude_leaf_id=exclude_leaf_id,
        )
    except Exception as exc:
        return jsonify({"error": f"Lỗi khi xử lý truy vấn ảnh: {exc}"}), 500

    return jsonify({
        "query_label": query_label,
        "results": results,
        "intermediate": intermediate,
    })


@app.route("/api/compare", methods=["POST"])
def api_compare():
    """Trích xuất ảnh chồng lớp & chỉ số chi tiết của ảnh ứng viên Top-5 để đối chiếu Side-by-Side."""
    payload = request.get_json(silent=True) or {}
    leaf_id = payload.get("leaf_id", "")
    leaf = database.get_leaf_detail(leaf_id, DB_PATH)
    if not leaf:
        return jsonify({"error": f"Không tìm thấy đối tượng ảnh {leaf_id} trong CSDL."}), 404

    img_abs = os.path.join(DATASET_DIR, leaf["image_path"])
    mask_abs = os.path.join(DATASET_DIR, leaf["mask_path"]) if leaf.get("mask_path") else ""
    pre_mask = cv2.imread(mask_abs, cv2.IMREAD_GRAYSCALE) if mask_abs and os.path.exists(mask_abs) else None

    try:
        feat_res = extract_leaf_features(img_abs, seg_method="otsu", provided_mask=pre_mask)
        fdict = feat_res["features_dict"]
        vis_bundle = build_leaf_visuals(feat_res)

        return jsonify({
            "leaf": {
                "leaf_id": leaf["leaf_id"],
                "species_code": leaf["species_code"],
                "species_name_vi": leaf["name_vi"],
                "species_name_en": leaf["name_en"],
                "scientific_name": leaf["scientific_name"],
                "image_url": f"/dataset/{leaf['image_path']}",
            },
            "seg_method_used": "birefnet" if pre_mask is not None else feat_res["seg_method_used"],
            "core_16d_raw": [round(float(x), 4) for x in feat_res["core_16d"]],
            "features_dict": fdict,
            "radar_values": vis_bundle["radar"]["values"],
            "color_swatch_hex": vis_bundle["color_swatch_hex"],
            "hue_hist_180d": vis_bundle["hue_hist_180d"],
            "rgb_hist_channels": vis_bundle["rgb_hist_channels"],
            "lbp_59d": vis_bundle["lbp_59d"],
            "visuals": vis_bundle["visuals"],
            "shape_overlay_base64": vis_bundle["visuals"]["shape_overlay"],
            "hog_overlay_base64": vis_bundle["visuals"]["hog_overlay"],
        })
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


# =========================================================================
# INTERACTIVE PIPELINE DEBUGGER APIs (Chạy từng bước 1..6 theo yêu cầu)
# =========================================================================

@app.route("/api/pipeline/init", methods=["POST"])
def api_pipeline_init():
    """Khởi tạo phiên debug pipeline cho 1 ảnh lá (chưa chạy bước xử lý nào)."""
    raw_bgr = None
    query_label = ""
    exclude_leaf_id = None

    if "query_image" in request.files and request.files["query_image"].filename:
        f = request.files["query_image"]
        raw_bytes = np.frombuffer(f.read(), np.uint8)
        raw_bgr = cv2.imdecode(raw_bytes, cv2.IMREAD_COLOR)
        query_label = f.filename
    elif request.form.get("sample_name"):
        sample_name = os.path.basename(request.form.get("sample_name"))
        p = os.path.join(DATA_DIR, "test_queries", sample_name)
        if os.path.exists(p):
            raw_bgr = cv2.imread(p)
            query_label = sample_name
    elif request.form.get("db_leaf_id"):
        leaf = database.get_leaf_detail(request.form.get("db_leaf_id"), DB_PATH)
        if leaf:
            p = os.path.join(DATASET_DIR, leaf["image_path"])
            if os.path.exists(p):
                raw_bgr = cv2.imread(p)
                query_label = leaf["leaf_id"]
                exclude_leaf_id = leaf["leaf_id"]

    if raw_bgr is None:
        return jsonify({"error": "Vui lòng tải lên ảnh lá hoặc chọn 1 ảnh mẫu hợp lệ để bắt đầu phiên debug."}), 400

    try:
        info = pipeline_mgr.create_session(raw_bgr, query_label, exclude_leaf_id=exclude_leaf_id)
        return jsonify(info)
    except Exception as exc:
        return jsonify({"error": f"Không thể khởi tạo phiên debug: {exc}"}), 500


@app.route("/api/pipeline/step", methods=["POST"])
def api_pipeline_step():
    """Chỉ thực thi đúng bước pipeline được yêu cầu (1..6) cho phiên session_id."""
    payload = request.get_json(silent=True) or {}
    sid = payload.get("session_id", "")
    step = payload.get("step")
    params = payload.get("params") or {}
    if not sid or step is None:
        return jsonify({"error": "Thiếu tham số session_id hoặc step (1..6)."}), 400
    try:
        res = pipeline_mgr.run_step(sid, int(step), engine, params=params)
        return jsonify(res)
    except KeyError as exc:
        return jsonify({"error": str(exc)}), 404
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": f"Lỗi khi chạy Bước {step}: {exc}"}), 500


# =========================================================================
# DATABASE MANAGEMENT APIs (Yêu cầu 3 — Quản trị CSDL & Vector)
# =========================================================================

@app.route("/api/db/stats", methods=["GET"])
def api_db_stats():
    return jsonify(database.get_stats(DB_PATH))


@app.route("/api/db/leaves", methods=["GET"])
def api_db_list_leaves():
    species_code = request.args.get("species_code", "")
    search = request.args.get("q", "")
    sort_by = request.args.get("sort_by", "leaf_id")
    sort_dir = request.args.get("sort_dir", "asc")
    page = request.args.get("page", 1, type=int)
    page_size = request.args.get("page_size", 15, type=int)
    data = database.list_leaves(
        species_code=species_code,
        search=search,
        sort_by=sort_by,
        sort_dir=sort_dir,
        page=page,
        page_size=page_size,
        db_path=DB_PATH,
    )
    for item in data["items"]:
        item["image_url"] = f"/dataset/{item['image_path']}"
    return jsonify(data)


@app.route("/api/db/leaves/<leaf_id>", methods=["GET"])
def api_db_leaf_detail(leaf_id):
    detail = database.get_leaf_detail(leaf_id, DB_PATH)
    if not detail:
        return jsonify({"error": f"Không tìm thấy {leaf_id}."}), 404
    detail["image_url"] = f"/dataset/{detail['image_path']}"
    if detail.get("mask_path"):
        detail["mask_url"] = f"/dataset/{detail['mask_path']}"
    detail["core_feature_meta"] = [
        {"key": k, "label": CORE_FEATURE_LABELS[k][0], "group": CORE_FEATURE_LABELS[k][1], "value": detail["core_16d"][i]}
        for i, k in enumerate(CORE_FEATURE_NAMES)
    ]
    return jsonify(detail)


@app.route("/api/db/leaves", methods=["POST"])
def api_db_add_leaf():
    """Thêm ảnh lá mới vào CSDL: chuẩn hóa 256×256 -> tách nền -> trích rút vector -> lưu SQLite -> đồng bộ cache."""
    if "image" not in request.files or not request.files["image"].filename:
        return jsonify({"error": "Vui lòng chọn tệp ảnh lá cần thêm vào CSDL."}), 400

    species_code = request.form.get("species_code", "").strip().upper()
    if species_code not in SPECIES_FOLDER_MAP:
        return jsonify({"error": "Mã loài không hợp lệ. Vui lòng chọn một trong 8 loài chuẩn."}), 400

    seg_method = request.form.get("seg_method", "birefnet")
    if seg_method not in ("birefnet", "otsu"):
        seg_method = "birefnet"

    file = request.files["image"]
    raw_bytes = np.frombuffer(file.read(), np.uint8)
    img_bgr = cv2.imdecode(raw_bytes, cv2.IMREAD_COLOR)
    if img_bgr is None:
        return jsonify({"error": "Không thể giải mã tệp ảnh tải lên."}), 400

    try:
        feat_res = extract_leaf_features(img_bgr, seg_method=seg_method)
        leaf_id = database.get_next_leaf_id(species_code, DB_PATH)
        folder = SPECIES_FOLDER_MAP[species_code]
        new_name = f"{leaf_id}.jpg"
        mask_name = f"{leaf_id}_mask.png"

        rel_img = f"processed/{folder}/{new_name}"
        rel_mask = f"masks/{folder}/{mask_name}"
        abs_img = os.path.join(DATASET_DIR, rel_img)
        abs_mask = os.path.join(DATASET_DIR, rel_mask)
        os.makedirs(os.path.dirname(abs_img), exist_ok=True)
        os.makedirs(os.path.dirname(abs_mask), exist_ok=True)

        cv2.imwrite(abs_img, feat_res["normalized_bgr"], [int(cv2.IMWRITE_JPEG_QUALITY), 95])
        cv2.imwrite(abs_mask, feat_res["mask"])

        database.insert_leaf_record(
            meta={
                "leaf_id": leaf_id,
                "new_name": new_name,
                "original_name": file.filename,
                "species_code": species_code,
                "source": "User Added via Web UI",
                "width_px": feat_res["width"],
                "height_px": feat_res["height"],
                "file_format": "JPEG",
                "image_path": rel_img,
                "mask_path": rel_mask,
            },
            feat_res=feat_res,
            db_path=DB_PATH,
        )

        # Đồng bộ lại cache tìm kiếm & PCA
        rebuild_cache_from_db(DB_PATH, CACHE_PATH)
        engine.reload()

        return jsonify({
            "leaf_id": leaf_id,
            "species_code": species_code,
            "seg_method_used": feat_res["seg_method_used"],
            "image_url": f"/dataset/{rel_img}",
            "message": f"Đã lưu {leaf_id} (256×256) và cập nhật chỉ mục tìm kiếm.",
        }), 201
    except Exception as exc:
        return jsonify({"error": f"Không thể thêm ảnh vào CSDL: {exc}"}), 500


@app.route("/api/db/leaves/<leaf_id>", methods=["DELETE"])
def api_db_delete_leaf(leaf_id):
    deleted = database.delete_leaf(leaf_id, DB_PATH)
    if not deleted:
        return jsonify({"error": f"Không tìm thấy {leaf_id}."}), 404

    # Chỉ xóa file vật lý nếu là ảnh do người dùng thêm qua Web UI (bảo vệ 1.200 ảnh gốc dataset)
    if deleted.get("source") == "User Added via Web UI":
        for key in ("image_path", "mask_path"):
            p = deleted.get(key)
            if p:
                abs_p = os.path.join(DATASET_DIR, p)
                if os.path.exists(abs_p):
                    try:
                        os.remove(abs_p)
                    except OSError:
                        pass

    rebuild_cache_from_db(DB_PATH, CACHE_PATH)
    engine.reload()
    return jsonify({"deleted": leaf_id, "message": f"Đã xóa {leaf_id} khỏi CSDL và cập nhật chỉ mục."})


SPECIES_HIGHLIGHTS = {
    "APPL": "Viền răng cưa nhỏ đều đặn quanh mép, phiến lá bầu dục cân đối.",
    "CHER": "Bề mặt lá nhẵn bóng, trơn láng do lớp cutin sáp; răng cưa kép nhỏ mịn.",
    "GRAP": "Phiến xòe rộng dạng chân vịt 3–5 thùy, khía răng tam giác to bản.",
    "PEAC": "Dáng lá vuốt dài thon hẹp như mũi mác, đỉnh nhọn dài (Eccentricity cao nhất, Extent thấp nhất).",
    "PEPP": "Mép lá trơn nguyên vẹn 100%, không răng cưa, đường bao mượt.",
    "POTA": "Bề mặt thô ráp sần sùi có lông tơ mịn, gân phụ chìm nổi rõ (LBP & GLCM đặc trưng).",
    "STRA": "Răng cưa rất to sắc bản rộng, gân lá phụ cộm nhám rõ rệt (GLCM Contrast cao nhất).",
    "TOMA": "Thùy lá xẻ sâu ngoằn ngoèo bất đối xứng, Solidity thấp nhất (đồng hạng với Nho) và Circularity thuộc nhóm thấp nhất.",
}


# =========================================================================
# EVALUATION, WIKI & PCA APIs (Yêu cầu 1, 2, 4c)
# =========================================================================

@app.route("/api/wiki", methods=["GET"])
def api_wiki():
    stats = database.get_stats(DB_PATH)
    conn = database.get_connection(DB_PATH)
    cur = conn.cursor()
    enriched = []
    for sp in stats["species"]:
        cur.execute(
            "SELECT leaf_id, image_path, mask_path FROM leaves WHERE species_code = ? ORDER BY leaf_id ASC LIMIT 3",
            (sp["code"],),
        )
        reps = cur.fetchall()
        sp_item = dict(sp)
        sp_item["highlight"] = SPECIES_HIGHLIGHTS.get(sp["code"], "")
        sp_item["samples"] = [
            {
                "leaf_id": r["leaf_id"],
                "image_url": f"/dataset/{r['image_path']}",
                "mask_url": f"/dataset/{r['mask_path']}" if r["mask_path"] else "",
            }
            for r in reps
        ]
        if reps:
            sp_item["rep_leaf_id"] = reps[0]["leaf_id"]
            sp_item["image_url"] = f"/dataset/{reps[0]['image_path']}"
            sp_item["mask_url"] = f"/dataset/{reps[0]['mask_path']}" if reps[0]["mask_path"] else ""
        else:
            sp_item["rep_leaf_id"] = ""
            sp_item["image_url"] = ""
            sp_item["mask_url"] = ""
        enriched.append(sp_item)
    conn.close()
    return jsonify({
        "total_images": stats["total_images"],
        "total_species": stats["total_species"],
        "species": enriched,
    })


@app.route("/api/wiki/formula-demo", methods=["GET"])
def api_wiki_formula_demo():
    """Trả về ví dụ sống (ảnh + phép thế số từng bước từ ảnh lá thật) cho 14 công thức trong Wiki."""
    leaf_a = request.args.get("leaf_a") or None
    leaf_b = request.args.get("leaf_b") or None
    try:
        payload = build_formula_walkthrough(engine, DATASET_DIR, leaf_a_id=leaf_a, leaf_b_id=leaf_b)
        return jsonify(payload)
    except Exception as exc:
        return jsonify({"error": f"Không thể tạo ví dụ công thức: {exc}"}), 500


@app.route("/api/wiki/inspect-point", methods=["GET"])
def api_wiki_inspect_point():
    """Tính nhanh LBP (3×3), GLCM (5×5) hoặc HOG (64×64) ngay tại pixel (x, y) người dùng click."""
    leaf_id = request.args.get("leaf_id", "").strip()
    mode = request.args.get("mode", "").strip().lower()
    try:
        x = int(round(float(request.args.get("x", 0))))
        y = int(round(float(request.args.get("y", 0))))
    except (ValueError, TypeError):
        return jsonify({"error": "Tọa độ x, y không hợp lệ."}), 400
    try:
        data = inspect_formula_point(engine, DATASET_DIR, leaf_id, mode, x, y)
        return jsonify(data)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": f"Không thể tính tại điểm ({x}, {y}): {exc}"}), 500


@app.route("/api/evaluation", methods=["GET"])
def api_evaluation():
    eval_data = {}
    if os.path.exists(EVAL_JSON_PATH):
        with open(EVAL_JSON_PATH, "r", encoding="utf-8") as f:
            eval_data = json.load(f)
    pca_points = database.get_pca_points(DB_PATH)
    stats = database.get_stats(DB_PATH)
    return jsonify({
        "evaluation": eval_data,
        "pca_points": pca_points,
        "stats": stats,
    })


if __name__ == "__main__":
    print("=" * 60)
    print("  CBLIR — Hệ CSDL & Tìm kiếm Ảnh Lá Cây (Paperclip UI)")
    print("  http://localhost:5000")
    print("=" * 60)
    app.run(debug=False, host="0.0.0.0", port=5000)
