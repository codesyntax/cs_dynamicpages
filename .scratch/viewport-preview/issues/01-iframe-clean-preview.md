Type: research
Status: open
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
