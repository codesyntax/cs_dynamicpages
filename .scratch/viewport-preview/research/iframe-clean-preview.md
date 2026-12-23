# Clean full-page iframe preview for `dynamic-view` in Plone 6 Classic UI

**Ticket:** `.scratch/viewport-preview/issues/01-iframe-clean-preview.md`  
**Research branch:** `research/viewport-preview-iframe`  
**Date:** 2026-12-23

**Scope and method:** Inspected this repository, the installed Plone 6.1 Classic UI packages in the main worktree's `.venv` (read-only), and the locally running Plone instance over HTTP. Paths prefixed with `SP/` refer to `/home/lur/instances/dynamicpages_folder/cs_dynamicpages/.venv/lib/python3.12/site-packages/`. Installed versions relevant here: `plone.protect 5.0.5`, `Products.CMFPlone 6.1.4`, `plonetheme.barceloneta 3.3.3`, `plone.app.layout 5.0.3`, `plone.restapi 9.15.4`, `plone.staticresources 2.3.5`.

## Short answer

- **A same-origin iframe works out of the box in Plone 6.1 Classic UI.** `plone.protect` sets `X-Frame-Options: SAMEORIGIN` on HTML responses by default (`SP/plone/protect/auto.py:47,139-140`); there is no `Content-Security-Policy` / `frame-ancestors` header in Plone core. Observed on the running Classic site: `curl -D - http://localhost:8080/Plone` returns `X-Frame-Options: SAMEORIGIN`, `Content-Type: text/html;charset=utf-8` and no CSP header. Do not weaken this global header; only ensure any external reverse proxy does not add `DENY` or CSP `frame-ancestors 'none'`.
- **Use the current page path and a dedicated clean-preview query parameter**, e.g. the current URL with the hash and transient editor params removed plus `?preview=1` (namespaced `?cs_preview=1` is safer against collisions). Definitely remove `inline_edit` (auto-opens the inline editor) and the hash. Do not use `?ajax_load=1`: it switches to the AJAX/partial template and bypasses the Barceloneta theme, i.e. no site header/footer. Do not rely on `disable_border`/`disable_toolbar`: in Plone 6 they only affect the legacy `@@plone/showToolbar()` helper (content menus), not the `plone.toolbar` viewlet itself.
- **Add a server-side body class (recommended: a distinct `iframe-preview` class) and hide UI with CSS**; keep clean-preview separate from the existing client-side `preview-mode` toggle while following its existing edit-UI hiding conventions. CSS must hide:
  - local dynamic-pages edit UI: `.edit-options` (add-row buttons, row/featured edit controls, tags), `.admin-bar-container` (bottom bar with Edit Mode/Inline edit switches), `.offcanvas` (add-row and inline-edit), `.modal` / `.modal-backdrop` (delete, unsaved, template, template-preview modals), `.toast-container`;
  - Barceloneta/Plone editor chrome: `#portal-toolbar` (theme placeholder), `#edit-bar` (source toolbar section), `#edit-zone` (fixed `.pat-toolbar` DOM), and reset the body padding added by `body.plone-toolbar-left`, `body.plone-toolbar-top` and their expanded variants.
- **Optionally, and preferably, suppress edit-only markup server-side** (template conditions on `view.can_edit`) so the iframe does not render hidden admin bars/modals/offcanvas, does not load the SortableJS CDN script, and does not initialise edit-only JS. Guard `toast-handler.js` too: it reads/deletes `sessionStorage["toast-message"]` on every page, and same-origin iframes share origin storage.
- **No existing Plone device/viewport iframe preview pattern was found.** Closest primitives are `ajax_load=1` (partial page, not suitable for full page), Bootstrap 5 modals/offcanvas and `pat-plone-modal` (AJAX modal, not viewport iframe), and the repo's existing template-preview modal (`templates.js`), which is a DOM snippet preview, not an iframe/device simulation.

---

## 1. Same-origin iframe: headers, CSP and cookies

### 1.1 Plone's default clickjacking header

In `plone.protect`:

- `X_FRAME_OPTIONS = os.environ.get("PLONE_X_FRAME_OPTIONS", "SAMEORIGIN")` (`SP/plone/protect/auto.py:47`).
- `ProtectTransform.transformIterable()` sets the response header before doing CSRF work whenever the header is not already set:
  ```python
  if X_FRAME_OPTIONS and not self.request.response.getHeader("X-Frame-Options"):
      self.request.response.setHeader("X-Frame-Options", X_FRAME_OPTIONS)
  ```
  (`SP/plone/protect/auto.py:139-140`).

