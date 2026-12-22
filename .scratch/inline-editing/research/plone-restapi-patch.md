# plone.restapi `PATCH` behavior for `DynamicPageRow` / `DynamicPageRowFeatured` fields

## Question

Zein da plone.restapi `PATCH` bidez `DynamicPageRow` / `DynamicPageRowFeatured` eremuak (`title`, `description`, `text`, `link_text`, `link_url`, `related_image`, `image_position`) eguneratzeko portaera zehatza?

Investigate:

- Which fields are accepted and how they are validated (especially `related_image` RelationList/RelationChoice and rich text).
- Whether `IObjectModifiedEvent` / action events fire, and whether that triggers the existing reindex (`index_contents_in_parents`) and cache purge subscribers.
- CSRF/auth/permission requirements (`X-CSRF-TOKEN`, `Modify portal content`, `X-Requested-With`).
- Whether there is a standard way to get the re-rendered HTML fragment for a row/featured after saving (or whether the page must reload).
- Primary sources: official plone.restapi docs, the installed plone.restapi source in the main repo's `.venv`, and this repo's subscribers/cache code.

Source shorthand used below:

- `SP` = `/home/lur/instances/dynamicpages_folder/cs_dynamicpages/.venv/lib/python3.12/site-packages` (installed `plone_restapi-9.15.4.dist-info`).
- Repo paths are relative to this worktree (`/tmp/opencode/research-plone-restapi-patch`).

---

## Short answer

- **PATCH works out of the box** on both `DynamicPageRow` and `DynamicPageRowFeatured` via `PATCH <object-url>` with `Accept: application/json` (or the `/++api++` prefix). The service is registered for `IContentish` with permission `cmf.ModifyPortalContent` (`"Modify portal content"`), and requires an authenticated user who has that permission on the object.
- **All seven fields are writable through the standard Dexterity deserializer** because `plone.basic`, `plone.richtext`, `cs_dynamicpages.link_info` and `cs_dynamicpages.related_image` are enabled on both FTIs. Unknown, read-only, or write-permission-denied fields in the JSON body are **silently ignored**, not rejected.
- **Validation** is the generic `plone.restapi` field-deserialization + Zope schema validation:
  - `title`: required `TextLine`; `null` or empty string → 400.
  - `description`: optional `Text`; `null`/empty clears to `""`.
  - `text`: `plone.richtext` `RichText` field; accepts raw HTML string or `{data, content-type, encoding}` object; stored raw HTML is only unescaped, not sanitized at write time; sanitization/output filtering happens when rendered/transformed to `text/x-html-safe`.
  - `link_text` / `link_url`: optional `TextLine`; stripped, empty/`null` clears; no URL syntax validation and no `resolveuid` rewriting (the behavior is not `ILink`); URL resolution happens at render time.
  - `related_image`: `RelationList` of `RelationChoice`, `max_length=1`, vocabulary `cs_dynamicpages.RelatedImageSource`. Accepts UID/path/URL/intid or `{"@id": ...}`; a single value is wrapped into a list; more than 1 value or an unresolvable/non-catalogued target → 400. Server-side validation does **not** restrict to image types (`plone.image_objects` only configures the ContentBrowser widget).
  - `image_position`: required `Choice` with tokens `left` / `right`; accepts token string or `{"token": ...}`; invalid/`null` → 400.
- **Events:** PATCH fires a single `zope.lifecycleevent.ObjectModifiedEvent` when at least one field actually changed (not when values are identical), and does **not** fire `IActionSucceededEvent` (no workflow transition). Therefore the repo's existing `IObjectModifiedEvent` subscribers for `index_contents_in_parents` and cache purge **do run**; the `IActionSucceededEvent` subscribers are irrelevant for PATCH. The row/featured object itself is also reindexed by `plone.dexterity`'s own `IObjectModifiedEvent` subscriber, and `related_image` relations are re-registered by z3c.relationfield/plone.app.relationfield subscribers on the same event.
- **Auth/CSRF:** Basic auth or JWT `Authorization: Bearer <token>` works (repo rule: use JWT). In the installed Plone 6.1.4/plone.protect/plone.restapi stack, `PATCH` is **not** checked by `plone.protect`'s automatic CSRF transform because `plone.transformchain.zpublisher.applyTransform()` skips all non-GET/POST requests as "evil WebDAV"; the plone.restapi PATCH tests also send no `X-CSRF-TOKEN`. `X-Requested-With` is not used or required anywhere in `plone.restapi`/`plone.protect`. Sending `X-CSRF-TOKEN` from same-origin JS is harmless and consistent with existing repo JS, but is not required for PATCH in this stack.
- **Fragment rendering:** There is **no standard plone.restapi endpoint that returns a re-rendered HTML fragment** after PATCH. PATCH returns `204 No Content` by default, or `200` with JSON if `Prefer: return=representation` is sent (still JSON, not HTML). The `DynamicPageRow` browser view registered under its `row_type` (for example `/row-url/@@cs_dynamicpages-slider-view`) returns a bare template fragment and could be fetched with `Accept: text/html` as an implementation detail, but `DynamicPageRowFeatured` has no independent fragment view — its `view` is a 301 redirect to the parent page. The existing repo pattern is a full page reload after inline mutations (`delete-row.js`), and for a first prototype reload (or a small custom fragment endpoint/view) is the realistic route.

