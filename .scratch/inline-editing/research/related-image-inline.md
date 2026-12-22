# Research: reusing ContentBrowser / RelatedItems for inline editing of `related_image`

## Question

> Nola berrerabil daiteke lehendik dagoen ContentBrowser/RelatedItems pattern-a `related_image` RelationList eremua in-place editatzeko?

Specifically: how are widgets/patterns instantiated from JS in Plone 6.1 Classic UI, how do we obtain the selected Image's UID/relation value and PATCH `related_image`, what select/upload/max-length behaviour exists, and how do this repo's `RelatedImageFieldWidget` and `adapters/patterns.py` hook into it.

---

## Path shorthand and versions

- `REPO` = `/tmp/opencode/research-related-image-inline` (this worktree; branch `research/related-image-inline`).
- `V` = `/home/lur/instances/dynamicpages_folder/cs_dynamicpages/.venv/lib/python3.12/site-packages`.
- `CHUNKS` = `$V/plone/staticresources/static/bundle-plone/chunks`.
- Installed versions observed: `plone.app.z3cform 4.7.9`, `plone.staticresources 2.3.5` (contains `@plone/mockup 5.4.6` bundle header in `remote.min.js`), `plone.restapi 9.15.4`, `z3c.relationfield 4.0.3`.
- Mockup Svelte/JS source below is read from the **source maps embedded in the installed bundle** (the installed package ships only compiled chunks/maps). Citations name the chunk `.map` file and the embedded `webpack://…` source plus its line numbers.

---

## Findings

### 1. Plone 6.1 Classic UI: which widget/pattern is used, and how is it instantiated?

1. **Plone 6.1 replaces `RelatedItemsWidget` with `ContentBrowserWidget` / `pat-contentbrowser`.**
   - Official upgrade guide: `RelatedItemsWidget` is deprecated and the implementation now uses `ContentBrowserWidget`, introducing `pat-contentbrowser`; it is a Miller-column browser that "replaces `pat-relateditems` seamlessly" and adds keyboard navigation, multi-selection with Shift/Ctrl/Cmd, and upload to current path. Source: https://6.docs.plone.org/backend/upgrading/version-specific-migration/upgrade-to-61.html (`z3c.form and plone.app.z3cform` and `mockup new pattern pat-contentbrowser` sections).
   - The repo already selects the 6.1 widget and falls back to `RelatedItemsFieldWidget` on older Plone: `REPO/src/cs_dynamicpages/behaviors/related_image.py:24-33`.
   - `ContentBrowserWidget` has `pattern = "contentbrowser"`, `separator = ";"`, and `vocabulary_view = "@@getVocabulary"`: `V/plone/app/z3cform/widgets/contentbrowser.py:112-121`. Both `ContentBrowserFieldWidget` adapters are registered for `IRelationChoice` and `IRelationList` on `IPloneFormLayer`: `V/plone/app/z3cform/widgets.zcml:233-253`.
   - Both mockup patterns remain registered in the bundled patterns entry: `pat/contentbrowser/contentbrowser` and `pat/relateditems/relateditems` are imported in `~.../mockup/src/patterns.js:23,37` (`CHUNKS/94174.33aadf3b28de1ec28d3d.min.js.map`, embedded source `webpack://plone.staticresources/./node_modules/@plone/mockup/src/patterns.js`).

2. **The widget renders a normal text `<input>` with `data-pat-contentbrowser` JSON options.**
   - `PatternFormElement` adds class `pat-<pattern>` (`pat-contentbrowser`) and serializes the merged pattern options into `data-pat-contentbrowser` via `json.dumps(...)`: `V/plone/app/z3cform/widgets/base.py:72-84,95-122,124-128`.
   - Options are merged in this order: widget `get_pattern_options()` → widget `pattern_options` → named `IValue` multiadapter `pattern_options` → callables resolved: `V/plone/app/z3cform/widgets/base.py:95-117`.
   - Official contentbrowser doc shows the expected DOM contract (`<input type="text" class="pat-contentbrowser" data-pat-contentbrowser='{...}' value="...">`) and options: https://plone.github.io/mockup/pat/contenbrowser/ . The repo's own functional test asserts `data-pat-contentbrowser` (or `data-pat-relateditems` fallback) and verifies the `selectableTypes` JSON rendered into the page: `REPO/src/cs_dynamicpages/tests/test_behavior_related_image_functional.py:39-68`.