The packaged documentation confirms this is the default clickjacking protection: “`plone.protect` will set the `X-Frame-Options` value to `SAMEORIGIN`” and can be customised per response, at the proxy, or globally via `PLONE_X_FRAME_OPTIONS`; setting it to an empty string disables it (`SP/plone_protect-5.0.5.dist-info/METADATA:252-270`).

Consequences:

- A same-origin iframe (same scheme, host and port as the top-level Classic UI page) is allowed by `SAMEORIGIN`.
- Cross-origin embedding (for example a Volto frontend on another origin, or switching between `localhost` and `127.0.0.1`) will be blocked by `SAMEORIGIN`. The preview iframe URL must be constructed from the current page's origin (`new URL(window.location.href)` / relative URL), not from a different host alias.
- Because the check is `not getHeader(...)`, a view or proxy can override it, but there is no reason to weaken the default for this feature.

### 1.2 CSP

A search of installed Plone/CMFPlone/Barceloneta/restapi Python/XML/ZCML sources found no `Content-Security-Policy` or `frame-ancestors` header being set. Only Playwright's docs and a highlight.js language definition mention CSP. Plone's own `HTTPCachingHeaders` viewlet only sets `Content-Type`, `Expires`, `Content-Language` (`SP/plone/app/layout/viewlets/httpheaders.py:20-30`).

Therefore:

- Plone itself imposes no CSP `frame-ancestors` restriction.
- If a deployment adds nginx/Traefik CSP, it must allow the same origin (`frame-ancestors 'self'`, or include the exact origin). A proxy-added `frame-ancestors 'none'` or `X-Frame-Options: DENY` would break the feature even though Plone's default is compatible. This is a deployment verification item, not a code change in this add-on.

### 1.3 Observed HTTP responses

On the running instance (Classic site at `/Plone`) on 2026-12-23:

```text
$ curl -sS -D - http://localhost:8080/Plone/
HTTP/1.1 200 OK
Content-Type: text/html;charset=utf-8
Expires: Sat, 1 Jan 2000 00:00:00 GMT
X-Frame-Options: SAMEORIGIN
```

The home page already renders the `dynamic-view` template and body class `template-dynamic-view` (`<body class="... template-dynamic-view ...">`); the response has `X-Frame-Options: SAMEORIGIN` and no CSP. Static CSS/JS resources also carry that header, but subresources are not framed by the iframe and load normally inside it.

### 1.4 Authentication cookies and same-origin storage

- Plone's session cookie is `__ac` (`SP/plone/session/plugins/session.py:66`) and is set with `same_site="Lax"`, `http_only=True` (`SP/plone/session/plugins/session.py:187-192`). A same-origin iframe GET is same-site/same-origin, so the authenticated editor's cookie is sent and the iframe renders as that editor (which is why edit markup would appear unless hidden/suppressed).
- Same-origin frames share origin storage (`localStorage` at minimum). The repo already stores `cs_dynamicpages.inlineEditPanelWidth` and `cs_dynamicpages.editPreference` there (`inline-edit.js:17-19,57-60,93-98`), and the planned `cs_dynamicpages.previewViewport` key will be shared with the iframe. Watch out for `toast-handler.js`: it reads and removes `sessionStorage["toast-message"]` on `DOMContentLoaded` (`toast-handler.js:4-22`); a same-origin preview frame can display the parent's edit toast or consume it unless guarded/hidden.

---

## 2. What the full page contains (Classic UI shell vs `dynamic_view.pt`)

`dynamic_view.pt` uses `metal:use-macro="context/main_template/macros/master"` and fills the `main` slot (`src/cs_dynamicpages/views/dynamic_view.pt:1-18`). The full Barceloneta page is assembled by Diazo from `main_template.pt` and the theme's `index.html`/`rules.xml`:

- Theme shell: `#content-header` (logo, search, personal/anontools), `#portal-globalnav`, `#portal-breadcrumbs`/`#viewlet-above-content`, content, portlets, `#portal-footer-wrapper` (`SP/plonetheme/barceloneta/theme/index.html:30-153`; `rules.xml:59-203`).
- Toolbar source: `main_template.pt` emits `provider:plone.toolbar` at body top (`SP/Products/CMFPlone/browser/templates/main_template.pt:45-54`). The `plone.toolbar` viewlet manager renders `toolbar.pt`, whose outer `<section id="edit-bar">` is conditional on `context_state/is_toolbar_visible`, and inside it `<div class="pat-toolbar" id="edit-zone">` (`SP/plone/app/layout/viewlets/toolbar.pt:1-18`).
- `context_state.is_toolbar_visible()` checks only the `Show Toolbar` permission (`SP/plone/app/layout/globals/context.py:225-228`). It does **not** read request params like `disable_toolbar`. Barceloneta's Diazo rules replace theme `#portal-toolbar` with source `#edit-bar` only for `.userrole-authenticated` and non-`ajax_load`, and drop `#portal-toolbar` for anonymous users (`SP/plonetheme/barceloneta/theme/rules.xml:205-213`; `index.html:31-32`).
- Toolbar placement body classes are added by `plone_layout.bodyClass()` via `_toolbar_classes()`: `plone-toolbar-left` / `plone-toolbar-top`, plus `plone-toolbar-expanded` and `plone-toolbar-left-expanded` / `plone-toolbar-top-expanded` / `*-default` depending on registry `toolbar_position` and the `plone-toolbar` cookie (`SP/plone/app/layout/globals/layout.py:115-149`).
- Barceloneta CSS makes `#edit-zone` fixed (`width: 220px` / collapsed `60px`; top bar `2.5rem`) and adds body padding:
  - `body.plone-toolbar-left { padding-left: var(--plone-toolbar-width-collapsed); }` (`SP/plonetheme/barceloneta/theme/css/barceloneta.css:13090-13127`);
  - expanded left: `padding-left: var(--plone-toolbar-width)` at `min-width: 768px` (`:13131-13145`);
  - top: `padding-left: 60px` by default, and at `min-width: 768px` `padding-top: 2.5rem; padding-left: 0` (`:13153-13179`).
  Therefore simply `display:none` on `#edit-zone` is not enough; the body padding must also be reset, otherwise the page retains a blank 60/220/40px strip.
- Content views/menus inside the toolbar use the deprecated `@@plone/showToolbar()` helper (`SP/plone/app/layout/viewlets/contentviews.pt:1-7`; `menu.pt:1-8`), which does check `disable_border`/`disable_toolbar` request params (`SP/Products/CMFPlone/browser/ploneview.py:48-54`). This is why `?disable_toolbar=1` or `?disable_border=1` may hide inner menu items but still leaves the `#edit-bar`/`#edit-zone` shell and body padding in Plone 6. Do not use these as the hiding mechanism.
- Non-toolbar personal tools: `#portal-membertools-wrapper` renders only when the user is logged in and toolbar is not visible (`SP/plone/app/layout/viewlets/membertools.pt:1-8`). For a clean editor preview it is reasonable to hide it too.

### 2.1 Portlet / other query modes

- `LayoutPolicy.have_portlets()` supports `disable_plone.leftcolumn` and `disable_plone.rightcolumn` request params (`SP/plone/app/layout/globals/layout.py:67-73,250-253`). These control portlet columns only; they do not affect the toolbar. If the current page URL already contains them, decide explicitly whether the preview should preserve them (matching current page) or strip them (always show full page including portlets). They are not required for hiding admin chrome.
- No Plone URL parameter was found that hides the Plone 6 toolbar while preserving the full theme shell. `ajax_load=1` does hide toolbar/header/footer but also removes the theme/theme shell.

---

## 3. Local `dynamic-view` edit UI inventory

All of the following is rendered server-side only when `view.can_edit` / `row.can_edit` (i.e. user has `Modify portal content`), and is present in a logged-in editor's page:

