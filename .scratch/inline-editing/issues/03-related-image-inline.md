Type: research
Status: resolved
Blocked by:

## Question

Nola berrerabil daiteke lehendik dagoen ContentBrowser/RelatedItems pattern-a `related_image` RelationList eremua in-place editatzeko?

Aztertu:

- Plone 6.1 Classic UI-n widget/patternak JS-tik nola instantziatzen diren (`data-pat-contentbrowser` / relateditems, mockup patternak).
- Nola lortu aukeratutako Image objektuaren UID/erlazio-balioa eta nola bidali `related_image` eremua PATCH bidez (edo RelationList balioak nola deserializatzen diren).
- Aukeratu/igo gaitasunak, `max_length=1` murrizketa, eta repo honetako `RelatedImageFieldWidget`/`adapters/patterns.py` nola lotzen den.
- Iturri nagusiak: Plone 6 dokumentazioa, `.venv`-eko plone.app.z3cform/plone.app.contentbrowser/mockup kodea, repo kodea.

## Answer

- Plone 6.1 Classic UI-n `ContentBrowserWidget`/`pat-contentbrowser` erabiltzen dira: widget-ak `<input class="pat-contentbrowser" data-pat-contentbrowser="{...}" value="...">` ezkutua errendatzen du; pattern-ak Svelte UI-a muntatzen du, eta `SelectedItems.svelte`-k aukeratutako UIDak (`;`-z bereizita) input-era idazten ditu eta `change` gertaera bubbling bidez jaurtitzen du.
- JS-tik instantziatzeko: inputa/aukerak zerbitzari-aldean errendatu (gomendatua, lehendik dagoen widget/adapter bidea erabiliz), edo `<template>` batean markup-a sortu eta `registry.scan(container)` / `new window.__patternslib_registry.contentbrowser(input)` bidez hasieratu pattern bundle-a kargatu ondoren.
- `max_length=1` eremuaren balioa: `input.value` aukeratutako Image UIDa da (edo `""` garbitzean). Row-a PATCH egin `{"related_image": ["<uid>"]}` edo `{"related_image": []}`-rekin, JSON header eta JWT Bearer erabiliz; `CollectionFieldDeserializer` + `RelationChoiceFieldDeserializer`-ek UID/path/URL/intid ebazten dute eta baliozkotzen; PATCH-ek `ObjectModifiedEvent` abiarazten du.
- `max_length=1` hutsune kritikoa: `ContentBrowserWidget`-ek `maximumSelectionSize=1` `IChoice`-erako bakarrik ezartzen du, ez `RelationList`-erako; repo adapterrak ez du ezartzen, beraz UIak multi-selekzioa onartzen du eta zerbitzariak `TooLong`-ekin baztertzen du. Gomendioa: `maximumSelectionSize: 1` gehitu `RelatedImageContentbrowserPatternOptions.get()`-ean.
- Upload/aukeraketa: `upload` gaituta dago browse moduan, `@@fileUpload` erabiltzen du (`AddPortalContent` eta karpetako baimendutako motak behar ditu), `uploadAddImmediately=true` da lehenetsita eta UID bat itzultzen du. Repo adapterrak ez du MIME motarik mugatzen; gomendioa: `uploadAcceptedMimetypes: "image/*"` irudiak soilik nahi badira. `selectableTypes` UI/bilaketa-aldekoa da; zerbitzari-aldeko PATCH-ek ez du Image mota inposatzen.
- Hiztegi-xehetasuna: `.venv`-eko `plone.app.z3cform 4.7.9`-n `form.widget(..., vocabulary=...)` balio esplizitua `plone.app.vocabularies.Catalog`-ek ordezkatzen omen du `ContentBrowserWidget.update()`-n; prototipoan egiaztatzea komeni da.
- Plone <6.1 bertsioetarako `RelatedItemsWidget`/`pat-relateditems` erabiltzen da (Select2-oinarritukoa, gertaera desberdinak), baina gordetako balioaren kontratua `;`-z bereizitako UIDak izaten jarraitzen du.
- Findings: `origin/research/related-image-inline` → `.scratch/inline-editing/research/related-image-inline.md` (commit `3a2d585`).
