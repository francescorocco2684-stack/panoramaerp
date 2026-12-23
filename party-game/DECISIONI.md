# Decisioni prese durante la costruzione

Scelte fatte dove `PIANO.md` non diceva nulla, o dove due indicazioni si scontravano.

## Turni e oggetti
- La trappola scatta solo se ci si ferma sopra (deciso da Francesco; `TRAP_ON_PASS` in `config.py`).
- Lo scudo ferma la trappola, ogni oggetto ostile (schizzo della bomba compreso) e il Tornado.
  Non protegge chi lancia la bomba dal proprio schizzo.
- Il fantasma non è bersagliabile e ignora schizzi, Tornado e trappole fino al suo turno successivo.
- La maledizione si consuma solo nei turni in cui ci si muove davvero all'indietro.
- Il ladro non può far superare il limite di 3 oggetti; con l'inventario pieno si sceglie cosa scartare.
- HP iniziali uguali agli HP massimi.

## Duello (casella)
- Un solo segnale stile Riflessi; non fa parte dei minigiochi estratti. Il Fantasma non si può sfidare.

## Premi
- Pari merito con classifica "olimpica" (1, 1, 3): chi è a pari posto riceve lo stesso premio.
- Chi non gioca affatto non prende premi; in Riflessi nemmeno chi anticipa.
- "Il Tornado non va al 1°": con 2-4 giocatori c'è un solo premiato, quindi il Tornado si ottiene solo
  dalle caselle Oggetto.

## Partita e connessioni
- Le impostazioni restano in memoria finché il server è acceso.
- Non si entra a partita iniziata.
- I comandi "salta" e "rimuovi" dalla TV valgono solo dal PC stesso (indirizzo locale), così nessuno in rete
  può fingersi la TV.
- In pre-lobby, dopo 90 secondi si parte anche se qualcuno non ha premuto "Pronto".

## Minigiochi
- Patata bollente: con la miccia di 10-20 secondi e una bomba per ogni eliminazione, con molti giocatori si
  superano i 90 secondi. Vale l'indicazione più recente; c'è comunque un limite di 240 secondi.
- Disegna e indovina: dura quanto i turni di disegno (fino a circa 6 minuti con 10 giocatori).
  Con risposta "quasi giusta" l'avviso va solo a chi l'ha scritta, non in TV.
- Pallina: i bit delle pareti, il labirinto e la fisica sono calcolati dal server; il telefono manda solo
  l'inclinazione. Il joystick, mentre lo si tocca, prevale sul sensore.
- Scuoti la bottiglia: c'è un tetto alla velocità di riempimento, per non premiare chi manda messaggi finti.
- Stima giusta: precisione = numero più piccolo diviso il più grande, così metà e doppio valgono uguale;
  chi non risponde prende 0. Le risposte sono misure controllate su fonti pubblicate, o ricavabili con un calcolo.
- Bugiardo: 2 domande; bugie identiche vengono unite; non si può scrivere la risposta vera né votare la propria.
- Le domande del quiz (109), le parole e le curiosità sono scritte a mano: conviene rileggerle.

## Tabellone
- La mappa "Il giardino" ha un anello esterno di 34 caselle e tre scorciatoie interne con più danni.