3. **Patternslib lifecycle and DOM contract of `pat-contentbrowser`.**
   - `contentbrowser.js` defines `parser = new Parser("contentbrowser")` with arguments such as `vocabulary-url`, `attributes`, `base-path`, `context-path`, `maximum-selection-size`, `selectable-types`, `separator`, `selection`, `upload`, `upload-add-immediately`, `upload-accepted-mimetypes`, etc.: `CHUNKS/94174.33aadf3b28de1ec28d3d.min.js.map` → `.../mockup/src/pat/contentbrowser/contentbrowser.js:9-56`.
   - The pattern class has `static name = "contentbrowser"`, `static trigger = ".pat-contentbrowser"`, and `static parser = parser`: same source `:53-56`.
   - `BasePattern` constructor parses `data-pat-contentbrowser` (and merges constructor `options`) asynchronously, stores the instance on the element as `el["pattern-contentbrowser"]` (and refuses re-instantiation if already present), then calls `init()` and fires `init.contentbrowser.patterns`: `CHUNKS/94174…min.js.map` → `.../patternslib/src/core/basepattern.js:25-100` (parser invocation `:76-91`).
   - `ArgumentParser` detects JSON options in the attribute and `JSON.parse`s them (`parser.js:6-20,318-342,404-470` in the same map); official docs and the z3c widget both use camelCase JSON keys such as `vocabularyUrl` and `maximumSelectionSize`.
   - `contentbrowser.js` `init()` hides the original input (`style.display = "none"`), ensures an `id`, inserts a `.content-browser-wrapper` immediately before the input, and mounts the Svelte `App.svelte` with `{fieldId: nodeId, ...this.options}`: `.../contentbrowser.js:58-90`.
   - `App.svelte` props/defaults include `vocabularyUrl`, `mode = "browse"`, `selectableTypes = []`, `maximumSelectionSize = -1`, `separator`, `selection = []`, `fieldId`, `upload`, `uploadAddImmediately = true`, `uploadAcceptedMimetypes`, `recentlyUsed`, etc., and copies them into the `config` store: `CHUNKS/17695.180ae4d1f22b79b01a41.min.js.map` → `webpack://plone.staticresources/App.svelte:16-44,82-115`.
   - `patterns.js` calls `registry.init()` at load; `registry.init` scans `document.body` once on document-ready, and `registry.scan(content)` finds elements matching each pattern trigger and instantiates them: `CHUNKS/94174…min.js.map` → `.../mockup/src/patterns.js:19-48,70-73` and `.../patternslib/src/core/registry.js:49-73,107-133,153-214`. It skips elements inside `<template>` or `.disable-patterns` (`registry.js:194-205`), so HTML in a `<template>` can safely be cloned and initialized later.

4. **Instantiating from JS on an inline-edit page.**
   - **Recommended reuse path:** have the server render the hidden `<input class="pat-contentbrowser" data-pat-contentbrowser="{...}" value="<existing-uid>">` (or place that markup inside `<template>` so the initial page scan ignores it; `registry.js:198-205`). For normal page-rendered markup, `registry.init()` scans it automatically.
   - For markup inserted later by JS, either call Patternslib's `registry.scan(container)` (the usual mockup pattern for dynamically inserted DOM; examples in installed mockup sources use `registry.scan(this.$el)` in `pat/structure/js/views/table.js:163`, `pat/modal/modal.js:969,1014`), or construct the registered pattern class directly: `new window.__patternslib_registry.contentbrowser(el)`. `registry.patterns` is the global `window.__patternslib_registry` object and `register()` stores the class under its pattern name (`contentbrowser`): `CHUNKS/94174…min.js.map` → `.../patternslib/src/core/registry.js:49-52,216-259`. The class is also attached under `pattern-contentbrowser` once initialized (`basepattern.js:87-89`).
   - Since the repo's bundles are plain static JS (e.g. `REPO/src/cs_dynamicpages/profiles/default/registry/dynamic_bundle.xml:5-15`, `jscompilation ++plone++cs_dynamicpages.edit/edit_dynamicpagerow.js`, `depends=plone`, `load_async=True`) rather than webpack remotes, using the global registry/pattern class avoids adding a JS build step. Either wait for `window.__patternslib_registry?.contentbrowser` / `patterns-loaded` (registry adds `patterns-loaded` to body after a scan: `registry.js:213`) or render markup server-side before the scan.
   - Do **not** instantiate twice on the same input: `BasePattern` checks `typeof this.el["pattern-contentbrowser"] !== "undefined"` and skips a second init (`basepattern.js:62-74`). If an inline popover is closed/reopened, either keep the input/pattern alive (hidden) or create a fresh input and destroy/remove the old wrapper. Note the pattern's `destroy()` only deletes the element marker (`basepattern.js:135-140`), so the mounted Svelte component (`input.pattern-contentbrowser.component_content_browser`) would need explicit cleanup if the DOM is not simply discarded.

### 2. How to obtain the selected Image UID/value and send it via PATCH

