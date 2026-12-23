# Viewport preset-en neurriak, eskala eta iframe portaera

- **Ticket:** `.scratch/viewport-preview/issues/02-viewport-presets-iframe-behavior.md`
- **Branch:** `research/viewport-preview-presets`
- **Data:** 2026-12-23
- **Egoera:** research-osatua; inplementazioa eta UX erabakiak beste ticket batzuetan

## Laburpen exekutiboa

- **Mekanismoa baliozkoa da:** iframe baten barruko CSS `@media` queries iframearen beraren layout viewport-aren arabera ebaluatzen dira. `390px` zabaleko iframe batek Bootstrap `xs` mobile breakpoint-a aktibatzen du; `1280px` zabaleko iframe batek `xl` desktop breakpoint-a (`>=1200px`, `<1400px`). Hau Chrome 159-n berretsi da (ikusi 2. atala).
- **Iframea ez da `transform: scale()` bidez "engainatu" behar:** iframearen layout-a `1280px`/`390px` izan behar du; `transform: scale(...)` soilik pintura/koordenatu-espazio bisuala eskalatzen du, eta iframearen barruko `innerWidth` eta media queries presetaren zabalera mantentzen dute. Horregatik **ez** erabili `zoom` edo iframearen `width: 100%` gisa; horrek breakpointak oker aldatuko lituzke.
- **Gomendatutako preset neurriak:** Desktop `1280 × 800` (16:10, `xl`; ez `xxl`) eta Mobile `390 × 844` (19.5:9, `xs`). Etorkizuneko presetak JSON/datu-egitura batean definitu (`width`, `height`, `key`, etiketa i18n), kodean banatuta egon ez daitezen.
- **Eskala:** `scale = min(1, availableWidth / preset.width, availableHeight / preset.height)`. Inoiz ez handitu 1 baino gehiago. Iframearen inguruko markoa `box-shadow`/`outline` edo wrapper batekin egin, **inoiz ez iframearen `border` edo `padding`**, Bootstrap-en `box-sizing: border-box`-ek content box-a txikituko bailuke eta etorkizunean breakpoint mugan preset bat oker alda lezake.
- **Modal/overlay:** Bootstrap 5.3.8-ko `.modal-fullscreen` (edo antzeko overlay propioa) egokiagoa da `.modal-xl` baino: `modal-xl` max-width `1140px` da (`1200px+` host viewport-ean; `992px+`-rekin `800px`), eta `1280px` preseta ezin da eskalatu gabe erakutsi. `.modal-dialog-scrollable` **ez** erabili; modalaren gorputzak `overflow: hidden` izan behar du eta iframeak barruan scroll egin.
- **Kritikoa: Escape tekla:** Bootstrap-en `keydown` entzulea modalaren elementuan dago (parent dokumentuan). Iframe barruan fokatuta `keydown` gertaerak iframearen dokumentura joaten dira, ez parent-era; beraz, **iframe barruan Escape sakatzeak ez du modal-a itxiko** Bootstrap-en ohiko tratamendurik gabe. Iframearen dokumentuan `keydown` entzule bat jarri `load` bakoitzaren ostean (nabigazioen ostean berriro lotu) eta `modal.hide()` deitu.
- **Estekak/nabigazioa:** lehenetsiz, iframe barruko estekak iframean bertan nabigatzen du eta iframearen nabigazioak top-level session history-an linearizatzen dira (Back botoiak modal-a itxi beharrean iframean atzera egin dezake). `target="_top"` duten estekak parent orria utz dezakete. Gomendioa: iframearen dokumentuan `click` capture entzulea jarri, kanpoko estekak `_blank`/`noopener`-ekin ireki eta `_top`/`_parent` neutralizatu (UX erabakia ticket 03an).
- **Karga: ekintza `load`-arekin detektatu, ez `error`-arekin:** MDN-ren arabera iframeek ez dute `error` gertaerarik jaurtitzen, eta `load` beti jaurtitzen da edukia huts eginda ere. Beraz, timeout-a + `contentDocument`/URL egiaztapena behar dira; kargatzeko/errore egoerak i18n testuekin.
- **Performance:** iframeak dokumentu oso bat eta bere JS testuingurua du. Iframea ez kargatu orria ireki arte; `src` ezarri modal-a erakustean eta `hidden.bs.modal`-ean `src="about:blank"` (edo iframea ezabatu) jartzea gomendatzen da memoria, timer eta multimedia askatzeko. Preset-a aldaketak ez du iframearen URL-a berriro kargatu behar; `width`/`height` aldatzeak media queries berriz ebaluatzeko nahikoa da.
- **`localStorage`:** gorde `cs_dynamicpages.previewViewport` gakoan `"desktop"`/`"mobile"` balioekin; `try/catch` erabili (`SecurityError` gerta daiteke, eta repoak jada patroi hori du `inline-edit.js`-n). Same-origin iframeak parent-arekin storage partekatzen du (berretsita); ez da cookie baten beharrik. Balio ezezaguna bada, default segurura itzuli.

---

## 1. Preset-ak: neurriak eta gomendioak

### 1.1 Bootstrap breakpoint-ak

Bootstrap 5.3-ren default breakpoint-ak (eta Plone Classic UI-n bundletan sartutako Bootstrap 5.3.8-renak)[1][4][5]:

| Breakpoint | Infix | Neurria |
| --- | --- | --- |
| Extra small | — | `<576px` |
| Small | `sm` | `>=576px` |
| Medium | `md` | `>=768px` |
| Large | `lg` | `>=992px` |
| Extra large | `xl` | `>=1200px` |
| Extra extra large | `xxl` | `>=1400px` |

Ondorioak:

- `390px` → `xs`, mobile first oinarrizko estiloa (`sm`/`md`/`lg`/`xl`/`xxl` guztiak false).
- `1280px` → `xl` (`sm`/`md`/`lg`/`xl` true; `xxl` false).
- `1280px` ez da `xxl`; beraz `xxl`-ko container/rule bereziak ez dira aktibatuko. Hori da `1280px` preset batekin espero den portaera, baina dokumentatu eta kontuan hartu gero etorkizuneko presetetan (adibidez `1440px` desktop handia).

### 1.2 Neurri gomendatuak

- **Desktop:** `1280 × 800` px. Arrazoia: `1280px` erabiltzaileak eskatutako zabalera da; `800px` altuerak 16:10 ohiko laptop viewport bat ematen du, eta ez da gehiegi altua modal handi batean. Behar izanez gero, erraz aldatzeko konstantea izan dadila (`height` 720/800/900 arteko UX erabakia da).
- **Mobile:** `390 × 844` px. Arrazoia: `390px` eskatutako zabalera da, eta `844px` iPhone 12/13/14 klaseko viewport logiko ohikoa da (portrait). Mobile preset-a **ez** da 390 baino gehiago eskalatzen host viewport handietan; telefono baten tamaina erreal gisa erakutsi behar da, ez handituta.

