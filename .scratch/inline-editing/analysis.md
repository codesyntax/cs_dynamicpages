# In-place edizioa dynamic pages row/featured eremuetan — azterketa eta gomendioa

- **Data:** 2026-12-22
- **Branch:** `experimental` (`main`-etik abiatuta)
- **Egoera:** azterketa/spec-a; inplementazio osoa out of scope (prototipo txiki bat baino ez da egin)
- **Tracker:** `.scratch/inline-editing/map.md`

## 1. Laburpena (TL;DR)

Bideragarria da `DynamicPageRow` eta `DynamicPageRowFeatured` elementuen eduki-eremuak (title, description, rich text, linka, irudia) tokian bertan editatzeko Plone edit-formulariora joan gabe. Ez da plug-and-play: gaur egungo kodea ez dago horretarako prestatuta, eta hainbat inplikazio tekniko eta segurtasun-/eredu-erabaki daude.

**Gomendioa:** fase 1 batean **A bariantza (zuzenean tokian, elementu bakoitzeko Save/Cancel esplizitua)** ezartzea, lehendik dauden Plone mekanismoak berrerabiliz:

1. **Idazketa:** `plone.restapi`-ko `PATCH` estandarra row/featured objektuaren URLan, JSONarekin eta `X-CSRF-TOKEN` bidaliz. Horren gainean, **zerbitzari-aldeko field whitelist-a** gehitu (`IDeserializeFromJson` adapter bat edo baliokidea) `row_type_fields` registrya eta edukizko eremu-onartuen zerrenda konbinatuz. Horrek locking, baimenak, baliozkotzea, erlazio-katalogoa, `IObjectModifiedEvent` eta lehendik daude reindex/cache purge subscriberrak mantentzen ditu.
2. **Rich text:** TinyMCE/`pat-tinymce` inline modua (`inline: true` per-instance; `plone.inline` ez aldatu). **HTML gordina (`raw`) editatu eta `raw` itzuli**, inoiz ez `text/output` itzulia GET→PATCH bidez (galera/normalizazioa dakar). Horretarako, balio gordinak zerbitzari-aldean prestatutako JSON payload batean bidali edo GET endpoint arin bat erabili, eta ez `text/output`-tik scrapeatu.
3. **Irudia:** lehendik dagoen `ContentBrowserWidget`/`pat-contentbrowser` pattern-a berrerabili. Adapterraren bi hutsune zuzendu: `maximumSelectionSize: 1` (`max_length=1` delako) eta, nahi izanez gero, `uploadAcceptedMimetypes: "image/*"`. Balioa `;`-z bereizitako UIDak dira; PATCH `{"related_image": ["<uid>"]}` edo `[]`.
4. **UX:** lehendik dauden edit-toolbar/preview-mode patternak erabili. Editatu botoiak edizio in-placea irekiko du (edukizko eremuentzat), baina Plone edit-formularako esteka manten daiteke layout/egitura-eremuak editatzeko.
5. **Eguneraketa:** fase 1ean, gorde ostean orria birkargatu `#<item-id>` aingurara (jada existitzen den redirect+toast patternarekin); fragmentu-eguneratzea (DOM ordezkapena) fase 2rako hobekuntza da.

## 2. Esparrua eta erabaki finkatuak

- **Eduki motak:** `DynamicPageRow` eta `DynamicPageRowFeatured` (oraingo row+featured eredua). Etorkizuneko self-nesting/tiles refactor-a out of scope, baina diseinuan kontuan hartu.
- **Eremuak (edukizkoak):** `title`, `description`, `text` (rich text), `link_text`/`link_url`, `related_image` + `image_position`.
- **Out of scope (oraingoz):** layout/egitura-eremuak (`width`, spacing, `columns`, `extra_class`, `fetchpriority_image`, `row_type`, collection query), draft/aurrebista/publish workflow berria, versioning, irudi-uploader berria, inplementazio osoa.
- **Argitaratze-portaera:** gaur egungoa onartzen da — gordetzeak berehala aldatzen du argitaratutako edukia eta cachea purgatzen du.
- **UX:** in-place edizioa, Save/Cancel esplizitua elementu bakoitzeko.
- **Tracker-a:** local-markdown `.scratch/inline-editing/`.

