Type: grilling
Status: resolved
Blocked by: 01, 02

## Question

Research eta UX erabakien ondoren, finkatu inplementazio-arkitektura eta test-estrategia:

- Fitxategi/bundle antolamendua: `inline-edit.js` barruan sartu ala `preview.js` script berri bat eta CSS bereizia; `dynamic_bundle.xml`/bundle erregistroan nola gehitu; karga-ordena eta cache.
- Backend aldaketak: URL query parametroa/body klasea `dynamic_view.py`/`dynamic_view.pt`-n ala JS soilik; iframe URL garbia eta preview CSS; Plone toolbar/bundle portaera.
- Testak: zeintzuk pytest integrazio/functional eta zeintzuk browser/Playwright; zer estali (admin bar kontrolak, iframe URL/preview-mode, Desktop/Mobile preset-ak, localStorage persistitzea, dirty oharra, edit mode/inline toggleekin koherentzia, i18n).
- Edge cases: `editModeToggle`/`preview-mode`, `inline-edit-docked` padding-right, offcanvas irekita, modal irekita, `localStorage` ezin erabiltzea, CSP/headers.
- Erabakiak mapa itxi aurretik argibide gisa utzi.

## Answer

### Bundle eta fitxategiak

- Bundle dedikatu berria: `plone.bundles/cs_dynamicpages.viewport_preview` `profiles/default/registry/dynamic_bundle.xml`-n:
  - `jscompilation`: `++plone++cs_dynamicpages.edit/viewport-preview.js`
  - `csscompilation`: `++plone++cs_dynamicpages.edit/viewport-preview.css`
  - `depends`: `plone`, `load_async`: `True`, `load_defer`: `False`, `expression`: hutsa (beste bundleekin koherentea), eta JS-ak `body.template-dynamic-view` / `iframe-preview` guardak.
- Fitxategi berriak `src/cs_dynamicpages/browser/static/viewport-preview.js` eta `viewport-preview.css`.
- Lehendik dauden guneetarako upgrade step `1016` (`upgrades/1016`, `v1016.py`, `1016.zcml`, `v1009`/`1009` ereduari jarraituz; profile default ere eguneratuta).

### Backend kontratua eta preview garbia

- URL parametro namespaced-a: `?cs_preview=1`.
- `browser/body_class.py`: `DynamicViewFolderClasses.get_classes()`:
  - `request.get("cs_preview") == "1"` bada → `["iframe-preview"]` (eta `can_edit` **ez** sartu).
  - bestela egungo `can_edit` logika mantendu.
- `views/dynamic_view.py`: `DynamicView.is_clean_preview()` helperra (`request.get("cs_preview") == "1"`).
- `views/dynamic_view.pt`: editatzeko markaketa guztia (admin barra, edit-options, offcanvas, modalak, Sortable script-a, inline esfortzuak) ez errendatzeko baldintza konbinatua: `view.can_edit() and not view.is_clean_preview()` (edo baliokidea); ilarako `row/can_edit` eta featured edit-options ere `not view.is_clean_preview()` baldintzapean.
- CSS fallback `viewport-preview.css`/`dynamicpageview.css`:
  - Hide: `.edit-options`, `.admin-bar-container`, `.offcanvas`, `.modal`, `.modal-backdrop`, `.toast-container`, `.inline-edit-resize-handle`, `.inline-edit-trigger`, `#portal-toolbar`, `#edit-bar`, `#edit-zone`, `#portal-membertools-wrapper`.
  - Reset: `body.plone-toolbar-left/top` paddingak, `inline-edit-docked` paddinga; `can_edit` gabezia aprobetxatu edit-only CSS ez aplikatzeko.
- `toast-handler.js`: `body.iframe-preview` bada, ez irakurri/kontsumitu `sessionStorage["toast-message"]` (same-origin iframeek storage partekatzen dute).
- Beste edit JSak lehendik `body.can_edit` guarda dute, eta `iframe-preview`n `can_edit` ez denez, ez dira aktibatuko; hala ere guardak berrikusi.

