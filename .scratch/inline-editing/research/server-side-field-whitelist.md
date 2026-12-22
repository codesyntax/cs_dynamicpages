# Server-side field whitelist according to `row_type_fields`

## Question

Nola murriztu daitezke in-place editatzen diren eremuak zerbitzari-aldean `row_type_fields` registryaren arabera?

How can the fields that are edited in place be restricted server-side according to the
`cs_dynamicpages.dynamic_pages_control_panel.row_type_fields` registry record?

## Summary

- Today the row-type field restriction is **only presentational**: `edit_dynamicpagerow.js`
  reads the registry and hides form fields with CSS (`display: none`). A direct REST
  `PATCH` (or a forged form POST) is not restricted by it.
- `plone.restapi`'s default `IDeserializeFromJson` adapter has **no per-row-type whitelist**.
  It only skips `readonly` fields, fields whose data manager reports `canWrite() == False`,
  and fields with an explicit `plone.autoform` `write_permission` the user lacks
  (`plone/restapi/deserializer/dxcontent.py:86-103`). In this repo no field has an explicit
  write permission, so every field of a `DynamicPageRow` is writable by any user who can
  reach the `PATCH` endpoint (`cmf.ModifyPortalContent`).
- The cleanest enforcement point is a **custom `IDeserializeFromJson` adapter for
  `IDynamicPageRow`** (and `IDynamicPageRowFeatured` if featured inline editing is in scope)
  that filters/rejects keys against the registry before delegating to
  `plone.restapi.deserializer.dxcontent.DeserializeFromJson.__call__(data=...)`.
  A **custom REST service** is also viable if inline editing needs a narrower, dedicated
  allowlist; the repo already has this service pattern under `src/cs_dynamicpages/api/services/`.
- The server-side filtering implemented on `origin/feature/improve-block-editing`
  (`browser/forms.py` + `utils.py` + `IRowTypeMetadata`) is useful prior art and already
  limits the **classic z3c add/edit form** fields, but it does **not** cover REST `PATCH`,
  fails open on unknown row types, and has field-name normalization caveats. Its helper
  logic (`get_row_config`, `_find_matched_field`, fail-closed behavior after fixes) should
  be reused rather than duplicated.
- Do **not** rely on `/@registry` from the browser for enforcement or for normal editors:
  `@registry` requires `cmf.ManagePortal` (`plone/restapi/services/registry/configure.zcml:6-20`),
  and `@registry` PATCH even disables CSRF protection
  (`plone/restapi/services/registry/update.py:17-19`). Server code should read the record
  with `api.portal.get_registry_record`, as the rest of this add-on already does.
- Security-wise, hiding a field client-side is not access control. The row-type whitelist
  is a configuration/UX invariant (which fields a row type may edit), not a substitute for
  permissions. Keep `ModifyPortalContent`, respect per-field write permissions/locking and
  keep CSRF protection enabled on the editing endpoint (send `X-CSRF-TOKEN`, as
  `delete-row.js` already does).

## Findings

### 1. Current client-side behavior and the registry contract

- `edit_dynamicpagerow.js` fetches
  `/@registry/cs_dynamicpages.dynamic_pages_control_panel.row_type_fields`
  (`src/cs_dynamicpages/browser/static/edit_dynamicpagerow.js:29-54`), stores each
  `each_row_type_fields` list in memory (`:57-67`), and toggles `.field` elements with
  `style.display = "none"` / `""` (`:69-151`). The always-visible list is a hard-coded list
  of Plone metadata fields (`:93-104`).
- This script does not remove fields from the submitted form, does not validate anything
  server-side, and is not applied to REST requests. A user can submit any value for a hidden
  field through the browser devtools, a custom POST, or `PATCH /row-url`.
- The registry record is defined in
  `src/cs_dynamicpages/controlpanels/dynamic_pages_control_panel/controlpanel.py`:
  `each_row_type_fields` is a `schema.List` of text lines described as "the fields that will
  be available when editing this row type. This is useful to hide unused fields"
  (`:31-40`). Default values are registered at `:99-262`.
  - Example: `cs_dynamicpages-text-view` allows `IRichTextBehavior-text` (`:247-261`) and
    does **not** list `IRelatedImage.related_image`, `ILinkInfo.link_text` or
    `ILinkInfo.link_url`.
  - The naming is inconsistent: most entries use `Interface.field` (`IBasic.title`,
    `IRelatedImage.related_image`) while rich text uses the hyphen form
    `IRichTextBehavior-text` (`:253`); the indexer has the same canonical pair in
    `src/cs_dynamicpages/indexers/content_index_extender.py:22-27`. Any whitelist helper
    must normalize both separators and map full names to JSON field names (bare
    `field.__name__`).