## 3. Gaur egungo egoera

- Row eta featured bakoitzak `${obj/absolute_url}/edit` estekari jarraitzen dio (Dexterity `@@edit` formularioa).
- Eremu-murrizketa `src/cs_dynamicpages/browser/static/edit_dynamicpagerow.js`-k egiten du **bezeroan soilik**, CSS `display: none` bidez, `@registry/cs_dynamicpages.dynamic_pages_control_panel.row_type_fields`-etik abiatuta. `@registry`-k `cmf.ManagePortal` eskatzen du; beraz editore arruntentzat 403 liteke eta murrizketa ez litzateke aplikatuko.
- `dynamic_view.pt`-k row bakoitza `row.render(request)` bidez margotzen du; featured-ak guraso-rowaren txantiloietan zuzenean.
- JS pila: vanilla `fetch` + `plone.restapi` (`DELETE`, `PATCH` ordering, `@purge`, `@templates`, `@apply-template`), Bootstrap 5, SortableJS CDN bidez, TinyMCE estandarra. Ez dago `package.json`/build pipeline-rik; JS/CSS fitxategiak `src/cs_dynamicpages/browser/static/`-en eta `profiles/default/registry/*_bundle.xml`-n erregistratuta.
- Item wrapper-ek jada erabilgarriak diren atributuak dituzte: `data-item-id`/`data-elementid`, `data-elementurl`, `data-parenturl`, `row_type` badgea, preview-mode (`body.preview-mode`), eta toast/redirect patternak.

## 4. Research emaitzak

Iturri osoak `research/*` branch-etan daude:

- `research/plone-restapi-patch` → `.scratch/inline-editing/research/plone-restapi-patch.md`
- `research/tinymce-inline-editing` → `.scratch/inline-editing/research/tinymce-inline-editing.md`
- `research/related-image-inline` → `.scratch/inline-editing/research/related-image-inline.md`
- `research/server-side-field-whitelist` → `.scratch/inline-editing/research/server-side-field-whitelist.md`
- `research/prior-art-model-changes` → `.scratch/inline-editing/research/prior-art-model-changes.md`

### 4.1 `plone.restapi` PATCH

- Zazpi eremuak idazgarriak dira deserializatzaile estandarrarekin; baliozkotzea eskema-oinarritukoa da. Ezezagunak, readonly edo baimenik gabeko eremuak **isilpean baztertzen** dira.
- `related_image`-k UID/path/URL/intid/`{"@id": ...}` edo balio bakarra onartzen du; `max_length=1` betetzen da, baina **ez du helburua irudi motetara mugatzen**.
- `text`-ek HTML gordina onartzen du; idazketan unescaped soilik, eta garbiketa `safe_html` output unean egiten da. **GET-ek `text.data`-n eraldatutako outputa itzultzen du**; beraz GET→PATCH round-trip-ek gordetako raw HTMLa normaliza/eralda dezake.
- `PATCH`-ek `IObjectModifiedEvent` abiarazten du (balioa benetan aldatzen denean), ez `IActionSucceededEvent`. Horrek lehendik dauden parent reindex (`index_contents_in_parents`) eta cache purge subscriberrak, objektuaren reindexa eta erlazio-katalogoa aktibatzen ditu.
- Baimena: `Modify portal content`. Blokeatutako elementuek 403 itzultzen dute `Lock-Token` egokirik gabe.
- CSRF: `PATCH`-ek `plone.protect`-en transform automatikoa saihesten du `plone.transformchain`-ek GET/POST ez direnak prozesatzen ez dituelako; `X-CSRF-TOKEN` bidaltzea kaltegabea/koherentea da. Ez da `X-Requested-With` erabiltzen.
- Ez dago HTML fragmentu estandarrik itzultzeko modurik: `PATCH`-ek 204 edo JSON (`Prefer: return=representation`) itzultzen du. `DynamicPageRowFeatured`-ek ez du fragment view independenterik.

