"""Elenco dei minigiochi: per aggiungerne uno basta un modulo (più il suo
file in web/js/mg/) e una riga qui."""
from minigames.dragon import Dragon
from minigames.draw_guess import DrawGuess
from minigames.hot_potato import HotPotato
from minigames.liar import Liar
from minigames.memory import Memory
from minigames.price_guess import PriceGuess
from minigames.quiz import Quiz
from minigames.reflex import Reflex
from minigames.shake_bottle import ShakeBottle
from minigames.tap_race import TapRace
from minigames.tilt_ball import TiltBall
from minigames.trap_doors import TrapDoors
from minigames.tug_of_war import TugOfWar

REGISTRY = {cls.id: cls for cls in (
    TapRace, Reflex, TiltBall, Quiz, TrapDoors, HotPotato, DrawGuess, Memory, TugOfWar,
    ShakeBottle, Dragon, PriceGuess, Liar)}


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
