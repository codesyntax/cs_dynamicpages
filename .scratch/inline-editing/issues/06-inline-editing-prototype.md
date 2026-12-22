Type: prototype
Status: claimed
Blocked by: 02, 03

## Question

Egin in-place edizioaren prototipo arrunt bat (HITL) erabiltzaileak UXa balioetsi ahal izateko: nola editatu behar dira tokian bertan `title`/`description`, rich text, linka eta irudia; nolako kudeaketa du edizio-moduan sartzeak, Save/Cancel barrak, preview-mode-ak eta orezka/errore-egoerek.

Prototipoa git branch honetan bertan edo `.scratch/inline-editing/prototype/` azpian utzi; emaitza eta erabiltzailearen erreakzioa ticket honetan erregistratu.

## Prototype

- Fitxategia: [`prototype/inline-editing-prototype.html`](../prototype/inline-editing-prototype.html) (nabigatzailean zuzenean ireki; ez dago build/persistentziarik).
- Hiru bariantza `?variant=A|B|C` bidez (edo beheko gezi-pultsadorearekin):
  - **A — Zuzenean tokian**: elementu bakoitza tokian editatu, Save/Cancel barra elementuaren gainean.
  - **B — Alboko inspektorea**: elementua klikatu, eskuineko inspektorean eremuak editatu aurrebista biziz.
  - **C — Eremu-karta flotagarria**: eremu bakoitzeko arkatz-chip-a, popover kartela eremuan ainguratuta, eremu bakoitzeko gorde.
- Goiko "Aurrebista modua" etengailuak edizio-ukitu guztiak ezkutatzen ditu; behe-ezkerreko "Prototype state" panelak egoera eta "Simulatu zerbitzari-errorea" aukera erakusten ditu.
