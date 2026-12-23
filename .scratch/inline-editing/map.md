## Destination

Row/featured eremuen zuzeneko (in-place) edizioaren azterketa eta gomendioa: bideragarritasuna, UX aukera zehatzak, arkitektura, inplikazioak (segurtasuna, cache/indexazioa, versioning, TinyMCE, irudiak, etorkizuneko eredu-aldaketa) eta lehen urratsen gomendioa jasotzen dituen erabaki/spec bat. UX zalantza nagusia argitzeko beharrezkoa bada, prototipo txiki bat.

## Notes

- Esparrua eta erabaki finkatuak (2026-12-22):
  - Eduki motak: `DynamicPageRow` eta `DynamicPageRowFeatured` (oraingo eredua; etorkizuneko self-nesting/tiles refactor-a out of scope, ohar gisa dokumentatuta).
  - Eremuak: eduki-eremuak — `title`, `description`, `text` (rich text), `link_text`/`link_url`, `related_image` + `image_position`. Layout/egitura-eremuak oraingoz formularioan utziko dira.
  - UX: in-place edizioa; eremu testualak tokian (TinyMCE barruan) eta ez-testualak popover/panel txikiarekin; gorde-eredu esplizitua (Save/Cancel).
  - Argitaratze-portaera: gaur egungo berehala argitaratzea + cache purge/reindex onartu eta dokumentatuta; draft/publish workflow-a out of scope.
  - Irudia: lehendik dagoen ContentBrowser patterna berrerabili (aukeratu/igo).
  - Tracker: local-markdown (`.scratch/inline-editing/`), branch `experimental` (`main`-etik abiatuta).
- Kontsultatu beharreko skillak: grilling, domain-modeling, plone-expert-developer, research.
- Azterketaren spec dokumentua `.scratch/inline-editing/` azpian idatziko da azken erabakia finkatzean.

## Decisions so far

<!-- the index: one line per closed ticket, enough to judge relevance, then zoom the link for the detail the ticket holds -->

- [Urrutiko branch-etako aurrekariak eta eredu-aldaketak](issues/05-prior-art-model-changes.md): `feature/nested-row-management-ux` (self-nesting, featured kentzea) eta `feature/custom-featured-fields` (whitelist formalean) gabeziak erakusten dituzte; diseinua mota-agnostikoa eta zerbitzari-aldeko whitelistarekin egin behar da.
- [Zerbitzari-aldeko field whitelist-a](issues/04-server-side-field-whitelist.md): ezkutatzea aurkezpen-mailakoa da; `IDeserializeFromJson` adapter bat (edo endpoint dedikatu bat) behar da registry-ko baimendutako eremuak zerbitzari-aldean inposatzeko, CSRF aktibo mantenduz.
- [TinyMCE inline edizioa Plone 6 Classic UI-n](issues/02-tinymce-inline-editing.md): `pat-tinymce`-k inline `contenteditable` modua onartzen du (`plone.inline` per-instance gainidatziz); HTML gordina editatu eta `raw` itzuli behar da, `text/output` ez baita lossless; Save/Cancel kudeaketa pertsonalizatua behar da.
- [plone.restapi PATCH portaera row/featured eremuetan](issues/01-plone-restapi-patch.md): zazpi eremuak PATCH bidez egunera daitezke; `IObjectModifiedEvent` abiarazten du (reindex + cache purge), baina ez dago fragment endpoint estandarrik eta `related_image` ez da irudi motetara mugatzen baliozkotzean.
- [related_image ContentBrowser pattern-a inline editatzeko](issues/03-related-image-inline.md): `pat-contentbrowser` berrerabil daiteke (`registry.scan`/instantzia); balioa `;`-z bereizitako UIDak dira eta PATCH `["<uid>"]`/`[]` JSONarekin egiten da; `maximumSelectionSize: 1` eta `uploadAcceptedMimetypes` gehitu behar zaizkio adapterrari.
- [In-place edizioaren prototipoa](issues/06-inline-editing-prototype.md): A bariantza (zuzenean tokian, Save/Cancel esplizitua) hartu da oinarri gisa; B (alboko inspektorea) eta C (eremu-chipak) etorkizuneko hobekuntza gisa dokumentatuta.
- [Azken diseinua eta azterketa/spec-a](issues/07-final-design-spec.md): azterketa eta gomendio osoa [`analysis.md`](analysis.md) fitxategian; `PATCH` + zerbitzari-aldeko whitelist-a + TinyMCE inline + ContentBrowser + birkarga fase 1ean.

## Not yet specified

Ez dago ezer zehaztu gabe; norakoa beteta (ikus [`analysis.md`](analysis.md)).

## Out of scope

- Layout/egitura-eremuak in-place editatzea (`width`, spacing, `columns`, `extra_class`, `fetchpriority_image`, `row_type`, collection query).
- Draft/aurrebista/publish workflow berria edo versioning gehitzea.
- Irudi-fitxategia zuzenean ordezkatzeko uploader berri bat.
- `DynamicPageRowFeatured` kentzea / self-nesting edo tiles eredura migratzea.
- Inplementazio osoa (azterketa/spec-a eta prototipo txikia baino harago) — etorkizuneko lan gisa.
