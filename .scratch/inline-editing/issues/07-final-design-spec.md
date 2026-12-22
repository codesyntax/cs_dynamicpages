Type: grilling
Status: claimed
Blocked by: 01, 02, 03, 04, 05, 06

## Question

Research eta prototipoaren emaitzen argitan, finkatu in-place edizioaren diseinua eta idatzi inplikazioen azterketa/gomendioa:

- UX eredu zehatza (klik/editatu, Save/Cancel, orezka/erroreak, preview-modearekin integrazioa).
- Arkitektura: nola persistitu (`plone.restapi` PATCH vs endpoint propio), nola eguneratu DOMa (fragment render vs reload), zerbitzari-aldeko field whitelist-a.
- Inplikazioak: segurtasuna/CSRF, TinyMCE/XSS, irudien erlazioak, cache purge + reindex, versioning ez izatea, etorkizuneko self-nesting/tiles migrazioa.
- Lehen urratsei buruzko gomendioa eta out-of-scope muga berriro finkatzea.
- Azterketa-dokumentua `.scratch/inline-editing/` azpian idatzi eta erabakiak maparen Decisions-so-far atalean islatu.

Hau HITL grilling saio bat da: erabiltzailearekin bat eginda finkatu behar da, ez autostuki erantzun.
