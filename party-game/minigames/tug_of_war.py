import config
from minigames.base import Minigame, TapLimiter, group_by, ms


class TugOfWar(Minigame):
    id = "tug_of_war"
    name = "Tiro alla fune"
    summary = "Due squadre: tocca a raffica per tirare la fune dalla tua parte."
    rules = ("Venite divisi in due squadre.",
             "Tocca il pulsante a raffica per tirare la fune.",
             "Con squadre dispari conta la media di ognuna.",
             "Fra chi vince, chi ha tirato di più è primo.")

    def start(self, now):
        self.end = now + config.TUG_DURATION
        shuffled = list(self.pids)
        self.rng.shuffle(shuffled)
        self.team = {p: i % 2 for i, p in enumerate(shuffled)}
        self.taps = {p: 0 for p in self.pids}
        self.limiter = TapLimiter()

    def handle(self, pid, data, now):
        if data.get("a") == "tap" and now <= self.end and self.limiter.allow(pid, now):
            self.acted.add(pid)
            self.taps[pid] += 1

    def _average(self, side):
        members = [p for p in self.pids if self.team[p] == side]
        return sum(self.taps[p] for p in members) / len(members) if members else 0.0

    def pull(self):
        """Positivo se sta vincendo la squadra 0."""
        return self._average(0) - self._average(1)

    def tick(self, now):
        if now >= self.end or abs(self.pull()) >= config.TUG_WIN_DIFF:
            self.done = True

    def _winner(self):
        pull = self.pull()
        return None if abs(pull) < 1e-9 else 0 if pull > 0 else 1

    def ranking(self):
        winner = self._winner()
        return group_by(self.pids, lambda p: (self.team[p] == winner, self.taps[p]))

    def score_text(self, pid):
        winner = self._winner()
        result = "pareggio" if winner is None else \
            "squadra vincente" if self.team[pid] == winner else "squadra sconfitta"
        return f"{result}, {self.taps[pid]} tocchi"

    def tv_state(self):
        return {"deadline": ms(self.end), "pull": round(self.pull(), 2),
                "goal": config.TUG_WIN_DIFF, "teams": self.team, "taps": self.taps}

    def phone_state(self, pid):
        return {"deadline": ms(self.end), "team": self.team.get(pid),
                "taps": self.taps.get(pid, 0)}
