"""Prove a tocco da superare sul telefono, separate dai minigiochi che le usano.

Una prova nasce con un generatore casuale, riceve i messaggi del telefono con `handle`
(che dice se il messaggio ha fatto avanzare la prova), sa se è superata (`passed`) e
cosa mostrare (`view`). La grafica sta in web/js/mg/challenge_<kind>.js.
Per aggiungerne una basta una classe così, elencata in CHALLENGES.
"""


class Targets:
    """Colpire, uno alla volta, 3 bersagli in punti casuali dello schermo."""

    kind = "targets"
    count = 3

    def __init__(self, rng):
        self.hits = 0
        self.spots = []             # posizioni in percentuale dell'area
        while len(self.spots) < self.count:
            spot = [rng.randint(12, 88), rng.randint(12, 88)]
            if all(abs(spot[0] - x) + abs(spot[1] - y) > 35 for x, y in self.spots):
                self.spots.append(spot)

    @property
    def passed(self):
        return self.hits >= self.count

    def handle(self, data):
        if self.passed or data.get("a") != "hit" or data.get("i") != self.hits:
            return False
        self.hits += 1
        return True

    def view(self):
        return {"kind": self.kind, "spots": self.spots, "hits": self.hits}


CHALLENGES = (Targets,)