- All these fields exist on every row because the behaviors are enabled on the content type
  regardless of the selected row type: `DynamicPageRow` enables `cs_dynamicpages.link_info`,
  `cs_dynamicpages.related_image`, `cs_dynamicpages.row_columns`,
  `cs_dynamicpages.row_width`, `cs_dynamicpages.extra_class`, spacing, collection and
  richtext (`src/cs_dynamicpages/profiles/default/types/DynamicPageRow.xml:41-64`).
  `DynamicPageRowFeatured` enables link/image/richtext behaviors too
  (`src/cs_dynamicpages/profiles/default/types/DynamicPageRowFeatured.xml:37-53`) and has
  no `row_type` field of its own (`src/cs_dynamicpages/content/dynamic_page_row_featured.py:13-19`).
- There is already a server-side reader for the record:
  `get_enabled_fields(row_type)` returns `each_row_type_fields` from
  `api.portal.get_registry_record` (`src/cs_dynamicpages/indexers/content_index_extender.py:43-55`).
  The main branch's `get_available_views_for_row()` also reads the registry
  (`src/cs_dynamicpages/utils.py:84-111`), and `add_custom_view` updates it server-side
  (`src/cs_dynamicpages/utils.py:26-49`).

### 2. `plone.restapi` PATCH pipeline and enforcement hooks

Installed version: `plone.restapi` 9.15.4.

- The standard content update service is `ContentPatch`
  (`plone/restapi/services/content/update.py:9-48`), registered for `PATCH` on
  `IContentish`/site root with permission `cmf.ModifyPortalContent`
  (`plone/restapi/services/content/configure.zcml:27-39`). All `plone.restapi` services also
  check the `plone.restapi: Use REST API` permission in `Service.render`
  (`plone/restapi/services/__init__.py:17-29`).
- `ContentPatch.reply` checks the object lock, returns `403` if locked, resolves the
  `(context, request)` `IDeserializeFromJson` adapter and calls it
  (`plone/restapi/services/content/update.py:12-35`).
- The default `DeserializeFromJson` adapter is registered for
  `(IDexterityContent, Interface)` (`plone/restapi/deserializer/dxcontent.py:28-29`).
  It reads `json_body(request)` unless `data` is passed (`:38-43`), iterates all schemata
  and their fields (`:86-89`), and for every key present in the JSON body:
  - skips if `field.readonly` (`:94-95`);
  - skips if `IDataManager.canWrite()` is false (`:96-100`);
  - skips if a `plone.autoform` write permission is declared and the user lacks it
    (`:102-103`, via `_check_permission` in
    `plone/restapi/serializer/schema.py:43-62`, which returns `True` when no permission is
    configured);
  - otherwise deserializes and sets the field (`dxcontent.py:105-154`).
- Fields that are not allowed are **silently ignored** (`continue`), not reported.
  There is no check of `each_row_type_fields`, no row-type lookup, and no per-content-type
  whitelist beyond `readonly`/`write_permission`.
- The deserializer also handles non-schema top-level keys before/after field processing:
  `layout` sets the object layout (`dxcontent.py:65-69`) and `ordering`/`sort` are handled
  by `OrderingMixin.handle_ordering` (`dxcontent.py:71-72`; `deserializer/mixins.py:7-33`).
  A custom filter must explicitly decide what to do with these keys too; filtering only
  schema field names would leave them reachable.
- Field-level permission hook: `plone.autoform` supports `write_permission(...)` in Python
  (`plone/autoform/directives.py:177-180`, `WRITE_PERMISSIONS_KEY` in
  `plone/autoform/interfaces.py:18-19`) or `security:write-permission="..."` in supermodel
  XML (`plone/autoform/supermodel.txt:80-82`). `plone.restapi` honors these in the
  deserializer (tested in `plone/restapi/tests/test_dxcontent_deserializer.py:107-119` with
  `write_permission(test_write_permission_field="cmf.ManagePortal")` in
  `tests/dxtypes.py:272-273`). However, this mechanism is **static per field, not dynamic
  per `row_type` value**. It is appropriate for real role-based field permissions, not for
  this row-type whitelist.