Preset-ak datu-egitura honen antzeko batean definitu:

```js
const VIEWPORT_PRESETS = {
  desktop: { key: "desktop", width: 1280, height: 800 },
  mobile: { key: "mobile", width: 390, height: 844 },
};
```

Etorkizuneko tableta/preset libreak gehitzeko, ez da beharrezkoa `if (mobile) ... else ...` logikarik; `width`/`height` balioekin kalkulatu behar da dena.

### 1.3 Eskalatzeko formula eta muga fisikoak

Host viewport-a preset-a baino txikiagoa denean, eskala uniformea erabili:

```text
scale = min(1, availableWidth / preset.width, availableHeight / preset.height)
```

Non `availableWidth`/`availableHeight` diren modalaren barruko **stage**-aren content box-a (toolbarra, padding-a eta device frame-a kenduta; `ResizeObserver`-ekin neurtuta). Emaitza:

- Desktop 1280×800 host 1440×780 ingurunean: altuera-kalkuluak `scale ≈ 0.8–0.9`; iframeak 1280×800 layout-a mantentzen du, baina 1024×640 inguru ikusten da.
- Desktop host estuan (adibidez 1024px): `scale ≈ 0.72`; `1280px` breakpoint-a (`xl`) aktibo jarraitzen du.
- Mobile 390×844 host altuera txikiko modal-ean: `scale` altueraren arabera txikitzen da; `390px` `xs` breakpoint-a aktibo jarraitzen du.

**Ez** erabili `scale > 1`: Mobile preseta 390×844 baino handiagoa eginez gero, ez litzateke telefono baten viewport errealaren errepresentazio fidela izango.

Eskalatzeko CSS/JS eredua:

```css
.viewport-stage {
  flex: 1 1 auto;
  min-height: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden; /* beharrezkoa: iframearen layout box-a ez da eskalatzen */
}

.viewport-frame {
  position: relative;
  flex: none;
  overflow: hidden; /* transform-arekin eskalatutako edukia clipatu */
}

.viewport-iframe {
  position: absolute;
  top: 0;
  left: 0;
  display: block;
  border: 0;
  margin: 0;
  padding: 0;
  box-sizing: content-box; /* Bootstrap-en border-box-ak ez dezala content box-a txikitu */
  transform-origin: top left;
  transform: scale(var(--preview-scale, 1));
  background: #fff;
}
```

```js
function fitPreset(stage, frame, iframe, preset) {
  const availableWidth = stage.clientWidth;
  const availableHeight = stage.clientHeight;
  if (!availableWidth || !availableHeight) return; // modal ezkutuan (display:none) -> 0

  const scale = Math.min(
    1,
    availableWidth / preset.width,
    availableHeight / preset.height
  );

  iframe.style.width = `${preset.width}px`;
  iframe.style.height = `${preset.height}px`;
  iframe.style.setProperty("--preview-scale", String(scale));
  frame.style.width = `${preset.width * scale}px`;
  frame.style.height = `${preset.height * scale}px`;
}
```

Kontuan izan:

- `transform: scale()` ez da layout-aldaketa bat; iframearen box-a `preset.width × preset.height` izaten jarraitzen du, eta wrapperrak `overflow: hidden` behar du eskalatutako edukia `frame`-aren barruan mantentzeko.[8]
- **Ez jarri `border`-rik ez `padding`-ik iframearen elementuan.** Chrome-n berretsi da Bootstrap-en `box-sizing: border-box` + `border: 2px` erabiliz gero, `width: 390px` duen iframe baten content box-a `386px` bihurtzen dela (`innerWidth` 386). Oraingoa bezala `xs`/`xl` ez litzateke aldaketarik egongo 390/1280-rekin, baina etorkizunean `576px` bezalako breakpoint mugan egongo litzatekeen preset batean okerra litzateke. Device frame bisuala `box-shadow`/`outline` edo wrapper baten pseudo-elementu gisa egin, iframearen content box-a ukitu gabe.
- Iframea bere stage-aren barruan zentratzeko `display:flex` erabili; frame-aren tamaina eskalatua da, baina iframearen layout-ak preset neurria.

---

## 2. Bootstrap breakpoint-ak iframe baten barruan

### 2.1 Zer egiten du iframe batek

- `<iframe>` elementuak nested browsing context bat sortzen du, bere dokumentu propioa duena. `width`/`height` atributuei (edo CSS `width`/`height` content box-ari) dagokion viewport bat sortzen da; iframe barruko `window.innerWidth`/`innerHeight` eta CSS media queries viewport horretaz baliatzen dira.[2]
- **Eskala transformatuak ez du viewport-a aldatzen:** `transform` elementuaren koordenatu-espazio bisuala aldatzen du; ez du layout-ik aldatzen.[8] Beraz, `width:1280px; height:800px; transform:scale(0.5)` duen iframe baten barruan `window.innerWidth` `1280` da, eta `(min-width:1200px)` media query true da.
- **Bootstrap-en breakpoint-ak `min-width`/`max-width` media query-ak dira**, ez `container`-en tamainaren menpekoak.[1] Beraz, iframearen viewport zabalera errealaren araberakoak dira; CSS wrapper/container bidezko simulazioak ez luke emaitza bera emango (map-eko erabakia zuzena da).

### 2.2 `<meta name="viewport">`

Plone Classic UI-k `<meta name="viewport" content="width=device-width, initial-scale=1.0">` txertatzen du `plone.htmlhead.viewport` viewlet bidez.[3] Hori da gomendatutako balioa mobile-optimizatutako orrietarako.[6]

Iframe baten barruan, desktop browser batean ez du `device-width` host gailuaren araberakoa egiten: iframeak bere content box-a du `device-width` gisa/kontestuan. Berretsitako proban:

- `width="390"` iframea, Plone estiloko meta viewportarekin: `innerWidth: 390`.
- `width="1280"` iframea, meta berarekin: `innerWidth: 1280`.

Ez da beharrezkoa preview iframean `<meta name="viewport">` kentzea edo aldatzea; orriaren markup bera erabiltzeak preview fidela ematen du. Kontuz: benetako iOS Safari/Android Chrome-etan iframe baten viewport/meta portaera berezi batzuk egon daitezke (pinch-zoom, shrink-to-fit, orientazioa); hori Galdera irekietan dago. Ez da aldatu behar ezer probatu arte.

### 2.3 Device Pixel Ratio (DPR)

