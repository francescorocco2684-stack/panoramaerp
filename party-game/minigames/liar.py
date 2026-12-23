import config
from minigames.base import Minigame, group_by, ms
from minigames.data.liar_it import QUESTIONS
from minigames.text import clean, matches, normalize


class Liar(Minigame):
    id = "liar"
    name = "Bugiardo"
    summary = "Inventa una risposta falsa credibile, poi scova quella vera."
    rules = ("Leggete una domanda strana.",
             "Ognuno scrive una risposta FALSA ma credibile.",
             "Poi si vota quella vera.",
             "Punti se indovini e se qualcuno casca nella tua bugia.")
    min_players = 3

    used = set()

    def start(self, now):
        fresh = [i for i in range(len(QUESTIONS)) if i not in Liar.used]
        if len(fresh) < config.LIAR_ROUNDS:
            Liar.used.clear()
            fresh = list(range(len(QUESTIONS)))
        picks = self.rng.sample(fresh, config.LIAR_ROUNDS)
        Liar.used.update(picks)
        self.questions = [QUESTIONS[i] for i in picks]
        self.points = {p: 0 for p in self.pids}
        self.index = -1
        self._next(now)

    def _next(self, now):
        self.index += 1
        self.stage = "write"
        self.until = now + config.LIAR_WRITE_TIME
        self.lies = {}
        self.rejected = {}          # pid -> quante risposte vere ha provato a scrivere
        self.options = []
        self.votes = {}

    def handle(self, pid, data, now):
        action = data.get("a")
        truth = self.questions[self.index][1]
        if action == "lie" and self.stage == "write" and pid not in self.lies:
            text = clean(data.get("text"), 40)
            if not normalize(text):
                return
            if matches(text, truth):
                self.rejected[pid] = self.rejected.get(pid, 0) + 1
                return
            self.acted.add(pid)
            self.lies[pid] = text
        elif action == "vote" and self.stage == "vote" and pid not in self.votes:
            i = data.get("i")
            if type(i) is not int or not 0 <= i < len(self.options) \
                    or pid in self.options[i]["by"]:
                return
            self.acted.add(pid)
            self.votes[pid] = i
        else:
            return
        self.tick(now)

    def _open_vote(self, now):
        merged = {}
        for pid, text in self.lies.items():
            entry = merged.setdefault(normalize(text), {"text": text, "by": [], "true": False})
            entry["by"].append(pid)
        truth = self.questions[self.index][1]
        self.options = [*merged.values(), {"text": truth, "by": [], "true": True}]
        self.rng.shuffle(self.options)
        self.stage, self.until = "vote", now + config.LIAR_VOTE_TIME

    def _reveal(self, now):
        for voter, i in self.votes.items():
            option = self.options[i]
            if option["true"]:
                if voter in self.points:
                    self.points[voter] += config.LIAR_TRUTH_POINTS
            else:
                for author in option["by"]:
                    if author in self.points:
                        self.points[author] += config.LIAR_FOOL_POINTS
        self.stage, self.until = "reveal", now + config.LIAR_REVEAL

    def tick(self, now):
        if self.done:
            return
        waiting = self.waiting_for(self.pids)
        if self.stage == "write":
            if now >= self.until or (waiting and all(p in self.lies for p in waiting)):
                self._open_vote(now)
        elif self.stage == "vote":
            if now >= self.until or (waiting and all(p in self.votes for p in waiting)):
                self._reveal(now)
        elif now >= self.until:
            if self.index + 1 >= len(self.questions):
                self.done = True
            else:
                self._next(now)

    def ranking(self):
        return group_by(self.pids, lambda p: self.points[p])

    def score_text(self, pid):
        return f"{self.points[pid]} punti"

    def _state(self):
        return {"stage": self.stage, "q": self.index, "total": len(self.questions),
                "text": self.questions[self.index][0],
                "deadline": ms(self.until) if self.stage != "reveal" else 0}

    def tv_state(self):
        state = self._state()
        done = self.lies if self.stage == "write" else self.votes
        state.update(pids=self.pids, points=self.points, answered=sorted(done))
        if self.stage == "vote":
            state["options"] = [{"text": o["text"]} for o in self.options]
        elif self.stage == "reveal":
            state["options"] = [dict(o, voters=[p for p, i in self.votes.items() if i == n])
                                for n, o in enumerate(self.options)]
        return state

    def phone_state(self, pid):
        state = self._state()
        state.update(mine=self.lies.get(pid), rejected=self.rejected.get(pid, 0),
                     points=self.points.get(pid, 0))
        if self.stage != "write":
            state["options"] = [{"text": o["text"], "own": pid in o["by"],
                                 "true": o["true"] and self.stage == "reveal"}
                                for o in self.options]
            state["vote"] = self.votes.get(pid)
        return state
