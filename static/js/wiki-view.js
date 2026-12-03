/* static/js/wiki-view.js — Botanical Species & Feature Wiki with step-by-step detail modals */
(function (ns) {
  let cachedSpecies = [];
  let mathRendered = false;

  function renderMathIn(el) {
    if (!el || typeof window.renderMathInElement !== "function") return;
    window.renderMathInElement(el, {
      delimiters: [
        { left: "\\(", right: "\\)", display: false },
        { left: "\\[", right: "\\]", display: true },
      ],
      throwOnError: false,
    });
  }

  function renderWikiMath() {
    if (mathRendered) return;
    const wikiRoot = document.getElementById("view-wiki");
    if (wikiRoot && typeof window.renderMathInElement === "function") {
      renderMathIn(wikiRoot);
      mathRendered = true;
    }
  }

  async function loadWiki() {
    ns.setLoading(true, "Đang tải dữ liệu Wiki...");
    try {
      const resp = await fetch("/api/wiki").then((r) => r.json());
      cachedSpecies = resp.species || [];
      renderSpeciesGrid(cachedSpecies);
    } finally {
      ns.setLoading(false);
    }
  }

  function renderSpeciesGrid(speciesList) {
    const grid = document.getElementById("wikiSpeciesGrid");
    if (!grid) return;

    grid.innerHTML = speciesList
      .map(
        (sp) => `
      <article class="wiki-species-card">
        <div class="wiki-media-pair">
          <img src="${ns.escapeHtml(sp.image_url)}" alt="${ns.escapeHtml(sp.name_vi)}" loading="lazy">
          ${sp.mask_url ? `<img src="${ns.escapeHtml(sp.mask_url)}" alt="Mask ${ns.escapeHtml(sp.code)}" loading="lazy">` : ""}
          <button type="button" class="btn btn-sm btn-primary" style="grid-column: 1 / -1;" data-wiki-species="${ns.escapeHtml(sp.code)}">
            Xem chi tiết
          </button>
          <button type="button" class="btn btn-sm" style="grid-column: 1 / -1;" data-wiki-filter="${ns.escapeHtml(sp.code)}">
            Xem ${sp.count} lá trong CSDL
          </button>
        </div>

        <div class="wiki-species-body">
          <div class="card-header">
            <div>
              <div class="card-title">${ns.escapeHtml(sp.name_vi)} (${ns.escapeHtml(sp.name_en)})</div>
              <div class="result-sci">${ns.escapeHtml(sp.scientific_name)} · Họ ${ns.escapeHtml(sp.family)}</div>
            </div>
            <span class="badge mono">${ns.escapeHtml(sp.code)}</span>
          </div>

          <div class="vis-caption"><strong>Phiến lá:</strong> ${ns.escapeHtml(sp.leaf_shape)}</div>
          <div class="vis-caption"><strong>Mép lá:</strong> ${ns.escapeHtml(sp.margin_type)}</div>
          <div class="vis-caption"><strong>Hệ gân:</strong> ${ns.escapeHtml(sp.venation_type)}</div>
          <div class="vis-caption"><strong>Nhận diện:</strong> ${ns.escapeHtml(sp.highlight)}</div>

          <div class="wiki-species-stats">
            <div class="wiki-stat-cell">
              <span class="eyebrow">Circ</span>
              <span class="mono">${Number(sp.avg_circularity || 0).toFixed(3)}</span>
            </div>
            <div class="wiki-stat-cell">
              <span class="eyebrow">Solidity</span>
              <span class="mono">${Number(sp.avg_solidity || 0).toFixed(3)}</span>
            </div>
            <div class="wiki-stat-cell">
              <span class="eyebrow">AR</span>
              <span class="mono">${Number(sp.avg_aspect_ratio || 0).toFixed(3)}</span>
            </div>
            <div class="wiki-stat-cell">
              <span class="eyebrow">Hue</span>
              <span class="mono">${Number(sp.avg_hue || 0).toFixed(1)}</span>
            </div>
          </div>
        </div>
      </article>`
      )
      .join("");

    grid.querySelectorAll("[data-wiki-species]").forEach((btn) => {
      btn.addEventListener("click", () => openSpeciesDetail(btn.dataset.wikiSpecies));
    });

    grid.querySelectorAll("[data-wiki-filter]").forEach((btn) => {
      btn.addEventListener("click", () => jumpToSpeciesDb(btn.dataset.wikiFilter));
    });
  }

  function jumpToSpeciesDb(code) {
    ns.closeModal("wikiDetailModal");
    ns.switchView("database");
    if (ns.databaseView && ns.databaseView.filterBySpecies) {
      ns.databaseView.filterBySpecies(code);
    }
  }

  function openSpeciesDetail(code) {
    const sp = cachedSpecies.find((s) => s.code === code);
    const info = ns.wikiData && ns.wikiData.species ? ns.wikiData.species[code] : null;
    if (!sp || !info) return;

    document.getElementById("wikiDetailTitle").textContent =
      `${sp.name_vi} (${sp.name_en}) · ${sp.code}`;
    document.getElementById("wikiDetailSubtitle").textContent =
      `${sp.scientific_name} · Họ ${sp.family} · ${info.leafType}`;

    const samplesHtml = (sp.samples || [])
      .map(
        (s) => `
        <div class="vis-frame">
          <div class="wiki-media-pair">
            <img src="${ns.escapeHtml(s.image_url)}" alt="${ns.escapeHtml(s.leaf_id)}">
            ${s.mask_url ? `<img src="${ns.escapeHtml(s.mask_url)}" alt="Mask ${ns.escapeHtml(s.leaf_id)}">` : ""}
          </div>
          <div class="vis-caption mono">${ns.escapeHtml(s.leaf_id)}</div>
        </div>`
      )
      .join("");

    const stepsHtml = info.steps
      .map(
        (st, i) => `
        <div class="wiki-step-item">
          <div class="wiki-step-num">${i + 1}</div>
          <div>
            <div class="card-title">${ns.escapeHtml(st.title)}</div>
            <div class="vis-caption">${ns.escapeHtml(st.text)}</div>
          </div>
        </div>`
      )
      .join("");

    document.getElementById("wikiDetailBody").innerHTML = `
      <div class="vis-caption">${ns.escapeHtml(info.overview)}</div>

      <div class="wiki-sample-strip">${samplesHtml}</div>

      <div class="card card-muted">
        <div class="card-title">4 bước nhận diện trực quan &amp; đối chiếu chỉ số</div>
        <div class="wiki-steps">${stepsHtml}</div>
      </div>

      <div class="wiki-example-box">
        <strong>Dễ nhầm lẫn &amp; cách phân biệt:</strong> ${ns.escapeHtml(info.confusedWith)}
      </div>

      <div class="wiki-species-stats">
        <div class="wiki-stat-cell"><span class="eyebrow">TB Circularity</span><span class="mono">${Number(sp.avg_circularity || 0).toFixed(4)}</span></div>
        <div class="wiki-stat-cell"><span class="eyebrow">TB Solidity</span><span class="mono">${Number(sp.avg_solidity || 0).toFixed(4)}</span></div>
        <div class="wiki-stat-cell"><span class="eyebrow">TB Aspect Ratio</span><span class="mono">${Number(sp.avg_aspect_ratio || 0).toFixed(4)}</span></div>
        <div class="wiki-stat-cell"><span class="eyebrow">TB Hue / Contrast</span><span class="mono">${Number(sp.avg_hue || 0).toFixed(1)} / ${Number(sp.avg_contrast || 0).toFixed(2)}</span></div>
      </div>
    `;

    const footerAction = document.getElementById("wikiDetailFooterAction");
    footerAction.innerHTML = `
      <button type="button" class="btn btn-primary" id="wikiModalFilterBtn">Xem ${sp.count} lá trong CSDL</button>
    `;
    document.getElementById("wikiModalFilterBtn").addEventListener("click", () => jumpToSpeciesDb(code));

    ns.openModal("wikiDetailModal");
  }

  function openFormulaDetail(key) {
    const info = ns.wikiData && ns.wikiData.formulas ? ns.wikiData.formulas[key] : null;
    if (!info) return;

    document.getElementById("wikiDetailTitle").textContent = info.title;
    document.getElementById("wikiDetailSubtitle").textContent = info.subtitle;

    const symbolsHtml = (info.symbols || [])
      .map((s) => `<div class="vis-caption">• ${s}</div>`)
      .join("");

    const stepsHtml = (info.steps || [])
      .map(
        (st, i) => `
        <div class="wiki-step-item">
          <div class="wiki-step-num">${i + 1}</div>
          <div>
            <div class="card-title">${ns.escapeHtml(st.title)}</div>
            <div class="vis-caption">${ns.escapeHtml(st.text)}</div>
          </div>
        </div>`
      )
      .join("");

    const body = document.getElementById("wikiDetailBody");
    body.innerHTML = `
      <div class="wiki-formula">\\[${info.formula}\\]</div>

      <div class="card card-muted">
        <div class="card-title">Giải thích ký hiệu</div>
        ${symbolsHtml}
      </div>

      <div class="card card-muted">
        <div class="card-title">Các bước tính toán trực quan</div>
        <div class="wiki-steps">${stepsHtml}</div>
      </div>

      <div class="wiki-example-box">
        <strong>Ví dụ minh họa:</strong> ${ns.escapeHtml(info.example)}
      </div>

      <div class="vis-caption"><strong>Đánh giá thực tế:</strong> ${ns.escapeHtml(info.prosCons)}</div>
    `;

    document.getElementById("wikiDetailFooterAction").innerHTML = "";
    ns.openModal("wikiDetailModal");
    renderMathIn(body);
  }

  ns.wikiView = {
    loaded: false,
    init() {
      document.querySelectorAll("#wikiTabs .tab-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
          document.querySelectorAll("#wikiTabs .tab-btn").forEach((b) => b.classList.remove("active"));
          document.querySelectorAll("#view-wiki .tab-pane").forEach((p) => p.classList.remove("active"));
          btn.classList.add("active");
          const pane = document.getElementById(`wiki-pane-${btn.dataset.wikiTab}`);
          if (pane) pane.classList.add("active");
          renderWikiMath();
          if (btn.dataset.wikiTab === "features" && ns.wikiFormulaGuide) {
            ns.wikiFormulaGuide.ensureLoaded();
          }
        });
      });

      if (ns.wikiFormulaGuide) {
        ns.wikiFormulaGuide.init();
      }

      document.querySelectorAll("[data-wiki-formula]").forEach((btn) => {
        btn.addEventListener("click", () => openFormulaDetail(btn.dataset.wikiFormula));
      });
    },
    ensureLoaded() {
      renderWikiMath();
      if (!this.loaded) {
        this.loaded = true;
        loadWiki();
      }
    },
  };
})(window.CBLIR);