- `window.devicePixelRatio` physical pixel / CSS pixel ratioa da; DPR handiak ez du CSS viewport zabalera aldatzen, rasterizazio-dentsitatea baizik.[7]
- Iframe same-origin batean `window.devicePixelRatio` top-level leihoko balio bera da (gure proban `--force-device-scale-factor=2`-rekin iframearen DPR 2 zen, parent-arena bezala), eta `innerWidth` 390/1280 segitzen zuen.
- Ondorioz: **ez biderkatu preset-aren neurria DPR-arekin.** Preset-ak CSS pixel unitateetan definitu behar dira, ez device pixel unitateetan; media queries CSS pixel-etan ebaluatzen dira.

### 2.4 Orientation

- CSS `orientation: portrait` viewport-aren altuera >= zabalera denean da; `landscape` zabalera > altuera denean. Ez da gailuaren orientazio fisikoaren berariazko adierazle; MDN-k berak iframe bidezko adibideak darabiltza.[9]
- `390×844` preset-a `portrait` da; `1280×800` `landscape`. Horrek Bootstrap-en ohiko width breakpoint-ez gain orri barruko `@media (orientation: ...)` arauak ere espero bezala aktibatzen ditu.
- Host gailua biratzen denean, ez da nahitaez preset-a aldatu behar; preset-ak finkoak badira, iframearen orientazioa preset-arena izaten jarraituko du. Host berriro tamainatzean, eskala baino ez da berriro kalkulatu.

### 2.5 Scrollbar, scrollbar-width eta `innerWidth` vs `clientWidth`

Chrome-n egindako proban:

| Iframea | `innerWidth` | `documentElement.clientWidth` | Breakpoint emaitza |
| --- | --- | --- | --- |
| `width=390, height=844`, edukia 3000px altu | 390 | 375 (15px scrollbar bertikala) | `xs` (`>=576` guztiak false) |
| `width=1280, height=800`, edukia 3000px altu | 1280 | 1265 (15px scrollbar) | `xl` (`sm`/`md`/`lg`/`xl` true, `xxl` false) |
| `width=1280`, `transform: scale(0.5)` wrapper 640×400 barruan | 1280 | 1265 | `xl` berdin |

Media query-ak viewport zabaleraren arabera ebaluatzen dira (`innerWidth` mota), eta barruko scrollbarrak `clientWidth` txikitzen du. 390 eta 1280 bezalako presetentzat aldea ez da breakpoint-era iristen, baina etorkizunean breakpoint mugan dagoen preset bat (adibidez 576px) probatu behar da scrollbarrarekin. Iframearen `scrolling="no"` ez erabili; barruko scrollbarra benetako viewport portaera da.

### 2.6 Berretsitako proba metodologia

Probak `/tmp/opencode/iframe-test`-en egin ziren, local HTTP zerbitzariarekin, Chrome `159.0.8154.58` headless, `--force-device-scale-factor=2` kasu batean. Child dokumentuak `<meta name="viewport" content="width=device-width, initial-scale=1.0">` eta 3000px-ko edukia zituen; parent-ak `width`/`height` atributuekin 390×844 eta 1280×800 iframeak, eta 1280px iframe bat `transform: scale(0.5)` wrapper 640×400 barruan. Emaitzak 2.3–2.5 ataletan eta 6. atalean. **Ez da Safari/iOS edo Firefox-en probatu; horiek Galdera irekietan daude.**

---

## 3. Altuera eta scroll portaera

### 3.1 Gomendioa: viewport finkoa, barruko scrolla

Preview honen helburua viewport preset baten portaera erakustea denez:

- Iframearen altuera **finkoa** izan dadila preset-aren `height` balioa (`800` desktop, `844` mobile), baina host modalaren tamainara eskalatua.
- Orriaren edukia preset altuera baino luzeagoa bada, **scrollbarra iframearen barruan** agertuko da; hori da viewport baten portaera erreala.
- Modalaren `.modal-body`/stage-ak `overflow: hidden` izan behar du; ez `overflow-y: auto` (Bootstrap-en `.modal-dialog-scrollable`-k `.modal-body`-ari `overflow-y: auto` ematen dio[4]). Horrela ez da "scroll bikoitza" edo modal osoaren scrolla sortzen.
- Stage-a flex container batean `flex: 1 1 auto; min-height: 0;` izateak ahalbidetzen du iframearen stage-a gainerako espazioa hartzea; `.modal-fullscreen` erabiliz gero `.modal-content { height: 100%; }` eta `.modal-body` flexibilizatu daitezke.[4]

### 3.2 Uneko Bootstrap modal tamainekin arazoa

Bootstrap 5.3.8-ko CSS-an[4][5]:

- `.modal` `position: fixed`, `width: 100%`, `height: 100%`, `overflow-y: auto`; `display: none` jatorrian.
- `.modal-dialog` `max-width: var(--bs-modal-width)`; default `500px`; `.modal-lg`/`.modal-xl` `800px` (`992px+`); `.modal-xl` `1140px` (`1200px+`). Instalatutako CSS-an ez dago `.modal-xxl` araurik (nahiz Bootstrap 5.3 docs berriagoetan agertzen den); beraz, `.modal-xxl` klasea ez litzateke fidagarria Plone honetan.
- `.modal-fullscreen` `width: 100vw; max-width: none; height: 100%; margin: 0;` eta `.modal-content { height: 100%; }`, `.modal-body { overflow-y: auto; }`.

Beraz, `modal-xl` erabiltzeak `1280px` preseta 1140px-era estutzen du host viewporta `1200px+` bada, eta 800px-era `992px–1199px` bitartean; `1280px` preseta eskalatu gabe erakusteko ez da nahikoa. `modal-fullscreen` edo overlay propioa erabiltzea gomendatzen da preview modalarentzat; `.modal-fullscreen` bere `modal-body` overflow-y araua gainidatzi behar da preview modean `overflow: hidden` jartzeko.

### 3.3 Auto-height / ResizeObserver

- **Ez da auto-height gomendatzen** viewport preview interaktiborako: horrek iframearen altuera edukiaren altuerara egokituko luke, eta preset baten altuera finkoa eta barruko scrolla galduko lirateke (ez litzateke "mobile viewport" baten altuera errepresentatuko). `ResizeObserver`-ekin `iframe.contentDocument.documentElement.scrollHeight` jarraitzea ohikoagoa da posta elektronikoko/ txosten osoko snapshot baterako, ez viewport simulaziorako.
- `ResizeObserver` **stage-a** (host modalaren barruko leku erabilgarria) neurtzeko erabili, ez iframearen edukia: stage-aren zabalera/altuera aldatzen denean `scale` berriro kalkulatu. MDN-k dio ResizeObserver elementu baten content/border box-aren aldaketak jakinarazten dituela eta callback-ean bestelako layout aldaketa eginez gero loop-a sor daitekeela; hemen ez dago loop-arriskurik betiere stage-aren tamaina ez bada iframearen tamainaren menpe.[10]
- `ResizeObserver` callback-a `requestAnimationFrame`-ekin debounce egitea edo balioak alderatzea gomendagarria da; `display: none` egoeran (`modal` ezkutuan) `clientWidth`/`clientHeight` 0 direnez, ez kalkulatu `shown.bs.modal` baino lehen, edo 0 bada itzuli.
- **Alternatiba estandarra (ez beharrezkoa oraingo diseinurako):** MDN-k `meta name="responsive-embedded-sizing"`, `frame-sizing` CSS propietatea eta `requestResize()` aipatzen ditu iframe baten tamaina edukiaren arabera doitzeko.[2] Hori ez da erabili behar viewport-preset finkorako; ezta Plone-n onartua den ziurtatu gabe. Gainera, iframearen `resize`/edukiaren ResizeObserver-a dokumentua nabigatzean desager daiteke; `load` bakoitzean berriro lotu behar litzateke. Gure gomendioan ez da behar.

