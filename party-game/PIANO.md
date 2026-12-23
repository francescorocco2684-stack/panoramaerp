# Panic Party: piano di costruzione

Gioco da tavolo a turni con minigiochi, ispirato a Pummel Party. Un PC fa da server e mostra
il tabellone in Chrome (trasmesso alla TV via Chromecast); ognuno gioca dal browser del telefono,
senza installare nulla. Tutto gira in rete locale. Interfaccia in italiano. Da 2 a 10 giocatori.

Le voci marcate **[default]** sono scelte di progetto non ancora confermate: vanno in
`config.py` (se numeriche) così da poterle cambiare facilmente.

**Nome ufficiale: Panic Party.** Va mostrato in lobby, titoli delle pagine, schermata finale, README e script di avvio.
Sta in un solo punto (`GAME_NAME` in `config.py`). La cartella resta `party-game/`; i testi restano in italiano.

## 1. Vincoli tecnici

- Python 3.11+, FastAPI + uvicorn, WebSocket, `segno` per il QR. Dipendenze minime in `requirements.txt`.
- Frontend HTML/CSS/JS puro con moduli ES e Canvas 2D: nessuna build, nessun CDN (deve andare senza internet).
- Grafica 2D cartoon colorata, tabellone visto leggermente dall'alto. Niente 3D. Personaggi: animaletti + colore.
- Il server è l'unica autorità: dadi, HP, monete, punteggi e timer si decidono lì. Il client manda solo input;
  ogni messaggio va validato (fase, turno, tipo, limiti di frequenza). I nomi vanno troncati e mai inseriti come HTML.
- Avvio con un comando: `python run.py`, più `avvia.bat` (Windows) e `avvia.sh`. Ascolta su 0.0.0.0, trova l'IP LAN
  (con `--ip` per forzarlo) e apre la pagina TV. README con istruzioni per Windows, firewall e Chromecast.

### Due trappole da rispettare

1. **Ritardo del Chromecast**: la TV può essere in ritardo di circa un secondo. Nessun minigioco deve richiedere di
   reagire a qualcosa visibile solo in TV. I segnali a tempo (Riflessi, scudo del drago) e la pallina appaiono anche
   sul telefono; i tempi di reazione si misurano sul telefono e il server li controlla per plausibilità.
2. **Sensori e HTTPS**: giroscopio e accelerometro nei browser mobili richiedono HTTPS (su iPhone anche un permesso
   dato con un tocco). Prevedere `--https` con certificato autofirmato generato in locale (non committarlo), e SEMPRE
   un'alternativa a tocco quando il sensore manca o è negato: joystick per la pallina, sfregamento rapido per lo
   scuotimento. Il gioco deve essere completo anche in HTTP semplice. Vibrazione e wake lock solo se disponibili.

## 2. Flusso

`LOBBY -> TURNI (uno per giocatore) -> PRE-LOBBY MINIGIOCO -> MINIGIOCO -> CLASSIFICA E PREMI -> TURNI ... -> FINE`

- **Lobby**: la TV mostra QR, indirizzo e giocatori. Dal telefono: nome, animaletto, colore (unici).
  L'host (il PC, o il primo entrato dal telefono) sceglie la modalità e avvia:
  - a turni: 10, 15 o 20 round; vince chi ha più trofei, spareggio con le monete;
  - a trofei: vince chi arriva per primo al numero scelto (es. 3).
- **Impostazioni partita**: prima di iniziare, l'host configura tutto da una schermata unica (dal PC o dal suo
  telefono); la TV mostra un riepilogo a tutti. Valori predefiniti già pronti, così si può avviare subito.
  - modalità e durata (round o trofei);
  - minigiochi: elenco dei 13 con un interruttore ciascuno, più un interruttore rapido **"Escludi giochi di movimento"**
    che toglie quelli in cui si inclina o si scuote il telefono (Pallina inclinabile, Scuoti la bottiglia). Ogni
    minigioco dichiara nei metadati se usa il movimento. Deve restarne attivo almeno uno adatto al numero di giocatori;
  - regole **[default]**: HP e monete iniziali, costo del forziere, tempo massimo per turno, oggetti attivi, suoni.
  Il server valida ogni valore; a partita avviata le impostazioni sono bloccate. Si ricordano per la partita dopo.
- **Turno**: due pulsanti grandi, "Usa oggetto" (massimo uno, prima del dado **[default]**) e "Lancia il dado".
  Agli incroci si sceglie la strada con le frecce. Timeout con azione automatica se il giocatore non risponde.
- **Pre-lobby del minigioco**: la TV mostra titolo, regole e un'animazione d'esempio; il telefono un riassunto e il
  pulsante "Pronto". Si vede chi è pronto; quando lo sono tutti i connessi, conto alla rovescia di 3 secondi.
- **Riconnessione**: token in localStorage; chi ricarica o perde il Wi-Fi rientra con lo stato intatto.
  Un disconnesso non blocca mai la partita. L'host può saltare o rimuovere un giocatore.

