"""Impostazioni della partita: predefiniti, scelte possibili e controlli."""
import config
from game.items import ITEMS
from minigames import REGISTRY

NUMBERS = {
    "maxHp": config.HP_CHOICES,
    "startCoins": config.START_COIN_CHOICES,
    "chestCost": config.CHEST_COST_CHOICES,
    "turnTimeout": config.TURN_TIMEOUT_CHOICES,
}


def defaults():
    return {"mode": "rounds", "target": config.DEFAULT_ROUNDS,
            "minigames": list(REGISTRY), "noMotion": False, "items": list(ITEMS),
            "maxHp": config.MAX_HP, "startCoins": config.START_COINS,
            "chestCost": config.TROPHY_COST, "turnTimeout": config.TURN_TIMEOUT, "sound": True}


def catalog():
    return {"rounds": config.ROUND_CHOICES, "trophies": config.TROPHY_CHOICES, **NUMBERS,
            "minigames": [{"id": i, "name": c.name, "motion": c.motion, "min": c.min_players}
                          for i, c in REGISTRY.items()],
            "items": [{"id": i, "name": v["name"], "icon": v["icon"]} for i, v in ITEMS.items()]}


def active_minigames(settings):
    return [i for i in settings["minigames"]
            if i in REGISTRY and not (settings["noMotion"] and REGISTRY[i].motion)]


def playable(settings, players):
    return any(REGISTRY[i].min_players <= players for i in active_minigames(settings))


def _subset(value, known):
    if not isinstance(value, list) or len(value) > 100 \
            or not all(isinstance(v, str) and v in known for v in value):
        return None
    return [k for k in known if k in value]


def apply(current, patch):
    """Ritorna le impostazioni aggiornate; i valori non validi vengono ignorati."""
    if not isinstance(patch, dict):
        return current
    new = dict(current)
    mode = patch.get("mode", new["mode"])
    target = patch.get("target")
    choices = {"rounds": config.ROUND_CHOICES, "trophies": config.TROPHY_CHOICES}
    if mode in ("rounds", "trophies"):
        if type(target) is int and target in choices[mode]:
            new["mode"], new["target"] = mode, target
        elif mode != new["mode"]:
            new["mode"] = mode
            new["target"] = config.DEFAULT_ROUNDS if mode == "rounds" else config.DEFAULT_TROPHIES
    for key, allowed in NUMBERS.items():
        value = patch.get(key)
        if type(value) is int and value in allowed:
            new[key] = value
    for key in ("noMotion", "sound"):
        if type(patch.get(key)) is bool:
            new[key] = patch[key]
    if "items" in patch:
        items = _subset(patch["items"], ITEMS)
        if items is not None:
            new["items"] = items
    if "minigames" in patch:
        chosen = _subset(patch["minigames"], REGISTRY)
        if chosen is not None:
            new["minigames"] = chosen
    # almeno un minigioco deve restare attivo
    if not active_minigames(new):
        new["minigames"], new["noMotion"] = current["minigames"], current["noMotion"]
    return new