### Preview JS eta markup-a

- `dynamic_view.pt`-n (can_edit blokean):
  - Admin barrean segmented `Desktop` / `Mobile` kontrolak (`aria-pressed`, ikonoa+etiketa) `rows-mangement`-en.
  - `#viewportPreviewModal` Bootstrap `.modal-fullscreen` modal-a: goiburuan titulua, preset segmented kontrola, dirty alert tokia, `btn-close`; gorputzean stage/frame/iframe, loading overlay, error alerta (`Saiatu berriro`/`Itxi`); `iframe` `title` i18n.
- `viewport-preview.js`:
  - `VIEWPORT_PRESETS`: desktop 1280×800, mobile 390×844; `localStorage` `cs_dynamicpages.previewViewport` (`desktop`/`mobile`, `try/catch`, default `desktop`).
  - URL builder: uneko path mantendu; `#hash`, `inline_edit`, `inline_edit_refresh`, `ajax_load`, `disable_border`, `disable_toolbar`, `enable_border`, `enable_toolbar` kendu; `cs_preview=1` gehitu; beste query-ak mantendu.
  - `fitPreset`: stage-a `ResizeObserver`-ekin neurtu; `scale=min(1, availW/width, availH/height)`; iframe layout finkoa `transform: scale()`, frame wrapperra `overflow: hidden`; ez jarri border/padding iframean; ez `zoom`.
  - Preset aldaketa: `width`/`height`/scale berriro kalkulatu URL-a birkargatu gabe; `localStorage` eta bi kontrolak sinkronizatu.
  - Karga/kontrola: iframe `load` + timeout + `contentDocument` egiaztapena; `error` gertakaria ez erabili; `hidden.bs.modal`-ean `src="about:blank"` eta entzuleak garbitu; loading/error/retry/close; `prefers-reduced-motion`.
  - Escape: iframe `contentDocument`-ari `keydown` listener lotu `load` bakoitzean; parent modalaren `hidden` garbiketa; focusa trigger kontrolera itzuli.
  - Iframe barruko estekak: click capture; same-origin estekak iframe barruan nabigatu top-level history-a zikindu gabe; kanpokoak `window.open(..., "_blank", "noopener")`; `_top`/`_parent` neutralizatu.
  - Dirty integrazioa: `inline-edit.js`-ak irakurketa-api/event txikia eskuragarri jarriko du (`window.csDynamicPagesInlineEdit.isDirty()` edo antzekoa); dirty bada modaleko alerta erakutsi eta gordetako bertsioa kargatu; inline editorea atzean mantendu eta ixtean berreskuratu.
  - `body.modal-open` + `inline-edit-docked` padding-elkarketa eta z-index egoerak berariaz probatu eta behar izanez gero CSS/JS bidez konpondu.

### Test-estrategia

- pytest integrazio/functional testak:
  - `body_class`: `cs_preview=1` → `iframe-preview` eta ez `can_edit`; normal → `can_edit`; anonimo → `[]`.
  - `DynamicView.is_clean_preview` eta `dynamic_view.pt` markup: `cs_preview=1`n edit-markaketa/admin barra/offcanvas/modalik ez; normal orrian bai.
  - Markup berria: admin barreko segmented kontrolak, modal fullscreen egitura, iframe stage, dirty alert, loading/error elementuak, i18n testuak.
  - Upgrade step `1016`/bundle erregistroa (beste upgrade testen ereduari jarraituz).
- Garapenean Playwright bidezko egiaztapen praktikoa (repoari menpekotasun berririk ez gehitu):
  - Desktop/Mobile preset-ak, iframe `innerWidth` 1280/390 eta Bootstrap breakpointak, modal barruko aldaketa birkargatu gabe, `localStorage` persistitzea, Escape iframe barruan, karga/errore/close garbiketa, estekak, dirty oharra, edit-mode/inline edit egoerarekin koherentzia eta reload ez behartzea.
- `make check` eta `make test` pasa beharko dira.