## 3. Schermi

- **TV**: tabellone, pedine animate, forziere, trappole; pannello laterale con HP, monete e trofei di tutti; di chi è il
  turno; messaggi sugli eventi. Testi leggibili da lontano. Non mostra mai gli inventari.
- **Telefono, fuori turno**: i propri HP, monete, trofei e inventario (segreto). Verticale, pulsanti grandi, niente
  zoom o scroll accidentali.
- **Bersaglio di un oggetto**: accanto a ogni nome si vedono HP e monete.
- **Oggetti**: toccandone uno compare la descrizione prima della conferma.
- **Minigiochi**: il telefono diventa il controller specifico.

## 4. Regole e bilanciamento

- Partenza: 30 HP (massimo 30), 10 monete, 0 trofei. Inventario massimo 3 oggetti; se è pieno si sceglie cosa scartare.
- A 0 HP: ritorno alla partenza, HP pieni, metà delle monete perse (arrotondando a favore del giocatore).
- **Trofeo**: il forziere sta su una casella. Chi lo raggiunge, anche solo passandoci **[default]**, con almeno 20 monete
  le paga, lo apre e prende il trofeo. Ne compare subito un altro in una casella casuale, non vicina alla precedente.
  Senza monete sufficienti non succede nulla. I trofei non si comprano altrove. **Non esiste alcun negozio.**
- **Tabellone**: si parte da 50 caselle, da allargare dopo le prove. La mappa sta in un file dati separato dal motore,
  così ingrandirla o aggiungerne altre non richiede modifiche al codice; la vista TV si adatta alla dimensione.
  Grafo orientato con bivi e scorciatoie, sempre percorribile; più caselle danno sulle scorciatoie. Dado da 1 a 6.
- **Caselle [default]**, a tabellone da 50:

| Casella | Quante | Effetto |
|---|---|---|
| Vuota | 25 | Nulla (è la maggioranza) |
| Monete | 10 | +3 monete |
| Danno | 5 | -5 HP |
| Oggetto | 4 | Un oggetto casuale, di solito comune |
| Cura | 2 | +10 HP, fino al massimo |
| Evento | 2 | Evento casuale buono o cattivo (es. pioggia di monete, fulmine) |
| Duello | 2 | Sfida veloce uno contro uno con un giocatore scelto; chi vince ruba 5 monete |

- Gli HP si mostrano sempre come numero attuale/massimo (es. 25/30), non con cuori o barre.

### Premi dei minigiochi

| Giocatori | Premiati |
|---|---|
| 2-4 | solo il 1° |
| 5-7 | primi 3 |
| 8-10 | primi 5 |

Ogni premiato riceve **un oggetto e monete**: 10, 7, 5, 3, 2 dal 1° al 5° **[default]**. Definire e testare i pari merito.
Pesca pesata sulla posizione: ai primi soprattutto Razzo, Dado doppio, Dado truccato, Bomba, Ghiaccio (avanzare o
colpire un avversario preciso); agli ultimi premiati più spesso Tornado e carte da rimonta. Il Tornado non va al 1°.
Scambio e Teletrasporto sono rari.

### Oggetti (15)

| Oggetto | Effetto |
|---|---|
| Trappola | Si piazza su una casella; scatta solo se ci si ferma: 10 HP persi, poi sparisce |
| Ghiaccio | Un avversario salta il prossimo turno |
| Calamita | Ruba 5 monete a un avversario |
| Razzo | Chi lo usa avanza di 5 caselle in più dopo il lancio |
| Scambio | Scambia la posizione con un giocatore scelto |
| Teletrasporto del forziere | Sposta il forziere in un punto casuale |
| Dado doppio | Due dadi sommati |
| Scudo | Annulla il prossimo oggetto usato contro di te |
| Pozione | +15 HP |
| Bomba | 15 HP a un avversario, 5 a chi gli è vicino |
| Fantasma | Per un turno intoccabile, attraversa le trappole senza danni |
| Ladro di oggetti | Ruba un oggetto a caso a un avversario |
| Tornado | Rimescola tutte le posizioni |
| Dado truccato | Si sceglie il risultato da 1 a 6 |
| Maledizione | Per due turni il bersaglio si muove all'indietro |

Definire e testare le interazioni: scudo/fantasma contro ogni oggetto ostile e contro il Tornado, maledizione con
razzo e bivi, ladro con inventario pieno, morte durante il turno altrui.

## 5. Minigiochi (13)

Ognuno è un modulo con la stessa interfaccia (metadati e regole, avvio, input, tick, stato TV, stato telefono,
classifica finale, timeout), registrato in un elenco: aggiungerne uno non deve toccare il motore. Estrazione casuale
senza ripetizioni finché non sono usciti tutti; ognuno dichiara il minimo di giocatori. Durata 20-90 secondi (di più
solo Disegna e Bugiardo). Tutti danno una classifica individuale; nei giochi a squadre si spareggia sul contributo.