### 4.2 TinyMCE / rich text

- Plone 6.1 Classic UI-n TinyMCE 7 + `pat-tinymce`: `text` eremua `<textarea class="pat-tinymce" data-pat-tinymce="...">` gisa errendatzen da; konfigurazioa widget bakoitzeko `PatternSettingsAdapter.tinymce()`/`TinyMCESettingsGenerator`-ek sortzen du. Chunks handiak (~2.4 MB + pluginak) lazily kargatzen dira.
- **Inline modua onartua dago** `plone.inline` (`ITinyMCELayoutSchema`, default `false`) bidez. `pat-tinymce`-k editatze-`div` kide bat sortzen du, textarea ezkutatu, `inline: true` eta `toolbar_mode: "scrolling"` jarri, eta `change`/`destroy`-ean sinkronizatzen du. `plone.inline` gune-mailakoa da → per-instance gainidatzi behar da. `destroy()`-ek editatutakoa textarea-ra idazten du, beraz Save/Cancel esplizituak kudeaketa berezia behar du.
- Segurtasuna: `RichTextValue.output`/`output_relative_to(context)`-ek filterrak eta `safe_html` aplikatzen ditu; mantendu `disable_filtering = False`. Inline modua zuzeneko DOM-ean dabil (iframe gabe); ez sartu inoiz HTML gordin fidagaitzik. Editorera pasako den balioa fidagarria/segurua izan dadila.
- Hizkuntza `html[lang]`-tik kargatzen da (`eu` badago); UI labelak `plonejsi18n` bidez. Gomendioa: lazily hasieratu soilik item aktiboa editatzeko orduan, eta `pat-tinymce` konfigurazioa berrerabili `tinymce.init()` gordinaren ordez.

### 4.3 `related_image` / ContentBrowser

- `ContentBrowserWidget`/`pat-contentbrowser`: `<input class="pat-contentbrowser" data-pat-contentbrowser="{...}" value="...">` ezkutua; Svelte UI pattern-ak muntatzen du; hautapenak `;`-z bereizitako UIDak idazten ditu inputean eta `change` gertaera jaurtitzen du.
- JS-tik: gomendatua inputa/aukerak **zerbitzari-aldean errendatzea** lehendik dagoen widget/adapter bidearekin; bestela `<template>` + `registry.scan(container)` / `new window.__patternslib_registry.contentbrowser(input)`.
- `max_length=1` eremuan `input.value` UID bakarra da (edo `""`); PATCH `{"related_image": ["<uid>"]}` edo `[]`.
- **Hutsune kritikoa:** `ContentBrowserWidget`-ek `maximumSelectionSize=1` `IChoice`-erako bakarrik ezartzen du, ez `RelationList`-erako; repo adapterrak ez du ezartzen, beraz UIak multi-selekzioa onartzen du eta zerbitzariak `TooLong`-ekin baztertzen du. Adapterrari `maximumSelectionSize: 1` gehitu behar zaio.
- `upload` aktibo dago `@@fileUpload` bidez (`AddPortalContent` eta karpetako motak behar ditu); repo adapterrak ez du MIME motarik mugatzen → `uploadAcceptedMimetypes: "image/*"` gomendatzen da. `selectableTypes` UI/bilaketa-aldekoa da; zerbitzari-aldeko PATCH-ek ez du Image mota inposatzen.
- Xehetasun bat: `.venv`-eko `plone.app.z3cform 4.7.9`-n `form.widget(..., vocabulary=...)` balio esplizitua `plone.app.vocabularies.Catalog`-ek ordezkatzen omen du `ContentBrowserWidget.update()`-n; inplementazioan egiaztatu.

### 4.4 Zerbitzari-aldeko field whitelist

