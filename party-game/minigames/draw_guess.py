import config
from minigames.base import Minigame, TapLimiter, group_by, ms
from minigames.data.words_it import WORDS
from minigames.text import clean, close, matches

COLORS = 8
WIDTHS = 3


class DrawGuess(Minigame):
    id = "draw_guess"
    name = "Disegna e indovina"
    summary = "Disegnate a turno: indovina prima degli altri cosa sta nascendo."
    rules = ("Tutti disegnano una volta, in ordine casuale.",
             "Chi disegna sceglie una parola fra tre e la disegna col dito.",
             "Gli altri scrivono la risposta: prima indovini, più punti prendi.",
             "Chi disegna guadagna in proporzione a quanti indovinano.")
    min_players = 3

    def start(self, now):
        self.queue = list(self.pids)
        self.rng.shuffle(self.queue)
        self.turns = len(self.queue)
        self.turn = 0
        self.points = {p: 0 for p in self.pids}
        self.used = set()
        self.limiter = TapLimiter(rate=2, burst=4)
        self.out = []
        self.draw_time = next((s for limit, s in config.DRAW_TIMES if len(self.pids) <= limit),
                              config.DRAW_TIMES[-1][1])
        self.drawer = None
        self._next(now)

    def _next(self, now):
        # chi non c'è al momento del suo turno viene saltato
        while self.queue:
            drawer = self.queue.pop(0)
            self.turn += 1
            if drawer in self.connected:
                break
        else:
            self.done = True
            return
        self.drawer = drawer
        self.stage = "choose"
        self.until = now + config.DRAW_CHOOSE_TIME
        pool = [w for w in WORDS if w not in self.used]
        self.options = self.rng.sample(pool, 3)
        self.word = None
        self.strokes = []
        self.drawn = 0
        self.guessed = {}           # pid -> punti presi in questo turno
        self.feed = []
        self.feed_count = 0
        self.near = {}
        self.out.append({"m": "clear"})

    def _guessers(self):
        return [p for p in self.pids if p != self.drawer
                and (p in self.connected or p in self.guessed)]

    def _begin(self, word, now):
        self.word = word
        self.used.add(word)
        self.stage = "draw"
        self.started = now
        self.until = now + self.draw_time

    def _reveal(self, now):
        guessers = self._guessers()
        self.drawer_points = round(100 * len(self.guessed) / len(guessers)) if guessers else 0
        if self.drawer in self.points:
            self.points[self.drawer] += self.drawer_points
        self.stage = "reveal"
        self.until = now + config.DRAW_REVEAL

    def handle(self, pid, data, now):
        action = data.get("a")
        if pid == self.drawer:
            if action == "choose" and self.stage == "choose":
                i = data.get("i")
                if type(i) is int and 0 <= i < len(self.options):
                    self.acted.add(pid)
                    self._begin(self.options[i], now)
            elif self.stage == "draw" and action == "stroke":
                self._stroke(data)
            elif self.stage == "draw" and action == "clear":
                self.strokes = []
                self.out.append({"m": "clear"})
        elif action == "guess" and self.stage == "draw" and pid not in self.guessed:
            text = clean(data.get("text"), 30)
            if not text or not self.limiter.allow(pid, now):
                return
            self.acted.add(pid)
            if matches(text, self.word):
                left = max(0.0, self.until - now) / self.draw_time
                self.guessed[pid] = 50 + round(50 * min(1.0, left))
                self.points[pid] += self.guessed[pid]
                self.near.pop(pid, None)
                self._say(pid, None)
            elif close(text, self.word):
                self.near[pid] = text               # non va in TV: aiuterebbe gli altri
            else:
                self.near.pop(pid, None)
                self._say(pid, text)
            self.tick(now)

    def _say(self, pid, text):
        self.feed_count += 1
        self.feed = (self.feed + [{"n": self.feed_count, "pid": pid, "text": text}])[-8:]

    def _stroke(self, data):
        points, color, width = data.get("pts"), data.get("c"), data.get("w")
        if not isinstance(points, list) or not 0 < len(points) <= 60 \
                or type(color) is not int or not 0 <= color < COLORS \
                or type(width) is not int or not 0 <= width < WIDTHS:
            return
        for p in points:
            if not isinstance(p, list) or len(p) != 2 \
                    or not all(type(v) is int and 0 <= v <= 1000 for v in p):
                return
        if self.drawn + len(points) > config.DRAW_MAX_POINTS:
            return
        self.drawn += len(points)
        new = bool(data.get("new")) or not self.strokes
        if new:
            self.strokes.append({"c": color, "w": width, "pts": []})
        self.strokes[-1]["pts"].extend(points)
        self.out.append({"m": "stroke", "new": new, "c": color, "w": width, "pts": points})

    def tick(self, now):
        if self.done:
            return
        if self.stage == "choose":
            if now >= self.until or self.drawer not in self.connected:
                self._begin(self.rng.choice(self.options), now)
        elif self.stage == "draw":
            waiting = [p for p in self._guessers() if p not in self.guessed]
            if now >= self.until or not waiting:
                self._reveal(now)
        elif now >= self.until:
            self._next(now)

    def remove_player(self, pid, now):
        if pid in self.queue:
            self.queue.remove(pid)
            self.turns -= 1
        was_drawer = pid == self.drawer
        super().remove_player(pid, now)
        self.points.pop(pid, None)
        if was_drawer and not self.done:
            self._next(now)

    def drain_tv(self):
        out, self.out = self.out, []
        return out

    def tv_snapshot(self):
        return [{"m": "all", "strokes": self.strokes}]

    def ranking(self):
        return group_by(self.pids, lambda p: self.points[p])

    def score_text(self, pid):
        return f"{self.points.get(pid, 0)} punti"

    def _state(self):
        return {"stage": self.stage, "drawer": self.drawer, "turn": self.turn,
                "turns": self.turns, "deadline": ms(self.until) if self.stage != "reveal" else 0,
                "word": self.word if self.stage == "reveal" else None,
                "guessed": list(self.guessed)}

    def tv_state(self):
        state = self._state()
        state["feed"] = self.feed
        state["points"] = self.points
        state["pids"] = self.pids
        state["shape"] = [len(w) for w in self.word.split()] if self.word else []
        state["drawerPoints"] = self.drawer_points if self.stage == "reveal" else None
        return state

    def phone_state(self, pid):
        state = self._state()
        state["points"] = self.points.get(pid, 0)
        if pid == self.drawer:
            state["word"] = self.word
            if self.stage == "choose":
                state["options"] = self.options
        else:
            state["mine"] = self.guessed.get(pid)
            state["near"] = self.near.get(pid)
        return state
