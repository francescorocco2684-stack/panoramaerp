"""Tutti i valori di bilanciamento e i tempi di gioco stanno qui (in secondi)."""

GAME_NAME = "Panic Party"   # l'unico punto in cui sta il nome del gioco

# --- Server -----------------------------------------------------------------
PORT = 8000
TICK_HZ = 30
MAX_MESSAGE_BYTES = 4096
MAX_CONNECTIONS = 40
# limite di messaggi per connessione (secchiello di gettoni)
MSG_RATE = 40
MSG_BURST = 60

# --- Giocatori ---------------------------------------------------------------
MIN_PLAYERS = 2
MAX_PLAYERS = 10
NAME_MAX = 12

# --- Regole ------------------------------------------------------------------
MAX_HP = 30
START_COINS = 10
INVENTORY_MAX = 3
TROPHY_COST = 20
ROUND_CHOICES = (10, 15, 20)
TROPHY_CHOICES = (1, 2, 3, 4, 5)
DEFAULT_ROUNDS = 10
DEFAULT_TROPHIES = 3
# scelte offerte nella schermata delle impostazioni (il predefinito è il valore più sotto)
HP_CHOICES = (20, 30, 40, 50)
START_COIN_CHOICES = (0, 5, 10, 15, 20)
CHEST_COST_CHOICES = (10, 15, 20, 25, 30)
TURN_TIMEOUT_CHOICES = (15, 30, 45, 60)
ITEM_BEFORE_DICE = True      # l'oggetto si usa prima del dado
CHEST_ON_PASS = True         # il forziere si apre anche solo passandoci
TRAP_ON_PASS = False         # la trappola scatta solo fermandosi sulla casella
CHEST_MIN_START_DIST = 8     # primo forziere lontano dalla partenza
CHEST_MIN_DIST = 8           # il nuovo forziere dista almeno tanto dal precedente
DIE_SIDES = 6

MAP = "classic"              # file in maps/
SQUARE_COINS = 3
SQUARE_DAMAGE = 5
SQUARE_HEAL = 10
DUEL_STEAL = 5

TRAP_DAMAGE = 10
MAGNET_COINS = 5
ROCKET_BONUS = 5
POTION_HEAL = 15
BOMB_DAMAGE = 15
BOMB_SPLASH = 5
BOMB_RADIUS = 2              # caselle di distanza per lo schizzo della bomba
CURSE_TURNS = 2

# Eventi delle caselle evento: (tipo, valore, peso)
SQUARE_EVENTS = (
    ("rain", 8, 3),          # pioggia di monete
    ("lightning", -8, 2),    # fulmine (HP)
    ("party", 3, 2),         # monete a tutti
    ("hole", -5, 2),         # tasche bucate (monete)
    ("picnic", 8, 1),        # HP recuperati
)

# Pesi della casella Oggetto: di solito esce roba comune.
ITEM_WEIGHTS_SQUARE = {
    "potion": 10, "shield": 9, "rocket": 9, "double_die": 9, "trap": 9, "magnet": 8,
    "rigged_die": 6, "ice": 6, "ghost": 6, "bomb": 4, "curse": 3, "thief": 3,
    "swap": 1, "chest_teleport": 1, "tornado": 1,
}

# --- Premi -------------------------------------------------------------------
PRIZE_COINS = (10, 7, 5, 3, 2)
# (fino a quanti giocatori, quanti premiati)
PRIZE_PLACES = ((4, 1), (7, 3), (10, 5))
# Pesi di pesca: al primo premiato e all'ultimo premiato; in mezzo si interpola.
ITEM_WEIGHTS_FIRST = {
    "rocket": 10, "double_die": 10, "rigged_die": 10, "bomb": 9, "ice": 9,
    "trap": 5, "potion": 4, "shield": 4, "magnet": 4, "ghost": 3,
    "curse": 3, "thief": 3, "swap": 1, "chest_teleport": 1, "tornado": 0,
}
ITEM_WEIGHTS_LAST = {
    "rocket": 4, "double_die": 4, "rigged_die": 4, "bomb": 5, "ice": 4,
    "trap": 5, "potion": 7, "shield": 6, "magnet": 8, "ghost": 6,
    "curse": 8, "thief": 8, "swap": 2, "chest_teleport": 2, "tornado": 9,
}