- Gaur egungo `edit_dynamicpagerow.js` ezkutatzea aurkezpen-mailakoa da; `PATCH` zuzen batek edo form bidalketa manipulatzeak ez du eragozpenik. Gainera `@registry` `ManagePortal` baimenak baldintzatzen du.
- `plone.restapi`-ren `DeserializeFromJson`-ek readonly/canWrite/write_permission baino ez ditu kontuan; repo honek ez du `write_permission`-ik, beraz `Modify portal content` duen edonork edozein eremu alda dezake.
- **Gomendioa:** `IDeserializeFromJson` adapter pertsonalizatua `IDynamicPageRow` + `Interface`-rako, sarrerako gakoak registry-ko baimendutako eremuen aurka iragazi eta `super().__call__(..., data=filtered)` deitzeko (edo baliozkotze-errore esplizitua emateko eremu debekatuetan). Honek locking, baimenak, baliozkotzea, deserializatzaileak eta `ObjectModifiedEvent` mantentzen ditu.
- Alternatiba: `api/services/` azpiko `@inline-edit` PATCH/POST zerbitzu dedikatua, whitelist berbera partekatzen duena eta `IDeserializeFromJson`-era delegatzen duena; abantaila: fragmentu HTMLa itzul dezake eta whitelist zorrotza eremu guztietan mantendu.
- `origin/feature/improve-block-editing`-eko `browser/forms.py` z3c form klasikoetarako zerbitzari-aldeko filtroa da, ez `PATCH` estandarrerako; logika berrerabilgarria (dot/hyphen matching, widget test), baina ez da nahikoa.
- Mapping-xehetasuna: registry-k `IBasic.title`/`IRichTextBehavior-text` erabiltzen ditu; REST JSON gakoak izen soilak dira (`title`, `text`, `related_image`). Schema/interface bidezko mapping sendoa behar da. `DynamicPageRowFeatured`-ek ez du `row_type`; guraso-rowaren row_typea erabili behar da (edo `feature/custom-featured-fields`-en `each_featured_type_fields` kontzeptua portatu).
- **Segurtasuna:** whitelist-a config/UX inbariantua da, ez rol-sistema. Benetako rol-murrizketak `write_permission` edo egiaztapen esplizituen bidez egin. Mantendu CSRF aktibo eta bidali `X-CSRF-TOKEN` (`delete-row.js` bezala); ez kopiatu zerbitzu pertsonalizatuen `IDisableCSRFProtection`. Baimena: `cmf.ModifyPortalContent` + `plone.restapi: Use REST API`.

### 4.5 Aurrekariak eta etorkizuneko eredu-aldaketak

- `feature/nested-row-management-ux`: inplementatuta (baina unmerged) dagoen refactor handia. `DynamicPageRowFeatured` kentzen du, `DynamicPageRow` self-nesting bihurtzen du, eta upgrade `2000` batekin featured-ak `DynamicPageRow` seme-alaba bihurtzen ditu (`image-view`/`card-view`/`text-view`), eduki-eremuak erreskatatuz. Ez du inline ediziorik.
- `feature/custom-featured-fields`: `each_featured_type_fields` registry eremua eta `browser/featured_forms.py` gehitzen ditu featured add/edit formak filtratzeko; formu-geruza soilik da eta `DynamicPageRowFeatured`-ari lotuta. `PATCH` ez du estaltzen.
- `erral-tiles` eta `erral-refactoring-adding-custom-new-contenttypes`: dokumentu-plangintza soilik (tiles/annotations, eduki mota dedikatuak).
- **Ondorioa:** diseinua mota-agnostikoa izan behar da; saihestu `DynamicPageRowFeatured`/DOM klase zehatzetan gogor kodetzea; jarri UI-ukituak eman daitezkeen item wrapper generikoetan (ikuspegi errekurtsiboetan ere baliagarriak izan daitezen); zentralizatu eremu-onartuen ebazpena zerbitzari-aldean; erabili modifikazio-events estandarrak; eta utzi persistencia-geruza bat etorkizuneko tiles/migrazioetarako.

## 5. Gomendatutako UX eredua

