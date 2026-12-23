import config
from minigames.base import Minigame, group_by


class HotPotato(Minigame):
    id = "hot_potato"
    name = "Patata bollente"
    summary = "Hai la bomba? Supera la prova e passala prima che esploda!"
    rules = ("Chi ha la bomba deve colpire 3 bersagli o fare una somma.",
             "Poi tocca il nome di chi la riceve.",
             "La miccia è segreta: chi ha la bomba quando esplode è fuori.",
             "Si va avanti finché resta un solo animaletto.")

    def start(self, now):
        self.order = []             # eliminati, dal primo all'ultimo
        self.limit = now + config.POTATO_LIMIT
        self.blasts = 0
        self.last_blast = None
        self.holder = None
        self._new_bomb(now)

    def _alive(self):
        return [p for p in self.pids if p not in self.order]

    def _new_bomb(self, now):
        alive = self._alive()
        fuse = config.POTATO_FUSE_CROWD if len(alive) > 4 else config.POTATO_FUSE_FEW
        self.fuse = now + self.rng.uniform(*fuse)
        self.pause = 0.0
        self._give(self.rng.choice(self.waiting_for(alive) or alive))

    def _give(self, pid):
        self.holder = pid
        self.passed_challenge = False
        self.serial = getattr(self, "serial", 0) + 1
        self._challenge()

    def _challenge(self):
        self.hits = 0
        if self.rng.random() < 0.5:
            spots = []
            while len(spots) < 3:
                spot = [self.rng.randint(12, 88), self.rng.randint(12, 88)]
                if all(abs(spot[0] - x) + abs(spot[1] - y) > 35 for x, y in spots):
                    spots.append(spot)
            self.challenge = {"type": "targets", "spots": spots}
        else:
            a, b = self.rng.randint(3, 12), self.rng.randint(3, 12)
            options = [a + b, a + b + self.rng.choice((1, 2)), a + b - self.rng.choice((1, 2))]
            self.rng.shuffle(options)
            self.challenge = {"type": "sum", "text": f"{a} + {b}", "options": options}
            self.answer = a + b

    def handle(self, pid, data, now):
        if pid != self.holder or self.pause or data.get("s") != self.serial:
            return
        action = data.get("a")
        kind = self.challenge["type"]
        if action == "hit" and kind == "targets" and not self.passed_challenge:
            if data.get("i") == self.hits:
                self.acted.add(pid)
                self.hits += 1
                self.passed_challenge = self.hits == 3
        elif action == "answer" and kind == "sum" and not self.passed_challenge:
            self.acted.add(pid)
            if data.get("v") == self.answer:
                self.passed_challenge = True
            else:
                self.serial += 1
                self._challenge()
        elif action == "pass" and self.passed_challenge:
            target = data.get("to")
            if type(target) is int and target != pid and target in self._alive():
                self._give(target)

    def tick(self, now):
        if self.done:
            return
        if now >= self.limit:
            self.done = True
        elif self.pause:
            if now >= self.pause:
                if len(self._alive()) <= 1:
                    self.done = True
                else:
                    self._new_bomb(now)
        elif now >= self.fuse:
            self.order.append(self.holder)
            self.blasts += 1
            self.last_blast, self.holder = self.holder, None
            self.pause = now + config.POTATO_PAUSE

    def remove_player(self, pid, now):
        had_bomb = pid == self.holder
        if pid in self.order:
            self.order.remove(pid)
        super().remove_player(pid, now)
        if had_bomb and not self.done:
            self._new_bomb(now)

    def inactive(self):
        return {p for p in self.pids if p not in self.acted and p not in self.connected}

    def ranking(self):
        place = {p: i for i, p in enumerate(self.order)}
        return group_by(self.pids, lambda p: place.get(p, len(self.pids)))

    def score_text(self, pid):
        return "saltato in aria" if pid in self.order else "salvo!"

    def tv_state(self):
        return {"holder": self.holder, "pids": self.pids, "out": self.order,
                "blasts": self.blasts, "blown": self.last_blast if self.pause else None}

    def phone_state(self, pid):
        state = {"holder": self.holder, "isOut": pid in self.order, "serial": self.serial,
                 "alive": self._alive(), "blasts": self.blasts}
        if pid == self.holder:
            state["passed"] = self.passed_challenge
            state["challenge"] = self.challenge
            state["hits"] = self.hits
        return state
