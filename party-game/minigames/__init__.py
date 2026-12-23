"""Elenco dei minigiochi: per aggiungerne uno basta un modulo (più il suo
file in web/js/mg/) e una riga qui."""
from minigames.hot_potato import HotPotato
from minigames.memory import Memory
from minigames.quiz import Quiz
from minigames.reflex import Reflex
from minigames.tap_race import TapRace
from minigames.trap_doors import TrapDoors
from minigames.tug_of_war import TugOfWar

REGISTRY = {cls.id: cls for cls in (
    TapRace, Reflex, Quiz, TrapDoors, HotPotato, Memory, TugOfWar)}


class Bag:
    """Estrazione casuale senza ripetizioni finché non sono usciti tutti."""

    def __init__(self, rng, order=None, enabled=None):
        self.rng = rng
        self.registry = {i: c for i, c in REGISTRY.items() if enabled is None or i in enabled}
        self.order = [i for i in (order or []) if i in self.registry]
        self.turn = 0
        self.left = []

    def draw(self, players):
        if self.order:
            self.turn += 1
            return self.registry[self.order[(self.turn - 1) % len(self.order)]]
        if not any(c.min_players <= players for c in self.registry.values()):
            self.registry = dict(REGISTRY)    # sono rimasti troppo pochi per quelli scelti
        eligible = [i for i in self.left
                    if i in self.registry and self.registry[i].min_players <= players]
        if not eligible:
            self.left = [i for i, c in self.registry.items() if c.min_players <= players]
            eligible = self.left
        choice = self.rng.choice(eligible)
        self.left.remove(choice)
        return self.registry[choice]
