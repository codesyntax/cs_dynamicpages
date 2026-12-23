Type: grilling
Status: resolved
Blocked by: 01, 02

## Question

Research-eko ondorioak kontuan hartuta, erabaki aurrebistaren UX eta interakzio xehetasunak:

- Admin barreko kontrolak: `Desktop` eta `Mobile` botoi bananduak edo segmented kontrola? Ikonak/etiketak, aktibo egoera, eta kontrolak modal irekita ere nola portatu.
- Modal/overlay: tamaina, device frame/chrome, toolbar-a, nola aldatu Desktop/Mobile artean itxi gabe, itxi/backdrop/Escape, scroll eta focus portaera.
- Gorde gabeko aldaketak: oharra non/nola erakutsi; preview irekitzea baimendu gordetako bertsioarekin ala blokeatu? Nola detektatu inline editorean dirty egoera.
- Iframe barruko estekak/nabigazioa: iframean nabigatu ala kanpoan ireki; nola itzuli orri nagusira.
- Loading/error/empty egoerak, i18n testuak (`en`/`es`/`eu`), eta prototipo bisual txiki bat egin behar den ala ez.
- Erabakiak `.scratch/viewport-preview/` mapa eta dagokion inplementazio-tiketarako argibide gisa utzi.

## Answer

- **Admin barreko kontrolak:** `Desktop` / `Mobile` segmented `btn-group` gisa, ikonoa + etiketa eta `aria-pressed` egoerarekin; azken aukera aktibo markatuta eta `localStorage` (`cs_dynamicpages.previewViewport`) gordeta. Klik egitean modal fullscreen bat ireki preset horretan.
- **Modalaren elkarrekintza:** modalaren goiburuan `Desktop`/`Mobile` kontrol bera egon, iframea birkargatu gabe aldatzeko; itxi X, Escape eta backdrop klikarekin; fokua lehengo trigger kontrolera itzuli. Modal fullscreen-ak admin barra estaltzen du; haren barruko kontrolak erabiltzen dira.
- **Gorde gabeko aldaketak:** inline editorea dirty badago, aurrebista irekitzen utzi baina modalaren goiburuan ohar argia erakutsi (“Gorde gabeko aldaketak daude; gordetako bertsioa erakusten da”); iframeak gordetako bertsioa kargatzen du. Inline editorea atzean irekita mantendu eta modal-a ixtean lehengo egoeran jarraitu, aldaketak galdu gabe.
- **Iframe barruko estekak:** same-origin estekak iframe barruan nabigatzen dira (top-level history-a ez zikintzeko moduan); kanpoko estekak fitxa berrian ireki `noopener`-ekin; `target="_top"`/`_parent` neutralizatu.
- **Karga/erroreak:** kargatzeko overlay/spinner; denbora-muga edo `contentDocument` errorean mezu bat + “Saiatu berriro” + “Itxi”; ixtean iframea `about:blank`-era garbitu; `prefers-reduced-motion` errespetatu; testuak i18n (`en`/`es`/`eu`).
- **Marko bisuala:** presetaren inguruan marko minimala (`border-radius` + `box-shadow`), device bezel faltsurik gabe; iframearen `border`/`padding` ez ukitu. Prototipo bisual bereizia ez da behar; zuzenean inplementatuko da.
