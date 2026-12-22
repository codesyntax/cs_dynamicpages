Type: research
Status: resolved
Blocked by:

## Question

Zer lehenago lan eta eredu-aldaketa plan daude urrutiko branch-etako (`feature/nested-row-management-ux`, `erral-tiles`, `feature/custom-featured-fields`, `erral-refactoring-adding-custom-new-contenttypes`) eta nola eragiten diote in-place edizioaren diseinuari?

Aztertu:

- Branch bakoitzeko plan-dokumentuak (`NESTED_UX_PLAN.md`, `REFACTORING_PLAN.md`, `REFACTORING_TILES.md`, etab.) eta kodea: `DynamicPageRowFeatured` kentzea/self-nesting, tiles-era pasatzea, featured eremuak zabaltzea.
- Zein diseinu-erabaki dira bateragarriak edo talka egiten dute oraingo row+featured ereduko in-place edizioarekin.
- Gomendio laburra: zer kontuan hartu behar da diseinua etorkizuneko migrazio batekin ez biktima ez izateko.
- Iturri nagusiak: `git show origin/<branch>:<path>`, dagozkien plan-fitxategiak.

## Answer

- `feature/nested-row-management-ux` is a fully implemented (unmerged) refactor that removes `DynamicPageRowFeatured`, makes `DynamicPageRow` self-nesting, and migrates featured objects to `DynamicPageRow` children; it has no inline editing yet, and its DOM/type names would break inline-editing code coupled to `DynamicPageRowFeatured`.
- `feature/custom-featured-fields` adds `each_featured_type_fields` + form-layer filtering for featured add/edit forms only; a PATCH-based inline editor would bypass it without server-side enforcement.
- `erral-tiles` and `erral-refactoring-adding-custom-new-contenttypes` are docs-only plans (tiles / dedicated content types).
- Compatibility: content fields (`title`, `description`, `text`, `link_text`, `link_url`, `related_image`, `image_position`) and UID-based edits survive all migrations. Design should be type-agnostic, centralize allowed-field resolution server-side, emit generic per-item hooks usable in recursive views, and use standard modification events/fragment lookup.
- Findings: `origin/research/prior-art-model-changes` → `.scratch/inline-editing/research/prior-art-model-changes.md` (commit `f3ff222`).
