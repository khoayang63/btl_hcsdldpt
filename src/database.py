"""
src/database.py — Quản trị CSDL SQLite cho Hệ thống CBLIR (Bám sát Bảng 2 & Mục 3.4 Báo cáo)

Mô hình Leaf Object gồm 3 thành phần:
  1. species: Danh mục loài lá cây (8 loài chuẩn, mã 4 ký tự, tên khoa học, họ, hình thái)
  2. leaves: Metadata & đường dẫn dữ liệu thô chuẩn hóa (khóa chính Leaf_ID)
  3. leaf_features: Toàn bộ vector đặc trưng của Báo cáo (Bộ 1 Core 16D, LBP 59D,
     HOG 1764D, Hue Hist 180D, RGB Hist 96D, tọa độ PCA 2D/3D) lưu cả dạng BLOB
     (truy vấn nhanh) lẫn JSON + 16 cột thuộc tính rời (xem & lọc trực tiếp bằng SQL).
"""

import os
import json
import sqlite3
from datetime import datetime, timezone
import numpy as np

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(PROJECT_ROOT, "db", "leaf_database.db")

SORTABLE_COLUMNS = {
    "leaf_id": "l.leaf_id",
    "species_code": "l.species_code",
    "circularity": "f.circularity",
    "solidity": "f.solidity",
    "aspect_ratio": "f.aspect_ratio",
    "color_h_mean": "f.color_h_mean",
    "glcm_contrast": "f.glcm_contrast",
    "created_at": "l.created_at",
}


