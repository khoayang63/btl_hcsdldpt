/* static/js/pipeline-view.js — Interactive 6-Step Pipeline Debugger */
(function (ns) {
  const FEATURE_METRICS = {
    core_16d: ["cosine", "euclidean", "manhattan"],
    ext_lbp_75d: ["cosine", "euclidean", "manhattan"],
    ext_hog_1780d: ["cosine", "euclidean", "manhattan"],
    ext_pca_95: ["cosine", "euclidean"],
    hue_hist_180d: ["chi_square", "intersection", "bhattacharyya", "cosine", "euclidean"],
    rgb_hist_96d: ["chi_square", "intersection", "bhattacharyya", "cosine", "euclidean"],
  };
  const DEFAULT_METRIC = {
    core_16d: "cosine",
    ext_lbp_75d: "cosine",
    ext_hog_1780d: "cosine",
    ext_pca_95: "cosine",
    hue_hist_180d: "chi_square",
    rgb_hist_96d: "chi_square",
  };
  const WEIGHT_SUPPORTED = new Set(["core_16d", "ext_lbp_75d", "ext_hog_1780d"]);
  const STEP_PLACEHOLDERS = {
    1: "Chọn ảnh đầu vào ở trên rồi nhấn <strong>▶ Chuẩn hóa ảnh</strong> để thực thi Bước 1.",
    2: "Hoàn tất Bước 1 rồi chọn thuật toán tách nền và nhấn <strong>▶ Extract Mask</strong>.",
    3: "Hoàn tất Bước 2 rồi nhấn <strong>▶ Trích đặc trưng</strong> để đo thời gian &amp; kiểm tra 3 nhóm đặc trưng.",
    4: "Hoàn tất Bước 3 rồi chọn bộ đặc trưng &amp; chế độ trọng số, sau đó nhấn <strong>▶ Chuẩn hóa &amp; PCA</strong>.",
    5: "Hoàn tất Bước 4 rồi chọn độ đo &amp; Top-K, nhấn <strong>▶ Tính khoảng cách</strong>.",
    6: "Hoàn tất Bước 5 rồi nhấn <strong>▶ Kiểm định OOD &amp; Xuất Top-K</strong> để hoàn thiện pipeline.",
  };

  let sessionId = null;
  let sessionMetaBase = "";
  let stepState = { 1: "idle", 2: "idle", 3: "idle", 4: "idle", 5: "idle", 6: "idle" };
  let stepData = {};
  let busy = false;

  function showError(msg) {
    const box = document.getElementById("pipeErrorBox");
    const txt = document.getElementById("pipeErrorText");
    if (!box || !txt) return;
    if (!msg) {
      box.classList.add("hidden");
      return;
    }
    txt.textContent = msg;
    box.classList.remove("hidden");
  }

  function syncMetricAndWeight() {
    const fset = document.getElementById("pipeFeatureSet").value;
    const metricEl = document.getElementById("pipeMetric");
    const weightEl = document.getElementById("pipeWeightMode");
    const allowed = FEATURE_METRICS[fset] || ["cosine"];

    Array.from(metricEl.options).forEach((opt) => {
      const ok = allowed.includes(opt.value);
      opt.disabled = !ok;
      opt.hidden = !ok;
    });
    if (!allowed.includes(metricEl.value)) {
      metricEl.value = DEFAULT_METRIC[fset] || allowed[0];
    }

    const supportsWeight = WEIGHT_SUPPORTED.has(fset);
    weightEl.disabled = !supportsWeight;
    if (!supportsWeight) {
      weightEl.value = "balanced";
    }
  }

  function gatherParams() {
    return {
      seg_method: document.getElementById("pipeSegMethod").value,
      feature_set: document.getElementById("pipeFeatureSet").value,
      weight_mode: document.getElementById("pipeWeightMode").value,
      metric: document.getElementById("pipeMetric").value,
      top_k: Number(document.getElementById("pipeTopK").value) || 5,
    };
  }

  function updateControlsUI() {
    let doneCount = 0;
    let totalMs = 0;
    for (let k = 1; k <= 6; k++) {
      const st = stepState[k];
      const node = document.querySelector(`[data-pipe-node="${k}"]`);
      const nodeStatus = document.querySelector(`[data-node-status="${k}"]`);
      const card = document.getElementById(`pipeCard${k}`);
      const badge = document.getElementById(`pipeStatus${k}`);
      const btn = document.querySelector(`[data-run-step="${k}"]`);

      const canRun = Boolean(sessionId) && !busy && (k === 1 || stepState[k - 1] === "done");
      if (btn) btn.disabled = !canRun;

      let displayState = st;
      if (st === "idle" && canRun) displayState = "ready";

      [node, card].forEach((el) => {
        if (!el) return;
        el.classList.remove("is-idle", "is-ready", "is-running", "is-done", "is-stale");
        el.classList.add(`is-${displayState}`);
      });

      const ms = stepData[k] ? stepData[k].latency_ms : null;
      if (st === "done") {
        doneCount++;
        if (typeof ms === "number") totalMs += ms;
      }

      if (nodeStatus) {
        if (st === "running") nodeStatus.textContent = "Đang chạy...";
        else if (st === "done") nodeStatus.textContent = `${ms} ms`;
        else if (st === "stale") nodeStatus.textContent = "Cần chạy lại";
        else if (displayState === "ready") nodeStatus.textContent = "Sẵn sàng";
        else nodeStatus.textContent = "Chờ";
      }

      if (badge) {
        badge.classList.remove("badge-done", "badge-paused", "badge-running");
        if (st === "running") {
          badge.textContent = "Đang thực thi...";
          badge.classList.add("badge-running");
        } else if (st === "done") {
          badge.textContent = `Hoàn tất · ${ms} ms`;
          badge.classList.add("badge-done");
        } else if (st === "stale") {
          badge.textContent = "Tham số đã đổi · Cần chạy lại";
          badge.classList.add("badge-paused");
        } else if (displayState === "ready") {
          badge.textContent = "Sẵn sàng chạy";
        } else {
          badge.textContent = "Chưa chạy";
        }
      }
    }

    const nextStep = findNextRunnableStep();
    const runNextBtn = document.getElementById("pipeRunNextBtn");
    const runAllBtn = document.getElementById("pipeRunAllBtn");
    const resetBtn = document.getElementById("pipeResetBtn");
    if (runNextBtn) {
      runNextBtn.disabled = !sessionId || busy || nextStep === null;
      runNextBtn.textContent = nextStep ? `▶ Chạy Bước ${nextStep}` : "✓ Đã xong 6/6 bước";
    }
    if (runAllBtn) runAllBtn.disabled = !sessionId || busy || nextStep === null;
    if (resetBtn) resetBtn.disabled = !sessionId || busy;

    document.getElementById("pipeProgressText").textContent = `${doneCount} / 6 bước đã thực thi`;
    document.getElementById("pipeTotalTimeBadge").textContent = `Tổng: ${totalMs.toFixed(1)} ms`;

    const metaEl = document.getElementById("pipeInputMeta");
    if (metaEl && sessionMetaBase) {
      const hasStale = Object.values(stepState).includes("stale");
      let statusLabel = "Chưa chạy bước nào";
      if (doneCount === 6) statusLabel = "Đã hoàn tất 6/6 bước";
      else if (doneCount > 0) statusLabel = hasStale ? `Đã chạy ${doneCount}/6 bước (cần chạy lại bước sau)` : `Đã chạy ${doneCount}/6 bước`;
      metaEl.textContent = `${sessionMetaBase} · ${statusLabel}`;
    }
  }

  function findNextRunnableStep() {
    if (!sessionId) return null;
    for (let k = 1; k <= 6; k++) {
      if (stepState[k] !== "done") return k;
    }
    return null;
  }

  function clearDownstream(fromStep) {
    for (let k = fromStep; k <= 6; k++) {
      stepState[k] = "idle";
      delete stepData[k];
      const body = document.getElementById(`pipeBody${k}`);
      if (body) body.innerHTML = `<div class="pipe-placeholder">${STEP_PLACEHOLDERS[k]}</div>`;
    }
    if (fromStep <= 3) {
      ns.destroyChart("pipeHue");
      ns.destroyChart("pipeLbp");
    }
  }

  function markStaleFrom(fromStep) {
    let changed = false;
    for (let k = fromStep; k <= 6; k++) {
      if (stepState[k] === "done") {
        stepState[k] = "stale";
        changed = true;
      }
    }
    if (changed) updateControlsUI();
  }

  async function initSession(formData, previewUrl) {
    showError("");
    busy = true;
    ns.setLoading(true, "Đang khởi tạo phiên Pipeline Debugger...");
    try {
      const info = await ns.api.pipelineInit(formData);
      sessionId = info.session_id;
      clearDownstream(1);

      const img = document.getElementById("pipePreviewImg");
      img.src = previewUrl || `data:image/png;base64,${info.raw_preview_b64}`;
      img.classList.remove("hidden");
      document.getElementById("pipeDropPlaceholder").classList.add("hidden");

      document.getElementById("pipeSessionBadge").textContent = `Session #${info.session_id}`;
      sessionMetaBase = `${info.query_label} · Kích thước gốc ${info.orig_width}×${info.orig_height} px (${info.channels} kênh)`;
      document.getElementById("pipeInputMeta").textContent = `${sessionMetaBase} · Chưa chạy bước nào`;
    } catch (err) {
      showError(err.message);
    } finally {
      busy = false;
      ns.setLoading(false);
      updateControlsUI();
    }
  }

  function renderStep1(d) {
    const m = d.metrics;
    const ow = m.orig_w || 256;
    const oh = m.orig_h || 256;
    const tp = m.target_px || 256;
    const maxSide = Math.max(ow, oh, tp);
    const rawPctW = ((ow / maxSide) * 100).toFixed(1);
    const rawPctH = ((oh / maxSide) * 100).toFixed(1);
    const normPct = ((tp / maxSide) * 100).toFixed(1);

    document.getElementById("pipeBody1").innerHTML = `
      <div class="pipe-kv-strip">
        <span class="badge mono">Gốc: ${ns.escapeHtml(m.orig_size)}</span>
        <span class="badge mono">Đích: ${ns.escapeHtml(m.target_size)}</span>
        <span class="badge mono">Nội dung co giãn: ${ns.escapeHtml(m.scaled_content)}</span>
        <span class="badge mono">Scale: ${m.scale_factor}×</span>
        <span class="badge mono">Padding: X=${m.pad_x}px · Y=${m.pad_y}px</span>
        <span class="badge mono">Nội suy: ${ns.escapeHtml(m.interpolation)}</span>
      </div>
      <div class="vis-grid-2">
        <div class="vis-frame">
          <div class="pipe-scale-stage">
            <img src="data:image/png;base64,${d.visuals.raw}" alt="Ảnh đầu vào gốc" style="width:${rawPctW}%;height:${rawPctH}%;">
          </div>
          <div class="vis-caption"><strong>Input · Ảnh gốc</strong> (<span class="mono">${ns.escapeHtml(m.orig_size)}</span> · tỷ lệ hiển thị <span class="mono">${Math.round((Math.max(ow, oh) / maxSide) * 100)}%</span>)</div>
        </div>
        <div class="vis-frame">
          <div class="pipe-scale-stage">
            <img src="data:image/png;base64,${d.visuals.normalized}" alt="Ảnh chuẩn hóa 256×256" style="width:${normPct}%;height:${normPct}%;">
          </div>
          <div class="swatch-box">
            <span class="swatch-dot" style="background:${ns.escapeHtml(m.bg_color_hex)};"></span>
            <div class="vis-caption"><strong>Output · Chuẩn hóa 256×256</strong> (tỷ lệ <span class="mono">${Math.round((tp / maxSide) * 100)}%</span> so với ảnh gốc) · Màu nền đệm: <span class="mono">${ns.escapeHtml(m.bg_color_hex)}</span></div>
          </div>
        </div>
      </div>
    `;
  }

  function renderStep2(d) {
    const m = d.metrics;
    const isOtsu = d.seg_method_used === "otsu" || d.seg_method_used === "otsu_fallback";
    const subColsClass = isOtsu ? "pipe-substeps-grid" : "vis-grid-2";
    const extraChips = isOtsu
      ? `<span class="badge mono">Ngưỡng Otsu t* = ${m.otsu_threshold}</span><span class="badge mono">Sat > ${m.sat_threshold}</span>`
      : `<span class="badge mono">Device: ${ns.escapeHtml(m.device || "cpu")}</span><span class="badge mono">Model input: ${ns.escapeHtml(m.input_resolution || "1024×1024")}</span>`;

    const substepsHtml = (d.substeps || [])
      .map(
        (s) => `
          <div class="vis-frame">
            <img src="data:image/png;base64,${s.image}" alt="${ns.escapeHtml(s.title)}">
            <div class="vis-caption"><strong>${ns.escapeHtml(s.title)}</strong><br><span class="mono">${ns.escapeHtml(s.fn)}</span></div>
          </div>`
      )
      .join("");

    document.getElementById("pipeBody2").innerHTML = `
      <div class="pipe-kv-strip">
        <span class="badge badge-done mono">Method: ${ns.escapeHtml(d.seg_method_used)}</span>
        ${extraChips}
        <span class="badge mono">Area: ${m.area_px} px²</span>
        <span class="badge mono">Perimeter: ${m.perimeter_px} px</span>
        <span class="badge mono">Phủ lá: ${m.foreground_pct}%</span>
        <span class="badge mono">Contours thô: ${m.num_raw_contours}</span>
      </div>

      <div class="pipe-sub-section">
        <div class="eyebrow">Chuỗi xử lý nội bộ (${isOtsu ? "7 bước OpenCV Otsu + Morphology" : "BiRefNet_lite Sigmoid → Binary"})</div>
        <div class="${subColsClass}">${substepsHtml}</div>
      </div>

      <div class="pipe-sub-section">
        <div class="eyebrow">Đầu ra chuẩn hóa của Bước 2 (chuyển tiếp sang Bước 3)</div>
        <div class="vis-grid-3">
          <div class="vis-frame">
            <img src="data:image/png;base64,${d.visuals.mask}" alt="Final Binary Mask">
            <div class="vis-caption"><strong>Final Binary Mask</strong> (Largest Contour filled)</div>
          </div>
          <div class="vis-frame">
            <img src="data:image/png;base64,${d.visuals.contour}" alt="Contour Overlay">
            <div class="vis-caption"><strong>Contour</strong> · <span class="mono">P = ${m.perimeter_px} px</span></div>
          </div>
          <div class="vis-frame">
            <img src="data:image/png;base64,${d.visuals.masked_crop}" alt="Leaf Cutout">
            <div class="vis-caption"><strong>Leaf Cutout</strong> (<span class="mono">cv2.bitwise_and</span>)</div>
          </div>
        </div>
      </div>
    `;
  }

  function renderStep3Charts(d) {
    if (typeof Chart === "undefined") return;
    const gridColor = ns.token("--border");
    const textColor = ns.token("--muted-foreground");
    const baseScale = { ticks: { color: textColor, maxTicksLimit: 8 }, grid: { color: gridColor } };

    ns.destroyChart("pipeHue");
    const hueCanvas = document.getElementById("pipeHueCanvas");
    if (hueCanvas) {
      ns.state.charts.pipeHue = new Chart(hueCanvas, {
        type: "line",
        data: {
          labels: d.hue_hist_180d.map((_, i) => i),
          datasets: [{
            label: "Hue Histogram (180D)",
            data: d.hue_hist_180d,
            borderColor: ns.token("--chart-2"),
            borderWidth: 1.6,
            pointRadius: 0,
            fill: false,
          }],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { labels: { color: textColor } } },
          scales: { x: baseScale, y: baseScale },
        },
      });
    }

    ns.destroyChart("pipeLbp");
    const lbpCanvas = document.getElementById("pipeLbpCanvas");
    if (lbpCanvas) {
      ns.state.charts.pipeLbp = new Chart(lbpCanvas, {
        type: "bar",
        data: {
          labels: d.lbp_59d.map((_, i) => i),
          datasets: [{
            label: "Uniform LBP (59D)",
            data: d.lbp_59d,
            backgroundColor: ns.token("--chart-5"),
          }],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { labels: { color: textColor } } },
          scales: { x: baseScale, y: baseScale },
        },
      });
    }
  }

  function renderStep3(d) {
    const gt = d.group_timings_ms;
    const fd = d.features_dict;
    const coreRows = d.core_16d_summary
      .map(
        (r) => `
          <tr>
            <td class="num">${r.index}</td>
            <td class="cell-primary">${ns.escapeHtml(r.label)}</td>
            <td><span class="badge">${ns.escapeHtml(r.group)}</span></td>
            <td class="num">${r.raw.toFixed(4)}</td>
          </tr>`
      )
      .join("");

    document.getElementById("pipeBody3").innerHTML = `
      <div class="pipe-kv-strip">
        <span class="badge mono">Color (6D+180D+96D): ${gt.color} ms</span>
        <span class="badge mono">Shape (4D+HOG 1764D): ${gt.shape} ms</span>
        <span class="badge mono">Texture (GLCM 6D+LBP 59D): ${gt.texture} ms</span>
        <span class="badge mono">HOG Energy: ${fd.hog_stats.energy}</span>
        <span class="badge mono">LBP Entropy: ${fd.lbp_stats.entropy}</span>
        <span class="badge mono">Eccentricity: ${fd.shape.eccentricity.toFixed(4)}</span>
      </div>

      <div class="pipe-vis-5">
        <div class="vis-frame">
          <img src="data:image/png;base64,${d.visuals.shape_overlay}" alt="Shape Overlay">
          <div class="vis-caption"><strong>Shape Overlay</strong> (4D)</div>
        </div>
        <div class="vis-frame">
          <img src="data:image/png;base64,${d.visuals.hog_overlay}" alt="HOG Gradient">
          <div class="vis-caption"><strong>HOG Gradient</strong> (1764D)</div>
        </div>
        <div class="vis-frame">
          <img src="data:image/png;base64,${d.visuals.hue_heatmap}" alt="Hue Heatmap">
          <div class="vis-caption"><strong>Hue Heatmap</strong> · <span class="mono">${ns.escapeHtml(d.color_swatch_hex)}</span></div>
        </div>
        <div class="vis-frame">
          <img src="data:image/png;base64,${d.visuals.glcm_heatmap}" alt="GLCM Heatmap">
          <div class="vis-caption"><strong>GLCM Heatmap</strong> (6D)</div>
        </div>
        <div class="vis-frame">
          <img src="data:image/png;base64,${d.visuals.lbp_map}" alt="LBP Map">
          <div class="vis-caption"><strong>LBP Map</strong> (59D)</div>
        </div>
      </div>

      <div class="vis-grid-3">
        <div class="card card-muted">
          <div class="card-title">Hue Histogram (180D)</div>
          <div class="chart-wrap"><canvas id="pipeHueCanvas"></canvas></div>
        </div>
        <div class="card card-muted">
          <div class="card-title">Uniform LBP (59D)</div>
          <div class="chart-wrap"><canvas id="pipeLbpCanvas"></canvas></div>
        </div>
        <div class="table-scroll" style="max-height: 270px;">
          <table class="data-table">
            <thead><tr><th class="num">#</th><th>Core 16D</th><th>Nhóm</th><th class="num">Raw</th></tr></thead>
            <tbody>${coreRows}</tbody>
          </table>
        </div>
      </div>
    `;
    renderStep3Charts(d);
  }

  function renderStep4(d) {
    const vs = d.vector_stats;
    const wi = d.weight_info;
    let weightHtml = "";
    if (wi && wi.blocks && wi.blocks.length) {
      const segs = wi.blocks
        .map((b) => `<div class="weight-bar-seg" style="width:${b.weight_pct}%;background:var(${b.color_token});" title="${ns.escapeHtml(b.label)}: ${b.weight_pct}%"></div>`)
        .join("");
      const legend = wi.blocks
        .map(
          (b) => `<span class="weight-legend-item"><span class="weight-dot" style="background:var(${b.color_token});"></span><span>${ns.escapeHtml(b.label)}: <strong class="mono">${b.weight_pct}%</strong> <span class="muted mono">(thô: ${b.raw_dim_pct}%)</span></span></span>`
        )
        .join("");
      weightHtml = `
        <div class="card card-muted">
          <div class="card-header">
            <div class="card-title">Phân bổ trọng số khối (${ns.escapeHtml(wi.mode_label)})</div>
            <span class="badge mono">${ns.escapeHtml(d.feature_set_label)}</span>
          </div>
          <div class="weight-bar-track">${segs}</div>
          <div class="weight-legend">${legend}</div>
        </div>`;
    }

    const zRows = d.core_16d_rows
      .map(
        (r) => `
          <tr>
            <td class="num">${r.index}</td>
            <td class="cell-primary">${ns.escapeHtml(r.label)}</td>
            <td><span class="badge">${ns.escapeHtml(r.group)}</span></td>
            <td class="num">${r.raw.toFixed(4)}</td>
            <td class="num">${r.db_mean.toFixed(4)}</td>
            <td class="num">${r.db_std.toFixed(4)}</td>
            <td class="num cell-primary">${r.zscore >= 0 ? "+" : ""}${r.zscore.toFixed(4)}</td>
          </tr>`
      )
      .join("");

    document.getElementById("pipeBody4").innerHTML = `
      <div class="pipe-kv-strip">
        <span class="badge badge-done mono">Chiều vector: ${vs.raw_dim}D → ${vs.active_dim}D</span>
        <span class="badge mono">‖q‖₂ = ${vs.l2_norm}</span>
        <span class="badge mono">Min / Max: ${vs.min_val} / ${vs.max_val}</span>
        <span class="badge mono">PCA 3D: (${d.query_pca_3d.join(", ")})</span>
      </div>
      ${weightHtml}
      <div class="json-viewer">q_vec[:12] = [${vs.sample_head.join(", ")}${vs.active_dim > 12 ? ", ..." : ""}]</div>
      <div class="table-scroll" style="max-height: 260px;">
        <table class="data-table">
          <thead>
            <tr>
              <th class="num">#</th><th>Đặc trưng (Core 16D)</th><th>Nhóm</th>
              <th class="num">Raw</th><th class="num">DB Mean (μ)</th><th class="num">DB Std (σ)</th><th class="num">Z-Score</th>
            </tr>
          </thead>
          <tbody>${zRows}</tbody>
        </table>
      </div>
    `;
  }

  function renderStep5(d) {
    const st = d.scan_stats;
    const rows = d.results
      .map(
        (r) => `
          <tr>
            <td class="num">#${r.rank}</td>
            <td class="cell-primary mono">${ns.escapeHtml(r.leaf_id)}</td>
            <td>${ns.escapeHtml(r.species_name_vi)} (${ns.escapeHtml(r.species_code)})</td>
            <td class="num cell-primary">${r.total_dist.toFixed(4)}</td>
            <td class="num">${r.dist_shape.toFixed(4)}</td>
            <td class="num">${r.dist_texture.toFixed(4)}</td>
            <td class="num">${r.dist_color.toFixed(4)}</td>
            <td class="num">${r.dist_lbp.toFixed(4)}</td>
            <td class="num">${r.dist_hog.toFixed(4)}</td>
            <td class="num"><span class="badge badge-done mono">${r.similarity_pct.toFixed(2)}%</span></td>
          </tr>`
      )
      .join("");

    document.getElementById("pipeBody5").innerHTML = `
      <div class="pipe-kv-strip">
        <span class="badge badge-done mono">Đã quét: ${st.scanned_images} ảnh DB</span>
        <span class="badge mono">Độ đo: ${ns.escapeHtml(d.metric_label)}</span>
        <span class="badge mono">Dist Min: ${st.min_dist}</span>
        <span class="badge mono">Dist Median: ${st.median_dist}</span>
        <span class="badge mono">Dist Max: ${st.max_dist}</span>
      </div>
      <div class="table-scroll">
        <table class="data-table">
          <thead>
            <tr>
              <th class="num">Hạng</th><th>Leaf_ID</th><th>Loài cây</th>
              <th class="num">Dist chính</th><th class="num">D_Shape</th><th class="num">D_GLCM</th>
              <th class="num">D_Color</th><th class="num">D_LBP</th><th class="num">D_HOG</th><th class="num">Tương đồng</th>
            </tr>
          </thead>
          <tbody>${rows}</tbody>
        </table>
      </div>
    `;
  }

  function renderStep6(d) {
    const ood = d.ood;
    const cls = ood.status === "known" ? "is-known" : ood.status === "uncertain" ? "is-uncertain" : "is-error";
    const t = d.step_timings_ms || {};
    const total = Math.max(d.total_pipeline_ms || 1, 0.01);
    const timeTokens = ["--chart-1", "--chart-2", "--chart-3", "--chart-5", "--chart-6", "--chart-4"];
    const timeSegs = [1, 2, 3, 4, 5, 6]
      .map((k) => {
        const ms = t[`step${k}`] || 0;
        const pct = Math.max(2, (ms / total) * 100);
        return `<div class="weight-bar-seg" style="width:${pct.toFixed(1)}%;background:var(${timeTokens[k - 1]});" title="Bước ${k}: ${ms} ms"></div>`;
      })
      .join("");
    const timeLegend = [1, 2, 3, 4, 5, 6]
      .map(
        (k) => `<span class="weight-legend-item"><span class="weight-dot" style="background:var(${timeTokens[k - 1]});"></span><span class="mono">B${k}: ${t[`step${k}`] || 0} ms</span></span>`
      )
      .join("");

    const cardsHtml = d.results
      .map(
        (r) => `
          <div class="result-card">
            <div class="result-card-top">
              <span class="badge mono">#${r.rank} · ${ns.escapeHtml(r.species_code)}</span>
              <span class="badge badge-done mono">${r.similarity_pct.toFixed(1)}%</span>
            </div>
            <img class="result-thumb" src="${ns.escapeHtml(r.image_url)}" alt="${ns.escapeHtml(r.leaf_id)}" loading="lazy">
            <div class="result-species">${ns.escapeHtml(r.species_name_vi)}</div>
            <div class="result-sci">${ns.escapeHtml(r.scientific_name)}</div>
            <div class="sim-bar-track"><div class="sim-bar-fill" style="width:${Math.min(100, r.similarity_pct)}%"></div></div>
            <div class="result-submetrics">
              <span title="Shape">S:${r.dist_shape.toFixed(2)}</span>
              <span title="GLCM">T:${r.dist_texture.toFixed(2)}</span>
              <span title="Color">C:${r.dist_color.toFixed(2)}</span>
            </div>
            <button type="button" class="btn btn-sm pipe-compare-btn" data-leaf-id="${ns.escapeHtml(r.leaf_id)}">Đối chiếu</button>
          </div>`
      )
      .join("");

    document.getElementById("pipeBody6").innerHTML = `
      <div class="status-banner ${cls}">
        <div>
          <div class="status-banner-title">${ns.escapeHtml(ood.label)}</div>
          <div class="status-banner-desc">${ns.escapeHtml(ood.explanation)}</div>
          <div class="pipe-kv-strip" style="margin-top: var(--space-2);">
            <span class="badge mono">Nearest Dist: ${ood.nearest_distance}</span>
            <span class="badge mono">Ngưỡng P95: ${ood.threshold_p95}</span>
            <span class="badge mono">Tỷ lệ d/P95: ${ood.distance_ratio}×</span>
            <span class="badge mono">Đồng thuận Top-K: ${ood.consensus_pct}%</span>
            <span class="badge mono">Độ tin cậy: ${ood.confidence_pct}%</span>
          </div>
        </div>
      </div>

      <div class="card card-muted">
        <div class="card-header">
          <div class="card-title">Hồ sơ thời gian thực thi từng bước (Profiling)</div>
          <span class="badge badge-done mono">Tổng: ${d.total_pipeline_ms} ms</span>
        </div>
        <div class="weight-bar-track">${timeSegs}</div>
        <div class="weight-legend">${timeLegend}</div>
      </div>

      <div class="top5-grid">${cardsHtml}</div>
    `;

    document.querySelectorAll("#pipeBody6 .pipe-compare-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        ns.state.lastSearchResponse = { results: d.results, intermediate: d.intermediate };
        if (ns.searchView && ns.searchView.openCompareModal) {
          ns.searchView.openCompareModal(btn.dataset.leafId);
        }
      });
    });
  }

  async function executeStep(stepNum) {
    if (!sessionId || busy) return false;
    if (stepNum > 1 && stepState[stepNum - 1] !== "done") {
      showError(`Vui lòng chạy Bước ${stepNum - 1} trước khi chạy Bước ${stepNum}.`);
      return false;
    }

    showError("");
    busy = true;
    clearDownstream(stepNum + 1);
    stepState[stepNum] = "running";
    updateControlsUI();

    try {
      const data = await ns.api.pipelineStep(sessionId, stepNum, gatherParams());
      stepData[stepNum] = data;
      stepState[stepNum] = "done";

      if (stepNum === 1) renderStep1(data);
      else if (stepNum === 2) renderStep2(data);
      else if (stepNum === 3) renderStep3(data);
      else if (stepNum === 4) renderStep4(data);
      else if (stepNum === 5) renderStep5(data);
      else if (stepNum === 6) renderStep6(data);

      return true;
    } catch (err) {
      stepState[stepNum] = "idle";
      showError(err.message);
      return false;
    } finally {
      busy = false;
      updateControlsUI();
    }
  }

  async function runAllRemaining() {
    while (true) {
      const next = findNextRunnableStep();
      if (next === null) break;
      const ok = await executeStep(next);
      if (!ok) break;
    }
  }

  ns.pipelineView = {
    init() {
      syncMetricAndWeight();
      updateControlsUI();

      const fileInput = document.getElementById("pipeFileInput");
      const dropzone = document.getElementById("pipeDropzone");

      function handleFile(file) {
        if (!file) return;
        document.querySelectorAll(".pipe-sample-chip").forEach((c) => c.classList.remove("active"));
        const fd = new FormData();
        fd.append("query_image", file);
        initSession(fd, URL.createObjectURL(file));
      }

      fileInput.addEventListener("change", (e) => handleFile(e.target.files[0]));
      dropzone.addEventListener("dragover", (e) => {
        e.preventDefault();
        dropzone.classList.add("dragover");
      });
      dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));
      dropzone.addEventListener("drop", (e) => {
        e.preventDefault();
        dropzone.classList.remove("dragover");
        if (e.dataTransfer.files[0]) handleFile(e.dataTransfer.files[0]);
      });

      document.getElementById("pipeSampleFilter").addEventListener("change", (e) => {
        const cat = e.target.value;
        document.querySelectorAll(".pipe-sample-chip").forEach((chip) => {
          chip.classList.toggle("hidden", Boolean(cat && chip.dataset.cat !== cat));
        });
      });

      document.querySelectorAll(".pipe-sample-chip").forEach((chip) => {
        chip.addEventListener("click", () => {
          document.querySelectorAll(".pipe-sample-chip").forEach((c) => c.classList.remove("active"));
          chip.classList.add("active");
          const fd = new FormData();
          fd.append("sample_name", chip.dataset.sample);
          initSession(fd, chip.querySelector("img").src);
        });
      });

      document.querySelectorAll("[data-run-step]").forEach((btn) => {
        btn.addEventListener("click", () => executeStep(Number(btn.dataset.runStep)));
      });

      document.querySelectorAll("[data-pipe-node]").forEach((node) => {
        node.addEventListener("click", () => {
          const card = document.getElementById(`pipeCard${node.dataset.pipeNode}`);
          if (card) card.scrollIntoView({ behavior: "smooth", block: "start" });
        });
      });

      document.getElementById("pipeRunNextBtn").addEventListener("click", () => {
        const next = findNextRunnableStep();
        if (next !== null) executeStep(next);
      });
      document.getElementById("pipeRunAllBtn").addEventListener("click", runAllRemaining);
      document.getElementById("pipeResetBtn").addEventListener("click", () => {
        if (!sessionId) return;
        clearDownstream(1);
        showError("");
        updateControlsUI();
      });

      document.getElementById("pipeSegMethod").addEventListener("change", () => markStaleFrom(2));
      document.getElementById("pipeFeatureSet").addEventListener("change", () => {
        syncMetricAndWeight();
        markStaleFrom(4);
      });
      document.getElementById("pipeWeightMode").addEventListener("change", () => markStaleFrom(4));
      document.getElementById("pipeMetric").addEventListener("change", () => markStaleFrom(5));
      document.getElementById("pipeTopK").addEventListener("change", () => markStaleFrom(5));
    },

    rerenderCharts() {
      if (stepData[3]) renderStep3Charts(stepData[3]);
    },
  };
})(window.CBLIR);
