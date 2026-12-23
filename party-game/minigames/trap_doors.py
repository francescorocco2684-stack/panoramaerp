import config
from minigames.base import Minigame, group_by, ms


class TrapDoors(Minigame):
    id = "trap_doors"
    name = "Porte trappola"
    summary = "Scegli in segreto una porta: alcune nascondono una trappola."
    rules = ("A ogni turno scegli una porta sul telefono.",
             "Dietro alcune porte c'è una trappola: chi le sceglie è fuori.",
             "Le trappole aumentano: vince l'ultimo rimasto.")

    def start(self, now):
        self.round = 0
        self.fallen = {}            # pid -> manche in cui è caduto
        self._next(now)

    def _alive(self):
        return [p for p in self.pids if p not in self.fallen]

    def _next(self, now):
        self.round += 1
        self.stage = "choose"
        self.doors = 3 if len(self._alive()) <= 4 else 4
        self.picks = {}
        self.traps = []
        self.until = now + config.DOORS_TIME

    def handle(self, pid, data, now):
        door = data.get("door")
        if self.stage != "choose" or data.get("a") != "pick" or pid in self.fallen \
                or type(door) is not int or not 0 <= door < self.doors:
            return
        self.acted.add(pid)
        self.picks[pid] = door
        self.tick(now)

    def _reveal(self, now):
        alive = self._alive()
        for pid in alive:
            self.picks.setdefault(pid, self.rng.randrange(self.doors))
        count = min(self.doors - 1, 1 + (self.round - 1) // 2)
        traps = self.rng.sample(range(self.doors), count)
        if all(self.picks[p] in traps for p in alive):
            # nessuno resterebbe in piedi: almeno una porta scelta si salva
            safe = self.rng.choice([self.picks[p] for p in alive])
            others = [d for d in range(self.doors) if d != safe]
            traps = self.rng.sample(others, count)
        self.traps = sorted(traps)
        for pid in alive:
            if self.picks[pid] in traps:
                self.fallen[pid] = self.round
        self.stage, self.until = "reveal", now + config.DOORS_REVEAL

    def tick(self, now):
        if self.done:
            return
        if self.stage == "choose":
            waiting = self.waiting_for(self._alive())
            if now >= self.until or (waiting and all(p in self.picks for p in waiting)):
                self._reveal(now)
        elif now >= self.until:
            if len(self._alive()) <= 1 or self.round >= config.DOORS_MAX_ROUNDS:
                self.done = True
            else:
                self._next(now)

    def ranking(self):
        return group_by(self.pids, lambda p: self.fallen.get(p, self.round + 1))

    def score_text(self, pid):
        if pid not in self.fallen:
            return "sopravvissuto"
        return f"caduto alla porta {self.fallen[pid]}"

    def tv_state(self):
        reveal = self.stage == "reveal"
        return {"deadline": ms(self.until) if not reveal else 0, "stage": self.stage,
                "round": self.round, "doors": self.doors, "traps": self.traps,
                "picks": self.picks if reveal else {}, "picked": sorted(self.picks),
                "alive": self._alive(), "pids": self.pids,
                "justFell": [p for p, r in self.fallen.items() if reveal and r == self.round]}

    def phone_state(self, pid):
        return {"deadline": ms(self.until) if self.stage == "choose" else 0, "stage": self.stage,
                "round": self.round, "doors": self.doors, "traps": self.traps,
                "mine": self.picks.get(pid), "isOut": pid in self.fallen}