1. **The pattern's public value contract is the original input's `.value` plus a DOM `change` event.**
   - `SelectedItems.svelte` locates the original input by `fieldId`, reads the initial value from `$config.selection` if provided or from `input.value.split($config.separator)`, and fetches display metadata for those UIDs from the vocabulary: `CHUNKS/17695…min.js.map` → `webpack://plone.staticresources/SelectedItems.svelte:15-16,56-69`.
   - Whenever the selected-items store changes, it writes `selectedUids.join($config.separator)` back into the original input and dispatches a bubbling `change` event (`events.change_event()`): `.../SelectedItems.svelte:92-104,113-119`; `.../patternslib/src/core/events.js:220-225` (in `CHUNKS/94174…min.js.map`).
   - With the widget's separator `;` (`contentbrowser.py:117`, emitted in options at `:43-45`), a single selection (`max_length=1`) is just `input.value === "<image-uid>"`; clearing selection writes `""`. So inline JS can listen to `change` on the hidden input and parse `input.value ? input.value.split(separator) : []` (or, knowing `max_length=1`, send `input.value ? [input.value] : []`).
   - For initialising an existing value from JS, set the input's `value` to the current image UID before the pattern initializes/mounts `SelectedItems`, or pass `selection: ["<uid>"]` in `data-pat-contentbrowser`/options (`SelectedItems.svelte:57-61`; `App.svelte:31`). `get_items_from_uids` then queries the vocabulary with UID `list.contains` to display the selected item: `.../contentbrowser/src/utils.js:139-158` (in `CHUNKS/98317.d238fb440034e2c13130.min.js.map`).
   - The selected-item component renders a thumbnail via `item.getURL + "/@@images/image/mini"` for `Image`/icon items, and the grid/preview also uses `@@images/image/thumb|preview`: `CHUNKS/85141…min.js.map` → `webpack://plone.staticresources/SelectedItem.svelte:10-27`; `CHUNKS/17695…min.js.map` → `ContentBrowser.svelte:669-673,753-760`. The parser's default `attributes` list includes `getURL` and `getIcon`: `contentbrowser.js:12-27`.

2. **The z3c form converter uses UIDs as the widget value and resolves objects on submit.**
   - For `RelationList` with `ContentBrowserWidget`, `ContentBrowserDataConverter.toWidgetValue()` returns UIDs joined by `";"`; `toFieldValue()` splits by separator, looks up catalog brains with `catalog(UID=value)`, and returns the resolved objects: `V/plone/app/z3cform/converters.py:353-407`. RelatedItems converters are just backwards-compatible subclasses (`:417-424`).
   - The repo field is a `RelationList` subclass (`ImageRelationList`) whose `value_type` is `RelationChoice(vocabulary="cs_dynamicpages.RelatedImageSource")`: `REPO/src/cs_dynamicpages/behaviors/related_image.py:55-61,72-79`. Its views assume a list of relation values and use `related_image[0].to_object` to reach the Image: `REPO/src/cs_dynamicpages/views/featured_view.py:13-17`; `REPO/src/cs_dynamicpages/content/dynamic_page_row_featured.py:24-28`.

3. **REST API PATCH payload shape and deserialization.**
   - Official docs: `PATCH /plone/folder/my-document` with `Accept: application/json`, `Content-Type: application/json`, partial JSON body; success is `204 No Content` (or `200` with `Prefer: return=representation`), and `null` resets a non-required field to `missing_value`: https://6.docs.plone.org/plone.restapi/docs/source/usage/content.html (`Updating a Resource with PATCH`).
   - The PATCH service is registered on site root and all `IContentish` with permission `cmf.ModifyPortalContent`: `V/plone/restapi/services/content/configure.zcml:27-39`; implementation delegates to `IDeserializeFromJson`, checks locks, and returns 204 by default: `V/plone/restapi/services/content/update.py:9-48`.
   - For a `RelationList` field, `CollectionFieldDeserializer` wraps non-list input in a list, runs each item through the field's `value_type` deserializer, builds the collection type (`list`), and calls `self.field.validate(value)`: `V/plone/restapi/deserializer/dxfields.py:159-179`.
   - For a `RelationChoice` value type, `RelationChoiceFieldDeserializer` resolves each item by intid (int), URL/path (string starting with portal URL or `/`), UID (any other string, via `portal_catalog(UID=value)`), or a dict's `@id`; if unresolved it sets HTTP 400 and raises `ValueError`, and it validates the resolved object against the field (`self.field.validate(obj)`): `V/plone/restapi/deserializer/relationfield.py:14-60`. plone.restapi's own test confirms `RelationList` deserializes `[uid1, uid2]` into `[doc2, doc3]`: `V/plone/restapi/tests/test_dxfield_deserializer.py:481-498`.
   - Therefore, from the ContentBrowser hidden input's UID:
     ```json
     PATCH /path/to/the/row HTTP/1.1
     Accept: application/json
     Content-Type: application/json
     Authorization: Bearer <jwt>

     {"related_image": ["<image-uid>"]}
     ```
     Clearing uses `{"related_image": []}` (safer than `null`, which stores the field's `missing_value`; the field's declared default is `[]`). For the project's auth rule, obtain a JWT from `POST /@login` and send `Authorization: Bearer <token>`: https://6.docs.plone.org/plone.restapi/docs/source/usage/authentication.html (`JSON Web Tokens (JWT)`). The docs' Basic-auth examples are illustrative; this repo's AGENTS.md requires JWT Bearer, never Basic auth.
   - `PATCH` writes through `IDataManager` only for writable fields and checks field write permissions, compares old/new values, and notifies `ObjectModifiedEvent` for changed fields: `V/plone/restapi/deserializer/dxcontent.py:82-154,172-182` and `:74-80`. That event is what existing index/cache subscribers can react to (relevant to the separate PATCH-behaviour ticket).
   - `POST /@relations`/`DELETE /@relations` can also create/delete relations and update the backing field, requiring `cmf.ModifyPortalContent` on source: https://6.docs.plone.org/plone.restapi/docs/source/endpoints/relations.html . For one field on one row, direct `PATCH` of `related_image` is simpler and atomic; `@relations` is not needed.
   - **What GET returns differs from what PATCH accepts:** REST serialization of a `RelationList` returns JSON summaries of RelationValues (with `@id` and metadata such as `UID`), not plain UID strings; broken relations are filtered out: `V/plone/restapi/serializer/relationfield.py:17-45`; `V/plone/restapi/tests/test_dxcontent_serializer.py:295-312`. If inline JS fetches the row through REST, extract `item.UID` (or send `{"@id": item["@id"]}` which the deserializer also accepts via `relationfield.py:21-24`); if rendered server-side, use the current relation's `.to_object`/UID directly (`featured_view.py:13-17`).