# --- Tempi -------------------------------------------------------------------
TURN_TIMEOUT = 30
CHOICE_TIMEOUT = 20
OFFLINE_TIMEOUT = 4          # attesa massima per chi è disconnesso
STEP_TIME = 0.35             # durata animazione di un passo in TV
TURN_PAUSE = 1.6             # pausa dopo un turno
EVENT_PAUSE = 1.2            # pausa per ogni evento notevole
ROUND_INTRO = 1.5
READY_TIMEOUT = 90
COUNTDOWN = 3
RESULTS_TIME = 12
DISCARD_TIMEOUT = 20

# --- Duello (casella) --------------------------------------------------------
DUEL_DELAY = (1.5, 4.0)
DUEL_WINDOW = 2.5
DUEL_REVEAL = 3.0

# --- Minigiochi --------------------------------------------------------------
MINIGAME_HARD_LIMIT = 600    # sicurezza: nessun minigioco dura di più
MAX_TAPS_PER_SEC = 14        # limite anti-autoclick
TAP_BURST = 5

TAP_DURATION = 20
TAP_GOAL = 150

REFLEX_ROUNDS = 3
REFLEX_DELAY = (2.0, 5.0)
REFLEX_WINDOW = 2.0
REFLEX_PAUSE = 2.0
REFLEX_MIN_MS = 80
REFLEX_LAG_MS = 1500         # ritardo di rete massimo accettato

BALL_DURATION = 60
BALL_COLS = 7
BALL_ROWS = 9
BALL_ACCEL = 14.0            # caselle/s^2 a inclinazione massima
BALL_FRICTION = 2.5
BALL_MAX_SPEED = 5.0
BALL_RADIUS = 0.28

QUIZ_QUESTIONS = 5
QUIZ_TIME = 10
QUIZ_REVEAL = 3

DOORS_TIME = 7
DOORS_REVEAL = 3
DOORS_MAX_ROUNDS = 8

POTATO_FUSE = (10.0, 20.0)       # la miccia: mai sotto i 10 secondi
POTATO_SEEN_WAIT = 2.0           # se il telefono non conferma, la miccia parte lo stesso
POTATO_PAUSE = 2.0
POTATO_LIMIT = 240

DRAW_CHOOSE_TIME = 8
DRAW_TIMES = ((5, 45), (7, 35), (10, 25))    # (fino a quanti giocatori, secondi per disegno)
DRAW_REVEAL = 4
DRAW_MAX_POINTS = 6000

MEMORY_START = 3
MEMORY_MAX = 12
MEMORY_SHOW_STEP = 0.65
MEMORY_INPUT_BASE = 4
MEMORY_INPUT_STEP = 0.8
MEMORY_PAUSE = 1.5
MEMORY_LIMIT = 90

TUG_DURATION = 25
TUG_WIN_DIFF = 40            # differenza di media che chiude la gara

BOTTLE_DURATION = 25
BOTTLE_GOAL = 100
BOTTLE_MAX_RATE = 9.0        # punti pressione al secondo

DRAGON_DURATION = 40
DRAGON_HP = 5
DRAGON_SHIELD_GAP = (3.0, 6.0)
DRAGON_SHIELD_LEN = (1.5, 2.5)
DRAGON_GRACE = 0.45          # tolleranza dopo che lo scudo si alza
DRAGON_PENALTY_GAP = 0.3

ESTIMATE_QUESTIONS = 3
ESTIMATE_TIME = 20
ESTIMATE_REVEAL = 6

LIAR_ROUNDS = 2
LIAR_WRITE_TIME = 40
LIAR_VOTE_TIME = 25
LIAR_REVEAL = 8
LIAR_TRUTH_POINTS = 100
LIAR_FOOL_POINTS = 60