**Oinarria: A bariantza** (prototipoa: `.scratch/inline-editing/prototype/inline-editing-prototype.html?variant=A`).

- **Sarrera:** row/featured toolbarreko "Editatu" botoiak edizio in-placea irekitzen du item horrentzat. Mantendu "Editatu formularioan" esteka (edo botoi bigarren mailakoa) layout/egitura-eremuak editatzeko. Preview-mode (`#editModeToggle` → `body.preview-mode`) aktibo dagoenean, ezkutatu edizio-ukitu guztiak.
- **Eremuak:** eduki-eremuak tokian bertan:
  - `title`: input/editable testua, tipografia mantenduz.
  - `description`: textarea auto-handitua edo contenteditable.
  - `text`: TinyMCE inline (`pat-tinymce`), gutxieneko tresna-barra.
  - `link_text`/`link_url`: bi eremu txiki lotura-blockaren ondoan.
  - `related_image` + `image_position`: irudiaren gainean "Irudia aldatu" → ContentBrowser patternaren popover/modal; `image_position` hautagailua.
- **Save/Cancel:** item bakoitzak barra propioa (sticky, item-aren goialdean): `Gorde` / `Utzi`, orezka-spinnerra, eta errore-mezu inline. `Esc`-ek gordetakorik gabe uzten du; aldagaiak draft-ean bizi dira gorde arte.
- **Baliozkotzea:** izenburua ezin da hutsik egon; lotura-URLa formato balioduna izan behar da. Akatsak barran/eremuan erakutsi; salbuespenak ez galtzeko.
- **Argitasun-balioa:** B bariantzako alboko inspektorea eta C bariantzako eremu-mailako chipak etorkizuneko hobekuntza gisa dokumentatzen dira (item askoko orrialde trinkoetarako edo diseinurako), baina fase honetako oinarria A da.
- **Fokua/irisgarritasuna:** editatzean fokua eremu egokira eraman, teklatuz nabigagarria izan, `aria-label`/etiketak, eta itzulpenak `cs_dynamicpages` domeinuan (`_(u"...")`, `make i18n`).

## 6. Gomendatutako arkitektura

### 6.1 Idazketa-bidea (fase 1)

- `PATCH <item-absolute-url>` `Content-Type: application/json`, `X-CSRF-TOKEN` eta `credentials: same-origin`; payload `{ "title": "...", "text": "<p>raw</p>", ... }` (bakarrik aldatu diren eremuak bidaltzea gomendatzen da).
- **Zerbitzari-aldeko whitelist-a:** `IDeserializeFromJson` adapter bat `IDynamicPageRow` (eta `IDynamicPageRowFeatured`) + `Interface`-rako, `row_type_fields` registryaren eta in-place baimendutako edukizko eremuen intersekzioa aplikatzen duena. Adapterrak:
  1. Eremu-onartuen multzoa ebazten du: row → `row_type`-ren `each_row_type_fields` + schema/behavior eremuak + edukizko allowlist; featured → guraso-rowaren `row_type` + featured schema/behaviorak.
  2. Bidaitako gako ezezagun/debekatuei 400 erantzuten die (ez isilpean baztertu).
  3. Baliozkotzea, locking, baimenak, erlazio-deserializazioa eta `IObjectModifiedEvent` estandarrak delegatzen ditu.