---

## 1. Request shape, response codes, and generic deserialization

- PATCH service registration: `SP/plone/restapi/services/content/configure.zcml:27-39` registers `ContentPatch` for `IPloneSiteRoot` and `IContentish` with permission `cmf.ModifyPortalContent`. The service is only reached when the request is negotiated as a REST request (send `Accept: application/json`, as all repo JS does, or use `/++api++`; negotiation only recognizes an `Accept` header with exactly one media type: `SP/plone/rest/negotiation.py:19-36`).
- `ContentPatch.reply()` (`SP/plone/restapi/services/content/update.py:12-48`):
  1. If `is_locked(context, request)` → 403 `{"error": {"type": "Forbidden", "message": "Resource is locked."}}` (`update.py:14-16`; lock helper requires matching `Lock-Token` header when locked: `SP/plone/restapi/services/locking/__init__.py:69-82`). Both content types enable `plone.locking` (`src/cs_dynamicpages/profiles/default/types/DynamicPageRow.xml:49`, `DynamicPageRowFeatured.xml:45`).
  2. Gets `IDeserializeFromJson` adapter; if none → 501 (`update.py:18-29`).
  3. Calls `deserializer()`; `DeserializationError` (malformed JSON / body not a dict) → 400 with `type: "DeserializationError"` (`update.py:31-35`; JSON body parsing at `SP/plone/restapi/deserializer/__init__.py:7-17`).
  4. Default response: `reply_no_content()` → **204 No Content** (`update.py:48`; `SP/plone/restapi/services/__init__.py:37-39`).
  5. If header `Prefer: return=representation` → **200 OK** with the object JSON serialized via `ISerializeToJson` (`update.py:37-46`).
- Field validation errors are collected and raised as `zExceptions.BadRequest` (`SP/plone/restapi/deserializer/dxcontent.py:55-63`), not `DeserializationError`; plone.rest's `ErrorHandling` serializes unhandled exceptions to JSON and sets the HTTP status from the exception type (`SP/plone/rest/errors.py:43-58`), so `BadRequest` becomes **400** with field errors in the body (see test `test_patch_document_will_not_delete_value_with_null_if_required`: `SP/plone/restapi/tests/test_content_patch.py:64-77`).
- The deserializer iterates every schema from `iterSchemata(context)`, which yields the type's own schema plus all enabled behavior form schemata (`SP/plone/dexterity/utils.py:58-65, 68-103`). It skips fields that are `readonly`, whose data manager `canWrite()` is false, or whose `write_permission` is not satisfied (`dxcontent.py:86-103`). Unknown keys in the JSON body are never visited, so they are silently ignored. For the seven fields in question there are no `write_permission` directives; access is governed by the service permission.
- For each key found in the body:
  - `null` on a non-required field sets `field.missing_value` and marks the field changed only if `dm.get()` was truthy (`dxcontent.py:106-110`).
  - `null` on a required field appends a validation error (`dxcontent.py:111-121`).
  - Otherwise the bound `IFieldDeserializer` adapter is called; `ValueError` and `ValidationError` become field errors; successful values are compared with `dm.get()` and only written + marked changed when `value != current_value` (`dxcontent.py:124-154`).
- `IObjectModifiedEvent` is notified once at the end, with descriptions listing changed interfaces/field names, only if `self.modified` is non-empty and `create=False` (`dxcontent.py:74-78, 172-178`). Sending only identical values (or only ignored/unknown fields) therefore produces no modified event.

## 2. Field-by-field behavior

Both content types enable the relevant behaviors:

- `DynamicPageRow` FTI: `plone.basic` (line 41), `cs_dynamicpages.link_info` (50), `cs_dynamicpages.related_image` (51), `plone.richtext` (61) — `src/cs_dynamicpages/profiles/default/types/DynamicPageRow.xml:41-61`.
- `DynamicPageRowFeatured` FTI: `plone.basic` (37), `cs_dynamicpages.link_info` (46), `cs_dynamicpages.related_image` (47), `plone.richtext` (50) — `src/cs_dynamicpages/profiles/default/types/DynamicPageRowFeatured.xml:37-50`.
- `DynamicPageRow`'s own Python schema only adds `row_type` (`src/cs_dynamicpages/content/dynamic_page_row.py:21-29`); `DynamicPageRowFeatured`'s own schema is empty (`src/cs_dynamicpages/content/dynamic_page_row_featured.py:13-14`). All seven fields come from behaviors.

### 2.1 `title`

