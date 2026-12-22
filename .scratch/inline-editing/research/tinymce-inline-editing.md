# TinyMCE inline editing for the `text` rich text field in Plone 6 Classic UI

## Question

Nola integra daiteke TinyMCE edizio in-place `text` rich text eremuetarako Plone 6 Classic UI-n?

Investigate:

- How TinyMCE / `pat-tinymce` is initialized in Plone 6.1 Classic UI, and whether inline (`contenteditable`) mode is supported.
- How to read and serialize safe HTML content, and how to reuse `plone.richtext` / `text/output` sanitization and XSS implications.
- Loading/performance/customization constraints (editor configuration, toolbar, i18n).
- Primary sources: Plone 6 documentation, the installed `Products.CMFPlone` / `plone.app.z3cform` / `plone.classicui` TinyMCE source in `.venv`, and this repo's templates.

## Short answer

Yes. TinyMCE 7 (used by Plone 6.1 Classic UI) supports inline mode via `inline: true`, and Plone's `pat-tinymce` pattern already implements a textarea-backed inline mode: it creates a sibling contenteditable `<div>` from a hidden `<textarea>`, initializes TinyMCE on it, and syncs content back to the textarea. Plone exposes this through the site-wide `plone.inline` TinyMCE control-panel setting.

However, Plone 6.1 Classic UI only wires TinyMCE onto z3cform rich-text widgets (edit/add forms). It does not ship an in-place editing mode for frontend content views. For `cs_dynamicpages`, the practical route is to reuse the existing `pat-tinymce` pattern/configuration per editable row/featured object, override `inline: true` per instance (not globally), read raw HTML for editing, write raw HTML via the REST API, and keep server-side `safe_html` as the authoritative sanitizer.

I could not find official Plone 6 documentation describing `plone.inline` or a frontend in-place editing integration; that option exists in source (`ITinyMCELayoutSchema` and `pattern_settings.tinymce()`). Official TinyMCE documentation does document inline mode.

---

## 1. How TinyMCE / `pat-tinymce` is initialized in Plone 6.1 Classic UI

### 1.1 Where the Classic UI pieces live

- `plone.classicui` is only the Classic UI distribution wrapper in this environment; its `classic` profile base lists `plone.app.contenttypes:default` and `plonetheme.barceloneta:default` (`SP/plone/classicui/distributions/classic/profiles.json:1-8`). It contains no TinyMCE code itself.
- TinyMCE settings live in `Products.CMFPlone` and the `ITinyMCESchema` interface in `plone.base.interfaces.controlpanel` (`SP/plone/base/interfaces/controlpanel.py:345-773`).
- The rich-text z3cform widget comes from `plone.app.z3cform` (`RichTextWidget`), built on `plone.app.textfield`'s `RichTextWidget` (`SP/plone/app/z3cform/widgets/richtext.py:39-159`).
- The JavaScript pattern (`pat-tinymce`) and TinyMCE/TinyMCE-i18n chunks are in `plone.staticresources`' `bundle-plone` bundle. The built JS is source-mapped, and the original mockup sources are included in `sourcesContent` of the `.map` files.

### 1.2 Field and widget rendering path

1. `plone.richtext` is the standard `plone.app.contenttypes` behavior (`SP/plone/app/contenttypes/behaviors/configure.zcml:53-62`). It defines:
   - `text = RichTextField(title=_("Text"), required=False)` (`SP/plone/app/contenttypes/behaviors/richtext.py:22-30`),
   - widget `RichTextFieldWidget` from `plone.app.z3cform` (line 28),
   - `model.primary("text")` and `searchable("text")` (lines 29-30).
   This is exactly the behavior enabled on `DynamicPageRow` and `DynamicPageRowFeatured`:
   - `src/cs_dynamicpages/profiles/default/types/DynamicPageRow.xml:61`
   - `src/cs_dynamicpages/profiles/default/types/DynamicPageRowFeatured.xml:50`