- **Related image balidazioa:** `related_image` erlazioaren helburua irudi objektua den egiaztatzea (edo `plone.image_objects` motetakoa), zerbitzari-aldean; `PATCH`-ek berak ez baitu mota hori inposatzen.
- **Rich text balio gordina:** ez irakurri `text/output`-tik eta ez bidali berriz PATCH bidez. Zerbitzari-aldean prestatu item editagarriaren **JSON payload bat** (HTML-gordineko balioekin, behar bezala escapeatuta, adib. `<script type="application/json">` edo `data-*` atributu egoki batean) edota endpoint arin bat balio gordinei eusteko. `Save`-n raw HTMLa bidali PATCH bidez; `safe_html` render/output unean egingo da.
- **Baimena eta locking:** `Modify portal content` itemean; blokeatutako itemek 403 itzuliko dute; bistaratu errorea barran. `plone.restapi: Use REST API` baimena ere behar da.
- **CSRF:** `X-CSRF-TOKEN` bidali beti; ez desgaitu `plone.protect`. Kontuan izan `PATCH`-ek transform automatikoa saihesten duela upstream (dagoen portaera); segurtasun-eredu zorrotzagoa behar bada, zerbitzu dedikatu bat (`POST`) erabili `plone.protect` estandarrarekin.
- **Cache/indexazioa:** `PATCH`-ek `IObjectModifiedEvent` jaurtitzen du; lehendik dauden subscriberrek parent reindex eta cache purge egiten dute. Ez da rocket science berririk behar, baina probatu behar da `related_image`/`text` aldaketekin.

### 6.2 Irakurketa eta DOM eguneraketa

- **Fase 1:** gorde ostean orria birkargatu `#<item-id>` aingurara (jada erabiltzen den redirect+toast patternarekin, `sessionStorage` `toast-message`). Sinplea, fidagarria eta lehendik dauden render/purge mekanismoekin koherentea.
- **Fase 2 (aukerakoa):** `@inline-edit` zerbitzu dedikatu batek (edo render helper batek) item berrizendatutako HTML fragmentua itzuli eta DOM-ean ordezkatu, birkargarri gabe. Horrek render-funtzioaren inbudentzia eta segurtasuna (HTML escape) zaindu beharko ditu.

### 6.3 UX/JS osagaiak

- Ez da JS build pipeline berririk sartu: vanilla JS + Bootstrap 5 + `fetch`, fitxategi berriak `src/cs_dynamicpages/browser/static/`-n eta bundle berria `profiles/default/registry/`-n.
- `pat-tinymce` eta `pat-contentbrowser` lehendik dauden pattern liburutegietatik erabili; ez berrikusi TinyMCE/ContentBrowser osagaiak.
- `text` editorea item aktiboa zabaltzean bakarrik hasieratu (lazy); `plone.inline` ez aldatu; per-instance `inline: true` ezarri.
- `RelatedImageContentbrowserPatternOptions` adapterra zuzendu: `maximumSelectionSize: 1` eta `uploadAcceptedMimetypes: "image/*"` (aukerakoa). Gaurko `RelatedImageFieldWidget` bidearekin koherentzia mantendu.
- `edit_dynamicpagerow.js` bezero-aldeko ezkutatzea mantendu/forman hobetu daiteke, baina ez da segurtasun-muga; zerbitzari-aldeko whitelista da benetako muga. Gainera, `@registry` baimen-arazoa (editore arruntentzat 403) konpondu/landu behar da form-filtro horretan.

### 6.4 Probak eta i18n

- Unitateak: `get_allowed_inline_fields`/whitelist helper, adapterraren gako-iragazkia eta 400/400 ez diren erantzunak, featured→parent row_type ebazpena, `related_image` helburu-mota balidazioa.
- Integrazioa/REST: `PATCH` bakoitzak eremuak gordetzen dituela, baliozkotze-erroreak, locking 403, `IObjectModifiedEvent` → reindex + cache purge subscriberrak, `related_image` max_length=1 eta obrazkoztea.
- Txantiloiak/JS: item editagarriaren JSON payloada behar bezala escapeatuta; preview-modean edizio-ukituak ezkutatzen direla (robot/functional ahal den neurrian).
- i18n: kate guztiak `_(...)` + `cs_dynamicpages` domeinua, `make i18n`; `eu`/`es`/`en` testuak.

## 7. Inplikazioen zerrenda