1. **Gara di tap**: tocchi veloci, il personaggio corre in TV. Limite anti-autoclick.
2. **Riflessi**: premi quando il telefono diventa verde; chi anticipa è eliminato.
3. **Pallina inclinabile**: ognuno ha sul proprio telefono la sua copia dello stesso identico labirinto e la sua
   pallina, senza interferenze fra giocatori; vince chi arriva prima all'uscita. Inclinazione o joystick a tocco.
   La TV mostra i progressi di tutti. Il labirinto cambia a ogni partita del minigioco.
4. **Quiz lampo**: risposta multipla, conta correttezza e velocità. Almeno 100 domande in italiano, verificate.
5. **Porte trappola**: scelta segreta di una porta, alcune nascondono trappole, vince l'ultimo rimasto.
6. **Patata bollente**: chi ha la bomba tocca 3 bersagli che compaiono in punti casuali (niente calcoli), poi tocca il nome a cui
   passarla. Chi la tiene all'esplosione è eliminato; si continua fino a un vincitore.
   - Timer segreto e casuale, **mai sotto i 10 secondi**, a ogni nuova bomba (non solo la prima): così chi la riceve
     per primo ha il tempo di passarla. Massimo 20 secondi **[default]**.
   - Il timer parte quando la bomba è visibile sul telefono di chi la riceve. La prova deve richiedere circa 2-4 secondi.
   - Il primo a riceverla è estratto a caso a ogni nuova bomba.
7. **Disegna e indovina**: **disegnano tutti, una volta a testa**, in ordine casuale. Chi disegna sceglie fra 3 parole
   proposte; il tratto appare in TV in diretta; gli altri scrivono la risposta, con tolleranza su accenti e piccoli
   errori. Minimo 3 giocatori. Vince chi ha più punti alla fine di tutti i disegni.
   - Punti **[default]**: chi indovina ne prende da 100 a 50 in base alla velocità; chi disegna fino a 100, in
     proporzione a quanti hanno indovinato (tutti = 100, metà = 50, nessuno = 0).
   - Tempo per disegno **[default]**: 45 secondi fino a 5 giocatori, 35 da 6 a 7, 25 da 8 a 10; si passa subito al
     prossimo se hanno indovinato tutti. Scelta della parola: massimo 8 secondi, poi automatica.
   - Chi è disconnesso al suo turno di disegno viene saltato, senza bloccare gli altri.
8. **Memoria**: sequenza di colori sempre più lunga; chi sbaglia è fuori.
9. **Tiro alla fune**: due squadre tappano; con numeri dispari si normalizza sulla media della squadra.
10. **Scuoti la bottiglia**: scuoti (o sfrega) fino a farla esplodere.
11. **Contrattacco del drago**: si tappa tutti insieme per colpirlo; quando alza lo scudo (segnale anche sul telefono,
    con breve tolleranza) bisogna fermarsi o si perdono HP del minigioco. Classifica per danno.
12. **Stima giusta**: domande con un numero vero come risposta (altezze, distanze, quantità); vince la precisione media
    migliore. Sostituisce Prezzo giusto, perché i prezzi di riferimento non sono uguali per tutti. Almeno 40 domande.
13. **Bugiardo**: ognuno scrive una risposta falsa a una domanda strana, poi si vota quella vera. Minimo 3 giocatori.
    Almeno 40 domande con risposta verificata.

**Per dopo, da non costruire ora**: tiro al bersaglio, conta veloce, arena col joystick, chi mente?, equilibrio,
stop a 10 secondi, asta segreta, dito premuto, dadi a squadre.

## 6. Tappe

Commit e push alla fine di ogni tappa, con i test verdi.

1. Server, WebSocket, lobby con QR, riconnessione, avvio.
2. Motore puro (senza rete, casualità iniettabile): tabellone, turni, forziere, HP, oggetti, premi, fine partita. Test.
3. Schermate TV e telefono per la partita completa, con un minigioco (Gara di tap) dall'inizio alla fine.
4. Minigiochi 2, 4, 5, 6, 8, 9.
5. Minigiochi 3, 7, 10, 11, 12, 13, con HTTPS e alternative a tocco.
6. Rifinitura grafica, suoni semplici sintetizzati, README.

## 7. Criteri di accettazione

- `pytest` verde: motore, ogni oggetto e le interazioni, premi da 2 a 10 giocatori, classifica di ogni minigioco.
- Uno script con 10 bot WebSocket gioca partite intere in entrambe le modalità, toccando tutti i 13 minigiochi,
  senza eccezioni né blocchi, anche con disconnessioni e rientri a metà turno e a metà minigioco.
- Verifica con Playwright: una TV 1920x1080 e almeno 3 telefoni emulati fino a fine partita, senza errori in console;
  ogni schermata controllata a vista con screenshot (gli screenshot non si committano).
- Nessuna richiesta di rete esterna a runtime.