- Defined in `plone.basic`/`IBasic`: `schema.TextLine(required=True)` (`SP/plone/app/dexterity/behaviors/metadata.py:68-70`).
- Deserialized by `TextLineFieldDeserializer`: `fromUnicode`, then strip; whitespace-only becomes `missing_value` and is validated; non-string values skip `fromUnicode` and go straight to validation (`SP/plone/restapi/deserializer/dxfields.py:59-71`). `TextLine` forbids `\n`/`\r` (`SP/zope/schema/_bootstrapfields.py:560-564`).
- `null` → 400 `"title is a required field. Setting it to null is not allowed."` (`dxcontent.py:111-121`; tested at `test_content_patch.py:64-77`). Empty string also becomes `missing_value` (`None`) and fails required validation (`_bootstrapfields.py:287-292`).
- Returned as a JSON string. Templates output it escaped (`${context/Title}` etc.).

### 2.2 `description`

- Defined in `IBasic`: `schema.Text(required=False, missing_value="")` (`metadata.py:72-79`).
- Uses the generic `DefaultFieldDeserializer`: strings go through `IFromUnicode.fromUnicode()` which validates (`SP/plone/restapi/deserializer/dxfields.py:39-54`); `null` sets missing value `""` (`dxcontent.py:106-110`; tested at `test_content_patch.py:50-62`).
- Returned as plain string. Templates render it escaped (`${context/Description}`), not as HTML.

### 2.3 `text` (rich text)

- Defined in `plone.richtext`/`IRichTextBehavior`: `text = RichTextField(title=_("Text"), required=False)` (`SP/plone/app/contenttypes/behaviors/richtext.py:22-30`).
- `RichText` defaults: `default_mime_type="text/html"`, `output_mime_type="text/x-html-safe"`, `allowed_mime_types=None`, `max_length=None` (`SP/plone/app/textfield/__init__.py:20-37`). Because both constraints are `None` for `plone.richtext`, the field validation here does not reject HTML MIME types or enforce a length; value validation also checks `constraint()` (`__init__.py:55-68`).
- Deserialization (`SP/plone/restapi/deserializer/dxfields.py:287-308`):
  - accepts a plain string as raw HTML, or a dict `{ "data": ..., "content-type": ..., "encoding": ... }` (defaults: `content-type` = field default `text/html`, `encoding` = `"utf8"`, missing `data` = `""`);
  - runs `html.parser.unescape(data)` on the string (so `&#x27;` becomes `'` — tested at `test_content_patch.py:183-196`);
  - constructs `RichTextValue(raw=..., mimeType=content_type, outputMimeType=field.output_mime_type, encoding=encoding)` and validates it.
  - `null` for this non-required field sets `missing_value` (`None`) via the generic branch.
- Storage/rendering boundary: PATCH stores **raw** HTML without running `safe_html`. The output transform to `text/x-html-safe` happens via `RichTextValue.output_relative_to(context)` → `ITransformer` → `portal_transforms.convertTo("text/x-html-safe", ...)` (`SP/plone/app/textfield/value.py:88-117`, `SP/plone/app/textfield/transform.py:17-80`). The repo templates render rich text with `replace="structure .../text/output"` (`src/cs_dynamicpages/views/featured_view.pt:37`, `features_view.pt:56`, `accordion_view.pt:36`), so the output-side transform is the XSS/security boundary.
- **Important GET/PATCH asymmetry**: GET serialization of `IRichTextValue` returns the transformed `output_relative_to(context)` as `"data"`, while `"content-type"` is the stored `mimeType` and `"encoding"` the stored encoding (`SP/plone/restapi/serializer/converters.py:179-193`). Thus a client reading `GET ...` receives output-filtered HTML (safe HTML / `resolveuid` and image-output filters), not necessarily the original `raw`; PATCHing that value back stores the transformed HTML as the new raw value. Plan for this if exact raw preservation matters.

### 2.4 `link_text` and `link_url`

- Defined in `ILinkInfo` as optional `schema.TextLine` fields (`src/cs_dynamicpages/behaviors/link_info.py:18-37`); `link_url` only gets a `LinkFieldWidget` form hint.
- Both use `TextLineFieldDeserializer`: string values are stripped; whitespace-only becomes `missing_value`; validated (`SP/plone/restapi/deserializer/dxfields.py:59-71`). `null` clears via the generic branch. There is no URL syntax validation at field level.
- The behavior does **not** implement `plone.app.contenttypes.interfaces.ILink`, so the `LinkTextLineFieldDeserializer` that converts internal URLs to `resolveuid/...` (`dxfields.py:74-86`) does not apply to `link_url`.
- URL resolution happens at render time in `DynamicPageRow.url()` / `DynamicPageRowFeatured.url()` using `replace_link_variables_by_paths(self, self.link_url.strip())` + `absolute_target_url()` (`src/cs_dynamicpages/content/dynamic_page_row.py:81-86`; `dynamic_page_row_featured.py:30-51`). Note the featured implementation catches resolution errors and returns `""` (`dynamic_page_row_featured.py:39-51`), while `DynamicPageRow.url()` has no try/except around `replace_link_variables_by_paths` (`dynamic_page_row.py:81-86`).

### 2.5 `related_image` (RelationList / RelationChoice)

- Field definition in `IRelatedImage`:
  - `ImageRelationList` is a subclass of `z3c.relationfield.schema.RelationList` (`src/cs_dynamicpages/behaviors/related_image.py:55-61`);
  - `related_image = ImageRelationList(default=[], max_length=1, value_type=RelationChoice(vocabulary="cs_dynamicpages.RelatedImageSource"), required=False)` (`related_image.py:72-79`);
  - vocabulary adapter delegates to `plone.app.multilingual.RootCatalog` when available, otherwise `plone.app.vocabularies.Catalog` (`related_image.py:36-49`), registered as utility `cs_dynamicpages.RelatedImageSource` in `src/cs_dynamicpages/behaviors/configure.zcml` and related_image behavior at lines 64-75.
- **Accepted PATCH payloads**:
  - `RelationList` provides `ICollection`, so it goes through `CollectionFieldDeserializer` (`SP/plone/restapi/deserializer/dxfields.py:159-179`). A non-list value is wrapped into a single-element list (`dxfields.py:162-164`). So `"<uid>"`, `"/path"`, an intid, or `{"@id": ...}` are all accepted as a one-element list.
  - Each element is deserialized by `RelationChoiceFieldDeserializer` (`SP/plone/restapi/deserializer/relationfield.py:14-60`):
    - `dict` → takes `value["@id"]` (this matches the summary dict returned by GET; note a dict without `"@id"` will raise `KeyError`, not be converted into a validation error by this adapter);
    - `int` → resolved as intid via `IIntIds.queryObject` (`relationfield.py:26-30`);
    - `str` starting with `portal.absolute_url()` → `portal.restrictedTraverse` by URL (`relationfield.py:36-39`);
    - `str` starting with `/` → `portal.restrictedTraverse` by path (`relationfield.py:40-43`);
    - any other `str` → resolved as UID via `portal_catalog(UID=value)` (`relationfield.py:44-50`);
    - if unresolved, sets response status 400 and raises `ValueError("Could not resolve object for ...")` (`relationfield.py:52-57`); after resolution it calls `self.field.validate(obj)` (`relationfield.py:59`).
  - `RelationChoice` inherits `zope.schema.Choice`; validation checks `value not in vocabulary` and raises `ConstraintNotSatisfied` (`SP/zope/schema/_field.py:468-477`). The default catalog vocabulary contains catalogued content; it does **not** filter by `portal_type`, so a PATCH can link a non-image object even though the ContentBrowser widget only offers image types (`src/cs_dynamicpages/adapters/patterns.py:47-52` sets `selectableTypes` from registry `plone.image_objects`, a UI-only constraint).
  - `max_length=1` is inherited from `RelationList` → `List` → `Collection` → `MinMaxLen._validate` (`SP/zope/schema/_bootstrapfields.py:496-518`; sequence/value validation at `SP/zope/schema/_field.py:767-779`), so two or more elements → `TooLong` → 400.
  - `null` on this non-required field sets `missing_value` through the generic branch; `RelationListDataManager.set` normalizes falsy to `[]` and builds `RelationValue(to_id)` items using intids (`SP/plone/app/relationfield/widget.py:133-142`). `[]` clears the relation.
- **Stored/serialized value**:
  - The relation data manager for `IRelationList` converts objects to/from `RelationValue` (`SP/plone/app/relationfield/widget.py:107-142`).
  - GET serialization (`SP/plone/restapi/serializer/relationfield.py:17-50`): `RelationListFieldSerializer` filters out broken relations (`el.to_id` false); each `RelationValue` is serialized to a short summary with `metadata_fields=["UID"]` (`relationfield.py:19-24`), i.e. at minimum `@id`, `@type`, `description`, `review_state`, `title`, `type_title` from the summary serializer (`SP/plone/restapi/serializer/summary.py:18-31, 85-107`) plus `UID`.
  - The summary dict can be sent back directly in a PATCH list because `RelationChoiceFieldDeserializer` accepts `{"@id": ...}`.
- **Relation catalog side effects**: On `IObjectModifiedEvent`, `z3c.relationfield.event.updateRelations` reindexes outgoing relations (`SP/z3c/relationfield/event.py:62-87`, subscriber registration `SP/z3c/relationfield/configure.zcml`), and `plone.app.relationfield.event.update_behavior_relations` re-registers relations found on behaviors (`SP/plone/app/relationfield/event.py:8-35`, subscriber at `SP/plone/app/relationfield/configure.zcml:42-46`). These run on the same `ObjectModifiedEvent` that PATCH fires, after the field data manager has written `RelationValue`s.

### 2.6 `image_position`

- Defined as `schema.Choice(vocabulary="cs_dynamicpages.ImagePosition", required=True, default="left")` (`src/cs_dynamicpages/behaviors/related_image.py:86-92`).
- Vocabulary terms are tokens/values `"left"` and `"right"` with titles `Left`/`Right` (`src/cs_dynamicpages/vocabularies/image_position.py:18-46`).
- Deserialized by `ChoiceFieldDeserializer`: accepts a raw token string or `{"token": ...}` (the GET representation is `{"token": ..., "title": ...}` per `ChoiceFieldSerializer` at `SP/plone/restapi/serializer/dxfields.py:48-63`), resolves through the tokenized vocabulary, then validates (`SP/plone/restapi/deserializer/dxfields.py:145-156`).
- Invalid values raise `ConstraintNotSatisfied` → 400 (`SP/zope/schema/_field.py:468-477`); `null` → 400 required-field error (`dxcontent.py:111-121`).

## 3. Events, reindex, cache purge

- PATCH notifies only `zope.lifecycleevent.ObjectModifiedEvent` (`SP/plone/restapi/deserializer/dxcontent.py:74-78`). This is confirmed by the upstream test registering handlers for created/will-be-added/added/modified and asserting only `ObjectModifiedEvent` fired (`SP/plone/restapi/tests/test_content_patch.py:157-181`).
- PATCH does **not** call `doActionFor` or notify `Products.CMFCore.interfaces.IActionSucceededEvent`; action events belong to workflow transitions (the REST workflow transition service uses `wftool.doActionFor(...)`: `SP/plone/restapi/services/workflow/transition.py:110-114`). The repo subscribes both by design, but only the `IObjectModifiedEvent` branch is triggered by PATCH.
- Because `ObjectModifiedEvent` is a real lifecycle event, all existing subscribers run:
  - **Object itself reindexed**: `plone.dexterity` subscribes `IDexterityContent` + `IObjectModifiedEvent` → `reindexOnModify` calls `content.reindexObject()` (`SP/plone/dexterity/configure.zcml:20-25`, `SP/plone/dexterity/content.py:818-827`). Both row and featured are Dexterity content, so the edited object itself is reindexed.
  - **Parent/showing content reindexed**: repo subscribers in `src/cs_dynamicpages/subscribers/configure.zcml:8-42` call `handler` for `IDynamicPageRow`/`IDynamicPageRowFeatured` on `IObjectModifiedEvent`. The handler climbs the tree (`Featured` → parent `DynamicPageRow` → `DynamicPageFolder` → parent content) and calls `content.reindexObject()` on the content showing the row (`src/cs_dynamicpages/subscribers/index_contents_in_parents.py:5-30`). This also refreshes the rich-text-derived index data built by `content_index_extender` (`src/cs_dynamicpages/indexers/content_index_extender.py:9-27, 30-40, 68-104`).
  - **Repo cache purge**: repo subscribers in `src/cs_dynamicpages/cache/configure.zcml:8-42` invoke purge handlers on `IObjectModifiedEvent`. For a row, `purge()` notifies `Purge(context)`, and if its parent is a `DynamicPageFolder`, also purges the folder and grandparent (`src/cs_dynamicpages/cache/dynamic_page_row.py:5-25`; `purge_item_from_cache` simply `notify(Purge(context))` at `src/cs_dynamicpages/cache/utils.py:5-11`). For a featured item, it purges itself and delegates to the parent row's purge when the parent is a `DynamicPageRow`, thereby also purging the folder and grandparent (`src/cs_dynamicpages/cache/dynamic_page_row_featured.py:6-19`).
  - **Stock plone.app.caching** also re-dispatches `Purge` on `IObjectModifiedEvent` for content whose type is in `purgedContentTypes` (`SP/plone/app/caching/purge.py:229-232`).
  - **Relations**: relation subscribers listed in §2.5 run on the same event, updating the relation catalog.
- Caveats:
  - No `ObjectModifiedEvent` (thus no reindex/purge/relation update) if every posted value equals the current value, because `should_change` is false for all fields (`dxcontent.py:139-154`).
  - Validation errors are raised before the notify block (`dxcontent.py:55-63` vs `74-78`), so a rejected PATCH fires no modified event and triggers no purge/reindex.
  - The repo's `@purge` POST endpoint (`src/cs_dynamicpages/api/services/purge/post.py`, registered `src/cs_dynamicpages/api/services/purge/configure.zcml`) exists for explicit manual purge; it is not needed for normal field PATCH because the subscribers already fire.

## 4. Authentication, permissions, CSRF, headers

- Authentication: plone.restapi uses Plone PAS; official docs document HTTP Basic and JWT (`@login`, `@login-renew`, `Authorization: Bearer <token>`) — `https://github.com/plone/plone.restapi/blob/main/docs/source/usage/authentication.md` (local copy lines 10-75). For this repo, follow `AGENTS.md`: use JWT Bearer tokens for API auth, never embedded credentials/basic auth in implementation code.
- Permissions:
  - PATCH service requires `cmf.ModifyPortalContent` (`SP/plone/restapi/services/content/configure.zcml:27-39`), i.e. permission title `"Modify portal content"`.
  - Every REST service additionally checks `plone.restapi: Use REST API`; that permission is granted to `Anonymous` by default (`SP/plone/restapi/permissions.py:1-4`; `SP/plone/restapi/profiles/default/rolemap.xml:1-8`; check in `SP/plone/restapi/services/__init__.py:17-29`).
  - Authenticated user without modify permission gets 401 Unauthorized from the web service (test `test_patch_document_returns_401_unauthorized`: `SP/plone/restapi/tests/test_content_patch.py:117-124`). Anonymous/no credentials likewise cannot satisfy `Modify portal content`.
  - The custom add permissions in `src/cs_dynamicpages/permissions.zcml`/`rolemap.xml` only govern adding rows/folders; they do not replace `Modify portal content` for PATCH.
  - `ContentPatch` checks object lock before anything else; a locked row/featured returns 403 unless the request carries the matching `Lock-Token` header (`update.py:14-16`; `SP/plone/restapi/services/locking/__init__.py:69-82`).
- CSRF:
  - The PATCH service does **not** apply `IDisableCSRFProtection` (and unlike many POST services, has no such code in `update.py`). The relevant automatic CSRF enforcement is `plone.protect.auto.ProtectTransform` (`SP/plone/protect/configure.zcml:35-38`), which verifies `_authenticator` or `X-CSRF-TOKEN` for authenticated users when the request caused ZODB writes (`SP/plone/protect/auto.py:142-185, 229-237`; token accepted from header at `SP/plone/protect/authenticator.py:60-83`).
  - However, `plone.transformchain.zpublisher.applyTransform()` skips transforms entirely when `isEvilWebDAVRequest(request)` is true, and that helper returns true for any method not in `GET`/`POST` (`SP/plone/transformchain/zpublisher.py:33-49, 72-77`). PATCH is therefore not passed through `ProtectTransform` in this stack.
  - Consistent with that, the installed upstream functional tests PATCH with Basic auth and **no** `X-CSRF-TOKEN` and receive 204 (`SP/plone/restapi/tests/test_content_patch.py:39-48`; all other PATCH tests in that file also omit the token).
  - Practical implication: for same-origin browser JS, include `X-CSRF-TOKEN: <input name="_authenticator">` (or `JsonConfig`/`document.querySelector` value) for consistency with existing repo JS (`src/cs_dynamicpages/browser/static/delete-row.js:96-105`, `purge.js:29-38`), and because it is harmless/required if the request method or CSRF configuration changes; but do not rely on CSRF protection for PATCH in this stack. Using JWT Bearer rather than cookie auth also reduces CSRF exposure.
  - `X-Requested-With` is **not** required or consulted by `plone.restapi` or `plone.protect` for PATCH; a grep of installed packages finds no reference outside a CORS allow-list test (`SP/plone/restapi/tests/test_tus.py:589`).
  - Also send `Accept: application/json` (as existing repo JS does: `delete-row.js:99`, `purge.js:32`); without REST negotiation a PATCH would not resolve to the REST service.

## 5. Getting re-rendered HTML after saving

- `plone.restapi` exposes JSON only. `PATCH` responses are 204 empty or 200 JSON with `Prefer: return=representation` (`SP/plone/restapi/services/content/update.py:37-48`; official docs: `https://github.com/plone/plone.restapi/blob/main/docs/source/usage/content.md` — section "Updating a Resource with PATCH"). `GET <object-url>` with `Accept: application/json` returns serialized fields/metadata JSON (`SP/plone/restapi/services/content/get.py:7-17`), not rendered HTML. I cannot find official documentation for a plone.restapi HTML-fragment/rendered-element endpoint.
- Plone browser views that currently produce the row markup:
  - `DynamicPageRow` has its own `view` (which is a full-page template that 301-redirects to the parent dynamic page: `src/cs_dynamicpages/views/configure.zcml:79-86`; `dynamic_page_row_view.pt:22`) plus one registered template per row type under `cs_dynamicpages-*` names (`configure.zcml:90-150`). Most row-type templates are bare fragments without `main_template` (e.g. `featured_view.pt`, `slider_view.pt`, `features_view.pt`, `accordion_view.pt`), and `DynamicPageRow.render(request)` renders them via `api.content.get_view(name=self.row_type, context=self, ...)` (`src/cs_dynamicpages/content/dynamic_page_row.py:67-79`). So a normal authenticated `GET <row-url>/@@<row_type>` (for example `@@cs_dynamicpages-slider-view`) with `Accept: text/html` returns the re-rendered row fragment. This is a Classic UI browser view, not a documented REST endpoint; it does not include the outer `<section class="dynamic-row ...">` wrapper/edit toolbar from `dynamic_view.pt` (wrapper is `dynamic_view.pt:45-64, 297-301`) and is not a formal API contract.
  - `DynamicPageRowFeatured` has no dedicated fragment view: its only registered `view` uses `dynamic_page_row_featured_view.pt`, which loads `main_template` and immediately 301-redirects to the parent page (`src/cs_dynamicpages/views/configure.zcml:28-35`; `dynamic_page_row_featured_view.pt:22`). Featured items are rendered inside the parent row's templates by querying children (`SliderView.elements()`: `src/cs_dynamicpages/views/slider_view.py:18-24`; templates e.g. `slider_view.pt:23-60`, `features_view.pt:12-57`, `accordion_view.pt:13-37`). Therefore after editing a featured item, the practical fragment-level refresh is the **parent row** view fragment, not the featured object's URL.