1. **Segurtasuna:** bezero-aldeko ezkutatzea ez da nahikoa; zerbitzari-aldeko whitelista eta baimen/locking probak ezinbestekoak. Ez pentsatu whitelista rol-sistema denik.
2. **XSS / rich text:** `safe_html` output-unekoa da; editatzeak HTML gordinarekin lan egin behar du zuzen. Inline DOMa ez da iframe isolatua; ez sartu balio fidagaitzik.
3. **Galera/normalizazioa:** `text/output` GET→PATCH round-tripak gordetako raw HTMLa alda dezake; saihestu.
4. **Irudia:** ContentBrowser multi-selekzioa eta MIME motak UI-an ezartzea; zerbitzari-aldean helburu-mota balidatzea; upload baimenak (`AddPortalContent`, karpetako motak).
5. **Cache/indexazioa:** `PATCH` → `IObjectModifiedEvent` → reindex + purge; birkargatu/fragmentua erabaki. Ez dago `IActionSucceededEvent`; workflow-trantsizioekin ez nahastu.
6. **Versioning argitalpena:** gordetzea berehala da publikoa; ez dago versioning/draft-ik. Erabiltzaileari argi adierazi eta etorkizuneko lan gisa dokumentatu.
7. **Errendimendua:** TinyMCE chunk handiak (~2.4 MB) eta ContentBrowser bundlea; hasieratu lazily item aktiboarekin.
8. **Etorkizuneko eredu-aldaketa:** `feature/nested-row-management-ux` (self-nesting, featured kentzea) eta `erral-tiles` (tiles/annotations) etor daitezke. Diseinua mota-agnostikoa eta item-wrapper generikoduna izan dadila; saihestu DOM/type zehatzetan akoplatzea.
9. **Arkitektura garbiketa:** registry-ko `interface.field` izenak JSON gako soiletara mapatzeko logika zentralizatua; JS DOM selector hauskorrak gainditzen ditu horrek.
10. **Testing/i18n:** goian zehaztutako probak eta itzulpenak derrigorrezkoak dira.

## 8. Fasekatutako plana

### Fase 1 — MVP in-place edizioa (edukizko eremuak)

- Item editagarriaren JSON payloada zerbitzari-aldean (raw balioekin) eta edit-toolbar botoia.
- A bariantzako UI: title/description/link/rich text/image editorea tokian, Save/Cancel barra, orezka/erroreak, Esc/Utzi.
- TinyMCE inline `pat-tinymce` bidez; `related_image` ContentBrowser patternarekin (adapterraren `maximumSelectionSize: 1` eta MIME muga).
- `PATCH` + `X-CSRF-TOKEN` + `IDeserializeFromJson` whitelist adapterra; `related_image` helburu-mota balidazioa.
- Preview-mode integrazioa; gorde ostean `#<item-id>` birkarga + toast.
- Probak + i18n (`make check`, `make test`, `make i18n`).

### Fase 2 — Hobekuntzak

- Fragment endpoint/`@inline-edit` bidez DOM eguneraketa birkargarri gabe.
- UX hobekuntzak: B alboko inspektorea eta C eremu-mailako chipak, item trinkoetarako.
- Layout/egitura-eremuak in-place (aukerakoa, esparru berria zabalduta).
- `each_featured_type_fields` (edo baliokidea) featured-erako zerbitzari-aldeko whitelist zehatzagoa; etorkizuneko self-nesting/tiles migrazioarekin bateragarritasuna egiaztatu.

## 9. Erreferentziak

- Mapa eta ticketak: `.scratch/inline-editing/map.md`, `.scratch/inline-editing/issues/`
- Prototipoa: `.scratch/inline-editing/prototype/inline-editing-prototype.html`
- Research branchak: `research/plone-restapi-patch`, `research/tinymce-inline-editing`, `research/related-image-inline`, `research/server-side-field-whitelist`, `research/prior-art-model-changes`
- Kode gakoa: `content/dynamic_page_row.py`, `content/dynamic_page_row_featured.py`, `views/dynamic_view.pt`, `views/dynamic_view.py`, `browser/static/edit_dynamicpagerow.js`, `behaviors/link_info.py`, `behaviors/related_image.py`, `adapters/patterns.py`, `controlpanels/dynamic_pages_control_panel/controlpanel.py`, `subscribers/index_contents_in_parents.py`, `cache/`
