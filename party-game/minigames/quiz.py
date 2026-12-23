import config
from minigames.base import Minigame, group_by, ms
from minigames.data.quiz_it import QUESTIONS


class Quiz(Minigame):
    id = "quiz"
    name = "Quiz lampo"
    summary = "Domande a risposta multipla: conta essere giusti e veloci."
    rules = (f"{config.QUIZ_QUESTIONS} domande con quattro risposte.",
             "Rispondi dal telefono: hai una sola possibilità.",
             "Risposta giusta: 100 punti, più un premio per la velocità.")

    used = set()                     # domande già viste in questa serata

    def start(self, now):
        fresh = [i for i in range(len(QUESTIONS)) if i not in Quiz.used]
        if len(fresh) < config.QUIZ_QUESTIONS:
            Quiz.used.clear()
            fresh = list(range(len(QUESTIONS)))
        picks = self.rng.sample(fresh, config.QUIZ_QUESTIONS)
        Quiz.used.update(picks)
        self.questions = []
        for i in picks:
            text, right, *wrong = QUESTIONS[i]
            options = [right, *wrong]
            self.rng.shuffle(options)
            self.questions.append((text, options, options.index(right)))
        self.points = {p: 0 for p in self.pids}
        self.correct = {p: 0 for p in self.pids}
        self.index = -1
        self._next(now)

    def _next(self, now):
        self.index += 1
        self.stage = "ask"
        self.started = now
        self.until = now + config.QUIZ_TIME
        self.answers = {}           # pid -> (scelta, istante)

    def handle(self, pid, data, now):
        choice = data.get("c")
        if self.stage != "ask" or data.get("a") != "answer" or data.get("q") != self.index \
                or pid in self.answers or type(choice) is not int or not 0 <= choice < 4:
            return
        self.acted.add(pid)
        self.answers[pid] = (choice, now)
        self.tick(now)

    def tick(self, now):
        if self.done:
            return
        if self.stage == "ask":
            waiting = self.waiting_for(self.pids)
            if now >= self.until or (waiting and all(p in self.answers for p in waiting)):
                right = self.questions[self.index][2]
                for pid, (choice, at) in self.answers.items():
                    if choice == right and pid in self.points:
                        speed = max(0.0, 1 - (at - self.started) / config.QUIZ_TIME)
                        self.points[pid] += 100 + round(100 * speed)
                        self.correct[pid] += 1
                self.stage, self.until = "reveal", now + config.QUIZ_REVEAL
        elif now >= self.until:
            if self.index + 1 >= len(self.questions):
                self.done = True
            else:
                self._next(now)

    def ranking(self):
        return group_by(self.pids, lambda p: self.points[p])

    def score_text(self, pid):
        return f"{self.points[pid]} punti ({self.correct[pid]} giuste)"

    def _state(self):
        text, options, right = self.questions[self.index]
        return {"stage": self.stage, "q": self.index, "total": len(self.questions),
                "text": text, "options": options,
                "right": right if self.stage == "reveal" else None,
                "deadline": ms(self.until) if self.stage == "ask" else 0}

    def tv_state(self):
        state = self._state()
        state.update(pids=self.pids, answered=sorted(self.answers), points=self.points,
                     picks={p: a[0] for p, a in self.answers.items()}
                     if self.stage == "reveal" else {})
        return state

    def phone_state(self, pid):
        state = self._state()
        mine = self.answers.get(pid)
        state.update(mine=mine[0] if mine else None, points=self.points.get(pid, 0))
        return state
