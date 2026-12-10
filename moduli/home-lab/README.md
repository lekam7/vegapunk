# Modulo Lab: pagina d'esempio della casa

`index.html` è una **pagina d'esempio**: un appartamento inventato (Soggiorno, Cucina, Bagno, Camera, Studio, Ingresso)
con temperature e apparecchi finti. Serve per vedere com'è fatto il "Lab" di Calcifer e per partire con la tua casa.

**Facoltativo.** Non contiene nessun dato vero e non si collega a nessun dispositivo.

## Provarla
Apri `index.html` nel browser con un doppio clic. Il cursore "Ora" in basso fa scorrere una giornata finta:
le stanze cambiano colore con la temperatura (blu freddo, verde, arancio, rosso caldo).

## Usarla con i tuoi dati
1. Un tuo programma (il "raccoglitore", non incluso) scrive ogni pochi minuti un `dati.json` nella stessa cartella,
   nel formato descritto nel README di `../server-casa/` (lo stesso che legge la sentinella).
   Il campo `stanza` di ogni apparecchio deve essere l'`id` o il nome di una stanza della pianta.
2. Nel codice della pagina cambia l'elenco `STANZE`: nome, posizione e dimensione dei rettangoli e il sensore di ciascuna.
   Sono coordinate del disegno, non misure.
3. Servi la cartella con un piccolo server web, per esempio `python -m http.server 8765`, e apri `http://localhost:8765/`.
   La pagina trova `dati.json` e mostra quelli al posto dei dati finti.

## Sicurezza
- Pubblica la pagina **solo nella rete di casa** (o nella tua rete Tailscale), mai su internet: mostra quando sei in casa
  e cosa è acceso.
- Il tuo `dati.json` e la tua pianta restano fuori da GitHub: `dati.json` e le pagine `casa-3d*.html` sono già nel file `.gitignore` principale.
  Se metti la tua pianta vera in `index.html`, non pubblicarla.
- La pagina non carica nulla da internet.
