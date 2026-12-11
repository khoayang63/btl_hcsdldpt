/* static/js/main.js — App Shell navigation, theme switcher, modal lifecycle */
(function (ns) {
  const VIEW_META = {
    search: {
      title: "Leaf Image Search (Top-5)",
      desc: "Truy vấn ảnh tương đồng (QbE) theo các bộ đặc trưng Báo cáo & phát hiện loài ngoài CSDL (OOD)",
    },
    database: {
      title: "Database Manager (SQLite)",
      desc: "Duyệt, lọc, xem chi tiết Metadata & 5 loại vector trong SQLite, thêm ảnh lá mới hoặc xóa bản ghi",
    },
    pipeline: {
      title: "Pipeline Debugger (Step-by-Step)",
      desc: "Thực thi và gỡ lỗi từng bước từ ảnh gốc → Normalize → Extract Mask → 7 Features → Z-Score/PCA → Distance → OOD",
    },
    evaluation: {
      title: "Benchmark & PCA Space",
      desc: "Đối sánh Precision@1/3/5, mAP@5 trên 240 ảnh kiểm thử độc lập (8 loài × 30 ảnh) và phân bố chiếu giảm chiều PCA",
    },
    architecture: {
      title: "System Architecture & Features",
      desc: "Sơ đồ khối các module, dữ liệu vào/ra (Yêu cầu 4a) và bảng giá trị thông tin đặc trưng (Yêu cầu 2)",
    },
    wiki: {
      title: "Wiki — Loài lá cây & Đặc trưng",
      desc: "Tri thức hình thái 8 loài lá cây, công thức đặc trưng & độ đo, nguồn dữ liệu và tài liệu tham khảo",
    },
  };

  function applyTheme(theme) {
    const isDark = theme === "dark";
    document.documentElement.classList.toggle("dark", isDark);
    const label = document.getElementById("themeToggleLabel");
    if (label) label.textContent = isDark ? "Giao diện: Tối (Dark)" : "Giao diện: Sáng (Light)";
    localStorage.setItem("cblir-theme", theme);
    if (ns.searchView) ns.searchView.rerenderCharts();
    if (ns.evaluationView) ns.evaluationView.rerenderCharts();
    if (ns.pipelineView) ns.pipelineView.rerenderCharts();
  }

  ns.switchView = function (viewName) {
    document.querySelectorAll(".nav-btn").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.view === viewName);
    });
    document.querySelectorAll(".view-panel").forEach((panel) => {
      panel.classList.toggle("active", panel.id === `view-${viewName}`);
    });
    const meta = VIEW_META[viewName];
    if (meta) {
      document.getElementById("topbarTitle").textContent = meta.title;
      const tipEl = document.getElementById("topbarTip");
      if (tipEl) tipEl.dataset.tip = meta.desc;
    }
    if (viewName === "database") ns.databaseView.ensureLoaded();
    if (viewName === "evaluation") ns.evaluationView.ensureLoaded();
    if (viewName === "wiki" && ns.wikiView) ns.wikiView.ensureLoaded();
  };

  document.addEventListener("DOMContentLoaded", () => {
    const savedTheme = localStorage.getItem("cblir-theme") || "dark";
    applyTheme(savedTheme);

    document.getElementById("themeToggleBtn").addEventListener("click", () => {
      const next = document.documentElement.classList.contains("dark") ? "light" : "dark";
      applyTheme(next);
    });

    document.addEventListener("keydown", (e) => {
      if (e.altKey && e.key.toLowerCase() === "t") {
        e.preventDefault();
        const next = document.documentElement.classList.contains("dark") ? "light" : "dark";
        applyTheme(next);
      }
      if (e.key === "Escape") {
        document.querySelectorAll(".modal-backdrop.open").forEach((m) => m.classList.remove("open"));
      }
    });

    document.querySelectorAll(".nav-btn").forEach((btn) => {
      btn.addEventListener("click", () => ns.switchView(btn.dataset.view));
    });

    document.querySelectorAll("[data-close-modal]").forEach((btn) => {
      btn.addEventListener("click", () => ns.closeModal(btn.dataset.closeModal));
    });

    document.querySelectorAll(".modal-backdrop").forEach((backdrop) => {
      backdrop.addEventListener("click", (e) => {
        if (e.target === backdrop) backdrop.classList.remove("open");
      });
    });

    ns.searchView.init();
    ns.databaseView.init();
    if (ns.pipelineView) ns.pipelineView.init();
    if (ns.wikiView) ns.wikiView.init();
  });
})(window.CBLIR);