### 3. Repo hooks, select/upload capabilities, and the `max_length=1` problem

1. **Repo field/widget/adapter wiring.**
   - `related_image` is a `RelationList` with `max_length=1`, `default=[]`, `required=False`: `REPO/src/cs_dynamicpages/behaviors/related_image.py:72-79`; `IRelatedImage` is applied by the `cs_dynamicpages.related_image` behavior to `DynamicPageRow` and `DynamicPageRowFeatured`: `REPO/src/cs_dynamicpages/behaviors/configure.zcml:68-75`; `REPO/src/cs_dynamicpages/profiles/default/types/DynamicPageRow.xml:50-51`; `.../DynamicPageRowFeatured.xml:46-47`.
   - `form.widget("related_image", RelatedImageFieldWidget, vocabulary="cs_dynamicpages.RelatedImageSource")`: `REPO/src/cs_dynamicpages/behaviors/related_image.py:81-85`. `RelatedImageFieldWidget` is the `ContentBrowserFieldWidget` alias on 6.1 (`:24-33`).
   - The vocabulary factory delegates to `plone.app.multilingual.RootCatalog` when available, otherwise `plone.app.vocabularies.Catalog`; registered as utility `cs_dynamicpages.RelatedImageSource`: `REPO/src/cs_dynamicpages/behaviors/related_image.py:36-52`; `REPO/src/cs_dynamicpages/behaviors/configure.zcml:63-66`.
   - `RelatedImageContentbrowserPatternOptions` is a named `IValue` multiadapter (`name="pattern_options"`) adapting any context/request/form + `IImageRelationList` + `IContentBrowserWidget` (or legacy `IRelatedItemsWidget` marker), returning:
     `{"recentlyUsed": True, "selectableTypes": <plone.image_objects registry>, "upload": True}`:
     `REPO/src/cs_dynamicpages/adapters/patterns.py:14-52`; registration `REPO/src/cs_dynamicpages/adapters/configure.zcml:7-10`.
     This is exactly the documented extension point (official recipe: https://6.docs.plone.org/classic-ui/recipes.html#customize-pattern-options ; also https://6.docs.plone.org/backend/widgets.html#customize-existing-widgets-pattern-options ).
   - Adapter value is merged last by `PatternFormElement.attributes`, so its keys override widget-generated options for that key (`base.py:95-112`). Existing adapter tests assert the exact dict with `selectableTypes` tracked from registry (`REPO/src/cs_dynamicpages/tests/test_adapter_patterns.py:69-98`); functional test verifies registry changes appear in rendered HTML (`test_behavior_related_image_functional.py:39-68`).
   - `plone.image_objects` is the TinyMCE control-panel "Image objects" list; its default is `["Image"]`: `V/plone/base/interfaces/controlpanel.py:717-727`.

2. **`maximumSelectionSize` is NOT set for this `RelationList` out of the box.**
   - `ContentBrowserWidget.get_pattern_options()` sets `maximumSelectionSize = 1` **only when `IChoice.providedBy(self.field)`**; for `ICollection` (including `RelationList`) it only sets `field = self.field.value_type` and never inspects `max_length`: `V/plone/app/z3cform/widgets/contentbrowser.py:138-146`. The legacy `RelatedItemsWidget` has the same limitation: `V/plone/app/z3cform/widgets/relateditems.py:136-144`. plone.app.z3cform's own test confirms `maximumSelectionSize` is absent for `List(value_type=Choice(...))`: `V/plone/app/z3cform/tests/test_widgets.py:1941-1959`.
   - The pattern's default `maximumSelectionSize` is `-1` (unlimited): `App.svelte:29`; official mockup docs list `-1` default. The repo adapter does **not** add `maximumSelectionSize`: `REPO/src/cs_dynamicpages/adapters/patterns.py:47-52`.
   - Consequence: currently the edit form's UI is multi-select, while the field's `max_length=1` is only enforced server-side by `zope.schema` on validation (`Collection` inherits `MinMaxLen`; `MinMaxLen._validate` raises `TooLong` when `len(value) > max_length`): `V/zope/schema/_field.py:726-779`, `V/zope/schema/_bootstrapfields.py:500-518`. `CollectionFieldDeserializer` calls `self.field.validate(value)` (`dxfields.py:176-177`), and zodb/form validation also rejects >1.
   - **Recommendation:** add `"maximumSelectionSize": 1` to `RelatedImageContentbrowserPatternOptions.get()` (or derive from `self.field.max_length` when set). This changes the pattern's single-select semantics throughout: `addItem` stores exactly `[item]` (`ContentBrowser.svelte:312-322`), click logic disables shift/ctrl multi-selection when `maximumSelectionSize == 1` (`ContentBrowser.svelte:196-236`), sortable is disabled (`SelectedItems.svelte:71-89`), upload uses `maxFiles: 1` and clears previous selection (`ContentBrowser.svelte:88-99`), and the search/browse selection UI collapses accordingly. Update adapter tests accordingly.

3. **Select filtering capabilities and limits.**
   - `selectableTypes` is evaluated client-side by `ContentBrowser.svelte` `isSelectable()` (not already selected and either no list or `portal_type` in list): `ContentBrowser.svelte:140-146`. In search mode `selectableTypes` is also sent as a `portal_type list.contains` catalog criterion: `ContentStore.js:10-25,143-176`; `utils.js:52-70`. In browse mode the type criterion is not added to the catalog query; non-selectable items remain visible/browseable as folders but cannot be selected (preview select button only shown when `isSelectable`: `ContentBrowser.svelte:735-750`).
   - `isBrowseable()` allows folderish items (or configured `browseableTypes`) for navigation: `ContentBrowser.svelte:132-138`.
   - Server-side PATCH deserialization does **not** enforce `selectableTypes`/`plone.image_objects`: `RelationChoiceFieldDeserializer` only resolves the object and validates it against the `RelationChoice`'s vocabulary (Catalog/RootCatalog membership), not a portal_type whitelist (`relationfield.py:31-60`; `V/plone/app/vocabularies/catalog.py:574-606`; `V/plone/app/querystring/vocabularies.py:45-63`). `max_length` **is** enforced (`dxfields.py:176-177`), but "must be an Image/one of `plone.image_objects`" is a UI-only constraint today unless server-side validation/vocabulary restriction is added.
   - **Implication:** if inline editing must guarantee only Image-ish relations, add a server-side constraint (e.g. custom field source/vocabulary/validator or REST validation), not just UI `selectableTypes`.

4. **Upload capabilities.**
   - Options: parser declares `upload`, `upload-add-immediately`, `upload-accepted-mimetypes` (`.../contentbrowser.js:47-49`); `App.svelte` maps `upload` → `uploadEnabled` and defaults `uploadAddImmediately = true` (`App.svelte:34-36,102-104`). Official mockup docs describe these options: https://plone.github.io/mockup/pat/contenbrowser/ .
   - Upload button is rendered only when `$config.uploadEnabled && $config.mode == "browse"` (`ContentBrowser.svelte:503-516`). Clicking it imports the Upload pattern with `baseUrl: $config.rootUrl`, `relativePath: "@@fileUpload"`, `currentPath: $currentPath`, `allowPathSelection: false`, `maxFiles: maximumSelectionSize > 0 ? maximumSelectionSize : null`, `acceptedFiles: $config.uploadAcceptedMimetypes`: `ContentBrowser.svelte:73-130`.
   - Upload success handling: if `maximumSelectionSize == 1`, it clears `selectedItems` and sets `previewUids = [obj.UID]`; otherwise adds to preview. On `queuecomplete`, if `uploadAddImmediately` it calls `addSelectedItems()` (which selects and closes browser), else refreshes current path: `ContentBrowser.svelte:91-128,312-335,364-373`. Thus with the default `uploadAddImmediately: true`, uploading immediately changes the widget value and closes the ContentBrowser; with inline editing's explicit Save/Cancel model, that only changes the in-panel form value, not server state, until Save/PATCH.
   - Server side `@@fileUpload` is `FileUploadView`, registered for `IFolderish` with `zope2.View` but checks `AddPortalContent` permission on the current folder, derives type via `content_type_registry` and `allowedContentTypes()`, creates via `IDXFileFactory`, and returns JSON including `UID`: `V/plone/app/content/browser/file.py:83-180`; registration `V/plone/app/content/browser/configure.zcml:189-195`. Uploaded file can be File or Image depending on filename/MIME and folder allowed types; repo adapter does not set `uploadAcceptedMimetypes`, so adding `"uploadAcceptedMimetypes": "image/*"` is recommended if only images should be uploaded. Note `selectableTypes` does not filter upload success; uploaded objects are added directly if `uploadAddImmediately` is true (`ContentBrowser.svelte:91-128`).

5. **Vocabulary URL quirk in installed `plone.app.z3cform 4.7.9` (verify in prototype).**
   - `ContentBrowserWidget.update()` adopts `field.value_type.vocabularyName` only if `self.vocabulary` is falsy; otherwise it overwrites `self.vocabulary = "plone.app.vocabularies.Catalog"`: `V/plone/app/z3cform/widgets/contentbrowser.py:123-136`.
   - The repo's `form.widget(..., vocabulary="cs_dynamicpages.RelatedImageSource")` passes `vocabulary` as a `ParameterizedWidget` param, which sets attributes on the widget immediately after creation (`V/plone/autoform/widgets.py:43-85`; directive builds `ParameterizedWidget` at `V/plone/autoform/directives.py:111-128`). By code reading this means the explicit widget `vocabulary` is truthy at `update()` time and is then replaced by `plone.app.vocabularies.Catalog`; the rendered `vocabularyUrl` will therefore likely be `@@getVocabulary?name=plone.app.vocabularies.Catalog&field=related_image`, not `cs_dynamicpages.RelatedImageSource` (`contentbrowser.py:43-55,148-204`). This does not change the UID value contract or PATCH deserialization (the bound field's `value_type` vocabulary still validates on PATCH), but worth verifying in the prototype; removing the redundant `vocabulary=` widget kwarg (so the widget adopts `field.value_type.vocabularyName` and sets `vocabulary_override=True`) may restore the intended vocabulary URL.
   - `RelatedImageSourceVocabularyFactory` falls back between multilingual `RootCatalog` and `Catalog`, both return catalog terms whose token and value are the brain UID: `related_image.py:36-52`; `V/plone/app/vocabularies/catalog.py:545-547`; `V/plone/app/multilingual/browser/vocabularies.py:147-152`.

