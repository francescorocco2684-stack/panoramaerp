import config
from minigames.base import Minigame, TapLimiter, group_by, ms


class TapRace(Minigame):
    id = "tap_race"
    name = "Gara di tap"
    summary = "Tocca il pulsante più veloce che puoi: il tuo animaletto corre!"
    rules = ("Tocca il pulsante sul telefono a raffica.",
             "Ogni tocco è un passo del tuo animaletto.",
             f"Vince chi arriva primo a {config.TAP_GOAL} passi, o chi è più avanti allo scadere.")

    def start(self, now):
        self.end = now + config.TAP_DURATION
        self.taps = {p: 0 for p in self.pids}
        self.finished = {}
        self.limiter = TapLimiter()

    def handle(self, pid, data, now):
        if data.get("a") != "tap" or pid in self.finished or now > self.end:
            return
        if not self.limiter.allow(pid, now):
            return
        self.acted.add(pid)
        self.taps[pid] += 1
        if self.taps[pid] >= config.TAP_GOAL:
            self.finished[pid] = now

    def tick(self, now):
        waiting = [p for p in self.waiting_for(self.pids) if p not in self.finished]
        if now >= self.end or (self.finished and not waiting):
            self.done = True

    def ranking(self):
        return group_by(self.pids, lambda p: (-self.finished.get(p, float("inf")), self.taps[p]))

    def score_text(self, pid):
        return f"{self.taps.get(pid, 0)} tocchi"

    def tv_state(self):
        return {"deadline": ms(self.end), "goal": config.TAP_GOAL,
                "taps": {p: self.taps[p] for p in self.pids}}

    def phone_state(self, pid):
        return {"deadline": ms(self.end), "goal": config.TAP_GOAL, "taps": self.taps.get(pid, 0)}
