/* static/js/evaluation-view.js — Quantitative Precision@K benchmarks, PCA 2D scatter & Scree plot */
(function (ns) {
  let cachedPayload = null;
  let lastQueryPoint = null;
  let lastQueryLabel = "";
  let selectedSpecies = "ALL";
  let pcaMode = "2d";

  // Trạng thái camera tương tác cho PCA 3D
  const pca3dState = {
    yaw: -0.62,
    pitch: 0.42,
    zoom: 1.0,
    dragging: false,
    lastX: 0,
    lastY: 0,
    hiddenGroups: new Set(),
    projected: [],
    bound: false,
  };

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

  function populateSpeciesFilter(evalData, stats) {
    const sel = document.getElementById("evalSpeciesFilter");
    if (!sel) return;
    const speciesList = (stats && stats.species) || [];
    const totalQ = evalData.num_queries || 0;
    const opts = [
      `<option value="ALL">Tất cả ${speciesList.length || 8} loài (${totalQ} truy vấn)</option>`,
    ];
    for (const s of speciesList) {
      const sampleRow = (evalData.benchmarks || [])[0];
      const spInfo = sampleRow && sampleRow.per_species ? sampleRow.per_species[s.code] : null;
      const qCount = spInfo ? spInfo.num_queries : 5;
      opts.push(
        `<option value="${ns.escapeHtml(s.code)}">${ns.escapeHtml(s.name_vi)} (${ns.escapeHtml(s.name_en)} — ${qCount} truy vấn)</option>`
      );
    }
    sel.innerHTML = opts.join("");
    sel.value = selectedSpecies;
    if (!sel.dataset.bound) {
      sel.dataset.bound = "1";
      sel.addEventListener("change", () => {
        selectedSpecies = sel.value || "ALL";
        if (cachedPayload) {
          renderBenchmarkTable(cachedPayload.evaluation || {});
        }
      });
    }
  }

  function renderBenchmarkTable(evalData) {
    const rows = evalData.benchmarks || [];
    const tbody = document.getElementById("evalBenchmarkBody");
    if (!rows.length) {
      tbody.innerHTML = `<tr><td colspan="6">Chưa có dữ liệu benchmark. Hãy chạy extract_features.py.</td></tr>`;
      return;
    }

    const activeSp = selectedSpecies && selectedSpecies !== "ALL" ? selectedSpecies : null;
    const viewRows = rows.map((r) => {
      const sp = activeSp && r.per_species ? r.per_species[activeSp] : null;
      if (sp) {
        return {
          feature_set_label: r.feature_set_label,
          metric_label: r.metric_label,
          p_at_1: sp.p_at_1,
          p_at_3: sp.p_at_3,
          p_at_5: sp.p_at_5,
          map_at_5: sp.map_at_5,
          num_queries: sp.num_queries,
        };
      }
      return {
        feature_set_label: r.feature_set_label,
        metric_label: r.metric_label,
        p_at_1: r.p_at_1,
        p_at_3: r.p_at_3,
        p_at_5: r.p_at_5,
        map_at_5: r.map_at_5,
        num_queries: evalData.num_queries,
      };
    });

    const best = viewRows.reduce(
      (a, b) => (b.map_at_5 > a.map_at_5 || (b.map_at_5 === a.map_at_5 && b.p_at_1 > a.p_at_1) ? b : a),
      viewRows[0]
    );
    const evalTip = document.getElementById("evalSummaryTip");
    if (evalTip) {
      if (activeSp) {
        evalTip.dataset.tip =
          `Đánh giá riêng cho loài ${activeSp} trên ${best.num_queries} ảnh truy vấn độc lập đối chiếu với ${evalData.num_db_images} ảnh trong SQLite`;
      } else {
        evalTip.dataset.tip =
          `Đánh giá thực nghiệm trên ${evalData.num_queries} ảnh truy vấn độc lập đối chiếu với ${evalData.num_db_images} ảnh trong SQLite`;
      }
    }
    const scopePrefix = activeSp ? `[${activeSp}] Cao nhất:` : "Cao nhất:";
    document.getElementById("evalBestBadge").textContent =
      `${scopePrefix} ${best.feature_set_label} · ${best.metric_label} (mAP@5 = ${best.map_at_5.toFixed(2)}%)`;
    const pcaTip = document.getElementById("pca95Tip");
    if (pcaTip) {
      pcaTip.dataset.tip =
        `Chiếu PCA trên Bộ 2C (1839D) cần ${evalData.pca_95_dims} thành phần chính để giữ ≥ 95% phương sai`;
    }

    tbody.innerHTML = viewRows
      .map((r) => {
        const isBest = r === best;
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

  function bindPcaModeSelector() {
    const sel = document.getElementById("pcaDimMode");
    if (!sel || sel.dataset.bound) return;
    sel.dataset.bound = "1";
    sel.addEventListener("change", () => {
      pcaMode = sel.value === "3d" ? "3d" : "2d";
      renderPcaView();
    });
  }

  function updatePcaHeader(evaluation) {
    const titleEl = document.getElementById("pcaSpaceTitle");
    if (!titleEl) return;
    const cum = (evaluation && evaluation.pca_vis_cumulative) || [];
    if (pcaMode === "3d") {
      const pct3 = cum[2] !== undefined ? ` — ${Number(cum[2]).toFixed(2)}% var` : "";
      titleEl.textContent = `Không gian PCA 3D (PC1 · PC2 · PC3${pct3})`;
    } else {
      const pct2 = cum[1] !== undefined ? ` — ${Number(cum[1]).toFixed(2)}% var` : "";
      titleEl.textContent = `Không gian PCA 2D (PC1 vs PC2${pct2})`;
    }
  }

  function project3D(x, y, z, cx, cy, scale) {
    const cosY = Math.cos(pca3dState.yaw);
    const sinY = Math.sin(pca3dState.yaw);
    const cosP = Math.cos(pca3dState.pitch);
    const sinP = Math.sin(pca3dState.pitch);

    const x1 = x * cosY - z * sinY;
    const z1 = x * sinY + z * cosY;
    const y2 = y * cosP - z1 * sinP;
    const z2 = y * sinP + z1 * cosP;

    const camDist = 3.6;
    const persp = camDist / Math.max(camDist - z2, 0.5);
    return {
      sx: cx + x1 * scale * persp,
      sy: cy - y2 * scale * persp,
      depth: z2,
      persp,
    };
  }

  function build3dLegend(groupKeys) {
    const legendEl = document.getElementById("pca3dLegend");
    if (!legendEl) return;
    legendEl.innerHTML = groupKeys
      .map((key, idx) => {
        const color = ns.token(SPECIES_COLOR_TOKENS[idx % SPECIES_COLOR_TOKENS.length]);
        const isOff = pca3dState.hiddenGroups.has(key);
        return `
          <button type="button" class="pca-3d-legend-btn${isOff ? " is-off" : ""}" data-group="${ns.escapeHtml(key)}">
            <span class="pca-3d-swatch" style="background:${color}"></span>
            <span>${ns.escapeHtml(key)}</span>
          </button>`;
      })
      .join("");

    legendEl.querySelectorAll(".pca-3d-legend-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const g = btn.dataset.group;
        if (pca3dState.hiddenGroups.has(g)) {
          pca3dState.hiddenGroups.delete(g);
        } else {
          pca3dState.hiddenGroups.add(g);
        }
        drawPca3D();
        build3dLegend(groupKeys);
      });
    });
  }

  function bindPca3dInteraction() {
    const canvas = document.getElementById("pca3dCanvas");
    const tooltip = document.getElementById("pca3dTooltip");
    if (!canvas || pca3dState.bound) return;
    pca3dState.bound = true;

    const startDrag = (clientX, clientY) => {
      pca3dState.dragging = true;
      pca3dState.lastX = clientX;
      pca3dState.lastY = clientY;
      if (tooltip) tooltip.classList.add("is-hidden");
    };

    const moveDrag = (clientX, clientY) => {
      if (!pca3dState.dragging) return;
      const dx = clientX - pca3dState.lastX;
      const dy = clientY - pca3dState.lastY;
      pca3dState.lastX = clientX;
      pca3dState.lastY = clientY;
      pca3dState.yaw += dx * 0.008;
      pca3dState.pitch = Math.max(-1.45, Math.min(1.45, pca3dState.pitch + dy * 0.008));
      drawPca3D();
    };

    const endDrag = () => {
      pca3dState.dragging = false;
    };

    canvas.addEventListener("mousedown", (e) => startDrag(e.clientX, e.clientY));
    window.addEventListener("mousemove", (e) => {
      if (pca3dState.dragging) {
        moveDrag(e.clientX, e.clientY);
      }
    });
    window.addEventListener("mouseup", endDrag);

    canvas.addEventListener(
      "touchstart",
      (e) => {
        if (e.touches.length === 1) startDrag(e.touches[0].clientX, e.touches[0].clientY);
      },
      { passive: true }
    );
    canvas.addEventListener(
      "touchmove",
      (e) => {
        if (e.touches.length === 1 && pca3dState.dragging) {
          e.preventDefault();
          moveDrag(e.touches[0].clientX, e.touches[0].clientY);
        }
      },
      { passive: false }
    );
    canvas.addEventListener("touchend", endDrag);

    canvas.addEventListener(
      "wheel",
      (e) => {
        e.preventDefault();
        const factor = e.deltaY < 0 ? 1.08 : 0.92;
        pca3dState.zoom = Math.max(0.55, Math.min(2.5, pca3dState.zoom * factor));
        drawPca3D();
      },
      { passive: false }
    );

    canvas.addEventListener("dblclick", () => {
      pca3dState.yaw = -0.62;
      pca3dState.pitch = 0.42;
      pca3dState.zoom = 1.0;
      drawPca3D();
    });

    canvas.addEventListener("mousemove", (e) => {
      if (pca3dState.dragging || !tooltip) return;
      const rect = canvas.getBoundingClientRect();
      const mx = e.clientX - rect.left;
      const my = e.clientY - rect.top;
      let hit = null;
      let bestDistSq = 64; // 8px radius
      for (let i = pca3dState.projected.length - 1; i >= 0; i--) {
        const p = pca3dState.projected[i];
        const dx = p.sx - mx;
        const dy = p.sy - my;
        const d2 = dx * dx + dy * dy;
        if (d2 <= bestDistSq) {
          bestDistSq = d2;
          hit = p;
        }
      }
      if (!hit) {
        tooltip.classList.add("is-hidden");
        return;
      }
      tooltip.innerHTML = hit.isQuery
        ? `<strong>Query (${ns.escapeHtml(hit.label)})</strong><br>PC1: ${hit.rawX.toFixed(3)} · PC2: ${hit.rawY.toFixed(3)} · PC3: ${hit.rawZ.toFixed(3)}`
        : `<strong>${ns.escapeHtml(hit.leaf_id)}</strong> (${ns.escapeHtml(hit.group)})<br>PC1: ${hit.rawX.toFixed(3)} · PC2: ${hit.rawY.toFixed(3)} · PC3: ${hit.rawZ.toFixed(3)}`;
      tooltip.classList.remove("is-hidden");
      const tx = Math.min(mx + 12, Math.max(8, rect.width - tooltip.offsetWidth - 8));
      const ty = Math.max(8, my - tooltip.offsetHeight - 10);
      tooltip.style.left = `${tx}px`;
      tooltip.style.top = `${ty}px`;
    });

    canvas.addEventListener("mouseleave", () => {
      if (tooltip) tooltip.classList.add("is-hidden");
    });

    window.addEventListener("resize", () => {
      if (pcaMode === "3d" && cachedPayload) drawPca3D();
    });
  }

  function drawPca3D() {
    if (!cachedPayload) return;
    const canvas = document.getElementById("pca3dCanvas");
    if (!canvas) return;
    const stage = canvas.parentElement;
    const w = stage.clientWidth || 520;
    const h = stage.clientHeight || 320;
    const dpr = window.devicePixelRatio || 1;
    canvas.width = Math.round(w * dpr);
    canvas.height = Math.round(h * dpr);

    const ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);

    const { pca_points } = cachedPayload;
    const gridColor = ns.token("--border");
    const textColor = ns.token("--muted-foreground");
    const fgColor = ns.token("--foreground");
    const errColor = ns.token("--status-error");

    // Tính biên chuẩn hóa để cả 3 trục nằm gọn trong [-1, 1]
    let maxExtent = 0.01;
    const groupSet = new Set();
    for (const pt of pca_points) {
      groupSet.add(`${pt.species_code} · ${pt.name_en}`);
      maxExtent = Math.max(
        maxExtent,
        Math.abs(pt.pca_x || 0),
        Math.abs(pt.pca_y || 0),
        Math.abs(pt.pca_z || 0)
      );
    }
    if (lastQueryPoint) {
      maxExtent = Math.max(
        maxExtent,
        Math.abs(lastQueryPoint[0] || 0),
        Math.abs(lastQueryPoint[1] || 0),
        Math.abs(lastQueryPoint[2] || 0)
      );
    }

    const groupKeys = Array.from(groupSet).sort();
    const colorMap = {};
    groupKeys.forEach((k, idx) => {
      colorMap[k] = ns.token(SPECIES_COLOR_TOKENS[idx % SPECIES_COLOR_TOKENS.length]);
    });

    const cx = w * 0.5;
    const cy = h * 0.5;
    const scale = Math.min(w, h) * 0.34 * pca3dState.zoom;

    // 1. Vẽ khung lập phương [-1, 1]^3 mờ
    const corners = [
      [-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1],
      [-1, -1, 1],  [1, -1, 1],  [1, 1, 1],  [-1, 1, 1],
    ].map(([x, y, z]) => project3D(x, y, z, cx, cy, scale));
    const edges = [
      [0, 1], [1, 2], [2, 3], [3, 0],
      [4, 5], [5, 6], [6, 7], [7, 4],
      [0, 4], [1, 5], [2, 6], [3, 7],
    ];
    ctx.save();
    ctx.strokeStyle = gridColor;
    ctx.globalAlpha = 0.45;
    ctx.lineWidth = 1;
    ctx.beginPath();
    for (const [a, b] of edges) {
      ctx.moveTo(corners[a].sx, corners[a].sy);
      ctx.lineTo(corners[b].sx, corners[b].sy);
    }
    ctx.stroke();

    // 2. Vẽ 3 trục PC1, PC2, PC3 qua tâm (0,0,0)
    const origin = project3D(0, 0, 0, cx, cy, scale);
    const axes = [
      { tip: project3D(1.12, 0, 0, cx, cy, scale), label: "PC1" },
      { tip: project3D(0, 1.12, 0, cx, cy, scale), label: "PC2" },
      { tip: project3D(0, 0, 1.12, cx, cy, scale), label: "PC3" },
    ];
    ctx.globalAlpha = 0.85;
    ctx.strokeStyle = textColor;
    ctx.fillStyle = textColor;
    ctx.font = getComputedStyle(stage).font;
    for (const ax of axes) {
      ctx.beginPath();
      ctx.moveTo(origin.sx, origin.sy);
      ctx.lineTo(ax.tip.sx, ax.tip.sy);
      ctx.stroke();
      ctx.fillText(ax.label, ax.tip.sx + 4, ax.tip.sy + 4);
    }
    ctx.restore();

    // 3. Chiếu và sắp xếp chiều sâu (painter's algorithm)
    const projected = [];
    for (const pt of pca_points) {
      const group = `${pt.species_code} · ${pt.name_en}`;
      if (pca3dState.hiddenGroups.has(group)) continue;
      const nx = (pt.pca_x || 0) / maxExtent;
      const ny = (pt.pca_y || 0) / maxExtent;
      const nz = (pt.pca_z || 0) / maxExtent;
      const p = project3D(nx, ny, nz, cx, cy, scale);
      projected.push({
        sx: p.sx,
        sy: p.sy,
        depth: p.depth,
        persp: p.persp,
        color: colorMap[group],
        group,
        leaf_id: pt.leaf_id,
        rawX: pt.pca_x || 0,
        rawY: pt.pca_y || 0,
        rawZ: pt.pca_z || 0,
        isQuery: false,
      });
    }

    if (lastQueryPoint) {
      const qx = (lastQueryPoint[0] || 0) / maxExtent;
      const qy = (lastQueryPoint[1] || 0) / maxExtent;
      const qz = (lastQueryPoint[2] || 0) / maxExtent;
      const qp = project3D(qx, qy, qz, cx, cy, scale);
      projected.push({
        sx: qp.sx,
        sy: qp.sy,
        depth: qp.depth + 0.05,
        persp: qp.persp,
        color: fgColor,
        label: lastQueryLabel,
        rawX: lastQueryPoint[0] || 0,
        rawY: lastQueryPoint[1] || 0,
        rawZ: lastQueryPoint[2] || 0,
        isQuery: true,
      });
    }

    projected.sort((a, b) => a.depth - b.depth);
    pca3dState.projected = projected;

    // 4. Vẽ điểm từ xa tới gần
    for (const p of projected) {
      if (p.isQuery) {
        const r = Math.max(6, 7.5 * p.persp);
        ctx.save();
        ctx.beginPath();
        ctx.arc(p.sx, p.sy, r, 0, Math.PI * 2);
        ctx.fillStyle = fgColor;
        ctx.fill();
        ctx.lineWidth = 2.5;
        ctx.strokeStyle = errColor;
        ctx.stroke();
        ctx.restore();
      } else {
        const r = Math.max(2.0, Math.min(4.6, 2.7 * p.persp));
        ctx.beginPath();
        ctx.arc(p.sx, p.sy, r, 0, Math.PI * 2);
        ctx.fillStyle = p.color;
        ctx.globalAlpha = Math.max(0.38, Math.min(0.95, 0.55 + p.depth * 0.35));
        ctx.fill();
      }
    }
    ctx.globalAlpha = 1.0;
  }

  function renderPcaView() {
    if (!cachedPayload) return;
    const { evaluation, pca_points } = cachedPayload;
    const wrap2d = document.getElementById("pca2dWrap");
    const wrap3d = document.getElementById("pca3dWrap");
    updatePcaHeader(evaluation);

    if (pcaMode === "3d") {
      if (wrap2d) wrap2d.classList.add("is-hidden");
      if (wrap3d) wrap3d.classList.remove("is-hidden");
      ns.destroyChart("pcaScatter");
      const groupKeys = Array.from(
        new Set(pca_points.map((pt) => `${pt.species_code} · ${pt.name_en}`))
      ).sort();
      bindPca3dInteraction();
      build3dLegend(groupKeys);
      drawPca3D();
      return;
    }

    if (wrap3d) wrap3d.classList.add("is-hidden");
    if (wrap2d) wrap2d.classList.remove("is-hidden");
    if (typeof Chart === "undefined") return;

    const gridColor = ns.token("--border");
    const textColor = ns.token("--muted-foreground");
    const fgColor = ns.token("--foreground");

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
  }

  function renderCharts() {
    if (!cachedPayload || typeof Chart === "undefined") return;
    const { evaluation } = cachedPayload;
    const gridColor = ns.token("--border");
    const textColor = ns.token("--muted-foreground");

    // 1. PCA 2D / 3D Scatter
    bindPcaModeSelector();
    renderPcaView();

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
      populateSpeciesFilter(cachedPayload.evaluation || {}, cachedPayload.stats);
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