def get_connection(db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path=DB_PATH):
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = get_connection(db_path)
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS species (
            code TEXT PRIMARY KEY,
            name_vi TEXT NOT NULL,
            name_en TEXT NOT NULL,
            scientific_name TEXT NOT NULL,
            family TEXT NOT NULL,
            leaf_shape TEXT,
            margin_type TEXT,
            venation_type TEXT
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS leaves (
            leaf_id TEXT PRIMARY KEY,
            new_name TEXT NOT NULL,
            original_name TEXT,
            species_code TEXT NOT NULL,
            source TEXT,
            width_px INTEGER NOT NULL,
            height_px INTEGER NOT NULL,
            file_format TEXT NOT NULL DEFAULT 'JPEG',
            image_path TEXT NOT NULL,
            mask_path TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (species_code) REFERENCES species(code)
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS leaf_features (
            leaf_id TEXT PRIMARY KEY,
            core_16d_json TEXT NOT NULL,
            lbp_59d_json TEXT NOT NULL,
            hue_hist_180d_json TEXT NOT NULL,
            rgb_hist_96d_json TEXT NOT NULL,
            hog_stats_json TEXT NOT NULL,
            core_16d_blob BLOB NOT NULL,
            lbp_59d_blob BLOB NOT NULL,
            hog_1764d_blob BLOB NOT NULL,
            hue_hist_180d_blob BLOB NOT NULL,
            rgb_hist_96d_blob BLOB NOT NULL,
            pca_x REAL DEFAULT 0.0,
            pca_y REAL DEFAULT 0.0,
            pca_z REAL DEFAULT 0.0,
            color_h_mean REAL,
            color_h_std REAL,
            color_s_mean REAL,
            color_s_std REAL,
            color_v_mean REAL,
            color_v_std REAL,
            aspect_ratio REAL,
            circularity REAL,
            solidity REAL,
            extent REAL,
            eccentricity REAL,
            glcm_contrast REAL,
            glcm_dissimilarity REAL,
            glcm_homogeneity REAL,
            glcm_asm REAL,
            glcm_energy REAL,
            glcm_correlation REAL,
            FOREIGN KEY (leaf_id) REFERENCES leaves(leaf_id) ON DELETE CASCADE
        );
    """)

    cur.execute("CREATE INDEX IF NOT EXISTS idx_leaves_species ON leaves(species_code);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_features_circ ON leaf_features(circularity);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_features_hue ON leaf_features(color_h_mean);")

    conn.commit()
    conn.close()


def upsert_species(species_meta, db_path=DB_PATH):
    conn = get_connection(db_path)
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO species (code, name_vi, name_en, scientific_name, family, leaf_shape, margin_type, venation_type)
        VALUES (:code, :name_vi, :name_en, :scientific_name, :family, :leaf_shape, :margin_type, :venation_type)
        ON CONFLICT(code) DO UPDATE SET
            name_vi = excluded.name_vi,
            name_en = excluded.name_en,
            scientific_name = excluded.scientific_name,
            family = excluded.family,
            leaf_shape = excluded.leaf_shape,
            margin_type = excluded.margin_type,
            venation_type = excluded.venation_type
    """, species_meta)
    conn.commit()
    conn.close()


def insert_leaf_record(meta, feat_res, pca_coords=(0.0, 0.0, 0.0), db_path=DB_PATH):
    """Lưu trọn vẹn một Đối tượng Ảnh lá (Metadata + toàn bộ vector Báo cáo) vào SQLite."""
    conn = get_connection(db_path)
    cur = conn.cursor()

    created_at = meta.get("created_at") or datetime.now(timezone.utc).isoformat(timespec="seconds")
    cur.execute("""
        INSERT OR REPLACE INTO leaves (
            leaf_id, new_name, original_name, species_code, source,
            width_px, height_px, file_format, image_path, mask_path, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        meta["leaf_id"],
        meta["new_name"],
        meta.get("original_name", meta["new_name"]),
        meta["species_code"],
        meta.get("source", "User Upload"),
        int(meta.get("width_px", feat_res["width"])),
        int(meta.get("height_px", feat_res["height"])),
        meta.get("file_format", "JPEG"),
        meta["image_path"].replace("\\", "/"),
        (meta.get("mask_path") or "").replace("\\", "/"),
        created_at,
    ))

    core = np.asarray(feat_res["core_16d"], dtype=np.float32)
    lbp = np.asarray(feat_res["lbp_59d"], dtype=np.float32)
    hog_v = np.asarray(feat_res["hog_1764d"], dtype=np.float32)
    hue = np.asarray(feat_res["hue_hist_180d"], dtype=np.float32)
    rgb = np.asarray(feat_res["rgb_hist_96d"], dtype=np.float32)
    fdict = feat_res["features_dict"]

    cur.execute("""
        INSERT OR REPLACE INTO leaf_features (
            leaf_id,
            core_16d_json, lbp_59d_json, hue_hist_180d_json, rgb_hist_96d_json, hog_stats_json,
            core_16d_blob, lbp_59d_blob, hog_1764d_blob, hue_hist_180d_blob, rgb_hist_96d_blob,
            pca_x, pca_y, pca_z,
            color_h_mean, color_h_std, color_s_mean, color_s_std, color_v_mean, color_v_std,
            aspect_ratio, circularity, solidity, extent, eccentricity,
            glcm_contrast, glcm_dissimilarity, glcm_homogeneity, glcm_asm, glcm_energy, glcm_correlation
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        meta["leaf_id"],
        json.dumps([round(float(x), 6) for x in core]),
        json.dumps([round(float(x), 6) for x in lbp]),
        json.dumps([round(float(x), 6) for x in hue]),
        json.dumps([round(float(x), 6) for x in rgb]),
        json.dumps(fdict["hog_stats"]),
        core.tobytes(),
        lbp.tobytes(),
        hog_v.tobytes(),
        hue.tobytes(),
        rgb.tobytes(),
        float(pca_coords[0]),
        float(pca_coords[1]),
        float(pca_coords[2]),
        float(core[0]), float(core[1]), float(core[2]), float(core[3]), float(core[4]), float(core[5]),
        float(core[6]), float(core[7]), float(core[8]), float(core[9]),
        float(fdict["shape"].get("eccentricity", 0.0)),
        float(core[10]), float(core[11]), float(core[12]), float(core[13]), float(core[14]), float(core[15]),
    ))

    conn.commit()
    conn.close()


def update_pca_coords_batch(leaf_ids, coords_3d, db_path=DB_PATH):
    conn = get_connection(db_path)
    cur = conn.cursor()
    cur.executemany(
        "UPDATE leaf_features SET pca_x = ?, pca_y = ?, pca_z = ? WHERE leaf_id = ?",
        [(float(c[0]), float(c[1]), float(c[2]), lid) for lid, c in zip(leaf_ids, coords_3d)],
    )
    conn.commit()
    conn.close()


def get_all_feature_matrices(db_path=DB_PATH):
    """Đọc toàn bộ ma trận đặc trưng từ SQLite để nạp/tái lập chỉ mục tìm kiếm."""
    conn = get_connection(db_path)
    cur = conn.cursor()
    cur.execute("""
        SELECT
            l.leaf_id, l.new_name, l.image_path, l.mask_path, l.species_code,
            s.name_vi, s.name_en, s.scientific_name,
            f.core_16d_blob, f.lbp_59d_blob, f.hog_1764d_blob,
            f.hue_hist_180d_blob, f.rgb_hist_96d_blob,
            f.pca_x, f.pca_y, f.pca_z
        FROM leaves l
        JOIN species s ON l.species_code = s.code
        JOIN leaf_features f ON l.leaf_id = f.leaf_id
        ORDER BY l.leaf_id ASC
    """)
    rows = cur.fetchall()
    conn.close()

    leaf_ids, filenames, image_paths, mask_paths = [], [], [], []
    species_codes, species_names_vi, species_names_en, scientific_names = [], [], [], []
    core_list, lbp_list, hog_list, hue_list, rgb_list, pca_list = [], [], [], [], [], []

    for r in rows:
        leaf_ids.append(r["leaf_id"])
        filenames.append(r["new_name"])
        image_paths.append(r["image_path"])
        mask_paths.append(r["mask_path"] or "")
        species_codes.append(r["species_code"])
        species_names_vi.append(r["name_vi"])
        species_names_en.append(r["name_en"])
        scientific_names.append(r["scientific_name"])
        core_list.append(np.frombuffer(r["core_16d_blob"], dtype=np.float32))
        lbp_list.append(np.frombuffer(r["lbp_59d_blob"], dtype=np.float32))
        hog_list.append(np.frombuffer(r["hog_1764d_blob"], dtype=np.float32))
        hue_list.append(np.frombuffer(r["hue_hist_180d_blob"], dtype=np.float32))
        rgb_list.append(np.frombuffer(r["rgb_hist_96d_blob"], dtype=np.float32))
        pca_list.append([r["pca_x"] or 0.0, r["pca_y"] or 0.0, r["pca_z"] or 0.0])

    if not rows:
        return {
            "leaf_ids": np.array([]),
            "filenames": np.array([]),
            "image_paths": np.array([]),
            "mask_paths": np.array([]),
            "species_codes": np.array([]),
            "species_names_vi": np.array([]),
            "species_names_en": np.array([]),
            "scientific_names": np.array([]),
            "core_16d": np.empty((0, 16), dtype=np.float32),
            "lbp_59d": np.empty((0, 59), dtype=np.float32),
            "hog_1764d": np.empty((0, 1764), dtype=np.float32),
            "hue_hist_180d": np.empty((0, 180), dtype=np.float32),
            "rgb_hist_96d": np.empty((0, 96), dtype=np.float32),
            "pca_3d": np.empty((0, 3), dtype=np.float32),
        }

    return {
        "leaf_ids": np.array(leaf_ids),
        "filenames": np.array(filenames),
        "image_paths": np.array(image_paths),
        "mask_paths": np.array(mask_paths),
        "species_codes": np.array(species_codes),
        "species_names_vi": np.array(species_names_vi),
        "species_names_en": np.array(species_names_en),
        "scientific_names": np.array(scientific_names),
        "core_16d": np.vstack(core_list),
        "lbp_59d": np.vstack(lbp_list),
        "hog_1764d": np.vstack(hog_list),
        "hue_hist_180d": np.vstack(hue_list),
        "rgb_hist_96d": np.vstack(rgb_list),
        "pca_3d": np.array(pca_list, dtype=np.float32),
    }


def list_leaves(species_code="", search="", sort_by="leaf_id", sort_dir="asc", page=1, page_size=20, db_path=DB_PATH):
    conn = get_connection(db_path)
    cur = conn.cursor()

    where_clauses = []
    params = []
    if species_code:
        where_clauses.append("l.species_code = ?")
        params.append(species_code.upper())
    if search:
        like = f"%{search.strip()}%"
        where_clauses.append("(l.leaf_id LIKE ? OR l.original_name LIKE ? OR s.name_vi LIKE ? OR s.name_en LIKE ?)")
        params.extend([like, like, like, like])

    where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
    sort_col = SORTABLE_COLUMNS.get(sort_by, "l.leaf_id")
    direction = "DESC" if str(sort_dir).lower() == "desc" else "ASC"

    cur.execute(f"""
        SELECT COUNT(*) AS cnt
        FROM leaves l
        JOIN species s ON l.species_code = s.code
        JOIN leaf_features f ON l.leaf_id = f.leaf_id
        {where_sql}
    """, params)
    total = int(cur.fetchone()["cnt"])

    page = max(1, int(page))
    page_size = max(1, min(100, int(page_size)))
    offset = (page - 1) * page_size

    cur.execute(f"""
        SELECT
            l.leaf_id, l.new_name, l.original_name, l.species_code,
            l.width_px, l.height_px, l.file_format, l.image_path, l.source, l.created_at,
            s.name_vi, s.name_en, s.scientific_name,
            f.color_h_mean, f.color_s_mean, f.aspect_ratio, f.circularity,
            f.solidity, f.extent, f.glcm_contrast, f.glcm_homogeneity
        FROM leaves l
        JOIN species s ON l.species_code = s.code
        JOIN leaf_features f ON l.leaf_id = f.leaf_id
        {where_sql}
        ORDER BY {sort_col} {direction}, l.leaf_id ASC
        LIMIT ? OFFSET ?
    """, params + [page_size, offset])

    items = [dict(r) for r in cur.fetchall()]
    conn.close()
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
    }