### 3.4 Host viewport txikia

- Host viewport-a preset-a baino txikiagoa denean (bai zabalera, bai altuera), goiko formula uniformeak biak egokitzen ditu; stage-a `overflow: hidden` denez ez da host-dokumentuko scroll horizontalik sortzen.
- Host oso txikia bada (adibidez 320px zabal, 500px altu, eta toolbarra), `scale` txikia izan daiteke eta testua irakurgaitza; UX ticket 03an erabaki daiteke gutxieneko eskalaren azpitik modal fullscreen-an scroll bertikal gehigarria onartzea edo device framea kentzea. Oraingoz gomendioa: scale uniformea eta marko bisual ahalik eta txikiena host txikietan.
- Modalaren `body.modal-open` Bootstrap-en `ScrollBarHelper`-ek `overflow: hidden` eta scrollbararen zabalera konpentsatzeko `padding-right` gehitzen dizkio `body`-ari eta `.fixed-top`/`.fixed-bottom` elementuei.[4][11] Repoak badu `.admin-bar-container.fixed-bottom` (z-index 1050) eta inline edit docked egoeran `body.inline-edit-docked { padding-right: ... }`; modal irekita inline editoria aldi berean irekiz gero, bi padding-k elkartu daitezke. Hau implementazio-ticketeko edge case da (ticket 04), baina kontuan hartu modal-a irekitzean inline edit offcanvas-a ixtea edo padding kalkulua kontrolatzea.

---

## 4. Sarbide-inklusibitatea eta elkarrekintza

### 4.1 ARIA/role eta egitura

Bootstrap 5.3.8-ko `Modal` klaseak `show()`-n[4][12]:

- `aria-hidden` kentzen dio modalaren elementuari;
- `aria-modal="true"` eta `role="dialog"` jartzen dizkio;
- `hide()` ostean `style.display = 'none'`, `aria-hidden="true"`, eta `aria-modal`/`role` kentzen ditu.

Bootstrap-en dokumentazioak[13] eta WAI-ARIA APG Dialog (Modal) Pattern-ak[14] eskatzen dute:

- Modalaren elementuak `aria-labelledby` izan dezala bisitako titulu batera (edo `aria-label`);
- Aukerako `aria-describedby` laburpen/abisu baterako (baina ez jarri `aria-describedby` edukia egitura semantiko konplexua bada; APGk hori saihesteko gomendatzen du);
- Modalaren edukia `role="dialog"` elementuaren ondorengo izan dadila (Bootstrap-en modal markoan `.modal-dialog`/`.modal-content` barruan);
- `tabindex="-1"` modalaren elementuan (Bootstrap-ek focus-a modalaren elementura eramaten du `focus:true` defaultarekin);
- ITXI beharreko elementu bisual bat (close botoia) eta `aria-label` i18n itzulita (repoan lehendik `.btn-close` + `aria-label` darabilte).
- Modalaren titulua heading egokia izatea; Bootstrap-en dokumentazioak gomendatzen du `.modal-title` `<h1>` gisa (edo egituraren araberako heading maila), baina repoaren lehendik dauden modalek `h2.h5` erabiltzen dute (`#inlineEditUnsavedModalLabel`, `#deleteElementModalLabel`). Hori dagoen testuinguruarekin koherentea izan dadila; ez da preview-aren berezitasuna.

APGk gogorarazten du `aria-modal="true"` jartzeak zentzua duela aplikazioak kanpoko edukia benetan inert egiten duenean eta bisualki iluntzen duenean; Bootstrap-en backdrop-arekin eta focus trap-arekin bat egiten du.

### 4.2 Focus trap eta focus-aren itzulera

Bootstrap-en `FocusTrap.activate()`[4][11]:

- `autofocus: true` denez, modalaren elementura (`tabindex="-1"`) fokatzen du;
- `document`-en `focusin` eta `keydown.tab` entzuleak jartzen ditu;
- `_handleFocusin`: focusa trapElement eta bere ondorengoetatik kanpo bada, lehen/azken focusable-ra birbidaltzen du;
- `focusableChildren` zerrenda: `a`, `button`, `input`, `textarea`, `select`, `details`, `[tabindex]`, `[contenteditable="true"]` (disabled/ikusezinak kenduta). **`iframe` ez dago zerrenda honetan** berariaz; hala ere nativoki fokagarria da, eta `trapElement.contains(iframe)` egiazkoa denez, focusa iframean sartzea onartzen du. Tab order naturalak iframe barruan nabigatzen du; iframe utzi eta kanpora joan nahi duenean, Bootstrap-en `focusin` entzuleak modalaren barruko focusable baten bila birbideratuko du. Espero da focus-a ez ihes egitea, baina probatu behar da modaleko toolbar/iframe konbinazioarekin.

**Garrantzitsua — Escape iframe barruan:** `Modal._addEventListeners()`[11] `keydown.dismiss` entzulea `this._element`-i (parent dokumentuko `.modal` elementua) lotzen dio. Iframe barruan fokatuta, teklatuko gertaerak iframearen dokumentura bidaltzen dira, ez parent dokumentura; beraz Bootstrap-en `Escape` kudeaketarekin ez da modal-a itxiko. Konponbidea:

```js
iframe.addEventListener("load", () => {
  const doc = iframe.contentDocument; // same-origin beharrezkoa
  if (!doc) return;
  doc.addEventListener(
    "keydown",
    (event) => {
      if (event.key === "Escape" && !event.defaultPrevented) {
        modal.hide();
      }
    },
    true
  );
  // estekak/nabigazioa kudeatzeko click capture entzulea ere hemen lotu,
  // eta iframearen barruan nabigatu bakoitzean berriro lotzeko load erabili.
});
```

