Type: research
Status: open
Blocked by:

## Question

Nola berrerabil daiteke lehendik dagoen ContentBrowser/RelatedItems pattern-a `related_image` RelationList eremua in-place editatzeko?

Aztertu:

- Plone 6.1 Classic UI-n widget/patternak JS-tik nola instantziatzen diren (`data-pat-contentbrowser` / relateditems, mockup patternak).
- Nola lortu aukeratutako Image objektuaren UID/erlazio-balioa eta nola bidali `related_image` eremua PATCH bidez (edo RelationList balioak nola deserializatzen diren).
- Aukeratu/igo gaitasunak, `max_length=1` murrizketa, eta repo honetako `RelatedImageFieldWidget`/`adapters/patterns.py` nola lotzen den.
- Iturri nagusiak: Plone 6 dokumentazioa, `.venv`-eko plone.app.z3cform/plone.app.contentbrowser/mockup kodea, repo kodea.
