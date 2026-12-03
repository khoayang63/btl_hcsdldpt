"""
test/verify_cblir.py — Kiểm thử tích hợp toàn diện cho Hệ thống CBLIR
Chạy: venv/Scripts/python test/verify_cblir.py
"""
import io
import os
import sys
import cv2
import numpy as np

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import app as app_mod


def run_all_tests():
    client = app_mod.app.test_client()

    # 1. Home page & DB Stats
    r_home = client.get("/")
    assert r_home.status_code == 200, f"GET / failed: {r_home.status_code}"
    stats = client.get("/api/db/stats").get_json()
    assert stats["total_images"] == 1200, f"Expected 1200 images, got {stats['total_images']}"
    assert stats["total_species"] == 8, f"Expected 8 species, got {stats['total_species']}"
    assert stats["imbalance_ratio"] == 1.0, f"Expected IR=1.0, got {stats['imbalance_ratio']}"
    print("[PASS] 1. Home & SQLite Stats: 1200 images, 8 species, IR=1.0")

    # 2. List & Inspect Leaf Detail (SQLite Vectors)
    lst = client.get("/api/db/leaves?species_code=APPL&page=1&page_size=5").get_json()
    assert lst["total"] == 150 and len(lst["items"]) == 5
    det = client.get("/api/db/leaves/LEAF_APPL_0001").get_json()
    assert len(det["core_16d"]) == 16
    assert len(det["lbp_59d"]) == 59
    assert len(det["hue_hist_180d"]) == 180
    assert len(det["rgb_hist_96d"]) == 96
    print("[PASS] 2. SQLite Leaf Detail: Core 16D, LBP 59D, Hue 180D, RGB 96D verified")

    # 3. Search across all Report feature sets & metrics (including BiRefNet_lite + Otsu)
    samples = app_mod._load_test_samples()
    assert len(samples) == 40
    sample_name = samples[0]["filename"]
    search_cases = [
        ("core_16d", "euclidean", "otsu", "balanced"),
        ("core_16d", "manhattan", "otsu", "balanced"),
        ("ext_lbp_75d", "cosine", "birefnet", "balanced"),
        ("ext_lbp_75d", "cosine", "otsu", "raw_zscore"),
        ("ext_hog_1780d", "cosine", "otsu", "balanced"),
        ("ext_hog_1780d", "cosine", "otsu", "custom"),
        ("ext_pca_95", "cosine", "otsu", "balanced"),
        ("hue_hist_180d", "chi_square", "otsu", "balanced"),
        ("rgb_hist_96d", "intersection", "otsu", "balanced"),
    ]
    for fset, metric, seg, wmode in search_cases:
        form = {
            "sample_name": sample_name,
            "feature_set": fset,
            "metric": metric,
            "seg_method": seg,
            "weight_mode": wmode,
        }
        if wmode == "custom":
            form.update({"w_shape": "40", "w_texture": "20", "w_color": "10", "w_hog": "30"})
        resp = client.post("/api/search", data=form)
        assert resp.status_code == 200, f"Search {fset}/{metric}/{wmode} failed: {resp.data}"
        payload = resp.get_json()
        results = payload["results"]
        assert len(results) == 5
        sims = [r["similarity_pct"] for r in results]
        assert sims == sorted(sims, reverse=True), f"Results not descending: {sims}"
        inter = payload["intermediate"]
        assert len(inter["core_16d_raw"]) == 16
        assert len(inter["core_16d_zscore"]) == 16
        assert len(inter["lbp_59d"]) == 59
        assert len(inter["hue_hist_180d"]) == 180
        if fset in ("core_16d", "ext_lbp_75d", "ext_hog_1780d"):
            blocks = inter["weight_info"]["blocks"]
            assert len(blocks) >= 3
            assert abs(sum(b["weight_pct"] for b in blocks) - 100.0) <= 0.5
        top1 = results[0]
        print(
            f"[PASS] 3. Search {fset:14s} | {metric:12s} | {wmode:10s} "
            f"-> Top1={top1['leaf_id']} ({top1['similarity_pct']}%)"
        )

    # 4. OOD detection test (unseen / non-DB morphology & color)
    synth = np.full((256, 256, 3), 245, dtype=np.uint8)
    pts = np.array(
        [[128, 15], [155, 95], [240, 95], [170, 145], [195, 235],
         [128, 180], [61, 235], [86, 145], [16, 95], [101, 95]],
        np.int32,
    )
    cv2.fillPoly(synth, [pts], (180, 30, 190))
    _, buf = cv2.imencode(".png", synth)
    r_ood = client.post(
        "/api/search",
        data={
            "query_image": (io.BytesIO(buf.tobytes()), "unseen_species_sample.png"),
            "feature_set": "core_16d",
            "metric": "euclidean",
            "seg_method": "otsu",
        },
        content_type="multipart/form-data",
    )
    assert r_ood.status_code == 200
    ood = r_ood.get_json()["intermediate"]["ood"]
    assert ood["status"] in ("out_of_distribution", "uncertain"), f"Expected OOD warning, got: {ood}"
    print(
        f"[PASS] 4. OOD Detection: status={ood['status']} | "
        f"dist={ood['nearest_distance']} vs P95={ood['threshold_p95']}"
    )

    # 5. Side-by-side comparison API
    r_cmp = client.post("/api/compare", json={"leaf_id": "LEAF_APPL_0001"})
    assert r_cmp.status_code == 200
    cmp_data = r_cmp.get_json()
    assert len(cmp_data["core_16d_raw"]) == 16 and cmp_data["shape_overlay_base64"]
    print("[PASS] 5. Side-by-side Compare API verified")

    # 6. CRUD Add + Delete round-trip on SQLite + live cache reload
    sample_img_path = os.path.join(PROJECT_ROOT, "dataset", "processed", "01_Apple", "LEAF_APPL_0001.jpg")
    with open(sample_img_path, "rb") as f:
        r_add = client.post(
            "/api/db/leaves",
            data={
                "species_code": "APPL",
                "seg_method": "otsu",
                "image": (io.BytesIO(f.read()), "temp_verify_leaf.jpg"),
            },
            content_type="multipart/form-data",
        )
    assert r_add.status_code == 201, f"Add leaf failed: {r_add.data}"
    new_id = r_add.get_json()["leaf_id"]
    assert client.get("/api/db/stats").get_json()["total_images"] == 1201
    r_del = client.delete(f"/api/db/leaves/{new_id}")
    assert r_del.status_code == 200, f"Delete leaf failed: {r_del.data}"
    assert client.get("/api/db/stats").get_json()["total_images"] == 1200
    print(f"[PASS] 6. CRUD Round-Trip: added {new_id} (1201) -> deleted {new_id} (1200)")

    # 7. Evaluation & PCA API
    r_eval = client.get("/api/evaluation")
    assert r_eval.status_code == 200
    ev = r_eval.get_json()
    assert len(ev["pca_points"]) == 1200
    assert len(ev["evaluation"]["benchmarks"]) >= 13
    print(
        f"[PASS] 7. Evaluation API: {len(ev['evaluation']['benchmarks'])} benchmark configs, "
        f"{len(ev['pca_points'])} PCA points"
    )

    # 8. Interactive 6-Step Pipeline Debugger API (init, ordering guard, Otsu 7 substeps, BiRefNet, Steps 1..6)
    r_pinit = client.post(
        "/api/pipeline/init",
        data={"sample_name": sample_name},
        content_type="multipart/form-data",
    )
    assert r_pinit.status_code == 200, f"Pipeline init failed: {r_pinit.data}"
    sid = r_pinit.get_json()["session_id"]

    # Ordering guard: Step 2 before Step 1 must be rejected (HTTP 400)
    r_bad = client.post("/api/pipeline/step", json={"session_id": sid, "step": 2})
    assert r_bad.status_code == 400

    # Step 1: Normalize 256x256
    r_s1 = client.post("/api/pipeline/step", json={"session_id": sid, "step": 1})
    assert r_s1.status_code == 200 and r_s1.get_json()["visuals"]["normalized"]

    # Step 2 (Otsu): Must return all 7 internal cv2 debug substeps
    r_s2_otsu = client.post(
        "/api/pipeline/step",
        json={"session_id": sid, "step": 2, "params": {"seg_method": "otsu"}},
    )
    assert r_s2_otsu.status_code == 200
    d_s2_otsu = r_s2_otsu.get_json()
    assert len(d_s2_otsu["substeps"]) == 7 and "otsu_threshold" in d_s2_otsu["metrics"]

    # Step 2 (BiRefNet): Re-run with BiRefNet_lite
    r_s2_bi = client.post(
        "/api/pipeline/step",
        json={"session_id": sid, "step": 2, "params": {"seg_method": "birefnet"}},
    )
    assert r_s2_bi.status_code == 200 and len(r_s2_bi.get_json()["substeps"]) >= 2

    # Step 3..6
    r_s3 = client.post("/api/pipeline/step", json={"session_id": sid, "step": 3})
    assert r_s3.status_code == 200 and len(r_s3.get_json()["core_16d_summary"]) == 16

    r_s4 = client.post(
        "/api/pipeline/step",
        json={"session_id": sid, "step": 4, "params": {"feature_set": "ext_pca_95", "weight_mode": "balanced"}},
    )
    assert r_s4.status_code == 200 and r_s4.get_json()["vector_stats"]["active_dim"] == 225

    r_s5 = client.post(
        "/api/pipeline/step",
        json={"session_id": sid, "step": 5, "params": {"metric": "cosine", "top_k": 5}},
    )
    assert r_s5.status_code == 200 and len(r_s5.get_json()["results"]) == 5

    r_s6 = client.post("/api/pipeline/step", json={"session_id": sid, "step": 6})
    assert r_s6.status_code == 200
    d_s6 = r_s6.get_json()
    assert d_s6["ood"]["status"] in ("known", "uncertain", "out_of_distribution")
    assert len(d_s6["results"]) == 5 and d_s6["total_pipeline_ms"] > 0
    print(
        f"[PASS] 8. Pipeline Debugger (6 steps): Otsu 7 substeps + BiRefNet + PCA 225D "
        f"-> Top1={d_s6['results'][0]['leaf_id']} ({d_s6['total_pipeline_ms']}ms)"
    )

    # 9. Wiki Interactive Formula Guide API (live real-leaf walkthroughs for all 14 formulas)
    r_wf = client.get("/api/wiki/formula-demo")
    assert r_wf.status_code == 200, f"Wiki formula demo failed: {r_wf.data}"
    wf = r_wf.get_json()
    assert len(wf["catalog"]) == 16
    assert wf["preprocess_otsu"]["t_star"] > 0 and len(wf["preprocess_otsu"]["hist_64"]) == 64
    assert wf["shape"]["area"] > 0 and wf["hog"]["dims"] == 1764
    assert len(wf["glcm"]["patch5_q"]) == 5 and len(wf["lbp"]["patch3"]) == 3
    assert abs(wf["lbp"]["sum_active_10"] - 1.0) < 1e-3 and wf["lbp"]["sum_rest_49"] == 0.0
    assert abs(sum(b["contrib_sq"] for b in wf["normalization"]["block_rows"]) - 1.0) < 1e-2
    assert wf["normalization"]["pca"]["output_dims"] == 225
    for m_key in ("cosine", "euclidean", "manhattan", "chi_square", "intersection", "bhattacharyya"):
        assert 0.0 <= wf["metrics_ab"][m_key]["sim_pct"] <= 100.0
    # Verify custom same-species pair selection
    sp_a = wf["leaf_a"]["species_code"]
    same_b = next(x["leaf_id"] for x in wf["catalog"] if x["species_code"] == sp_a and x["leaf_id"] != wf["leaf_a"]["leaf_id"])
    r_wf_same = client.get(f"/api/wiki/formula-demo?leaf_a={wf['leaf_a']['leaf_id']}&leaf_b={same_b}")
    assert r_wf_same.status_code == 200 and r_wf_same.get_json()["metrics_ab"]["same_species"] is True
    # Verify click-to-compute pixel inspector API (lbp, glcm, hog + invalid mode guard)
    lid_a = wf["leaf_a"]["leaf_id"]
    r_ip_lbp = client.get(f"/api/wiki/inspect-point?leaf_id={lid_a}&mode=lbp&x=120&y=140")
    assert r_ip_lbp.status_code == 200 and len(r_ip_lbp.get_json()["bits"]) == 8
    r_ip_glcm = client.get(f"/api/wiki/inspect-point?leaf_id={lid_a}&mode=glcm&x=130&y=130")
    assert r_ip_glcm.status_code == 200 and len(r_ip_glcm.get_json()["patch5_q"]) == 5
    r_ip_hog = client.get(f"/api/wiki/inspect-point?leaf_id={lid_a}&mode=hog&x=30&y=32")
    assert r_ip_hog.status_code == 200 and 0 <= r_ip_hog.get_json()["bin_idx"] <= 8
    assert client.get(f"/api/wiki/inspect-point?leaf_id={lid_a}&mode=bad&x=10&y=10").status_code == 400
    print(
        f"[PASS] 9. Wiki Formula Guide + Pixel Inspector API: 14 formulas + 3 modes verified "
        f"({lid_a} vs {wf['leaf_b']['leaf_id']} Cosine={wf['metrics_ab']['cosine']['sim_pct']}%)"
    )

    print("\nALL 9 VERIFICATION SUITES PASSED!")


if __name__ == "__main__":
    run_all_tests()
