Type: research
Status: open
Blocked by:

## Question

Zein da plone.restapi `PATCH` bidez `DynamicPageRow` / `DynamicPageRowFeatured` eremuak (`title`, `description`, `text`, `link_text`, `link_url`, `related_image`, `image_position`) eguneratzeko portaera zehatza?

Aztertu:

- Zein eremu onartzen diren eta nola baliozkotzen diren (batez ere `related_image` RelationList/RelationChoice eta rich text).
- `IObjectModifiedEvent` / action events abiarazten diren, eta horrek bizi dauden reindexazio (`index_contents_in_parents`) eta cache purge subscriberrak aktibatzen dituen.
- CSRF/autentikazio/baimen baldintzak (`X-CSRF-TOKEN`, `Modify portal content`, `X-Requested-With`).
- Badagoen modu estandarrik row/featured berrizendatutako HTML zati bat lortzeko gorde ostean (ala orria birkargatu behar den).
- Iturri nagusiak: plone.restapi dokumentazioa, `.venv`-eko plone.restapi kodea, repo honetako subscribers/cache kodea.