- Existing repo behavior for mutations already uses full page reload after deletion (`src/cs_dynamicpages/browser/static/delete-row.js:112-123`), and add-row redirects to the dynamic page (`src/cs_dynamicpages/views/dynamic_page_folder_view.py:44-83`).
- Recommendations:
  1. For the first inline-editing prototype, after a successful `PATCH`, either `window.location.reload()` or update the DOM from the JSON representation (`Prefer: return=representation` / what was sent) and accept a manual reload for complex layouts; this is the lowest-risk path and matches existing repo UX.
  2. If seamless in-place refresh is required, implement a small explicit HTML-fragment view/endpoint (or fetch the existing row-type browser view fragment) that renders exactly the row/featured subtree with verified View/Modify permissions, and swap only the content container. Do not rely on reusing `DynamicPageRowFeatured`'s `view` (it redirects) and do not treat JSON `Prefer: return=representation` as HTML.
  3. For `related_image` changes, remember that re-rendering depends on the stored relation resolving to an image-like object (`related_image_object()` / `FeaturedView.related_image()`: `src/cs_dynamicpages/content/dynamic_page_row_featured.py:24-28`, `src/cs_dynamicpages/views/featured_view.py:12-16`); server-side PATCH validation permits non-image catalog targets, so if that matters enforce allowed types in a custom deserializer/constraint or pre-validate in UI.

## 6. Concrete implications for the inline-editing design

- **Field whitelist is not server-enforced by default**: PATCH accepts any writable schema field (including layout fields like `row_type`, `width`, etc.) and silently ignores unknown keys; if inline editing should only allow the seven content fields, a server-side restriction is a separate piece of work (cf. ticket 04).
- **CSRF assumption**: do not build the UX around needing `X-CSRF-TOKEN` for PATCH, but include it on mutating requests anyway and use JWT Bearer/same-origin session carefully; `X-Requested-With` is unnecessary.
- **Event-driven side effects are automatic**: PATCHing a changed field is enough to trigger object reindex + parent content reindex + cache purge + relation catalog update; no custom call to `@@purge` or manual reindex is needed. Identical-value PATCHes do not trigger them.
- **HTML round-trip caveat**: GET returns transformed rich-text output in `text.data`; PATCH writes that as raw after unescape. If exact raw HTML/TinyMCE source preservation is important, either accept normalization or add a custom read/field serializer that exposes the raw value for editing.
- **Related image validation caveat**: server-side `related_image` validation is catalog-membership-based and does not check `portal_type in plone.image_objects`; max length 1 is enforced server-side. Accepts GET summary dicts, UIDs, paths, URLs, intids; a single value is accepted and wrapped.
- **No standard HTML fragment response**: plan for reload or a custom fragment render endpoint; `Prefer: return=representation` returns JSON only.

---

## Sources

### Official documentation (fetched from GitHub `plone/plone.restapi` main)

- Content PATCH behavior, `null` semantics, 204 default, `Prefer: return=representation` → 200: `https://github.com/plone/plone.restapi/blob/main/docs/source/usage/content.md` (sections "Updating a Resource with `PATCH`", "Successful Response (204 No Content)", "Successful Response (200 OK)"; local fetched copy lines 210-247).
- Authentication (Basic auth, JWT `@login`, Bearer header): `https://github.com/plone/plone.restapi/blob/main/docs/source/usage/authentication.md` (local fetched copy lines 10-75).
- Serialization of rich text (`{data, content-type, encoding}`) and relations (UID/path/URL/intid): `https://github.com/plone/plone.restapi/blob/main/docs/source/usage/serialization.md` (rich text lines 44-69; relations lines 199-265).

### Installed plone.restapi 9.15.4 + Plone stack source

