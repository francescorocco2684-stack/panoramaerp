# Party Panic

Gioco da tavolo a turni con 13 minigiochi, da 2 a 10 persone. Un PC fa da server e mostra il
tabellone (sulla TV tramite Chromecast); ognuno gioca dal browser del proprio telefono, senza
installare nulla. Funziona in rete locale, anche senza internet.

## Cosa serve

- un PC con **Python 3.11 o più recente** e Google Chrome;
- PC e telefoni collegati alla **stessa rete Wi-Fi**;
- per la TV: un Chromecast (o una TV con Google Cast), oppure un cavo HDMI.

## Avvio su Windows

1. Installa Python da [python.org](https://www.python.org/downloads/) spuntando **"Add python.exe to PATH"**.
2. Fai doppio clic su `avvia.bat`. La prima volta crea l'ambiente e scarica le librerie (serve internet solo qui).
3. Si apre la pagina TV. Lascia aperta la finestra nera: è il server (Ctrl+C per chiudere).

Su Linux o macOS: `./avvia.sh`. A mano: `pip install -r requirements.txt` e poi `python run.py`.

| Opzione | A cosa serve |
|---|---|
| `--https` | HTTPS con certificato locale: serve per inclinazione e scuotimento |
| `--ip 192.168.1.20` | Forza l'indirizzo, se quello mostrato è sbagliato (VPN, più schede di rete) |
| `--port 8080` | Cambia porta (predefinita 8000) |
| `--no-browser` | Non apre la pagina TV |

Con `avvia.bat` le opzioni si passano dal Prompt dei comandi: `avvia.bat --https`.

## Firewall di Windows

Al primo avvio Windows chiede se Python può comunicare in rete: spunta **Reti private** e consenti.
Se i telefoni non riescono ad aprire la pagina:

- controlla che la Wi-Fi di casa sia segnata come **rete privata** (Impostazioni → Rete e Internet → Wi-Fi → proprietà);
- in *Sicurezza di Windows → Firewall → Consenti app attraverso il firewall* abilita `python.exe` sulle reti private;
- oppure, da PowerShell come amministratore:
  `New-NetFirewallRule -DisplayName "Party Panic" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow -Profile Private`;
- evita la rete "ospiti" del router: di solito isola i dispositivi fra loro.

## Mandare il tabellone sulla TV

1. Apri la pagina TV in Chrome sul PC (`http://127.0.0.1:8000/tv`).
2. Menu ⋮ → **Trasmetti, salva e condividi → Trasmetti…** (oppure *Trasmetti…*), scegli il Chromecast e la sorgente **scheda**.
3. Metti la pagina a schermo intero (F11) e premi il pulsante dell'audio per attivare i suoni.

La TV può essere in ritardo di circa un secondo: per questo i segnali a tempo compaiono anche sui telefoni.

## Giocare

Sui telefoni si inquadra il QR (o si scrive l'indirizzo mostrato), si scelgono nome, animaletto e colore.
L'host (il PC, o il primo telefono entrato) apre le impostazioni e avvia: durata, minigiochi attivi,
giochi di movimento, HP e monete iniziali, costo del forziere, tempo per turno, oggetti, suoni.

Dalla pagina TV **sul PC** l'host può anche saltare o rimuovere un giocatore. Chi perde la connessione o
ricarica la pagina rientra da solo con lo stesso personaggio. Chi arriva a partita iniziata aspetta la successiva.

## Sensori del telefono (HTTPS)

I browser danno accesso a giroscopio e accelerometro solo in HTTPS. Senza, si gioca comunque:
joystick a schermo per la pallina, sfregamento veloce per la bottiglia.

1. Avvia con `--https` (`avvia.bat --https`).
2. Al primo accesso il telefono avvisa che il certificato non è riconosciuto (è generato sul tuo PC):
   *Avanzate → Procedi* (Chrome) o *Mostra dettagli → visita il sito* (Safari).
3. Su iPhone tocca **Attiva il sensore** quando compare e consenti.

Se su iPhone la pagina si apre ma resta scollegata, Safari sta rifiutando il certificato per la connessione
in tempo reale: avvia senza `--https` e usa i comandi a tocco.

## Modificare il gioco

- **Nome del gioco**: `GAME_NAME` in `config.py`.
- **Bilanciamento e tempi**: tutto in `config.py`.
- **Tabellone**: `maps/classic.json` (caselle con `id`, posizione, `type`, `next`). Per un'altra mappa aggiungi
  un file in `maps/` e cambia `MAP` in `config.py`.
- **Nuovo minigioco**: una classe che estende `minigames/base.py`, registrata in `minigames/__init__.py`,
  e la grafica in `web/js/mg/<id>.js` (`demo`, `tv`, `phone`). Il motore non va toccato.
- **Domande, parole, prezzi**: in `minigames/data/`.
- **Prova della Patata bollente**: in `minigames/challenges.py` e `web/js/mg/challenge_targets.js`; se ne possono
  aggiungere altre senza toccare il minigioco.

## Struttura

```
game/       regole del gioco, senza rete (casualità iniettabile)
minigames/  logica dei 13 minigiochi e dati
server/     FastAPI, WebSocket, lobby, svolgimento della partita
web/        pagine TV e telefono (HTML, CSS, moduli ES, Canvas)
tools/      bot di prova e verifica nel browser
tests/      test pytest
```

## Prove

```
pip install -r requirements-dev.txt
pytest
python tools/bots.py                         # 10 bot, partite intere in entrambe le modalità
node tools/browser_check.js --out /tmp/shot  # serve Playwright; salva gli screenshot
```

Le scelte fatte dove il piano non diceva nulla sono in `DECISIONI.md`.
