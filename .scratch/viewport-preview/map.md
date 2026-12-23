## Destination

Desktop/Mobile viewport-previewaren diseinua eta inplementazio-argibideak zehaztea: beheko admin barreko kontrolen bidez modal/overlay iframe batean orri osoa garbi ikustea, Desktop (1280px) eta Mobile (390px) preset-ekin, azken aukera gogoratuta, eta editatzeko UIarekin eta gorde gabeko aldaketekin koherentziaz jokatuta.

## Notes

- Finkatutako norabidea (2026-12-23):
  - Mekanismoa: **modal/overlay bat iframe batekin** (Bootstrap media queries benetako viewport-aren araberakoak dira; CSS wrapper/container batek ez luke emaitza fidela emango).
  - Preset-ak: **Desktop (1280px)** eta **Mobile (390px)**; arkitektura tableta/etorkizuneko preset-etarako zabalgarria.
  - Edukia: **orri osoa** (header/footer barne) iframean, baina editatzeko UIa/barrak ezkutatuta.
  - Gorde gabeko aldaketak: aurrebistek **gordetako bertsioa** erakutsiko dute, eta ohar argia agertuko da gorde gabeko aldaketak ez direla ikusten.
  - Kontrolak: admin barrean `Desktop` / `Mobile`, eta modalaren barruan ere aldatzeko aukera; azken aukera `localStorage`-n (`cs_dynamicpages.previewViewport`).
- Kontsultatu beharreko skillak: `plone-expert-developer`, `research`, `grilling`, `prototype`.
- Branch: `experimental`; tracker: local-markdown (`.scratch/viewport-preview/`).
- Testuingurua: `dynamic_view.pt`-ko beheko `.rows-mangement` barran `Edit Mode` eta `Inline edit` switch-ak daude jada; `inline-edit.js` eta `dynamicpageview.css`/`inline-edit.css` kudeatzen dute editorearen egoera.

## Decisions so far

<!-- the index: one line per closed ticket, enough to judge relevance, then zoom the link for the detail the ticket holds -->

- [Viewport preset-en neurriak, eskala eta iframe portaera](issues/02-viewport-presets-iframe-behavior.md): 390px/1280px iframe-ek Bootstrap `xs`/`xl` aktibatzen dute; layout finkoa + `transform: scale()`, `modal-fullscreen` (ez `modal-xl`), Escape iframean entzun behar da, eta iframe karga/esteka/localStorage xehetasunak finkatuta (ikusi research branch-a).
- [Iframe bidezko aurrebista garbia Plone 6 Classic UI-n](issues/01-iframe-clean-preview.md): same-origin iframea onartua (`SAMEORIGIN`, CSPrik ez); URL garbia `?preview=1` parametroarekin; `iframe-preview` body klasea + CSS/markaketa ezkutatzea eta Plone toolbar paddingaren neutralizazioa gomendatuta (ikusi research branch-a).
- [Aurrebistaren UX eta interakzio xehetasunak](issues/03-ux-interaction-details.md): admin barreko segmented Desktop/Mobile kontrolak, modal fullscreen-a (X/Escape/backdrop, focus return), dirty oharra + inline editorea atzean mantentzea, same-origin estekak iframean / kanpokoak fitxa berrian, loading/error + retry, marko minimala eta prototiporik gabe.
- [Inplementazio-arkitektura eta test-estrategia](issues/04-implementation-architecture.md): bundle dedikatu berria (`viewport_preview`, upgrade 1016), `?cs_preview=1` + `iframe-preview` body klasea eta zerbitzari-aldeko edit-markaketa ezabatzea, `modal-fullscreen` + `ResizeObserver`/scale/iframe URL builder, dirty API txikia, estekak/Escape/cleanup, eta pytest + garapenean Playwright bidezko egiaztapena.

## Not yet specified

<!-- ez dago ezer zehaztu gabe; azken arkitektura-tiketa irekia da -->

## Out of scope

- Inline editorean gorde gabeko aldaketen live sinkronizazioa iframe-ko aurrebistan (lehen iteraziotik kanpo).
- Tableta preset-a eta zabalera libreko preset-ak (etorkizuneko iterazioa; arkitektura zabalgarria utziko da).
- CSS wrapper/container bidezko simulazioa azken mekanismo gisa (ez-fidela Bootstrappen media queries direla eta).
- Inplementazio osoa (mapa hau diseinua/erabakia argitzeko da; inplementazioa mapa itxi ondorengo lana da).
