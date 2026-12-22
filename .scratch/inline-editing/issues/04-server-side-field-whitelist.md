Type: research
Status: open
Blocked by:

## Question

Nola murriztu daitezke in-place editatzen diren eremuak zerbitzari-aldean `row_type_fields` registryaren arabera?

Aztertu:

- Gaur egun `edit_dynamicpagerow.js`-k bezeroan baino ez ditu eremuak ezkutatzen; zer mekanismo daude zerbitzari-aldean eremu-onartuak inposatzeko (plone.restapi deserializer/validate hooks, custom REST endpoint, `@registry` sarbidea).
- `origin/feature/improve-block-editing` branchako `browser/forms.py` zerbitzari-aldeko filtroa ere aztertu, eta zer ere erabil daitekeen.
- Zer segurtasun-inplikazio daude (erabiltzaileak baimenduta ez dauden eremuak bidaltzea, baimen-maila, CSRF).
- Iturri nagusiak: repo kodea, `.venv`-eko plone.restapi kodea, dagokion urrutiko brancha.