2. `RichTextWidgetBase.richtext_value` renders `value.raw` (with `remove_invalid_xml_characters`) into a `<textarea>` (`SP/plone/app/z3cform/widgets/richtext.py:39-42`; template `SP/plone/app/z3cform/templates/richtext_input.pt:1-11`).
3. The pattern name is obtained dynamically from the user's WYSIWYG editor preference; for TinyMCE it is `"tinymce"` (`SP/plone/app/z3cform/widgets/richtext.py:53-59`; `plone.app.z3cform` registers the `tinymce` renderer at `SP/plone/app/z3cform/widgets.zcml:461-463`).
4. The widget's `pattern_options` are loaded from the `pattern_settings` adapter's `tinymce()` method (`SP/plone/app/z3cform/widgets/richtext.py:23-36, 61-66`). `PatternFormElement.attributes` serializes those options to `data-pat-tinymce` and adds the class `pat-tinymce` (`SP/plone/app/z3cform/widgets/base.py:72-128`; class prefix `pat-` at line 75; `data-...` at lines 118-120; `addClass(...)` at lines 124-127).
5. If more than one MIME type is allowed, the widget renders a `pat-textareamimetypeselector` select and puts the TinyMCE pattern/options inside `data-pat-textareamimetypeselector` JSON instead (`SP/plone/app/z3cform/widgets/richtext.py:90-150`). For the default markup configuration only `text/html` is allowed, so the textarea gets `pat-tinymce` directly (tests confirm this: `SP/plone/app/z3cform/tests/test_widgets.py:2206-2223`).

### 1.3 What the server sends in `data-pat-tinymce`

`PatternSettingsAdapter.tinymce()` in `Products.CMFPlone` builds the JSON payload (`SP/Products/CMFPlone/patterns/settings.py:102-174`). It includes:

- `inline`: the global `settings.inline` boolean (line 162),
- `tiny`: the TinyMCE config from `TinyMCESettingsGenerator.get_tiny_config()` (line 163),
- `base_url`, `imageTypes`, `imageScales`, `pictureVariants`, `imageCaptioningEnabled`,
- `linkAttribute: "UID"`, `prependToUrl: "{site_path}/resolveuid/"`, `prependToScalePart: "/@@images/image/"`,
- `relatedItems`: contentbrowser options (`vocabularyUrl` for `@@getVocabulary?name=plone.app.vocabularies.Catalog`, etc.),
- `upload`: portal URL, current path, initial folder UID, `relativePath: "@@fileUpload"`, etc. (lines 150-173).

Note: `@@plone_patterns_settings` (used on `<body>` in `Products/CMFPlone/browser/templates/main_template.pt:45-52`) only calls `IPatternsSettings.__call__()` adapters. `PatternSettingsAdapter.__call__()` adds `mark_special_links` and `structure_updater` only (`SP/Products/CMFPlone/patterns/settings.py:34-43`); `tinymce()` is not part of `__call__()`. Therefore `data-pat-tinymce` is not globally present on the `<body>`; it is emitted per rich-text widget via `get_tinymce_options()` / `pattern_settings.tinymce()`. An in-place editor on the dynamic view must obtain that JSON per object itself (e.g. from a view helper calling the same adapter/generator).

### 1.4 How `pat-tinymce` bootstraps in the browser

- `plone.staticresources` registers the `plone` bundle as enabled with `jscompilation = ++plone++static/bundle-plone/bundle.min.js`, `load_async=False`, `load_defer=False` (`SP/plone/staticresources/profiles/default/registry/bundles.xml:4-12`). `Products.CMFPlone/resources/browser/resource.py:93-182` turns enabled bundles into script tags; the `plone` bundle is therefore loaded normally on Classic UI pages.
- The `plone` bundle entry source `patterns.js` (source map `SP/plone/staticresources/static/bundle-plone/chunks/94174.33aadf3b28de1ec28d3d.min.js.map`, source `@plone/mockup/src/patterns.js`) imports `./pat/tinymce/tinymce` (line 44) and calls `registry.init()` (line 73). `registry.init()` scans `document.body` on DOM ready (`registry.js` in the same source map, lines 63-73).
- `@plone/mockup/src/pat/tinymce/tinymce.js` (same source map) defines a Patternslib pattern with:
  - `name: "tinymce"`, `trigger: ".pat-tinymce"`, `parser: "mockup"` (lines 4-7),
  - default `inline: false` (line 118),
  - `init()` dynamically imports `./tinymce--implementation` (line 121) and instantiates it with `this.el` (the textarea) and `this.options` (lines 120-124).
- Because the implementation import is dynamic, the heavy TinyMCE code is only loaded when a `.pat-tinymce` element actually exists and its pattern initializes.

---

## 2. Inline (`contenteditable`) mode: supported, with important constraints

### 2.1 Support in TinyMCE and Plone

