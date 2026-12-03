/* static/js/wiki-formula-guide.js — Live Formula Walkthrough with real images, pixel matrices & charts */
(function (ns) {
  let state = {
    loaded: false,
    catalog: [],
    leafA: "",
    leafB: "",
    charts: {},
    collapsedIds: new Set(),
  };

  function b64Src(raw) {
    if (!raw) return "";
    return raw.startsWith("data:") ? raw : `data:image/png;base64,${raw}`;
  }

  function cssVar(name) {
    return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  }

  function destroyCharts() {
    Object.values(state.charts).forEach((ch) => {
      if (ch && typeof ch.destroy === "function") ch.destroy();
    });
    state.charts = {};
  }

  function renderMath(root) {
    if (!root || typeof window.renderMathInElement !== "function") return;
    window.renderMathInElement(root, {
      delimiters: [
        { left: "\\(", right: "\\)", display: false },
        { left: "\\[", right: "\\]", display: true },
      ],
      throwOnError: false,
    });
  }

  function populateSelects(catalog, leafAId, leafBId) {
    const selA = document.getElementById("wfgLeafASelect");
    const selB = document.getElementById("wfgLeafBSelect");
    if (!selA || !selB) return;

    const optsHtml = catalog
      .map(
        (item) =>
          `<option value="${ns.escapeHtml(item.leaf_id)}">${ns.escapeHtml(item.species_code)} — ${ns.escapeHtml(item.species_name_vi)} (${ns.escapeHtml(item.leaf_id)})</option>`
      )
      .join("");

    if (!selA.options.length) selA.innerHTML = optsHtml;
    if (!selB.options.length) selB.innerHTML = optsHtml;

    selA.value = leafAId;
    selB.value = leafBId;
  }

  function renderPart1Html(d) {
    const o = d.preprocess_otsu;
    const la = d.leaf_a;
    const bgStr = `RGB(${o.bg_rgb.join(", ")})`;
    return `
      <div class="wfg-part-banner">
        <span class="wfg-part-title">PHẦN 1 · TIỀN XỬ LÝ &amp; PHÂN ĐOẠN TÁCH NỀN (TỪ LÁ ${ns.escapeHtml(la.leaf_id)})</span>
        <span class="badge mono">2 công thức</span>
      </div>

      <article class="card wfg-section" id="wfg-sec-norm">
        <div class="wfg-sec-head">
          <div>
            <div class="wfg-sec-title">1.1. Chuẩn hóa kích thước 256×256 bảo toàn tỷ lệ</div>
            <div class="card-subtitle">Tránh kéo giãn làm méo Aspect Ratio và Circularity của phiến lá</div>
          </div>
          <span class="badge mono">normalize_leaf_image()</span>
        </div>
        <div class="wfg-eq-box">
          \\[s = \\frac{256}{\\max(W, H)}, \\qquad W' = \\text{round}(W \\cdot s), \\qquad H' = \\text{round}(H \\cdot s)\\]
        </div>
        <div class="wfg-symbol-list">
          <div>• \\(W, H\\): chiều rộng, chiều cao ảnh gốc; \\(s\\): hệ số thu phóng đồng nhất cả 2 trục.</div>
          <div>• Phần viền còn thiếu trong khung \\(256\\times 256\\) được đệm bằng <strong>màu trung vị dọc 4 cạnh ảnh</strong> (tránh tạo cạnh giả).</div>
        </div>
        <div class="wfg-calc-box is-done">
          <div class="eyebrow">Ví dụ thực tế trên ${ns.escapeHtml(la.leaf_id)} (${ns.escapeHtml(la.species_name_vi)})</div>
          <div class="wfg-calc-line">
            Ảnh chuẩn trong CSDL có kích thước <span class="mono">${o.img_w} × ${o.img_h} px</span> (hệ số \\(s = 256 / ${Math.max(o.img_w, o.img_h)} = 1.00\\)); màu nền trung vị đo dọc 4 cạnh viền là <span class="mono">${bgStr}</span>.
          </div>
        </div>
      </article>

      <article class="card wfg-section" id="wfg-sec-otsu">
        <div class="wfg-sec-head">
          <div>
            <div class="wfg-sec-title">1.2. Phân ngưỡng tự động Otsu (Tách nền truyền thống)</div>
            <div class="card-subtitle">Tìm ngưỡng xám t* cực đại hóa phương sai giữa lớp lá (tối) và lớp nền (sáng)</div>
          </div>
          <span class="badge mono">t* = ${o.t_star}</span>
        </div>
        <div class="wfg-eq-box">
          \\[t^* = \\arg\\max_{t \\in [0,255]} \\;\\sigma_B^2(t) = \\omega_0(t)\\,\\omega_1(t)\\,\\big(\\mu_0(t) - \\mu_1(t)\\big)^2\\]
        </div>
        <div class="wfg-symbol-list">
          <div>• \\(\\omega_0(t), \\omega_1(t)\\): tỷ lệ pixel rơi vào lớp tối \\([0..t]\\) và lớp sáng \\([t+1..255]\\) (\\(\\omega_0 + \\omega_1 = 1\\)).</div>
          <div>• \\(\\mu_0(t), \\mu_1(t)\\): cường độ xám trung bình của từng lớp; phương sai giữa lớp \\(\\sigma_B^2(t)\\) đạt đỉnh khi 2 lớp tách rõ nhất.</div>
        </div>
        <div class="wfg-visual-grid">
          <div class="wfg-img-card"><img src="${b64Src(o.gray_b64)}" alt="Ảnh xám"><div class="wfg-img-cap">1. Ảnh xám sau GaussianBlur 5×5</div></div>
          <div class="wfg-img-card"><img src="${b64Src(o.otsu_b64)}" alt="Ngưỡng Otsu thô"><div class="wfg-img-cap">2. Ngưỡng Otsu đảo thô (\\(t^* = ${o.t_star}\\))</div></div>
          <div class="wfg-img-card"><img src="${b64Src(o.otsu_final_b64)}" alt="Otsu hoàn chỉnh"><div class="wfg-img-cap">3. Đầu ra <code>_segment_otsu</code> (AND Sat&gt;25 + Close 7×7 + Open 5×5 + Contour)</div></div>
          <div class="wfg-img-card"><img src="${b64Src(o.final_mask_b64)}" alt="Mask BiRefNet"><div class="wfg-img-cap">4. Mặt nạ <code>BiRefNet_lite</code> (mặc định lưu CSDL)</div></div>
        </div>
        <div class="wfg-chart-wrap"><canvas id="wfgChartOtsu"></canvas></div>
        <div class="wfg-calc-box is-done">
          <div class="eyebrow">Thế số thật trên ${ns.escapeHtml(la.leaf_id)} tại ngưỡng tối ưu \\(t^* = ${o.t_star}\\) (khớp 100% <code>_segment_otsu</code> trong <code>src/feature_extractor.py</code>)</div>
          <div class="wfg-calc-line">
            \\(\\omega_0 = ${o.w0}, \\;\\omega_1 = ${o.w1}, \\;\\mu_0 = ${o.mu0}, \\;\\mu_1 = ${o.mu1} \\implies \\sigma_B^2(${o.t_star}) = ${o.w0} \\times ${o.w1} \\times (${o.mu0} - ${o.mu1})^2 = \\mathbf{${o.sigma_b2}}\\)
          </div>
          <div class="wfg-calc-line">
            Sau khi tìm \\(t^* = ${o.t_star}\\), hàm <code>_segment_otsu</code> giao với kênh bão hòa \\(S &gt; 25\\) để khử bóng đổ xám, áp <code>MORPH_CLOSE</code> (elip 7×7) + <code>MORPH_OPEN</code> (elip 5×5) và giữ đường bao lớn nhất (Khung 3).
          </div>
        </div>
      </article>
    `;
  }

  function renderPart2Html(d) {
    const la = d.leaf_a;
    const c = d.color;
    const s = d.shape;
    const h = d.hog;
    const g = d.glcm;
    const l = d.lbp;
    const vis = d.visuals_a;

    const pxRows = (c.sample_pixels || [])
      .map(
        (p, i) => `
        <tr>
          <td class="mono">#${i + 1}</td>
          <td class="mono">(${p.x}, ${p.y})</td>
          <td class="mono">${p.r}, ${p.g}, ${p.b}</td>
          <td class="mono">${p.h}</td>
          <td class="mono">${p.s}</td>
          <td class="mono">${p.v}</td>
        </tr>`
      )
      .join("");

    const glcmCells = g.patch5_q
      .flatMap((row, r) =>
        row.map(
          (val, col) =>
            `<div class="wfg-cell${r === 2 && col === 2 ? " is-center" : ""}">${val}</div>`
        )
      )
      .join("");

    const glcmPairBadges = g.top_pairs
      .map(
        (pr) =>
          `<span class="badge mono">(${pr.i}, ${pr.j}): ${pr.count} cặp · (i−j)²=${pr.diff_sq}</span>`
      )
      .join(" ");

    // Render 3x3 LBP matrix with bit indicators around center
    const bitLookup = {
      "0,0": 0, "0,1": 1, "0,2": 2, "1,2": 3,
      "2,2": 4, "2,1": 5, "2,0": 6, "1,0": 7,
    };
    const lbpCells = l.patch3
      .flatMap((row, r) =>
        row.map((val, col) => {
          if (r === 1 && col === 1) {
            return `<div class="wfg-cell is-center"><span>${val}</span><span class="wfg-cell-sub">g<sub>c</sub></span></div>`;
          }
          const bIdx = bitLookup[`${r},${col}`];
          const bit = l.bits[bIdx];
          return `<div class="wfg-cell${bit === 1 ? " is-bit1" : ""}"><span>${val}</span><span class="wfg-cell-sub">b<sub>${bIdx}</sub>=${bit}</span></div>`;
        })
      )
      .join("");

    return `
      <div class="wfg-part-banner">
        <span class="wfg-part-title">PHẦN 2 · TRÍCH RÚT 7 ĐẶC TRƯNG NỘI DUNG (TRÊN LÁ ${ns.escapeHtml(la.leaf_id)})</span>
        <span class="badge mono">Color · Shape · Texture</span>
      </div>

      <!-- 2.1 HSV Color Moments -->
      <article class="card wfg-section" id="wfg-sec-hsv">
        <div class="wfg-sec-head">
          <div>
            <div class="wfg-sec-title">2.1. HSV Color Moments (6 chiều cốt lõi — Bộ 1)</div>
            <div class="card-subtitle">Tính trung bình (Mean) và độ lệch chuẩn (Std) riêng trên ${c.n_pixels.toLocaleString("vi-VN")} pixel bên trong phiến lá</div>
          </div>
          <span class="badge">\\(\\mathbf{f}_{\\text{Color}} \\in \\mathbb{R}^6\\)</span>
        </div>
        <div class="wfg-eq-box">
          \\[\\mu_c = \\frac{1}{N}\\sum_{i=1}^{N} p_{c,i}, \\qquad \\sigma_c = \\sqrt{\\frac{1}{N}\\sum_{i=1}^{N}(p_{c,i} - \\mu_c)^2}, \\qquad c \\in \\{H, S, V\\}\\]
        </div>
        <div class="wfg-visual-grid">
          <div class="wfg-img-card"><img src="${b64Src(vis.masked_crop)}" alt="Leaf Cutout"><div class="wfg-img-cap">Vùng lá sau tách nền (N = ${c.n_pixels.toLocaleString("vi-VN")} px)</div></div>
          <div class="wfg-img-card"><img src="${b64Src(c.h_channel_b64)}" alt="Kênh H"><div class="wfg-img-cap">Kênh H (Hue 0–179): μ=${c.moments.h_mean.toFixed(2)}</div></div>
          <div class="wfg-img-card"><img src="${b64Src(c.s_channel_b64)}" alt="Kênh S"><div class="wfg-img-cap">Kênh S (Saturation): μ=${c.moments.s_mean.toFixed(2)}</div></div>
          <div class="wfg-img-card"><img src="${b64Src(c.v_channel_b64)}" alt="Kênh V"><div class="wfg-img-cap">Kênh V (Value): μ=${c.moments.v_mean.toFixed(2)}</div></div>
        </div>
        <div class="table-scroll">
          <table class="data-table">
            <thead>
              <tr><th>Mẫu</th><th>Tọa độ (x, y)</th><th>RGB gốc</th><th>Hue (0–179)</th><th>Sat (0–255)</th><th>Val (0–255)</th></tr>
            </thead>
            <tbody>${pxRows}</tbody>
          </table>
        </div>
        <div class="wfg-calc-box is-done">
          <div class="eyebrow">Kết quả gom toàn bộ N = ${c.n_pixels.toLocaleString("vi-VN")} pixel vùng lá → Vector 6D</div>
          <div class="wfg-calc-line">
            \\(\\mathbf{f}_{\\text{Color}} = [\\mu_H, \\sigma_H, \\mu_S, \\sigma_S, \\mu_V, \\sigma_V] = [\\mathbf{${c.moments.h_mean.toFixed(2)}},\\; ${c.moments.h_std.toFixed(2)},\\; \\mathbf{${c.moments.s_mean.toFixed(2)}},\\; ${c.moments.s_std.toFixed(2)},\\; \\mathbf{${c.moments.v_mean.toFixed(2)}},\\; ${c.moments.v_std.toFixed(2)}]\\)
          </div>
        </div>
      </article>

      <!-- 2.2 Hue & RGB Histogram -->
      <article class="card wfg-section" id="wfg-sec-hist">
        <div class="wfg-sec-head">
          <div>
            <div class="wfg-sec-title">2.2. Hue Histogram (180D) &amp; RGB Histogram (96D)</div>
            <div class="card-subtitle">Đếm tần suất mức màu bên trong mặt nạ rồi chuẩn hóa L1 về phân bố xác suất (tổng = 1.0)</div>
          </div>
          <span class="badge mono">180 bins · 32×3 bins</span>
        </div>
        <div class="wfg-eq-box">
          \\[\\hat{h}(k) = \\frac{\\text{count}(k)}{\\sum_{j=0}^{B-1}\\text{count}(j)}, \\qquad \\sum_{k=0}^{B-1}\\hat{h}(k) = 1.0\\]
        </div>
        <div class="wfg-chart-wrap"><canvas id="wfgChartHue"></canvas></div>
        <div class="wfg-calc-box is-done">
          <div class="eyebrow">Cách ra con số đỉnh phân bố trên ${ns.escapeHtml(la.leaf_id)}</div>
          <div class="wfg-calc-line">
            • <strong>Hue 180D:</strong> Đỉnh phổ rơi vào <strong>Bin ${c.hue_peak_bin}</strong> (góc sắc độ \\(${c.hue_peak_deg}^\\circ\\)) với khoảng <span class="mono">${c.hue_peak_count.toLocaleString("vi-VN")}</span> pixel trên tổng <span class="mono">${c.n_pixels.toLocaleString("vi-VN")}</span> pixel lá:
            \\(\\hat{h}(${c.hue_peak_bin}) = \\dfrac{${c.hue_peak_count}}{${c.n_pixels}} \\approx \\mathbf{${c.hue_peak_prob}}\\).
          </div>
          <div class="wfg-calc-line">
            • <strong>RGB 96D (32 bins/kênh):</strong> Đỉnh kênh R tại bin <span class="mono">${c.rgb_peaks.r.bin}</span> (mức ${c.rgb_peaks.r.range}, xác suất <span class="mono">${c.rgb_peaks.r.prob}</span>) · kênh G tại bin <span class="mono">${c.rgb_peaks.g.bin}</span> (${c.rgb_peaks.g.range}, <span class="mono">${c.rgb_peaks.g.prob}</span>) · kênh B tại bin <span class="mono">${c.rgb_peaks.b.bin}</span> (${c.rgb_peaks.b.range}, <span class="mono">${c.rgb_peaks.b.prob}</span>).
          </div>
        </div>
      </article>

      <!-- 2.3 Shape Morphology 4D + Eccentricity -->
      <article class="card wfg-section" id="wfg-sec-shape">
        <div class="wfg-sec-head">
          <div>
            <div class="wfg-sec-title">2.3. Bộ 4 chỉ số Hình thái học (Shape 4D) &amp; Eccentricity</div>
            <div class="card-subtitle">Đo trực tiếp từ đường bao ngoài (Contour), bao lồi (Convex Hull), khung chữ nhật (BBox) và elip khớp</div>
          </div>
          <span class="badge">\\(\\mathbf{f}_{\\text{Shape}} \\in \\mathbb{R}^4\\)</span>
        </div>
        <div class="wfg-eq-box">
          \\[\\text{AR} = \\frac{W_b}{H_b}, \\quad \\text{Circ} = \\frac{4\\pi A}{P^2}, \\quad \\text{Sol} = \\frac{A}{A_{\\text{hull}}}, \\quad \\text{Ext} = \\frac{A}{W_b \\cdot H_b}, \\quad \\text{Ecc} = \\sqrt{1 - \\left(\\frac{b}{a}\\right)^2}\\]
        </div>
        <div class="wfg-visual-2col">
          <div class="wfg-img-card">
            <img src="${b64Src(vis.shape_overlay)}" alt="Shape Overlay">
            <div class="wfg-img-cap">Đường bao (xanh lá) · Bao lồi (cam) · BBox (xanh lam) · Elip (tím)</div>
          </div>
          <div class="wfg-calc-box is-done">
            <div class="eyebrow">Các đại lượng đo thô từ OpenCV trên ${ns.escapeHtml(la.leaf_id)}</div>
            <div class="wfg-kpi-row">
              <div class="wfg-kpi"><span class="eyebrow">Area (A)</span><span class="wfg-kpi-val">${s.area} px²</span></div>
              <div class="wfg-kpi"><span class="eyebrow">Perimeter (P)</span><span class="wfg-kpi-val">${s.perimeter} px</span></div>
              <div class="wfg-kpi"><span class="eyebrow">Hull Area</span><span class="wfg-kpi-val">${s.hull_area} px²</span></div>
              <div class="wfg-kpi"><span class="eyebrow">BBox (W×H)</span><span class="wfg-kpi-val">${s.bbox_w} × ${s.bbox_h}</span></div>
            </div>
            <div class="eyebrow">Thế số trực tiếp vào 5 công thức</div>
            <div class="wfg-calc-line">1. \\(\\text{Aspect Ratio} = \\dfrac{${s.bbox_w}}{${s.bbox_h}} = \\mathbf{${s.aspect_ratio}}\\)</div>
            <div class="wfg-calc-line">2. \\(\\text{Circularity} = \\dfrac{4\\pi \\times ${s.area}}{${s.perimeter}^2} = \\mathbf{${s.circularity}}\\)</div>
            <div class="wfg-calc-line">3. \\(\\text{Solidity} = \\dfrac{${s.area}}{${s.hull_area}} = \\mathbf{${s.solidity}}\\)</div>
            <div class="wfg-calc-line">4. \\(\\text{Extent} = \\dfrac{${s.area}}{${s.bbox_w} \\times ${s.bbox_h}} = \\dfrac{${s.area}}{${s.bbox_area}} = \\mathbf{${s.extent}}\\)</div>
            <div class="wfg-calc-line">5. \\(\\text{Eccentricity} = \\sqrt{1 - (${s.ellipse_minor} / ${s.ellipse_major})^2} = \\mathbf{${s.eccentricity}}\\) <em>(tham khảo)</em></div>
          </div>
        </div>
      </article>

      <!-- 2.4 HOG 1764D -->
      <article class="card wfg-section" id="wfg-sec-hog">
        <div class="wfg-sec-head">
          <div>
            <div class="wfg-sec-title">2.4. Histogram of Oriented Gradients (HOG — 1764 chiều)</div>
            <div class="card-subtitle">Tính độ lớn &amp; góc hướng cạnh trên lưới 8×8 cell của ảnh xám 64×64, trượt khối 2×2 chuẩn L2-Hys</div>
          </div>
          <span class="badge mono">7×7 × 2×2 × 9 = ${h.dims}D</span>
        </div>
        <div class="wfg-eq-box">
          \\[G_x = I(x+1,y) - I(x-1,y), \\quad G_y = I(x,y+1) - I(x,y-1), \\quad M = \\sqrt{G_x^2 + G_y^2}, \\quad \\theta = \\arctan\\!\\left(\\frac{G_y}{G_x}\\right) \\bmod 180^\\circ\\]
        </div>
        <div class="wfg-visual-grid">
          <div class="wfg-img-card" data-wii-mode="hog">
            <div class="wfg-img-frame" id="wfgHogFrame"><img src="${b64Src(h.grid_clean_b64 || h.grid_b64)}" alt="Lưới 8x8 HOG"><div class="wii-region-box" id="wfgHogBox"></div><div class="wii-crosshair-dot" id="wfgHogDot"></div></div>
            <div class="wfg-img-cap" id="wfgHogCap">Ảnh 64×64 chia 8×8 cell · Điểm chọn: (${h.pixel_x}, ${h.pixel_y})</div>
            <div class="wfg-img-badge">Rê chuột để soi từng Cell · Nhấp ảnh để phóng to chọn pixel</div>
          </div>
          <div class="wfg-img-card">
            <div class="wfg-img-frame" id="wfgHogRightFrame"><img src="${b64Src(h.hog_vis_8x8_b64 || vis.hog_overlay)}" alt="HOG 8x8 Visualization"><div class="wii-region-box" id="wfgHogRightBox"></div></div>
            <div class="wfg-img-cap" id="wfgHogRightCap">Bản đồ hướng gradient HOG lưới 8×8 (khớp 1-1 từng Cell bên trái)</div>
          </div>
        </div>
        <div class="card card-muted wfg-hog-hist-card" id="wfgHogHistCard"></div>
        <div class="wfg-calc-box is-done" id="wfgHogCalcBox">
          <div class="eyebrow">Tính tay đúng tại 1 pixel biên thật (x=${h.pixel_x}, y=${h.pixel_y}) trên ảnh 64×64</div>
          <div class="wfg-calc-line">
            Mức xám 4 láng giềng thực tế: Trái \\(I_{x-1}=${h.i_left}\\), Phải \\(I_{x+1}=${h.i_right}\\), Trên \\(I_{y-1}=${h.i_up}\\), Dưới \\(I_{y+1}=${h.i_down}\\) (tâm \\(I=${h.i_center}\\)):
          </div>
          <div class="wfg-calc-line">
            • \\(G_x = ${h.i_right} - ${h.i_left} = \\mathbf{${h.gx}}, \\qquad G_y = ${h.i_down} - ${h.i_up} = \\mathbf{${h.gy}}\\)
          </div>
          <div class="wfg-calc-line">
            • \\(M = \\sqrt{(${h.gx})^2 + (${h.gy})^2} = \\mathbf{${h.magnitude}}, \\qquad \\theta = \\mathbf{${h.theta_deg}^\\circ} \\Rightarrow\\) cộng dồn độ lớn <span class="mono">${h.magnitude}</span> vào <strong>Bin ${h.bin_idx}</strong> (dải góc <span class="mono">${h.bin_range}</span>).
          </div>
          <div class="wfg-calc-line">
            • Gom \\(2\\times 2\\) cell thành 1 block (\\(4\\times 9 = 36\\) chiều), chuẩn hóa L2-Hys và trượt bước 1 cell trên lưới \\(8\\times 8 \\Rightarrow 7\\times 7 = 49\\) block \\(\\Rightarrow 49 \\times 36 = \\mathbf{${h.dims}}\\) <strong>chiều</strong> (tổng năng lượng \\(\\sum h_i^2 = ${h.energy}\\)).
          </div>
        </div>
      </article>

      <!-- 2.5 GLCM 6D -->
      <article class="card wfg-section" id="wfg-sec-glcm">
        <div class="wfg-sec-head">
          <div>
            <div class="wfg-sec-title">2.5. Gray-Level Co-occurrence Matrix (GLCM — 6 chiều)</div>
            <div class="card-subtitle">Lượng tử hóa ảnh xám về 32 mức (0..31), đếm cặp lân cận ở d ∈ {1, 3} và 4 trục đối xứng (đủ 8 hướng)</div>
          </div>
          <span class="badge">\\(\\mathbf{f}_{\\text{GLCM}} \\in \\mathbb{R}^6\\)</span>
        </div>
        <div class="wfg-eq-box">
          \\[\\text{Contrast} = \\sum_{i,j}(i-j)^2 P(i,j), \\quad \\text{Hom} = \\sum_{i,j}\\frac{P(i,j)}{1+(i-j)^2}, \\quad \\text{ASM} = \\sum_{i,j}P(i,j)^2, \\quad \\text{Energy} = \\sqrt{\\text{ASM}}\\]
        </div>
        <div class="wfg-visual-grid">
          <div class="wfg-img-card" data-wii-mode="glcm">
            <div class="wfg-img-frame" id="wfgGlcmFrame"><img src="${b64Src(g.gray_quant_b64)}" alt="Ảnh xám 32 mức GLCM"><div class="wii-region-box" id="wfgGlcmBox"></div><div class="wii-crosshair-dot" id="wfgGlcmDot"></div></div>
            <div class="wfg-img-cap" id="wfgGlcmCap">Ảnh lá xám 32 mức (0..31) · Tâm ô 5×5: (${g.patch_x}, ${g.patch_y})</div>
            <div class="wfg-img-badge">Nhấp ảnh để phóng to &amp; chọn vùng 5×5</div>
          </div>
          <div class="wfg-img-card">
            <img src="${b64Src(vis.glcm_heatmap)}" alt="GLCM Heatmap">
            <div class="wfg-img-cap">Bản đồ nhiệt GLCM 32×32 P(i, j) (nhấp để phóng to)</div>
          </div>
        </div>
        <div class="wfg-calc-box is-done">
          <div id="wfgGlcmPatchWrap" class="wfg-matrix-wrap">
            <div class="eyebrow">Ma trận 5×5 mức xám 0..31 trích thật tại tâm lá (x=${g.patch_x}, y=${g.patch_y})</div>
            <div class="wfg-matrix is-5x5">${glcmCells}</div>
            <div class="vis-caption">Các cặp ngang (d=1, θ=0°) xuất hiện nhiều nhất ngay trong ô 5×5 trên:</div>
            <div class="row-actions" style="flex-wrap:wrap;">${glcmPairBadges}</div>
          </div>
          <div class="wfg-kpi-row" style="width:100%;">
            <div class="wfg-kpi"><span class="eyebrow">Contrast</span><span class="wfg-kpi-val">${g.props.glcm_contrast}</span></div>
            <div class="wfg-kpi"><span class="eyebrow">Dissimilarity</span><span class="wfg-kpi-val">${g.props.glcm_dissimilarity}</span></div>
            <div class="wfg-kpi"><span class="eyebrow">Homogeneity</span><span class="wfg-kpi-val">${g.props.glcm_homogeneity}</span></div>
            <div class="wfg-kpi"><span class="eyebrow">ASM</span><span class="wfg-kpi-val">${g.props.glcm_asm}</span></div>
            <div class="wfg-kpi"><span class="eyebrow">Energy (√ASM)</span><span class="wfg-kpi-val">${g.props.glcm_energy}</span></div>
            <div class="wfg-kpi"><span class="eyebrow">Correlation</span><span class="wfg-kpi-val">${g.props.glcm_correlation}</span></div>
          </div>
        </div>
      </article>

      <!-- 2.6 Uniform LBP -->
      <article class="card wfg-section" id="wfg-sec-lbp">
        <div class="wfg-sec-head">
          <div>
            <div class="wfg-sec-title">2.6. Uniform Local Binary Patterns (LBP — khung 59D, riu2 10 mã active)</div>
            <div class="card-subtitle">So sánh dấu mức xám 8 láng giềng với tâm \\(g_c\\) để bất biến hoàn toàn với tăng/giảm độ sáng đơn điệu</div>
          </div>
          <span class="badge mono">P=8, R=1 · method="uniform"</span>
        </div>
        <div class="wfg-eq-box">
          \\[\\text{LBP}_{8,1}(x_c, y_c) = \\sum_{p=0}^{7} s(g_p - g_c)\\cdot 2^p, \\qquad s(u) = \\begin{cases} 1, & u \\ge 0 \\\\ 0, & u < 0 \\end{cases}\\]
        </div>
        <div class="wfg-visual-2col">
          <div class="wfg-img-card" data-wii-mode="lbp">
            <div class="wfg-img-frame" id="wfgLbpFrame"><img src="${b64Src(vis.lbp_map)}" alt="LBP Map"><div class="wii-region-box" id="wfgLbpBox"></div><div class="wii-crosshair-dot" id="wfgLbpDot"></div></div>
            <div class="wfg-img-cap" id="wfgLbpCap">Bản đồ mã LBP · Pixel đang chọn: (${l.pixel_x}, ${l.pixel_y})</div>
            <div class="wfg-img-badge">Nhấp ảnh để phóng to &amp; chọn pixel tính 3×3</div>
          </div>
          <div class="wfg-calc-box is-done" id="wfgLbpCalcBox">
            <div class="eyebrow">Trích thật 1 ô 3×3 tại pixel (x=${l.pixel_x}, y=${l.pixel_y}) — ô xanh là \\(g_p \\ge g_c\\) (bit 1)</div>
            <div class="wfg-matrix is-3x3">${lbpCells}</div>
            <div class="wfg-calc-line">
              • So sánh theo chiều kim đồng hồ từ trên-trái với tâm \\(g_c = ${l.center_val}\\): chuỗi 8-bit = <span class="mono"><strong>${l.bit_string}</strong></span> (giá trị nhị phân gốc = <span class="mono">${l.raw_8bit_val}</span>).
            </div>
            <div class="wfg-calc-line">
              • Số lần chuyển bit \\(0 \\leftrightarrow 1\\) trên vòng tròn: <strong>${l.transitions} lần</strong> (\\(\\le 2 \\Rightarrow\\) <strong>${l.is_uniform ? "Mẫu Đồng nhất — Uniform" : "Không đồng nhất"}</strong>).
            </div>
            <div class="wfg-calc-line">
              • Hàm <code>skimage(..., method="uniform")</code> dùng biến thể bất biến xoay <code>riu2</code> (10 mã <code>0..9</code>): đếm số bit <code>1</code> \\(\\Rightarrow\\) gán vào <strong>Bin ${l.riu2_code}</strong>. Trên toàn lá, 10 bin đầu chiếm <span class="mono">${(l.sum_active_10 * 100).toFixed(1)}%</span> (đỉnh tại Bin <strong>${l.peak_bin}</strong> = <span class="mono">${l.peak_prob}</span>), còn 49 bin đệm <code>10..58</code> bằng <span class="mono">${l.sum_rest_49}</span>.
            </div>
          </div>
        </div>
        <div class="wfg-chart-wrap"><canvas id="wfgChartLbp"></canvas></div>
      </article>
    `;
  }

  function renderPart3Html(d) {
    const la = d.leaf_a;
    const n = d.normalization;

    const zRows = n.zscore_rows
      .map((r) => `<tr><td class="cell-primary">${ns.escapeHtml(r.label)}</td><td class="num mono">${r.raw}</td><td class="num mono">${r.mean}</td><td class="num mono">${r.std}</td><td class="mono">(${r.raw} − ${r.mean}) / ${r.std}</td><td class="num mono"><strong>${r.z >= 0 ? "+" : ""}${r.z}</strong></td></tr>`)
      .join("");
    const bRows = n.block_rows
      .map((b) => `<tr><td class="cell-primary">${ns.escapeHtml(b.label)}</td><td class="num mono">${b.dims} (${b.raw_dim_pct}%)</td><td class="num mono">${b.raw_norm}</td><td class="num mono">${b.weight_pct}% (w=${b.weight})</td><td class="num mono">√${b.weight} = ${b.sqrt_w}</td><td class="num mono"><strong>${b.post_norm}</strong></td><td class="num mono"><strong>${(b.contrib_sq * 100).toFixed(1)}%</strong></td></tr>`)
      .join("");

    return `
      <div class="wfg-part-banner">
        <span class="wfg-part-title">PHẦN 3 · CHUẨN HÓA Z-SCORE, CÂN BẰNG KHỐI BLOCK L2-NORM &amp; PCA</span>
        <span class="badge mono">1839D → ${n.pca.output_dims}D</span>
      </div>

      <!-- 3.1 Z-Score -->
      <article class="card wfg-section" id="wfg-sec-zscore">
        <div class="wfg-sec-head">
          <div>
            <div class="wfg-sec-title">3.1. Chuẩn hóa Z-Score (Đưa mọi đơn vị về cùng thang đo)</div>
            <div class="card-subtitle">Loại bỏ chênh lệch thang đo giữa Hue (0–180), GLCM Contrast (4–15) và Circularity (0–1)</div>
          </div>
          <span class="badge">\\(\\mu_{\\text{DB}}, \\sigma_{\\text{DB}}\\) từ 1.200 lá</span>
        </div>
        <div class="wfg-eq-box">
          \\[z_j = \\frac{x_j - \\mu_j}{\\sigma_j}\\]
        </div>
        <div class="table-scroll">
          <table class="data-table">
            <thead>
              <tr><th>Đặc trưng</th><th class="num">Giá trị thô x</th><th class="num">TB DB (μ)</th><th class="num">ĐLC DB (σ)</th><th>Phép thế số</th><th class="num">Z-Score</th></tr>
            </thead>
            <tbody>${zRows}</tbody>
          </table>
        </div>
      </article>

      <!-- 3.2 Block L2-Norm -->
      <article class="card wfg-section" id="wfg-sec-blockl2">
        <div class="wfg-sec-head">
          <div>
            <div class="wfg-sec-title">3.2. Cân bằng trọng số khối (Block L2-Normalization)</div>
            <div class="card-subtitle">Ngăn khối HOG (1764 chiều = 95.9% số chiều) nuốt chửng Shape (4D) và GLCM (6D)</div>
          </div>
          <span class="badge">\\(\\sum w_k = 1.0\\)</span>
        </div>
        <div class="wfg-eq-box">
          \\[\\hat{\\mathbf{f}}_k = \\frac{\\mathbf{z}_k}{\\|\\mathbf{z}_k\\|_2 + \\varepsilon}, \\qquad \\mathbf{f}_{\\text{weighted}} = \\Big[\\sqrt{w_1}\\,\\hat{\\mathbf{f}}_1,\\;\\dots,\\;\\sqrt{w_5}\\,\\hat{\\mathbf{f}}_5\\Big] \\implies \\|\\sqrt{w_k}\\,\\hat{\\mathbf{f}}_k\\|_2^2 = w_k\\]
        </div>
        <div class="table-scroll">
          <table class="data-table">
            <thead>
              <tr><th>Khối đặc trưng</th><th class="num">Số chiều thô</th><th class="num">\\(\\|\\mathbf{z}_k\\|_2\\) trước</th><th class="num">Trọng số \\(w_k\\)</th><th class="num">Hệ số \\(\\sqrt{w_k}\\)</th><th class="num">Chuẩn sau</th><th class="num">Đóng góp \\(\\|\\cdot\\|_2^2\\)</th></tr>
            </thead>
            <tbody>${bRows}</tbody>
          </table>
        </div>
        <div class="wfg-calc-box is-done">
          <div class="eyebrow">Kiểm chứng trên ${ns.escapeHtml(la.leaf_id)}</div>
          <div class="wfg-calc-line">
            Trước cân bằng, riêng khối HOG có chuẩn \\(\\|\\mathbf{z}_{\\text{HOG}}\\|_2 = ${n.block_rows.find((b) => b.key === "hog").raw_norm}\\) lớn gấp nhiều lần Shape (\\(${n.block_rows.find((b) => b.key === "shape").raw_norm}\\)). Sau khi chia \\(\\|\\mathbf{z}_k\\|_2\\) và nhân \\(\\sqrt{w_k}\\), tổng bình phương đóng góp bằng đúng <strong>20% + 15% + 10% + 25% + 30% = 100.0%</strong>!
          </div>
        </div>
      </article>

      <!-- 3.3 PCA -->
      <article class="card wfg-section" id="wfg-sec-pca">
        <div class="wfg-sec-head">
          <div>
            <div class="wfg-sec-title">3.3. Giảm chiều PCA (Bộ 2C — Giữ ≥95% phương sai)</div>
            <div class="card-subtitle">Chiếu vector cân bằng khối 1839D xuống không gian trực giao gọn nhẹ ${n.pca.output_dims}D</div>
          </div>
          <span class="badge mono">Giảm ${n.pca.reduction_pct}% chiều</span>
        </div>
        <div class="wfg-eq-box">
          \\[\\mathbf{y} = (\\mathbf{f}_{\\text{weighted}} - \\boldsymbol{\\mu}_{\\text{PCA}})\\,\\mathbf{W}_{${n.pca.output_dims}}^{\\top} \\in \\mathbb{R}^{${n.pca.output_dims}}\\]
        </div>
        <div class="wfg-calc-box is-done">
          <div class="eyebrow">Tọa độ chiếu thực tế của ${ns.escapeHtml(la.leaf_id)}</div>
          <div class="wfg-calc-line">
            • Nén từ <strong>${n.pca.input_dims}D → ${n.pca.output_dims}D</strong> (giữ <strong>${n.pca.retained_var_pct}%</strong> tổng phương sai toàn CSDL 1.200 ảnh).
          </div>
          <div class="wfg-calc-line">
            • 5 thành phần chính đầu tiên (Bộ 2C): <span class="mono">[${n.pca.first_5_pca95.join(", ")}]</span>
          </div>
          <div class="wfg-calc-line">
            • Tọa độ hiển thị bản đồ PCA 3D: <span class="mono">(PC1=${n.pca.pc_coords[0]}, PC2=${n.pca.pc_coords[1]}, PC3=${n.pca.pc_coords[2]})</span>
          </div>
        </div>
      </article>
    `;
  }

  function renderPart4Html(d) {
    const la = d.leaf_a;
    const lb = d.leaf_b;
    const m = d.metrics_ab;

    const rowBin = (b, col) =>
      `<tr><td class="mono">Bin ${b.bin} (${b.deg}°)</td><td class="num mono">${b.p}</td><td class="num mono">${b.q}</td><td class="num mono"><strong>${col}</strong></td></tr>`;
    const cosPreviewRows = m.cosine.preview
      .map((r) => `<tr><td class="mono">${r.dim}</td><td class="num mono">${r.u}</td><td class="num mono">${r.v}</td><td class="num mono">${r.prod}</td></tr>`).join("");
    const l2Rows = m.euclidean.blocks
      .map((b) => `<tr><td class="cell-primary">${ns.escapeHtml(b.label)}</td><td class="num mono">${b.weight}</td><td class="num mono">${b.raw_sq}</td><td class="num mono"><strong>${b.weighted_sq}</strong></td></tr>`).join("");
    const l1Rows = m.manhattan.blocks
      .map((b) => `<tr><td class="cell-primary">${ns.escapeHtml(b.label)}</td><td class="num mono">${b.dims}</td><td class="num mono">${b.weight}</td><td class="num mono">${b.norm_l1}</td><td class="num mono"><strong>${b.weighted_l1}</strong></td></tr>`).join("");
    const chiRows = m.chi_square.top_bins.map((b) => rowBin(b, b.term)).join("");
    const intRows = m.intersection.top_bins.map((b) => rowBin(b, b.min_pq)).join("");
    const bhaRows = m.bhattacharyya.top_bins.map((b) => rowBin(b, b.sqrt_pq)).join("");

    const pairBadge = m.same_species
      ? `<span class="badge is-done">CÙNG LOÀI (${ns.escapeHtml(la.species_code)})</span>`
      : `<span class="badge is-paused">KHÁC LOÀI (${ns.escapeHtml(la.species_code)} vs ${ns.escapeHtml(lb.species_code)})</span>`;

    return `
      <div class="wfg-part-banner">
        <span class="wfg-part-title">PHẦN 4 · 6 ĐỘ ĐO KHOẢNG CÁCH &amp; QUY ĐỔI TƯƠNG ĐỒNG (LÁ A vs LÁ B)</span>
        ${pairBadge}
      </div>

      <div class="wfg-pair-banner">
        <div class="wfg-pair-side">
          <img class="wfg-thumb" src="${ns.escapeHtml(la.image_url)}" alt="${ns.escapeHtml(la.leaf_id)}">
          <div>
            <div class="cell-primary mono">Lá A: ${ns.escapeHtml(la.leaf_id)}</div>
            <div class="card-subtitle">${ns.escapeHtml(la.species_name_vi)} (${ns.escapeHtml(la.species_code)})</div>
          </div>
        </div>
        <div class="badge mono">VS</div>
        <div class="wfg-pair-side">
          <img class="wfg-thumb" src="${ns.escapeHtml(lb.image_url)}" alt="${ns.escapeHtml(lb.leaf_id)}">
          <div>
            <div class="cell-primary mono">Lá B: ${ns.escapeHtml(lb.leaf_id)}</div>
            <div class="card-subtitle">${ns.escapeHtml(lb.species_name_vi)} (${ns.escapeHtml(lb.species_code)})</div>
          </div>
        </div>
      </div>

      <!-- 4.1 Cosine -->
      <article class="card wfg-section" id="wfg-sec-m-cosine">
        <div class="wfg-sec-head">
          <div>
            <div class="wfg-sec-title">4.1. Độ tương đồng Cosine (Bộ 2C — PCA ${m.cosine.dims}D)</div>
            <div class="card-subtitle">Đo góc giữa 2 vector u (Lá A) và v (Lá B) — Cấu hình đạt mAP@5 = 82.76%</div>
          </div>
          <span class="badge mono">Sim = ${m.cosine.sim_pct}%</span>
        </div>
        <div class="wfg-eq-box">
          \\[\\cos\\theta = \\frac{\\mathbf{u}\\cdot\\mathbf{v}}{\\|\\mathbf{u}\\|_2\\,\\|\\mathbf{v}\\|_2}, \\qquad d_{\\text{cos}} = 1 - \\cos\\theta, \\qquad \\text{Sim}(\\%) = \\text{clip}(\\cos\\theta \\times 100,\\; 0,\\; 100)\\]
        </div>
        <div class="table-scroll">
          <table class="data-table">
            <thead><tr><th>Chiều mẫu (trong ${m.cosine.dims}D)</th><th class="num">\\(u_i\\) (Lá A)</th><th class="num">\\(v_i\\) (Lá B)</th><th class="num">Tích \\(u_i \\cdot v_i\\)</th></tr></thead>
            <tbody>${cosPreviewRows}</tbody>
          </table>
        </div>
        <div class="wfg-calc-box is-done">
          <div class="eyebrow">Thế số toàn bộ ${m.cosine.dims} chiều giữa ${ns.escapeHtml(la.leaf_id)} và ${ns.escapeHtml(lb.leaf_id)}</div>
          <div class="wfg-calc-line">
            \\(\\mathbf{u}\\cdot\\mathbf{v} = ${m.cosine.dot}, \\quad \\|\\mathbf{u}\\|_2 = ${m.cosine.norm_u}, \\quad \\|\\mathbf{v}\\|_2 = ${m.cosine.norm_v}\\)
          </div>
          <div class="wfg-calc-line">
            \\(\\Rightarrow \\cos\\theta = \\dfrac{${m.cosine.dot}}{${m.cosine.norm_u} \\times ${m.cosine.norm_v}} = \\mathbf{${m.cosine.cos_theta}} \\implies d_{\\text{cos}} = \\mathbf{${m.cosine.distance}}, \\quad \\text{Sim} = \\mathbf{${m.cosine.sim_pct}\\%}\\)
          </div>
        </div>
      </article>

      <!-- 4.2 Euclidean L2 -->
      <article class="card wfg-section" id="wfg-sec-m-l2">
        <div class="wfg-sec-head">
          <div>
            <div class="wfg-sec-title">4.2. Khoảng cách Euclidean (L2 — Cân bằng 5 khối)</div>
            <div class="card-subtitle">Tổng bình phương khoảng cách từng khối có trọng số \\(w_k\\) rồi lấy căn bậc hai</div>
          </div>
          <span class="badge mono">Sim = ${m.euclidean.sim_pct}%</span>
        </div>
        <div class="wfg-eq-box">
          \\[d_{L2} = \\sqrt{\\sum_{k=1}^{5} w_k\\,\\|\\hat{\\mathbf{u}}_k - \\hat{\\mathbf{v}}_k\\|_2^2}, \\qquad \\text{Sim}(\\%) = 100\\cdot e^{-d_{L2} / ${m.euclidean.tau}}\\]
        </div>
        <div class="table-scroll">
          <table class="data-table">
            <thead><tr><th>Khối đặc trưng</th><th class="num">Trọng số \\(w_k\\)</th><th class="num">\\(\\|\\hat{\\mathbf{u}}_k - \\hat{\\mathbf{v}}_k\\|_2^2\\)</th><th class="num">Đóng góp \\(w_k\\|\\cdot\\|_2^2\\)</th></tr></thead>
            <tbody>${l2Rows}</tbody>
          </table>
        </div>
        <div class="wfg-calc-box is-done">
          <div class="wfg-calc-line">
            \\(d_{L2} = \\sqrt{${m.euclidean.sum_sq}} = \\mathbf{${m.euclidean.distance}} \\implies \\text{Sim} = 100\\cdot e^{-${m.euclidean.distance}/${m.euclidean.tau}} = \\mathbf{${m.euclidean.sim_pct}\\%}\\)
          </div>
        </div>
      </article>

      <!-- 4.3 Manhattan L1 -->
      <article class="card wfg-section" id="wfg-sec-m-l1">
        <div class="wfg-sec-head">
          <div>
            <div class="wfg-sec-title">4.3. Khoảng cách Manhattan (L1 — Chuẩn hóa theo khối)</div>
            <div class="card-subtitle">Đo tổng trị tuyệt đối sai lệch từng khối chia \\(\\sqrt{d_k}\\) rồi nhân trọng số tuyến tính \\(w_k\\)</div>
          </div>
          <span class="badge mono">Sim = ${m.manhattan.sim_pct}%</span>
        </div>
        <div class="wfg-eq-box">
          \\[d_{L1} = \\sum_{k=1}^{5} w_k\\,\\frac{\\|\\hat{\\mathbf{u}}_k - \\hat{\\mathbf{v}}_k\\|_1}{\\sqrt{d_k}}, \\qquad \\text{Sim}(\\%) = 100\\cdot e^{-d_{L1} / ${m.manhattan.tau}}\\]
        </div>
        <div class="table-scroll">
          <table class="data-table">
            <thead><tr><th>Khối</th><th class="num">Số chiều \\(d_k\\)</th><th class="num">Trọng số \\(w_k\\)</th><th class="num">\\(\\|\\cdot\\|_1 / \\sqrt{d_k}\\)</th><th class="num">\\(w_k \\cdot d_k\\)</th></tr></thead>
            <tbody>${l1Rows}</tbody>
          </table>
        </div>
        <div class="wfg-calc-box is-done">
          <div class="wfg-calc-line">
            \\(d_{L1} = \\mathbf{${m.manhattan.distance}} \\implies \\text{Sim} = 100\\cdot e^{-${m.manhattan.distance}/${m.manhattan.tau}} = \\mathbf{${m.manhattan.sim_pct}\\%}\\)
          </div>
        </div>
      </article>

      <!-- Shared Hue Overlap Chart for Histogram Metrics -->
      <article class="card wfg-section">
        <div class="wfg-sec-head">
          <div>
            <div class="wfg-sec-title">Biểu đồ đối chiếu Hue Histogram (180D) giữa Lá A &amp; Lá B</div>
            <div class="card-subtitle">Dữ liệu chung cho 3 độ đo phân bố bên dưới (Chi-Square, Histogram Intersection, Bhattacharyya)</div>
          </div>
        </div>
        <div class="wfg-chart-wrap"><canvas id="wfgChartHueAB"></canvas></div>
      </article>

      <!-- 4.4 Chi-Square -->
      <article class="card wfg-section" id="wfg-sec-m-chi2">
        <div class="wfg-sec-head">
          <div>
            <div class="wfg-sec-title">4.4. Khoảng cách Chi-Square (χ² — trên Hue 180D)</div>
            <div class="card-subtitle">Chia bình phương sai lệch cho (p_i + q_i) giúp nhạy với cả các bin sắc tố nhỏ</div>
          </div>
          <span class="badge mono">Sim = ${m.chi_square.sim_pct}%</span>
        </div>
        <div class="wfg-eq-box">
          \\[d_{\\chi^2}(\\mathbf{p}, \\mathbf{q}) = \\frac{1}{2}\\sum_{b=0}^{179}\\frac{(p_b - q_b)^2}{p_b + q_b + \\varepsilon}, \\qquad \\text{Sim}(\\%) = 100\\cdot e^{-d_{\\chi^2} / ${m.chi_square.tau}}\\]
        </div>
        <div class="table-scroll">
          <table class="data-table">
            <thead><tr><th>Top 5 bin lệch lớn nhất</th><th class="num">\\(p_b\\) (Lá A)</th><th class="num">\\(q_b\\) (Lá B)</th><th class="num">\\(\\tfrac{1}{2}\\frac{(p_b-q_b)^2}{p_b+q_b}\\)</th></tr></thead>
            <tbody>${chiRows}</tbody>
          </table>
        </div>
        <div class="wfg-calc-box is-done">
          <div class="wfg-calc-line">
            Tổng trên toàn bộ 180 bins: \\(d_{\\chi^2} = \\mathbf{${m.chi_square.distance}} \\implies \\text{Sim} = 100\\cdot e^{-${m.chi_square.distance}/${m.chi_square.tau}} = \\mathbf{${m.chi_square.sim_pct}\\%}\\)
          </div>
        </div>
      </article>

      <!-- 4.5 Histogram Intersection -->
      <article class="card wfg-section" id="wfg-sec-m-inter">
        <div class="wfg-sec-head">
          <div>
            <div class="wfg-sec-title">4.5. Histogram Intersection (Giao diện tích 2 biểu đồ)</div>
            <div class="card-subtitle">Lấy phần diện tích trùng nhau \\(\\min(p_b, q_b)\\) tại từng bin trên biểu đồ chồng phổ phía trên</div>
          </div>
          <span class="badge mono">Sim = ${m.intersection.sim_pct}%</span>
        </div>
        <div class="wfg-eq-box">
          \\[S_{\\cap} = \\sum_{b=0}^{179}\\min(p_b, q_b), \\qquad d_{\\cap} = 1 - S_{\\cap}, \\qquad \\text{Sim}(\\%) = S_{\\cap} \\times 100\\]
        </div>
        <div class="table-scroll">
          <table class="data-table">
            <thead><tr><th>Top 5 bin giao nhau lớn nhất</th><th class="num">\\(p_b\\) (Lá A)</th><th class="num">\\(q_b\\) (Lá B)</th><th class="num">\\(\\min(p_b, q_b)\\)</th></tr></thead>
            <tbody>${intRows}</tbody>
          </table>
        </div>
        <div class="wfg-calc-box is-done">
          <div class="wfg-calc-line">
            Tổng phần giao 180 bins: \\(S_{\\cap} = \\mathbf{${m.intersection.overlap}} \\implies d_{\\cap} = \\mathbf{${m.intersection.distance}}, \\quad \\text{Sim} = \\mathbf{${m.intersection.sim_pct}\\%}\\)
          </div>
        </div>
      </article>

      <!-- 4.6 Bhattacharyya -->
      <article class="card wfg-section" id="wfg-sec-m-bha">
        <div class="wfg-sec-head">
          <div>
            <div class="wfg-sec-title">4.6. Khoảng cách Bhattacharyya</div>
            <div class="card-subtitle">Đo độ chồng lấn phân bố xác suất bằng tổng trung bình hình học \\(\\sqrt{p_b \\cdot q_b}\\)</div>
          </div>
          <span class="badge mono">Sim = ${m.bhattacharyya.sim_pct}%</span>
        </div>
        <div class="wfg-eq-box">
          \\[BC = \\sum_{b=0}^{179}\\sqrt{p_b\\,q_b}, \\qquad d_B = \\sqrt{1 - BC}, \\qquad \\text{Sim}(\\%) = BC \\times 100\\]
        </div>
        <div class="table-scroll">
          <table class="data-table">
            <thead><tr><th>Top 5 bin đóng góp BC lớn nhất</th><th class="num">\\(p_b\\) (Lá A)</th><th class="num">\\(q_b\\) (Lá B)</th><th class="num">\\(\\sqrt{p_b \\cdot q_b}\\)</th></tr></thead>
            <tbody>${bhaRows}</tbody>
          </table>
        </div>
        <div class="wfg-calc-box is-done">
          <div class="wfg-calc-line">
            \\(BC = \\mathbf{${m.bhattacharyya.bc}} \\implies d_B = \\sqrt{1 - ${m.bhattacharyya.bc}} = \\mathbf{${m.bhattacharyya.distance}}, \\quad \\text{Sim} = \\mathbf{${m.bhattacharyya.sim_pct}\\%}\\)
          </div>
        </div>
      </article>
    `;
  }

  function renderCharts(d) {
    if (typeof window.Chart !== "function") return;
    destroyCharts();

    const c1 = cssVar("--chart-1");
    const c2 = cssVar("--chart-2");
    const c3 = cssVar("--chart-3");
    const errCol = cssVar("--status-error");
    const gridCol = cssVar("--border");
    const textCol = cssVar("--muted-foreground");

    const baseOpts = {
      responsive: true,
      maintainAspectRatio: false,
      animation: false,
      plugins: { legend: { labels: { color: textCol, boxWidth: 12 } } },
      scales: {
        x: { ticks: { color: textCol, maxTicksLimit: 10 }, grid: { display: false } },
        y: { ticks: { color: textCol }, grid: { color: gridCol } },
      },
    };

    // 1. Otsu 64-bin gray histogram with t* highlighted in error color
    const otsuCtx = document.getElementById("wfgChartOtsu");
    if (otsuCtx) {
      const o = d.preprocess_otsu;
      const barColors = o.hist_64.map((_, i) => (i === o.t_star_bin64 ? errCol : i < o.t_star_bin64 ? c1 : c2));
      state.charts.otsu = new Chart(otsuCtx, {
        type: "bar",
        data: {
          labels: o.hist_64.map((_, i) => `${i * 4}`),
          datasets: [{ label: `Histogram mức xám (Cột đỏ: ngưỡng t* = ${o.t_star})`, data: o.hist_64, backgroundColor: barColors }],
        },
        options: baseOpts,
      });
    }

    // 2. Hue 180D Histogram of Leaf A
    const hueCtx = document.getElementById("wfgChartHue");
    if (hueCtx) {
      state.charts.hue = new Chart(hueCtx, {
        type: "line",
        data: {
          labels: d.hue_hist_180d.map((_, i) => `${i * 2}°`),
          datasets: [{
            label: `Hue Histogram 180D — ${d.leaf_a.leaf_id} (Đỉnh ${d.color.hue_peak_deg}°)`,
            data: d.hue_hist_180d,
            borderColor: c1,
            backgroundColor: c1,
            borderWidth: 1.5,
            pointRadius: 0,
            tension: 0.2,
          }],
        },
        options: baseOpts,
      });
    }

    // 3. LBP 10 active bins bar chart
    const lbpCtx = document.getElementById("wfgChartLbp");
    if (lbpCtx) {
      state.charts.lbp = new Chart(lbpCtx, {
        type: "bar",
        data: {
          labels: d.lbp.active_10_bins.map((_, i) => (i === 9 ? "Bin 9 (Non-Unif)" : `Bin ${i} (${i} bit 1)`)),
          datasets: [{ label: "Phân bố xác suất 10 mã riu2 (Bin 10..58 = 0)", data: d.lbp.active_10_bins, backgroundColor: c3 }],
        },
        options: baseOpts,
      });
    }

    // 4. Hue A vs Hue B overlay chart
    const abCtx = document.getElementById("wfgChartHueAB");
    if (abCtx) {
      state.charts.hueAB = new Chart(abCtx, {
        type: "line",
        data: {
          labels: d.metrics_ab.hue_a_180d.map((_, i) => `${i * 2}°`),
          datasets: [
            { label: `Lá A: ${d.leaf_a.leaf_id} (${d.leaf_a.species_code})`, data: d.metrics_ab.hue_a_180d, borderColor: c1, borderWidth: 1.8, pointRadius: 0 },
            { label: `Lá B: ${d.leaf_b.leaf_id} (${d.leaf_b.species_code})`, data: d.metrics_ab.hue_b_180d, borderColor: c2, borderWidth: 1.8, pointRadius: 0 },
          ],
        },
        options: baseOpts,
      });
    }
  }

  async function fetchAndRender(leafAId, leafBId) {
    const content = document.getElementById("wfgContent");
    if (!content) return;

    const params = new URLSearchParams();
    if (leafAId) params.set("leaf_a", leafAId);
    if (leafBId) params.set("leaf_b", leafBId);

    ns.setLoading(true, "Đang tính ví dụ công thức từ ảnh lá thật...");
    try {
      const resp = await fetch(`/api/wiki/formula-demo?${params.toString()}`).then((r) => r.json());
      if (resp.error) {
        content.innerHTML = `<div class="status-banner is-error"><div class="status-banner-desc">${ns.escapeHtml(resp.error)}</div></div>`;
        return;
      }

      state.catalog = resp.catalog || [];
      state.leafA = resp.leaf_a.leaf_id;
      state.leafB = resp.leaf_b.leaf_id;
      populateSelects(state.catalog, state.leafA, state.leafB);

      const thumbA = document.getElementById("wfgThumbA");
      const thumbB = document.getElementById("wfgThumbB");
      if (thumbA) thumbA.src = resp.leaf_a.image_url;
      if (thumbB) thumbB.src = resp.leaf_b.image_url;

      content.innerHTML =
        renderPart1Html(resp) +
        renderPart2Html(resp) +
        renderPart3Html(resp) +
        renderPart4Html(resp);

      decorateCollapsibleSections(content);
      renderMath(content);
      renderCharts(resp);
      setupScrollSpy(content);
      if (ns.wikiInspector) ns.wikiInspector.bindWikiImages(content, resp, b64Src);
    } catch (err) {
      content.innerHTML = `<div class="status-banner is-error"><div class="status-banner-desc">Lỗi tải ví dụ công thức: ${ns.escapeHtml(String(err))}</div></div>`;
    } finally {
      ns.setLoading(false);
    }
  }

  const CHEVRON_SVG = `<svg class="wfg-chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>`;

  function setSectionCollapsed(sec, collapsed) {
    if (!sec) return;
    sec.classList.toggle("is-collapsed", collapsed);
    const head = sec.querySelector(".wfg-sec-head");
    if (head) head.setAttribute("aria-expanded", collapsed ? "false" : "true");
    if (sec.id) {
      if (collapsed) state.collapsedIds.add(sec.id);
      else state.collapsedIds.delete(sec.id);
    }
  }

  function decorateCollapsibleSections(content) {
    content.querySelectorAll("article.wfg-section").forEach((sec) => {
      const head = sec.querySelector(".wfg-sec-head");
      if (!head) return;

      const body = document.createElement("div");
      body.className = "wfg-sec-body";
      while (head.nextSibling) body.appendChild(head.nextSibling);
      sec.appendChild(body);

      const rightWrap = document.createElement("div");
      rightWrap.className = "wfg-head-right";
      const badge = head.querySelector(":scope > .badge");
      if (badge) rightWrap.appendChild(badge);

      const chev = document.createElement("span");
      chev.className = "wfg-chevron-wrap";
      chev.setAttribute("aria-hidden", "true");
      chev.innerHTML = CHEVRON_SVG;
      rightWrap.appendChild(chev);
      head.appendChild(rightWrap);

      head.setAttribute("role", "button");
      head.setAttribute("tabindex", "0");
      head.setAttribute("aria-expanded", "true");
      head.addEventListener("click", (e) => {
        e.stopPropagation();
        setSectionCollapsed(sec, !sec.classList.contains("is-collapsed"));
      });
      head.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          setSectionCollapsed(sec, !sec.classList.contains("is-collapsed"));
        }
      });
      // Khi thẻ đang thu gọn, bấm vào cả vùng đệm ngoài cũng mở rộng lại
      sec.addEventListener("click", () => {
        if (sec.classList.contains("is-collapsed")) setSectionCollapsed(sec, false);
      });

      if (sec.id && state.collapsedIds.has(sec.id)) {
        setSectionCollapsed(sec, true);
      }
    });
  }

  let tocObserver = null;

  function setupScrollSpy(content) {
    if (tocObserver) tocObserver.disconnect();
    if (typeof window.IntersectionObserver !== "function") return;
    const scrollRoot = document.querySelector(".workspace-body") || null;
    tocObserver = new IntersectionObserver(
      (entries) => {
        const visible = entries.filter((e) => e.isIntersecting).sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
        if (!visible.length) return;
        const id = visible[0].target.id;
        if (!id) return;
        document.querySelectorAll(".wfg-toc-link").forEach((a) => {
          a.classList.toggle("active", a.dataset.wfgTarget === id);
        });
      },
      { root: scrollRoot, rootMargin: "-10% 0px -65% 0px", threshold: 0.05 }
    );
    content.querySelectorAll(".wfg-section[id]").forEach((sec) => tocObserver.observe(sec));
  }

  function bindEvents() {
    const selA = document.getElementById("wfgLeafASelect");
    const selB = document.getElementById("wfgLeafBSelect");
    if (selA) {
      selA.addEventListener("change", () => fetchAndRender(selA.value, selB ? selB.value : ""));
    }
    if (selB) {
      selB.addEventListener("change", () => fetchAndRender(selA ? selA.value : "", selB.value));
    }

    const sameBtn = document.getElementById("wfgSameSpeciesBtn");
    if (sameBtn) {
      sameBtn.addEventListener("click", () => {
        const curA = state.catalog.find((x) => x.leaf_id === state.leafA);
        if (!curA) return;
        const pair = state.catalog.find((x) => x.species_code === curA.species_code && x.leaf_id !== curA.leaf_id);
        if (pair) fetchAndRender(curA.leaf_id, pair.leaf_id);
      });
    }

    const diffBtn = document.getElementById("wfgDiffSpeciesBtn");
    if (diffBtn) {
      diffBtn.addEventListener("click", () => {
        const curA = state.catalog.find((x) => x.leaf_id === state.leafA);
        if (!curA) return;
        const others = state.catalog.filter((x) => x.species_code !== curA.species_code && x.leaf_id !== state.leafB);
        if (others.length) {
          const pick = others[Math.floor(Math.random() * others.length)];
          fetchAndRender(curA.leaf_id, pick.leaf_id);
        }
      });
    }

    const collapseAllBtn = document.getElementById("wfgCollapseAllBtn");
    if (collapseAllBtn) {
      collapseAllBtn.addEventListener("click", () => {
        document.querySelectorAll("#wfgContent article.wfg-section").forEach((sec) => setSectionCollapsed(sec, true));
      });
    }

    const expandAllBtn = document.getElementById("wfgExpandAllBtn");
    if (expandAllBtn) {
      expandAllBtn.addEventListener("click", () => {
        document.querySelectorAll("#wfgContent article.wfg-section").forEach((sec) => setSectionCollapsed(sec, false));
      });
    }

    document.querySelectorAll(".wfg-toc-link").forEach((link) => {
      link.addEventListener("click", (e) => {
        e.preventDefault();
        const targetId = link.dataset.wfgTarget;
        const el = document.getElementById(targetId);
        document.querySelectorAll(".wfg-toc-link").forEach((a) => a.classList.remove("active"));
        link.classList.add("active");
        if (el) {
          if (el.classList.contains("is-collapsed")) setSectionCollapsed(el, false);
          el.scrollIntoView({ behavior: "smooth", block: "start" });
        }
      });
    });
  }

  ns.wikiFormulaGuide = {
    init() {
      bindEvents();
    },
    ensureLoaded() {
      if (!state.loaded) {
        state.loaded = true;
        fetchAndRender("", "");
      }
    },
  };
})(window.CBLIR);
