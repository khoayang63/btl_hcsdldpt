/* static/js/api.js — Shared API client, CSS token reader, and UI helpers */
window.CBLIR = window.CBLIR || {};

(function (ns) {
  ns.state = {
    lastSearchResponse: null,
    lastQueryLabel: "",
    charts: {},
  };

  ns.token = function (varName) {
    return getComputedStyle(document.documentElement).getPropertyValue(varName).trim();
  };

  ns.escapeHtml = function (value) {
    return String(value == null ? "" : value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  };

  ns.setLoading = function (isLoading, text) {
    const bar = document.getElementById("globalLoading");
    const label = document.getElementById("loadingText");
    if (!bar) return;
    if (text && label) label.textContent = text;
    bar.classList.toggle("active", Boolean(isLoading));
  };

  ns.openModal = function (id) {
    const el = document.getElementById(id);
    if (el) el.classList.add("open");
  };

  ns.closeModal = function (id) {
    const el = document.getElementById(id);
    if (el) el.classList.remove("open");
  };

  ns.destroyChart = function (key) {
    if (ns.state.charts[key]) {
      ns.state.charts[key].destroy();
      delete ns.state.charts[key];
    }
  };

  async function parseResponse(res) {
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.error || `Yêu cầu thất bại (HTTP ${res.status})`);
    }
    return data;
  }

  ns.api = {
    search(formData) {
      return fetch("/api/search", { method: "POST", body: formData }).then(parseResponse);
    },
    compare(leafId) {
      return fetch("/api/compare", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ leaf_id: leafId }),
      }).then(parseResponse);
    },
    getDbStats() {
      return fetch("/api/db/stats").then(parseResponse);
    },
    listLeaves(params) {
      const qs = new URLSearchParams(params).toString();
      return fetch(`/api/db/leaves?${qs}`).then(parseResponse);
    },
    getLeafDetail(leafId) {
      return fetch(`/api/db/leaves/${encodeURIComponent(leafId)}`).then(parseResponse);
    },
    addLeaf(formData) {
      return fetch("/api/db/leaves", { method: "POST", body: formData }).then(parseResponse);
    },
    deleteLeaf(leafId) {
      return fetch(`/api/db/leaves/${encodeURIComponent(leafId)}`, { method: "DELETE" }).then(parseResponse);
    },
    getEvaluation() {
      return fetch("/api/evaluation").then(parseResponse);
    },
    pipelineInit(formData) {
      return fetch("/api/pipeline/init", { method: "POST", body: formData }).then(parseResponse);
    },
    pipelineStep(sessionId, step, params) {
      return fetch("/api/pipeline/step", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: sessionId, step, params: params || {} }),
      }).then(parseResponse);
    },
  };
})(window.CBLIR);
