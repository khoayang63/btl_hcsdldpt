/* static/js/database-view.js — SQLite Leaf Database Manager (CRUD + Vector Inspector) */
(function (ns) {
  const query = {
    species_code: "",
    q: "",
    sort_by: "leaf_id",
    sort_dir: "asc",
    page: 1,
    page_size: 12,
  };
  let totalPages = 1;
  let totalItems = 0;
  let currentPageItems = [];
  let currentDetailIdx = -1;
  let currentDetailLeaf = null;
  let searchTimer = null;

  function showFeedback(text, isError) {
    const banner = document.getElementById("dbFeedbackBanner");
    const label = document.getElementById("dbFeedbackText");
    if (!text) {
      banner.classList.add("hidden");
      return;
    }
    banner.className = "status-banner " + (isError ? "is-error" : "is-known");
    label.textContent = text;
  }

  async function refreshStats() {
    try {
      const st = await ns.api.getDbStats();
      document.getElementById("dbStatTotal").textContent = `${st.total_images} ảnh`;
      document.getElementById("dbStatSpecies").textContent = `${st.total_species} loài`;
      const irTip = document.getElementById("dbStatIRTip");
      if (irTip) irTip.dataset.tip = `Hệ số cân bằng IR = ${st.imbalance_ratio} (phân bố đều giữa các loài)`;
      document.getElementById("activeEngineBadge").textContent = `SQLite · ${st.total_images} ảnh`;
    } catch (_) {
      /* ignore silent stat refresh errors */
    }
  }

  async function loadLeaves() {
    ns.setLoading(true, "Đang tải dữ liệu SQLite...");
    try {
      const data = await ns.api.listLeaves(query);
      totalPages = data.total_pages;
      totalItems = data.total;
      currentPageItems = data.items || [];
      renderRows(currentPageItems);
      document.getElementById("dbPageInfo").textContent =
        `Trang ${data.page}/${data.total_pages} · Tổng ${data.total} bản ghi`;
      document.getElementById("dbPrevBtn").disabled = data.page <= 1;
      document.getElementById("dbNextBtn").disabled = data.page >= data.total_pages;
      return currentPageItems;
    } catch (err) {
      showFeedback(err.message, true);
      return [];
    } finally {
      ns.setLoading(false);
    }
  }

  function updateDetailNavButtons() {
    const prevBtn = document.getElementById("prevDetailLeafBtn");
    const nextBtn = document.getElementById("nextDetailLeafBtn");
    const counter = document.getElementById("detailNavCounter");
    const globalIdx = (query.page - 1) * query.page_size + currentDetailIdx;
    if (prevBtn) prevBtn.disabled = currentDetailIdx <= 0 && query.page <= 1;
    if (nextBtn) nextBtn.disabled = currentDetailIdx >= currentPageItems.length - 1 && query.page >= totalPages;
    if (counter) {
      counter.textContent = currentDetailIdx >= 0 && totalItems > 0
        ? `${globalIdx + 1} / ${totalItems}`
        : "—";
    }
  }

  async function navigateDetail(delta) {
    if (currentDetailIdx < 0) return;
    const nextIdx = currentDetailIdx + delta;
    if (nextIdx >= 0 && nextIdx < currentPageItems.length) {
      await inspectLeaf(currentPageItems[nextIdx].leaf_id);
      return;
    }
    if (delta > 0 && query.page < totalPages) {
      query.page++;
      const items = await loadLeaves();
      if (items.length) await inspectLeaf(items[0].leaf_id);
    } else if (delta < 0 && query.page > 1) {
      query.page--;
      const items = await loadLeaves();
      if (items.length) await inspectLeaf(items[items.length - 1].leaf_id);
    }
  }

  function renderRows(items) {
    const tbody = document.getElementById("dbLeavesBody");
    if (!items.length) {
      tbody.innerHTML = `<tr><td colspan="9" style="text-align:center;">Không tìm thấy bản ghi lá phù hợp.</td></tr>`;
      return;
    }

    tbody.innerHTML = items
      .map(
        (item) => `
      <tr>
        <td><img class="table-thumb" src="${ns.escapeHtml(item.image_url)}" alt="${ns.escapeHtml(item.leaf_id)}" loading="lazy"></td>
        <td class="cell-primary mono">${ns.escapeHtml(item.leaf_id)}</td>
        <td>${ns.escapeHtml(item.name_vi)} <span class="badge mono">${ns.escapeHtml(item.species_code)}</span></td>
        <td class="num">${Number(item.circularity).toFixed(4)}</td>
        <td class="num">${Number(item.solidity).toFixed(4)}</td>
        <td class="num">${Number(item.aspect_ratio).toFixed(4)}</td>
        <td class="num">${Number(item.color_h_mean).toFixed(1)}</td>
        <td class="num">${Number(item.glcm_contrast).toFixed(4)}</td>
        <td class="num">
          <div class="row-actions">
            <button type="button" class="btn btn-sm" data-inspect="${ns.escapeHtml(item.leaf_id)}">Chi tiết</button>
            <button type="button" class="btn btn-sm btn-ghost" data-query-leaf="${ns.escapeHtml(item.leaf_id)}" data-query-url="${ns.escapeHtml(item.image_url)}">Truy vấn</button>
            <button type="button" class="btn btn-sm btn-danger" data-delete-leaf="${ns.escapeHtml(item.leaf_id)}">Xóa</button>
          </div>
        </td>
      </tr>`
      )
      .join("");

    tbody.querySelectorAll("[data-inspect]").forEach((btn) => {
      btn.addEventListener("click", () => inspectLeaf(btn.dataset.inspect));
    });
    tbody.querySelectorAll("[data-query-leaf]").forEach((btn) => {
      btn.addEventListener("click", () => ns.searchView.queryByDbLeaf(btn.dataset.queryLeaf, btn.dataset.queryUrl));
    });
    tbody.querySelectorAll("[data-delete-leaf]").forEach((btn) => {
      btn.addEventListener("click", () => handleDelete(btn.dataset.deleteLeaf));
    });
  }

  async function inspectLeaf(leafId) {
    ns.setLoading(true, `Đang đọc bản ghi ${leafId}...`);
    try {
      const d = await ns.api.getLeafDetail(leafId);
      currentDetailLeaf = d;
      currentDetailIdx = currentPageItems.findIndex((it) => it.leaf_id === leafId);
      updateDetailNavButtons();
      document.getElementById("leafDetailTitle").textContent = d.leaf_id;
      document.getElementById("leafDetailSubtitle").textContent =
        `${d.name_vi} (${d.name_en}) · ${d.scientific_name} · Họ ${d.family}`;

      const body = document.getElementById("leafDetailBody");
      body.innerHTML = `
        <div class="vis-grid-3">
          <div class="vis-frame">
            <img src="${ns.escapeHtml(d.image_url)}" alt="${ns.escapeHtml(d.leaf_id)}">
            <div class="vis-caption mono">${d.width_px}×${d.height_px} ${ns.escapeHtml(d.file_format)}</div>
          </div>
          <div class="vis-frame">
            ${d.mask_url ? `<img src="${ns.escapeHtml(d.mask_url)}" alt="Binary Mask">` : `<div class="empty-state">Không có mask</div>`}
            <div class="vis-caption">Binary Mask</div>
          </div>
          <div class="card card-muted">
            <div class="card-header">
              <div class="card-title">Metadata</div>
              <button type="button" class="btn btn-sm btn-ghost" data-open-json="metadata">Open JSON</button>
            </div>
            <div class="vis-caption"><strong>Original file:</strong> <span class="mono">${ns.escapeHtml(d.original_name)}</span></div>
            <div class="vis-caption"><strong>Phiến lá:</strong> ${ns.escapeHtml(d.leaf_shape)}</div>
            <div class="vis-caption"><strong>Mép lá:</strong> ${ns.escapeHtml(d.margin_type)}</div>
            <div class="vis-caption"><strong>Hệ gân:</strong> ${ns.escapeHtml(d.venation_type)}</div>
            <div class="vis-caption"><strong>Source:</strong> <span class="mono">${ns.escapeHtml(d.source || "universe.roboflow.com/leaf-w2m9j/leaf-rhr7e")}</span></div>
            <div class="vis-caption"><strong>Image path:</strong> <span class="mono">${ns.escapeHtml(d.image_path)}</span></div>
          </div>
        </div>

        <div class="card card-muted">
          <div class="card-title">Core Feature Vector (16D)</div>
          <div class="table-scroll">
            <table class="data-table">
              <thead><tr><th>Feature</th><th>Group</th><th class="num">Value</th></tr></thead>
              <tbody>
                ${d.core_feature_meta
                  .map(
                    (m) => `<tr><td class="cell-primary">${ns.escapeHtml(m.label)}</td><td><span class="badge">${ns.escapeHtml(m.group)}</span></td><td class="num">${Number(m.value).toFixed(6)}</td></tr>`
                  )
                  .join("")}
              </tbody>
            </table>
          </div>
        </div>

        <div class="vis-grid-2">
          <div class="field">
            <div class="field-label">
              <span>core_16d_json (16D)</span>
              <span class="json-actions">
                <button type="button" class="btn btn-sm btn-ghost" data-copy-json="core">Copy</button>
                <button type="button" class="btn btn-sm btn-ghost" data-open-json="core">Open JSON</button>
              </span>
            </div>
            <div class="json-viewer">${ns.escapeHtml(JSON.stringify(d.core_16d))}</div>
          </div>
          <div class="field">
            <div class="field-label">
              <span>lbp_59d_json (Uniform LBP 59D)</span>
              <span class="json-actions">
                <button type="button" class="btn btn-sm btn-ghost" data-copy-json="lbp">Copy</button>
                <button type="button" class="btn btn-sm btn-ghost" data-open-json="lbp">Open JSON</button>
              </span>
            </div>
            <div class="json-viewer">${ns.escapeHtml(JSON.stringify(d.lbp_59d))}</div>
          </div>
        </div>
        <div class="field">
          <div class="field-label">
            <span>hog_stats_json (HOG 1764D · BLOB)</span>
            <span class="json-actions">
              <button type="button" class="btn btn-sm btn-ghost" data-copy-json="hog">Copy</button>
              <button type="button" class="btn btn-sm btn-ghost" data-open-json="all">Open Full JSON</button>
            </span>
          </div>
          <div class="json-viewer">${ns.escapeHtml(JSON.stringify(d.hog_stats))}</div>
        </div>
      `;

      const jsonMap = {
        metadata: {
          Leaf_ID: d.leaf_id,
          New_Name: d.new_name,
          Original_Name: d.original_name,
          Species_Code: d.species_code,
          Species_Name: `${d.name_vi} (${d.name_en})`,
          Scientific_Name: d.scientific_name,
          Family: d.family,
          Leaf_Shape: d.leaf_shape,
          Margin_Type: d.margin_type,
          Venation_Type: d.venation_type,
          Source: d.source,
          Width_px: d.width_px,
          Height_px: d.height_px,
          File_Format: d.file_format,
          Image_Path: d.image_path,
        },
        core: d.core_16d,
        lbp: d.lbp_59d,
        hog: d.hog_stats,
        all: {
          leaf_id: d.leaf_id,
          species_code: d.species_code,
          core_16d: d.core_16d,
          lbp_59d: d.lbp_59d,
          hue_hist_180d: d.hue_hist_180d,
          rgb_hist_96d: d.rgb_hist_96d,
          hog_stats: d.hog_stats,
        },
      };

      body.querySelectorAll("[data-copy-json]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          const text = JSON.stringify(jsonMap[btn.dataset.copyJson], null, 2);
          try {
            await navigator.clipboard.writeText(text);
            const orig = btn.textContent;
            btn.textContent = "Copied";
            setTimeout(() => { btn.textContent = orig; }, 1200);
          } catch (_) {
            /* fallback ignore */
          }
        });
      });

      body.querySelectorAll("[data-open-json]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const text = JSON.stringify(jsonMap[btn.dataset.openJson], null, 2);
          const blob = new Blob([text], { type: "application/json;charset=utf-8" });
          const url = URL.createObjectURL(blob);
          window.open(url, "_blank", "noopener");
        });
      });

      ns.openModal("leafDetailModal");
    } catch (err) {
      showFeedback(err.message, true);
    } finally {
      ns.setLoading(false);
    }
  }

  async function handleDelete(leafId) {
    if (!window.confirm(`Xác nhận xóa đối tượng ${leafId} khỏi CSDL SQLite và cập nhật lại chỉ mục tìm kiếm?`)) {
      return;
    }
    ns.setLoading(true, `Đang xóa ${leafId} và đồng bộ chỉ mục...`);
    try {
      const res = await ns.api.deleteLeaf(leafId);
      showFeedback(res.message, false);
      await Promise.all([loadLeaves(), refreshStats()]);
    } catch (err) {
      showFeedback(err.message, true);
    } finally {
      ns.setLoading(false);
    }
  }

  async function handleAddSubmit(e) {
    e.preventDefault();
    const form = e.currentTarget;
    const errBox = document.getElementById("addLeafError");
    const errText = document.getElementById("addLeafErrorText");
    const submitBtn = document.getElementById("submitAddLeafBtn");
    errBox.classList.add("hidden");

    submitBtn.disabled = true;
    ns.setLoading(true, "Đang chuẩn hóa 256×256, tách nền & trích rút vector...");
    try {
      const fd = new FormData(form);
      const res = await ns.api.addLeaf(fd);
      ns.closeModal("addLeafModal");
      form.reset();
      showFeedback(`${res.message} (Phân đoạn: ${res.seg_method_used})`, false);
      query.page = 1;
      await Promise.all([loadLeaves(), refreshStats()]);
    } catch (err) {
      errText.textContent = err.message;
      errBox.classList.remove("hidden");
    } finally {
      submitBtn.disabled = false;
      ns.setLoading(false);
    }
  }

  ns.databaseView = {
    loaded: false,
    init() {
      document.getElementById("dbSpeciesFilter").addEventListener("change", (e) => {
        query.species_code = e.target.value;
        query.page = 1;
        loadLeaves();
      });

      document.getElementById("dbSearchInput").addEventListener("input", (e) => {
        clearTimeout(searchTimer);
        searchTimer = setTimeout(() => {
          query.q = e.target.value;
          query.page = 1;
          loadLeaves();
        }, 250);
      });

      document.querySelectorAll("#dbLeavesTable th.sortable").forEach((th) => {
        th.addEventListener("click", () => {
          const col = th.dataset.sort;
          if (query.sort_by === col) {
            query.sort_dir = query.sort_dir === "asc" ? "desc" : "asc";
          } else {
            query.sort_by = col;
            query.sort_dir = "asc";
          }
          document.querySelectorAll("#dbLeavesTable th.sortable").forEach((el) => {
            el.classList.remove("sorted");
            el.setAttribute("aria-sort", "none");
            const arrow = el.querySelector(".sort-arrow");
            if (arrow) arrow.textContent = "";
          });
          th.classList.add("sorted");
          th.setAttribute("aria-sort", query.sort_dir === "asc" ? "ascending" : "descending");
          const activeArrow = th.querySelector(".sort-arrow");
          if (activeArrow) activeArrow.textContent = query.sort_dir === "asc" ? "↑" : "↓";
          query.page = 1;
          loadLeaves();
        });
      });

      document.getElementById("dbPrevBtn").addEventListener("click", () => {
        if (query.page > 1) {
          query.page--;
          loadLeaves();
        }
      });

      document.getElementById("dbNextBtn").addEventListener("click", () => {
        if (query.page < totalPages) {
          query.page++;
          loadLeaves();
        }
      });

      document.getElementById("openAddLeafBtn").addEventListener("click", () => {
        document.getElementById("addLeafError").classList.add("hidden");
        ns.openModal("addLeafModal");
      });

      document.getElementById("addLeafForm").addEventListener("submit", handleAddSubmit);

      document.getElementById("searchByDetailLeafBtn").addEventListener("click", () => {
        if (!currentDetailLeaf) return;
        ns.closeModal("leafDetailModal");
        ns.searchView.queryByDbLeaf(currentDetailLeaf.leaf_id, currentDetailLeaf.image_url);
      });

      document.getElementById("prevDetailLeafBtn").addEventListener("click", () => navigateDetail(-1));
      document.getElementById("nextDetailLeafBtn").addEventListener("click", () => navigateDetail(1));

      document.addEventListener("keydown", (e) => {
        const modal = document.getElementById("leafDetailModal");
        if (!modal || !modal.classList.contains("open")) return;
        if (e.key === "ArrowLeft") {
          e.preventDefault();
          navigateDetail(-1);
        } else if (e.key === "ArrowRight") {
          e.preventDefault();
          navigateDetail(1);
        }
      });
    },

    ensureLoaded() {
      if (!this.loaded) {
        this.loaded = true;
        loadLeaves();
      }
    },

    filterBySpecies(code) {
      const sel = document.getElementById("dbSpeciesFilter");
      if (sel) sel.value = code;
      query.species_code = code;
      query.page = 1;
      this.loaded = true;
      loadLeaves();
    },
  };
})(window.CBLIR);