---

## Concrete implications / recommendations

1. **Reuse the real widget/pattern rather than reimplementing selection UI.**
   - Render the ContentBrowser input/markup from the server (ideal: use the same `get_contentbrowser_options` + `RelatedImageContentbrowserPatternOptions` code path, or render the `related_image` widget template) so `vocabularyUrl`, `basePath`, `rootPath`, `rootUrl`, `contextPath`, `favorites`, `recentlyUsedKey`, `selectableTypes`, `upload` stay consistent with the normal edit form. For inline panels, put the markup in a `<template>` (initial scan ignores templates per `registry.js:198-205`) or add a small view/endpoint returning the rendered widget/options JSON; avoid duplicating those server-derived URLs in hand-written JS.
   - Inline JS flow: clone/render hidden input with current image UID in `value` (or `selection: [uid]`), insert into the popover, initialize via `registry.scan(container)` or `new window.__patternslib_registry.contentbrowser(input)` after the pattern bundle is loaded; listen to `change` on the hidden input; on Save read `input.value` (single UID when `maximumSelectionSize: 1`, `""` when cleared) and PATCH the row with `{"related_image": [uid]}` or `{"related_image": []}` using JWT Bearer + JSON headers. On Cancel, discard DOM/state without PATCH.
   - Keep/cleanup pattern instances carefully: never init the same input twice (BasePattern guard `basepattern.js:62-74`); if unmounting the panel, discard or destroy the Svelte component stored on the pattern instance.

