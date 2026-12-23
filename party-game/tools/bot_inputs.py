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


def reflex(data, bot, memory, rng):
    if data["isOut"] or data["stage"] == "pause" or memory.get("sent") == data["round"]:
        return []
    if data["stage"] == "wait":
        if rng.random() < 0.001:
            memory["sent"] = data["round"]
            return [{"a": "press", "r": data["round"], "early": True}]
        return []
    memory["seen"] = memory.get("seen", 0) + 1
    if memory["seen"] < 2 or rng.random() < 0.5:
        return []
    memory["sent"], memory["seen"] = data["round"], 0
    return [{"a": "press", "r": data["round"], "ms": 100}]


def quiz(data, bot, memory, rng):
    if data["stage"] != "ask" or data["mine"] is not None or rng.random() > 0.05:
        return []
    return [{"a": "answer", "q": data["q"], "c": rng.randrange(4)}]


def trap_doors(data, bot, memory, rng):
    if data["stage"] != "choose" or data["isOut"] or rng.random() > 0.1:
        return []
    return [{"a": "pick", "door": rng.randrange(data["doors"])}]


def hot_potato(data, bot, memory, rng):
    if data["holder"] != bot.pid or rng.random() > 0.3:
        return []
    serial = data["serial"]
    if data["passed"]:
        others = [p for p in data["alive"] if p != bot.pid]
        return [{"a": "pass", "to": rng.choice(others), "s": serial}] if others else []
    challenge = data["challenge"]
    if challenge["type"] == "targets":
        return [{"a": "hit", "i": data["hits"], "s": serial}]
    return [{"a": "answer", "v": rng.choice(challenge["options"]), "s": serial}]


def memory_game(data, bot, memory, rng):
    if data["stage"] == "show":
        memory["seq"] = data["sequence"]
        return []
    if data["stage"] != "input" or data["isOut"] or data["progress"] >= data["length"] \
            or rng.random() > 0.2:
        return []
    if "seq" not in memory or len(memory["seq"]) != data["length"] or rng.random() < 0.04:
        return [{"a": "press", "c": rng.randrange(4)}]
    return [{"a": "press", "c": memory["seq"][data["progress"]]}]


def tug_of_war(data, bot, memory, rng):
    return [{"a": "tap"}] if rng.random() < 0.7 else []


HANDLERS.update(reflex=reflex, quiz=quiz, trap_doors=trap_doors, hot_potato=hot_potato,
                memory=memory_game, tug_of_war=tug_of_war)
