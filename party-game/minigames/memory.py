import config
from minigames.base import Minigame, group_by, ms

COLORS = 4


class Memory(Minigame):
    id = "memory"
    name = "Memoria"
    summary = "Ripeti la sequenza di colori: si allunga sempre di più."
    rules = ("Guarda la sequenza di colori (in TV e sul telefono).",
             "Poi ripetila toccando i colori nello stesso ordine.",
             "Ogni manche si aggiunge un colore: chi sbaglia è fuori.")

    def start(self, now):
        self.limit = now + config.MEMORY_LIMIT
        self.sequence = [self.rng.randrange(COLORS) for _ in range(config.MEMORY_START - 1)]
        self.failed = {}            # pid -> (manche superate, colori giusti nell'ultima)
        self.cleared = {p: 0 for p in self.pids}
        self.spent = {p: 0.0 for p in self.pids}
        self.round = 0
        self._next(now)

    def _alive(self):
        return [p for p in self.pids if p not in self.failed]

    def _next(self, now):
        self.round += 1
        self.sequence.append(self.rng.randrange(COLORS))
        self.stage = "show"
        self.show_start = now + 0.8
        self.until = self.show_start + len(self.sequence) * config.MEMORY_SHOW_STEP + 0.2
        self.progress = {p: 0 for p in self._alive()}

    def handle(self, pid, data, now):
        color = data.get("c")
        if self.stage != "input" or data.get("a") != "press" or pid not in self.progress \
                or pid in self.failed or type(color) is not int or not 0 <= color < COLORS:
            return
        done = self.progress[pid]
        if done >= len(self.sequence):
            return
        self.acted.add(pid)
        if color != self.sequence[done]:
            self.failed[pid] = (self.cleared[pid], done)
        else:
            self.progress[pid] = done + 1
            if done + 1 == len(self.sequence):
                self.cleared[pid] += 1
                self.spent[pid] += now - self.input_start
        self.tick(now)

    def tick(self, now):
        if self.done:
            return
        if self.stage == "show" and now >= self.until:
            self.stage, self.input_start = "input", now
            self.until = now + config.MEMORY_INPUT_BASE \
                + len(self.sequence) * config.MEMORY_INPUT_STEP
        elif self.stage == "input":
            waiting = [p for p in self.waiting_for(self._alive())
                       if self.progress.get(p, 0) < len(self.sequence)]
            if now >= self.until or not waiting:
                for pid in self._alive():
                    if self.progress.get(pid, 0) < len(self.sequence):
                        self.failed[pid] = (self.cleared[pid], self.progress.get(pid, 0))
                self.stage, self.until = "pause", now + config.MEMORY_PAUSE
        elif self.stage == "pause" and now >= self.until:
            if len(self._alive()) <= 1 or len(self.sequence) >= config.MEMORY_MAX \
                    or now >= self.limit:
                self.done = True
            else:
                self._next(now)

    def _score(self, pid):
        partial = self.failed[pid][1] if pid in self.failed else self.progress.get(pid, 0)
        return (self.cleared[pid], pid not in self.failed, partial, -round(self.spent[pid], 1))

    def ranking(self):
        return group_by(self.pids, self._score)

    def score_text(self, pid):
        longest = self.cleared[pid] + config.MEMORY_START - 1 if self.cleared[pid] else 0
        return f"sequenza di {longest}" if longest else "nessuna sequenza"

    def _state(self):
        state = {"stage": self.stage, "round": self.round, "length": len(self.sequence),
                 "deadline": ms(self.until) if self.stage == "input" else 0}
        if self.stage == "show":
            state.update(sequence=self.sequence, showStart=ms(self.show_start),
                         step=ms(config.MEMORY_SHOW_STEP))
        return state

    def tv_state(self):
        state = self._state()
        state.update(pids=self.pids, out=sorted(self.failed), progress=self.progress)
        return state

    def phone_state(self, pid):
        state = self._state()
        state.update(isOut=pid in self.failed, progress=self.progress.get(pid, 0))
        return state
