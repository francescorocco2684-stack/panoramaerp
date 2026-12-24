# Idee da realizzare

## Una casella speciale per ogni ambientazione
Ogni tabellone ha qualcosa di strano e tutto suo: poche caselle, in numero proporzionato alla mappa per tenere il gioco
bilanciato. Le voci **[proposta]** sono suggerimenti ancora da confermare.

### Giardino: la pianta
- Chi si ferma sulla casella può **scegliere** un oggetto, non troppo forte.
- [proposta] 2 caselle su 50. La pianta offre 3 oggetti a caso fra Pozione, Trappola, Calamita, Dado doppio e Scudo;
  se ne prende uno. Con l'inventario pieno si sceglie cosa scartare.

### Deserto: il cannone
- Una o due caselle, o comunque in proporzione alla mappa. Chi ci si ferma spara a un altro giocatore, che subisce
  qualche danno e perde qualche moneta.
- [proposta] 1 casella ogni 25-30. Colpo da 8 HP e 3 monete perse (non vanno a chi spara). Scudo e Fantasma proteggono
  come per gli altri attacchi.

### Pixel
- Da definire: l'idea di Francesco è rimasta a metà ("per diventare...").

## Musiche (pronte in `web/audio/`)
- `lobby.ogg`: schermata iniziale. `giardino.ogg`, `deserto.ogg`, `pixel.ogg`: una per tabellone.
- Composte apposta per il gioco. Inizio e fine combaciano: vanno ripetute con Web Audio (`AudioBufferSourceNode` con
  `loop = true`), senza dissolvenze; l'elemento `<audio loop>` può lasciare una piccola pausa.
- Da rispettare: l'impostazione dei suoni e il clic iniziale richiesto dal browser per far partire l'audio.