| Element / selector | Where | Notes |
|---|---|---|
| `script#sortable-js` | `dynamic_view.pt:24-28` | Loads SortableJS from `cdn.jsdelivr.net`; only needed for drag reorder. |
| `.add-row-plus-container.edit-options` (top + between rows) | `dynamic_view.pt:32-45, 316-331` | Add-row buttons opening `#addrow-offcanvasRight`. |
| Row edit toolbar `.edit-options.edit-buttons` | `dynamic_view.pt:64-187` | Drag handle, template badge, inline edit trigger, delete, move up/down, workflow dropdown. |
| Featured items toolbar `.edit-options.features-list` | `dynamic_view.pt:188-309` | Featured item dropdowns/edit/delete/move; placeholder add-featured button. |
| `.admin-bar-container.fixed-bottom` + `.rows-mangement` | `dynamic_view.pt:335-403` | Bottom admin bar: toggle `#adminBarToggle`, Save as template, Purge, `#editModeToggle` (Edit Mode switch), `#inlineEditToggle` (Inline edit switch). |
| `#addrow-offcanvasRight` | `dynamic_view.pt:404-503` | Bootstrap offcanvas for adding rows / applying templates. |
| `#inlineEditOffcanvas.inline-edit-offcanvas` | `dynamic_view.pt:506-544` | In-place editor panel, sticky header, resize handle. |
| Modals: `#inlineEditUnsavedModal`, `#deleteElementModal`, `#templateModal`, `#previewTemplateModal` | `dynamic_view.pt:546-587, 589-626, 656-707, 710-749` | All inside the `view/can_edit` block; `#previewTemplateModal` is the template preview modal (not iframe viewport preview). |
| `.toast-container` / `#liveToast` | `dynamic_view.pt:632-653` | Notification toast; shared `toast-handler.js` may show it. |
| Inline scripts | `dynamic_view.pt:627-631` | Bootstrap tooltip init; only inside edit-can-edit block (plus head bundle scripts). |

Existing CSS/JS interactions:

- `body.template-dynamic-view.can_edit` groups most dynamic-page CSS (`dynamicpageview.css:5-253`).
- Row background/padding styling applies only when `body.template-dynamic-view.can_edit:not(.preview-mode):not(:has(.modal.show .dynamic-row))` (`dynamicpageview.css:6-26`). In clean preview this row-edit styling must also be off.
- `preview-mode` currently hides `.edit-options` only inside `body.template-dynamic-view.can_edit` (`dynamicpageview.css:107-115`) and hides `.inline-edit-trigger` (`inline-edit.css:186-188`). It does **not** hide `.admin-bar-container`, offcanvas, modals, toast, or Plone toolbar.
- `preview-mode` is a client-side state toggled by `#editModeToggle` (`editmode-toggle.js:19-28`) and by inline-editing open/close (`inline-edit.js:112-116,1151,1229`). It is not added server-side on initial load (`editmode-toggle.js:16-17` is commented out), so a freshly loaded iframe has no `preview-mode` class unless something adds it.
- Edit-only JS guards check `body.template-dynamic-view` and `body.can_edit`: `editmode-toggle.js:9-14`, `inline-edit.js:306-312`, `delete-row.js:16-21`, `reorder-rows.js:14-19`, `purge.js:10-15`. `templates.js`, `toast-handler.js`, `add-row-position.js` have no such guard; they bind/query by element or storage.
- `inline_edit` is consumed on page load by `consumeAutoEditTarget()` / `openAutoEditor()`: it reads `URLSearchParams("inline_edit")`, removes it with `history.replaceState`, and opens the inline editor (`inline-edit.js:189-213`). Add-row redirects deliberately create `?inline_edit=<id>#<id>` (`dynamic_page_folder_view.py:80-89`), so this parameter must not be copied to the preview iframe URL.
- `templates.js`'s existing template-preview modal already removes editing elements from a fetched snippet using `.edit-options, .rows-mangement, .offcanvas, .modal, script, .toast-container` (`templates.js:166-171`), but only from the extracted `main#dynamic_pages_content`; it is not an iframe preview and does not address Plone chrome/theme.

---

## 4. Is there an existing Plone device/viewport/iframe preview pattern?

No built-in Classic UI device/viewport preview or iframe wrapper was found in `Products.CMFPlone`, `plone.app.layout`, or `plonetheme.barceloneta`:

- Searches for `iframe`, `viewport` and device preview in those packages only found TinyMCE embedded-content CSS/JS (`iframe` support in editor content).
- `pat-plone-modal` / Bootstrap modals are used for dialogs and AJAX-loaded snippets (`body data-pat-plone-modal`; login/contact links), not for viewport-sized iframe previews.
- Plone's `ajax_load=1` mechanism (`Products/CMFPlone/browser/main_template.py:15-20`; `ajax_main_template.pt:25-54`; Barceloneta `rules.xml:12`) renders only the content-area AJAX template and disables Diazo theming. Verified live: `/Plone?ajax_load=1` returns a small partial document (~1.3 KB vs ~14 KB for the themed page) with body class `ajax_load` and none of the themed header/footer/navigation. It is therefore **not** suitable for the requirement “full page including header/footer”.
- The closest repo precedent is the template-snippet cleanup in `templates.js:126-180` (DOM manipulation, no iframe) and existing Bootstrap offcanvas/modal usage. There is no ready-made Plone iframe preview component to reuse; implementation should build the modal/iframe overlay using existing Bootstrap patterns (ticket 04) and the clean-preview mechanism described below.

---

## 5. Recommended iframe URL construction

Build the URL from the *current* Classic UI page URL so it stays on the same origin and preserves the active view/path:

```js
const url = new URL(window.location.href);
url.hash = "";
url.searchParams.delete("inline_edit");          // would auto-open inline editor
url.searchParams.delete("inline_edit_refresh");  // cache-buster from inline save refresh
url.searchParams.delete("ajax_load");            // partial template, no theme shell
url.searchParams.delete("disable_border");       // legacy content-menu helper only
url.searchParams.delete("disable_toolbar");
url.searchParams.delete("enable_border");
url.searchParams.delete("enable_toolbar");
url.searchParams.set("preview", "1");            // or a namespaced key like cs_preview=1
iframe.src = url.toString();
```

Decisions per URL component:

| Component | Recommendation | Reason |
|---|---|---|
| Path | Keep `window.location.pathname` exactly | Preserves current language root, folder path, and explicit `/dynamic-view` vs default view; do not canonicalise to `portal_url`. |
| Other query params | Preserve by default, except known transient ones above | Query params may affect content; only remove editor-only/transient parameters. `disable_plone.leftcolumn` / `disable_plone.rightcolumn` are the only portlet-hiding params (`layout.py:71-73`) — strip them if the preview must always include all portlet columns, otherwise preserve to match current page. |
| `inline_edit` | Remove | Otherwise `inline-edit.js:189-213` auto-opens the editor and removes it from the hash/history; the preview is meant to be read-only clean. |
| `inline_edit_refresh` | Remove | Only a cache-buster used by post-save refresh (`inline-edit.js:1319-1321`); meaningless/harmful in a fresh preview. |
| Hash (`#anchor`) | Remove (`url.hash = ""`) | Prevents unwanted scroll/overlay state and matches the ticket requirement; add-row redirect includes `#<id>` (`dynamic_page_folder_view.py:88`). |
| `ajax_load` | Remove | Switching to `ajax_main_template` drops header/footer/theme. |
| `disable_border` / `disable_toolbar` / `enable_*` | Remove / ignore | Only affects `@@plone/showToolbar()` (content views); cannot hide `#edit-zone`/body padding. |
| `preview=1` | Add (server-side signal) | Used by body-class adapter/template to enter clean-preview state. Namespaced `cs_preview` is safe against future third-party collisions if preferred. |

If the parent page is on `http://host:port/Plone/...`, `new URL(window.location.href)` guarantees the iframe is same-origin, matching `X-Frame-Options: SAMEORIGIN`. Do not use `document.body.dataset.portalUrl` as the iframe base if it could differ from the current top-level origin; relative URL/current URL is safer.

---

## 6. Recommended clean-preview hiding mechanism and file changes

### 6.1 Body class: dedicated `iframe-preview` (server-side)

In `src/cs_dynamicpages/browser/body_class.py`, extend `DynamicViewFolderClasses.get_classes()` so a preview request on a `DynamicView` adds a distinct body class, for example `iframe-preview`:

```python
def get_classes(self, template, view):
    if isinstance(view, DynamicView):
        classes = []
        is_preview = self.request.get("preview") == "1"  # match URL builder
        if is_preview:
            classes.append("iframe-preview")
        elif api.user.has_permission("Modify portal content", obj=self.context):
            classes.append("can_edit")
        return classes
    return []
```

Notes:

- Keeping `iframe-preview` distinct from the existing client-side `preview-mode` avoids changing the behavior of the Edit Mode switch on the normal page and avoids the iframe's JS accidentally toggling the clean state. If a minimal diff is preferred, `preview-mode` can be added as an additional class, but CSS for admin bar/toolbar hide must still be scoped to the preview-only class (`iframe-preview`), and the existing `.preview-mode .edit-options` selector is nested under `.can_edit` (`dynamicpageview.css:5,107`), so it is brittle when `can_edit` is omitted.
- Omitting `can_edit` during clean preview is intentional: all edit-only JS guards then early-return (`editmode-toggle.js`, `inline-edit.js`, `delete-row.js`, `reorder-rows.js`, `purge.js`). Still add the explicit CSS hide rules below independent of `.can_edit`, because server-side template suppression should not be the only protection if a custom view/template keeps edit markup.

### 6.2 CSS changes (existing bundles are loaded globally)

`dynamicpageview.css` and `inline-edit.css` are registered in `plone.bundles/cs_dynamicpages.dynamicpagerow_edit` / `cs_dynamicpages.inline_edit` with `enabled=True` and empty `expression` (`profiles/default/registry/dynamic_bundle.xml`), so they are served on the dynamic page (and observed on `/Plone` head) without needing a new bundle just for this CSS. Recommended additions (can live in `dynamicpageview.css` or a small dedicated bundle if ticket 04 prefers):

```css
body.template-dynamic-view.iframe-preview .edit-options,
body.template-dynamic-view.iframe-preview .admin-bar-container,
body.template-dynamic-view.iframe-preview .offcanvas,
body.template-dynamic-view.iframe-preview .modal,
body.template-dynamic-view.iframe-preview .modal-backdrop,
body.template-dynamic-view.iframe-preview .toast-container,
body.template-dynamic-view.iframe-preview .inline-edit-resize-handle,
body.template-dynamic-view.iframe-preview .inline-edit-trigger {
  display: none !important;
}

/* Hide Plone Classic UI toolbar chrome in all theme/no-theme forms. */
body.iframe-preview #portal-toolbar,
body.iframe-preview #edit-bar,
body.iframe-preview #edit-zone,
body.iframe-preview #portal-membertools-wrapper {
  display: none !important;
}

/* Neutralize toolbar-side/top padding from Barceloneta and any inline-edit dock padding. */
body.iframe-preview,
body.iframe-preview.plone-toolbar-left,
body.iframe-preview.plone-toolbar-top,
body.iframe-preview.plone-toolbar-left.plone-toolbar-left-expanded,
body.iframe-preview.plone-toolbar-top.plone-toolbar-top-expanded,
body.iframe-preview.inline-edit-docked {
  padding-left: 0 !important;
  padding-top: 0 !important;
  padding-right: 0 !important;
}
```

Also update the existing row-styling guard in `dynamicpageview.css:6` to include the new class, so clean preview rows do not get the grey/edit padding/box-shadow treatment (`body.template-dynamic-view.can_edit:not(.preview-mode):not(.iframe-preview):...`), and if reusing existing selectors, add `iframe-preview` alongside `.preview-mode` in `dynamicpageview.css:107` and `inline-edit.css:186`. The explicit snippet above also covers the case where `can_edit` is omitted.

Why all three toolbar selectors: with Diazo active, Barceloneta replaces theme `#portal-toolbar` with source `#edit-bar` (`rules.xml:205-209`), while the inner fixed element is `#edit-zone` (`toolbar.pt:14-18`); with theme disabled/exception pages `#edit-bar` may exist directly. Hiding all three plus resetting all toolbar mode padding is robust.

### 6.3 Optional/recommended server-side suppression in `dynamic_view.py` / `dynamic_view.pt`

Add a helper to `DynamicView` (`src/cs_dynamicpages/views/dynamic_view.py`):

```python
def is_clean_preview(self):
    return self.request.get("preview") == "1"
```

Then in `src/cs_dynamicpages/views/dynamic_view.pt` guard edit-only blocks so they are not emitted at all in clean preview:

- Sortable CDN script (`:24-28`): condition `python:view.can_edit() and not view.is_clean_preview()`.
- Top/bottom add-row plus containers and row/featured edit-option wrappers (`:32-45`, `:64-187`, `:188-309`, `:316-331`): combine `row.can_edit()`/`view.can_edit()` with `not view.is_clean_preview()`.
- The entire `view/can_edit` block containing admin bar, offcanvas, modals, toast, and inline scripts (`:335-750`): condition `python:view.can_edit() and not view.is_clean_preview()`.
- `data-csrf-token` on `main` (`:15-17`) is harmless but not needed by a read-only preview; leaving it avoids unrelated template churn.