def get_leaf_detail(leaf_id, db_path=DB_PATH):
    conn = get_connection(db_path)
    cur = conn.cursor()
    cur.execute("""
        SELECT
            l.*,
            s.name_vi, s.name_en, s.scientific_name, s.family,
            s.leaf_shape, s.margin_type, s.venation_type,
            f.core_16d_json, f.lbp_59d_json, f.hue_hist_180d_json,
            f.rgb_hist_96d_json, f.hog_stats_json,
            f.pca_x, f.pca_y, f.pca_z, f.eccentricity
        FROM leaves l
        JOIN species s ON l.species_code = s.code
        JOIN leaf_features f ON l.leaf_id = f.leaf_id
        WHERE l.leaf_id = ?
    """, (leaf_id,))
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    d = dict(row)
    d["core_16d"] = json.loads(d.pop("core_16d_json"))
    d["lbp_59d"] = json.loads(d.pop("lbp_59d_json"))
    d["hue_hist_180d"] = json.loads(d.pop("hue_hist_180d_json"))
    d["rgb_hist_96d"] = json.loads(d.pop("rgb_hist_96d_json"))
    d["hog_stats"] = json.loads(d.pop("hog_stats_json"))
    return d


def delete_leaf(leaf_id, db_path=DB_PATH):
    conn = get_connection(db_path)
    cur = conn.cursor()
    cur.execute("SELECT image_path, mask_path, source FROM leaves WHERE leaf_id = ?", (leaf_id,))
    row = cur.fetchone()
    if not row:
        conn.close()
        return None
    cur.execute("DELETE FROM leaves WHERE leaf_id = ?", (leaf_id,))
    conn.commit()
    conn.close()
    return dict(row)