2. **Fix single-selection UI in the repo adapter.**
   - Add `"maximumSelectionSize": 1` to `RelatedImageContentbrowserPatternOptions.get()` (ideally `getattr(self.field, "max_length", None) or -1` so it reflects schema). This is necessary because `ContentBrowserWidget` ignores `max_length` on `RelationList` and otherwise defaults to unlimited; server PATCH would reject >1 with 400 too late for UX.
   - Consider adding `"uploadAcceptedMimetypes": "image/*"` if upload should be image-only; decide whether `uploadAddImmediately` should stay default `true` (upload changes in-panel value immediately and closes browser) or be `false` for explicit Save/Cancel UX (then user picks uploaded item from refreshed list). Note uploaded files are created immediately in the current folder by `@@fileUpload` regardless of panel Save/Cancel, and require `AddPortalContent`.
   - Update `test_adapter_patterns.py` expected dict and functional HTML assertion; add a browser/PATCH test covering single UID and >1 rejection.

3. **Server-side validation gap.**
   - PATCH enforces `max_length=1` and valid catalog target UID/path/URL, but not "portal_type is Image or in `plone.image_objects`". If this is a hard requirement, add a schema/source restriction or server-side validator/deserializer hook; `selectableTypes` is UI-only (`ContentBrowser.svelte:140-146`) and can be bypassed via direct PATCH.

4. **Cross-version note.**
   - Repo still supports older Plone via `RelatedItemsFieldWidget` fallback (`related_image.py:24-33`, tests `:48-51`). Plone 6.1 uses `pat-contentbrowser` with the input `change` event contract above; legacy `pat-relateditems` uses Select2 and exposes `select`/`deselect`/input events differently (`CHUNKS/94174…min.js.map` → `.../pat/relateditems/relateditems.js:503-725`, e.g. `selectItem` emits `"selected"` at `:458-478`). If inline editing must work on 6.0 too, feature-detect/store compatibility for both patterns; the persisted value remains the same `;`-separated UID input value (`converters.py:353-407`).