- TinyMCE itself supports inline editing with `inline: true`; in inline mode it edits within the selected block element rather than replacing it with an iframe, stays hidden until content is selected, and uses the page's CSS (TinyMCE docs: `https://www.tiny.cloud/docs/tinymce/latest/inline-editor-options/#inline` and `https://www.tiny.cloud/docs/tinymce/latest/use-tinymce-inline/`). TinyMCE notes inline mode does not initialize directly on a `<textarea>` (inline-editor-options page).
- Plone exposes `inline = schema.Bool(title=_("Run TinyMCE in inline mode."), default=False)` in `ITinyMCELayoutSchema` (`SP/plone/base/interfaces/controlpanel.py:369-378`), shown in the TinyMCE control panel under Layout (`SP/Products/CMFPlone/controlpanel/browser/tinymce.py:28-46`). It is passed as `"inline": settings.inline` in `data-pat-tinymce` (`SP/Products/CMFPlone/patterns/settings.py:162`).
- Plone's `pat-tinymce` implementation handles inline mode explicitly (`@plone/mockup/src/pat/tinymce/tinymce--implementation.js` in source map `SP/plone/staticresources/static/bundle-plone/chunks/75010.7de5abd841e0518c6dee.min.js.map`):
  - When `this.options.inline === true`, it sets `tinyOptions.inline = true` and `tinyOptions.toolbar_mode = "scrolling"` (lines 149-152).
  - It uses selector `#<id>-editable` for inline mode (line 153-154), so it creates a separate editable `div` after the textarea:
    `this.$el.after('<div id="' + this.tinyId + '">' + this.$el.val() + "</div>"); this.$el.hide();` (lines 207-212).
  - TinyMCE 7 options are set: `skin = false`, `promotion = false`, `license_key = "gpl"` (lines 155-161). The comment explicitly notes TinyMCE 7 requires `license_key: "gpl"`.
  - The `setup` callback registers a custom `inserttable` menu button and listens for `change`, setting `this.el.value = editor.getContent()` and dispatching a `change` event for `pat-validation` (lines 168-197).
  - `destroy()` for inline mode writes `this.tiny.getContent()` back into the hidden textarea, removes the editable div, and shows the textarea again (lines 362-369).

So inline mode is fully supported by Plone's TinyMCE integration, but only via the global `plone.inline` option on textarea-based widgets, or by passing `inline: true` in per-instance pattern options.

### 2.2 Inline behavior caveats for explicit Save/Cancel

- `pat-tinymce` has no Save/Cancel concept. In inline mode it creates the editable div from the textarea's value, syncs the editor content to the hidden textarea on `change`, and on `destroy()` copies the editor content back to the textarea (implementation lines 189-196 and 362-369).
- For an explicit Save/Cancel UX:
  - On Save, read `editor.getContent()` from the TinyMCE API (or from the synced textarea) and send it to the backend.
  - On Cancel, do not rely on `pattern.destroy()` blindly if it would copy content back; instead restore the original rendered HTML/raw value or call TinyMCE `destroy()`/remove the editor without persisting, then remove the editable div and show/restore the original markup.
