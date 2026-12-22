Type: research
Status: resolved
Blocked by:

## Question

Zein da plone.restapi `PATCH` bidez `DynamicPageRow` / `DynamicPageRowFeatured` eremuak (`title`, `description`, `text`, `link_text`, `link_url`, `related_image`, `image_position`) eguneratzeko portaera zehatza?

Aztertu:

- Zein eremu onartzen diren eta nola baliozkotzen diren (batez ere `related_image` RelationList/RelationChoice eta rich text).
- `IObjectModifiedEvent` / action events abiarazten diren, eta horrek bizi dauden reindexazio (`index_contents_in_parents`) eta cache purge subscriberrak aktibatzen dituen.
- CSRF/autentikazio/baimen baldintzak (`X-CSRF-TOKEN`, `Modify portal content`, `X-Requested-With`).
- Badagoen modu estandarrik row/featured berrizendatutako HTML zati bat lortzeko gorde ostean (ala orria birkargatu behar den).
- Iturri nagusiak: plone.restapi dokumentazioa, `.venv`-eko plone.restapi kodea, repo honetako subscribers/cache kodea.

## Answer

- `PATCH` estandarrak bi eduki motetan funtzionatzen du Dexterity deserializatzaile estandarrarekin; zazpi eremuak idazgarriak dira, baliozkotzea eskema-oinarritukoa da, eta ezezagunak/readonly/baimenik gabeko eremuak isilpean baztertzen dira.
- `related_image`-k UID/path/URL/intid/`{"@id": ...}` edo balio bakarra (zerrendara bildua) onartzen du; `max_length=1` betetzen da, baina baliozkotzeak ez du helburua irudi motetara mugatzen. `image_position`-ek `left`/`right` edo `{"token": ...}` onartzen du.
- `text`-ek HTML gordina edo `{data, content-type, encoding}` onartzen du; HTML gordina idazketan soilik unescaped egiten da, eta `safe_html` eraldaketa output unean gertatzen da. GET-ek `text.data`-n eraldatutako outputa itzultzen du, beraz GET→PATCH round-trip-ek gordetako HTML gordina normaliza dezake.
- `PATCH`-ek `IObjectModifiedEvent` abiarazten du (balioa benetan aldatzen denean) eta ez `IActionSucceededEvent`; honek lehendik dauden parent reindex eta cache purge subscriberrak, objektuaren Dexterity reindexa eta erlazio-katalogoa aktibatzen ditu.
- Baimena: `Modify portal content` duen erabiltzaile autentikatua; blokeatutako elementuek 403 itzultzen dute `Lock-Token` egokirik gabe.
- CSRF: `PATCH`-ek plone.protect-en CSRF transform automatikoa saihesten du `plone.transformchain`-ek ez baititu GET/POST ez diren metodook prozesatzen; upstream PATCH testek ez dute `X-CSRF-TOKEN` bidaltzen eta `X-Requested-With` ez da erabiltzen. Hala ere, `X-CSRF-TOKEN` bidaltzea kaltegabea/koherentea da.
- Ez dago REST HTML-fragment endpoint estandarrik: PATCH-ek 204 edo JSON (`Prefer: return=representation`) itzultzen du; row browser view-ek fragmentu soilak itzul ditzakete, baina `DynamicPageRowFeatured`-ek ez du fragment view independenterik (`view` redirect da). Gomendioa: orria birkargatu edo fragment endpoint pertsonalizatu bat.
- Findings: `origin/research/plone-restapi-patch` → `.scratch/inline-editing/research/plone-restapi-patch.md` (commit `5821160`).
