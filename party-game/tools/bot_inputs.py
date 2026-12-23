"""Come un bot gioca a ciascun minigioco: ritorna gli input da mandare."""


def mg_inputs(game_id, data, bot):
    return HANDLERS[game_id](data, bot, bot.memory, bot.rng)


def tap_race(data, bot, memory, rng):
    return [{"a": "tap"}] if rng.random() < 0.8 else []


def duel(data, bot, memory, rng):
    if data["done"] or bot.pid in data["times"] or bot.pid in data["early"]:
        return []
    if not data["green"]:
        return [{"a": "press", "early": True}] if rng.random() < 0.005 else []
    memory.setdefault("duel", 0)
    memory["duel"] += 1
    if memory["duel"] < 2:
        return []
    return [{"a": "press", "ms": 100}]


HANDLERS = {"tap_race": tap_race, "duel": duel}
