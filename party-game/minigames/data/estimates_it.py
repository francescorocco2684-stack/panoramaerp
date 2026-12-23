"""Stima giusta: (icona, domanda, risposta, unità di misura).

Numeri veri e uguali per tutti: misure controllate su fonti pubblicate, più
qualche risposta che si ricava con un calcolo. Niente valori che cambiano nel tempo.
"""

QUESTIONS = (
    # monumenti e costruzioni
    ("🗼", "Quanto è alta la Torre Eiffel, antenne comprese?", 330, "m"),
    ("⛪", "Quanto è alto il Duomo di Milano?", 108.5, "m"),
    ("🏙️", "Quanto è alto il Burj Khalifa di Dubai?", 828, "m"),
    ("🗽", "Quanto è alta la Statua della Libertà, da terra alla punta della torcia?", 93, "m"),
    ("🌟", "Quanto è alta la Mole Antonelliana di Torino?", 167.5, "m"),
    ("🐫", "Quanto era alta in origine la Grande Piramide di Giza?", 146.6, "m"),
    ("🏟️", "Quanto è lungo il Colosseo, nel suo lato più lungo?", 188, "m"),
    ("🌉", "Quanto è lungo in tutto il Golden Gate Bridge?", 2737, "m"),
    ("👑", "Quante stanze ha la Reggia di Caserta?", 1200, "stanze"),
    ("🪟", "Quante finestre ha la Reggia di Caserta?", 1742, "finestre"),
    # montagne, acque e distanze
    ("🏔️", "Quanto è alto l'Everest?", 8849, "m"),
    ("🦁", "Quanto è alto il Kilimangiaro?", 5895, "m"),
    ("🌋", "Quanto è alto il Vesuvio?", 1281, "m"),
    ("⛷️", "Quanto è alta la Marmolada, la cima più alta delle Dolomiti?", 3343, "m"),
    ("🏞️", "Quanto è lungo il Po?", 652, "km"),
    ("🐺", "Quanto è lungo il Tevere?", 405, "km"),
    ("⛵", "Quanto è profondo al massimo il lago di Garda?", 346, "m"),
    ("🛶", "Quanto è grande il lago di Garda?", 370, "km²"),
    ("🚢", "Quanto è lungo il canale di Suez?", 193, "km"),
    ("🚤", "Quanto è lungo il canale di Panama?", 82, "km"),
    ("🚄", "Quanto è lungo il tunnel della Manica?", 50.5, "km"),
    ("🛣️", "Quanto è lunga l'autostrada A1 Milano-Napoli?", 760, "km"),
    ("✈️", "Quanto distano Roma e Milano in linea d'aria?", 477, "km"),
    # spazio
    ("🌍", "Quanto misura la circonferenza della Terra all'equatore?", 40075, "km"),
    ("🌙", "Quanto dista in media la Luna dalla Terra?", 384400, "km"),
    ("☀️", "In quanti giorni Mercurio fa un giro intorno al Sole?", 88, "giorni"),
    ("🔴", "Quanti giorni terrestri dura un anno su Marte?", 687, "giorni"),
    ("🛰️", "A che altezza vola, in media, la Stazione Spaziale Internazionale?", 400, "km"),
    ("🚀", "A che velocità viaggia, circa, la Stazione Spaziale Internazionale?", 28000, "km/h"),
    # corpo e animali
    ("🦴", "Quante ossa ha di solito un adulto?", 206, "ossa"),
    ("✋", "Quante ossa ci sono in una mano?", 27, "ossa"),
    ("🐶", "Quanti denti ha un cane adulto?", 42, "denti"),
    ("🐱", "Quanti denti ha un gatto adulto?", 30, "denti"),
    # sport
    ("⚽", "Quanto è larga una porta da calcio?", 7.32, "m"),
    ("🏀", "A che altezza sta il canestro nel basket?", 3.05, "m"),
    ("🎾", "Quanto è lungo un campo da tennis?", 23.77, "m"),
    ("⚡", "Che velocità di punta ha toccato Usain Bolt nel record dei 100 metri?", 44.72, "km/h"),
    # navi, aerei, film e libri
    ("🛳️", "Quanto era lungo il Titanic?", 269, "m"),
    ("🤿", "A che profondità si trova, circa, il relitto del Titanic?", 3800, "m"),
    ("🎬", "Quanto dura il film Titanic del 1997?", 194, "minuti"),
    ("🛫", "Quanto è larga l'apertura alare di un Airbus A380?", 79.8, "m"),
    ("📖", "Quanti versi ha la Divina Commedia?", 14233, "versi"),
    # si ricavano con un calcolo
    ("⏱️", "Quanti secondi ci sono in un giorno?", 86400, "secondi"),
    ("📅", "Quanti minuti ci sono in una settimana?", 10080, "minuti"),
    ("🗓️", "Quante ore ci sono in un anno di 365 giorni?", 8760, "ore"),
    ("🧊", "Quanti quadratini colorati ha in tutto un cubo di Rubik classico?", 54, "quadratini"),
    ("🁢", "Quante tessere ha un domino classico, da zero a sei?", 28, "tessere"),
    ("🎹", "Quanti tasti ha un pianoforte moderno standard?", 88, "tasti"),
)
