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

### Pixel: il glitch
- Chi si ferma sulla casella viene teletrasportato in un punto casuale del tabellone. Lo schermo sfarfalla.
- [proposta] 2 caselle su 50. Mai sulla casella del forziere, né su un altro glitch; la casella di arrivo non attiva
  il suo effetto, così non si creano catene.

## Duelli
- Prima di iniziare, i due sfidanti vedono le regole e premono **"Pronto"**, come nei minigiochi normali: si parte
  quando lo sono entrambi. (Sostituisce l'idea di un semplice timer.)
- Minigiochi **diversi**, pensati apposta per due giocatori, estratti a caso. Il primo da fare è il **Pong**.
- [proposta] Altri candidati: Riflessi (quello attuale), sasso carta forbici al meglio di 3, tiro alla fune 1 contro 1,
  Memoria a turni.
- [proposta] Pronto automatico dopo 20-30 secondi e pareggio se uno si disconnette, per non bloccare gli altri.
- Attenzione al Pong: la TV via Chromecast può essere in ritardo di circa un secondo, quindi campo, pallina e racchette
  devono vedersi anche sui due telefoni. In TV lo guardano gli altri.

## Schermata Game Over
- Quando un giocatore viene ucciso (0 HP), compare **sulla TV e sul suo telefono**. Gli altri telefoni non cambiano.
- È **diversa per ogni ambientazione**.
- [proposta] Giardino: l'animaletto finisce fra fiori e foglie. Deserto: sepolto da una tempesta di sabbia.
  Pixel: "GAME OVER" da sala giochi con "INSERT COIN".
- [proposta] Circa 3 secondi, con le monete perse e il ritorno alla partenza; poi il gioco riprende da solo.

## Musiche (pronte in `web/audio/`)
- `lobby.ogg`: schermata iniziale. `giardino.ogg`, `deserto.ogg`, `pixel.ogg`: una per tabellone.
- Composte apposta per il gioco. Inizio e fine combaciano: vanno ripetute con Web Audio (`AudioBufferSourceNode` con
  `loop = true`), senza dissolvenze; l'elemento `<audio loop>` può lasciare una piccola pausa.
- Da rispettare: l'impostazione dei suoni e il clic iniziale richiesto dal browser per far partire l'audio.
