/**
 * Desktop/mobile viewport preview modal for dynamic pages.
 *
 * The preview loads the current page inside a same-origin iframe whose
 * viewport is fixed to the selected preset dimensions, then visually scales
 * the frame to fit the available modal stage. The server adds the
 * `iframe-preview` body class for `?cs_preview=1` requests so the full page
 * is rendered without editor chrome.
 */
(function () {
  "use strict";

  const STORAGE_KEY = "cs_dynamicpages.previewViewport";
  const DEFAULT_PRESET = "desktop";
  const PRESETS = {
    desktop: { width: 1280, height: 800 },
    mobile: { width: 390, height: 844 },
  };
  const TRANSIENT_QUERY_PARAMS = [
    "inline_edit",
    "inline_edit_refresh",
    "ajax_load",
    "disable_border",
    "disable_toolbar",
    "enable_border",
    "enable_toolbar",
  ];
  const LOAD_TIMEOUT_MS = 12000;

  let modalEl = null;
  let modalInstance = null;
  let iframe = null;
  let frame = null;
  let stage = null;
  let loadingEl = null;
  let errorEl = null;
  let dirtyNoticeEl = null;
  let activePreset = DEFAULT_PRESET;
  let lastTrigger = null;
  let isOpen = false;
  let loadTimer = null;
  let currentUrl = "";
  let resizeObserver = null;

  function normalizePreset(value) {
    return Object.prototype.hasOwnProperty.call(PRESETS, value)
      ? value
      : DEFAULT_PRESET;
  }

  function getStoredPreset() {
    try {
      const stored = window.localStorage.getItem(STORAGE_KEY);
      if (stored && Object.prototype.hasOwnProperty.call(PRESETS, stored)) {
        return stored;
      }
    } catch (error) {
      /* localStorage may be unavailable */
    }
    return DEFAULT_PRESET;
  }

  function setStoredPreset(value) {
    try {
      window.localStorage.setItem(STORAGE_KEY, value);
    } catch (error) {
      /* localStorage may be unavailable */
    }
  }

  function syncPresetControls() {
    document
      .querySelectorAll("[data-viewport-preview-open]")
      .forEach(function (button) {
        const isActive =
          normalizePreset(button.dataset.viewportPreviewOpen) === activePreset;
        button.classList.toggle("active", isActive);
        button.setAttribute("aria-pressed", isActive ? "true" : "false");
      });
    if (!modalEl) return;
    modalEl
      .querySelectorAll("[data-viewport-preview-preset]")
      .forEach(function (button) {
        const isActive =
          normalizePreset(button.dataset.viewportPreviewPreset) === activePreset;
        button.classList.toggle("active", isActive);
        button.setAttribute("aria-pressed", isActive ? "true" : "false");
      });
  }

  function withCleanPreviewParams(url) {
    TRANSIENT_QUERY_PARAMS.forEach(function (param) {
      url.searchParams.delete(param);
    });
    url.searchParams.set("cs_preview", "1");
    return url;
  }

  function buildPreviewUrl() {
    const url = new URL(window.location.href);
    url.hash = "";
    return withCleanPreviewParams(url).toString();
  }

  function isInlineEditorDirty() {
    const api = window.csDynamicPagesInlineEdit;
    if (api && typeof api.isDirty === "function") {
      return !!api.isDirty();
    }
    return document.body.classList.contains("inline-edit-dirty");
  }

  function updateDirtyNotice() {
    if (!dirtyNoticeEl) return;
    dirtyNoticeEl.classList.toggle("d-none", !isInlineEditorDirty());
  }

  function showLoading() {
    if (loadingEl) loadingEl.classList.remove("d-none");
    if (errorEl) errorEl.classList.add("d-none");
  }

  function showError() {
    if (loadingEl) loadingEl.classList.add("d-none");
    if (errorEl) errorEl.classList.remove("d-none");
    if (loadTimer) {
      window.clearTimeout(loadTimer);
      loadTimer = null;
    }
  }

  function clearLoadTimer() {
    if (loadTimer) {
      window.clearTimeout(loadTimer);
      loadTimer = null;
    }
  }

  function startLoadTimer() {
    clearLoadTimer();
    loadTimer = window.setTimeout(function () {
      if (isOpen && loadingEl && !loadingEl.classList.contains("d-none")) {
        showError();
      }
    }, LOAD_TIMEOUT_MS);
  }

  function fitPreset() {
    if (!modalEl || !isOpen || !stage || !frame || !iframe) return;
    const preset = PRESETS[activePreset];
    const availableWidth = stage.clientWidth;
    const availableHeight = stage.clientHeight;
    if (!availableWidth || !availableHeight) return;

    const scale = Math.min(
      1,
      availableWidth / preset.width,
      availableHeight / preset.height
    );
    iframe.style.width = preset.width + "px";
    iframe.style.height = preset.height + "px";
    iframe.style.transform = "scale(" + scale + ")";
    frame.style.width = Math.round(preset.width * scale) + "px";
    frame.style.height = Math.round(preset.height * scale) + "px";
  }

  function handleIframeClick(event) {
    const target = event.target;
    if (!target || !target.closest) return;
    const link = target.closest("a[href]");
    if (!link || link.hasAttribute("download")) return;
    const rawHref = link.getAttribute("href");
    if (
      !rawHref ||
      rawHref === "#" ||
      rawHref.charAt(0) === "#" ||
      rawHref.toLowerCase().indexOf("javascript:") === 0
    ) {
      return;
    }

    let url;
    try {
      const doc = iframe.contentDocument;
      url = new URL(link.href, (doc && doc.baseURI) || window.location.href);
    } catch (error) {
      return;
    }

    const isHttp = url.protocol === "http:" || url.protocol === "https:";
    const isSameOrigin = isHttp && url.origin === window.location.origin;
    if (!isSameOrigin) {
      event.preventDefault();
      window.open(url.toString(), "_blank", "noopener");
      return;
    }

    if (link.target === "_blank") {
      event.preventDefault();
      window.open(url.toString(), "_blank", "noopener");
      return;
    }

    // Keep same-origin navigation inside the preview without polluting the
    // parent history (and neutralize target="_top"/"_parent"). Preserve
    // clean preview mode on the next page too.
    event.preventDefault();
    withCleanPreviewParams(url);
    try {
      iframe.contentWindow.location.replace(url.toString());
    } catch (error) {
      iframe.src = url.toString();
    }
  }

  function handleIframeKeydown(event) {
    if (event.key !== "Escape") return;
    event.preventDefault();
    if (modalInstance) modalInstance.hide();
  }

  function attachIframeDocumentListeners() {
    let doc = null;
    try {
      doc = iframe.contentDocument;
    } catch (error) {
      doc = null;
    }
    if (!doc || !doc.documentElement) return;
    if (doc.__csViewportPreviewBound) return;
    doc.__csViewportPreviewBound = true;
    doc.addEventListener("click", handleIframeClick, true);
    doc.addEventListener("keydown", handleIframeKeydown, true);
  }

  function loadIframe(forceBlank) {
    if (!iframe) return;
    currentUrl = buildPreviewUrl();
    showLoading();
    startLoadTimer();
    if (forceBlank) {
      iframe.src = "about:blank";
      window.setTimeout(function () {
        if (isOpen && iframe) iframe.src = currentUrl;
      }, 0);
      return;
    }
    iframe.src = currentUrl;
  }

  function setPreset(value) {
    activePreset = normalizePreset(value);
    setStoredPreset(activePreset);
    syncPresetControls();
    if (isOpen) fitPreset();
  }

  function openPreview(value, trigger) {
    activePreset = normalizePreset(value);
    setStoredPreset(activePreset);
    syncPresetControls();
    lastTrigger = trigger || document.activeElement;
    if (modalInstance) modalInstance.show();
  }

  function bindControls() {
    document.addEventListener("click", function (event) {
      const openButton = event.target.closest(
        "[data-viewport-preview-open]"
      );
      if (openButton) {
        event.preventDefault();
        openPreview(
          openButton.dataset.viewportPreviewOpen,
          openButton
        );
        return;
      }

      const presetButton = event.target.closest(
        "[data-viewport-preview-preset]"
      );
      if (presetButton && modalEl && modalEl.contains(presetButton)) {
        event.preventDefault();
        setPreset(presetButton.dataset.viewportPreviewPreset);
        return;
      }

      const retryButton = event.target.closest(
        "[data-viewport-preview-retry]"
      );
      if (retryButton && modalEl && modalEl.contains(retryButton)) {
        event.preventDefault();
        loadIframe(true);
      }
    });
  }

  function bindModalEvents() {
    modalEl.addEventListener("show.bs.modal", function () {
      isOpen = true;
      updateDirtyNotice();
      loadIframe(false);
    });

    modalEl.addEventListener("shown.bs.modal", function () {
      fitPreset();
    });

    modalEl.addEventListener("hidden.bs.modal", function () {
      isOpen = false;
      clearLoadTimer();
      if (loadingEl) loadingEl.classList.add("d-none");
      if (errorEl) errorEl.classList.add("d-none");
      if (iframe) {
        iframe.src = "about:blank";
        iframe.style.width = "";
        iframe.style.height = "";
        iframe.style.transform = "";
      }
      if (frame) {
        frame.style.width = "";
        frame.style.height = "";
      }
      if (lastTrigger && document.contains(lastTrigger)) {
        lastTrigger.focus();
      }
      lastTrigger = null;
    });

    iframe.addEventListener("load", function () {
      if (!isOpen) return;
      const src = iframe.getAttribute("src") || "";
      if (!src || src === "about:blank") return;
      let doc = null;
      try {
        doc = iframe.contentDocument;
      } catch (error) {
        doc = null;
      }
      if (!doc || !doc.documentElement) {
        showError();
        return;
      }
      clearLoadTimer();
      if (loadingEl) loadingEl.classList.add("d-none");
      if (errorEl) errorEl.classList.add("d-none");
      attachIframeDocumentListeners();
      fitPreset();
    });

    iframe.addEventListener("error", function () {
      if (isOpen) showError();
    });
  }

  function observeStage() {
    if (!stage) return;
    if (typeof ResizeObserver !== "undefined") {
      resizeObserver = new ResizeObserver(function () {
        if (modalEl.classList.contains("show")) fitPreset();
      });
      resizeObserver.observe(stage);
      return;
    }
    window.addEventListener("resize", function () {
      if (modalEl.classList.contains("show")) fitPreset();
    });
  }

  function initialize() {
    if (
      !document.body.classList.contains("template-dynamic-view") ||
      document.body.classList.contains("iframe-preview")
    ) {
      return;
    }

    modalEl = document.getElementById("viewportPreviewModal");
    if (!modalEl || typeof bootstrap === "undefined") return;

    iframe = modalEl.querySelector("[data-viewport-preview-iframe]");
    frame = modalEl.querySelector("[data-viewport-preview-frame]");
    stage = modalEl.querySelector("[data-viewport-preview-stage]");
    loadingEl = modalEl.querySelector("[data-viewport-preview-loading]");
    errorEl = modalEl.querySelector("[data-viewport-preview-error]");
    dirtyNoticeEl = modalEl.querySelector(
      "[data-viewport-preview-dirty-notice]"
    );
    if (!iframe || !frame || !stage) return;

    modalInstance = bootstrap.Modal.getOrCreateInstance(modalEl, {
      backdrop: true,
      keyboard: true,
      focus: true,
    });

    activePreset = getStoredPreset();
    syncPresetControls();
    bindControls();
    bindModalEvents();
    observeStage();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initialize);
  } else {
    initialize();
  }
})();
