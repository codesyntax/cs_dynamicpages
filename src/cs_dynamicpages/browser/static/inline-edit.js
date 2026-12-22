/**
 * In-place editing for DynamicPageRow / DynamicPageRowFeatured content fields.
 *
 * The server renders a hidden <template class="inline-edit-template"> with the
 * editable form for each allowed row/featured item. Clicking an inline-edit
 * trigger moves that panel into the page, replacing the rendered item content.
 * Saving PATCHes the item via plone.restapi and reloads the page.
 */
(function () {
  "use strict";

  let activeEditor = null;

  function initialize() {
    if (
      !document.body.classList.contains("template-dynamic-view") ||
      !document.body.classList.contains("can_edit")
    ) {
      return;
    }

    document.addEventListener("click", onClick);
    document.addEventListener("keydown", onKeydown);

    const toggle = document.getElementById("editModeToggle");
    if (toggle) {
      toggle.addEventListener("change", function () {
        if (!this.checked && activeEditor) {
          closeActiveEditor();
        }
      });
    }
  }

  function getPatternInstance(el, name) {
    if (!el) return null;
    const key = "pattern-" + name;
    if (el[key]) return el[key];
    if (window.jQuery) {
      const jq = window.jQuery(el);
      const data = jq.data(key) || jq.data("pattern-" + name);
      if (data) return data;
    }
    return null;
  }

  function getRichTextValue(field) {
    if (!field) return "";
    if (field.isContentEditable) return field.innerHTML;

    const instance = getPatternInstance(field, "tinymce");
    if (
      instance &&
      instance.tiny &&
      typeof instance.tiny.getContent === "function"
    ) {
      return instance.tiny.getContent();
    }

    const sibling = field.nextElementSibling;
    if (sibling && sibling.isContentEditable) {
      return sibling.innerHTML;
    }

    return field.value || "";
  }

  function getMessage(panel, key, fallback) {
    const el = panel.querySelector(
      '[data-inline-edit-message="' + key + '"]'
    );
    if (el && el.textContent.trim()) return el.textContent.trim();
    return fallback;
  }

  function getCsrfToken() {
    const main = document.querySelector(
      "#dynamic_pages_content[data-csrf-token]"
    );
    if (main && main.dataset.csrfToken) return main.dataset.csrfToken;
    const hidden = document.querySelector('input[name="_authenticator"]');
    return hidden ? hidden.value : "";
  }

  function findTemplate(id, kind, scope) {
    const root = scope || document;
    const templates = root.querySelectorAll("template.inline-edit-template");
    for (const template of templates) {
      if (
        template.dataset.inlineEditId === id &&
        template.dataset.inlineEditKind === kind
      ) {
        return template;
      }
    }
    return null;
  }

  function findFeaturedTarget(rowWrapper, id) {
    if (!rowWrapper) return null;
    const targets = rowWrapper.querySelectorAll("[data-inline-featured-id]");
    for (const target of targets) {
      if (target.dataset.inlineFeaturedId === id) return target;
    }
    return null;
  }

  function initPatterns(panel) {
    const registry = window.__patternslib_registry;
    if (registry && typeof registry.scan === "function") {
      try {
        registry.scan(panel);
      } catch (error) {
        console.error("Error initializing inline edit patterns:", error);
      }
    } else {
      // The plone bundle normally loads before this bundle; retry once if
      // Patternslib is still initializing.
      window.setTimeout(function () {
        const retry =
          window.__patternslib_registry || window.registry;
        if (retry && typeof retry.scan === "function") {
          try {
            retry.scan(panel);
          } catch (error) {
            console.error("Error initializing inline edit patterns:", error);
          }
        }
      }, 150);
    }
  }

  function openEditor(trigger) {
    if (activeEditor) closeActiveEditor();

    const id = trigger.dataset.inlineEditId;
    const kind = trigger.dataset.inlineEditTrigger;
    const rowWrapper = trigger.closest(".dynamic-row-wrapper");
    const template = findTemplate(id, kind, rowWrapper || document);
    if (!template) {
      console.error("Inline edit template not found for", kind, id);
      return;
    }

    let target;
    let contentEl = null;
    let previousDisplay = "";
    if (kind === "row") {
      target =
        (rowWrapper && rowWrapper.querySelector("section.dynamic-row")) ||
        document.getElementById(id);
      if (!target) return;
      contentEl = target.querySelector(".content.row");
      if (contentEl) {
        previousDisplay = contentEl.style.display;
        contentEl.style.display = "none";
      }
    } else {
      target = findFeaturedTarget(rowWrapper, id);
      if (!target) {
        console.error("Featured inline edit target not found for", id);
        return;
      }
      if (target.classList.contains("carousel-item")) {
        const carousel = target.closest(".carousel");
        if (carousel) {
          carousel
            .querySelectorAll(".carousel-item.active")
            .forEach(function (item) {
              item.classList.remove("active");
            });
          target.classList.add("active");
        }
      }
      target.classList.add("inline-edit-target-active");
    }

    const fragment = template.content.cloneNode(true);
    const panel = fragment.querySelector(".inline-edit-panel");
    if (!panel) return;
    target.appendChild(fragment);

    activeEditor = {
      id: id,
      kind: kind,
      panel: panel,
      target: target,
      contentEl: contentEl,
      previousDisplay: previousDisplay,
      saving: false,
    };

    initPatterns(panel);

    const firstField = panel.querySelector(
      'input:not([type="hidden"]):not([type="checkbox"]), textarea, select'
    );
    if (firstField) {
      firstField.focus();
    }
  }

  function closeActiveEditor() {
    if (!activeEditor) return;
    const editor = activeEditor;
    activeEditor = null;

    editor.panel
      .querySelectorAll("textarea.pat-tinymce")
      .forEach(function (textarea) {
        const instance = getPatternInstance(textarea, "tinymce");
        if (instance && typeof instance.destroy === "function") {
          try {
            instance.destroy();
          } catch (error) {
            console.error("Error destroying TinyMCE instance:", error);
          }
        }
      });

    if (editor.panel.parentNode) {
      editor.panel.parentNode.removeChild(editor.panel);
    }
    if (editor.kind === "row" && editor.contentEl) {
      editor.contentEl.style.display = editor.previousDisplay;
    }
    if (editor.kind === "featured" && editor.target) {
      editor.target.classList.remove("inline-edit-target-active");
    }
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
    panel.querySelectorAll("[name]").forEach(function (field) {
      const name = field.getAttribute("name");
      if (!name) return;
      if (name === "text") {
        payload[name] = getRichTextValue(field);
      } else if (name === "related_image") {
        const raw = String(field.value || "").trim();
        payload[name] = raw ? raw.split(";").filter(Boolean) : [];
      } else {
        payload[name] = field.value;
      }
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
    if (Object.prototype.hasOwnProperty.call(payload, "link_url")) {
      const url = String(payload.link_url || "").trim();
      if (url && !/^(\/|https?:\/\/|mailto:|tel:|#|resolveuid\/)/i.test(url)) {
        return getMessage(
          panel,
          "link",
          "Link URL must start with /, http(s)://, mailto:, tel: or #."
        );
      }
    }
    return "";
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
    if (!activeEditor || activeEditor.saving) return;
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
        sessionStorage.setItem("toast-message", message);
        if (editor.kind === "row") {
          window.location.hash = editor.id;
        }
        window.location.reload();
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

  function onClick(event) {
    const trigger = event.target.closest("[data-inline-edit-trigger]");
    if (trigger) {
      event.preventDefault();
      event.stopPropagation();
      openEditor(trigger);
      return;
    }

    const cancelButton = event.target.closest("[data-inline-edit-cancel]");
    if (
      cancelButton &&
      activeEditor &&
      activeEditor.panel.contains(cancelButton)
    ) {
      event.preventDefault();
      if (!activeEditor.saving) closeActiveEditor();
      return;
    }

    const saveButton = event.target.closest("[data-inline-edit-save]");
    if (saveButton && activeEditor && activeEditor.panel.contains(saveButton)) {
      event.preventDefault();
      saveActiveEditor();
    }
  }

  function onKeydown(event) {
    if (event.key === "Escape" && activeEditor && !activeEditor.saving) {
      closeActiveEditor();
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initialize);
  } else {
    initialize();
  }
})();
