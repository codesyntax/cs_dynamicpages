Type: research
Status: resolved
Blocked by:
Research branch: `research/viewport-preview-iframe` → `.scratch/viewport-preview/research/iframe-clean-preview.md`

## Question

Zein da same-origin iframe batean `dynamic-view` orri osoa garbi kargatzeko bide teknikoa Plone 6 Classic UI-n?

Aztertu:

- Plone-k erantzun-izenburuetan `X-Frame-Options` edo `Content-Security-Policy: frame-ancestors` jartzen ote du, eta same-origin iframea eragotz dezakeen (baita Plone toolbar, modal edo overlay elementuekin).
- Nola kargatu uneko orria iframe batean editatzeko UIa ezkutatuta: URL query parametro bat (`?preview=...`), `preview-mode`/body klase bat, CSS bidezko ezkutatzea edo beste mekanismo bat. Zer aldatu behar da `dynamic_view.pt`/`dynamic_view.py`/bundle CSS/JS-n?
- Zein URL erabili behar da (uneko path, query-ak mantendu/kendu — batez ere `inline_edit`, `#anchor` kendu, Plone toolbar/portlet moduak) eta baliabideak (CSS/JS/irudiak) iframe barruan ongi kargatzen direla.
- Nola saihestu admin barra, `.edit-options`, offcanvak, modalak eta Plone toolbarra iframe barruko aurrebistan.
- Ba al dago Plone-ek lehendik duen device/viewport preview edo iframe-kin lotutako osagai/pattern erabilgarririk?
- Iturriak: repo kodea, `.venv` paketeak, Plone dokumentazioa, HTTP buruak/erantzunak.

## Answer

- **Same-origin iframea Plone 6.1 Classic UI-n berez onartua dago:** `plone.protect`-ek `X-Frame-Options: SAMEORIGIN` ezartzen du eta Plone core-k ez du CSP `frame-ancestors` jartzen. `__ac` cookie-a (`SameSite=Lax`) same-origin iframean bidaltzen da. Kanpoko proxy batek `DENY` edo `frame-ancestors 'none'` jartzen badu, ordea, eragotziko luke.
- **Iframe URL-a:** uneko path mantendu, `#hash`, `inline_edit`, `inline_edit_refresh`, `ajax_load` eta legacy `disable_border`/`disable_toolbar`/`enable_*` kendu, eta `?preview=1` (edo `?cs_preview=1`) gehitu. Ez erabili `ajax_load=1` (tema/header/footer galtzen da) ezta `disable_border`/`disable_toolbar` ere (Plone 6-n toolbar osoa ez dute ezkutatzen).
- **Ezkutatzeko mekanismoa:** `body_class.py`-n `iframe-preview` body klase dedikatu bat gehitu (`can_edit` ez jartzea edit-only JSak geldiarazteko), eta CSS bidez ezkutatu `.edit-options`, `.admin-bar-container`, `.offcanvas`, `.modal`/`.modal-backdrop`, `.toast-container`, `.inline-edit-resize-handle`, `.inline-edit-trigger`, `#portal-toolbar`, `#edit-bar`, `#edit-zone`, `#portal-membertools-wrapper`; gainera `body.plone-toolbar-*` paddinga eta inline-edit dock paddinga neutralizatu. Ahal bada, edit-only markaketa zerbitzari-aldean ere ez errendatu eta `toast-handler.js` babestu (same-origin iframeek sessionStorage partekatzen dute).
- **Plone-n ez dago lehendik device/viewport iframe preview osagairik:** gertuen daudenak `ajax_load`, Bootstrap/`pat-plone-modal` eta repo honetako template-snippet aurrebista modala dira, baina ez dute viewport simulaziorik egiten.
- Xehetasun osoa: branch `research/viewport-preview-iframe`, `.scratch/viewport-preview/research/iframe-clean-preview.md`.
