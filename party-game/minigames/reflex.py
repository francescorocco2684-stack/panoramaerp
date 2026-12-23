import config
from minigames.base import Minigame, group_by, ms

MISS_MS = 2000


class Reflex(Minigame):
    id = "reflex"
    name = "Riflessi"
    summary = "Aspetta il verde e tocca più in fretta che puoi. Se anticipi sei fuori!"
    rules = ("Guarda il TUO telefono, non la TV.",
             "Quando diventa verde, tocca subito.",
             "Chi tocca prima del verde è eliminato.",
             f"{config.REFLEX_ROUNDS} manche: conta il tempo medio.")

    def start(self, now):
        self.round = 0
        self.out = set()
        self.totals = {p: 0 for p in self.pids}
        self.played = {p: 0 for p in self.pids}
        self._next(now)

    def _next(self, now):
        self.round += 1
        self.stage = "wait"
        self.times = {}
        self.until = now + self.rng.uniform(*config.REFLEX_DELAY)

    def _alive(self):
        return [p for p in self.pids if p not in self.out]

    def handle(self, pid, data, now):
        if data.get("a") != "press" or data.get("r") != self.round or pid in self.out \
                or pid in self.times or self.stage == "pause":
            return
        self.acted.add(pid)
        if self.stage == "wait" or data.get("early"):
            self.out.add(pid)
        else:
            reaction, elapsed = data.get("ms"), (now - self.go) * 1000
            if type(reaction) not in (int, float) or not (
                    config.REFLEX_MIN_MS <= reaction <= elapsed + 50
                    and reaction >= elapsed - config.REFLEX_LAG_MS):
                return
            self.times[pid] = round(reaction)
        self.tick(now)

    def tick(self, now):
        if self.done:
            return
        if self.stage == "wait" and now >= self.until:
            self.stage, self.go = "green", now
            self.until = now + config.REFLEX_WINDOW
        elif self.stage == "green" and (
                now >= self.until
                or all(p in self.times for p in self.waiting_for(self._alive()))):
            for pid in self._alive():
                self.totals[pid] += self.times.get(pid, MISS_MS)
                self.played[pid] += 1
            self.stage, self.until = "pause", now + config.REFLEX_PAUSE
        elif self.stage == "pause" and now >= self.until:
            if self.round >= config.REFLEX_ROUNDS:
                self.done = True
            else:
                self._next(now)
        if not self._alive():
            self.done = True

    def inactive(self):
        return super().inactive() | self.out

    def _average(self, pid):
        return self.totals[pid] / self.played[pid] if self.played[pid] else MISS_MS

    def ranking(self):
        return group_by(self.pids, lambda p: (p not in self.out, -round(self._average(p))))

    def score_text(self, pid):
        if pid in self.out:
            return "partenza falsa"
        return f"{round(self._average(pid))} ms"

    def _state(self):
        return {"round": self.round, "rounds": config.REFLEX_ROUNDS, "stage": self.stage,
                "out": sorted(self.out)}

    def tv_state(self):
        state = self._state()
        state["pids"] = self.pids
        state["times"] = self.times if self.stage == "pause" else {}
        state["pressed"] = sorted(self.times)
        return state

    def phone_state(self, pid):
        state = self._state()
        state["mine"] = self.times.get(pid)
        state["isOut"] = pid in self.out
        return state
