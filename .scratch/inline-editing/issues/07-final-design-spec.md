Type: grilling
Status: resolved
Blocked by: 01, 02, 03, 04, 05, 06

## Question

Research eta prototipoaren emaitzen argitan, finkatu in-place edizioaren diseinua eta idatzi inplikazioen azterketa/gomendioa:

- UX eredu zehatza (klik/editatu, Save/Cancel, orezka/erroreak, preview-modearekin integrazioa).
- Arkitektura: nola persistitu (`plone.restapi` PATCH vs endpoint propio), nola eguneratu DOMa (fragment render vs reload), zerbitzari-aldeko field whitelist-a.
- Inplikazioak: segurtasuna/CSRF, TinyMCE/XSS, irudien erlazioak, cache purge + reindex, versioning ez izatea, etorkizuneko self-nesting/tiles migrazioa.
- Lehen urratsei buruzko gomendioa eta out-of-scope muga berriro finkatzea.
- Azterketa-dokumentua `.scratch/inline-editing/` azpian idatzi eta erabakiak maparen Decisions-so-far atalean islatu.

Hau HITL grilling saio bat da: erabiltzailearekin bat eginda finkatu behar da, ez autostuki erantzun.

## Answer

- Azterketa/spec osoa: [`../analysis.md`](../analysis.md) (`.scratch/inline-editing/analysis.md`).
- Finkatutako gomendioa: **A bariantza** (zuzenean tokian, elementu bakoitzeko Save/Cancel esplizitua) edukizko eremuetarako; `plone.restapi` `PATCH` + zerbitzari-aldeko `IDeserializeFromJson` whitelist-a; TinyMCE inline `pat-tinymce`-rekin HTML gordina editatu/itzuliz; ContentBrowser patterna `maximumSelectionSize: 1`/MIME mugekin; gorde ostean `#<item-id>` birkarga + toast; `X-CSRF-TOKEN` beti eta CSRF aktibo.
- Inplikazio nagusiak: bezero-aldeko filtroa ez da segurtasun-muga; `text/output` ez da lossless; `related_image` ez da motaz balidatzen zerbitzari-aldean; `PATCH`-ek `IObjectModifiedEvent` (reindex + purge) abiarazten du, baina ez dago fragment endpoint estandarrik; versioning ez dago; etorkizuneko self-nesting/tiles migrazioa kontuan hartu.
- Hurrengo urrats posibleak: fase 1 MVP inplementazioa (out of scope oraingo mapan) eta, behar izanez gero, fase 2 fragment endpoint/UX hobekuntzak.
