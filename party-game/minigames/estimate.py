import config
from minigames.base import Minigame, group_by, ms
from minigames.data.estimates_it import QUESTIONS


def precision(guess, answer):
    """Da 0 a 1: la metà e il doppio valgono uguale (0,5); senza risposta 0."""
    if not guess:
        return 0.0
    return min(guess, answer) / max(guess, answer)


class Estimate(Minigame):
    id = "estimate"
    name = "Stima giusta"
    summary = "Quanto è alto? Quanto dista? Vince chi si avvicina di più."
    rules = (f"{config.ESTIMATE_QUESTIONS} domande con un numero come risposta.",
             "Non serve saperlo: scrivete sul telefono la vostra stima.",
             "Più vi avvicinate, più precisione fate. Vince la media migliore.")

    used = set()

    def start(self, now):
        fresh = [i for i in range(len(QUESTIONS)) if i not in Estimate.used]
        if len(fresh) < config.ESTIMATE_QUESTIONS:
            Estimate.used.clear()
            fresh = list(range(len(QUESTIONS)))
        picks = self.rng.sample(fresh, config.ESTIMATE_QUESTIONS)
        Estimate.used.update(picks)
        self.items = [QUESTIONS[i] for i in picks]
        self.total = {p: 0.0 for p in self.pids}
        self.index = -1
        self._next(now)

    def _next(self, now):
        self.index += 1
        self.stage = "ask"
        self.until = now + config.ESTIMATE_TIME
        self.guesses = {}

    def handle(self, pid, data, now):
        value = data.get("v")
        if self.stage != "ask" or data.get("a") != "guess" or data.get("q") != self.index \
                or pid in self.guesses or type(value) not in (int, float) \
                or not 0 <= value <= 10_000_000:
            return
        self.acted.add(pid)
        self.guesses[pid] = round(float(value), 2)
        self.tick(now)

    def tick(self, now):
        if self.done:
            return
        if self.stage == "ask":
            waiting = self.waiting_for(self.pids)
            if now >= self.until or (waiting and all(p in self.guesses for p in waiting)):
                answer = self.items[self.index][2]
                for pid in self.pids:
                    self.total[pid] += precision(self.guesses.get(pid), answer)
                self.stage, self.until = "reveal", now + config.ESTIMATE_REVEAL
        elif now >= self.until:
            if self.index + 1 >= len(self.items):
                self.done = True
            else:
                self._next(now)

    def ranking(self):
        return group_by(self.pids, lambda p: round(self.total[p], 4))

    def score_text(self, pid):
        return f"precisione {round(100 * self.total[pid] / len(self.items))}%"

    def _state(self):
        icon, question, answer, unit = self.items[self.index]
        return {"stage": self.stage, "q": self.index, "total": len(self.items), "icon": icon,
                "question": question, "unit": unit,
                "answer": answer if self.stage == "reveal" else None,
                "deadline": ms(self.until) if self.stage == "ask" else 0}

    def tv_state(self):
        state = self._state()
        state.update(pids=self.pids,
                     order=sorted(self.pids, key=lambda p: -precision(self.guesses.get(p), self.items[self.index][2]))
                     if self.stage == "reveal" else self.pids,
                     answered=sorted(self.guesses),
                     guesses=self.guesses if self.stage == "reveal" else {})
        return state

    def phone_state(self, pid):
        state = self._state()
        state["mine"] = self.guesses.get(pid)
        return state