- **Extension hook: custom `IDeserializeFromJson` adapter.** The official customization docs
  show registering an adapter with `provides="plone.restapi.interfaces.IDeserializeFromJson"`
  for the content interface + `zope.interface.Interface`, subclassing
  `plone.restapi.deserializer.dxcontent.DeserializeFromJson`, and manipulating `data`
  before calling `super().__call__(..., data=data, ...)` (Plone REST API docs
  "Customizing the API → Deserialization",
  https://plonerestapi.readthedocs.io/en/stable/usage/customization.html; same pattern
  visible in `plone/restapi/deserializer/dxcontent.py:38-43` where `data` can be supplied
  instead of parsing `request`). A more specific adapter for `IDynamicPageRow` + `Interface`
  will be selected by the `(context, request)` lookup in `ContentPatch`. This is the least
  invasive way to enforce the whitelist for all REST clients of `DynamicPageRow`, because
  it keeps `ContentPatch`'s lock check, field permission/data-manager checks, deserializers,
  validation and `ObjectModifiedEvent` notification (`dxcontent.py:47-63, 74-78`).
- **Alternative: custom REST endpoint.** The add-on already registers custom
  `plone:service` endpoints under `src/cs_dynamicpages/api/services/`:
  - `@apply-template` POST, `for=zope.interface.Interface`,
    `permission="cmf.ModifyPortalContent"`
    (`src/cs_dynamicpages/api/services/apply_template/configure.zcml:7-13`);
  - `@templates` POST/DELETE (`src/cs_dynamicpages/api/services/templates/configure.zcml:7-20`);
  - `@purge` POST (`src/cs_dynamicpages/api/services/purge/configure.zcml:6-13`).
  A dedicated `@row-inline-edit` PATCH service can be restricted to `IDynamicPageRow`, check
  `cmf.ModifyPortalContent`, perform the same lock check as `ContentPatch`, filter JSON keys
  against `row_type_fields` (and the inline-editable subset), then call
  `IDeserializeFromJson(context, request)(data=filtered)` rather than setting attributes
  manually. This limits the restriction to in-place editing and can keep the inline
  allowlist narrower than the registry (e.g. only content fields, not layout fields), at the
  cost of an extra service and tests. If using the standard `PATCH` adapter instead, the
  enforcement applies to all REST updates of `DynamicPageRow` (and creation via `POST` if the
  same adapter is used), which may or may not be desired.

### 3. `@registry` access and its limits

