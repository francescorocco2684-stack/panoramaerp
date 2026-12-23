import config
from minigames.base import Minigame, group_by, ms
from minigames.data.prices_it import ITEMS


class PriceGuess(Minigame):
    id = "price_guess"
    name = "Prezzo giusto"
    summary = "Quanto costa? Vince chi si avvicina di più."
    rules = (f"Vedete {config.PRICE_ITEMS} oggetti, uno alla volta.",
             "Scrivete sul telefono quanto costano, in euro.",
             "Conta quanto ci andate vicino.")

    used = set()

    def start(self, now):
        fresh = [i for i in range(len(ITEMS)) if i not in PriceGuess.used]
        if len(fresh) < config.PRICE_ITEMS:
            PriceGuess.used.clear()
            fresh = list(range(len(ITEMS)))
        picks = self.rng.sample(fresh, config.PRICE_ITEMS)
        PriceGuess.used.update(picks)
        self.items = [ITEMS[i] for i in picks]
        self.error = {p: 0.0 for p in self.pids}
        self.index = -1
        self._next(now)

    def _next(self, now):
        self.index += 1
        self.stage = "ask"
        self.until = now + config.PRICE_TIME
        self.guesses = {}

    def handle(self, pid, data, now):
        value = data.get("v")
        if self.stage != "ask" or data.get("a") != "price" or data.get("q") != self.index \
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
                price = self.items[self.index][2]
                for pid in self.pids:
                    guess = self.guesses.get(pid)
                    self.error[pid] += 1.0 if guess is None else min(1.0, abs(guess - price) / price)
                self.stage, self.until = "reveal", now + config.PRICE_REVEAL
        elif now >= self.until:
            if self.index + 1 >= len(self.items):
                self.done = True
            else:
                self._next(now)

    def ranking(self):
        return group_by(self.pids, lambda p: -round(self.error[p], 4))

    def score_text(self, pid):
        return f"scarto medio {round(100 * self.error[pid] / max(1, self.index + 1))}%"

    def _state(self):
        icon, name, price = self.items[self.index]
        return {"stage": self.stage, "q": self.index, "total": len(self.items), "icon": icon,
                "name": name, "price": price if self.stage == "reveal" else None,
                "deadline": ms(self.until) if self.stage == "ask" else 0}

    def tv_state(self):
        state = self._state()
        state.update(pids=self.pids, answered=sorted(self.guesses),
                     guesses=self.guesses if self.stage == "reveal" else {})
        return state

    def phone_state(self, pid):
        state = self._state()
        state["mine"] = self.guesses.get(pid)
        return state
