/* static/js/wiki-image-inspector.js — Zoom Lightbox & Click-to-Compute Pixel Inspector (HOG/GLCM/LBP) */
(function (ns) {
  const ZOOM_LEVELS = [1, 2, 4, 8];
  const BASE_PX = 360;
  const LBP_MEANINGS = {
    0: "Đốm sáng cô lập (8 láng giềng đều tối hơn tâm)",
    1: "Đầu mút / đỉnh nhọn sáng (1 bit 1)",
    2: "Đầu mút / góc lồi nhẹ (2 bit 1)",
    3: "Cạnh / đường gân mảnh (3 bit 1 liền nhau)",
    4: "Cạnh thẳng rõ nét / viền gân chính (4 bit 1 liền nhau)",
    5: "Cạnh / rìa gân (5 bit 1 liền nhau)",
    6: "Góc lõm / khe tối nhẹ (6 bit 1)",
    7: "Khe lõm / rãnh gân sâu (7 bit 1)",
    8: "Vùng phẳng đều hoặc điểm tối cục bộ (8 bit 1)",
    9: "Mẫu không đồng nhất (>2 lần chuyển bit — vùng nhám / lông tơ)",
  };

  const HOG_BIN_LABELS = ["0–20°", "20–40°", "40–60°", "60–80°", "80–100°", "100–120°", "120–140°", "140–160°", "160–180°"];

  function buildHogHistHtml(hist9, col, row, activeBin, isHover) {
    const vals = Array.isArray(hist9) && hist9.length === 9 ? hist9 : [0, 0, 0, 0, 0, 0, 0, 0, 0];
    const maxV = Math.max(...vals, 1e-6);
    let peakIdx = 0;
    vals.forEach((v, i) => { if (v > vals[peakIdx]) peakIdx = i; });

    const bars = vals
      .map((v, i) => {
        const pct = Math.max(2, Math.round((v / maxV) * 84));
        const cls = i === activeBin ? " is-active" : (i === peakIdx && v > 0 ? " is-peak" : "");
        return `<div class="wii-hog-bar-col${cls}" title="Bin ${i} [${HOG_BIN_LABELS[i]}]: ${v}"><span class="wii-hog-bar-val">${v > 0 ? v.toFixed(1) : "0"}</span><div class="wii-hog-bar-fill" style="height:${pct}%"></div></div>`;
      })
      .join("");
    const labels = HOG_BIN_LABELS.map((lb, i) => `<div class="wii-hog-lbl">B${i}<br>${lb}</div>`).join("");
    const statusBadge = isHover
      ? `<span class="badge is-paused mono">Đang rê chuột · Cell (${col}, ${row})</span>`
      : `<span class="badge is-done mono">Cell đang chọn (${col}, ${row}) · Đỉnh Bin ${peakIdx} (${HOG_BIN_LABELS[peakIdx]})</span>`;

    return `
      <div class="card-header">
        <div class="card-title">Histogram 9 bin hướng gradient của Cell (${col}, ${row})</div>
        ${statusBadge}
      </div>
      <div class="wii-hog-bars">${bars}</div>
      <div class="wii-hog-labels">${labels}</div>`;
  }

  let ctx = null;
  let zoom = 1;
  let activeLayerIdx = 0;
  let dragState = null;

  function renderMath(el) {
    if (!el || typeof window.renderMathInElement !== "function") return;
    window.renderMathInElement(el, {
      delimiters: [
        { left: "\\(", right: "\\)", display: false },
        { left: "\\[", right: "\\]", display: true },
      ],
      throwOnError: false,
    });
  }

  function setZoom(nextZoom) {
    zoom = nextZoom;
    const wrap = document.getElementById("wiiCanvasWrap");
    if (wrap) {
      const size = Math.round(BASE_PX * zoom);
      wrap.style.width = `${size}px`;
      wrap.style.height = `${size}px`;
      wrap.classList.toggle("is-pixelated", zoom >= 2);
    }
    document.querySelectorAll("#wiiZoomGroup [data-wii-zoom]").forEach((btn) => {
      const active = Number(btn.dataset.wiiZoom) === zoom;
      btn.classList.toggle("btn-primary", active);
      btn.classList.toggle("btn-ghost", !active);
    });
    updateOverlayMarker();
  }

  function renderLayerButtons() {
    const group = document.getElementById("wiiLayerGroup");
    if (!group || !ctx) return;
    const layers = ctx.layers || [];
    if (layers.length <= 1) {
      group.innerHTML = "";
      return;
    }
    group.innerHTML =
      `<span class="eyebrow">Lớp ảnh</span>` +
      layers
        .map(
          (ly, idx) =>
            `<button type="button" class="btn btn-sm ${idx === activeLayerIdx ? "btn-primary" : "btn-ghost"}" data-wii-layer="${idx}">${ns.escapeHtml(ly.label)}</button>`
        )
        .join("");

    group.querySelectorAll("[data-wii-layer]").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeLayerIdx = Number(btn.dataset.wiiLayer);
        const img = document.getElementById("wiiImg");
        if (img && ctx.layers[activeLayerIdx]) img.src = ctx.layers[activeLayerIdx].src;
        renderLayerButtons();
      });
    });
  }

  function updateOverlayMarker() {
    const regionBox = document.getElementById("wiiRegionBox");
    const dot = document.getElementById("wiiCrosshairDot");
    const badge = document.getElementById("wiiCoordBadge");
    if (!ctx || ctx.mode === "view") {
      if (regionBox) regionBox.classList.add("hidden");
      if (dot) dot.classList.add("hidden");
      if (badge) badge.textContent = `Zoom ${zoom}×`;
      return;
    }

    const dim = ctx.imgDim || 256;
    const x = ctx.x;
    const y = ctx.y;
    if (badge) badge.textContent = `(${x}, ${y}) / ${dim}×${dim} · ${zoom}×`;

    if (dot) {
      dot.classList.remove("hidden");
      dot.style.left = `${((x + 0.5) / dim) * 100}%`;
      dot.style.top = `${((y + 0.5) / dim) * 100}%`;
    }

    if (regionBox) {
      regionBox.classList.remove("hidden");
      if (ctx.mode === "hog") {
        const cellX = Math.floor(x / 8) * 8;
        const cellY = Math.floor(y / 8) * 8;
        regionBox.style.left = `${(cellX / dim) * 100}%`;
        regionBox.style.top = `${(cellY / dim) * 100}%`;
        regionBox.style.width = `${(8 / dim) * 100}%`;
        regionBox.style.height = `${(8 / dim) * 100}%`;
      } else {
        const radius = ctx.mode === "glcm" ? 2 : 1;
        const span = radius * 2 + 1;
        regionBox.style.left = `${((x - radius) / dim) * 100}%`;
        regionBox.style.top = `${((y - radius) / dim) * 100}%`;
        regionBox.style.width = `${(span / dim) * 100}%`;
        regionBox.style.height = `${(span / dim) * 100}%`;
      }
    }
  }

  function renderPointResult(data) {
    const col = document.getElementById("wiiResultCol");
    if (!col || !ctx || ctx.mode === "view") return;

    const maskBadge = data.in_mask === false
      ? `<span class="badge is-paused">Ngoài vùng lá (nền đen)</span>`
      : `<span class="badge is-done">Trong phiến lá</span>`;

    if (ctx.mode === "lbp") {
      const bitLookup = { "0,0": 0, "0,1": 1, "0,2": 2, "1,2": 3, "2,2": 4, "2,1": 5, "2,0": 6, "1,0": 7 };
      const cells = data.patch3
        .flatMap((row, r) =>
          row.map((val, c) => {
            if (r === 1 && c === 1) {
              return `<div class="wfg-cell is-center"><span>${val}</span><span class="wfg-cell-sub">g<sub>c</sub></span></div>`;
            }
            const bIdx = bitLookup[`${r},${c}`];
            const bit = data.bits[bIdx];
            return `<div class="wfg-cell${bit === 1 ? " is-bit1" : ""}"><span>${val}</span><span class="wfg-cell-sub">b<sub>${bIdx}</sub>=${bit}</span></div>`;
          })
        )
        .join("");

      col.innerHTML = `
        <div class="card card-muted">
          <div class="card-header">
            <div class="card-title">LBP 3×3 tại pixel (${data.pixel_x}, ${data.pixel_y})</div>
            ${maskBadge}
          </div>
          <div class="wfg-matrix is-3x3">${cells}</div>
          <div class="wfg-calc-box is-done">
            <div class="wfg-calc-line">• Chuỗi 8-bit (kim đồng hồ): <span class="mono"><strong>${data.bit_string}</strong></span> (giá trị gốc = <span class="mono">${data.raw_8bit_val}</span>)</div>
            <div class="wfg-calc-line">• Số lần chuyển bit \\(0 \\leftrightarrow 1\\): <strong>${data.transitions} lần</strong> (\\(${data.is_uniform ? "\\le 2 \\Rightarrow\\text{ Uniform}" : "> 2 \\Rightarrow\\text{ Non-Uniform}"}\\))</div>
            <div class="wfg-calc-line">• Mã <code>riu2</code> gán vào <strong>Bin ${data.riu2_code}</strong>: ${ns.escapeHtml(LBP_MEANINGS[data.riu2_code] || "")}</div>
          </div>
        </div>`;
    } else if (ctx.mode === "glcm") {
      const cells = data.patch5_q
        .flatMap((row, r) =>
          row.map((val, c) => `<div class="wfg-cell${r === 2 && c === 2 ? " is-center" : ""}">${val}</div>`)
        )
        .join("");
      const pairBadges = (data.top_pairs || [])
        .map((pr) => `<span class="badge mono">(${pr.i}, ${pr.j}): ${pr.count} cặp · (i−j)²=${pr.diff_sq}</span>`)
        .join(" ");

      col.innerHTML = `
        <div class="card card-muted">
          <div class="card-header">
            <div class="card-title">Ô 5×5 mức xám (0..31) tại tâm (${data.patch_x}, ${data.patch_y})</div>
            ${maskBadge}
          </div>
          <div class="wfg-matrix is-5x5">${cells}</div>
          <div class="vis-caption">Top cặp ngang (\\(d=1, \\theta=0^\\circ\\)) ngay trong vùng 5×5 vừa chọn:</div>
          <div class="row-actions" style="flex-wrap:wrap;">${pairBadges}</div>
          <div class="wfg-calc-box is-done">
            <div class="wfg-calc-line">• Độ tương phản cục bộ trung bình trên 20 cặp ngang của ô 5×5: \\(\\text{Contrast}_{5\\times 5} = \\mathbf{${data.local_contrast}}\\).</div>
            <div class="vis-caption">Thử nhấp vào đường gân nổi rồi nhấp vào mảng lá phẳng để thấy sự chênh lệch \\((i-j)^2\\)!</div>
          </div>
        </div>`;
    } else if (ctx.mode === "hog") {
      col.innerHTML = `
        <div class="card card-muted">
          <div class="card-header">
            <div class="card-title">Gradient HOG tại (${data.pixel_x}, ${data.pixel_y}) · Cell (${data.cell_col}, ${data.cell_row})</div>
            ${maskBadge}
          </div>
          <div class="wii-hog-cross">
            <div class="wii-hog-empty"></div>
            <div class="wfg-cell"><span>${data.i_up}</span><span class="wfg-cell-sub">Trên</span></div>
            <div class="wii-hog-empty"></div>
            <div class="wfg-cell"><span>${data.i_left}</span><span class="wfg-cell-sub">Trái</span></div>
            <div class="wfg-cell is-center"><span>${data.i_center}</span><span class="wfg-cell-sub">Tâm</span></div>
            <div class="wfg-cell"><span>${data.i_right}</span><span class="wfg-cell-sub">Phải</span></div>
            <div class="wii-hog-empty"></div>
            <div class="wfg-cell"><span>${data.i_down}</span><span class="wfg-cell-sub">Dưới</span></div>
            <div class="wii-hog-empty"></div>
          </div>
          <div class="wfg-calc-box is-done">
            <div class="wfg-calc-line">• \\(G_x = ${data.i_right} - ${data.i_left} = \\mathbf{${data.gx}}, \\quad G_y = ${data.i_down} - ${data.i_up} = \\mathbf{${data.gy}}\\)</div>
            <div class="wfg-calc-line">• \\(M = \\sqrt{(${data.gx})^2 + (${data.gy})^2} = \\mathbf{${data.magnitude}}\\)</div>
            <div class="wfg-calc-line">• \\(\\theta = \\mathbf{${data.theta_deg}^\\circ} \\implies\\) cộng <span class="mono">${data.magnitude}</span> vào <strong>Bin ${data.bin_idx}</strong> (<span class="mono">${ns.escapeHtml(data.bin_range)}</span>)</div>
          </div>
          ${data.cell_hist_9 ? `<div class="wfg-hog-hist-card">${buildHogHistHtml(data.cell_hist_9, data.cell_col, data.cell_row, data.bin_idx, false)}</div>` : ""}
        </div>`;
    }
    renderMath(col);
  }

  async function inspectAt(px, py) {
    if (!ctx || ctx.mode === "view") return;
    const dim = ctx.imgDim || 256;
    const margin = ctx.mode === "glcm" ? 2 : 1;
    const cx = Math.max(margin, Math.min(dim - 1 - margin, px));
    const cy = Math.max(margin, Math.min(dim - 1 - margin, py));
    ctx.x = cx;
    ctx.y = cy;
    updateOverlayMarker();

    try {
      const qs = new URLSearchParams({ leaf_id: ctx.leafId, mode: ctx.mode, x: String(cx), y: String(cy) });
      const data = await fetch(`/api/wiki/inspect-point?${qs.toString()}`).then((r) => r.json());
      if (data.error) return;
      renderPointResult(data);
      if (typeof ctx.onPointUpdated === "function") ctx.onPointUpdated(data);
    } catch (_err) {
      /* ignore transient fetch abort */
    }
  }

  function bindStageInteractions() {
    const stage = document.getElementById("wiiStage");
    const wrap = document.getElementById("wiiCanvasWrap");
    if (!stage || !wrap) return;

    document.querySelectorAll("#wiiZoomGroup [data-wii-zoom]").forEach((btn) => {
      btn.addEventListener("click", () => setZoom(Number(btn.dataset.wiiZoom)));
    });

    stage.addEventListener(
      "wheel",
      (e) => {
        e.preventDefault();
        const curIdx = ZOOM_LEVELS.indexOf(zoom);
        const nextIdx = e.deltaY < 0 ? Math.min(ZOOM_LEVELS.length - 1, curIdx + 1) : Math.max(0, curIdx - 1);
        if (nextIdx !== curIdx) setZoom(ZOOM_LEVELS[nextIdx]);
      },
      { passive: false }
    );

    wrap.addEventListener("mousedown", (e) => {
      if (e.button !== 0) return;
      dragState = {
        startX: e.clientX,
        startY: e.clientY,
        scrollLeft: stage.scrollLeft,
        scrollTop: stage.scrollTop,
        moved: false,
      };
    });

    window.addEventListener("mousemove", (e) => {
      if (!dragState) return;
      const dx = e.clientX - dragState.startX;
      const dy = e.clientY - dragState.startY;
      if (Math.hypot(dx, dy) >= 5) {
        dragState.moved = true;
        wrap.classList.add("is-dragging");
        stage.scrollLeft = dragState.scrollLeft - dx;
        stage.scrollTop = dragState.scrollTop - dy;
      }
    });

    window.addEventListener("mouseup", (e) => {
      if (!dragState) return;
      const wasDrag = dragState.moved;
      dragState = null;
      wrap.classList.remove("is-dragging");
      if (wasDrag || !ctx || ctx.mode === "view") return;

      const rect = wrap.getBoundingClientRect();
      if (e.clientX < rect.left || e.clientX > rect.right || e.clientY < rect.top || e.clientY > rect.bottom) return;
      const dim = ctx.imgDim || 256;
      const px = Math.floor(((e.clientX - rect.left) / rect.width) * dim);
      const py = Math.floor(((e.clientY - rect.top) / rect.height) * dim);
      inspectAt(px, py);
    });
  }

  let initialized = false;

  ns.wikiInspector = {
    open(options) {
      if (!initialized) {
        bindStageInteractions();
        initialized = true;
      }
      ctx = Object.assign({ mode: "view", imgDim: 256, x: 0, y: 0, layers: [] }, options || {});
      activeLayerIdx = ctx.initialLayer || 0;

      document.getElementById("wiiModalTitle").textContent = ctx.title || "Soi ảnh phóng to";
      document.getElementById("wiiModalSubtitle").textContent = ctx.subtitle || "";

      const img = document.getElementById("wiiImg");
      if (img && ctx.layers[activeLayerIdx]) img.src = ctx.layers[activeLayerIdx].src;

      const isPick = ctx.mode !== "view";
      const layout = document.getElementById("wiiLayout");
      const resCol = document.getElementById("wiiResultCol");
      const wrap = document.getElementById("wiiCanvasWrap");
      const hint = document.getElementById("wiiStageHint");
      const footerNote = document.getElementById("wiiFooterNote");

      if (layout) layout.classList.toggle("has-inspector", isPick);
      if (resCol) resCol.classList.toggle("hidden", !isPick);
      if (wrap) wrap.classList.toggle("is-pickable", isPick);
      if (hint) {
        hint.textContent = isPick
          ? "Nhấp chuột vào bất kỳ pixel nào trên ảnh để tính trực tiếp · Cuộn chuột để phóng to (tới 8×) · Kéo để di chuyển."
          : "Cuộn chuột hoặc chọn mức 1× / 2× / 4× / 8× để phóng to · Kéo ảnh khi đang phóng to.";
      }
      if (footerNote) {
        footerNote.textContent = isPick
          ? "Kết quả tại pixel vừa nhấp tự động cập nhật ra thẻ công thức bên ngoài."
          : "Chế độ phóng to soi chi tiết ảnh trực quan.";
      }

      renderLayerButtons();
      setZoom(isPick ? 2 : 1);
      if (isPick && ctx.initialData) renderPointResult(ctx.initialData);
      ns.openModal("wikiImageInspectorModal");
    },

    bindWikiImages(content, d, b64Src) {
      if (!content || !d) return;
      const leafId = d.leaf_a.leaf_id;

      function positionHogCellBoxes(col, row) {
        const leftPct = `${(col / 8) * 100}%`;
        const topPct = `${(row / 8) * 100}%`;
        ["wfgHogBox", "wfgHogRightBox"].forEach((id) => {
          const el = document.getElementById(id);
          if (!el) return;
          el.style.left = leftPct;
          el.style.top = topPct;
          el.style.width = "12.5%";
          el.style.height = "12.5%";
        });
      }

      function renderOutsideHogHist(col, row, activeBin, isHover) {
        const card = document.getElementById("wfgHogHistCard");
        const grid = d.hog && d.hog.cell_hists_8x8x9;
        if (!card || !grid || !grid[row] || !grid[row][col]) return;
        card.innerHTML = buildHogHistHtml(grid[row][col], col, row, activeBin, isHover);
      }

      function placeThumbMarker(mode, x, y) {
        const map = {
          hog: { box: "wfgHogBox", dot: "wfgHogDot", dim: 64 },
          glcm: { box: "wfgGlcmBox", dot: "wfgGlcmDot", dim: 256 },
          lbp: { box: "wfgLbpBox", dot: "wfgLbpDot", dim: 256 },
        }[mode];
        if (!map) return;
        const box = document.getElementById(map.box);
        const dot = document.getElementById(map.dot);
        if (dot) {
          dot.style.left = `${((x + 0.5) / map.dim) * 100}%`;
          dot.style.top = `${((y + 0.5) / map.dim) * 100}%`;
        }
        if (mode === "hog") {
          positionHogCellBoxes(Math.floor(x / 8), Math.floor(y / 8));
        } else if (box) {
          const radius = mode === "glcm" ? 2 : 1;
          const span = radius * 2 + 1;
          box.style.left = `${((x - radius) / map.dim) * 100}%`;
          box.style.top = `${((y - radius) / map.dim) * 100}%`;
          box.style.width = `${Math.max((span / map.dim) * 100, 3.2)}%`;
          box.style.height = `${Math.max((span / map.dim) * 100, 3.2)}%`;
        }
      }

      // Đặt vị trí đánh dấu ban đầu lên cả 3 ảnh ngoài thẻ + Histogram 9 bin của Cell HOG đang chọn
      placeThumbMarker("hog", d.hog.pixel_x, d.hog.pixel_y);
      renderOutsideHogHist(d.hog.cell_col, d.hog.cell_row, d.hog.bin_idx, false);
      placeThumbMarker("glcm", d.glcm.patch_x, d.glcm.patch_y);
      placeThumbMarker("lbp", d.lbp.pixel_x, d.lbp.pixel_y);

      // Rê chuột qua ảnh trái HOẶC ảnh phải HOG -> đồng bộ ô vuông vàng 2 bên + cập nhật Histogram 9 bin tức thì
      ["wfgHogFrame", "wfgHogRightFrame"].forEach((frameId) => {
        const frame = document.getElementById(frameId);
        if (!frame) return;
        let lastKey = "";
        frame.addEventListener("mousemove", (e) => {
          const rect = frame.getBoundingClientRect();
          const col = Math.max(0, Math.min(7, Math.floor(((e.clientX - rect.left) / rect.width) * 8)));
          const row = Math.max(0, Math.min(7, Math.floor(((e.clientY - rect.top) / rect.height) * 8)));
          const key = `${col},${row}`;
          if (key === lastKey) return;
          lastKey = key;
          positionHogCellBoxes(col, row);
          renderOutsideHogHist(col, row, -1, true);
        });
        frame.addEventListener("mouseleave", () => {
          lastKey = "";
          positionHogCellBoxes(d.hog.cell_col, d.hog.cell_row);
          renderOutsideHogHist(d.hog.cell_col, d.hog.cell_row, d.hog.bin_idx, false);
        });
      });

      function syncHogCard(pt) {
        Object.assign(d.hog, pt);
        placeThumbMarker("hog", pt.pixel_x, pt.pixel_y);
        renderOutsideHogHist(pt.cell_col, pt.cell_row, pt.bin_idx, false);
        const cap = document.getElementById("wfgHogCap");
        if (cap) cap.textContent = `Ảnh 64×64 chia 8×8 cell · Điểm chọn: (${pt.pixel_x}, ${pt.pixel_y})`;
        const box = document.getElementById("wfgHogCalcBox");
        if (!box) return;
        box.innerHTML = `
          <div class="eyebrow">Tính tay đúng tại 1 pixel thật (x=${pt.pixel_x}, y=${pt.pixel_y}) · Cell (${pt.cell_col}, ${pt.cell_row}) trên ảnh 64×64</div>
          <div class="wfg-calc-line">Mức xám 4 láng giềng thực tế: Trái \\(I_{x-1}=${pt.i_left}\\), Phải \\(I_{x+1}=${pt.i_right}\\), Trên \\(I_{y-1}=${pt.i_up}\\), Dưới \\(I_{y+1}=${pt.i_down}\\) (tâm \\(I=${pt.i_center}\\)):</div>
          <div class="wfg-calc-line">• \\(G_x = ${pt.i_right} - ${pt.i_left} = \\mathbf{${pt.gx}}, \\qquad G_y = ${pt.i_down} - ${pt.i_up} = \\mathbf{${pt.gy}}\\)</div>
          <div class="wfg-calc-line">• \\(M = \\sqrt{(${pt.gx})^2 + (${pt.gy})^2} = \\mathbf{${pt.magnitude}}, \\qquad \\theta = \\mathbf{${pt.theta_deg}^\\circ} \\Rightarrow\\) cộng dồn độ lớn <span class="mono">${pt.magnitude}</span> vào <strong>Bin ${pt.bin_idx}</strong> (dải góc <span class="mono">${ns.escapeHtml(pt.bin_range)}</span>).</div>
          <div class="wfg-calc-line">• Gom \\(2\\times 2\\) cell thành 1 block (\\(4\\times 9 = 36\\) chiều), chuẩn hóa L2-Hys và trượt bước 1 cell trên lưới \\(8\\times 8 \\Rightarrow 7\\times 7 = 49\\) block \\(\\Rightarrow 49 \\times 36 = \\mathbf{${d.hog.dims}}\\) <strong>chiều</strong> (tổng năng lượng \\(\\sum h_i^2 = ${d.hog.energy}\\)).</div>`;
        renderMath(box);
      }

      function syncGlcmCard(pt) {
        Object.assign(d.glcm, pt);
        placeThumbMarker("glcm", pt.patch_x, pt.patch_y);
        const cap = document.getElementById("wfgGlcmCap");
        if (cap) cap.textContent = `Ảnh lá xám 32 mức (0..31) · Tâm ô 5×5: (${pt.patch_x}, ${pt.patch_y})`;
        const wrap = document.getElementById("wfgGlcmPatchWrap");
        if (!wrap) return;
        const cells = pt.patch5_q
          .flatMap((row, r) => row.map((v, c) => `<div class="wfg-cell${r === 2 && c === 2 ? " is-center" : ""}">${v}</div>`))
          .join("");
        const badges = (pt.top_pairs || [])
          .map((pr) => `<span class="badge mono">(${pr.i}, ${pr.j}): ${pr.count} cặp · (i−j)²=${pr.diff_sq}</span>`)
          .join(" ");
        wrap.innerHTML = `
          <div class="eyebrow">Ma trận 5×5 mức xám 0..31 trích thật tại tâm (x=${pt.patch_x}, y=${pt.patch_y})</div>
          <div class="wfg-matrix is-5x5">${cells}</div>
          <div class="vis-caption">Các cặp ngang (d=1, θ=0°) xuất hiện nhiều nhất ngay trong ô 5×5 trên:</div>
          <div class="row-actions" style="flex-wrap:wrap;">${badges}</div>`;
      }

      function syncLbpCard(pt) {
        Object.assign(d.lbp, pt);
        placeThumbMarker("lbp", pt.pixel_x, pt.pixel_y);
        const cap = document.getElementById("wfgLbpCap");
        if (cap) cap.textContent = `Bản đồ mã LBP · Pixel đang chọn: (${pt.pixel_x}, ${pt.pixel_y})`;
        const box = document.getElementById("wfgLbpCalcBox");
        if (!box) return;
        const bitLookup = { "0,0": 0, "0,1": 1, "0,2": 2, "1,2": 3, "2,2": 4, "2,1": 5, "2,0": 6, "1,0": 7 };
        const cells = pt.patch3
          .flatMap((row, r) =>
            row.map((v, c) => {
              if (r === 1 && c === 1) return `<div class="wfg-cell is-center"><span>${v}</span><span class="wfg-cell-sub">g<sub>c</sub></span></div>`;
              const bIdx = bitLookup[`${r},${c}`];
              const bit = pt.bits[bIdx];
              return `<div class="wfg-cell${bit === 1 ? " is-bit1" : ""}"><span>${v}</span><span class="wfg-cell-sub">b<sub>${bIdx}</sub>=${bit}</span></div>`;
            })
          )
          .join("");
        box.innerHTML = `
          <div class="eyebrow">Trích thật 1 ô 3×3 tại pixel (x=${pt.pixel_x}, y=${pt.pixel_y}) — ô xanh là \\(g_p \\ge g_c\\) (bit 1)</div>
          <div class="wfg-matrix is-3x3">${cells}</div>
          <div class="wfg-calc-line">• So sánh theo chiều kim đồng hồ từ trên-trái với tâm \\(g_c = ${pt.center_val}\\): chuỗi 8-bit = <span class="mono"><strong>${pt.bit_string}</strong></span> (giá trị nhị phân gốc = <span class="mono">${pt.raw_8bit_val}</span>).</div>
          <div class="wfg-calc-line">• Số lần chuyển bit \\(0 \\leftrightarrow 1\\) trên vòng tròn: <strong>${pt.transitions} lần</strong> (\\(${pt.is_uniform ? "\\le 2 \\Rightarrow" : "> 2 \\Rightarrow"}\\) <strong>${pt.is_uniform ? "Mẫu Đồng nhất — Uniform" : "Không đồng nhất"}</strong>).</div>
          <div class="wfg-calc-line">• Hàm <code>skimage(..., method="uniform")</code> dùng biến thể bất biến xoay <code>riu2</code> (10 mã <code>0..9</code>): gán vào <strong>Bin ${pt.riu2_code}</strong>. Trên toàn lá, 10 bin đầu chiếm <span class="mono">${(d.lbp.sum_active_10 * 100).toFixed(1)}%</span> (đỉnh tại Bin <strong>${d.lbp.peak_bin}</strong> = <span class="mono">${d.lbp.peak_prob}</span>), còn 49 bin đệm <code>10..58</code> bằng <span class="mono">${d.lbp.sum_rest_49}</span>.</div>`;
        renderMath(box);
      }

      content.querySelectorAll(".wfg-img-card").forEach((card) => {
        const img = card.querySelector("img");
        if (!img) return;
        card.classList.add("is-inspectable");
        const mode = card.dataset.wiiMode || "view";
        const capText = (card.querySelector(".wfg-img-cap") || {}).textContent || img.alt || "Ảnh minh họa";

        card.addEventListener("click", (e) => {
          e.stopPropagation();
          if (mode === "lbp") {
            ns.wikiInspector.open({
              mode: "lbp",
              title: `Chọn pixel tính LBP 3×3 — ${leafId}`,
              subtitle: "Nhấp chuột vào bất kỳ pixel nào trên lá để tính chuỗi 8-bit & mã riu2 (0..9) trực tiếp",
              leafId,
              imgDim: 256,
              x: d.lbp.pixel_x,
              y: d.lbp.pixel_y,
              layers: [
                { label: "Bản đồ LBP", src: b64Src(d.visuals_a.lbp_map) },
                { label: "Ảnh lá xám", src: b64Src(d.lbp.gray_leaf_b64) },
              ],
              initialData: d.lbp,
              onPointUpdated: syncLbpCard,
            });
          } else if (mode === "glcm") {
            ns.wikiInspector.open({
              mode: "glcm",
              title: `Chọn vùng 5×5 tính GLCM — ${leafId}`,
              subtitle: "Nhấp chuột vào bất kỳ vị trí nào trên phiến lá để trích ma trận 5×5 mức xám (0..31) & cặp (i, j)",
              leafId,
              imgDim: 256,
              x: d.glcm.patch_x,
              y: d.glcm.patch_y,
              layers: [
                { label: "Ảnh xám 32 mức", src: b64Src(d.glcm.gray_quant_b64) },
                { label: "Ảnh lá màu", src: b64Src(d.visuals_a.masked_crop) },
              ],
              initialData: d.glcm,
              onPointUpdated: syncGlcmCard,
            });
          } else if (mode === "hog") {
            ns.wikiInspector.open({
              mode: "hog",
              title: `Chọn pixel tính Gradient HOG (64×64) — ${leafId}`,
              subtitle: "Nhấp chuột vào bất kỳ pixel nào trên lưới 8×8 cell để tính Gx, Gy, độ lớn M, góc θ & Bin",
              leafId,
              imgDim: 64,
              x: d.hog.pixel_x,
              y: d.hog.pixel_y,
              layers: [{ label: "Lưới 64×64 (8×8 cell)", src: b64Src(d.hog.grid_clean_b64 || d.hog.grid_b64) }],
              initialData: d.hog,
              onPointUpdated: syncHogCard,
            });
          } else {
            ns.wikiInspector.open({
              mode: "view",
              title: img.alt || "Phóng to ảnh minh họa",
              subtitle: capText,
              layers: [{ label: "Ảnh gốc", src: img.src }],
            });
          }
        });
      });
    },
  };
})(window.CBLIR);