- Iframeak same-origin izan behar du (`contentDocument` irakurgarria) Escape forwarding, estekak eta `localStorage` elkarbanatzeko. Ticket 01ak X-Frame-Options/CSP frame-ancestors aztertzen ditu; hori blobitzen bada, `postMessage` alternatiba beharko litzateke.
- Focus-aren itzulera: Bootstrap-en Data API-k (`data-bs-toggle="modal"`) `hidden.bs.modal`-ean triggerra berriro fokatzen du, baina JS bidez `new bootstrap.Modal(...).show()` deitzen bada (repoak `templates.js` eta `inline-edit.js`-n egiten duen bezala) ez da triggerraren focusa automatikoki itzultzen. APGk modal-a ixtean invoker elementura (edo beste leku logiko batera) itzultzea gomendatzen du; beraz, `show` aurreko `document.activeElement` gorde eta `hidden.bs.modal`-ean fokatu (admin barreko Desktop/Mobile botoia edo bestelakoa).
- Irekitzerakoan focusa modalera/titulura eraman; ez da komenigarria `iframe.focus()` automatikoki egitea (erabiltzailearen teklatua iframe dokumentura sartuko luke testuinguru aldaketa harrigarri batekin). Erabiltzaileak erabaki dezala iframean sartzen; `iframe` `title` argi batekin.

### 4.3 Backdrop eta Escape modal mailan

Bootstrap `Modal` defaultak[4][13]:

```js
{ backdrop: true, focus: true, keyboard: true }
```

- `backdrop: true`: backdrop klik -> modal closes; `backdrop: "static"`: ez du itxi, `hidePrevented.bs.modal` jaurtitzen da.
- `keyboard: true`: Escape -> `hide()`; `keyboard: false`: Escape -> `hidePrevented.bs.modal` (modal-a ez itxi).
- `focus: true`: focustrap aktibatu show ostean.
- `hide.bs.modal` event preventible da (adibidez gero etorkizunean dirty confirmation). `shown.bs.modal`/`hidden.bs.modal` CSS transitionaren ondoren jaurtitzen dira.
- Bootstrap-en modalak `position: fixed` erabiltzen du eta `body`-ko scrolla kentzen du; Bootstrap-en dokumentazioak gogorarazten du modalak ez direla nested modalez onartzen (bata bestearen gainean ez irektzea) eta `position:fixed`-eko elementuen barruan jartzean kontuz ibili behar dela.
- Backdrop-ak eta modalak z-index hauek dituzte Bootstrap 5.3.8-n: `.modal-backdrop` 1050, `.modal` 1055, `.offcanvas` 1045 (backdrop 1040), `.tooltip` 1080.[5] Repoaren `.admin-bar-container` 1050 da (`dynamicpageview.css`); beraz admin barra eta backdrop berdin daude eta backdrop DOM-an geroago txertatzen da Bootstrap bidez, seguruenik admin barra estaliko du. Admin barreko kontrolak modal irekita ikusgai edo erabilgarri jarri behar badira, haien z-indexa 1055 baino handiagoa izan behar da (adibidez 1060) edo kontrolak modalaren toolbarrean jarri. Hau UX/interakzio ticket 03ko erabakia da, baina inplementazioan z-indexa berrikusi.

### 4.4 `prefers-reduced-motion`

- Bootstrap-ek `prefers-reduced-motion: reduce` babesten du; CSS-an `.modal.fade .modal-dialog { transition: none; }` eta `.offcanvas { transition: none; }` daude.[4][5][15] Bootstrap-en accessibility dokumentazioak aitortzen du modal/offcanvas animazioak desaktibatzen direla erabiltzaileak hori eskatzen duenean.
- Previewrako geuk gehitu beharreko animazioak (device framearen sarrera, scale aldaketak, toolbarraren trantsizioak) `@media (prefers-reduced-motion: reduce)` bidez desaktitu. `transform: scale()` estatikoa (interakziorik gabe) ez da animazioa; baina preset aldaketan `transition` jarriz gero, `transition: none` ezarri reduce egoeran.
- Iframe barruko orriak berak ere `prefers-reduced-motion` errespetatzen du (browser-aren erabiltzaile-preferentzia dokumentu guztietan aplikatzen da); preview iframean ez da ezer berezirik egin behar horretarako, orriaren CSS-a bera da.

### 4.5 `title` eta i18n

- MDN-k[2] eta WCAG praktikek `<iframe>` elementu bakoitzak `title` atributu deskribatzailea izatea gomendatzen dute, pantaila-irakurgailuek testuingurua uler dezaten. `title` itzulgarria izan behar da (`i18n:attributes="title"`, domeinua `cs_dynamicpages`).
- Preview toolbarreko preset etiketak (`Desktop`, `Mobile`), loading/error testuak eta modalaren titulua `.pt`/JS-an i18n bidez sortu. Repoaren lehendik dagoen patroia: `dynamic_view.pt`-n `i18n:translate=""`, `i18n:attributes`, eta `inline-edit.js`-n loading/error testuak DOMetik hartzen ditu (`data-inline-edit-loading`, `[data-inline-edit-load-error]`) JS barruan hardcoded ingelesezko fallback-arekin. Preview berrian ere translatable testuak DOMetik pasatzea egokiena da (JS-ren fallback ingelesa salbuespen gisa soilik). Ezarri `t("...")` / `_()` patroia proiektuko `MessageFactory`-rekin; euskarazko testuak ere berriro erabil daitezke.

### 4.6 Modal vs offcanvas vs overlay propioa

- **Modal** gomendatzen da: Bootstrap modalak `role="dialog"`, `aria-modal`, focus trap, backdrop eta ESC kudeaketa dakar, eta repoak lehendik darabiltza modalak (`deleteElementModal`, `inlineEditUnsavedModal`, `templateModal`, `previewTemplateModal`).[16]
- **Offcanvas** ez da egokia 1280px preview zentratu baterako: offcanvas albo-panel bat da, `width` mugatua eta `position: fixed` aldamenekoa; repoak inline editatzeko offcanvas-a erabiltzen du (`backdrop:false, scroll:true`), baina preview osoa zentratzeko modal/overlay hobea da. Beste aukera bat "pantaila osoa" overlay propioa litzateke ARIA/focus kudeaketa eskuz eginez; Bootstrap modal fullscreen-ak jada ematen du oinarrizko semantika eta focus trap, beraz hura ez berrinplementatzea gomendatzen da.
- `inlineEditOffcanvas` eta preview modal-a aldi berean: Bootstrap-en dokumentazioak modal anitz ez onartzea gomendatzen du; offcanvas eta modal batera ireki daitezke baina `body`-ko overflow/padding eta focus trap konbinazioak nahas daitezke. Gonendioa: preview modal-a irekitzean inline edit offcanvas-a itxi (eta dirty bada confirmation egin) edo alderantziz; ticket 04ko inplementazio-erabakia.

---

## 5. Loading/error egoerak eta performance

### 5.1 Iframe `load`/`error` portaera

MDN-k berariaz dio[2]:

