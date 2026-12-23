Type: research
Status: resolved
Blocked by:
Research branch: `research/viewport-preview-presets` → `.scratch/viewport-preview/research/viewport-presets-iframe-behavior.md`

## Question

Zeintzuk dira Desktop/Mobile viewport-preview modal/overlay baten neurri, eskala eta portaera xehetasun teknikoak?

Aztertu:

- Zer zabalera/altuera/eskala erabili Desktop (1280px) eta Mobile (390px) preset-ekin modal/overlay batean? Nola eskalatu Desktop zabalera host viewport-era egokitzeko behar bada, eta nola portatu Mobile host batean.
- Nola aplikatzen dira Bootstrap breakpoint-ak iframe baten barruan (`<meta name="viewport">`, iframe CSS px vs device pixel ratio, orientation, iframe width/height); baieztatu 390px iframe batek benetan mobile breakpoint-ak aktibatzen dituela eta 1280px iframe batek desktop breakpoint-ak.
- Iframearen altuera eta scroll portaera: barruko scrolla vs kanpoko scrolla, auto-height/ResizeObserver, modal full-screen/offcanvas, host viewport txikia.
- Sarbide-inklusibitatea eta elkarrekintza: modal/overlay `aria`/role, focus trap, Escape/backdrop, teklatua, `prefers-reduced-motion`; loading/error egoerak; performance (orria bitan kargatzea); `localStorage` persistitzea.
- Iframe barruko estekak/nabigazioa: zer gertatzen den esteka bati klik egitean, scroll/height aldaketak, kanpora joateko arriskua.
- Iturriak: Bootstrap 5/Plone modal patternak, estandarrak, browser behavior, repo honetako modal/offcanvas kodeak.

## Answer

- **Breakpoint-ak iframe barruan benetan aplikatzen dira:** `390px` iframe bat Bootstrap `xs` da eta `1280px` bat `xl`. `transform: scale()` erabiltzean iframearen barruko `innerWidth`/media queries presetaren zabalera mantentzen dute; DPR-arekin ez da presetaren neurria biderkatu behar.
- **Preset-ak:** Desktop `1280×800` eta Mobile `390×844` (CSS px). Etorkizunerako `{key, width, height}` datu-egitura gomendatu da.
- **Eskala:** `scale = min(1, availableWidth / width, availableHeight / height)`; iframearen layout-a finkoa, `transform: scale()` eta wrapper `overflow: hidden`. Ez jarri border/padding iframean (`border-box`-ek content box-a txikitzen du; `386px` emaitza ikusi zen 390px iframe batean). Ez erabili `zoom`.
- **Modal/overlay:** Bootstrap `.modal-fullscreen` edo overlay propioa (`.modal-xl` 1140px-era mugatzen da eta ez du 1280px preseta ondo erakusten); `.modal-dialog-scrollable` ez erabili; modal body `overflow: hidden` eta scrolla iframe barruan.
- **Escape:** Bootstrap-en keydown listener-a parent modal elementuan dago; iframe barruan Escape sakatuta ez du modala ixten. Iframearen `contentDocument`-ari `keydown` listener lotu `load` bakoitzean.
- **Estekak/nabigazioa:** estekak iframean nabigatzen dute eta top-level session history-an sartzen dira; `target="_top"`-ek parent orria utz dezake. Click interception eta kanpoko estekentzako `_blank`/`noopener` gomendatu dira (UX erabakia ticket 03an).
- **Karga/perf:** iframeek ez dute `error` jaurtitzen eta `load` hutsegin arren ere jaurtitzen da; timeout + `contentDocument` egiaztapena behar. Iframea modal irekitzean kargatu eta ixtean `about:blank`/ezabatu; preset aldaketak ez du URL-a berriz kargatu behar.
- **Storage/a11y:** `localStorage` `cs_dynamicpages.previewViewport` (`desktop`/`mobile`), `try/catch` eta default segurua; `aria-labelledby`/dialog semantics, focus return, `prefers-reduced-motion` eta i18n kontuan hartu.
- **Galdera irekiak:** iOS Safari/Android benetako portaera, esteken nabigazio UX finala, preset altuerak, admin barraren z-index sinkronizazioa eta HTTP errore detekzio fidagarria. Xehetasun osoa: branch `research/viewport-preview-presets`, `.scratch/viewport-preview/research/viewport-presets-iframe-behavior.md`.