5. **No need for `@relations`.**
   - Direct `PATCH` of `related_image` is the simplest, atomic way and triggers `ObjectModifiedEvent`; `@relations` is an alternative for querying/creating/deleting relations but unnecessary here (https://6.docs.plone.org/plone.restapi/docs/source/endpoints/relations.html).

---

## Sources

### Official Plone 6 documentation

- Upgrade to Plone 6.1: `ContentBrowserWidget` / `pat-contentbrowser` replacing `RelatedItemsWidget` / `pat-relateditems`, upload and multi-select features — https://6.docs.plone.org/backend/upgrading/version-specific-migration/upgrade-to-61.html
- Mockup contentbrowser docs/options and HTML examples (`maximumSelectionSize`, `upload`, `selectableTypes`, `vocabularyUrl`, `separator`) — https://plone.github.io/mockup/pat/contenbrowser/
- Mockup relateditems docs/options — https://plone.github.io/mockup/pat/relateditems/
- REST API content manipulation / PATCH semantics — https://6.docs.plone.org/plone.restapi/docs/source/usage/content.html
- REST API authentication / JWT Bearer — https://6.docs.plone.org/plone.restapi/docs/source/usage/authentication.html
- REST API relations endpoint (alternative) — https://6.docs.plone.org/plone.restapi/docs/source/endpoints/relations.html
- Fields reference (`max_length` semantics for collections, relation field types) — https://6.docs.plone.org/backend/fields.html
- Widgets reference and customizing `pattern_options` via named `IValue` multiadapter — https://6.docs.plone.org/backend/widgets.html
- Classic UI recipes: customize `pattern_options` for contentbrowser — https://6.docs.plone.org/classic-ui/recipes.html
- Relations / configuring the relations widget (`pattern_options`, `selectableTypes`, `CatalogSource`, etc.) — https://6.docs.plone.org/backend/relations.html

### Repo code (this worktree)

- `REPO/src/cs_dynamicpages/behaviors/related_image.py:24-33` — Plone 6.1 `ContentBrowserFieldWidget` / legacy fallback.
- `REPO/src/cs_dynamicpages/behaviors/related_image.py:36-52` — vocabulary factory (RootCatalog/Catalog).
- `REPO/src/cs_dynamicpages/behaviors/related_image.py:55-79` — `IImageRelationList`, `ImageRelationList`, `max_length=1` field, value_type vocabulary.
- `REPO/src/cs_dynamicpages/behaviors/related_image.py:81-85` — `form.widget` directive.
- `REPO/src/cs_dynamicpages/behaviors/configure.zcml:63-75` — vocabulary utility and behavior registration.
- `REPO/src/cs_dynamicpages/adapters/patterns.py:10-52` — `RelatedImageContentbrowserPatternOptions` adapter and returned pattern options.
- `REPO/src/cs_dynamicpages/adapters/configure.zcml:7-10` — named `pattern_options` adapter registration.
- `REPO/src/cs_dynamicpages/views/featured_view.py:13-17` and `REPO/src/cs_dynamicpages/content/dynamic_page_row_featured.py:24-28` — `related_image[0].to_object` relation value access.
- `REPO/src/cs_dynamicpages/profiles/default/types/DynamicPageRow.xml:50-51`, `DynamicPageRowFeatured.xml:46-47` — behavior applied to both types.
- `REPO/src/cs_dynamicpages/profiles/default/registry/dynamic_bundle.xml:5-15` — existing plain JS bundle setup (`depends=plone`, `load_async=True`).
- `REPO/src/cs_dynamicpages/tests/test_adapter_patterns.py:49-98` — adapter registration and expected options dict.
- `REPO/src/cs_dynamicpages/tests/test_behavior_related_image.py:30-40` — field vocabulary name and `max_length == 1` tests.
- `REPO/src/cs_dynamicpages/tests/test_behavior_related_image_functional.py:39-68` — rendered `data-pat-contentbrowser`/`data-pat-relateditems` and dynamic `selectableTypes` test.

### Installed Plone packages (`V`, main repo venv)

- `V/plone/app/z3cform/widgets/contentbrowser.py:29-109` — `get_contentbrowser_options` (separator, vocabularyUrl, initialValues, basePath, rootPath, rootUrl, contextPath, favorites, recentlyUsedKey).
- `V/plone/app/z3cform/widgets/contentbrowser.py:112-204` — `ContentBrowserWidget` pattern/separator/update/get_pattern_options (incl. `maximumSelectionSize` only for `IChoice` and vocabulary reset quirk).
- `V/plone/app/z3cform/widgets/contentbrowser.py:206-235` — `items()` and `ContentBrowserFieldWidget`.
- `V/plone/app/z3cform/widgets/relateditems.py:110-230` — legacy `RelatedItemsWidget` equivalent.
- `V/plone/app/z3cform/widgets/base.py:72-128` — `PatternFormElement` renders `data-pat-*` JSON and merges `pattern_options` adapter.
- `V/plone/app/z3cform/converters.py:308-425` — relation/collection `ContentBrowserDataConverter` UID-to-object conversions.
- `V/plone/app/z3cform/widgets.zcml:233-255` — widget adapters and display template registration.
- `V/plone/app/z3cform/interfaces.py:90-95` — `IRelatedItemsWidget` / `IContentBrowserWidget` marker interfaces.
- `V/plone/autoform/widgets.py:43-85` — `ParameterizedWidget` sets widget params (e.g. `vocabulary`) before `update()`.
- `V/plone/autoform/directives.py:111-128` — `widget` directive constructs `ParameterizedWidget`.
- `V/plone/restapi/services/content/configure.zcml:27-39` — PATCH service registration and `cmf.ModifyPortalContent` permission.
- `V/plone/restapi/services/content/update.py:9-48` — PATCH service implementation.
- `V/plone/restapi/deserializer/dxfields.py:159-179` — `CollectionFieldDeserializer` list wrapping + item deserialization + field validation (max_length).
- `V/plone/restapi/deserializer/relationfield.py:14-60` — `RelationChoiceFieldDeserializer` UID/path/URL/intid/dict resolution and validation.
- `V/plone/restapi/deserializer/dxcontent.py:74-154` — field write checks, missing/null handling, `ObjectModifiedEvent`.
- `V/plone/restapi/serializer/relationfield.py:17-45` — relation value serialization to summaries and broken relation filtering.
- `V/plone/restapi/tests/test_dxfield_deserializer.py:481-498` — relation list UID deserialization test.
- `V/plone/restapi/tests/test_dxcontent_serializer.py:295-312` — relation list serialization returns summaries.
- `V/plone/app/content/browser/vocabulary.py:125-250` — `@@getVocabulary` query/attributes/batch handling and response format.
- `V/plone/app/content/browser/file.py:83-180` — `@@fileUpload` permission/content-type/allowedContentTypes and `UID` response.
- `V/plone/app/content/browser/configure.zcml:170-195` — `getVocabulary`, `getSource`, `fileUpload` registrations.
- `V/plone/app/querystring/vocabularies.py:45-63` and `V/plone/app/vocabularies/catalog.py:534-606` — Catalog vocabulary query and UID terms.
- `V/plone/base/interfaces/controlpanel.py:717-727` — `plone.image_objects` default `["Image"]`.
- `V/z3c/relationfield/schema.py:16-31` — `RelationList` / `RelationChoice` field classes.
- `V/zope/schema/_field.py:726-779`, `V/zope/schema/_bootstrapfields.py:500-518` — collection validation and `max_length` `TooLong`.
- `V/zope/schema/_field.py:455-477` — `Choice` validates value membership in bound vocabulary.
- Installed mockup source maps (`CHUNKS`):
  - `CHUNKS/94174.33aadf3b28de1ec28d3d.min.js.map` → `webpack://plone.staticresources/./node_modules/@plone/mockup/src/pat/contentbrowser/contentbrowser.js:9-95` (parser/options, trigger, init, hide input, mount App).
  - `CHUNKS/94174…min.js.map` → `.../mockup/src/patterns.js:19-48,70-73` (pattern imports/registry.init).
  - `CHUNKS/94174…min.js.map` → `.../mockup/src/pat/relateditems/relateditems.js:503-725` (legacy Select2 pattern/events).
  - `CHUNKS/94174…min.js.map` → `.../patternslib/src/core/basepattern.js:25-100,135-140`.
  - `CHUNKS/94174…min.js.map` → `.../patternslib/src/core/parser.js:6-20,318-342,404-470`.
  - `CHUNKS/94174…min.js.map` → `.../patternslib/src/core/registry.js:49-73,107-133,153-214,216-259`.
  - `CHUNKS/94174…min.js.map` → `.../patternslib/src/core/events.js:220-225`.
  - `CHUNKS/17695.180ae4d1f22b79b01a41.min.js.map` → `webpack://plone.staticresources/App.svelte:16-44,82-115`.
  - `CHUNKS/17695…min.js.map` → `webpack://plone.staticresources/ContentBrowser.svelte:73-130,132-146,196-236,301-335,364-373,503-516,735-750` and `webpack://plone.staticresources/SelectedItems.svelte:56-119`.
  - `CHUNKS/17695…min.js.map` → `.../contentbrowser/src/ContentStore.js:10-35,94-124,143-176`.
  - `CHUNKS/98317.d238fb440034e2c13130.min.js.map` → `.../contentbrowser/src/utils.js:7-137,139-158,193-225`.
  - `CHUNKS/85141.5f3edb2bb38056691433.min.js.map` → `webpack://plone.staticresources/SelectedItem.svelte:10-27`.