def get_next_leaf_id(species_code, db_path=DB_PATH):
    code = species_code.upper()
    prefix = f"LEAF_{code}_"
    conn = get_connection(db_path)
    cur = conn.cursor()
    cur.execute("SELECT leaf_id FROM leaves WHERE species_code = ? ORDER BY leaf_id DESC LIMIT 1", (code,))
    row = cur.fetchone()
    conn.close()
    if not row:
        return f"{prefix}0001"
    try:
        num = int(row["leaf_id"].split("_")[-1]) + 1
    except ValueError:
        num = 1
    return f"{prefix}{num:04d}"


def get_species_list(db_path=DB_PATH):
    conn = get_connection(db_path)
    cur = conn.cursor()
    cur.execute("""
        SELECT s.*, COUNT(l.leaf_id) AS image_count
        FROM species s
        LEFT JOIN leaves l ON s.code = l.species_code
        GROUP BY s.code
        ORDER BY s.code ASC
    """)
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def get_stats(db_path=DB_PATH):
    conn = get_connection(db_path)
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) AS cnt FROM leaves")
    total_images = int(cur.fetchone()["cnt"])
    cur.execute("SELECT COUNT(*) AS cnt FROM species")
    total_species = int(cur.fetchone()["cnt"])
    cur.execute("""
        SELECT
            s.code, s.name_vi, s.name_en, s.scientific_name, s.family,
            s.leaf_shape, s.margin_type, s.venation_type,
            COUNT(l.leaf_id) AS count,
            ROUND(AVG(f.circularity), 4) AS avg_circularity,
            ROUND(AVG(f.solidity), 4) AS avg_solidity,
            ROUND(AVG(f.aspect_ratio), 4) AS avg_aspect_ratio,
            ROUND(AVG(f.color_h_mean), 2) AS avg_hue,
            ROUND(AVG(f.glcm_contrast), 4) AS avg_contrast
        FROM species s
        LEFT JOIN leaves l ON s.code = l.species_code
        LEFT JOIN leaf_features f ON l.leaf_id = f.leaf_id
        GROUP BY s.code
        ORDER BY s.code ASC
    """)
    species_stats = [dict(r) for r in cur.fetchall()]
    conn.close()

    counts = [s["count"] for s in species_stats if s["count"] > 0]
    imbalance_ratio = round(max(counts) / min(counts), 3) if counts and min(counts) > 0 else 1.0
    return {
        "total_images": total_images,
        "total_species": total_species,
        "imbalance_ratio": imbalance_ratio,
        "resolution": "256 × 256",
        "species": species_stats,
    }


def get_pca_points(db_path=DB_PATH):
    conn = get_connection(db_path)
    cur = conn.cursor()
    cur.execute("""
        SELECT l.leaf_id, l.species_code, s.name_en, s.name_vi, f.pca_x, f.pca_y, f.pca_z
        FROM leaves l
        JOIN species s ON l.species_code = s.code
        JOIN leaf_features f ON l.leaf_id = f.leaf_id
        ORDER BY l.leaf_id ASC
    """)
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows
