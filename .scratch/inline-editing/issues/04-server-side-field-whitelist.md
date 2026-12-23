Type: research
Status: resolved
Blocked by:

## Question

Nola murriztu daitezke in-place editatzen diren eremuak zerbitzari-aldean `row_type_fields` registryaren arabera?

Aztertu:

- Gaur egun `edit_dynamicpagerow.js`-k bezeroan baino ez ditu eremuak ezkutatzen; zer mekanismo daude zerbitzari-aldean eremu-onartuak inposatzeko (plone.restapi deserializer/validate hooks, custom REST endpoint, `@registry` sarbidea).
- `origin/feature/improve-block-editing` branchako `browser/forms.py` zerbitzari-aldeko filtroa ere aztertu, eta zer ere erabil daitekeen.
- Zer segurtasun-inplikazio daude (erabiltzaileak baimenduta ez dauden eremuak bidaltzea, baimen-maila, CSRF).
- Iturri nagusiak: repo kodea, `.venv`-eko plone.restapi kodea, dagokion urrutiko brancha.

## Answer

- Gaur egungo `edit_dynamicpagerow.js` ezkutatzea aurkezpen-mailakoa da: CSS `display: none` besterik ez; `PATCH` zuzen batek edo form bidalketa manipulatzeak ez du eragozpenik. Gainera `@registry`-k `cmf.ManagePortal` eskatzen du, beraz editore arruntentzat 403 liteke eta ezkutatzea ez litzateke aplikatuko.
- `plone.restapi`-ren deserializatzaile lehenetsiak (`DeserializeFromJson`) readonly/canWrite/write_permission baino ez ditu kontuan; repo honek ez du `write_permission`-ik, beraz `Modify portal content` duen edonork edozein eremu alda dezake.
- Gomendioa: `IDeserializeFromJson` adapter pertsonalizatua `IDynamicPageRow` + `Interface`-rako, sarrerako gakoak registry-ko baimendutako eremuen aurka iragazteko eta `super().__call__(..., data=filtered)` deitzeko (locking, baimenak, baliozkotzea eta `ObjectModifiedEvent` mantentzen ditu). Alternatiba: `@row-inline-edit` PATCH zerbitzu dedikatua `IDeserializeFromJson`-era delegatzen duena.
- `origin/feature/improve-block-editing` branchako z3c form filtroa (`browser/forms.py`) berrerabilgarria da logika kontzeptuari dagokionez, baina REST PATCH ez du estaltzen eta huts egiten du config/row_type falta denean.
- Kontuan izan: registry-k `IBasic.title`/`IRichTextBehavior-text` erabiltzen ditu eta REST JSON gakoetarako izen soilak (`title`, `text`, `related_image`) behar dira; `DynamicPageRowFeatured`-ek ez du `row_type`, beraz gurasoaren row_typea erabili behar da.
- Segurtasuna: whitelist-a config/UX inbariantua da, ez rol-sistema; benetako rol-murrizketak `write_permission` edo egiaztapen esplizituen bidez. CSRF aktibo mantendu eta `X-CSRF-TOKEN` bidali (`delete-row.js` bezala); ez kopiatu zerbitzu pertsonalizatuen `IDisableCSRFProtection`. Baimena: `cmf.ModifyPortalContent` + `plone.restapi: Use REST API`.
- Findings: `origin/research/server-side-field-whitelist` → `.scratch/inline-editing/research/server-side-field-whitelist.md` (commit `d6f535a`).
