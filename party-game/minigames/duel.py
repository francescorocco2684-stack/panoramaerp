"""La sfida della casella Duello: un solo segnale, vince il riflesso più pronto.

Non è nel mazzo dei minigiochi: la usa la partita per due giocatori alla volta.
"""
import config
from minigames.base import Minigame, ms


class Duel(Minigame):
    id = "duel"
    name = "Duello"

    def start(self, now):
        self.go = now + self.rng.uniform(*config.DUEL_DELAY)
        self.green = False
        self.end = self.go + config.DUEL_WINDOW
        self.times = {}             # pid -> millisecondi di reazione
        self.early = set()
        self.winner = None

    def handle(self, pid, data, now):
        if data.get("a") != "press" or pid in self.early or pid in self.times:
            return
        self.acted.add(pid)
        reaction = data.get("ms")
        if not self.green or data.get("early"):
            self.early.add(pid)
        else:
            elapsed = (now - self.go) * 1000
            if type(reaction) not in (int, float) or not (
                    config.REFLEX_MIN_MS <= reaction <= elapsed + 50
                    and reaction >= elapsed - config.REFLEX_LAG_MS):
                return
            self.times[pid] = round(reaction)
        self._check(now)

    def tick(self, now):
        if not self.green and now >= self.go:
            self.green = True
        self._check(now)

    def _check(self, now):
        if self.done:
            return
        waiting = [p for p in self.waiting_for(self.pids)
                   if p not in self.early and p not in self.times]
        # chi anticipa consegna il duello all'altro
        if self.early or not waiting and self.times or now >= self.end:
            self.force_end(now)

    def force_end(self, now):
        if self.done:
            return
        self.done = True
        clean = [p for p in self.pids if p not in self.early]
        if len(self.early) == 1 and len(clean) == 1:
            self.winner = clean[0]
        elif not self.early and self.times:
            best = min(self.times.values())
            first = [p for p, t in self.times.items() if t == best]
            self.winner = first[0] if len(first) == 1 else None

    def _state(self):
        return {"green": self.green, "done": self.done, "winner": self.winner,
                "times": self.times, "early": sorted(self.early), "pids": self.pids,
                "deadline": ms(self.end)}

    def tv_state(self):
        return self._state()

    def phone_state(self, pid):
        return self._state()
