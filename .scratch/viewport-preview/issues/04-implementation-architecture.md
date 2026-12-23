Type: grilling
Status: claimed
Blocked by: 01, 02

## Question

Research eta UX erabakien ondoren, finkatu inplementazio-arkitektura eta test-estrategia:

- Fitxategi/bundle antolamendua: `inline-edit.js` barruan sartu ala `preview.js` script berri bat eta CSS bereizia; `dynamic_bundle.xml`/bundle erregistroan nola gehitu; karga-ordena eta cache.
- Backend aldaketak: URL query parametroa/body klasea `dynamic_view.py`/`dynamic_view.pt`-n ala JS soilik; iframe URL garbia eta preview CSS; Plone toolbar/bundle portaera.
- Testak: zeintzuk pytest integrazio/functional eta zeintzuk browser/Playwright; zer estali (admin bar kontrolak, iframe URL/preview-mode, Desktop/Mobile preset-ak, localStorage persistitzea, dirty oharra, edit mode/inline toggleekin koherentzia, i18n).
- Edge cases: `editModeToggle`/`preview-mode`, `inline-edit-docked` padding-right, offcanvas irekita, modal irekita, `localStorage` ezin erabiltzea, CSP/headers.
- Erabakiak mapa itxi aurretik argibide gisa utzi.

## Answer