- Iframeek ez dute `error` gertaerarik jaurtitzen segurtasun-arrazoiengatik.
- `load` gertaera beti jaurtitzen da, baita iframearen edukia kargatzeak huts egin duen ere.

Ondorio praktikoak:

- Ez fidatu `iframe.addEventListener("error", ...)` batekin.
- `iframe` `src` ezarri aurretik `load` entzuleak jarri eta token/generation kontagailu bat erabili (repoak `inline-edit.js`-n `loadingToken` erabiltzen du) `about:blank`-eko hasierako `load` edo nabigazio zahar baten callback-ak ez nahasteko.
- Karga egoera modalaren barruan erakusi (spinner + `role="status"` + `visually-hidden` testua, `templates.js`-n lehendik dagoen patroia[17]) eta `load`-ean ezkutatu.
- Same-origin izanik, `load` ostean `iframe.contentDocument` irakur daiteke; `null` bada edo `location.href` `about:blank`/`chrome-error://` bada, errore egoera erakutsi. Hala ere, HTTP errore orri bat (404/500 HTML Plone-k itzulia) `contentDocument` gisa irakurgarria izan daiteke eta `load` normal gisa iritsiko da; beraz, timeout (adibidez 10–15s) eta erabiltzailearentzako "Berriro saiatu" botoia gehitu. Benetako HTTP status-a fidagarriago jakiteko, baliteke server-side preview endpoint batek errore-egoera adieraztea edo preflight `fetch` bat egitea, baina horrek karga bikoitza ekar dezake; ticket 01eko preview routearekin koordinatu.
- Loading/error testuak itzulgarriak: `role="alert"` erroreentzat, `aria-live` beharrezkoa bada, eta itzultzeko/fokatzeko kudeaketa egokia. Repoaren `inline-edit.js`-ko `.catch` blokeak `loadErrorMessage` DOMetik hartzen du eta `alert alert-danger` sortzen du; patronia berrerabili.

### 5.2 Performance

- Iframea dokumentu oso bat da: HTML, CSS, JS, irudiak eta Plone bundleak berriro kargatzen ditu eta JS testuinguru bereizia sortzen du. MDN-k ohartarazten du iframe bakoitzak memoria eta konputazio-baliabideak handitu egiten dituela.[2]
- **Lazy sorkuntza:** `<iframe src>` hutsik sortu (edo `src="about:blank"`); modal-a lehen aldiz irekitzean ezarri `src`. Orria kargatzean ez sortu preview iframea, ezta bi preset-etarako bi iframe ere.
- **Itxieran askatu:** `hidden.bs.modal`-ean `iframe.src = "about:blank"` edo iframea DOMetik kendu. Horrek barruko scriptak, timer-ak, bideoa/audioa eta memoria askatzen ditu. Hurrengo irekitzean berriz kargatu (baita gordetzearen ondorengo edizioen freskotasuna bermatzeko ere; browser cachea HTTP cachearen araberakoa izango da, eta Plone-ren cache headers arabera baliteke bertsio zaharra erakustea; `inline_edit_refresh` bezalako cache-busting parametroa edo preview routearen `no-store`/cache purge kontuan hartu).
- **Ez berrikargatu preset-a aldatzean:** iframearen `width`/`height` eta `transform: scale()` aldatzeak media queries berriz ebaluarazten ditu; ez da beharrezkoa `src` berriro esleitzea. Horrek karga-denbora eta testuingurua mantentzen ditu; baina barruko orriak `resize` event-ak jasoko ditu eta bere JS erantzuten badu, lehentasunaren araberakoa izango da (normalean desiragarria).
- Iframearen barruan editatzeko UIa/barrak ez kargatzeko, ticket 01eko `preview-mode`/query parametroa erabili; horrela bundle/script gehigarriak ekidin daitezke. Bestela, preview orriak Plone toolbarra, inline-edit.js-a, TinyMCE and so on kargatuko lituzke alferrik.
- Iframea `hidden`/`display:none` egoeran mantentzea ez da `hidden` moduan `src` mantentzea baino hobea performance-arako; `about:blank` edo kentzea hobea. `loading="lazy"` ez da beharrezkoa modal-a ireki arte `src` ez badago; baliteke etorkizunean múltiples preview-ekin erabilgarria izatea.

---

## 6. `localStorage` persistitzea

- Gako proposatua (map-an finkatua): `cs_dynamicpages.previewViewport`; balioak `"desktop"` eta `"mobile"` (string enum). Repoak lehendik gako hauek darabiltza: `cs_dynamicpages.inlineEditPanelWidth` eta `cs_dynamicpages.editPreference` (`inline-edit.js`), beraz konbentzio bera jarraitu.
- `localStorage` jatorri jakin bati dagokio (`protocol`/`host`/`port`), eta same-origin iframe batek parent-arekin storage bera partekatzen du.[18] Gure proban parent-ak idatzitako balioa iframearen `contentWindow.localStorage`-tik irakurri zen.
- `localStorage`-ek `SecurityError` jaurti dezake jatorri baliogabe/murriztutako politiketan edo cookieak blokeatuta.[18] Beraz, irakurketa/idazketa `try/catch` barruan egin (repoaren `inline-edit.js`-ko patroia), eta errorean memoriako balioarekin jarraitu; ez blokeatu preview-a.
- Balioa balidatu: ezagutzen ez den balioa edo `null` bada, default segurura joan (adibidez `desktop`; UX erabaki bat bada ticket 03an). Balioak gordetzea erabiltzaileak preset-a aukeratzen duenean egin, ez resize bakoitzean.
- `storage` gertaera ez da leiho berean jaurtitzen (beste tab/leiho batzuetan baizik); admin barreko eta modaleko kontrolen sinkronizazioa JS estado/eventu bereiziekin egin, eta `storage` entzulea aukerakoa da beste tab-eko aldaketak sinkronizatzeko. Preview modal-a admin barrarekin sinkronizatzeko, irekitzean eta preset aldaketan UIak irakurri/gorde balio bera.

---

## 7. Iframe barruko estekak eta nabigazioa

### 7.1 Gertatzen dena lehenetsiz

