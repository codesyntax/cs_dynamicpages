# Prior art and model-change plans in remote branches

**Ticket:** `.scratch/inline-editing/issues/05-prior-art-model-changes.md`  
**Question:** What prior work and model-change plans exist in the remote branches `feature/nested-row-management-ux`, `erral-tiles`, `feature/custom-featured-fields`, and `erral-refactoring-adding-custom-new-contenttypes`, and how do they affect the design of inline editing?

**Scope and method:** Inspected each branch's plan documents and source tree using `git show origin/<branch>:<path>` and `git diff`/`git log` from the shared repository. All four branches are **not merged into `origin/main` as of main commit `14b3d91`**; none of the plan files (`NESTED_UX_PLAN.md`, `REFACTORING_PLAN.md`, `REFACTORING_TILES.md`, `docs/refactoring_plan.md`) or `browser/featured_forms.py` exists in `origin/main`.

The current baseline is the row+featured model:
- `DynamicPageRow` is a `Container` that allows only `DynamicPageRowFeatured` children (`origin/main:src/cs_dynamicpages/profiles/default/types/DynamicPageRow.xml:24-26`), and exposes `featured_list()` querying `portal_type="DynamicPageRowFeatured"` (`origin/main:src/cs_dynamicpages/content/dynamic_page_row.py:49-55`).
- `DynamicPageRowFeatured` is a leaf `Item` (`origin/main:src/cs_dynamicpages/content/dynamic_page_row_featured.py:17-19`) with content behaviors `plone.basic`, `link_info`, `related_image`, and `plone.richtext` (`origin/main:src/cs_dynamicpages/profiles/default/types/DynamicPageRowFeatured.xml:37-50`).

---

## 1. Branch inventory

| Branch | Commits unique vs `main` | What actually exists | Model impact |
|---|---:|---|---|
| `feature/nested-row-management-ux` | 40 (head `a0f05ae`, 2026-09-14) | Two plan docs + a large implemented refactor and upgrade step `2000` | Removes `DynamicPageRowFeatured`; makes `DynamicPageRow` folderish/self-nesting; adds recursive rendering, navigator, row-type constraints and migration |
| `feature/custom-featured-fields` | 2 (head `8671c73`, 2026-09-17) | Code + tests (commit `badbd93`, i18n `8671c73`) | Keeps `DynamicPageRowFeatured`; adds a per-row-type registry list of allowed featured fields and filters add/edit forms accordingly |
| `erral-tiles` | 2 (head `f11f441`, 2026-05-19) | **Docs only**: `REFACTORING_TILES.md`, `docs/refactoring_plan.md` | Planned move to `plone.tiles` + specific row/item content types; no implementation |
| `erral-refactoring-adding-custom-new-contenttypes` | 1 (head `34a1ad3`, 2026-05-19) | **Docs only**: `docs/refactoring_plan.md` (identical to the one in `erral-tiles`) | Planned split of `DynamicPageRow` into specific row and item content types; no implementation |

Branch bases differ: `feature/nested-row-management-ux` and `feature/custom-featured-fields` fork from `151b18f`; `erral-tiles` and `erral-refactoring-adding-custom-new-contenttypes` fork from `ef97952`. Therefore raw `git diff origin/main..origin/<branch>` contains unrelated base drift for the older branches; only the commits listed above define each branch's actual work.

---

## 2. `feature/nested-row-management-ux`

### 2.1 Plan documents

- `NESTED_UX_PLAN.md` describes recursive add/edit/delete controls for nested rows using a unified offcanvas approach:
  - Backend contextual creation via a `container` parameter resolved with `uuidToObject` (`origin/feature/nested-row-management-ux:NESTED_UX_PLAN.md:11-14`).
  - Unified macros `add_row_button` and `row_management_icons` (`...:16-20`).
  - Recursive add buttons in `accordion_view.pt`, `slider_view.pt`, `features_view.pt` (`...:22-27`).
  - Bootstrap offcanvas state sync in `add-row-position.js` and nested CSS (`...:29-41`).
- `REFACTORING_PLAN.md` defines the actual model change:
  - Goal: eliminate redundant `DynamicPageRowFeatured` by making `DynamicPageRow` folderish and self-nesting, "while maintaining the current inline editing UX" (`origin/feature/nested-row-management-ux:REFACTORING_PLAN.md:3-4`).
  - Strategy: keep the current inline buttons/drag handles during transition; enhanced JS navigator deferred (`...:6-7`).
  - All phases marked done: FTI allows `DynamicPageRow` children; behavior parity; control panel "Has Featured Add Button" becomes "Has Children"; recursive subviews; `render_stack` recursion guard; direct `++add++DynamicPageRow` links; upgrade step `1011` (renamed `2000` in code) converting featured to rows; deletion of all `DynamicPageRowFeatured` code/XML/tests; terminology rename; docs/i18n (`...:11-41`).

### 2.2 Code confirming the model change

- `DynamicPageRow` FTI now allows `DynamicPageRow` as child (`origin/feature/nested-row-management-ux:src/cs_dynamicpages/profiles/default/types/DynamicPageRow.xml:21-26`), and the class is still a `Container` with `nested_rows()` querying `portal_type="DynamicPageRow"` (`...:src/cs_dynamicpages/content/dynamic_page_row.py:35-53`) and `show_add_child_button()` reading registry key `row_type_allows_children` (`...:55-63`).
- Recursive rendering guard uses a per-request `render_stack` to prevent cycles (`...:src/cs_dynamicpages/content/dynamic_page_row.py:65-90`).
- Registry schema replaced `row_type_has_featured_add_button` with `row_type_allows_children`, and added `allowed_child_row_types` and `top_level_row_types` (`...:src/cs_dynamicpages/controlpanels/dynamic_pages_control_panel/controlpanel.py:56-78`, `:117-127`). `add_custom_view` writes the new keys (`...:src/cs_dynamicpages/utils.py:37-61`), and `get_available_views_for_row(container)` filters allowed types by container context (`...:src/cs_dynamicpages/utils.py:96-134`).
- Registry defaults now include new primitive row types `image-view` and `card-view` (`...:src/cs_dynamicpages/controlpanels/dynamic_pages_control_panel/controlpanel.py:310-345`).
- Sub-views for sliders, accordions, and features query `portal_type="DynamicPageRow"` children and render each child via `element.render(request)` (`...:src/cs_dynamicpages/views/slider_view.py:13-39`; `...:src/cs_dynamicpages/views/accordion_view.pt:24-34`; `...:src/cs_dynamicpages/views/features_view.pt:14-22`).
- `dynamic_view.pt` top-level rows call the `add_button` macro and expose a direct nested add link to `${row/absolute_url}/++add++DynamicPageRow` when `row/show_add_child_button` is true; the old `features-list` featured-items block is gone (`...:src/cs_dynamicpages/views/dynamic_view.pt:33-43`, `:157-168`, `:175-179`).
- New Navigator loads a recursive tree of `DynamicPageRow` objects and provides per-node Move up/down, Add inside, Edit (`${node/url}/edit`), and Delete controls (`...:src/cs_dynamicpages/views/navigator.py:8-51`, `:src/cs_dynamicpages/views/navigator.pt:28-119`).
- All edit actions in the branch are traditional `.../edit` links (`...:src/cs_dynamicpages/views/dynamic_view.pt:75-79`, `macros.pt:48-54`, `navigator.pt:92-98`); there is no inline editing implementation in this branch.

### 2.3 Migration and compatibility with current content

The upgrade to profile version `2000` removes the `DynamicPageRowFeatured` FTI (`origin/feature/nested-row-management-ux:src/cs_dynamicpages/upgrades/2000/types.xml:1-11`; `...:src/cs_dynamicpages/upgrades/2000.zcml:17-36`; `...:src/cs_dynamicpages/profiles/default/metadata.xml:2-8`) and runs `v2000.py`:
- Renames the registry key `row_type_has_featured_add_button` → `row_type_allows_children` and adds `allowed_child_row_types` (`origin/feature/nested-row-management-ux:src/cs_dynamicpages/upgrades/v2000.py:7-72`).
- Converts each `DynamicPageRowFeatured` object in place, preserving its `id` and position, into a `DynamicPageRow` with a new `row_type` chosen from the parent row type: slider → `image-view`, features → `card-view`, accordion or default → `text-view` (`...:src/cs_dynamicpages/upgrades/v2000.py:75-106`, `:108-149`).
- Rescues content/layout attributes (`text`, `related_image`, `link_url`, `link_text`, `title`, `description`, etc.) from the old object state onto the new `DynamicPageRow` (`...:src/cs_dynamicpages/upgrades/v2000.py:115-187`).
- Tests confirm registry rename, new primitives, migration of a featured item under a slider row to `image-view`, preservation of `text`, and removal of the old FTI (`...:src/cs_dynamicpages/tests/test_upgrade_step_2000.py:28-189`).

Notably, this branch does **not** include `each_featured_type_fields` or `featured_forms.py` from `feature/custom-featured-fields`; grep for `each_featured_type_fields` on the branch returns no matches. Also, `featured-view` remains in this branch only as a top-level row view name (`cs_dynamicpages-featured-view`), not as the `DynamicPageRowFeatured` content type (`origin/feature/nested-row-management-ux:docs/docs/concepts/architecture.md:20-26`; `...:src/cs_dynamicpages/utils.py:18-30`).

### 2.4 Implication for inline editing

**Compatible with:**
- Field-level design for content fields (`title`, `description`, `text`, `link_text`, `link_url`, `related_image`, `image_position`): these fields exist on both current `DynamicPageRow`/`DynamicPageRowFeatured` and migrated `DynamicPageRow` children, and the migration explicitly rescues the saved values.
- Editing a content object by UID/URL and updating it through standard object modification events (assuming the design is type-agnostic; see recommendations).
- The `row_type_allows_children` concept: inline editing of content does not need to care whether a row allows children; structural add/edit/delete remains a separate UI.

**Conflicts with / risks if inline editing is built against today's DOM/type names:**
- Any hardcoded `portal_type="DynamicPageRowFeatured"`, `++add++DynamicPageRowFeatured`, `IDynamicPageRowFeatured`, or `featured_list()` assumption disappears after this branch: featured items become `DynamicPageRow` objects with `row_type` `image-view`/`card-view`/`text-view` (`v2000.py:94-106`).
- The current `.features-list` DOM block and `dynamic_view.pt` featured loop (current `src/cs_dynamicpages/views/dynamic_view.pt:181-296`) are removed/rewritten in this branch (`origin/feature/nested-row-management-ux:src/cs_dynamicpages/views/dynamic_view.pt:157-168`). Inline editing selectors or JS bound to that exact markup will break.
- Nested children are rendered recursively inside slider/accordion/features templates without the top-level row edit wrapper (`slider_view.pt:28-42`, `accordion_view.pt:10-35`, `features_view.pt:14-23`). Inline editing must attach to a per-item wrapper that can be emitted inside recursive views, not only in `dynamic_view.pt`'s top-level loop.
- The branch's new Navigator/management UI assumes explicit edit/delete actions and `Modify portal content` / add permission semantics; inline editing should not assume `AddDynamicPageRowFeatured` permissions or add-flow URLs.
- Registry key semantics change (`row_type_has_featured_add_button` → `row_type_allows_children`; new `allowed_child_row_types`/`top_level_row_types`). Inline editing should not read these raw registry keys directly.

---

## 3. `feature/custom-featured-fields`

### 3.1 What the branch adds

Only two commits are unique to the branch: `badbd93` ("feat: extend controlpanel for featured fields") and `8671c73` ("internal: i18n translations"). The branch is based on `151b18f`, so it predates several `main` fixes; wholesale branching/merge would reintroduce drift (for example, the branch's `dynamic_page_row_featured.py` lacks the current hardened `link_url` handling found on `main`).

Actual additions:
- New registry field `each_featured_type_fields` in `IRowTypeFieldsSchema`, described as "fields that will be available when editing featured items in this row type" (`origin/feature/custom-featured-fields:src/cs_dynamicpages/controlpanels/dynamic_pages_control_panel/controlpanel.py:54-64`). It is added as `[]` to all default row-type records (`...:controlpanel.py:125-281`) and to `add_custom_view(..., featured_fields=None)` (`...:src/cs_dynamicpages/utils.py:26-51`).
- `browser/featured_forms.py`:
  - `_matches_allowed()` matches full dotted field keys or short field names (`...:src/cs_dynamicpages/browser/featured_forms.py:20-27`).
  - `get_allowed_featured_fields_for_row(row_type)` reads `each_featured_type_fields` from the registry record matching the parent row's `row_type`, returning `None` if unset/empty (`...:src/cs_dynamicpages/browser/featured_forms.py:30-45`).
  - `filter_form_fields_for_row()` filters top-level form fields and fieldset group fields and drops empty groups (`...:featured_forms.py:48-72`).
  - `DynamicPageRowFeaturedAddForm` filters by the container row's `row_type` (`...:featured_forms.py:75-83`); `DynamicPageRowFeaturedEditForm` filters by `aq_parent(self.context).row_type` (`...:featured_forms.py:92-99`).
- ZCML registers the custom `edit` page for `IDynamicPageRowFeatured` and a custom add view named `DynamicPageRowFeatured` (`origin/feature/custom-featured-fields:src/cs_dynamicpages/browser/configure.zcml:22-44`).
- Tests cover registry lookup, edit form filtering, add form filtering, and preservation of all fields when `each_featured_type_fields` is unconfigured (`...:tests/test_featured_forms.py:42-150`).

### 3.2 Implication for inline editing

**Compatible with:**
- The current row+featured model: it keeps `DynamicPageRowFeatured` and adds a per-parent-row-type whitelist specifically for featured content fields. The configuration concept (`each_featured_type_fields` keyed by parent `row_type`) maps cleanly to "what may be edited in-place on a featured item".
- The fallback rule: an empty/unconfigured list returns `None` and preserves all fields (`featured_forms.py:30-45`, tests `:120-150`), which is a safe default for existing sites.

**Conflicts with / gaps:**
- It is **form-layer filtering only**: the filter runs in `DynamicPageRowFeaturedAddForm/EditForm.updateFields()` and modifies the rendered form's fields (`featured_forms.py:48-99`). It does not validate or reject fields sent through a direct `plone.restapi` PATCH request, so an inline-editing implementation using PATCH would bypass this whitelist unless server-side enforcement is added separately.
- The ZCML registrations are bound to `DynamicPageRowFeatured` and `++add++DynamicPageRowFeatured` (`browser/configure.zcml:22-44`). Under `feature/nested-row-management-ux` the `DynamicPageRowFeatured` type is deleted, so these forms and the `aq_parent`/`IDynamicPageRowFeatured` assumptions become dead code; the concept must be re-expressed for child `DynamicPageRow` objects (where the child has its own `row_type`, not the parent's featured config).
- The branch is not merged and is not based on current `main`; any implementation relying on `browser.featured_forms` must cherry-pick/rebase it, not assume it exists.

---

## 4. `erral-tiles` and `erral-refactoring-adding-custom-new-contenttypes`

Both branches contain **only refactoring plan documents**, no code changes:
- `erral-tiles` adds `REFACTORING_TILES.md` and `docs/refactoring_plan.md` (`git diff --name-status ef97952..origin/erral-tiles` shows only those two files).
- `erral-refactoring-adding-custom-new-contenttypes` adds only `docs/refactoring_plan.md` (commit `34a1ad3`); its copy of `docs/refactoring_plan.md` is byte-identical to `erral-tiles`'s copy.

### 4.1 `REFACTORING_TILES.md` (`erral-tiles`)

- Goal: replace the custom "Row Type" logic with standardized `plone.tiles` while keeping independent workflows/publication dates per row (`origin/erral-tiles:REFACTORING_TILES.md:3`).
- Architecture:
  - Keep Dexterity objects as "Row" containers for workflows/permissions (`...:6`).
  - Move layout settings and content into **Persistent Tile Data (Annotations)** (`...:7`).
  - Move from one generic `DynamicPageRow` to specific content types such as `TextRow`, `SliderRow`, `FeaturedRow` (`...:8`).
  - Each row type gets a Tile as default view; main view simplified to row objects invoking default view (`...:9`, `:24-25`).
  - Editing: offcanvas creates correct row type; "Edit" redirects to `context/@@edit-tile/tile.name/default` (`...:27-29`).
  - Implementation includes a migration script converting existing `DynamicPageRow` objects and their data (`...:31-37`), with verification via `@@edit-tile` forms (`...:39-42`).

### 4.2 `docs/refactoring_plan.md` (both branches, identical)

- Goal: replace the "God-object" `DynamicPageRow` with separate specific Dexterity content types, eliminate complex field-toggling JS, and leverage workflows/schemas (`origin/erral-tiles:docs/refactoring_plan.md:3-4`; `origin/erral-refactoring-adding-custom-new-contenttypes:docs/refactoring_plan.md:3-4`).
- Proposed row types added to `DynamicPageFolder`: `TitleDescriptionRow`, `FeaturedRow`, `FeaturedOverlayRow`, `HorizontalRuleRow`, `SpacerRow`, `SliderRow`, `FeaturesRow`, `AccordionRow`, `QueryColumnsRow`, `TextRow` (`...:8-18`).
- Item types for container rows: `SliderItem` (only in `SliderRow`), `FeatureItem` (only in `FeaturesRow`), `AccordionItem` (only in `AccordionRow`) (`...:20-23`).
- Phases: base interfaces `IDynamicRow`/`IDynamicItem`; FTIs with strict `allowed_content_types`; map shared behaviors and per-type fields; register default views and remove `row_type` logic; deprecate old `DynamicPageRow` and disable JS field toggling (`...:25-48`).
- Success criterion explicitly: "Schemas show only relevant fields without JS intervention" (`...:50-54`).

### 4.3 Implication for inline editing

**Conflicts / future migration risks:**
- **Tiles change persistence:** in `REFACTORING_TILES.md`, content fields (`text`, links, image/layout settings) live in persistent tile annotations and are edited via `@@edit-tile` (`REFACTORING_TILES.md:6-10`, `:27-29`). An inline editor built around direct Dexterity object attribute writes or generic `plone.restapi` object PATCH has to be re-pointed to tile data/persistence. This is a major architectural seam, not only a type-name rename.
- **Specific content types replace `DynamicPageRow`/`DynamicPageRowFeatured`:** both plans replace the generic row/item model with distinct types (`FeaturedRow`, `SliderRow`, `SliderItem`, `FeatureItem`, etc.; `docs/refactoring_plan.md:8-23`; `REFACTORING_TILES.md:8`). Hardcoded checks for `DynamicPageRow`, `DynamicPageRowFeatured`, `row_type` strings, or `featured_list()` will not survive. The plans also explicitly remove `row_type`-driven field toggling and expect schemas themselves to expose only relevant fields (`docs/refactoring_plan.md:45-54`).
- **Field whitelisting moves from registry/JS to schema:** today field visibility is driven by `row_type_fields` and JS/forms; the plans expect per-type schemas (`docs/refactoring_plan.md:36-43`, `:47`). An inline editor tied to `each_row_type_fields`/`each_featured_type_fields` must have a fallback based on the actual schema fields available on the content object.

---

## 5. Compatibility summary for inline editing on the current row+featured model

| Design decision for inline editing | Nested-row branch | Custom featured fields | Tiles / specific types plans |
|---|---|---|---|
| Target content object via UID/URL, edit by field capability rather than content type | Compatible and necessary | Compatible | Compatible and necessary |
| Assume `DynamicPageRowFeatured` / `featured_list()` / `++add++DynamicPageRowFeatured` | **Conflicts** (type deleted) | Compatible today | **Conflicts** (item types replace it) |
| Attach UI to current `dynamic_view.pt` `.features-list` markup | **Conflicts** (markup removed) | No direct conflict, but not involved | **Conflicts** (views rewritten to tiles/default views) |
| Use registry per-row-type field whitelist (`each_row_type_fields` / `each_featured_type_fields`) | Partial: `each_row_type_fields` remains but key schema changes; `each_featured_type_fields` absent | Compatible concept; form-layer only | **Conflicts as primary mechanism** (schemas should define fields) |
| Enforce whitelist server-side on writes | Compatible (must add anyway) | Form filter alone is insufficient for PATCH; reuse registry helper idea | Should derive from schema + type config |
| Edit only content fields (`title`, `description`, `text`, `link_text`, `link_url`, `related_image`, `image_position`) | Compatible; migration rescues these fields | Compatible | Mostly compatible semantically; storage/persistence changes under tiles |
| Direct Dexterity object attribute writes / generic PATCH | Compatible today | Compatible today | **Conflicts with tiles** (data moves to annotations/`@@edit-tile`) |
| Rely on DOM fragment re-render from existing templates | Needs per-item wrapper inside recursive subviews | Compatible | Templates/views replaced; needs generic fragment strategy |
| Read raw registry keys (`row_type_has_featured_add_button`, etc.) | Conflicts (renamed) | New key added | Not part of planned model |

---

## 6. Recommendations

1. **Make the inline editor type-agnostic.** Resolve the editable object from a stable UID/URL or wrappers rendered around the object, and detect editable content fields via behavior/interfaces/schema availability, not `portal_type` equality. Do not hardcode `DynamicPageRowFeatured`, `IDynamicPageRowFeatured`, `featured_list()`, `++add++DynamicPageRowFeatured`, or `row_type` values in JS/templates. This is the single most important defense against both the nested-row migration (type deleted, featured becomes `DynamicPageRow` `image-view`/`card-view`/`text-view`) and the specific-type/tiles plans.

2. **Keep the field contract semantic and narrow.** Edit only content fields (`title`, `description`, `text` rich text, `link_text`, `link_url`, `related_image`, `image_position`) and leave layout/structural fields (`width`, spacing, `columns`, `extra_class`, `fetchpriority_image`, `row_type`) out of inline editing. These exact content attributes are rescued by `v2000.py` and are the fields that both current model and future child rows keep (under current `main`, `DynamicPageRow` has additional layout behaviors while `DynamicPageRowFeatured` is the content item; after nested migration the child `DynamicPageRow` keeps all of them).

3. **Centralize allowed-field resolution behind one helper with graceful fallback.** Today the current model uses `each_row_type_fields`; `feature/custom-featured-fields` proposes `each_featured_type_fields` keyed by parent row `row_type` with empty meaning "all fields"; the nested branch moves config to `row_type_allows_children`/`allowed_child_row_types` and child `row_type`; the tiles/specific-types plans expect schema-derived fields. Do not read raw registry records directly in JS or spread key assumptions across code. Provide a server-side resolver that:
   - resolves fields for the object being edited (row vs featured/child) through one API,
   - falls back to "all schema/behavior fields of the content object" when config is missing/empty,
   - always enforces the allowed-field set on write (not only in rendered forms/JS), since the custom-featured-fields branch proves form filtering alone does not cover PATCH.

4. **Introduce a small persistence seam for read/write/validate.** Even if the prototype uses `plone.restapi` PATCH on Dexterity object fields today, isolate field serialization/persistence behind a module/interface (e.g. field read/write adapter or endpoint) so a future tiles migration can map fields to persistent tile annotations/`@@edit-tile` instead of rewriting every UI handler. Do not assume object-attribute persistence in the UI layer.

5. **Emit generic per-item hooks that work in recursive rendering.** Wrap each editable item (row or featured/child) with generic data attributes (`data-content-uid`, `data-content-url`, `data-edit-fields` or similar) rather than classes tied to `.features-list` or `dynamic_view.pt` block. Place these hooks in reusable per-item templates/macros so they can also be emitted from `accordion_view.pt`, `slider_view.pt`, `features_view.pt`, or a future Navigator/tile renderer. Plan for DOM re-initialization because recursive rendering creates multiple nested editors on one page.

6. **For refresh/actions, use object events and generic fragment lookup rather than template-specific refresh.** The nested branch's event/migration behavior preserves object `id` and rescues content attributes; cache/index subscribers on `main` operate on `IObjectModifiedEvent`/parent reindex. Trigger standard modification events and cache purge through existing subscribers, and request refreshed markup from a generic object view/fragment using the object URL/UID, so it keeps working when `DynamicPageRowFeatured` becomes `DynamicPageRow` or when templates change.

7. **Treat these branches as design inputs, not merge targets.** `erral-tiles` and `erral-refactoring-adding-custom-new-contenttypes` are docs-only; `feature/custom-featured-fields` is two commits based on an older main and `feature/nested-row-management-ux` is a large unmerged refactor (head `a0f05ae`, profile `2000`). Reuse the ideas (per-row featured field whitelist, generic recursive row rendering, `render_stack`, migration rescue), but do not couple the inline-editing implementation to any unmerged branch's concrete code or DOM.

---

## 7. Primary sources (exact references)

- `origin/main:src/cs_dynamicpages/content/dynamic_page_row.py:36-55` (current `DynamicPageRow`, `featured_list()`).
- `origin/main:src/cs_dynamicpages/content/dynamic_page_row_featured.py:13-51` (current featured item class).
- `origin/main:src/cs_dynamicpages/profiles/default/types/DynamicPageRow.xml:21-26` (allowed child `DynamicPageRowFeatured`).
- `origin/main:src/cs_dynamicpages/profiles/default/types/DynamicPageRowFeatured.xml:30-54` (featured behaviors).
- `origin/main:src/cs_dynamicpages/views/dynamic_view.pt:181-296` (current featured UI block; removed in nested branch).
- `origin/feature/nested-row-management-ux:NESTED_UX_PLAN.md:1-48`.
- `origin/feature/nested-row-management-ux:REFACTORING_PLAN.md:1-41`.
- `origin/feature/nested-row-management-ux:src/cs_dynamicpages/content/dynamic_page_row.py:35-103` (nested rows, `render_stack`).
- `origin/feature/nested-row-management-ux:src/cs_dynamicpages/profiles/default/types/DynamicPageRow.xml:21-26` (self-nesting FTI).
- `origin/feature/nested-row-management-ux:src/cs_dynamicpages/controlpanels/dynamic_pages_control_panel/controlpanel.py:34-78`, `:116-127`, `:310-345`.
- `origin/feature/nested-row-management-ux:src/cs_dynamicpages/utils.py:37-61`, `:96-134`.
- `origin/feature/nested-row-management-ux:src/cs_dynamicpages/views/dynamic_view.pt:33-43`, `:157-179`.
- `origin/feature/nested-row-management-ux:src/cs_dynamicpages/views/slider_view.py:13-39`, `accordion_view.pt:24-34`, `features_view.pt:14-22`.
- `origin/feature/nested-row-management-ux:src/cs_dynamicpages/views/navigator.py:8-51`, `navigator.pt:28-119`, `macros.pt:8-63`.
- `origin/feature/nested-row-management-ux:src/cs_dynamicpages/upgrades/v2000.py:7-199`.
- `origin/feature/nested-row-management-ux:src/cs_dynamicpages/upgrades/2000.zcml:17-36`, `2000/types.xml:1-11`.
- `origin/feature/nested-row-management-ux:src/cs_dynamicpages/tests/test_upgrade_step_2000.py:28-189`.
- `origin/feature/nested-row-management-ux:docs/docs/concepts/architecture.md:20-26`.
- `origin/feature/custom-featured-fields:src/cs_dynamicpages/controlpanels/dynamic_pages_control_panel/controlpanel.py:54-64`, `:125-281`.
- `origin/feature/custom-featured-fields:src/cs_dynamicpages/browser/featured_forms.py:1-99`.
- `origin/feature/custom-featured-fields:src/cs_dynamicpages/browser/configure.zcml:22-44`.
- `origin/feature/custom-featured-fields:src/cs_dynamicpages/utils.py:26-51`.
- `origin/feature/custom-featured-fields:tests/test_featured_forms.py:42-150`.
- `origin/erral-tiles:REFACTORING_TILES.md:1-42`.
- `origin/erral-tiles:docs/refactoring_plan.md:1-54`.
- `origin/erral-refactoring-adding-custom-new-contenttypes:docs/refactoring_plan.md:1-54` (identical to `erral-tiles` copy).
