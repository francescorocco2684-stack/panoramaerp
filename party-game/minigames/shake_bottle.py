import config
from minigames.base import Minigame, TapLimiter, group_by, ms


class ShakeBottle(Minigame):
    id = "shake_bottle"
    name = "Scuoti la bottiglia"
    summary = "Scuoti il telefono (o sfrega lo schermo) finché il tappo salta!"
    rules = ("Scuoti il telefono, o sfrega forte lo schermo col dito.",
             "La pressione nella tua bottiglia sale.",
             "Vince chi fa saltare il tappo per primo.")
    motion = True

    def start(self, now):
        self.end = now + config.BOTTLE_DURATION
        self.begin = now
        self.pressure = {p: 0.0 for p in self.pids}
        self.finished = {}
        self.limiter = TapLimiter(rate=config.BOTTLE_MAX_RATE, burst=5)

    def handle(self, pid, data, now):
        amount = data.get("n")
        if data.get("a") != "shake" or pid in self.finished or now > self.end \
                or type(amount) not in (int, float) or not 0 < amount <= 3:
            return
        if not self.limiter.allow(pid, now, amount):
            return
        self.acted.add(pid)
        self.pressure[pid] = min(config.BOTTLE_GOAL, self.pressure[pid] + amount)
        if self.pressure[pid] >= config.BOTTLE_GOAL:
            self.finished[pid] = now - self.begin

    def tick(self, now):
        waiting = [p for p in self.waiting_for(self.pids) if p not in self.finished]
        if now >= self.end or (self.finished and not waiting):
            self.done = True

    def ranking(self):
        return group_by(self.pids,
                        lambda p: (-self.finished.get(p, float("inf")), self.pressure[p]))

    def score_text(self, pid):
        if pid in self.finished:
            return f"tappo saltato in {self.finished[pid]:.1f} s"
        return f"pressione {round(100 * self.pressure[pid] / config.BOTTLE_GOAL)}%"

    def tv_state(self):
        return {"deadline": ms(self.end), "goal": config.BOTTLE_GOAL, "pids": self.pids,
                "pressure": {p: round(v, 1) for p, v in self.pressure.items()},
                "finished": sorted(self.finished)}

    def phone_state(self, pid):
        return {"deadline": ms(self.end), "goal": config.BOTTLE_GOAL,
                "pressure": round(self.pressure.get(pid, 0), 1)}