- Iframe baten barruan esteka bati klik egiten bazaio, nabigazioa **iframearen nested browsing context-ean** gertatzen da; parent orria ez da aldatzen, baina iframearen edukia aldatzen da eta `iframe` elementuan `load` gertaera jaurtitzen da berriro.[2]
- Iframearen barruko nabigazioak top-level browsing context-aren session history-an linearizatzen dira.[2] Beraz, erabiltzaileak Back botoia sakatzean, baliteke iframean aurreko orrira itzultzea modal-a itxi beharrean; hori nahasia izan daiteke. Modal-a ixtean iframearen `src` garbitzeak/iframea ezabatzeak ez du top-level history-tik sarrera horiek kentzen; baliteke `history` manipulazioa saihestea.
- `target="_top"` edo `target="_parent"` duten estekak eta iframe barruko JS-k `window.top.location` erabiltzeak parent orria nabigatu dezakete (same-origin iframeek `window.top` atzi dezakete; cross-origin iframeek sticky activation behar dute top-nabigaziorako).[2] Hori arriskutsua da editatzeko orria galtzeko, batez ere gorde gabeko aldaketekin.
- `target="_blank"` / `window.open()` esteka berri bat irekitzen du (popup blocker-aren araberakoa; `rel="noopener"` gomendagarria segurtasunerako). Formularioen bidalketak, `download` estekak eta `mailto:`/`tel:` bezalako protokoloak ere iframe barruan/kanpoan portaera berezia dute; preview orria trust same-origin dela suposatuz, baina erabiltzaileak ustekabean ekintza bat abiaraz dezake.

### 7.2 Gomendatutako kudeaketa

- Iframearen dokumentuan `click` capture entzulea jarri, `load` bakoitzaren ostean (nabigazio bakoitzak dokumentu berria dakar, eta entzule zaharrak desagertzen dira):
  1. `event.target.closest("a[href]")` lortu; ez ukitu `#` hash loturak (edukia barruan scrollatzeko) edo `mailto:`/`tel:` protocoloak, edo erabaki UXan.
  2. `target="_blank"` bada, utzi edo `window.open` erabili `noopener`-ekin.
  3. `target="_top"`/`_parent` bada, `event.preventDefault()` eta esteka `_blank` bezala ireki edo iframean bertan nabigatu.
  4. Kanpoko jatorriko estekak (`new URL(href, doc.baseURI).origin !== window.location.origin`) `_blank`/`noopener`-ekin ireki (edo erakutsi oharra), preview testuingurua ez galtzeko.
  5. Barruko estekak (same-origin, dynamic view orriaren barruan): UX erabakia ticket 03an. Bi aukera sendo:
     - **Iframean bertan nabigatu:** preview-a gunearen nabigazioa probatzeko baliagarria; `load` bakoitzean Escape/click entzuleak berriro lotu behar dira, eta Back history nahasia izan daiteke. Scroll-a goiko aldera doa nabigazioan (ohiko dokumentu portaera); iframearen tamaina finkoa eta eskalatua mantentzen da.
     - **Esteka berrian ireki:** preview orria beti hasierako dynamic view orrian mantentzen da, eta kanpora joateko arriskua minimizatzen da. Kanpoko estekak berrian irekitzea da gomendiorik seguruena; barruko esteketarako erabaki UX-a.
- Iframe barruko `load` bakoitzean:
  - Escape entzulea berriro lotu;
  - click entzulea berriro lotu;
  - loading/error egoera kudeatu (hasierako karga vs barruko nabigazioa);
  - iframearen `contentDocument.title` edo URL-a `history.replaceState`? Ez; ez aldatu preview orriaren URL-a ustekabean.
- **`sandbox` ez da gomendatzen** same-origin preview fidagarrirako: `allow-scripts` + `allow-same-origin` konbinazioa segurtasun-ikuspegitik desegokia da (iframeak sandbox atributua kendu dezake parent DOM-a atzi dezakeelako), eta `sandbox` gabe `contentDocument` eta Escape forwarding errazagoak dira.[2] Benetako arriskua `target="_top"`/JS bidezko top-nabigazioa da; sandbox-ik gabe click interception eta kode fidagarria nahikoa da. Alternatiba posiblea `sandbox="allow-scripts allow-same-origin allow-forms"` baina MDN-k berak ukatzen du segurtasun-berme gisa same-origin kasuan; ez da beharrezkoa.
- `iframe` barruko formularioak/JS erroreak: preview-modean editatzeko UIa ezkutatzen denez, ekintza gehienak esteka hutsak izango dira; hala ere edozein JS `window.top.location` erabil dezake. Kode fidagarria bada, erabiltzailearen testuinguruan arriskua txikia da; nahi izanez gero `window.top`/`window.parent` sarbidea `beforescriptexecute`? Hori ez da estandarra; ez da gehiegi konplikatu.

---

## 8. Inplementazio-gomendio zehatza (laburra)

1. **Markup:** `dynamic_view.pt`-n modal fullscreen bat, `id="previewViewportModal"`, `tabindex="-1"`, `aria-labelledby`, `aria-hidden="true"`; `.modal-dialog.modal-fullscreen` barruan toolbarra (preset controlak modal barruan, close botoia) eta `.preview-stage`/`.preview-frame`/`<iframe title="...">`. Iframeak hasieran `src` barik, `data-src` edo JS bidez ezarri.
2. **JS:** modulu/IIFE berria (edo `inline-edit.js`-etik bereizita, ticket 04k erabaki dezala), `VIEWPORT_PRESETS` konstanteak, `bootstrap.Modal.getOrCreateInstance(el, { backdrop: true/static, keyboard: true, focus: true })`, `show.bs.modal`/`shown.bs.modal`/`hidden.bs.modal` erabili; `ResizeObserver` stage-an; `fitPreset()`; `localStorage` try/catch; `iframe` `load` listeners Escape/click; `hidden` denean `src="about:blank"`; dirty unsaved notice ticket 03arekin koordinatuta.
3. **CSS:** Bootstrap 5.3.8 dagoeneko ematen ditu modal/backdrop/focus estekak eta reduced-motion; guk `.preview-modal`/`.viewport-stage`/`.viewport-frame`/`.viewport-iframe` gehigarriak, `overflow: hidden` modal body-an, `transform-origin: top left`, device frame `box-shadow`/`outline` bidez (inoiz ez iframe border), z-index admin barrarekin bateragarria (ticket 03).
4. **URL/preview mode:** ticket 01eko query/body mode erabili; iframeak URL garbia kargatu (inline_edit kendu, `#` kendu, preview-mode aktibo). Iframearen karga freskoa bermatu gordetzeko.
5. **i18n:** `title`, toolbar etiketak, loading/error testuak `cs_dynamicpages` domeinuan; JS-ren fallback-ak ez dira itzulgarriak diren iturri bakarra izan behar.
6. **Testak:** pytest/Playwright edo browser testekin egiaztatu: 390 iframeak `xs` class/behavior duela; 1280 iframeak `xl`; transform scale ondoren barruko `innerWidth` ez dela aldatzen; `localStorage` gordetzea/berreskuratzea; Escape iframe barruan; backdrop; focus itzulera; loading/error; preset aldaketak ez duela berriro kargatzen; iframearen itxieran `about:blank`.

---

## 9. Iturriak

