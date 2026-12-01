/* static/js/search-view.js — Search workspace, OOD status, intermediate visualizations, and comparison modal */
(function (ns) {
  const VECTOR_METRICS = [
    { value: "cosine", label: "Độ tương đồng Cosine" },
    { value: "euclidean", label: "Khoảng cách Euclidean (L2)" },
    { value: "manhattan", label: "Khoảng cách Manhattan (L1)" },
  ];

  const HIST_METRICS = [
    { value: "chi_square", label: "Khoảng cách Chi-Square (χ²)" },
    { value: "intersection", label: "Histogram Intersection" },
    { value: "bhattacharyya", label: "Khoảng cách Bhattacharyya" },
    { value: "cosine", label: "Độ tương đồng Cosine" },
  ];

  const FEATURE_DIMS = {
    core_16d: "16D",
    ext_lbp_75d: "75D",
    ext_hog_1780d: "1780D",
    ext_pca_95: "PCA 95%",
    hue_hist_180d: "180D",
    rgb_hist_96d: "96D",
  };

  const DEFAULT_SLIDERS = {
    core_16d: { shape: 45, texture: 35, color: 20 },
    ext_lbp_75d: { shape: 30, texture: 20, color: 15, lbp: 35 },
    ext_hog_1780d: { shape: 25, texture: 20, color: 15, hog: 40 },
  };

  let selectedFile = null;
  let selectedSample = null;
  let selectedDbLeafId = null;

  function applyDefaultSlidersFor(fset) {
    const defs = DEFAULT_SLIDERS[fset];
    if (!defs) return;
    const map = [
      ["shape", "wShape"],
      ["texture", "wTexture"],
      ["color", "wColor"],
      ["lbp", "wLbp"],
      ["hog", "wHog"],
    ];
    for (const [key, prefix] of map) {
      const range = document.getElementById(`${prefix}Range`);
      const val = document.getElementById(`${prefix}Val`);
      if (range && val && defs[key] !== undefined) {
        range.value = String(defs[key]);
        val.textContent = `${defs[key]}%`;
      }
    }
  }

  function syncMetricOptions(resetSliders) {
    const fset = document.getElementById("featureSetSelect").value;
    const metricEl = document.getElementById("metricSelect");
    const dimTag = document.getElementById("featureDimTag");
    const weightWrap = document.getElementById("weightModeWrap");
    const customBox = document.getElementById("customWeightsBox");
    const lbpField = document.getElementById("wLbpField");
    const hogField = document.getElementById("wHogField");

    dimTag.textContent = FEATURE_DIMS[fset] || "";
    const isHist = fset === "hue_hist_180d" || fset === "rgb_hist_96d";
    const opts = isHist ? HIST_METRICS : VECTOR_METRICS;
    const current = metricEl.value;
    metricEl.innerHTML = opts
      .map((o) => `<option value="${o.value}">${ns.escapeHtml(o.label)}</option>`)
      .join("");
    if (opts.some((o) => o.value === current)) {
      metricEl.value = current;
    }

    const supportsWeights = fset === "core_16d" || fset === "ext_lbp_75d" || fset === "ext_hog_1780d";
    weightWrap.classList.toggle("hidden", !supportsWeights);
    if (resetSliders && supportsWeights) {
      applyDefaultSlidersFor(fset);
    }

    const isCustom = supportsWeights && document.getElementById("weightModeSelect").value === "custom";
    customBox.classList.toggle("hidden", !isCustom);
    if (lbpField) lbpField.classList.toggle("hidden", fset !== "ext_lbp_75d");
    if (hogField) hogField.classList.toggle("hidden", fset !== "ext_hog_1780d");
  }

  function showPreview(src, label) {
    const img = document.getElementById("queryPreviewImg");
    const placeholder = document.getElementById("dropzonePlaceholder");
    const badge = document.getElementById("queryFileBadge");
    const btn = document.getElementById("runSearchBtn");
    img.src = src;
    img.classList.remove("hidden");
    placeholder.classList.add("hidden");
    badge.textContent = label;
    btn.disabled = false;
  }

  function clearSampleActive() {
    document.querySelectorAll(".sample-chip.active").forEach((el) => el.classList.remove("active"));
  }

  function showError(msg) {
    const box = document.getElementById("searchErrorBox");
    const text = document.getElementById("searchErrorText");
    if (!msg) {
      box.classList.add("hidden");
      return;
    }
    text.textContent = msg;
    box.classList.remove("hidden");
  }

  async function runSearch() {
    if (!selectedFile && !selectedSample && !selectedDbLeafId) return;
    showError("");

    const fd = new FormData();
    if (selectedFile) fd.append("query_image", selectedFile);
    else if (selectedSample) fd.append("sample_name", selectedSample);
    else if (selectedDbLeafId) fd.append("db_leaf_id", selectedDbLeafId);

    fd.append("feature_set", document.getElementById("featureSetSelect").value);
    fd.append("metric", document.getElementById("metricSelect").value);
    fd.append("seg_method", document.getElementById("segMethodSelect").value);
    fd.append("weight_mode", document.getElementById("weightModeSelect").value);
    fd.append("w_shape", document.getElementById("wShapeRange").value);
    fd.append("w_texture", document.getElementById("wTextureRange").value);
    fd.append("w_color", document.getElementById("wColorRange").value);
    fd.append("w_lbp", document.getElementById("wLbpRange").value);
    fd.append("w_hog", document.getElementById("wHogRange").value);
    fd.append("top_k", document.getElementById("topKSelect").value || "5");

    const btn = document.getElementById("runSearchBtn");
    btn.disabled = true;
    ns.setLoading(true, "Đang phân đoạn & trích rút đặc trưng...");

    try {
      const resp = await ns.api.search(fd);
      ns.state.lastSearchResponse = resp;
      ns.state.lastQueryLabel = resp.query_label;
      renderSearchResponse(resp);
      if (ns.evaluationView && ns.evaluationView.refreshQueryPoint) {
        ns.evaluationView.refreshQueryPoint(resp.intermediate.query_pca_3d, resp.query_label);
      }
    } catch (err) {
      showError(err.message);
    } finally {
      btn.disabled = false;
      ns.setLoading(false);
    }
  }

  function renderOodBanner(inter) {
    const ood = inter.ood;
    const banner = document.getElementById("oodBanner");
    banner.className = "status-banner";
    if (ood.status === "known") banner.classList.add("is-known");
    else if (ood.status === "uncertain") banner.classList.add("is-uncertain");
    else banner.classList.add("is-ood");

    document.getElementById("oodTitle").textContent = `${ood.label} (Tin cậy ước lượng: ${ood.confidence_pct}%)`;
    document.getElementById("oodDesc").textContent = ood.explanation;
    document.getElementById("oodDistVal").textContent = ood.nearest_distance.toFixed(4);
    document.getElementById("oodThreshVal").textContent = ood.threshold_p95.toFixed(4);
    document.getElementById("oodConsensusVal").textContent = `${ood.consensus_pct}% (${ood.predicted_species_code})`;

    const segLabels = {
      birefnet: "BiRefNet_lite",
      otsu: "Otsu + Morph",
      otsu_fallback: "Otsu (Fallback)",
      precomputed: "Mask DB",
    };
    document.getElementById("segUsedVal").textContent = segLabels[inter.seg_method_used] || inter.seg_method_used;
  }

  function renderTop5(results, inter) {
    const grid = document.getElementById("top5Grid");
    const titleEl = document.getElementById("topKTitle");
    if (titleEl) titleEl.textContent = `Top-${results.length} ảnh lá giống nhất`;
    const wTag = inter.weight_info && inter.weight_info.mode_label ? ` · ${inter.weight_info.mode_label}` : "";
    document.getElementById("activeConfigBadge").textContent =
      `${inter.feature_set_label} · ${inter.metric_label}${wTag}`;

    grid.innerHTML = results
      .map((r) => {
        const simClass = r.similarity_pct >= 70 ? "badge-done" : r.similarity_pct >= 50 ? "badge-paused" : "badge-error";
        return `
          <button type="button" class="result-card" data-compare-leaf="${ns.escapeHtml(r.leaf_id)}">
            <div class="result-card-top">
              <span class="badge mono">#${r.rank} · ${ns.escapeHtml(r.leaf_id)}</span>
              <span class="badge ${simClass} mono">${r.similarity_pct.toFixed(1)}%</span>
            </div>
            <img class="result-thumb" src="${ns.escapeHtml(r.image_url)}" alt="${ns.escapeHtml(r.species_name_vi)}">
            <div>
              <div class="result-species">${ns.escapeHtml(r.species_name_vi)} (${ns.escapeHtml(r.species_name_en)})</div>
              <div class="result-sci">${ns.escapeHtml(r.scientific_name)}</div>
            </div>
            <div class="sim-bar-track"><div class="sim-bar-fill" style="width:${Math.min(100, Math.max(2, r.similarity_pct))}%"></div></div>
            <div class="result-submetrics">
              <span>S:${r.dist_shape.toFixed(2)}</span>
              <span>T:${r.dist_texture.toFixed(2)}</span>
              <span>C:${r.dist_color.toFixed(2)}</span>
            </div>
          </button>
        `;
      })
      .join("");

    grid.querySelectorAll("[data-compare-leaf]").forEach((btn) => {
      btn.addEventListener("click", () => openCompareModal(btn.dataset.compareLeaf));
    });
  }

  function renderVisuals(inter) {
    const v = inter.visuals;
    const f = inter.features_dict;

    // 1. Segmentation
    document.getElementById("segVisualsGrid").innerHTML = [
      { title: "Normalized (256×256)", b64: v.normalized, desc: "Tỷ lệ 1:1" },
      { title: "Binary Mask", b64: v.mask, desc: `Method: ${inter.seg_method_used}` },
      { title: "Contour", b64: v.contour, desc: `Perimeter: ${f.shape.perimeter.toFixed(1)} px` },
      { title: "Leaf Cutout", b64: v.masked_crop, desc: `Area: ${f.shape.area.toFixed(0)} px²` },
    ]
      .map(
        (item) => `
        <div class="vis-frame">
          <img src="data:image/png;base64,${item.b64}" alt="${ns.escapeHtml(item.title)}">
          <div class="card-title">${ns.escapeHtml(item.title)}</div>
          <div class="vis-caption mono">${ns.escapeHtml(item.desc)}</div>
        </div>`
      )
      .join("");

    // 2. Shape & HOG
    const shapeWrap = document.getElementById("shapeOverlayFrame");
    shapeWrap.className = "vis-frame";
    shapeWrap.removeAttribute("tabindex");
    shapeWrap.removeAttribute("role");
    shapeWrap.innerHTML = `
      <img src="data:image/png;base64,${v.shape_overlay}" alt="Shape Overlay">
      <div class="card-title">Shape Overlay</div>
      <div class="vis-caption">Contour · Convex Hull · Bounding Box · Fitted Ellipse</div>
    `;

    const hogWrap = document.getElementById("hogOverlayFrame");
    hogWrap.className = "vis-frame";
    hogWrap.removeAttribute("tabindex");
    hogWrap.removeAttribute("role");
    hogWrap.innerHTML = `
      <img src="data:image/png;base64,${v.hog_overlay}" alt="HOG Gradient">
      <div class="card-title">HOG Gradient</div>
      <div class="vis-caption mono">${f.hog_stats.dim}D · ${f.hog_stats.input_size} · Cell ${f.hog_stats.cell_size}</div>
    `;

    document.getElementById("shapeMetricsTable").innerHTML = `
      <thead><tr><th>Thuộc tính</th><th class="num">Giá trị</th></tr></thead>
      <tbody>
        <tr><td class="cell-primary">Aspect Ratio (W/H)</td><td class="num">${f.shape.aspect_ratio.toFixed(4)}</td></tr>
        <tr><td class="cell-primary">Circularity (4πA/P²)</td><td class="num">${f.shape.circularity.toFixed(4)}</td></tr>
        <tr><td class="cell-primary">Solidity (A/Hull)</td><td class="num">${f.shape.solidity.toFixed(4)}</td></tr>
        <tr><td class="cell-primary">Extent (A/BBox)</td><td class="num">${f.shape.extent.toFixed(4)}</td></tr>
        <tr><td>Eccentricity (tham khảo)</td><td class="num">${f.shape.eccentricity.toFixed(4)}</td></tr>
        <tr><td>HOG Vector Energy</td><td class="num">${f.hog_stats.energy.toFixed(4)}</td></tr>
        <tr><td>HOG Mean / Std</td><td class="num">${f.hog_stats.mean.toFixed(4)} / ${f.hog_stats.std.toFixed(4)}</td></tr>
      </tbody>
    `;

    // 3. Color HSV & RGB
    const swatchEl = document.getElementById("colorSwatchBox");
    swatchEl.innerHTML = `
      <div class="swatch-dot" id="runtimeLeafSwatch"></div>
      <div>
        <div class="card-title">Sắc tố trung bình vùng lá (HSV)</div>
        <div class="vis-caption mono">H=${f.color.h_mean.toFixed(1)} · S=${f.color.s_mean.toFixed(1)} · V=${f.color.v_mean.toFixed(1)} · ${ns.escapeHtml(inter.color_swatch_hex)}</div>
      </div>
    `;
    document.getElementById("runtimeLeafSwatch").style.backgroundColor = inter.color_swatch_hex;

    document.getElementById("hueHeatmapFrame").innerHTML = `
      <img src="data:image/png;base64,${v.hue_heatmap}" alt="Hue Heatmap">
      <div class="card-title">Bản đồ quang phổ Hue trên phiến lá</div>
      <div class="vis-caption">Loại bỏ hoàn toàn nền &amp; bóng đổ nhờ mặt nạ nhị phân</div>
    `;

    document.getElementById("colorMomentsTable").innerHTML = `
      <thead><tr><th>Kênh HSV</th><th class="num">Mean (Bộ 1)</th><th class="num">Std (Bộ 1)</th><th class="num">Skewness</th></tr></thead>
      <tbody>
        <tr><td class="cell-primary">Hue (0–180)</td><td class="num">${f.color.h_mean.toFixed(2)}</td><td class="num">${f.color.h_std.toFixed(2)}</td><td class="num">${f.color.h_skew.toFixed(2)}</td></tr>
        <tr><td class="cell-primary">Saturation (0–255)</td><td class="num">${f.color.s_mean.toFixed(2)}</td><td class="num">${f.color.s_std.toFixed(2)}</td><td class="num">${f.color.s_skew.toFixed(2)}</td></tr>
        <tr><td class="cell-primary">Value (0–255)</td><td class="num">${f.color.v_mean.toFixed(2)}</td><td class="num">${f.color.v_std.toFixed(2)}</td><td class="num">${f.color.v_skew.toFixed(2)}</td></tr>
      </tbody>
    `;

    // 4. Texture GLCM & LBP
    document.getElementById("glcmHeatmapFrame").innerHTML = `
      <img src="data:image/png;base64,${v.glcm_heatmap}" alt="GLCM Heatmap">
      <div class="card-title">Ma trận đồng xuất hiện GLCM (32 mức)</div>
      <div class="vis-caption">Đo tần suất cặp mức xám theo 4 hướng &amp; 2 khoảng cách</div>
    `;
    document.getElementById("lbpMapFrame").innerHTML = `
      <img src="data:image/png;base64,${v.lbp_map}" alt="LBP Map">
      <div class="card-title">Bản đồ vi kết cấu Uniform LBP</div>
      <div class="vis-caption mono">${f.lbp_stats.params} · Entropy=${f.lbp_stats.entropy.toFixed(3)}</div>
    `;

    document.getElementById("textureMetricsTable").innerHTML = `
      <thead><tr><th>Chỉ số GLCM (6D)</th><th class="num">Giá trị</th></tr></thead>
      <tbody>
        <tr><td class="cell-primary">Contrast</td><td class="num">${f.texture.glcm_contrast.toFixed(4)}</td></tr>
        <tr><td class="cell-primary">Dissimilarity</td><td class="num">${f.texture.glcm_dissimilarity.toFixed(4)}</td></tr>
        <tr><td class="cell-primary">Homogeneity</td><td class="num">${f.texture.glcm_homogeneity.toFixed(4)}</td></tr>
        <tr><td class="cell-primary">ASM</td><td class="num">${f.texture.glcm_asm.toFixed(4)}</td></tr>
        <tr><td class="cell-primary">Energy</td><td class="num">${f.texture.glcm_energy.toFixed(4)}</td></tr>
        <tr><td class="cell-primary">Correlation</td><td class="num">${f.texture.glcm_correlation.toFixed(4)}</td></tr>
        <tr><td>LBP Peak Bin / Value</td><td class="num">#${f.lbp_stats.uniform_peak_bin} / ${f.lbp_stats.uniform_peak_val.toFixed(4)}</td></tr>
      </tbody>
    `;

    // 5. Core 16D Vector Table
    document.getElementById("coreVectorTable").innerHTML = `
      <thead>
        <tr>
          <th class="num">#</th>
          <th>Đặc trưng (Bộ 1 — 16D)</th>
          <th>Nhóm</th>
          <th class="num">Giá trị thô</th>
          <th class="num">μ (DB)</th>
          <th class="num">σ (DB)</th>
          <th class="num">Z-Score</th>
        </tr>
      </thead>
      <tbody>
        ${inter.core_16d_rows
          .map(
            (row) => `
          <tr>
            <td class="num">${row.index}</td>
            <td class="cell-primary" title="${ns.escapeHtml(row.description)}">${ns.escapeHtml(row.label)}</td>
            <td><span class="badge">${ns.escapeHtml(row.group)}</span></td>
            <td class="num">${row.raw.toFixed(4)}</td>
            <td class="num">${row.db_mean.toFixed(4)}</td>
            <td class="num">${row.db_std.toFixed(4)}</td>
            <td class="num">${row.zscore >= 0 ? "+" : ""}${row.zscore.toFixed(3)}</td>
          </tr>`
          )
          .join("")}
      </tbody>
    `;

    renderSearchCharts(inter);
  }

  function renderDistanceTable(results, inter) {
    const wCard = document.getElementById("weightDistCard");
    const wi = inter.weight_info || { blocks: [], mode_label: "", is_block_balanced: false };
    if (wi.blocks && wi.blocks.length) {
      const badgeCls = wi.is_block_balanced ? "badge-done" : "badge-paused";
      const segsHtml = wi.blocks
        .map(
          (b) =>
            `<div class="weight-bar-seg" style="width:${b.weight_pct}%; background:var(${b.color_token});" title="${ns.escapeHtml(b.label)}: ${b.weight_pct}%"></div>`
        )
        .join("");
      const legendHtml = wi.blocks
        .map(
          (b) => `
          <span class="weight-legend-item">
            <span class="weight-dot" style="background:var(${b.color_token});"></span>
            <span>${ns.escapeHtml(b.label)}: <strong class="mono">${b.weight_pct}%</strong> <span class="muted mono">(theo số chiều thô: ${b.raw_dim_pct}%)</span></span>
          </span>`
        )
        .join("");
      wCard.innerHTML = `
        <div class="card-header">
          <div class="card-title">Phân bổ trọng số giữa các khối đặc trưng</div>
          <span class="badge ${badgeCls}">${ns.escapeHtml(wi.mode_label)}</span>
        </div>
        <div class="weight-bar-track">${segsHtml}</div>
        <div class="weight-legend">${legendHtml}</div>
      `;
    } else {
      wCard.innerHTML = `
        <div class="card-header">
          <div class="card-title">${ns.escapeHtml(inter.feature_set_label)} (${inter.feature_dim} chiều)</div>
          <span class="badge mono">${ns.escapeHtml(inter.metric_label)}</span>
        </div>
      `;
    }

    document.getElementById("distanceBreakdownTable").innerHTML = `
      <thead>
        <tr>
          <th class="num">Hạng</th>
          <th>Leaf_ID</th>
          <th>Loài cây</th>
          <th class="num">Dist chính</th>
          <th class="num">D_Shape (4D)</th>
          <th class="num">D_GLCM (6D)</th>
          <th class="num">D_Color (6D)</th>
          <th class="num">D_LBP (59D)</th>
          <th class="num">Tương đồng</th>
        </tr>
      </thead>
      <tbody>
        ${results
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
            <td class="num"><span class="badge badge-done mono">${r.similarity_pct.toFixed(2)}%</span></td>
          </tr>`
          )
          .join("")}
      </tbody>
    `;
  }

  function renderSearchCharts(inter) {
    if (typeof Chart === "undefined") return;
    const gridColor = ns.token("--border");
    const textColor = ns.token("--muted-foreground");
    const c1 = ns.token("--chart-1");
    const c2 = ns.token("--chart-2");
    const c4 = ns.token("--chart-4");
    const c5 = ns.token("--chart-5");

    const baseScale = {
      ticks: { color: textColor, maxTicksLimit: 8 },
      grid: { color: gridColor },
    };

    // Hue 180 bins
    ns.destroyChart("hueHist");
    ns.state.charts.hueHist = new Chart(document.getElementById("hueHistChart"), {
      type: "line",
      data: {
        labels: inter.hue_hist_180d.map((_, i) => i),
        datasets: [{
          label: "Tần suất Hue (L1)",
          data: inter.hue_hist_180d,
          borderColor: c2,
          borderWidth: 1.5,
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

    // RGB 32×3 bins
    ns.destroyChart("rgbHist");
    ns.state.charts.rgbHist = new Chart(document.getElementById("rgbHistChart"), {
      type: "line",
      data: {
        labels: inter.rgb_hist_channels.r.map((_, i) => `B${i + 1}`),
        datasets: [
          { label: "Red", data: inter.rgb_hist_channels.r, borderColor: c4, borderWidth: 1.5, pointRadius: 0 },
          { label: "Green", data: inter.rgb_hist_channels.g, borderColor: c2, borderWidth: 1.5, pointRadius: 0 },
          { label: "Blue", data: inter.rgb_hist_channels.b, borderColor: c1, borderWidth: 1.5, pointRadius: 0 },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { labels: { color: textColor } } },
        scales: { x: baseScale, y: baseScale },
      },
    });

    // LBP 59 bins
    ns.destroyChart("lbpHist");
    ns.state.charts.lbpHist = new Chart(document.getElementById("lbpHistChart"), {
      type: "bar",
      data: {
        labels: inter.lbp_59d.map((_, i) => i),
        datasets: [{
          label: "Uniform LBP (59 bins)",
          data: inter.lbp_59d,
          backgroundColor: c5,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { labels: { color: textColor } } },
        scales: { x: baseScale, y: baseScale },
      },
    });

    // Radar chart
    ns.destroyChart("queryRadar");
    ns.state.charts.queryRadar = new Chart(document.getElementById("queryRadarChart"), {
      type: "radar",
      data: {
        labels: inter.radar.labels,
        datasets: [{
          label: "Ảnh truy vấn",
          data: inter.radar.values,
          borderColor: c1,
          borderWidth: 2,
          pointRadius: 3,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { labels: { color: textColor } } },
        scales: {
          r: {
            min: 0,
            max: 1,
            grid: { color: gridColor },
            angleLines: { color: gridColor },
            pointLabels: { color: textColor },
            ticks: { display: false },
          },
        },
      },
    });
  }

  function renderSearchResponse(resp) {
    document.getElementById("searchEmptyState").classList.add("hidden");
    const section = document.getElementById("searchResultsSection");
    section.classList.remove("hidden");
    renderOodBanner(resp.intermediate);
    renderTop5(resp.results, resp.intermediate);
    renderVisuals(resp.intermediate);
    renderDistanceTable(resp.results, resp.intermediate);
  }

  function renderCompareOverlayLine(chartKey, canvasId, labels, qData, tData, targetId) {
    if (typeof Chart === "undefined") return;
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;
    const gridColor = ns.token("--border");
    const textColor = ns.token("--muted-foreground");
    const baseScale = {
      ticks: { color: textColor, maxTicksLimit: 8 },
      grid: { color: gridColor },
    };
    ns.destroyChart(chartKey);
    ns.state.charts[chartKey] = new Chart(canvas, {
      type: "line",
      data: {
        labels,
        datasets: [
          {
            label: "Query",
            data: qData,
            borderColor: ns.token("--chart-1"),
            borderWidth: 1.8,
            pointRadius: 0,
            fill: false,
          },
          {
            label: targetId,
            data: tData,
            borderColor: ns.token("--chart-2"),
            borderWidth: 1.8,
            pointRadius: 0,
            fill: false,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { labels: { color: textColor } } },
        scales: { x: baseScale, y: baseScale },
      },
    });
  }

  async function openCompareModal(leafId) {
    const last = ns.state.lastSearchResponse;
    if (!last) return;
    ns.setLoading(true, `Đang đối chiếu với ${leafId}...`);
    try {
      const target = await ns.api.compare(leafId);
      const qInter = last.intermediate;
      const body = document.getElementById("compareModalBody");
      const matchItem = (last.results || []).find((r) => r.leaf_id === leafId) || null;
      const tId = target.leaf.leaf_id;
      const tIdEsc = ns.escapeHtml(tId);
      const tVis = target.visuals || {};
      const qShape = qInter.features_dict.shape;
      const tShape = target.features_dict.shape;
      const qColor = qInter.features_dict.color;
      const tColor = target.features_dict.color;

      document.getElementById("compareModalTitle").textContent =
        `Đối chiếu Side-by-Side: Query vs ${tId}`;
      document.getElementById("compareModalSubtitle").textContent =
        `${target.leaf.species_name_vi} (${target.leaf.species_name_en}) · ${target.leaf.scientific_name}`;
      document.getElementById("compareFooterMeta").textContent =
        `Đối chiếu 4 tầng: Hình học & HOG · Segmentation · Color · Texture`;

      const rowsHtml = qInter.core_16d_rows
        .map((row, idx) => {
          const tVal = target.core_16d_raw[idx];
          const diff = Math.abs(row.raw - tVal);
          return `
            <tr>
              <td class="cell-primary">${ns.escapeHtml(row.label)}</td>
              <td><span class="badge">${ns.escapeHtml(row.group)}</span></td>
              <td class="num">${row.raw.toFixed(4)}</td>
              <td class="num">${tVal.toFixed(4)}</td>
              <td class="num">${diff.toFixed(4)}</td>
            </tr>`;
        })
        .join("");

      const glcmRowsHtml = qInter.core_16d_rows
        .map((row, idx) => ({ row, idx }))
        .filter(({ row }) => row.group === "Texture")
        .map(({ row, idx }) => {
          const tVal = target.core_16d_raw[idx];
          const diff = Math.abs(row.raw - tVal);
          return `
            <tr>
              <td class="cell-primary">${ns.escapeHtml(row.label)}</td>
              <td class="num">${row.raw.toFixed(4)}</td>
              <td class="num">${tVal.toFixed(4)}</td>
              <td class="num">${diff.toFixed(4)}</td>
            </tr>`;
        })
        .join("");

      const distStripHtml = matchItem
        ? `
          <div class="weight-legend">
            <span class="badge badge-done mono">Tương đồng ${matchItem.similarity_pct.toFixed(2)}%</span>
            <span class="badge mono">Dist: ${matchItem.total_dist.toFixed(4)}</span>
            <span class="badge mono">Shape: ${matchItem.dist_shape.toFixed(4)}</span>
            <span class="badge mono">GLCM: ${matchItem.dist_texture.toFixed(4)}</span>
            <span class="badge mono">Color: ${matchItem.dist_color.toFixed(4)}</span>
            <span class="badge mono">LBP: ${matchItem.dist_lbp.toFixed(4)}</span>
            <span class="badge mono">HOG: ${matchItem.dist_hog.toFixed(4)}</span>
          </div>`
        : "";

      body.innerHTML = `
        <div class="tabs" id="compareTabs" role="tablist">
          <button type="button" class="tab-btn active" data-cmp-tab="cmp-overview">1. Tổng quan &amp; Hình học</button>
          <button type="button" class="tab-btn" data-cmp-tab="cmp-seg">2. Segmentation</button>
          <button type="button" class="tab-btn" data-cmp-tab="cmp-color">3. Color (HSV &amp; RGB)</button>
          <button type="button" class="tab-btn" data-cmp-tab="cmp-texture">4. Texture (GLCM &amp; LBP)</button>
        </div>

        <div class="tab-pane active" id="cmp-overview">
          ${distStripHtml}
          <div class="vis-grid-4">
            <div class="vis-frame">
              <img src="data:image/png;base64,${qInter.visuals.shape_overlay}" alt="Query hình học">
              <div class="vis-caption">Query · Hình học</div>
            </div>
            <div class="vis-frame">
              <img src="data:image/png;base64,${tVis.shape_overlay || target.shape_overlay_base64}" alt="Match hình học">
              <div class="vis-caption">${tIdEsc} · Hình học</div>
            </div>
            <div class="vis-frame">
              <img src="data:image/png;base64,${qInter.visuals.hog_overlay}" alt="Query HOG">
              <div class="vis-caption">Query · HOG Gradient</div>
            </div>
            <div class="vis-frame">
              <img src="data:image/png;base64,${tVis.hog_overlay || target.hog_overlay_base64}" alt="Match HOG">
              <div class="vis-caption">${tIdEsc} · HOG Gradient</div>
            </div>
          </div>
          <div class="vis-grid-2">
            <div class="card card-muted">
              <div class="card-title">So khớp Radar Profile</div>
              <div class="chart-wrap"><canvas id="compareRadarCanvas"></canvas></div>
            </div>
            <div class="table-scroll" style="max-height: 290px;">
              <table class="data-table">
                <thead>
                  <tr>
                    <th>Đặc trưng</th>
                    <th>Nhóm</th>
                    <th class="num">Query</th>
                    <th class="num">Ứng viên</th>
                    <th class="num">|Δ|</th>
                  </tr>
                </thead>
                <tbody>${rowsHtml}</tbody>
              </table>
            </div>
          </div>
        </div>

        <div class="tab-pane" id="cmp-seg">
          <div class="vis-grid-4">
            <div class="vis-frame">
              <img src="data:image/png;base64,${qInter.visuals.mask}" alt="Query Binary Mask">
              <div class="vis-caption">Query · Binary Mask (${ns.escapeHtml(qInter.seg_method_used)})</div>
            </div>
            <div class="vis-frame">
              <img src="data:image/png;base64,${tVis.mask}" alt="Match Binary Mask">
              <div class="vis-caption">${tIdEsc} · Binary Mask (${ns.escapeHtml(target.seg_method_used || "birefnet")})</div>
            </div>
            <div class="vis-frame">
              <img src="data:image/png;base64,${qInter.visuals.masked_crop}" alt="Query Cutout">
              <div class="vis-caption">Query · Leaf Cutout</div>
            </div>
            <div class="vis-frame">
              <img src="data:image/png;base64,${tVis.masked_crop}" alt="Match Cutout">
              <div class="vis-caption">${tIdEsc} · Leaf Cutout</div>
            </div>
          </div>
          <div class="vis-grid-2">
            <div class="vis-frame">
              <img src="data:image/png;base64,${qInter.visuals.contour}" alt="Query Contour">
              <div class="vis-caption">Query · Contour · Area: <span class="mono">${qShape.area.toFixed(0)} px²</span> · Perimeter: <span class="mono">${qShape.perimeter.toFixed(1)} px</span></div>
            </div>
            <div class="vis-frame">
              <img src="data:image/png;base64,${tVis.contour}" alt="Match Contour">
              <div class="vis-caption">${tIdEsc} · Contour · Area: <span class="mono">${tShape.area.toFixed(0)} px²</span> · Perimeter: <span class="mono">${tShape.perimeter.toFixed(1)} px</span></div>
            </div>
          </div>
        </div>

        <div class="tab-pane" id="cmp-color">
          <div class="vis-grid-2">
            <div class="vis-frame">
              <img src="data:image/png;base64,${qInter.visuals.hue_heatmap}" alt="Query Hue Heatmap">
              <div class="swatch-box">
                <span class="swatch-dot" style="background:${ns.escapeHtml(qInter.color_swatch_hex)};"></span>
                <div class="vis-caption"><strong>Query</strong> · <span class="mono">${ns.escapeHtml(qInter.color_swatch_hex)}</span> · HSV(<span class="mono">${qColor.h_mean.toFixed(1)}, ${qColor.s_mean.toFixed(1)}, ${qColor.v_mean.toFixed(1)}</span>)</div>
              </div>
            </div>
            <div class="vis-frame">
              <img src="data:image/png;base64,${tVis.hue_heatmap}" alt="Match Hue Heatmap">
              <div class="swatch-box">
                <span class="swatch-dot" style="background:${ns.escapeHtml(target.color_swatch_hex)};"></span>
                <div class="vis-caption"><strong>${tIdEsc}</strong> · <span class="mono">${ns.escapeHtml(target.color_swatch_hex)}</span> · HSV(<span class="mono">${tColor.h_mean.toFixed(1)}, ${tColor.s_mean.toFixed(1)}, ${tColor.v_mean.toFixed(1)}</span>)</div>
              </div>
            </div>
          </div>
          <div class="vis-grid-2">
            <div class="card card-muted">
              <div class="card-title">So khớp Hue Histogram (180D)</div>
              <div class="chart-wrap"><canvas id="compareHueCanvas"></canvas></div>
            </div>
            <div class="card card-muted">
              <div class="card-title">So khớp RGB Histogram (96D · R | G | B)</div>
              <div class="chart-wrap"><canvas id="compareRgbCanvas"></canvas></div>
            </div>
          </div>
        </div>

        <div class="tab-pane" id="cmp-texture">
          <div class="vis-grid-4">
            <div class="vis-frame">
              <img src="data:image/png;base64,${qInter.visuals.glcm_heatmap}" alt="Query GLCM">
              <div class="vis-caption">Query · GLCM Heatmap</div>
            </div>
            <div class="vis-frame">
              <img src="data:image/png;base64,${tVis.glcm_heatmap}" alt="Match GLCM">
              <div class="vis-caption">${tIdEsc} · GLCM Heatmap</div>
            </div>
            <div class="vis-frame">
              <img src="data:image/png;base64,${qInter.visuals.lbp_map}" alt="Query LBP Map">
              <div class="vis-caption">Query · LBP Texture Map</div>
            </div>
            <div class="vis-frame">
              <img src="data:image/png;base64,${tVis.lbp_map}" alt="Match LBP Map">
              <div class="vis-caption">${tIdEsc} · LBP Texture Map</div>
            </div>
          </div>
          <div class="vis-grid-2">
            <div class="card card-muted">
              <div class="card-title">So khớp Uniform LBP (59D)</div>
              <div class="chart-wrap"><canvas id="compareLbpCanvas"></canvas></div>
            </div>
            <div class="table-scroll">
              <table class="data-table">
                <thead>
                  <tr>
                    <th>Đặc trưng GLCM (6D)</th>
                    <th class="num">Query</th>
                    <th class="num">Ứng viên</th>
                    <th class="num">|Δ|</th>
                  </tr>
                </thead>
                <tbody>${glcmRowsHtml}</tbody>
              </table>
            </div>
          </div>
        </div>
      `;

      const renderedCompareCharts = { overview: false, color: false, texture: false };
      function ensureCompareCharts(tabId) {
        if (tabId === "cmp-overview" && !renderedCompareCharts.overview) {
          renderedCompareCharts.overview = true;
          if (typeof Chart !== "undefined") {
            ns.destroyChart("compareRadar");
            const gridColor = ns.token("--border");
            const textColor = ns.token("--muted-foreground");
            ns.state.charts.compareRadar = new Chart(document.getElementById("compareRadarCanvas"), {
              type: "radar",
              data: {
                labels: qInter.radar.labels,
                datasets: [
                  { label: "Query", data: qInter.radar.values, borderColor: ns.token("--chart-1"), borderWidth: 2 },
                  { label: tId, data: target.radar_values, borderColor: ns.token("--chart-2"), borderWidth: 2 },
                ],
              },
              options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { labels: { color: textColor } } },
                scales: {
                  r: {
                    min: 0,
                    max: 1,
                    grid: { color: gridColor },
                    angleLines: { color: gridColor },
                    pointLabels: { color: textColor },
                    ticks: { display: false },
                  },
                },
              },
            });
          }
        } else if (tabId === "cmp-color" && !renderedCompareCharts.color) {
          renderedCompareCharts.color = true;
          const hueLabels = qInter.hue_hist_180d.map((_, i) => i);
          renderCompareOverlayLine("compareHue", "compareHueCanvas", hueLabels, qInter.hue_hist_180d, target.hue_hist_180d || [], tId);
          const qRgb = [
            ...qInter.rgb_hist_channels.r,
            ...qInter.rgb_hist_channels.g,
            ...qInter.rgb_hist_channels.b,
          ];
          const tRgbCh = target.rgb_hist_channels || { r: [], g: [], b: [] };
          const tRgb = [...tRgbCh.r, ...tRgbCh.g, ...tRgbCh.b];
          const rgbLabels = qRgb.map((_, i) => (i < 32 ? `R${i + 1}` : i < 64 ? `G${i - 31}` : `B${i - 63}`));
          renderCompareOverlayLine("compareRgb", "compareRgbCanvas", rgbLabels, qRgb, tRgb, tId);
        } else if (tabId === "cmp-texture" && !renderedCompareCharts.texture) {
          renderedCompareCharts.texture = true;
          const lbpLabels = qInter.lbp_59d.map((_, i) => i);
          renderCompareOverlayLine("compareLbp", "compareLbpCanvas", lbpLabels, qInter.lbp_59d, target.lbp_59d || [], tId);
        }
      }

      body.querySelectorAll("#compareTabs .tab-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
          const tabId = btn.dataset.cmpTab;
          body.querySelectorAll("#compareTabs .tab-btn").forEach((b) => b.classList.remove("active"));
          body.querySelectorAll(".tab-pane").forEach((p) => p.classList.remove("active"));
          btn.classList.add("active");
          document.getElementById(tabId).classList.add("active");
          ensureCompareCharts(tabId);
        });
      });

      ns.openModal("compareModal");
      ensureCompareCharts("cmp-overview");
    } catch (err) {
      showError(err.message);
    } finally {
      ns.setLoading(false);
    }
  }

  ns.searchView = {
    init() {
      syncMetricOptions(true);

      document.getElementById("featureSetSelect").addEventListener("change", () => syncMetricOptions(true));
      document.getElementById("weightModeSelect").addEventListener("change", () => syncMetricOptions(false));

      ["wShape", "wTexture", "wColor", "wLbp", "wHog"].forEach((prefix) => {
        const range = document.getElementById(`${prefix}Range`);
        const val = document.getElementById(`${prefix}Val`);
        if (!range || !val) return;
        range.addEventListener("input", () => {
          val.textContent = `${range.value}%`;
        });
      });

      const fileInput = document.getElementById("queryFileInput");
      const dropzone = document.getElementById("queryDropzone");

      function handleFile(file) {
        if (!file) return;
        selectedFile = file;
        selectedSample = null;
        selectedDbLeafId = null;
        clearSampleActive();
        const url = URL.createObjectURL(file);
        showPreview(url, file.name);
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

      document.getElementById("sampleFilterSelect").addEventListener("change", (e) => {
        const cat = e.target.value;
        document.querySelectorAll(".sample-chip").forEach((chip) => {
          chip.classList.toggle("hidden", Boolean(cat && chip.dataset.cat !== cat));
        });
      });

      document.querySelectorAll(".sample-chip").forEach((chip) => {
        chip.addEventListener("click", () => {
          selectedFile = null;
          selectedDbLeafId = null;
          selectedSample = chip.dataset.sample;
          clearSampleActive();
          chip.classList.add("active");
          const imgSrc = chip.querySelector("img").src;
          showPreview(imgSrc, `Mẫu: ${chip.dataset.cat}`);
        });
      });

      document.getElementById("runSearchBtn").addEventListener("click", runSearch);

      // Intermediate tabs
      document.querySelectorAll("#interTabs .tab-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
          document.querySelectorAll("#interTabs .tab-btn").forEach((b) => b.classList.remove("active"));
          document.querySelectorAll("#searchResultsSection .tab-pane").forEach((p) => p.classList.remove("active"));
          btn.classList.add("active");
          document.getElementById(`pane-${btn.dataset.tab}`).classList.add("active");
        });
      });
    },

    queryByDbLeaf(leafId, imageUrl) {
      selectedFile = null;
      selectedSample = null;
      selectedDbLeafId = leafId;
      clearSampleActive();
      showPreview(imageUrl, leafId);
      ns.switchView("search");
      runSearch();
    },

    rerenderCharts() {
      if (ns.state.lastSearchResponse) {
        renderSearchCharts(ns.state.lastSearchResponse.intermediate);
      }
    },

    openCompareModal(leafId) {
      return openCompareModal(leafId);
    },
  };
})(window.CBLIR);