- `SP/plone/restapi/services/content/configure.zcml:27-39` — PATCH service registration, permission `cmf.ModifyPortalContent`.
- `SP/plone/restapi/services/content/update.py:12-48` — lock check 403, deserializer invocation, 400 `DeserializationError`, 200 `Prefer: return=representation`, default 204.
- `SP/plone/restapi/deserializer/__init__.py:7-17` — JSON body parsing errors.
- `SP/plone/restapi/deserializer/dxcontent.py:38-80, 82-178` — iterSchemata field iteration, permissions, `null` handling, field deserialization/change detection, `ObjectModifiedEvent` notification.
- `SP/plone/restapi/deserializer/dxfields.py:39-71, 145-179, 287-308` — default/textline/choice/collection/richtext field deserializers.
- `SP/plone/restapi/deserializer/relationfield.py:14-60` — RelationChoice resolution (intid, URL, path, UID, dict `@id`) and validation.
- `SP/plone/restapi/serializer/relationfield.py:17-50` — relation summary serialization and broken filtering.
- `SP/plone/restapi/serializer/converters.py:179-193` — rich text GET serialization uses `output_relative_to(context)`.
- `SP/plone/restapi/serializer/summary.py:18-31, 85-107` — summary fields used for relation summaries.
- `SP/plone/restapi/tests/test_content_patch.py:39-196` — PATCH behavior tests: 204 without CSRF token, null clearing/required errors, 200 representation, malformed body 400, 501, 401, event only `ObjectModifiedEvent`, apostrophe unescape.
- `SP/plone/restapi/services/__init__.py:12-39` — `UseRESTAPI` permission check and `reply_no_content(status=204)`.
- `SP/plone/restapi/permissions.py:1-4`; `SP/plone/restapi/profiles/default/rolemap.xml:1-8` — REST permission defaults.
- `SP/plone/restapi/services/locking/__init__.py:69-82` — lock + `Lock-Token` behavior.
- `SP/plone/restapi/services/workflow/transition.py:110-114` — workflow transition service uses `doActionFor` (action events path).
- `SP/plone/rest/negotiation.py:19-36` — REST service negotiation requires a single media type in `Accept`.
- `SP/plone/rest/errors.py:43-58` — exception → JSON error + HTTP status mapping.
- `SP/plone/app/relationfield/widget.py:107-142` — `RelationListDataManager` get/set and `RelationValue` conversion.
- `SP/plone/app/relationfield/event.py:8-35`; `SP/plone/app/relationfield/configure.zcml:42-46` — relation re-registration on `ObjectModifiedEvent`.
- `SP/z3c/relationfield/event.py:62-87` — relation catalog update on `ObjectModifiedEvent`.
- `SP/plone/dexterity/configure.zcml:20-25`; `SP/plone/dexterity/content.py:818-827` — object reindex on `IObjectModifiedEvent`.
- `SP/plone/app/caching/purge.py:229-232` — stock purge on modified if `isPurged`.
- `SP/plone/app/contenttypes/behaviors/richtext.py:22-30` — `plone.richtext` `text` field definition.
- `SP/plone/app/textfield/__init__.py:16-68`; `SP/plone/app/textfield/value.py:38-140`; `SP/plone/app/textfield/transform.py:17-80` — RichText defaults, validation, output transform.
- `SP/plone/app/dexterity/behaviors/metadata.py:68-79` — `IBasic` title/description definitions.
- `SP/zope/schema/_bootstrapfields.py:185-297, 496-519, 522-564`; `SP/zope/schema/_field.py:468-477, 767-779` — field validation, required/missing value, min/max length, Choice/Collection validation.
- `SP/plone/protect/auto.py:142-185, 229-237`; `SP/plone/protect/authenticator.py:60-83`; `SP/plone/protect/configure.zcml:35-38` — plone.protect CSRF transform and `X-CSRF-TOKEN` verification.
- `SP/plone/transformchain/zpublisher.py:33-49, 72-77` — transform chain skipped for HTTP methods other than GET/POST (thus PATCH).
- `SP/plone/restapi/tests/test_tus.py:581-594` — only `X-Requested-With` mention is a CORS allow-list in tests.

### Repo source

- `src/cs_dynamicpages/profiles/default/types/DynamicPageRow.xml:41-61`; `DynamicPageRowFeatured.xml:37-50` — enabled behaviors and `plone.locking`.
- `src/cs_dynamicpages/behaviors/related_image.py:36-128` — `related_image` RelationList/RelationChoice, `max_length=1`, vocabulary, `image_position` Choice.
- `src/cs_dynamicpages/behaviors/link_info.py:18-37` — `link_text`/`link_url` TextLine definitions.
- `src/cs_dynamicpages/vocabularies/image_position.py:18-46` — `left`/`right` tokens.
- `src/cs_dynamicpages/adapters/patterns.py:47-52` — ContentBrowser `selectableTypes` comes from `plone.image_objects` (widget-only).
- `src/cs_dynamicpages/content/dynamic_page_row.py:67-86`; `src/cs_dynamicpages/content/dynamic_page_row_featured.py:24-51` — `render()`, `url()`, `related_image_object()`.
- `src/cs_dynamicpages/subscribers/configure.zcml:8-42`; `src/cs_dynamicpages/subscribers/index_contents_in_parents.py:5-30` — reindex subscribers and parent traversal.
- `src/cs_dynamicpages/cache/configure.zcml:8-42`; `src/cs_dynamicpages/cache/dynamic_page_row.py:5-25`; `dynamic_page_row_featured.py:6-19`; `cache/utils.py:5-11` — purge subscribers and `Purge` notification.
- `src/cs_dynamicpages/indexers/content_index_extender.py:9-27, 30-40, 68-104` — rich-text/field indexing on parent content.
- `src/cs_dynamicpages/views/configure.zcml:28-35, 79-150`; `views/dynamic_page_row_featured_view.pt:22`; `views/dynamic_page_row_view.pt:22`; `views/featured_view.pt:37`; `views/slider_view.py:18-24`; `views/slider_view.pt:23-60`; `views/features_view.pt:12-57`; `views/accordion_view.pt:13-37` — browser views, fragments and featured rendering.
- `src/cs_dynamicpages/browser/static/delete-row.js:96-123`; `browser/static/purge.js:29-38` — existing JS sends `Accept` + `X-CSRF-TOKEN`, reloads page after delete.
