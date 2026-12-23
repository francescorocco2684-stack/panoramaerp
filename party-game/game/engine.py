"""Regole della partita. Nessuna rete e nessun orologio: la casualità si inietta.

Ogni azione aggiunge eventi a `self.events`, che servono alle animazioni e ai
messaggi; `drain()` li consegna e svuota la lista.
"""
import random
from dataclasses import dataclass, field

import config
from game.board import Board
from game.items import ITEMS
from game.prizes import draw_item, placements, prize_places


class GameError(Exception):
    """Mossa non valida: il messaggio va mostrato a chi l'ha tentata."""


@dataclass
class PlayerState:
    id: int
    hp: int = config.MAX_HP
    coins: int = config.START_COINS
    trophies: int = 0
    pos: int = 0
    inventory: list = field(default_factory=list)
    frozen: bool = False
    curse: int = 0
    ghost: bool = False
    shield: bool = False


class Game:
    def __init__(self, pids, mode="rounds", target=config.DEFAULT_ROUNDS, board=None, rng=None,
                 max_hp=config.MAX_HP, start_coins=config.START_COINS,
                 chest_cost=config.TROPHY_COST, items=None):
        self.max_hp, self.chest_cost = max_hp, chest_cost
        self.items = frozenset(ITEMS if items is None else items)     # oggetti che possono uscire
        self.rng = rng or random.Random()
        self.board = board or Board.load()
        self.mode, self.target = mode, target
        self.order = list(pids)
        self.players = {pid: PlayerState(pid, hp=max_hp, coins=start_coins, pos=self.board.start) for pid in self.order}
        self.events = []
        self.traps = set()
        self.winners = []
        self.pending_discard = []
        self.round = 1
        self.index = 0
        self.phase = "turn"         # turn | minigame | discard | over
        self.step = "action"        # action | choice | duel | dueling | discard
        self.turn_id = 0            # cambia a ogni nuovo turno
        self._reset_turn()
        far = [s for s in range(len(self.board))
               if self.board.distance(self.board.start, s) >= config.CHEST_MIN_START_DIST]
        self.chest = self.rng.choice(far or list(range(1, len(self.board))))
        self._begin_turn()

    # ------------------------------------------------------------------ utili
    def emit(self, kind, **data):
        self.events.append({"k": kind, **data})

    def drain(self):
        events, self.events = self.events, []
        return events

    @property
    def current(self):
        return self.order[self.index] if self.phase == "turn" else None

    def _reset_turn(self):
        self.item_used = False
        self.rocket = self.double = False
        self.rigged = None
        self.steps_left = 0
        self.backward = False
        self.choices = []
        self._path = []
        self.step = "action"

    def _begin_turn(self):
        while self.phase == "turn":
            if self.index >= len(self.order):
                self.phase = "minigame"
                self.emit("minigame")
                return
            self._reset_turn()
            self.turn_id += 1
            player = self.players[self.current]
            player.ghost = False
            if player.frozen:
                player.frozen = False
                self.emit("frozen", pid=player.id)
                self.index += 1
                continue
            self.emit("turn", pid=player.id)
            return

    def _end_turn(self):
        if self.phase != "turn":
            return
        player = self.players[self.current]
        if self.backward and player.curse:
            player.curse -= 1
        self.index += 1
        self._begin_turn()

    def _require_turn(self, pid, step):
        if self.phase != "turn" or pid != self.current or self.step != step:
            raise GameError("Non puoi farlo adesso.")
        return self.players[pid]

    # ------------------------------------------------------------- danni e HP
    def damage(self, player, amount, cause):
        """Toglie HP; ritorna True se il giocatore torna alla partenza."""
        player.hp -= amount
        self.emit("damage", pid=player.id, amount=amount, cause=cause)
        if player.hp > 0:
            return False
        lost = player.coins // 2
        player.coins -= lost
        player.hp = self.max_hp
        player.pos = self.board.start
        self.emit("death", pid=player.id, lost=lost, to=player.pos)
        return True

    def heal(self, player, amount):
        gained = min(amount, self.max_hp - player.hp)
        player.hp += gained
        self.emit("heal", pid=player.id, amount=gained)

    def add_coins(self, player, amount):
        amount = max(amount, -player.coins)
        player.coins += amount
        self.emit("coins", pid=player.id, amount=amount)

    # ---------------------------------------------------------------- oggetti
    def use_item(self, pid, item, target=None, square=None, value=None):
        player = self._require_turn(pid, "action")
        if self.item_used:
            raise GameError("Hai già usato un oggetto in questo turno.")
        if not isinstance(item, str) or item not in player.inventory:
            raise GameError("Non hai questo oggetto.")
        info = ITEMS[item]
        victim = None
        if info["target"] == "player":
            victim = self.players.get(target) if type(target) is int else None
            if victim is None or victim is player:
                raise GameError("Scegli un avversario.")
            if victim.ghost:
                raise GameError("È un fantasma: non puoi colpirlo.")
        elif info["target"] == "square":
            if type(square) is not int or not self.can_trap(square):
                raise GameError("Lì non puoi mettere la trappola.")
        elif info["target"] == "value":
            if type(value) is not int or not 1 <= value <= config.DIE_SIDES:
                raise GameError("Scegli un numero da 1 a 6.")

        player.inventory.remove(item)
        self.item_used = True
        self.emit("item", pid=pid, item=item, target=victim.id if victim else None)
        if item == "trap":
            self.traps.add(square)
            self.emit("trap_placed", square=square)
        elif victim and self._blocked(victim):
            return
        elif item == "ice":
            victim.frozen = True
        elif item == "magnet":
            stolen = min(config.MAGNET_COINS, victim.coins)
            self.add_coins(victim, -stolen)
            self.add_coins(player, stolen)
        elif item == "rocket":
            self.rocket = True
        elif item == "swap":
            player.pos, victim.pos = victim.pos, player.pos
            self.emit("teleport", moves={player.id: player.pos, victim.id: victim.pos})
        elif item == "chest_teleport":
            self._move_chest()
        elif item == "double_die":
            self.double = True
        elif item == "shield":
            player.shield = True
        elif item == "potion":
            self.heal(player, config.POTION_HEAL)
        elif item == "bomb":
            self._bomb(player, victim)
        elif item == "ghost":
            player.ghost = True
        elif item == "thief":
            self._steal(player, victim)
        elif item == "tornado":
            self._tornado(player)
        elif item == "rigged_die":
            self.rigged = value
        elif item == "curse":
            victim.curse = config.CURSE_TURNS

    def _blocked(self, victim):
        if not victim.shield:
            return False
        victim.shield = False
        self.emit("blocked", pid=victim.id)
        return True

    def can_trap(self, square):
        return (0 <= square < len(self.board) and square != self.board.start
                and square != self.chest and square not in self.traps)

    def _bomb(self, thrower, victim):
        centre = victim.pos
        near = [p for p in self.players.values()
                if p is not victim and not p.ghost
                and self.board.distance(centre, p.pos) <= config.BOMB_RADIUS]
        self.emit("bomb", square=centre)
        self.damage(victim, config.BOMB_DAMAGE, "bomb")
        for other in near:
            # lo scudo non ferma lo schizzo della propria bomba
            if other is not thrower and self._blocked(other):
                continue
            self.damage(other, config.BOMB_SPLASH, "bomb")

    def _steal(self, thief, victim):
        if not victim.inventory:
            self.emit("private", to=thief.id, text="Aveva le tasche vuote!")
            return
        item = victim.inventory.pop(self.rng.randrange(len(victim.inventory)))
        thief.inventory.append(item)      # c'è sempre posto: il Ladro è appena uscito
        name = ITEMS[item]["name"]
        self.emit("private", to=thief.id, text=f"Hai rubato: {name}")
        self.emit("private", to=victim.id, text=f"Ti hanno rubato: {name}")

    def _tornado(self, user):
        moving = [p for p in self.players.values()
                  if p is user or (not p.ghost and not self._blocked(p))]
        squares = [p.pos for p in moving]
        self.rng.shuffle(squares)
        for p, square in zip(moving, squares):
            p.pos = square
        self.emit("teleport", moves={p.id: p.pos for p in moving}, tornado=True)

    # ------------------------------------------------------------- movimento
    def roll(self, pid):
        player = self._require_turn(pid, "action")
        if self.rigged is not None:
            dice = [self.rigged]
        else:
            dice = [self.rng.randint(1, config.DIE_SIDES) for _ in range(2 if self.double else 1)]
        bonus = config.ROCKET_BONUS if self.rocket else 0
        self.steps_left = sum(dice) + bonus
        self.backward = player.curse > 0
        self.emit("dice", pid=pid, values=dice, bonus=bonus, backward=self.backward)
        self._advance(player)

    def choose(self, pid, square):
        player = self._require_turn(pid, "choice")
        if type(square) is not int or square not in self.choices:
            raise GameError("Strada non valida.")
        self.choices = []
        self.step = "action"
        self._advance(player, square)

    def _flush_path(self, player):
        if len(self._path) > 1:
            self.emit("move", pid=player.id, path=self._path)
        self._path = [player.pos]

    def _advance(self, player, forced=None):
        graph = self.board.prev if self.backward else self.board.next
        self._path = [player.pos]
        while self.steps_left > 0:
            options = graph[player.pos]
            if forced is not None:
                square, forced = forced, None
            elif len(options) > 1:
                self._flush_path(player)
                self.step, self.choices = "choice", list(options)
                self.emit("choice", pid=player.id, choices=self.choices)
                return
            else:
                square = options[0]
            player.pos = square
            self.steps_left -= 1
            self._path.append(square)
            last = self.steps_left == 0
            if square in self.traps and (config.TRAP_ON_PASS or last) and not player.ghost:
                self._flush_path(player)
                self.traps.discard(square)
                self.emit("trap", pid=player.id, square=square)
                if not self._blocked(player) and self.damage(player, config.TRAP_DAMAGE, "trap"):
                    self.steps_left = 0
                    return self._end_turn()
            if square == self.chest and (config.CHEST_ON_PASS or last) \
                    and player.coins >= self.chest_cost:
                self._flush_path(player)
                self._open_chest(player)
                if self.phase == "over":
                    return
        self._flush_path(player)
        self._land(player)
        if self.step == "action":
            self._end_turn()

    def _land(self, player):
        kind = self.board.types[player.pos]
        if kind == "coins":
            self.add_coins(player, config.SQUARE_COINS)
        elif kind == "damage":
            self.damage(player, config.SQUARE_DAMAGE, "square")
        elif kind == "heal":
            self.heal(player, config.SQUARE_HEAL)
        elif kind == "event":
            self._random_event(player)
        elif kind == "item":
            self._find_item(player)
        elif kind == "duel":
            rivals = [p.id for p in self.players.values() if p is not player and not p.ghost]
            if rivals:
                self.step, self.choices = "duel", rivals
                self.emit("duel_choice", pid=player.id)

    def _find_item(self, player):
        weights = {i: w for i, w in config.ITEM_WEIGHTS_SQUARE.items() if i in self.items}
        if not weights:
            return
        item = self.rng.choices(list(weights), weights=list(weights.values()))[0]
        player.inventory.append(item)
        self.emit("found", pid=player.id)
        self.emit("private", to=player.id, text=f"Hai trovato: {ITEMS[item]['name']}")
        if len(player.inventory) > config.INVENTORY_MAX:
            self.step = "discard"
            self.pending_discard = [player.id]

    def _random_event(self, player):
        events = config.SQUARE_EVENTS
        kind, value, _ = self.rng.choices(events, weights=[e[2] for e in events])[0]
        self.emit("event", pid=player.id, type=kind, value=value)
        if kind in ("rain", "hole"):
            self.add_coins(player, value)
        elif kind == "lightning":
            self.damage(player, -value, "event")
        elif kind == "picnic":
            self.heal(player, value)
        elif kind == "party":
            for other in self.players.values():
                self.add_coins(other, value)

    # ----------------------------------------------------------------- duello
    def choose_duel(self, pid, target):
        self._require_turn(pid, "duel")
        if type(target) is not int or target not in self.choices:
            raise GameError("Scegli un avversario.")
        self.step, self.choices = "dueling", [target]
        self.emit("duel", pid=pid, target=target)

    def resolve_duel(self, winner):
        """Il vincitore ruba monete allo sconfitto; `winner` None = pari."""
        if self.phase != "turn" or self.step != "dueling":
            raise GameError("Non c'è un duello in corso.")
        pair = [self.current, self.choices[0]]
        if winner in pair:
            loser = pair[1] if winner == pair[0] else pair[0]
            stolen = min(config.DUEL_STEAL, self.players[loser].coins)
            self.emit("duel_won", pid=winner, loser=loser, coins=stolen)
            self.add_coins(self.players[loser], -stolen)
            self.add_coins(self.players[winner], stolen)
        else:
            self.emit("duel_draw")
        self.choices = []
        self._end_turn()

    # --------------------------------------------------------------- forziere
    def _open_chest(self, player):
        player.coins -= self.chest_cost
        player.trophies += 1
        self.emit("trophy", pid=player.id, square=player.pos)
        if self.mode == "trophies" and player.trophies >= self.target:
            self._finish([player.id])
            return
        self._move_chest()

    def _move_chest(self):
        busy = {p.pos for p in self.players.values()} | self.traps | {self.board.start, self.chest}
        free = [s for s in range(len(self.board)) if s not in busy]
        far = [s for s in free
               if self.board.distance(self.chest, s) >= config.CHEST_MIN_DIST]
        self.chest = self.rng.choice(far or free or
                                     [s for s in range(1, len(self.board)) if s != self.chest])
        self.emit("chest", square=self.chest)

    # ------------------------------------------------------- premi e inventario
    def award(self, groups):
        """Premia la classifica di un minigioco (gruppi di pari merito, dal migliore)."""
        if self.phase != "minigame":
            raise GameError("Non c'è un minigioco da premiare.")
        ranked = [[pid for pid in g if pid in self.players] for g in groups]
        places = prize_places(len(self.players))
        prizes = []
        for pid, rank in placements([g for g in ranked if g], len(self.players)):
            player = self.players[pid]
            coins = config.PRIZE_COINS[rank - 1]
            item = draw_item(self.rng, rank, places, self.items)
            player.coins += coins
            if item:
                player.inventory.append(item)
            if len(player.inventory) > config.INVENTORY_MAX:
                self.pending_discard.append(pid)
            prizes.append({"pid": pid, "rank": rank, "coins": coins, "item": item})
        if self.pending_discard:
            self.phase = "discard"
        else:
            self._next_round()
        return prizes

    def discard(self, pid, index):
        during_turn = self.phase == "turn" and self.step == "discard"
        if not (during_turn or self.phase == "discard") or pid not in self.pending_discard:
            raise GameError("Non devi scartare niente.")
        inventory = self.players[pid].inventory
        if type(index) is not int or not 0 <= index < len(inventory):
            raise GameError("Scelta non valida.")
        inventory.pop(index)
        self.pending_discard.remove(pid)
        if not self.pending_discard:
            self._end_turn() if during_turn else self._next_round()

    def _next_round(self):
        if self.mode == "rounds" and self.round >= self.target:
            best = max((p.trophies, p.coins) for p in self.players.values())
            self._finish([p.id for p in self.players.values() if (p.trophies, p.coins) == best])
            return
        self.round += 1
        self.index = 0
        self.phase = "turn"
        self.emit("round", n=self.round)
        self._begin_turn()

    def _finish(self, winners):
        self.phase = "over"
        self.winners = winners
        self.choices = []
        self.emit("over", winners=winners)

    def standings(self):
        return sorted(self.players.values(), key=lambda p: (-p.trophies, -p.coins, p.id))

    # ------------------------------------------------ automatismi e rimozioni
    def auto(self):
        """Azione automatica per chi non risponde."""
        if self.phase == "discard" or (self.phase == "turn" and self.step == "discard"):
            for pid in list(self.pending_discard):
                self.discard(pid, len(self.players[pid].inventory) - 1)
        elif self.phase == "turn":
            if self.step == "choice":
                self.choose(self.current, self.rng.choice(self.choices))
            elif self.step == "duel":
                self.choose_duel(self.current, self.rng.choice(self.choices))
            elif self.step == "dueling":
                self.resolve_duel(None)
            else:
                self.roll(self.current)

    def remove_player(self, pid):
        if pid not in self.players or self.phase == "over":
            return
        was_current = self.current == pid
        position = self.order.index(pid)
        self.order.remove(pid)
        del self.players[pid]
        if position < self.index:
            self.index -= 1
        if len(self.players) < config.MIN_PLAYERS:
            self.pending_discard = []
            self._finish(list(self.players))
            return
        if was_current:
            self.pending_discard = []
            self._begin_turn()
            return
        if self.phase == "turn" and self.step in ("duel", "dueling") and pid in self.choices:
            self.choices.remove(pid)
            if not self.choices:
                self.emit("duel_draw")
                self._end_turn()
        elif self.phase == "discard" and pid in self.pending_discard:
            self.pending_discard.remove(pid)
            if not self.pending_discard:
                self._next_round()
