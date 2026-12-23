"""Svolgimento della partita: turni, pre-lobby, minigioco, premi e fine.

Il motore (game/) decide le regole, i minigiochi (minigames/) il loro gioco;
qui ci sono i tempi, le attese e quello che ogni schermo può vedere.
"""
import config
from game.engine import Game, GameError
from game.items import ITEMS
from minigames import Bag
from minigames.base import ms
from minigames.duel import Duel
from server.settings import active_minigames

# pause (in secondi) che il server concede alle animazioni della TV
NOTABLE = {"item", "trap", "trophy", "death", "bomb", "teleport", "event", "frozen",
           "blocked", "found", "duel_won", "duel_draw", "chest"}
DICE_TIME = 1.3


class Match:
    def __init__(self, room, settings):
        self.room = room
        self.rng = room.rng
        self.settings = settings
        self.game = Game(list(room.players), settings["mode"], settings["target"], rng=room.rng,
                         max_hp=settings["maxHp"], start_coins=settings["startCoins"],
                         chest_cost=settings["chestCost"], items=settings["items"])
        self.bag = Bag(room.rng, room.minigame_order, active_minigames(settings))
        self.phase = "turn"         # turn | prelobby | minigame | results | end
        self.busy_until = 0.0
        self.deadline = 0.0
        self.duel = None
        self.duel_close = 0.0
        self.mg_class = self.mg = None
        self.mg_started = 0.0
        self.ready = set()
        self.ready_deadline = self.countdown = 0.0
        self.results = None
        self.results_until = 0.0
        self.held_events = []
        self.turn_key = None
        for conn in room.conns:
            self.send_static(conn)
        self._after(config.ROUND_INTRO)

    @property
    def over(self):
        return self.phase == "end"

    def now(self):
        return self.room.clock()

    def connected(self, pid):
        player = self.room.players.get(pid)
        return bool(player and player.connected)

    # ----------------------------------------------------------------- uscite
    def send_static(self, conn):
        if conn.role:
            conn.send({"t": "static", "board": self.game.board.to_dict(), "items": ITEMS,
                       "maxHp": self.game.max_hp, "sound": self.settings["sound"],
                       "stepTime": config.STEP_TIME,
                       "dieTime": DICE_TIME})
            if conn.role == "tv" and self.mg:
                for message in self.mg.tv_snapshot():
                    conn.send({"t": "mg", **message})

    def _send_events(self, events):
        if not events:
            return
        public = [e for e in events if e["k"] != "private"]
        for conn in self.room.conns:
            if not conn.role:
                continue
            mine = [e for e in events if e["k"] == "private" and e["to"] == conn.pid
                    and conn.role == "phone"]
            if public or mine:
                conn.send({"t": "events", "list": public + mine})

    def _animation(self, events):
        total = 0.0
        for e in events:
            if e["k"] == "move":
                total += (len(e["path"]) - 1) * config.STEP_TIME + 0.2
            elif e["k"] == "dice":
                total += DICE_TIME
            elif e["k"] in NOTABLE:
                total += config.EVENT_PAUSE
            elif e["k"] == "turn":
                total += config.TURN_PAUSE
        return total

    def _after(self, extra=0.0):
        """Dopo ogni azione sul motore: eventi, animazioni e nuove scadenze."""
        events = self.game.drain()
        self._send_events(events)
        now = self.now()
        self.busy_until = max(now, self.busy_until) + self._animation(events) + extra
        self._arm()

    def _arm(self):
        game = self.game
        timeout = self.settings["turnTimeout"]
        if game.step == "choice":
            timeout = min(timeout, config.CHOICE_TIMEOUT)
        elif game.step == "discard":
            timeout = config.DISCARD_TIMEOUT
        if game.phase == "turn" and not self.connected(game.current):
            timeout = config.OFFLINE_TIMEOUT
        self.deadline = max(self.now(), self.busy_until) + timeout

    # ----------------------------------------------------------------- ingressi
    def receive(self, conn, msg):
        pid, kind, now = conn.pid, msg.get("t"), self.now()
        if conn.role != "phone" or pid not in self.game.players:
            return
        if kind == "act":
            self._act(conn, pid, msg)
        elif kind == "ready" and self.phase == "prelobby":
            self.ready.add(pid)
            self._check_ready()
        elif kind == "mg":
            data = msg.get("d")
            if self.phase == "minigame":
                self.mg.on_input(pid, data, now)
            elif self.phase == "turn" and self.duel:
                self.duel.on_input(pid, data, now)

    def _act(self, conn, pid, msg):
        action, game = msg.get("a"), self.game
        in_results = self.phase == "results" and action == "discard"
        if not in_results and (self.phase != "turn" or self.now() < self.busy_until):
            return
        try:
            if action == "roll":
                game.roll(pid)
            elif action == "use":
                game.use_item(pid, msg.get("item"), target=msg.get("target"),
                              square=msg.get("square"), value=msg.get("value"))
            elif action == "choose":
                game.choose(pid, msg.get("square"))
            elif action == "duel":
                game.choose_duel(pid, msg.get("target"))
                self._start_duel()
            elif action == "discard":
                game.discard(pid, msg.get("index"))
            else:
                return
        except GameError as err:
            conn.send({"t": "error", "m": str(err)})
            return
        if in_results:
            self.held_events += game.drain()
        else:
            self._after()

    def set_connected(self, pid, connected):
        now = self.now()
        if self.mg:
            self.mg.set_connected(pid, connected, now)
        if self.duel:
            self.duel.set_connected(pid, connected, now)
        if self.phase == "turn" and pid == self.game.current:
            if connected:
                self._arm()
            else:
                self.deadline = min(self.deadline,
                                    max(now, self.busy_until) + config.OFFLINE_TIMEOUT)
        if self.phase == "prelobby":
            self._check_ready()

    def remove_player(self, pid):
        now = self.now()
        if pid not in self.game.players or self.phase == "end":
            return
        self.game.remove_player(pid)
        self.ready.discard(pid)
        if self.mg:
            self.mg.remove_player(pid, now)
        if self.duel and (pid in self.duel.pids or self.game.step != "dueling"):
            self.duel = None
        if self.phase == "turn":
            self._after()
        else:
            self.held_events += self.game.drain()
            if self.game.phase == "over" and self.phase != "results":
                self._end()
            elif self.phase == "prelobby":
                if self.mg_class.min_players > len(self.game.players):
                    self._enter_prelobby()
                else:
                    self._check_ready()

    def skip(self):
        now = self.now()
        if self.phase == "turn":
            if self.duel:
                self.duel.force_end(now)
                self.duel_close = now
            elif self.game.phase == "turn":
                self.busy_until = now
                self.game.auto()
                self._after()
        elif self.phase == "prelobby":
            self.countdown = self.countdown or now + config.COUNTDOWN
        elif self.phase == "minigame":
            self.mg.force_end(now)
        elif self.phase == "results":
            self.results_until = now
            if self.game.phase == "discard":
                self.game.auto()
                self.held_events += self.game.drain()

    # ------------------------------------------------------------------- fasi
    def _start_duel(self):
        game = self.game
        self.duel = Duel([game.current, game.choices[0]], self.rng)
        for pid in self.duel.pids:
            self.duel.set_connected(pid, self.connected(pid), self.now())
        self.duel.start(self.now() + config.EVENT_PAUSE)
        self.duel_close = 0.0

    def _enter_prelobby(self):
        self.phase = "prelobby"
        self.mg_class = self.bag.draw(len(self.game.players))
        self.mg = None
        self.ready = set()
        self.countdown = 0.0
        self.ready_deadline = self.now() + config.READY_TIMEOUT

    def _check_ready(self):
        waiting = [p for p in self.game.players if self.connected(p)]
        if waiting and all(p in self.ready for p in waiting) and not self.countdown:
            self.countdown = self.now() + config.COUNTDOWN

    def _start_minigame(self):
        now = self.now()
        self.phase = "minigame"
        self.mg = self.mg_class(list(self.game.players), self.rng)
        for pid in self.game.players:
            if not self.connected(pid):
                self.mg.set_connected(pid, False, now)
        self.mg.start(now)
        self.mg_started = now

    def _finish_minigame(self):
        mg, game = self.mg, self.game
        groups = mg.result()
        rows, rank = [], 1
        for group in groups:
            rows += [{"pid": p, "rank": rank, "score": mg.score_text(p)} for p in group]
            rank += len(group)
        ranked = {r["pid"] for r in rows}
        rows += [{"pid": p, "rank": None, "score": mg.score_text(p)}
                 for p in game.players if p not in ranked]
        prizes = {p["pid"]: p for p in game.award(groups)}
        for row in rows:
            prize = prizes.get(row["pid"])
            row["coins"] = prize["coins"] if prize else 0
            row["item"] = prize["item"] if prize else None
        self.results = {"name": mg.name, "rows": rows}
        self.held_events += game.drain()
        self.phase = "results"
        self.results_until = self.now() + config.RESULTS_TIME
        self.deadline = self.now() + config.DISCARD_TIMEOUT
        self.mg = None

    def _leave_results(self):
        self.results = None
        events, self.held_events = self.held_events, []
        self.phase = "turn"
        self._send_events(events)
        self.busy_until = self.now() + self._animation(events)
        self._arm()

    def _end(self):
        self.phase = "end"
        self.mg = self.duel = None
        events, self.held_events = self.held_events + self.game.drain(), []
        self._send_events(events)

    def tick(self):
        now, game = self.now(), self.game
        if self.phase == "turn":
            if self.duel:
                if not self.duel.done:
                    self.duel.tick(now)
                elif not self.duel_close:
                    self.duel_close = now + config.DUEL_REVEAL
                if self.duel.done and self.duel_close and now >= self.duel_close:
                    winner, self.duel = self.duel.winner, None
                    game.resolve_duel(winner)
                    self.busy_until = now
                    self._after()
            elif game.phase == "over":
                if now >= self.busy_until:
                    self._end()
            elif game.phase == "minigame":
                if now >= self.busy_until:
                    self._enter_prelobby()
            elif now >= self.deadline:
                game.auto()
                if game.phase == "turn" and game.step == "dueling":
                    self._start_duel()
                self._after()
        elif self.phase == "prelobby":
            if self.countdown:
                if now >= self.countdown:
                    self._start_minigame()
            elif now >= self.ready_deadline:
                self.countdown = now + config.COUNTDOWN
        elif self.phase == "minigame":
            self.mg.tick(now)
            for message in self.mg.drain_tv():
                for conn in self.room.conns:
                    if conn.role == "tv":
                        conn.send({"t": "mg", **message})
            if self.mg.done or now - self.mg_started > config.MINIGAME_HARD_LIMIT:
                if not self.mg.done:
                    self.mg.force_end(now)
                self._finish_minigame()
        elif self.phase == "results":
            if game.phase == "discard" and now >= self.deadline:
                game.auto()
                self.held_events += game.drain()
            if now >= self.results_until and game.phase != "discard":
                if game.phase == "over":
                    self._end()
                else:
                    self._leave_results()

    # ------------------------------------------------------------------- viste
    def view(self, conn):
        game, now = self.game, self.now()
        players = []
        for public in self.room.public_players():
            state = game.players.get(public["id"])
            if not state:
                continue
            public.update(hp=state.hp, coins=state.coins, trophies=state.trophies,
                          pos=state.pos, ghost=state.ghost, frozen=state.frozen,
                          curse=state.curse, shield=state.shield)
            players.append(public)
        busy = now < self.busy_until
        view = {"phase": self.phase, "players": players, "round": game.round,
                "mode": game.mode, "target": game.target, "chest": game.chest,
                "traps": sorted(game.traps), "chestCost": game.chest_cost}
        mine = game.players.get(conn.pid) if conn.role == "phone" else None
        if mine:
            view["me"] = {"inventory": mine.inventory,
                          "mustDiscard": mine.id in game.pending_discard}
        if self.phase == "turn":
            current = game.current
            turn = {"pid": current, "step": game.step, "busy": busy,
                    "choices": game.choices if current else [],
                    "deadline": ms(self.deadline), "itemUsed": game.item_used,
                    "n": game.turn_id}
            view["turn"] = turn
            if self.duel:
                data = self.duel.tv_state() if conn.role == "tv" \
                    else self.duel.phone_state(conn.pid)
                view["duel"] = data
        elif self.phase == "prelobby":
            cls = self.mg_class
            view["mg"] = {"id": cls.id, "name": cls.name, "summary": cls.summary,
                          "rules": cls.rules, "motion": cls.motion}
            view["ready"] = sorted(self.ready)
            view["countdown"] = ms(self.countdown) if self.countdown else 0
        elif self.phase == "minigame":
            view["mg"] = {"id": self.mg.id, "name": self.mg.name, "n": int(self.mg_started * 1000)}
            if conn.role == "tv":
                view["data"] = self.mg.tv_state()
            elif mine:
                view["data"] = self.mg.phone_state(conn.pid)
        elif self.phase == "results":
            rows = [dict(r) for r in self.results["rows"]]
            for row in rows:
                if row["pid"] != conn.pid or conn.role == "tv":
                    row["item"] = bool(row["item"])     # l'oggetto resta segreto
            view["results"] = {"name": self.results["name"], "rows": rows,
                               "until": ms(self.results_until),
                               "discarding": game.pending_discard,
                               "deadline": ms(self.deadline)}
        elif self.phase == "end":
            view["winners"] = game.winners
            view["standings"] = [p.id for p in game.standings()]
        return view
