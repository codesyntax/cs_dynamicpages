Type: research
Status: open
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