- The pattern instance is created asynchronously (`tinymce.js:120-124` awaits `instance.init()`; Patternslib's `Base` stores the pattern only after `await this.init` in `base.js:48-68` of the same source map). If triggering it dynamically via `registry.scan(el)` (`registry.js:153-214`), wait for `init` or the pattern data to be available before accessing `$el.data("pattern-tinymce")` / `instance.tiny`.
- The global control panel `plone.inline = True` would make every TinyMCE rich-text widget on every edit form inline. For a frontend in-place editing feature, do not toggle the global setting; supply `inline: true` in the per-instance options instead (pattern options are parsed from the element's `data-pat-tinymce`, `tinymce.js:7, 15-18` via `mockupParser`, and defaults are deep-merged in `base.js:58`).

---

## 3. Safe HTML: reading, serialization, sanitization, XSS implications

### 3.1 `RichTextValue`: raw vs output

- `RichText` field defaults: `default_mime_type = "text/html"` and `output_mime_type = "text/x-html-safe"` (`SP/plone/app/textfield/__init__.py:16-37`; interface docs `SP/plone/app/textfield/interfaces.py:10-28`).
- A stored value is a `RichTextValue` with:
  - `raw`: the original stored HTML/text (untransformed),
  - `output`: transformed for the current site (`value.py:88-91`),
  - `output_relative_to(context)`: transformed using a specific context (needed when resolving relative URLs/links/images), `value.py:93-117`.
- `output_relative_to()` returns `raw` unchanged if `mimeType == outputMimeType`; otherwise it invokes the `ITransformer` adapter, which calls `portal_transforms.convertTo(outputMimeType, raw, ...)` (`SP/plone/app/textfield/transform.py:17-80`).

### 3.2 The `text/html` -> `text/x-html-safe` transform chain

- `safe_html` is registered as a transform `text/html` -> `text/x-html-safe` (`SP/Products/PortalTransforms/transforms/safe_html.py:117-119`; registered by `Products/PortalTransforms/transforms/__init__.py:21-25, 72-74`).
- `plone.outputfilters` registers a transform policy requiring `html_to_plone_outputfilters_html` for target `text/x-html-safe` (`SP/plone/outputfilters/setuphandlers.py:37-40, 55-62`). `html_to_plone_outputfilters_html` applies `IFilter` adapters (resolveuid links, image scales/captions via `plone.outputfilters.filters.resolveuid_and_caption`), then the chain returns to `text/html` via `plone_outputfilters_html_to_html` and finally passes through `safe_html` (`SP/plone/outputfilters/transforms/html_to_plone_outputfilters_html.py:9-34`; `plone_outputfilters_html_to_html.py:5-26`; `TransformEngine.py:161-186, 336-393`).
- Consequence: `text/output` is not merely the stored HTML. It has been output-filtered (e.g. `resolveuid/...` rewritten to URLs, image captions/scale URLs injected) and then sanitized.

### 3.3 Sanitization settings and XSS boundary

`safe_html` uses `lxml_html_clean.Cleaner` with the site's `IFilterSchema` registry values (`SP/Products/PortalTransforms/transforms/safe_html.py:146-227`; schema `SP/plone/base/interfaces/controlpanel.py:200-342`):

- `disable_filtering` default `False`; if `True`, `SafeHTML.convert` returns the original input unchanged (`safe_html.py:146-157`).
- `nasty_tags` default `["style", "object", "embed", "applet", "script", "meta"]` (`controlpanel.py:215-226`).
- `valid_tags` is an allowlist (`controlpanel.py:228-324`); `custom_attributes` defaults include `style`, `controls`, `poster`, `autoplay`, `loading`, `srcset`, `sizes`, `open` (`controlpanel.py:326-342`).
- `scrub_html` also deletes attributes whose values look like `script:`, `data:`, `expression:` (`safe_html.py:22-44, 212-227`).
- The control panel explicitly warns that editors like TinyMCE may add additional filters (`SP/Products/CMFPlone/controlpanel/browser/filter.py:10-19`).

TinyMCE's client-side filter is aligned with the server filter: `TinyMCESettingsGenerator.get_tiny_config()` computes `valid_elements` from `IFilterSchema.valid_tags`, `nasty_tags`, `custom_attributes`, and `lxml.html.defs.safe_attrs` (`SP/Products/CMFPlone/patterns/tinymce.py:178-195`). It includes `nasty_tags` in `valid_elements` specifically so TinyMCE lets them through to the editor while the backend removes them with their content (comment lines 190-191). Important limits:

- This only applies when `disable_filtering` is False (line 179).
- `other_settings` JSON is merged last (lines 197-201), so an administrator can override `valid_elements` and misconfigure client filtering; client filtering is never a security boundary anyway.
- TinyMCE documentation itself recommends `valid_elements` for restricting content but warns that allowing scripts / `*[*]` causes XSS (`https://www.tiny.cloud/docs/tinymce/latest/content-filtering/`).

### 3.4 How this repo renders `text`

All dynamic views output `text/output` with `tal:replace="structure ..."`, relying on `safe_html` + outputfilters:

- `src/cs_dynamicpages/views/text_view.pt:1-5` (`context/text/output`)
- `src/cs_dynamicpages/views/featured_view.pt:36-39` (`context/text/output`)
- `src/cs_dynamicpages/views/accordion_view.pt:35-38` (`element/text/output`)
- `src/cs_dynamicpages/views/features_view.pt:55-58` (`element/text/output`)

The official Plone templates docs also show `structure context/text/output` as the approved way to render trusted rich text, in contrast to escaped user input (`https://6.docs.plone.org/classic-ui/templates.html`, "Always escape user content").

### 3.5 REST API reading/writing implications

- `plone.restapi` serializes a `RichTextValue` using `value.output_relative_to(context)`, returning `{data, content-type, encoding}` (`SP/plone/restapi/serializer/converters.py:179-193`; `SP/plone/restapi/serializer/dxfields.py:144-148`; docs `https://6.docs.plone.org/plone.restapi/docs/source/usage/serialization.html#richtext-fields`).
  - Therefore a standard REST `GET` returns the transformed, output-filtered HTML (for the default field: `text/x-html-safe`-transformed output), not the raw stored HTML.
  - Output depends on the serialization context (test confirms context is passed: `SP/plone/restapi/tests/test_dxcontent_serializer.py:616-639`).
- On write, `RichTextFieldDeserializer` creates a `RichTextValue` from the submitted data (`html_parser.unescape(data)`) and only calls `field.validate(value)`; it does not sanitize at save time (`SP/plone/restapi/deserializer/dxfields.py:285-308`). Validation covers MIME type/max length/constraint (`SP/plone/app/textfield/__init__.py:55-69`).
  - Sanitization happens when reading/rendering through the transform chain. This means stored raw HTML should be treated as untrusted, and any code that outputs `.raw` with `structure` or injects raw into a live DOM must sanitize/escape it itself.
- `html_parser.unescape` on write converts entities (tests: `SP/plone/restapi/tests/test_dxfield_deserializer.py:296-321`). Combined with output-filter rewriting, a naive "take rendered `text/output` -> edit -> save" loop is lossy: output filters may have turned `resolveuid/...` into absolute URLs, added image scale URLs/captions, etc., and saving that becomes the new stored raw HTML. For editing, load the stored raw HTML (through a custom view/endpoint or embedded payload) and save raw HTML back; otherwise accept normalization/dirty diffs.

### 3.6 Inline-mode-specific XSS caution

`pat-tinymce` builds the inline editable node by string-concatenating the textarea value into HTML:

```js
this.$el.after('<div id="' + this.tinyId + '">' + this.$el.val() + "</div>");
```

(`@plone/mockup/src/pat/tinymce/tinymce--implementation.js:207-212`). In inline mode there is no iframe sandbox; the editor runs in the page DOM (TinyMCE docs: inline mode does not use an iframe, `https://www.tiny.cloud/docs/tinymce/latest/use-tinymce-classic`). Therefore:

- Do not feed untrusted raw HTML directly into this inline constructor path without sanitization/escaping; a malicious stored value could execute in the editor/admin page context if scripts or event handlers survive.
- Prefer rendering sanitized HTML (server-side `safe_html` output) for initial display, and when editing raw HTML, sanitize client-side or parse inertly before insertion; keep server-side filtering enabled.
- Also handle XML-invalid characters when embedding raw HTML into templates/textarea/JSON (the standard widget uses `remove_invalid_xml_characters`, `SP/plone/app/z3cform/widgets/richtext.py:39-42`).

---

## 4. Loading, performance, customization, and i18n constraints

### 4.1 Loading and performance

- The `plone` bundle is always loaded on Classic UI pages (265 KB `bundle.min.js` in this install; `bundles.xml:4-12` has no async/defer). It contains the `pat-tinymce` wrapper and all other patterns (`patterns.js:44, 73`).
- Heavy TinyMCE assets are code-split and dynamically imported only when the pattern initializes (`tinymce--implementation.js:116-132, 327-360`):
  - core `chunks/tinymce.47d92c...min.js` is ~2.4 MB in this installed package,
  - plugins `chunks/tinymce_plugins.577758...min.js` ~388 KB,
  - skin CSS (`tinymce/skins/ui/<oxide|oxide-dark>/content.css`, `skin.css`) dynamically imported based on `html[data-bs-theme]` (lines 119-125),
  - language chunk `tinymce-i18n/langs7/<lang>.js` (e.g. Basque `eu` chunk is ~16 KB).
- On a dynamic view with no `.pat-tinymce` element, Core TinyMCE is not fetched. If the inline editor is initialized on demand (user clicks Edit), the first activation pays the ~2.4 MB + plugins + language download latency. Recommendations:
  - initialize lazily on Edit (not at page load) and optionally prefetch chunks when edit mode is toggled,
  - reuse one module instance across multiple editable rows (dynamic import is cached by the browser/module loader; TinyMCE supports multiple inline editors with unique IDs),
  - note `cs_dynamicpages` bundles currently declare `depends: "plone"` and `load_async: True` (`src/cs_dynamicpages/profiles/default/registry/dynamic_bundle.xml:5-14`); any JS that triggers patterns must wait until DOM/registry initialization is ready (Patternslib `registry.init()` runs on DOM ready, `registry.js:63-73`), and `pat-tinymce` initialization itself is async.

### 4.2 Customization: TinyMCE control panel and config payload

All TinyMCE settings are registry-backed by `ITinyMCESchema` and editable at `@@tinymce-controlpanel` (`SP/Products/CMFPlone/controlpanel/browser/tinymce.py:28-46`; schema groups `plone/base/interfaces/controlpanel.py:345-773`):

- Layout group (`ITinyMCELayoutSchema`): `inline`, `resizing`, `autoresize`, `editor_width`, `editor_height`, `content_css`, header/block/inline/alignment/table style lists, `formats` JSON.
- Plugins/toolbar group (`ITinyMCEPluginSchema`): `plugins` (default includes code, fullscreen, lists, media, nonbreaking, pagebreak, preview, searchreplace, table, visualchars, wordcount; lines 576-588), `menubar`, `menu`, `templates`, `toolbar`, `custom_plugins`, `custom_buttons` (`controlpanel.py:525-687`).
- Resource types group: `contains_objects`, `image_objects`, `entity_encoding` (default `"raw"`, lines 729-749).
- Advanced group: `other_settings` JSON merged last into the TinyMCE config (lines 752-764; `patterns/tinymce.py:197-201`).

`TinyMCESettingsGenerator.get_tiny_config()` (`SP/Products/CMFPlone/patterns/tinymce.py:95-203`) assembles:

- always-on plugins `["plonelink", "ploneimage", "importcss"] + settings.plugins` (line 111),
- `toolbar`, `menubar`, `menu`, `formats`, `style_formats`, `content_css`, `entity_encoding`, `browser_spellcheck`, table options,
- theme CSS: configured `content_css` resolved against navigation-root URL, plus Barceloneta's `tinymce-content-css = /++theme++barceloneta/css/barceloneta.min.css` (`SP/plonetheme/barceloneta/theme/manifest.cfg:14`; default content_css entries `SP/plonetheme/barceloneta/profiles/default/registry/tinymce.xml:7-12`),
- `importcss_file_filter` special handling for `tinymce-formats.css` (`patterns/tinymce.py:97-106`; client turns comma-separated filters into a function in implementation lines 214-235).

Plone defaults and `pat-tinymce` handle:

- `plonelink` / `ploneimage` plugins and their `LinkModal` integration with ContentBrowser/related items and upload (implementation lines 10, 132, 38-58; `links.js` source map registers `ploneimage` and `plonelink` plugins),
- internal links/images stored with `linkAttribute: "UID"` and `prependToUrl` = `resolveuid/` (`patterns/settings.py:158-161`),
- image scales/picture variants/captioning (`patterns/settings.py:153-157`),
- `urlconverter_callback` preserving external URLs (`implementation.js:254-269`),
- TinyMCE 6+ compatibility mappings `formats` -> `styles`, `styleselect` -> `styles` (implementation lines 271-283).

Implication: to keep WYSIWYG behavior consistent with edit forms (formats, toolbar, content CSS, image/link modals, upload, filtering), reuse the server-generated `data-pat-tinymce` JSON from `pattern_settings.tinymce()` (or `TinyMCESettingsGenerator` + `PatternSettingsAdapter`) for the specific row/featured context. Initializing `tinymce.init()` from scratch would lose Plone's `plonelink`/`ploneimage` plugins, contentbrowser/link/image modal integration, upload config, and site filtering defaults unless they are reimplemented.

### 4.3 i18n

- TinyMCE's own UI language is chosen from the document language `html[lang]` (`@plone/mockup/src/core/i18n.js:12-15` in the same `94174...` source map; `tinymce--implementation.js:294-325`).
  - Hyphenated locales are converted (e.g. `pt-br` -> `pt_BR`) (lines 298-301).
  - It dynamically imports `tinymce-i18n/langs7/<lang>`; if that fails it tries a base-language/other casing fallback, then English (lines 303-323).
  - Basque `eu` is present (`chunks/28220.1a9337ca0964d0016144.min.js.map`, source `tinymce-i18n/langs7/eu.js`), so `html[lang="eu"]` gets Basque TinyMCE labels.
  - Plugins with localized extras load language chunks too: `help` loads `tinymce/plugins/help/js/i18n/keynav/<lang>.js` (implementation lines 345-349), `emoticons` loads emojis data (lines 341-344).
- Plone's custom pattern strings (`Insert`, `Cancel`, `Insert link`, etc.) use mockup's `_t` wrapper (`@plone/mockup/src/pat/tinymce/tinymce.js:34-60`). The wrapper loads the `widgets` and `plone` JS catalog domains from `data-i18ncatalogurl` (`.../plonejsi18n`) with localStorage caching (`i18n-wrapper.js:15-38`, `i18n.js:64-95`). The body `data-i18ncatalogurl` comes from `@@plone_patterns_settings` (`SP/Products/CMFPlone/patterns/view.py:24-30`).
- Any new Save/Cancel/edit-mode labels added by `cs_dynamicpages` must be translated using the project's `cs_dynamicpages` i18n domain (per repository AGENTS rules), separately from TinyMCE's own language pack.

---

## 5. Concrete implications and recommendations for `cs_dynamicpages`

1. **Reuse `pat-tinymce` rather than raw `tinymce.init()` where possible.** Generate per-object `data-pat-tinymce` JSON server-side (using `PatternSettingsAdapter.tinymce()` / `TinyMCESettingsGenerator` for the `DynamicPageRow` or `DynamicPageRowFeatured` context), override `inline: true` for the in-place instance, and initialize via a hidden `<textarea class="pat-tinymce">` + Patternslib scan, or directly via the pattern module. This keeps plonelink/ploneimage, ContentBrowser, upload, HTML filtering, formats, content CSS, dark skin, and language support aligned with standard edit forms.
2. **Do not enable the global `plone.inline` control-panel setting.** It affects all TinyMCE rich-text widgets site-wide. Use per-instance options so normal add/edit forms remain classic editors.
3. **Do not edit `text/output` and save it back naively.** The rendering path (and standard REST serializer) returns transformed HTML: output filters can rewrite `resolveuid` links/images and inject captions/scales before `safe_html`. For edit initialization use the stored `raw` HTML (custom payload/endpoint if standard REST GET only exposes output), and PATCH raw HTML back on Save. If you choose to edit `output`, document the normalization/lossiness tradeoff.
4. **Implement explicit Save/Cancel logic outside `pat-tinymce`'s sync.** Keep the original raw value; on Save read `editor.getContent()` and send the REST PATCH; on Cancel tear down/restore without copying edited content into persistence. Remember `pat-tinymce`'s own `destroy()` writes editor content back to the hidden textarea (`implementation.js:362-369`), so don't call it blindly on Cancel. After Save, re-render the row output from the server (or reload relevant HTML) so output filters/sanitization and cache/index behavior are applied.
5. **Keep `disable_filtering = False` and treat TinyMCE filtering as UX only.** Rely on server `safe_html` at `text/output`; never output `.raw` with `structure`. Do not set `other_settings.valid_elements` to a broader schema. Because inline mode runs in the live page DOM, sanitize/escape any raw HTML before inserting it into the inline editor (especially with `pat-tinymce`'s string-built editable div), and handle invalid XML characters.
6. **Performance:** initialize the editor only when the user activates editing and only for allowed rows; expect a first-use download of the ~2.4 MB TinyMCE core chunk plus plugins and language chunk; optionally prefetch on entering edit mode. Multiple row editors share the loaded core and each needs a unique ID (pat-tinymce generates one via `utils.setId`, implementation line 135).
7. **i18n:** `html[lang]` already drives TinyMCE language including `eu`; new Save/Cancel/edit controls in `cs_dynamicpages` need `cs_dynamicpages` domain translations. Reusing `pat-tinymce` keeps its Built-in mockup `widgets` translations working through `/plonejsi18n`.
8. **Server-side field whitelist / security:** combine this with the server-side field whitelist ticket so only fields enabled for the row type can be updated via the editing endpoint.

---

## Primary sources

### Plone 6 documentation

- TinyMCE customization — https://6.docs.plone.org/classic-ui/tinymce-customization.html
- Classic UI templates (safe escaping vs `structure context/text/output`) — https://6.docs.plone.org/classic-ui/templates.html
- Static resources / bundle registry — https://6.docs.plone.org/classic-ui/static-resources.html
- Backend fields (`RichText`, `text/x-html-safe`, `output_mime_type`) — https://6.docs.plone.org/backend/fields.html
- Upgrade Plone 6.0 to 6.1 (TinyMCE 5 -> 7) — https://6.docs.plone.org/backend/upgrading/version-specific-migration/upgrade-to-61.html
- plone.restapi serialization of RichText fields — https://6.docs.plone.org/plone.restapi/docs/source/usage/serialization.html

### TinyMCE documentation

- Inline editor options (`inline: true`, textarea exclusion) — https://www.tiny.cloud/docs/tinymce/latest/inline-editor-options/#inline
- Setup inline editing mode — https://www.tiny.cloud/docs/tinymce/latest/use-tinymce-inline/
- Classic vs inline modes (inline does not use an iframe) — https://www.tiny.cloud/docs/tinymce/latest/use-tinymce-classic
- Content filtering (`valid_elements`, `invalid_elements`, security warnings) — https://www.tiny.cloud/docs/tinymce/latest/content-filtering/
- Toolbar modes (`toolbar_mode`) — https://www.tiny.cloud/docs/tinymce/latest/toolbar-configuration-options

### Installed source (`.venv/lib/python3.12/site-packages/...`)

- `plone/classicui/distributions/classic/profiles.json:1-8`
- `plone/staticresources/profiles/default/registry/bundles.xml:4-12`
- `plone/staticresources/static/bundle-plone/bundle.min.js.map` and chunk source maps containing `@plone/mockup/src/patterns.js`, `@plone/mockup/src/pat/tinymce/tinymce.js`, `@plone/mockup/src/pat/tinymce/tinymce--implementation.js`, `@plone/mockup/src/pat/tinymce/js/links.js`, `@plone/mockup/src/core/i18n.js`, `@plone/mockup/src/core/i18n-wrapper.js`, `@plone/mockup/src/pat/tinymce/tinymce.scss`;
  - `chunks/94174.33aadf3b28de1ec28d3d.min.js.map`, `chunks/75010.7de5abd841e0518c6dee.min.js.map`, `chunks/22781.fe7882389390eb63c242.min.js.map`, `chunks/43923.7eb13c33f1346901f6b7.min.js.map`, `chunks/43766.0307f83da06aafdecd32.min.js.map`, `chunks/28220.1a9337ca0964d0016144.min.js.map`
- `plone/base/interfaces/controlpanel.py:200-342, 345-773`
- `plone/staticresources/profiles/default/registry/bundles.xml:4-12`
- `plonetheme/barceloneta/theme/manifest.cfg:11-16`
- `plonetheme/barceloneta/profiles/default/registry/tinymce.xml:7-12`
- `Products/CMFPlone/patterns/tinymce.py:15-203`
- `Products/CMFPlone/patterns/settings.py:34-43, 102-174`
- `Products/CMFPlone/patterns/view.py:10-42`
- `Products/CMFPlone/patterns/configure.zcml:4-27`
- `Products/CMFPlone/controlpanel/browser/tinymce.py:13-46`
- `Products/CMFPlone/controlpanel/browser/filter.py:10-19`
- `Products/CMFPlone/resources/browser/resource.py:93-182`
- `Products/CMFPlone/browser/templates/main_template.pt:37-52`
- `Products/CMFPlone/tests/test_patternsettings.py:17-33, 78-110`
- `plone/app/contenttypes/behaviors/configure.zcml:53-62`
- `plone/app/contenttypes/behaviors/richtext.py:22-30`
- `plone/app/contenttypes/tests/test_behaviors_richtext.py:60-65`
- `plone/app/z3cform/widgets/richtext.py:23-159`
- `plone/app/z3cform/widgets/base.py:72-128`
- `plone/app/z3cform/templates/richtext_input.pt:1-11`
- `plone/app/z3cform/widgets.zcml:461-463`
- `plone/app/z3cform/tests/test_widgets.py:2206-2223`
- `plone/app/textfield/__init__.py:16-69`
- `plone/app/textfield/interfaces.py:10-83, 86-114`
- `plone/app/textfield/value.py:37-137`
- `plone/app/textfield/transform.py:17-80`
- `Products/PortalTransforms/transforms/safe_html.py:22-44, 94-227`
- `Products/PortalTransforms/transforms/__init__.py:21-25, 72-74`
- `Products/PortalTransforms/TransformEngine.py:149-194, 336-393`
- `plone/outputfilters/setuphandlers.py:37-70`
- `plone/outputfilters/transforms/html_to_plone_outputfilters_html.py:9-34`
- `plone/outputfilters/transforms/plone_outputfilters_html_to_html.py:5-26`
- `plone/outputfilters/filters/resolveuid_and_caption.py:67-...` (resolveuid/caption filter)
- `plone/restapi/serializer/converters.py:179-193`
- `plone/restapi/serializer/dxfields.py:144-148`
- `plone/restapi/deserializer/dxfields.py:285-308`
- `plone/restapi/tests/test_dxcontent_serializer.py:616-639`
- `plone/restapi/tests/test_dxfield_serializer.py:202-219`
- `plone/restapi/tests/test_dxfield_deserializer.py:296-321`

### This repository

- `src/cs_dynamicpages/profiles/default/types/DynamicPageRow.xml:61`
- `src/cs_dynamicpages/profiles/default/types/DynamicPageRowFeatured.xml:50`
- `src/cs_dynamicpages/views/text_view.pt:1-5`
- `src/cs_dynamicpages/views/featured_view.pt:31-40`
- `src/cs_dynamicpages/views/accordion_view.pt:30-39`
- `src/cs_dynamicpages/views/features_view.pt:54-59`
- `src/cs_dynamicpages/views/dynamic_view.pt:36-101, 180-223` (row render and edit controls)
- `src/cs_dynamicpages/profiles/default/registry/dynamic_bundle.xml:5-14` (bundle `depends: plone`, `load_async: True`)
