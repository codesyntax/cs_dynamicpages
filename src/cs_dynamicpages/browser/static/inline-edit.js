/**
 * In-place editing for DynamicPageRow / DynamicPageRowFeatured content fields.
 *
 * An offcanvas loads the inline edit form (real Plone z3c form widgets) from
 * the item's @@inline-edit-form view. The row/featured item stays visible and
 * is updated live while typing through the data-inline-preview-* DOM hooks.
 * Saving PATCHes the item via plone.restapi and reloads the page.
 */
(function () {
  "use strict";

  const PANEL_WIDTH_KEY = "cs_dynamicpages.inlineEditPanelWidth";
  const DEFAULT_PANEL_WIDTH = 480;
  const MIN_PANEL_WIDTH = 360;
  const MAX_PANEL_WIDTH = 760;
  const DOCKED_MEDIA = window.matchMedia("(min-width: 992px)");

  let activeEditor = null;
  let activeDiscardConfirm = null;
  let loadingBodyHtml = "";
  let loadErrorMessage = "";
  let loadingToken = 0;

  function clampPanelWidth(width) {
    const maxByViewport = Math.max(
      MIN_PANEL_WIDTH,
      Math.min(MAX_PANEL_WIDTH, Math.floor(window.innerWidth * 0.6))
    );
    return Math.max(MIN_PANEL_WIDTH, Math.min(maxByViewport, width));
  }

  function getPanelWidth() {
    const raw = getComputedStyle(document.documentElement).getPropertyValue(
      "--inline-edit-panel-width"
    );
    const parsed = parseFloat(raw);
    return Number.isFinite(parsed) && parsed > 0
      ? parsed
      : DEFAULT_PANEL_WIDTH;
  }

  function setPanelWidth(width, persist) {
    const next = clampPanelWidth(width);
    document.documentElement.style.setProperty(
      "--inline-edit-panel-width",
      next + "px"
    );
    if (persist) {
      try {
        window.localStorage.setItem(PANEL_WIDTH_KEY, String(next));
      } catch (error) {
        /* localStorage may be unavailable */
      }
    }
  }

  function restorePanelWidth() {
    try {
      const stored = parseFloat(window.localStorage.getItem(PANEL_WIDTH_KEY));
      if (Number.isFinite(stored) && stored > 0) {
        setPanelWidth(stored, false);
        return;
      }
    } catch (error) {
      /* localStorage may be unavailable */
    }
    setPanelWidth(DEFAULT_PANEL_WIDTH, false);
  }

  function isOffcanvasOpen(el) {
    return !!el && el.classList.contains("show");
  }

  function syncDockedClass() {
    const offcanvasEl = document.getElementById("inlineEditOffcanvas");
    const docked = isOffcanvasOpen(offcanvasEl) && DOCKED_MEDIA.matches;
    document.body.classList.toggle("inline-edit-docked", docked);
  }

  function initializeResizeHandle(offcanvasEl) {
    const handle = offcanvasEl.querySelector(
      "[data-inline-edit-resize-handle]"
    );
    if (!handle) return;

    handle.addEventListener("pointerdown", function (event) {
      if (!DOCKED_MEDIA.matches) return;
      event.preventDefault();
      const startX = event.clientX;
      const startWidth = getPanelWidth();
      document.body.classList.add("inline-edit-resizing");

      function onMove(moveEvent) {
        setPanelWidth(startWidth + (startX - moveEvent.clientX), false);
      }
      function onUp() {
        document.body.classList.remove("inline-edit-resizing");
        setPanelWidth(getPanelWidth(), true);
        document.removeEventListener("pointermove", onMove);
        document.removeEventListener("pointerup", onUp);
        document.removeEventListener("pointercancel", onUp);
      }
      document.addEventListener("pointermove", onMove);
      document.addEventListener("pointerup", onUp);
      document.addEventListener("pointercancel", onUp);
    });

    handle.addEventListener("keydown", function (event) {
      if (!DOCKED_MEDIA.matches) return;
      if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
      event.preventDefault();
      const delta = event.key === "ArrowLeft" ? 20 : -20;
      setPanelWidth(getPanelWidth() + delta, true);
    });

    handle.addEventListener("dblclick", function () {
      if (!DOCKED_MEDIA.matches) return;
      setPanelWidth(DEFAULT_PANEL_WIDTH, true);
    });
  }

  function findRowTrigger(id) {
    const triggers = document.querySelectorAll(
      '[data-inline-edit-trigger="row"]'
    );
    for (const trigger of triggers) {
      if (trigger.dataset.inlineEditId === id) return trigger;
    }
    return null;
  }

  function findFirstFeaturedTriggerForRow(id) {
    const wrappers = document.querySelectorAll(".dynamic-row-wrapper");
    for (const wrapper of wrappers) {
      if (wrapper.dataset.elementid !== id) continue;
      return wrapper.querySelector('[data-inline-edit-trigger="featured"]');
    }
    return null;
  }

  function consumeAutoEditTarget() {
    try {
      const url = new URL(window.location.href);
      const id = url.searchParams.get("inline_edit");
      if (!id) return null;
      url.searchParams.delete("inline_edit");
      window.history.replaceState(null, "", url.toString());
      return id;
    } catch (error) {
      return null;
    }
  }

  function openAutoEditor() {
    const id = consumeAutoEditTarget();
    if (!id) return;
    const trigger =
      findRowTrigger(id) || findFirstFeaturedTriggerForRow(id);
    if (trigger) {
      window.setTimeout(function () {
        openEditor(trigger, { scrollIntoView: true });
      }, 0);
    }
  }

  function confirmDiscard(editor) {
    if (!editor || !editor.dirty) return Promise.resolve(true);
    if (activeDiscardConfirm) return activeDiscardConfirm;

    const modalEl = document.getElementById("inlineEditUnsavedModal");
    if (!modalEl || typeof bootstrap === "undefined") {
      return Promise.resolve(
        window.confirm("You have unsaved changes. Discard them?")
      );
    }

    activeDiscardConfirm = new Promise(function (resolve) {
      let settled = false;

      function cleanup() {
        modalEl.removeEventListener("click", onClick);
        modalEl.removeEventListener("hidden.bs.modal", onHidden);
        activeDiscardConfirm = null;
      }

      function finish(result) {
        if (settled) return;
        settled = true;
        const instance = bootstrap.Modal.getOrCreateInstance(modalEl);
        cleanup();
        instance.hide();
        resolve(result);
      }

      function onClick(event) {
        if (
          event.target.closest("[data-inline-edit-unsaved-confirm]")
        ) {
          event.preventDefault();
          finish(true);
        } else if (
          event.target.closest("[data-inline-edit-unsaved-cancel]")
        ) {
          event.preventDefault();
          finish(false);
        }
      }

      function onHidden() {
        if (settled) return;
        settled = true;
        cleanup();
        resolve(false);
      }

      modalEl.addEventListener("click", onClick);
      modalEl.addEventListener("hidden.bs.modal", onHidden);
      const modal = bootstrap.Modal.getOrCreateInstance(modalEl, {
        backdrop: "static",
        keyboard: true,
      });
      modal.show();
    });
    return activeDiscardConfirm;
  }

  function updateDirtyState(editor) {
    if (!editor || !editor.panel) return;
    let dirty = true;
    try {
      dirty =
        editor.baseline === null ||
        JSON.stringify(collectPayload(editor.panel)) !== editor.baseline;
    } catch (error) {
      dirty = true;
    }
    editor.dirty = dirty;
    const unsaved = editor.panel.querySelector("[data-inline-edit-unsaved]");
    if (unsaved) unsaved.classList.toggle("d-none", !dirty);
  }

  function scrollEditorTargetIntoView(editor) {
    if (!editor) return;
    const target =
      editor.kind === "featured"
        ? editor.target
        : editor.rowSection || editor.target;
    if (!target) return;
    const top = Math.max(
      0,
      window.scrollY + target.getBoundingClientRect().top - 16
    );
    window.scrollTo({ top: top, behavior: "auto" });
  }

  function initialize() {
    if (
      !document.body.classList.contains("template-dynamic-view") ||
      !document.body.classList.contains("can_edit")
    ) {
      return;
    }

    restorePanelWidth();

    const offcanvasEl = document.getElementById("inlineEditOffcanvas");
    if (offcanvasEl) {
      const body = offcanvasEl.querySelector(
        "[data-inline-edit-offcanvas-body]"
      );
      if (body) {
        loadingBodyHtml = body.innerHTML;
        const errorEl = body.querySelector("[data-inline-edit-load-error]");
        if (errorEl) loadErrorMessage = errorEl.textContent.trim();
      }
      offcanvasEl.addEventListener("show.bs.offcanvas", function () {
        if (DOCKED_MEDIA.matches) {
          document.body.classList.add("inline-edit-docked");
        }
      });
      offcanvasEl.addEventListener("hide.bs.offcanvas", function (event) {
        if (activeEditor && activeEditor.saving) {
          event.preventDefault();
          return;
        }
        if (
          activeEditor &&
          activeEditor.dirty &&
          !activeEditor.saving &&
          !activeEditor.confirmedDiscard
        ) {
          event.preventDefault();
          const editor = activeEditor;
          confirmDiscard(editor).then(function (discard) {
            if (!discard || activeEditor !== editor) return;
            editor.confirmedDiscard = true;
            const offcanvas = getOffcanvas();
            if (offcanvas) offcanvas.hide();
          });
        }
      });
      offcanvasEl.addEventListener("hidden.bs.offcanvas", function () {
        document.body.classList.remove("inline-edit-docked");
        document.body.classList.remove("inline-edit-resizing");
        if (activeEditor) cleanupActiveEditor();
      });
      initializeResizeHandle(offcanvasEl);
    }

    if (typeof DOCKED_MEDIA.addEventListener === "function") {
      DOCKED_MEDIA.addEventListener("change", syncDockedClass);
    } else if (typeof DOCKED_MEDIA.addListener === "function") {
      DOCKED_MEDIA.addListener(syncDockedClass);
    }
    window.addEventListener("resize", function () {
      if (DOCKED_MEDIA.matches) {
        setPanelWidth(getPanelWidth(), false);
      }
      syncDockedClass();
    });

    document.addEventListener("click", onClick);
    document.addEventListener("input", onFieldEvent);
    document.addEventListener("change", onFieldEvent);
    document.addEventListener("keydown", onKeydown);

    window.addEventListener("beforeunload", function (event) {
      if (activeEditor && activeEditor.dirty && !activeEditor.saving) {
        event.preventDefault();
        event.returnValue = "";
        return "";
      }
    });

    const toggle = document.getElementById("editModeToggle");
    if (toggle) {
      toggle.addEventListener("change", function () {
        if (!this.checked && activeEditor) {
          const toggleEl = this;
          const editor = activeEditor;
          confirmDiscard(editor).then(function (discard) {
            if (!discard) {
              window.setTimeout(function () {
                toggleEl.checked = true;
                document.body.classList.remove("preview-mode");
              }, 0);
              return;
            }
            if (activeEditor === editor) {
              cancelActiveEditor();
            }
          });
        }
      });
    }

    openAutoEditor();
  }

  function getOffcanvas() {
    const el = document.getElementById("inlineEditOffcanvas");
    if (!el || typeof bootstrap === "undefined") return null;
    return bootstrap.Offcanvas.getOrCreateInstance(el, {
      backdrop: false,
      scroll: true,
    });
  }

  function escapeAttr(value) {
    return String(value || "").replace(/\\/g, "\\\\").replace(/"/g, '\\"');
  }

  function previewSelector(id, field) {
    return (
      '[data-inline-preview-item="' +
      escapeAttr(id) +
      '"][data-inline-preview-field="' +
      field +
      '"]'
    );
  }

  function getItemTarget(rowWrapper, id, kind) {
    if (kind === "row") {
      return (
        (rowWrapper && rowWrapper.querySelector("section.dynamic-row")) ||
        document.getElementById(id)
      );
    }
    if (!rowWrapper) return null;
    const targets = rowWrapper.querySelectorAll("[data-inline-featured-id]");
    for (const target of targets) {
      if (target.dataset.inlineFeaturedId === id) return target;
    }
    return null;
  }

  function activateCarouselSlide(target) {
    if (!target.classList.contains("carousel-item")) {
      return null;
    }
    const carousel = target.closest(".carousel");
    if (!carousel) return null;
    const previous = carousel.querySelector(".carousel-item.active");
    if (previous && previous !== target) {
      previous.classList.remove("active");
    }
    target.classList.add("active");
    return { carousel: carousel, previous: previous };
  }

  function initPatterns(container) {
    const patterns = window.__patternslib_registry;
    if (!patterns) {
      console.error("Patternslib registry is not available");
      return;
    }
    const matches = [];
    Object.keys(patterns).forEach(function (name) {
      const Pattern = patterns[name];
      if (!Pattern || !Pattern.trigger) return;
      let nodes = [];
      try {
        nodes = Array.from(container.querySelectorAll(Pattern.trigger));
        if (container.matches && container.matches(Pattern.trigger)) {
          nodes.unshift(container);
        }
      } catch (error) {
        return;
      }
      nodes.forEach(function (el) {
        matches.push([name, Pattern, el]);
      });
    });
    matches.forEach(function (entry) {
      const name = entry[0];
      const Pattern = entry[1];
      const el = entry[2];
      try {
        if (typeof Pattern.init === "function") {
          // Old-style Patternslib patterns (Base.extend) use a static init.
          Pattern.init(el, null, null);
        } else if (typeof Pattern === "function") {
          // New-style class based patterns (BasePattern).
          new Pattern(el);
        }
      } catch (error) {
        console.error("Error initializing pattern " + name + ":", error);
      }
    });
  }

  function getPatternInstance(el, name) {
    return el ? el["pattern-" + name] || null : null;
  }

  function getTinyEditor(textarea) {
    const instance = getPatternInstance(textarea, "tinymce");
    if (!instance) return null;
    if (
      instance.instance &&
      instance.instance.tiny &&
      typeof instance.instance.tiny.getContent === "function"
    ) {
      return instance.instance.tiny;
    }
    if (instance.tiny && typeof instance.tiny.getContent === "function") {
      return instance.tiny;
    }
    return null;
  }

  function getRichTextValue(wrapper) {
    const textarea = wrapper.querySelector("textarea");
    if (!textarea) return "";
    const editor = getTinyEditor(textarea);
    if (editor) {
      return editor.getContent();
    }
    return textarea.value || "";
  }

  function getLinkUrlValue(panel) {
    const wrapper = panel.querySelector(
      '[data-inline-edit-field="link_url"]'
    );
    const modal = wrapper
      ? wrapper.querySelector(".linkModal") || wrapper
      : null;
    if (!modal) return "";

    function inputValue(suffix) {
      const el = modal.querySelector('input[name$="' + suffix + '"]');
      return el ? el.value.trim() : "";
    }

    const internal = inputValue(".internal");
    const external = inputValue(".external");
    const email = inputValue(".email");
    const subject = inputValue(".subject");
    const active = modal.querySelector(".linkType.active");
    const activeType =
      active && active.dataset.linktype ? active.dataset.linktype : "";

    function buildValue(type) {
      if (type === "internal") {
        return internal ? "${portal_url}/resolveuid/" + internal : "";
      }
      if (type === "email") {
        if (!email || email === "mailto:") return "";
        let value = email;
        if (!/^mailto:/i.test(value)) value = "mailto:" + value;
        return subject ? value + "?subject=" + subject : value;
      }
      if (type === "external") return external;
      return "";
    }

    let value = activeType ? buildValue(activeType) : "";
    if (!value) {
      if (internal) value = buildValue("internal");
      else if (email && email !== "mailto:") value = buildValue("email");
      else if (external) value = buildValue("external");
    }
    return value;
  }

  function getFieldValue(panel, field) {
    const wrapper = panel.querySelector(
      '[data-inline-edit-field="' + field + '"]'
    );
    if (!wrapper) return "";
    if (field === "text") {
      return getRichTextValue(wrapper);
    }
    if (field === "link_url") {
      return getLinkUrlValue(panel);
    }
    if (field === "related_image") {
      const input = wrapper.querySelector('input[name$="related_image"]');
      const raw = input ? String(input.value || "").trim() : "";
      return raw ? raw.split(";").filter(Boolean) : [];
    }
    if (field === "image_position") {
      const select = wrapper.querySelector("select");
      return select ? select.value : "";
    }
    const input = wrapper.querySelector(
      'input:not([type="hidden"]), textarea'
    );
    return input ? input.value : "";
  }

  function resolvePreviewUrl(raw) {
    if (!raw) return "";
    const portalUrl =
      document.documentElement.dataset.portalUrl ||
      document.body.dataset.portalUrl ||
      "";
    return raw.replace(/\$\{portal_url\}/g, portalUrl);
  }

  function updateTextPreview(scope, id, field, value) {
    scope.querySelectorAll(previewSelector(id, field)).forEach(function (el) {
      el.textContent = value;
    });
  }

  function updateRichTextPreview(scope, id, value) {
    scope.querySelectorAll(previewSelector(id, "text")).forEach(function (el) {
      el.innerHTML = value || "";
    });
  }

  function updateLinkPreview(scope, id, panel) {
    const linkText = getFieldValue(panel, "link_text");
    const linkUrl = getFieldValue(panel, "link_url");
    const previewUrl = resolvePreviewUrl(linkUrl);

    scope
      .querySelectorAll(previewSelector(id, "link"))
      .forEach(function (anchor) {
        anchor.textContent = linkText;
        anchor.setAttribute("href", previewUrl || "#");
        anchor.classList.toggle("d-none", !linkText && !linkUrl);
      });

    scope
      .querySelectorAll(
        '[data-inline-preview-link-item="' + escapeAttr(id) + '"]'
      )
      .forEach(function (anchor) {
        anchor.setAttribute("href", previewUrl || "#");
      });
  }

  function updateImagePreview(scope, id, uids) {
    const uid = Array.isArray(uids) ? uids[0] : "";
    const portalUrl =
      document.documentElement.dataset.portalUrl ||
      document.body.dataset.portalUrl ||
      "";
    scope
      .querySelectorAll(previewSelector(id, "image"))
      .forEach(function (wrapper) {
        if (!uid) {
          wrapper.classList.add("d-none");
          return;
        }
        wrapper.classList.remove("d-none");
        const container = wrapper.classList.contains("ratio")
          ? wrapper
          : wrapper.querySelector(".ratio") || wrapper;
        let img = container.querySelector("img");
        if (!img) {
          img = document.createElement("img");
          img.className = "object-fit-cover w-100 h-100";
          img.setAttribute("alt", "");
          container.appendChild(img);
        }
        img.removeAttribute("srcset");
        img.removeAttribute("sizes");
        img.src =
          portalUrl +
          "/resolveuid/" +
          encodeURIComponent(uid) +
          "/@@images/image/huge";
      });
  }

  function updateImagePositionPreview(scope, id, value) {
    scope
      .querySelectorAll(previewSelector(id, "image_position"))
      .forEach(function (el) {
        el.classList.toggle("order-first", value === "right");
      });
  }

  function updatePreviewForField(field) {
    if (!activeEditor || !activeEditor.panel) return;
    const editor = activeEditor;
    const panel = editor.panel;
    const scope = editor.target;
    const id = editor.id;

    if (field === "title") {
      updateTextPreview(scope, id, "title", getFieldValue(panel, field));
    } else if (field === "description") {
      updateTextPreview(
        scope,
        id,
        "description",
        getFieldValue(panel, field)
      );
    } else if (field === "text") {
      updateRichTextPreview(scope, id, getFieldValue(panel, field));
    } else if (field === "link_text" || field === "link_url") {
      updateLinkPreview(scope, id, panel);
    } else if (field === "related_image") {
      updateImagePreview(scope, id, getFieldValue(panel, field));
    } else if (field === "image_position") {
      updateImagePositionPreview(scope, id, getFieldValue(panel, field));
    }
  }

  function attachTinyMceLive(panel) {
    const wrapper = panel.querySelector('[data-inline-edit-field="text"]');
    if (!wrapper) return;
    const textarea = wrapper.querySelector("textarea");
    if (!textarea) return;

    let attempts = 0;
    function attach() {
      if (!activeEditor || activeEditor.panel !== panel) return;
      const editor = getTinyEditor(textarea);
      if (editor) {
        editor.on(
          "keyup change input undo redo ExecCommand",
          function () {
            updatePreviewForField("text");
            if (activeEditor && activeEditor.panel === panel) {
              updateDirtyState(activeEditor);
            }
          }
        );
        updatePreviewForField("text");
        return;
      }
      attempts += 1;
      if (attempts < 100) {
        window.setTimeout(attach, 100);
      }
    }
    attach();
  }

  function openEditor(trigger, options) {
    options = options || {};
    const id = trigger.dataset.inlineEditId;
    const kind = trigger.dataset.inlineEditTrigger;
    const itemUrl = trigger.dataset.inlineEditUrl;
    const rowWrapper = trigger.closest(".dynamic-row-wrapper");
    if (!id || !kind || !itemUrl) return;

    if (activeEditor) {
      if (activeEditor.saving) return;
      if (activeEditor.dirty && !activeEditor.confirmedDiscard) {
        const previousEditor = activeEditor;
        confirmDiscard(previousEditor).then(function (discard) {
          if (discard && activeEditor === previousEditor) {
            cleanupActiveEditor();
            openEditor(trigger, options);
          }
        });
        return;
      }
      cleanupActiveEditor();
    }

    const target = getItemTarget(rowWrapper, id, kind);
    if (!target) {
      console.error("Inline edit target not found for", kind, id);
      return;
    }

    const rowSection =
      (rowWrapper && rowWrapper.querySelector("section.dynamic-row")) ||
      (kind === "row" ? target : null);
    let carouselState = null;
    if (kind === "row" && rowSection) {
      rowSection.classList.add("inline-edit-active-row");
    }
    if (kind === "featured") {
      carouselState = activateCarouselSlide(target);
      target.classList.add("inline-edit-target-active");
    }

    const offcanvasEl = document.getElementById("inlineEditOffcanvas");
    const body =
      offcanvasEl &&
      offcanvasEl.querySelector("[data-inline-edit-offcanvas-body]");
    if (!offcanvasEl || !body) return;

    body.innerHTML = loadingBodyHtml;
    const token = ++loadingToken;
    activeEditor = {
      id: id,
      kind: kind,
      target: target,
      rowWrapper: rowWrapper,
      rowSection: rowSection,
      panel: null,
      snapshot: target.innerHTML,
      carouselState: carouselState,
      saving: false,
      token: token,
      scrollIntoView: !!options.scrollIntoView,
      dirty: false,
      baseline: null,
    };

    const offcanvas = getOffcanvas();
    if (offcanvas) offcanvas.show();

    fetch(itemUrl.replace(/\/$/, "") + "/@@inline-edit-form", {
      method: "GET",
      headers: { "X-Requested-With": "XMLHttpRequest" },
      credentials: "same-origin",
    })
      .then(function (response) {
        if (!response.ok) {
          throw new Error("HTTP " + response.status);
        }
        return response.text();
      })
      .then(function (html) {
        if (!activeEditor || activeEditor.token !== token) return;
        body.innerHTML = html;
        const panel = body.querySelector(".inline-edit-panel");
        if (!panel) {
          throw new Error("Inline edit form not found");
        }
        activeEditor.panel = panel;
        activeEditor.baseline = JSON.stringify(collectPayload(panel));
        updateDirtyState(activeEditor);
        initPatterns(panel);
        attachTinyMceLive(panel);
        const firstInput = panel.querySelector(
          'input:not([type="hidden"]):not([type="checkbox"]), textarea, select'
        );
        if (firstInput) firstInput.focus();
        if (activeEditor.scrollIntoView) {
          const editor = activeEditor;
          // Wait for the docked panel layout transition (padding-right)
          // to finish before aligning the target row.
          window.setTimeout(function () {
            if (activeEditor === editor) {
              scrollEditorTargetIntoView(editor);
            }
          }, 300);
        }
      })
      .catch(function (error) {
        if (!activeEditor || activeEditor.token !== token) return;
        console.error("Error loading inline edit form:", error);
        body.innerHTML = "";
        const alert = document.createElement("div");
        alert.className = "alert alert-danger";
        alert.setAttribute("role", "alert");
        alert.textContent =
          loadErrorMessage ||
          "An error occurred while loading the editor. Please try again.";
        body.appendChild(alert);
      });
  }

  function destroyPanelPatterns(panel) {
    if (!panel) return;
    panel.querySelectorAll("textarea").forEach(function (textarea) {
      const instance = getPatternInstance(textarea, "tinymce");
      if (instance && typeof instance.destroy === "function") {
        try {
          instance.destroy();
        } catch (error) {
          console.error("Error destroying TinyMCE instance:", error);
        }
      }
    });
  }

  function cleanupActiveEditor(skipRestore) {
    if (!activeEditor) return;
    const editor = activeEditor;
    activeEditor = null;
    loadingToken += 1;

    if (editor.panel) destroyPanelPatterns(editor.panel);
    if (editor.target && editor.snapshot !== undefined) {
      if (!skipRestore) {
        editor.target.innerHTML = editor.snapshot;
      }
      editor.target.classList.remove("inline-edit-target-active");
    }
    if (editor.rowSection) {
      editor.rowSection.classList.remove("inline-edit-active-row");
    }
    if (editor.carouselState && !skipRestore) {
      const state = editor.carouselState;
      editor.target.classList.remove("active");
      if (state.previous) state.previous.classList.add("active");
    }

    const offcanvasEl = document.getElementById("inlineEditOffcanvas");
    const body =
      offcanvasEl &&
      offcanvasEl.querySelector("[data-inline-edit-offcanvas-body]");
    if (body) body.innerHTML = loadingBodyHtml;
  }

  function showToastMessage(message) {
    const toastEl = document.getElementById("liveToast");
    if (toastEl && typeof bootstrap !== "undefined") {
      const toastBody = toastEl.querySelector(".toast-body");
      if (toastBody) toastBody.textContent = message;
      bootstrap.Toast.getOrCreateInstance(toastEl).show();
      return;
    }
    sessionStorage.setItem("toast-message", message);
  }

  function updateFeaturedToolbarTitle(rowWrapper, featuredId, title) {
    if (!rowWrapper) return;
    const items = rowWrapper.querySelectorAll(
      ".features-list [data-elementid]"
    );
    for (const item of items) {
      if (item.dataset.elementid !== featuredId) continue;
      const toggle = item.querySelector(".dropdown-toggle");
      if (!toggle) return;
      for (const node of toggle.childNodes) {
        if (node.nodeType === Node.TEXT_NODE && node.nodeValue.trim()) {
          node.nodeValue = " " + title + " ";
          return;
        }
      }
      return;
    }
  }

  function refreshEditedRowContent(editor, payload) {
    const rowWrapper = editor.rowWrapper;
    if (!rowWrapper) return Promise.resolve(false);
    const rowId = rowWrapper.dataset.elementid;
    const refreshUrl = new URL(window.location.href);
    refreshUrl.hash = "";
    refreshUrl.searchParams.set("inline_edit_refresh", String(Date.now()));

    return fetch(refreshUrl.toString(), {
      method: "GET",
      headers: {
        Accept: "text/html",
        "X-Requested-With": "XMLHttpRequest",
      },
      credentials: "same-origin",
      cache: "no-store",
    })
      .then(function (response) {
        if (!response.ok) {
          throw new Error("HTTP " + response.status);
        }
        return response.text();
      })
      .then(function (html) {
        const doc = new DOMParser().parseFromString(html, "text/html");
        let freshWrapper = null;
        doc.querySelectorAll(".dynamic-row-wrapper").forEach(function (w) {
          if (w.dataset.elementid === rowId) freshWrapper = w;
        });
        if (!freshWrapper) return false;

        const freshContent = freshWrapper.querySelector(
          "section.dynamic-row .content.row"
        );
        const currentContent = rowWrapper.querySelector(
          "section.dynamic-row .content.row"
        );
        if (freshContent && currentContent) {
          currentContent.innerHTML = freshContent.innerHTML;
        }
        if (
          editor.kind === "featured" &&
          payload &&
          typeof payload.title === "string"
        ) {
          updateFeaturedToolbarTitle(rowWrapper, editor.id, payload.title);
        }
        return true;
      });
  }

  function cancelActiveEditor() {
    if (!activeEditor) return;
    cleanupActiveEditor();
    const offcanvas = getOffcanvas();
    if (offcanvas) offcanvas.hide();
  }

  function getMessage(panel, key, fallback) {
    const el = panel.querySelector(
      '[data-inline-edit-message="' + key + '"]'
    );
    if (el && el.textContent.trim()) return el.textContent.trim();
    return fallback;
  }

  function showError(panel, message) {
    const box = panel.querySelector("[data-inline-edit-error]");
    if (!box) return;
    box.textContent = message;
    box.classList.remove("d-none");
  }

  function hideError(panel) {
    const box = panel.querySelector("[data-inline-edit-error]");
    if (!box) return;
    box.textContent = "";
    box.classList.add("d-none");
  }

  function setSaving(panel, saving) {
    const savingEl = panel.querySelector("[data-inline-edit-saving]");
    if (savingEl) savingEl.classList.toggle("d-none", !saving);
    panel
      .querySelectorAll("[data-inline-edit-save], [data-inline-edit-cancel]")
      .forEach(function (button) {
        button.disabled = saving;
      });
    panel.classList.toggle("is-saving", saving);
  }

  function collectPayload(panel) {
    const payload = {};
    panel.querySelectorAll("[data-inline-edit-field]").forEach(function (w) {
      const field = w.dataset.inlineEditField;
      if (!field) return;
      payload[field] = getFieldValue(panel, field);
    });
    return payload;
  }

  function validatePayload(panel, payload) {
    if (
      Object.prototype.hasOwnProperty.call(payload, "title") &&
      !String(payload.title || "").trim()
    ) {
      return getMessage(panel, "required", "Title is required.");
    }
    return "";
  }

  function getCsrfToken() {
    const main = document.querySelector(
      "#dynamic_pages_content[data-csrf-token]"
    );
    if (main && main.dataset.csrfToken) return main.dataset.csrfToken;
    const hidden = document.querySelector('input[name="_authenticator"]');
    return hidden ? hidden.value : "";
  }

  function extractErrorMessage(response, text) {
    try {
      const data = JSON.parse(text);
      if (data && data.error) {
        const message = data.error.message;
        if (typeof message === "string") return message;
        if (Array.isArray(message)) {
          return message
            .map(function (item) {
              return typeof item === "string"
                ? item
                : item.message || JSON.stringify(item);
            })
            .join(" ");
        }
      }
    } catch (error) {
      /* fall back to raw response text */
    }
    return text || "HTTP " + response.status;
  }

  function saveActiveEditor() {
    if (!activeEditor || !activeEditor.panel || activeEditor.saving) return;
    const editor = activeEditor;
    const panel = editor.panel;
    const payload = collectPayload(panel);
    const validationError = validatePayload(panel, payload);
    if (validationError) {
      showError(panel, validationError);
      return;
    }

    hideError(panel);
    editor.saving = true;
    setSaving(panel, true);

    fetch(panel.dataset.inlineEditUrl, {
      method: "PATCH",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        "X-CSRF-TOKEN": getCsrfToken(),
      },
      credentials: "same-origin",
      body: JSON.stringify(payload),
    })
      .then(function (response) {
        if (!response.ok) {
          return response.text().then(function (text) {
            throw new Error(extractErrorMessage(response, text));
          });
        }
        return null;
      })
      .then(function () {
        const message = getMessage(
          panel,
          "saved",
          "Element updated successfully."
        );
        return refreshEditedRowContent(editor, payload)
          .catch(function (refreshError) {
            console.error(
              "Error refreshing inline edited row:",
              refreshError
            );
          })
          .then(function () {
            if (activeEditor === editor) {
              cleanupActiveEditor(true);
              const offcanvas = getOffcanvas();
              if (offcanvas) offcanvas.hide();
            }
            showToastMessage(message);
          });
      })
      .catch(function (error) {
        editor.saving = false;
        setSaving(panel, false);
        showError(
          panel,
          (error && error.message) ||
            getMessage(
              panel,
              "network",
              "An error occurred while saving. Please try again."
            )
        );
      });
  }

  function onFieldEvent(event) {
    if (!activeEditor || !activeEditor.panel) return;
    const target = event.target;
    if (!activeEditor.panel.contains(target)) return;
    const wrapper = target.closest("[data-inline-edit-field]");
    if (!wrapper) return;
    updatePreviewForField(wrapper.dataset.inlineEditField);
    updateDirtyState(activeEditor);
  }

  function onClick(event) {
    const trigger = event.target.closest("[data-inline-edit-trigger]");
    if (trigger) {
      event.preventDefault();
      event.stopPropagation();
      openEditor(trigger);
      return;
    }

    if (!activeEditor || !activeEditor.panel) return;
    const cancelButton = event.target.closest("[data-inline-edit-cancel]");
    if (cancelButton && activeEditor.panel.contains(cancelButton)) {
      event.preventDefault();
      if (!activeEditor.saving) cancelActiveEditor();
      return;
    }
    const saveButton = event.target.closest("[data-inline-edit-save]");
    if (saveButton && activeEditor.panel.contains(saveButton)) {
      event.preventDefault();
      saveActiveEditor();
    }
  }

  function onKeydown(event) {
    if (event.key !== "Escape" || !activeEditor || activeEditor.saving) return;
    const target = event.target;
    if (
      target &&
      target.closest &&
      target.closest(
        ".tox-tinymce-aux, .tox, .content-browser-wrapper, .modal"
      )
    ) {
      return;
    }
    if (document.querySelector(".modal.show")) return;
    const editor = activeEditor;
    confirmDiscard(editor).then(function (discard) {
      if (discard && activeEditor === editor) {
        cancelActiveEditor();
      }
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initialize);
  } else {
    initialize();
  }
})();
