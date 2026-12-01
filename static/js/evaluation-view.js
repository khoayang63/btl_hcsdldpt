/* static/js/evaluation-view.js — Quantitative Precision@K benchmarks, PCA 2D scatter & Scree plot */
(function (ns) {
  let cachedPayload = null;
  let lastQueryPoint = null;
  let lastQueryLabel = "";

  const SPECIES_COLOR_TOKENS = [
    "--chart-1",
    "--chart-2",
    "--chart-3",
    "--chart-4",
    "--chart-5",
    "--chart-6",
    "--chart-7",
    "--chart-8",
  ];

  function renderBenchmarkTable(evalData) {
    const rows = evalData.benchmarks || [];
    const tbody = document.getElementById("evalBenchmarkBody");
    if (!rows.length) {
      tbody.innerHTML = `<tr><td colspan="6">Chưa có dữ liệu benchmark. Hãy chạy extract_features.py.</td></tr>`;
      return;
    }

    const best = rows.reduce((a, b) => (b.map_at_5 > a.map_at_5 ? b : a), rows[0]);
    const evalTip = document.getElementById("evalSummaryTip");
    if (evalTip) {
      evalTip.dataset.tip =
        `Đánh giá thực nghiệm trên ${evalData.num_queries} ảnh truy vấn độc lập đối chiếu với ${evalData.num_db_images} ảnh trong SQLite`;
    }
    document.getElementById("evalBestBadge").textContent =
      `Cao nhất: ${best.feature_set_label} · ${best.metric_label} (mAP@5 = ${best.map_at_5}%)`;
    const pcaTip = document.getElementById("pca95Tip");
    if (pcaTip) {
      pcaTip.dataset.tip =
        `Chiếu PCA trên Bộ 2C (1839D) cần ${evalData.pca_95_dims} thành phần chính để giữ ≥ 95% phương sai`;
    }

    tbody.innerHTML = rows
      .map((r) => {
        const isBest = r.feature_set === best.feature_set && r.metric === best.metric;
        return `
          <tr class="${isBest ? "best-row" : ""}">
            <td class="cell-primary">${ns.escapeHtml(r.feature_set_label)}</td>
            <td>${ns.escapeHtml(r.metric_label)}</td>
            <td class="num">${r.p_at_1.toFixed(2)}%</td>
            <td class="num">${r.p_at_3.toFixed(2)}%</td>
            <td class="num">${r.p_at_5.toFixed(2)}%</td>
            <td class="num cell-primary">${r.map_at_5.toFixed(2)}%</td>
          </tr>`;
      })
      .join("");
  }

  function renderSpeciesTable(stats) {
    const table = document.getElementById("speciesStatsTable");
    table.innerHTML = `
      <thead>
        <tr>
          <th>Mã</th>
          <th>Loài cây</th>
          <th>Tên khoa học</th>
          <th>Họ</th>
          <th class="num">Số mẫu</th>
          <th class="num">TB Circularity</th>
          <th class="num">TB Solidity</th>
          <th class="num">TB Aspect Ratio</th>
          <th class="num">TB Hue</th>
          <th class="num">TB GLCM Contrast</th>
        </tr>
      </thead>
      <tbody>
        ${stats.species
          .map(
            (s) => `
          <tr>
            <td class="cell-primary mono">${ns.escapeHtml(s.code)}</td>
            <td class="cell-primary">${ns.escapeHtml(s.name_vi)} (${ns.escapeHtml(s.name_en)})</td>
            <td class="muted">${ns.escapeHtml(s.scientific_name)}</td>
            <td>${ns.escapeHtml(s.family)}</td>
            <td class="num">${s.count}</td>
            <td class="num">${Number(s.avg_circularity || 0).toFixed(4)}</td>
            <td class="num">${Number(s.avg_solidity || 0).toFixed(4)}</td>
            <td class="num">${Number(s.avg_aspect_ratio || 0).toFixed(4)}</td>
            <td class="num">${Number(s.avg_hue || 0).toFixed(2)}</td>
            <td class="num">${Number(s.avg_contrast || 0).toFixed(4)}</td>
          </tr>`
          )
          .join("")}
      </tbody>
    `;
  }

  function renderCharts() {
    if (!cachedPayload || typeof Chart === "undefined") return;
    const { evaluation, pca_points } = cachedPayload;
    const gridColor = ns.token("--border");
    const textColor = ns.token("--muted-foreground");
    const fgColor = ns.token("--foreground");

    // 1. PCA 2D Scatter grouped by species
    const groups = {};
    for (const pt of pca_points) {
      const key = `${pt.species_code} · ${pt.name_en}`;
      if (!groups[key]) groups[key] = [];
      groups[key].push({ x: pt.pca_x, y: pt.pca_y, leaf_id: pt.leaf_id });
    }

    const datasets = Object.keys(groups)
      .sort()
      .map((label, idx) => ({
        label,
        data: groups[label],
        backgroundColor: ns.token(SPECIES_COLOR_TOKENS[idx % SPECIES_COLOR_TOKENS.length]),
        pointRadius: 3,
      }));

    if (lastQueryPoint) {
      datasets.push({
        label: `Query (${lastQueryLabel})`,
        data: [{ x: lastQueryPoint[0], y: lastQueryPoint[1] }],
        backgroundColor: fgColor,
        borderColor: ns.token("--status-error"),
        borderWidth: 2,
        pointStyle: "star",
        pointRadius: 9,
      });
    }

    ns.destroyChart("pcaScatter");
    ns.state.charts.pcaScatter = new Chart(document.getElementById("pcaScatterChart"), {
      type: "scatter",
      data: { datasets },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { position: "bottom", labels: { color: textColor, boxWidth: 10 } },
        },
        scales: {
          x: { title: { display: true, text: "PC1", color: textColor }, ticks: { color: textColor }, grid: { color: gridColor } },
          y: { title: { display: true, text: "PC2", color: textColor }, ticks: { color: textColor }, grid: { color: gridColor } },
        },
      },
    });

    // 2. PCA Explained Variance (Scree + Cumulative)
    const evr = evaluation.pca_vis_evr || [];
    const cum = evaluation.pca_vis_cumulative || [];
    ns.destroyChart("pcaEvr");
    ns.state.charts.pcaEvr = new Chart(document.getElementById("pcaEvrChart"), {
      type: "bar",
      data: {
        labels: evr.map((_, i) => `PC${i + 1}`),
        datasets: [
          {
            type: "bar",
            label: "Phương sai từng PC (%)",
            data: evr,
            backgroundColor: ns.token("--chart-1"),
          },
          {
            type: "line",
            label: "Tích lũy (%)",
            data: cum,
            borderColor: ns.token("--chart-2"),
            borderWidth: 2,
            tension: 0.25,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { position: "bottom", labels: { color: textColor } } },
        scales: {
          x: { ticks: { color: textColor }, grid: { color: gridColor } },
          y: {
            min: 0,
            max: 100,
            ticks: { color: textColor, callback: (v) => `${v}%` },
            grid: { color: gridColor },
          },
        },
      },
    });
  }

  async function loadEvaluation() {
    ns.setLoading(true, "Đang tải kết quả đánh giá & PCA...");
    try {
      cachedPayload = await ns.api.getEvaluation();
      renderBenchmarkTable(cachedPayload.evaluation || {});
      renderSpeciesTable(cachedPayload.stats);
      renderCharts();
    } finally {
      ns.setLoading(false);
    }
  }

  ns.evaluationView = {
    loaded: false,
    ensureLoaded() {
      if (!this.loaded) {
        this.loaded = true;
        loadEvaluation();
      } else {
        renderCharts();
      }
    },
    refreshQueryPoint(coords3d, label) {
      lastQueryPoint = coords3d;
      lastQueryLabel = label;
      if (this.loaded) renderCharts();
    },
    rerenderCharts() {
      if (this.loaded) renderCharts();
    },
  };
})(window.CBLIR);
