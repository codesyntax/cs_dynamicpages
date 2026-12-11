# Changelog

<!--
   You should *NOT* be adding new change log entries to this file.
   You should create a file in the news directory instead.
   For helpful instructions, please see:
   https://github.com/plone/plone.releaser/blob/master/ADD-A-NEWS-ITEM.rst
-->

<!-- towncrier release notes start -->

## 1.0.0b26 (2026-12-11)


### Bug fixes:

- Log a warning and return an empty URL when the link of a featured item cannot be resolved, instead of silently swallowing the error @libargutxi 
- Show the featured items edit toolbar and its "Add featured" button to editors even when the row has no featured items yet, so the first featured item can be added @libargutxi 

## 1.0.0b25 (2026-12-04)


### Bug fixes:

- Index the text of `DynamicPageRowFeatured` items in the parent dynamic page, so featured and accordion contents are searchable. Enable the `plone.textindexer` behavior on container types and reindex existing dynamic pages. [#60](https://github.com/codesyntax/cs_dynamicpages/issues/60)

## 1.0.0b24 (2026-10-08)


### New features:

- Make items translatable when using plone.app.multilingual @erral 
- Render icons using Plone's icons view @erral 


### Bug fixes:

- Fix `dynamic_page_folder_element` handling in the dynamic page view, avoiding an extra call and using `nocall` to check its presence. @libargutxi 

## 1.0.0b23 (2026-09-11)


### New features:

- Add export/import views for control panel registry @libargutxi [#54](https://github.com/codesyntax/cs_dynamicpages/issues/54)
- Add a toggle to show/hide editor options bar @libargutxi [#56](https://github.com/codesyntax/cs_dynamicpages/issues/56)


### Bug fixes:

- return None in dynamic_page_folder_element function if there is no DynamicPageFolder element @libargutxi [#55](https://github.com/codesyntax/cs_dynamicpages/issues/55)

## 1.0.0b22 (2026-09-08)


### Bug fixes:

- Translate comment texts into English @erral 

## 1.0.0b21 (2026-08-28)


### Bug fixes:

- Remove unneeded call from upgrade step @erral 

## 1.0.0b20 (2026-08-28)


### New features:

- Add a new controlpanel to show where each row type is used @erral [#52](https://github.com/codesyntax/cs_dynamicpages/issues/52)

## 1.0.0b19 (2026-08-25)


### Bug fixes:

- Include template modal inside the condition to avoid errors @erral 

## 1.0.0b18 (2026-07-30)


### New features:

- Register `dynamic-view` for all Dexterity containers instead of only `IFolder`.
  This makes the dynamic view available on any container type (e.g. `DynamicPageFolder`).
  - Update README to reflect the broader registration.
  - Add integration test verifying registration on `DynamicPageFolder`. [#register-dynamicview-for-all-dexterity-containers](https://github.com/codesyntax/cs_dynamicpages/issues/register-dynamicview-for-all-dexterity-containers)
- Add cache purging subscribers @erral 

## 1.0.0b17 (2026-07-23)


### Bug fixes:

- Replace module-level vocabulary try/except with a ComponentLookupError-based factory that delegates to `RootCatalog` (multilingual) or `Catalog` (fallback) for the related image source. Register as `cs_dynamicpages.RelatedImageSource` vocabulary. [#39](https://github.com/codesyntax/cs_dynamicpages/issues/39)

## 1.0.0b16 (2026-06-29)


### Bug fixes:

- Show the manage templates link only when the current context is a dynamic page @erral 

## 1.0.0b15 (2026-06-25)


### Bug fixes:

- Fix ordering actions for rows and features @libargutxi [#36](https://github.com/codesyntax/cs_dynamicpages/issues/36)

## 1.0.0b14 (2026-06-18)


### New features:

- Sort vocabulary values @erral 


### Bug fixes:

- Fix the registration documentation @erral 

## 1.0.0b13 (2026-05-12)


### New features:

- Register add-row-position JS bundle @libargutxi [#31](https://github.com/codesyntax/cs_dynamicpages/issues/31)


### Bug fixes:

- Remove action on uninstalling @erral 

## 1.0.0b12 (2026-05-04)


### Internal:

- Use newly created object directly without having to find it @erral [#29](https://github.com/codesyntax/cs_dynamicpages/issues/29)

## 1.0.0b11 (2026-04-14)


### New features:

- Render README and CHANGELOG in pypi readme @erral


### Bug fixes:

- Minor styling fixes @libargutxi

## 1.0.0b9 (2026-03-25)


### Internal:

- Add llms plugin for documentation @erral
- Add tests for documentation how-tos @erral
- Fix docs base url @erral

## 1.0.0b8 (2026-03-23)


### New features:

- dynamically set the value of the related Image, checking the TinyMCE control panel @erral [#24](https://github.com/codesyntax/cs_dynamicpages/issues/24)


### Internal:

- Add documentation @erral

## 1.0.0b7 (2026-03-20)


### New features:

- Add tests @erral


### Bug fixes:

- Return false if trying to add a view that exists to the registry @erral
- Translate comments @erral

## 1.0.0b6 (2026-03-12)


### New features:

- Style the template handling actions @libargutxi [#20](https://github.com/codesyntax/cs_dynamicpages/issues/20)

## 1.0.0b5 (2026-03-11)


### New features:

- Add row marker CSS classes @erral [#10](https://github.com/codesyntax/cs_dynamicpages/issues/10)
- Add template handling @erral


### Bug fixes:

- Change the id for the content wrapping div @erral [#9](https://github.com/codesyntax/cs_dynamicpages/issues/9)
- Add name to the body-class adapter not to clash with other existing adapters @erral


### Internal:

- - Fix and expand test coverage: fix pre-existing placeholder tests, add tests for utils, indexers, upgrade steps, behaviors, vocabularies, control panel and browser components @erral

## 1.0.0b4 (2025-11-10)


### New features:

- - Add icons to views @libargutxi
  - Add row spacing configuration @libargutxi
  - Add behavior to set fetchpriority/loading attributes to images @libargutxi
  - Complete translations @erral [#7](https://github.com/codesyntax/cs_dynamicpages/issues/7)

## 1.0.0b3 (2025-10-17)


### New features:

- Add more javascript code to the frontend @libargutxi [#5](https://github.com/codesyntax/cs_dynamicpages/issues/5)
- New configuration options @libargutxi

## 1.0.0b2 (2025-10-08)


### New features:

- Publish created rows folder @libargutxi [#4](https://github.com/collective/cs_dynamicpages/issues/4)

## 1.0.0b1 (2025-10-08)


### Internal:

- Initial release @codesyntax