- The `@registry` GET and PATCH services require `cmf.ManagePortal`
  (`plone/restapi/services/registry/configure.zcml:6-20`; official docs:
  https://6.docs.plone.org/plone.restapi/docs/source/endpoints/registry.html — "Reading or
  writing registry records require the `cmf.ManagePortal` permission").
  `RegistryGet.reply` reads the record directly from the `IRegistry` utility
  (`plone/restapi/services/registry/get.py:33-37`).
- Consequence: a regular editor/contributor (who has `ModifyPortalContent` on rows but not
  `ManagePortal`) receives `403` from the registry GET used by `edit_dynamicpagerow.js:29-54`;
  the JS only logs `"Error loading row type fields"` (`:52-54`), so the client-side hiding is
  not even applied for non-manager editors. (In the test suite the user is set to Manager,
  e.g. `src/cs_dynamicpages/tests/test_controlpanel.py:20-22`.)
- `RegistryUpdate` disables `IDisableCSRFProtection` before writing records
  (`plone/restapi/services/registry/update.py:17-19`), so loosening its permission would be
  a bad idea.
- `@registry` is a configuration read/write API, **not** an enforcement mechanism: a malicious
  client can PATCH fields directly and never calls `@registry`. Server-side code must call
  `api.portal.get_registry_record(...)` (as in `content/dynamic_page_row.py:59-61`,
  `utils.py:33-34,95-97`, `indexers/content_index_extender.py:47-49`). For the browser UI,
  embed only the current row's allowed fields in the page or add a read-only endpoint that
  returns the whitelist for the current context with `View`/`ModifyPortalContent`
  permission, instead of using `@registry`.

### 4. Server-side filtering on `origin/feature/improve-block-editing`

Inspected via `git show origin/feature/improve-block-editing:<path>`:

- `src/cs_dynamicpages/browser/forms.py` (branch lines 1-165, cited below as `forms.py:N`):
  - `RowFormMixin._get_current_row_type()` returns `self.context.row_type` when present,
    else `request.get("row_type")` or the form's `IDynamicPageRow.row_type` value
    (`forms.py:13-18`).
  - `_collect_all_fields()` merges form fields and group fields (`:20-28`).
  - `_get_ordered_fields()` always keeps `IDynamicPageRow.row_type`/`row_type` first
    (`:33-41`), then includes only `each_row_type_fields` matches (`:43-50`), and always
    keeps `IBasic.title`/`title` (`:52-58`).
  - `_find_matched_field()` matches exact names or swaps `.` and `-` (`:63-70`).
  - `_flatten_and_order_fields()` looks up `get_row_config(row_type)`, takes
    `each_row_type_fields`, and **replaces `self.fields` with only the filtered fields and
    clears groups** (`:72-86`).
  - `RowEditForm.updateFields()` calls `super()` then flattens (`:92-94`);
    `updateWidgets()` runs a second "safety net" that deletes non-allowed widgets
    (`:96-121`); `RowAddForm` does the same for add (`:127-158`); `RowAddView` wires the add
    form (`:164-165`).
  - `browser/configure.zcml` on that branch registers this `RowEditForm` as the `edit` page
    for `IDynamicPageRow` with `permission="cmf.ModifyPortalContent"` and registers
    `RowAddView` for `DynamicPageRow` (`browser/configure.zcml:17-32`).
- `src/cs_dynamicpages/utils.py` (branch):
  - New `IRowTypeMetadata` interface with `allowed_fields`, `has_featured`, `icon`
    (`src/cs_dynamicpages/interfaces.py` branch lines 12-32).
  - `get_available_views_for_row()` now starts with code defaults from
    `IRowTypeMetadata` on the view factory and merges registry overrides
    (`utils.py` branch `:84-141`), and `get_row_config(view_name)` returns the matching
    config or `None` (`:144-149`).
  - Tests cover metadata extraction, widget removal for a text row, registry overrides and
    complex widget rendering (`src/cs_dynamicpages/tests/test_block_editing_forms.py:24-115`).
- **What is reusable:**
  - The `get_row_config` + `get_available_views_for_row` helpers (branch `utils.py:84-149`)
    are the right source of the row-type config; `get_row_config` should be ported to the
    shared server-side whitelist helper (and combined with the existing
    `get_enabled_fields` fallback).
  - The matching idea in `_find_matched_field` (dot/hyphen normalization) and the explicit
    "always allowed fields" concept are reusable, but for REST JSON keys the whitelist must
    resolve registry full names to bare field names (`IBasic.title` → `title`,
    `IRichTextBehavior-text` → `text`) using `iterSchemata`/`getFields` rather than string
    substring matching.
  - The widget-level test approach is a good template for integration tests of the
    deserializer/adapter.
- **Limits and caveats of the branch code:**
  - It is server-side for the **classic z3c form only**: rebuilding `self.fields` and
    deleting widgets stops the browser form action from accepting disallowed fields, but it
    does nothing for `/@content PATCH` or other REST calls.
  - It fails open when `row_type` is missing or `get_row_config` returns `None`: both
    `_flatten_and_order_fields` (branch `forms.py:74-79`) and the widget filter return without
    removing fields. A security whitelist must instead fail closed (reject or allow only the
    explicitly safe set).
  - `row_type` and `title` are always kept even if not listed (`forms.py:33-41,52-58,112,149`).
    That is probably desirable for `title`, but `row_type` should be considered explicitly if
    a request tries to change it.
  - On edit it derives allowed fields from the **stored** `context.row_type` (`:13-15`), not
    from a submitted new `row_type`. Changing row type and fields in one request is therefore
    evaluated against the old type. For REST enforcement, define whether `row_type` is
    editable at all (maps says layout/structure fields such as `row_type` are out of scope
    for in-place editing) and either reject `row_type` or validate the resulting type.
  - Registry override merge uses `if override.get("each_row_type_fields"):` (branch
    `utils.py:126`), so an intentionally empty list in the registry cannot override a
    non-empty code default; `[]` is falsy and falls back to the code default.
  - Field-name matching is only exact or `.`↔`-` swap (`forms.py:63-70`); the registry
    itself mixes `IRichTextBehavior-text` with dotted names (`controlpanel.py:253`), and
    REST JSON keys are unprefixed.

### 5. Permission and CSRF model

- **Permissions.**
  - Standard `PATCH` requires `cmf.ModifyPortalContent` on the row
    (`plone/restapi/services/content/configure.zcml:27-39`) plus the global
    `plone.restapi: Use REST API` permission, which is granted to `Anonymous` by default
    (`plone/restapi/permissions.py:1-4`; `plone/restapi/profiles/default/rolemap.xml:1-9`).
  - `RowEditForm` on the remote branch also uses `cmf.ModifyPortalContent`
    (`browser/configure.zcml:17-23`).
  - A `DynamicPageRow.can_edit()` helper already checks `Modify portal content`
    (`src/cs_dynamicpages/content/dynamic_page_row.py:46-47`), and the `can_edit` body class
    uses the same check for presentation (`src/cs_dynamicpages/browser/body_class.py:18-26`);
    neither is an endpoint guard. A new service must declare the permission in ZCML
    (and may additionally check `api.user.has_permission` for clearer errors).
  - No field in this repo uses `write_permission`/`security:write-permission` (grep over
    `src`/`docs` found none), so `plone.restapi`'s `_check_permission(None)` returns `True`
    (`plone/restapi/serializer/schema.py:43-45`). Any user with `ModifyPortalContent` can
    currently write all schema fields. If some fields must be editor-only (e.g. link URL or
    collection query), add `write_permission` directives or explicit checks in the
    whitelist adapter; the row-type whitelist alone is not a role system.
- **CSRF.**
  - `plone.protect` automatically verifies the CSRF token for authenticated users when the
    request writes to ZODB, at response/transaction time, unless the request provides
    `IDisableCSRFProtection` (`plone/protect/auto.py:142-234`; token from form field
    `_authenticator` or header `X-CSRF-TOKEN`, `plone/protect/authenticator.py:60-118`;
    official docs: https://6.docs.plone.org/classic-ui/csrf.html).
  - `ContentPatch` does **not** disable CSRF. The add-on's existing `delete-row.js` sends the
    token in `X-CSRF-TOKEN` with `credentials: "same-origin"`
    (`src/cs_dynamicpages/browser/static/delete-row.js:96-105`). An inline editor using
    standard `PATCH` or a new custom endpoint should do the same and leave CSRF protection
    active.
  - Warning about existing patterns: `@apply-template`, `@templates` POST and
    `@templates` DELETE call `alsoProvides(self.request, IDisableCSRFProtection)` before
    writing (`api/services/apply_template/post.py:40-42`,
    `api/services/templates/post.py:25-27`, `api/services/templates/delete.py:23`), and their
    JS (`templates.js:10-17`) does not send a token. `RegistryUpdate` also disables CSRF
    (`plone/restapi/services/registry/update.py:17-19`). Do not copy that pattern for a
    field-editing endpoint: disabling CSRF on a cookie-authenticated state-changing endpoint
    weakens protection against cross-site requests.
- **Other security implications.**
  - Sending fields the user is not allowed to edit: with the current implementation a user
    who has `ModifyPortalContent` can send e.g. `{"related_image": [...]}` or
    `{"link_url": "..."}` to a `text-view` row even though the registry omits those fields;
    the default deserializer accepts them because the behavior is enabled on the type and
    no write permission is declared. This breaks the row-type contract; whether it is a
    privilege escalation depends on whether those fields were intended to be unavailable to
    that role. If they are, enforce with permissions or the server whitelist.
  - `layout`, `ordering`, `sort` are special keys in the deserializer (`dxcontent.py:65-72`)
    and must not slip through a whitelist that only checks schema field names.
  - `DynamicPageRowFeatured` has no `row_type`; an adapter registered only for
    `IDynamicPageRow` will not protect featured items. If featured inline editing is in
    scope (the map includes content fields for both row types), resolve the effective row
    type from the parent `DynamicPageRow` (or define a separate featured config) and enforce
    the same whitelist.
  - Locks: `ContentPatch` rejects locked rows before deserializing
    (`services/content/update.py:14-16`). A custom service must either reuse `is_locked`
    or delegate through the standard flow so locking is not lost.
  - Validation and events: calling `IFieldDeserializer`/`DataManager` manually risks
    skipping schema validation and `ObjectModifiedEvent`. Prefer delegating to
    `IDeserializeFromJson` with a filtered `data` dict or subclassing it.
  - Fail-closed behavior: unknown row types, missing config, registry override `[]`, and
    invalid field names should not fall back to "allow all". Decide whether to return HTTP
    `400` with explicit error for disallowed keys (recommended for visibility) or mirror
    `plone.restapi`'s silent ignore; either way never allow the write.

## Concrete recommendations

1. **Centralize the whitelist helper server-side.**
   - Port/adapt `get_row_config` and the `IRowTypeMetadata` merge from
     `origin/feature/improve-block-editing` (`utils.py:84-149`) or extend existing
     `get_enabled_fields` (`indexers/content_index_extender.py:43-55`).
   - Given a `row_type`, return a set of **bare field names** by matching
     `each_row_type_fields` entries against actual schemata (`iterSchemata` + `getFields`),
     accepting both `Interface.field` and `Interface-field`. Fail closed for unknown/missing
     config and fix the empty-list override behavior so `[]` means "no fields".
   - Keep an explicit always-allowed set only if needed (e.g. `title`), and keep layout/
     metadata policy separate from the registry list.

2. **Primary enforcement: custom `IDeserializeFromJson` adapter for `DynamicPageRow`.**
   - Register an adapter `provides=IDeserializeFromJson` for
     `cs_dynamicpages.content.dynamic_page_row.IDynamicPageRow` + `Interface`.
   - In `__call__`, obtain the JSON `data` (or accept the passed `data`), determine the
     effective row type (reject `row_type` changes or use `data["row_type"]` if editable),
     look up the allowed field names, and:
     - reject disallowed schema keys with `BadRequest` (or at least strip them);
     - explicitly reject/strip `layout`, `ordering`, `sort` for the inline-editable endpoint
       or apply the same policy;
     - pass the filtered `data` to `super().__call__(..., data=filtered)` so all
       `plone.restapi` validation, data-manager checks, events and field deserializers still
       run.
   - If featured inline editing is included, add equivalent handling for
     `IDynamicPageRowFeatured` resolving the parent row's `row_type` (or a dedicated field
     whitelist).
   - Add integration tests analogous to `tests/test_dxcontent_deserializer.py` and
     `origin/feature/improve-block-editing:src/cs_dynamicpages/tests/test_block_editing_forms.py`:
     allowed field updates succeed; disallowed field (e.g. `related_image` on text-view) is
     rejected/unchanged; `row_type`, `layout`/`ordering` policy covered; `null`/required
     field behavior; locked-object 403; unprivileged user 403; registry override and
     `IRowTypeMetadata` defaults.

3. **If in-place editing should be narrower than the registry, add a dedicated service.**
   - Follow `src/cs_dynamicpages/api/services/` (`plone:service` registration,
     `permission="cmf.ModifyPortalContent"`, context `IDynamicPageRow`).
   - Parse with `json_body`, check lock, filter to the intersection of
     `each_row_type_fields` and the inline-editable content-field subset from the final
     design, then delegate to `IDeserializeFromJson(..., data=filtered)`.
   - Send `X-CSRF-TOKEN` from the browser and do **not** mark the request
     `IDisableCSRFProtection`. Return explicit 400/403 errors for disallowed fields rather
     than silently accepting.

4. **Fix the client configuration read.**
   - Do not use `/@registry/...` from the edit view for normal editors (permission
     `ManagePortal` will deny them). Either embed the allowed fields for the current row in
     the page (like the branch's `row_form.pt` `data-config` approach,
     `origin/feature/improve-block-editing:src/cs_dynamicpages/browser/row_form.pt:10-15`)
     or add a read-only endpoint exposing the per-context whitelist to users with
     `ModifyPortalContent`.
   - Keep the JS hiding as UX only; never treat the client list as authoritative.

## Open decisions to resolve in the design spec

- Should `row_type` itself be editable via inline editing? (Map says layout/structure
  fields including `row_type` are out of scope.) If yes, define atomic semantics when
  `row_type` changes in the same request as field values.
- Should generic `PATCH /row-url` be restricted for all REST clients (deserializer adapter),
  or only the new in-place editing endpoint (custom service), or both?
- Which fields are in the inline-editable content subset (map lists title, description,
  text, link_text/link_url, related_image + image_position), and how does that intersect the
  registry list? Layout fields (`width`, spacing, columns, extra_class, query) remain
  out of scope even if present in `row_type_fields`.
- How should `DynamicPageRowFeatured` inline editing be whitelisted (parent row type vs
  separate config)?
- Should disallowed fields return `400 Bad Request` or be silently ignored like default
  `plone.restapi` behavior? Explicit error is recommended for debugging/invariant
  visibility; at minimum the state must remain unchanged.

## Sources

- Repo files (worktree `/tmp/opencode/research-server-side-field-whitelist`):
  - `src/cs_dynamicpages/browser/static/edit_dynamicpagerow.js:29-176`
  - `src/cs_dynamicpages/controlpanels/dynamic_pages_control_panel/controlpanel.py:21-40,92-262`
  - `src/cs_dynamicpages/content/dynamic_page_row.py:21-65`
  - `src/cs_dynamicpages/content/dynamic_page_row_featured.py:13-19`
  - `src/cs_dynamicpages/profiles/default/types/DynamicPageRow.xml:34-65`
  - `src/cs_dynamicpages/profiles/default/types/DynamicPageRowFeatured.xml:24-53`
  - `src/cs_dynamicpages/indexers/content_index_extender.py:22-27,43-55`
  - `src/cs_dynamicpages/utils.py:26-49,84-111`
  - `src/cs_dynamicpages/browser/body_class.py:18-26`
  - `src/cs_dynamicpages/browser/static/delete-row.js:93-105`
  - `src/cs_dynamicpages/api/services/apply_template/post.py:14-53`
  - `src/cs_dynamicpages/api/services/apply_template/configure.zcml:7-13`
  - `src/cs_dynamicpages/api/services/templates/post.py:11-39`
  - `src/cs_dynamicpages/api/services/templates/delete.py:10-34`
  - `src/cs_dynamicpages/api/services/templates/configure.zcml:7-20`
  - `src/cs_dynamicpages/api/services/purge/configure.zcml:6-13`
  - `src/cs_dynamicpages/browser/static/templates.js:1-31`
- Remote branch `origin/feature/improve-block-editing` (read via
  `git show origin/feature/improve-block-editing:<path>`):
  - `src/cs_dynamicpages/browser/forms.py:1-165`
  - `src/cs_dynamicpages/browser/configure.zcml:17-32`
  - `src/cs_dynamicpages/browser/row_form.pt:10-15`
  - `src/cs_dynamicpages/interfaces.py:12-32`
  - `src/cs_dynamicpages/utils.py:84-149`
  - `src/cs_dynamicpages/tests/test_block_editing_forms.py:24-115`
- Installed `plone.restapi` 9.15.4 (`.venv/lib/python3.12/site-packages/plone/restapi/`):
  - `services/__init__.py:12-29` (UseRESTAPI check)
  - `services/content/update.py:9-48` (ContentPatch)
  - `services/content/configure.zcml:27-39` (PATCH permission)
  - `services/content/add.py:55-98` (folder POST uses same deserializer)
  - `deserializer/dxcontent.py:28-170` (default deserializer)
  - `deserializer/mixins.py:7-33` (ordering/sort)
  - `interfaces.py:89-91` (`IDeserializeFromJson`)
  - `serializer/schema.py:43-62` (`_check_permission`)
  - `services/registry/configure.zcml:6-20`, `get.py:33-37`, `update.py:12-35`
  - `permissions.py:1-4`, `profiles/default/rolemap.xml:1-9`
  - `tests/test_dxcontent_deserializer.py:107-119`, `tests/dxtypes.py:272-273`
- Installed Plone/autoform/protect sources:
  - `plone/autoform/directives.py:177-180`, `interfaces.py:18-19`,
    `supermodel.txt:80-82` (`write_permission`)
  - `plone/protect/auto.py:142-234`, `plone/protect/authenticator.py:60-118` (CSRF)
  - `plone/dexterity/fti.py:124-138` (default edit permission/actions)
  - `plone/restapi/deserializer` default adapter registration:
    `plone/restapi/deserializer/configure.zcml:8`
- Official documentation:
  - Customizing the API / Deserialization:
    https://plonerestapi.readthedocs.io/en/stable/usage/customization.html
  - Registry endpoint (`cmf.ManagePortal` requirement):
    https://6.docs.plone.org/plone.restapi/docs/source/endpoints/registry.html
  - Authentication and permissions:
    https://6.docs.plone.org/plone.restapi/docs/source/usage/authentication.html
  - CSRF protection in Plone:
    https://6.docs.plone.org/classic-ui/csrf.html
  - Content manipulation (`PATCH`):
    https://6.docs.plone.org/plone.restapi/docs/source/usage/content.html
