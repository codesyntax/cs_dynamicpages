Type: research
Status: resolved
Blocked by:

## Question

Nola integra daiteke TinyMCE edizio in-place `text` rich text eremuetarako Plone 6 Classic UI-n?

Aztertu:

- Nola hasieratzen da TinyMCE/pat-tinymce Plone 6.1 Classic UI-n, eta onartzen duen inline (`contenteditable`) modua ala ez.
- Nola irakurri eta serialize eduki HTML segurua, eta nola berrerabili `plone.richtext`/`text/output` garbiketa-XSS inplikazioak.
- Nolako karga/errendimendu/pertsonalizazio muga daude (editor konfigurazioa, tresna-barra, hiztegiak/i18n).
- Iturri nagusiak: Plone 6 dokumentazioa, `.venv`-eko Products.CMFPlone/plone.app.z3cform/plone.classicui TinyMCE kodea, repo honetako txantiloiak.

## Answer

- Plone 6.1 Classic UI-n TinyMCE 7 + `pat-tinymce` erabiltzen dira; `plone.richtext`-eko `text` eremua `<textarea class="pat-tinymce" data-pat-tinymce="...">` gisa errendatzen da, eta konfigurazioa widget bakoitzeko `PatternSettingsAdapter.tinymce()`/`TinyMCESettingsGenerator`-ek sortzen du. TinyMCE chunk handiak (~2.4 MB + pluginak) lazily kargatzen dira.
- Inline (`contenteditable`) modua onartua dago `plone.inline` (`ITinyMCELayoutSchema`, default `false`) bidez: `pat-tinymce`-k editatze-`div` kide bat sortzen du, textarea ezkutatu, `inline: true` eta `toolbar_mode: "scrolling"` ezartzen ditu, eta `change`/`destroy`-ean sinkronizatzen du. Kontu: `plone.inline` gune-mailakoa da (per-instance gainidatzi behar da), eta `destroy()`-ek editatutako edukia textarea-ra idazten du, beraz Save/Cancel esplizitua kudeatu behar da.
- HTML segurua: `RichTextValue.output`/`output_relative_to(context)`-ek filterrak eta `safe_html` (`text/html` → `text/x-html-safe`) aplikatzen ditu; txantiloiek `text/output` `structure` gisa errendatzen dute. REST GET-ek eraldatutako `output_relative_to(context)` itzultzen du, baina deserializazioak HTML gordina gordetzen du eta garbiketa render/output unean egiten da. Beraz, errendatutako `text/output` editatzeak eta itzultzeak informazioa gal/araz dezake: hobe da HTML gordina (`raw`) editatu eta `raw` itzultzea PATCH bidez. Inline modua zuzeneko DOM-ean exekutatzen da (iframe gabe); ez onartu inoiz HTML gordin fidagaitzik, eta mantendu zerbitzari-aldeko `disable_filtering = False`.
- Konfigurazioa/i18n/errendimendua: TinyMCE ezarpenak `ITinyMCESchema`/`@@tinymce-controlpanel`-etik datoz; `plonelink`/`ploneimage` ContentBrowser/upload-arekin integratzen dira; hizkuntza `html[lang]`-tik kargatzen da (`eu` badago); gomendioa: lazily hasieratu eta `pat-tinymce` konfigurazioa berrerabili `tinymce.init()` gordinaren ordez.
- Findings: `origin/research/tinymce-inline-editing` → `.scratch/inline-editing/research/tinymce-inline-editing.md` (commit `38407c2`).