This removes hidden DOM and avoids client-side initialization/hidden controls; CSS still provides defense in depth and handles any custom templates that don't suppress markup.

### 6.4 JS / bundle considerations

- Do not rely on client-side JS to add the preview class before paint; it can flash the admin bar/toolbar and depends on script timing. Server-side body class + CSS is deterministic.
- If `can_edit` is omitted in preview (recommended), most edit scripts return early. Still guard `toast-handler.js` (or hide `.toast-container` plus skip when `body.iframe-preview`) so it does not display/consume `sessionStorage["toast-message"]`; `templates.js` and `add-row-position.js` are safe but will no-op when their markup is suppressed.
- If `dynamic_view.pt` is not suppressed and `can_edit` is kept, add an explicit early return in edit-only scripts (`document.body.classList.contains("iframe-preview")`) and guard `toast-handler.js`.
- Resource loading inside the iframe is same-origin: CSS/JS bundles, images (`portal_url`/`resolveuid`/`@@images`), fonts, and AJAX endpoints use the same host and session cookies. `dynamic_view.pt` exposes `data-portal-url` on `<html>` (`:6`), and body exposes `data-base-url`/`data-portal-url`; relative URLs resolve against the iframe's current path. Only the SortableJS CDN script is third-party; suppress it in clean preview to avoid a network dependency and unnecessary script.
- `inline-edit.js` uses `window.matchMedia("(min-width: 992px)")` and `window.innerWidth` (`inline-edit.js:24,32-38`); inside the iframe those reflect the iframe viewport, which is consistent with using the iframe for real responsive media queries. For clean preview the editor is dormant/suppressed anyway.

---

## 7. Verification checklist for the implementation

- HTTP header check (same-origin, authenticated and anonymous): `X-Frame-Options: SAMEORIGIN`, no unexpected CSP `frame-ancestors`; test in deployment/proxy if present.
- Functional test: `dynamic-view?preview=1` response body has `iframe-preview` body class and does not expose `.admin-bar-container`, `#adminBarToggle`, `id="inlineEditOffcanvas"`, `id="inlineEditUnsavedModal"`, edit triggers/modals (if template suppression applied); regular `dynamic-view` still has them.
- Browser/Playwright: open preview on a page whose URL contains `#fragment` and `?inline_edit=...`; verify iframe `src` has neither hash nor `inline_edit`, retains path and unrelated query params, has same origin, and renders header/footer/content.
- Visual check at the iframe's 1280px and 390px widths: no Plone toolbar/side padding, no local admin bar, no edit options, no offcanvas/modals/toast; editors with `Show Toolbar` permission and left/top/expanded toolbar cookie all clean.
- Check localStorage sharing (`cs_dynamicpages.previewViewport`), toast behavior, and clicking links inside the iframe (navigation behavior belongs to ticket 02).

---

## 8. Open questions

1. **Preview query parameter name:** `?preview=1` is straightforward, but `?cs_preview=1` (or `preview=clean`) reduces collision risk with other add-ons; ticket 04 should fix the exact name and accept only the documented value.
2. **Should the preview hide Plone personal tools/member tools and status messages?** The ticket names admin bar, edit options, offcanvas, modals and Plone toolbar; `#portal-membertools-wrapper` and `#global_statusmessage` are adjacent editor chrome. Decide the exact “clean full page” boundary (keep header/nav/footer/search per map).
3. **Should URL portlet params (`disable_plone.leftcolumn/rightcolumn`) be preserved or stripped?** Current recommendation is preserve by default and strip only if the product wants portlets always visible; confirm with UX ticket 03.
4. **Template suppression scope:** whether to suppress edit markup server-side in this iteration (clean DOM/no Sortable CDN) or ship CSS-only first. Server-side suppression is preferable for performance/testability but touches more conditions in `dynamic_view.pt`.
5. **Deployment CSP/proxy:** confirm no production proxy adds `X-Frame-Options: DENY` or CSP `frame-ancestors 'none'`; not controllable from this repo.