1. Bootstrap 5.3 Breakpoints: https://getbootstrap.com/docs/5.3/layout/breakpoints/
2. MDN `<iframe>` element: https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/iframe
3. Plone viewport viewlet (installed package): `.venv/lib/python3.12/site-packages/plone/app/layout/viewlets/viewport.pt` (`<meta name="viewport" content="width=device-width, initial-scale=1.0">`); `main_template.pt` includes `provider:plone.htmlhead`.
4. Bootstrap 5.3 Modal docs: https://getbootstrap.com/docs/5.3/components/modal/ ; Bootstrap 5.3.8 source bundled in `plone/staticresources/static/bundle-plone/bundle.min.js.map` (`bootstrap.esm.js`: `Modal`, `Offcanvas`, `FocusTrap`, `Backdrop`, `ScrollBarHelper`).
5. Bootstrap CSS installed via Plone: `.venv/lib/python3.12/site-packages/plonetheme/barceloneta/theme/css/barceloneta.css` (breakpoint variables lines ~777–782, modal lines ~5432–5720, offcanvas lines ~6251–6760, reduced-motion modal/offcanvas).
6. MDN `<meta name="viewport">`: https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/meta/name/viewport ; W3C CSS Viewport Module Level 1: https://www.w3.org/TR/css-device-adapt-1/ (CSS Viewport Editor's Draft: https://drafts.csswg.org/css-viewport/)
7. MDN `Window.devicePixelRatio`: https://developer.mozilla.org/en-US/docs/Web/API/Window/devicePixelRatio
8. MDN `transform`: https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/transform
9. MDN `@media (orientation)`: https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/At-rules/@media/orientation (iframe adibideak barne)
10. MDN `ResizeObserver`: https://developer.mozilla.org/en-US/docs/Web/API/ResizeObserver
11. Bootstrap 5.3.8 source, `bootstrap.esm.js` (extracted from installed source map): `FocusTrap`, `Backdrop`, `ScrollBarHelper`, `Modal._addEventListeners`, `Modal._showElement`.
12. Bootstrap 5.3.8 `Modal` source: `_showElement()` sets `aria-modal`/`role="dialog"`; `_hideModal()` restores `aria-hidden="true"` and removes attributes.
13. Bootstrap 5.3 Modal Accessibility section: https://getbootstrap.com/docs/5.3/components/modal/#accessibility
14. W3C WAI-ARIA APG Dialog (Modal) Pattern: https://www.w3.org/WAI/ARIA/apg/patterns/dialog-modal/
15. Bootstrap 5.3 Accessibility (Reduced motion): https://getbootstrap.com/docs/5.3/getting-started/accessibility/#reduced-motion
16. Repo kodea: `src/cs_dynamicpages/views/dynamic_view.pt` (admin bar lines 336–403, inline edit offcanvas 506–544, modalak 546–749, `previewTemplateModal` 710–749), `src/cs_dynamicpages/browser/static/dynamicpageview.css` (admin bar z-index line 27–29, preview-mode 107–115), `src/cs_dynamicpages/browser/static/inline-edit.js` (localStorage keys lines 17–24, prefs 78–99, offcanvas options 398–405, loadingToken 1131, beforeunload 383–389), `src/cs_dynamicpages/browser/static/inline-edit.css` (panel width/docked 6–30), `src/cs_dynamicpages/browser/static/templates.js` (preview modal 126–180), `src/cs_dynamicpages/browser/static/editmode-toggle.js`.
17. Repo kodea: `src/cs_dynamicpages/browser/static/templates.js` lines 148–179 (loading spinner `role="status"`, error text) eta `inline-edit.js` lines 1196–1207 (error alert `role="alert"`).
18. MDN `Window.localStorage`: https://developer.mozilla.org/en-US/docs/Web/API/Window/localStorage
19. Bootstrap 5.3.8 CSS/JS empirically probatua Chrome 159.0.8154.58 headless-ekin (local HTTP server, `/tmp/opencode/iframe-test`, 2026-12-23): 390px iframe `innerWidth=390`, `clientWidth=375`, breakpoint guztiak false; 1280px iframe `innerWidth=1280`, `clientWidth=1265`, `sm`/`md`/`lg`/`xl` true, `xxl` false; transform scale(0.5) wrapper barruan `innerWidth` 1280 eta breakpoint berdinak; DPR 2 force-arekin iframe DPR 2 eta `innerWidth` ez zen aldatu; `border:2px` + `box-sizing:border-box` batek `innerWidth` 390→386 txikitu zuen; same-origin localStorage partekatua.

---

## 10. Galdera irekiak

1. **Benetako gailu mugikorrak:** iOS Safari eta Android Chrome-etan `<meta name="viewport">`/iframe portaera eta pinch-zoom bereziak probatzea; 390px iframea benetan `xs` gisa portatzen ote den eta host pagearekin scroll/scale arazorik ez duen. Chrome mahaigainean berretsita dago; Safari/Firefox ez.
2. **UX erabakia (ticket 03):** iframe barruko barne-estekak iframean bertan nabigatu ala leiho berrian ireki; `target="_top"` duten esteken tratamendua; formak/bestelako ekintzak; preview-a ixtean history garbitzea.
3. **Preset altuera eta etorkizuneko presetak:** Desktop `800` vs `720`/`900`; Mobile `844` vs `667`; etorkizuneko tableta/preset libreak; host oso txikietan gutxieneko eskala/scroll fallback; device frame/chrome bisualaren xehetasunak.
4. **Admin barraren eta modalaren sinkronizazioa/z-indexa:** admin barreko `Desktop`/`Mobile` kontrolak modal irekita ikusgai eta erabilgarri egon behar diren ala modalaren toolbarrean bakarrik; `.admin-bar-container` 1050 vs `.modal-backdrop` 1050 gatazka; dirty oharraren kokapena.
5. **Modal fullscreen vs overlay propioa:** `.modal-fullscreen` nahikoa den (modal body overflow gainidaztearekin) ala overlay propioa nahiago den; inline edit offcanvas-a irekita egonez gero nola koordinatu.
6. **Errore detekzio fidagarria:** iframe `load` beti jaurtitzen denez, HTTP 4xx/5xx eta CSP/`frame-ancestors` blokeoen bereizketa fidagarria nola egin (preview routearen erantzun-kodearen berri izatea, timeout/retry, `contentDocument` egiaztapena). Ticket 01eko preview routearekin koordinatu.
7. **Cache/freskotasuna:** preview-a irekitzean gordetako azken bertsioa bermatzea (iframe HTTP cachea, Plone cache headers, cache-busting parametroa edo `no-store`). Gorde ostean preview-a berriro kargatzean zer gertatzen den; dirtyaldian oharra.
8. **`localStorage` default balioa eta beste tab-eko sinkronizazioa:** balio ezezaguna/absentziaren defaulta (`desktop`?) eta `storage` event bidezko sinkronizazioa behar den ala ez; gako-izenaren azken baieztapena (`cs_dynamicpages.previewViewport` map-an finkatua).
