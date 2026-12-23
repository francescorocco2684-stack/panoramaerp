"""Elenco dei minigiochi: per aggiungerne uno basta un modulo (più il suo
file in web/js/mg/) e una riga qui."""
from minigames.tap_race import TapRace

REGISTRY = {cls.id: cls for cls in (TapRace,)}


class Bag:
    """Estrazione casuale senza ripetizioni finché non sono usciti tutti."""

    def __init__(self, rng, order=None, registry=None):
        self.rng = rng
        self.registry = registry or REGISTRY
        self.order = [i for i in (order or []) if i in self.registry]
        self.turn = 0
        self.left = []

    def draw(self, players):
        if self.order:
            self.turn += 1
            return self.registry[self.order[(self.turn - 1) % len(self.order)]]
        eligible = [i for i in self.left if self.registry[i].min_players <= players]
        if not eligible:
            self.left = [i for i, c in self.registry.items() if c.min_players <= players]
            eligible = self.left
        choice = self.rng.choice(eligible)
        self.left.remove(choice)
        return self.registry[choice]
