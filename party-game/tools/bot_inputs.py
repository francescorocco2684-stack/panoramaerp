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
    if memory.get("seen") != serial:
        memory["seen"] = serial
        return [{"a": "seen", "s": serial}]
    return [{"a": "hit", "i": data["challenge"]["hits"], "s": serial}]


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


def tilt_ball(data, bot, memory, rng):
    """Il bot segue il labirinto verso l'uscita (con un po' di rumore)."""
    if data["done"] or rng.random() > 0.3:
        return []
    cols, rows, cells = data["cols"], data["rows"], data["maze"]
    if "dist" not in memory:
        dist, queue = {(cols - 1, rows - 1): 0}, [(cols - 1, rows - 1)]
        for x, y in queue:
            for wall, dx, dy in ((1, 0, -1), (2, 1, 0), (4, 0, 1), (8, -1, 0)):
                if not cells[y * cols + x] & wall and (x + dx, y + dy) not in dist:
                    dist[(x + dx, y + dy)] = dist[(x, y)] + 1
                    queue.append((x + dx, y + dy))
        memory["dist"] = dist
    x, y = int(data["x"]), int(data["y"])
    best = (x, y)
    for wall, dx, dy in ((1, 0, -1), (2, 1, 0), (4, 0, 1), (8, -1, 0)):
        if not cells[y * cols + x] & wall and memory["dist"][(x + dx, y + dy)] < memory["dist"][best]:
            best = (x + dx, y + dy)
    tx, ty = best[0] + 0.5 - data["x"], best[1] + 0.5 - data["y"]
    return [{"a": "tilt", "x": max(-1, min(1, tx * 1.5 + rng.uniform(-.2, .2))),
             "y": max(-1, min(1, ty * 1.5 + rng.uniform(-.2, .2)))}]


def draw_guess(data, bot, memory, rng):
    if data["drawer"] == bot.pid:
        if data["stage"] == "choose" and rng.random() < 0.1:
            return [{"a": "choose", "i": rng.randrange(3)}]
        if data["stage"] == "draw" and rng.random() < 0.2:
            pts = [[rng.randrange(1001), rng.randrange(1001)] for _ in range(5)]
            return [{"a": "stroke", "pts": pts, "new": rng.random() < 0.3,
                     "c": rng.randrange(8), "w": rng.randrange(3)}]
        return []
    if data["stage"] == "draw" and data.get("mine") is None and rng.random() < 0.03:
        # per indovinare i bot sbirciano la TV, che nel loro caso è il vocabolario
        from minigames.data.words_it import WORDS
        return [{"a": "guess", "text": rng.choice(WORDS)}]
    return []


def shake_bottle(data, bot, memory, rng):
    return [{"a": "shake", "n": rng.uniform(0.5, 2)}] if rng.random() < 0.5 else []


def dragon(data, bot, memory, rng):
    return [{"a": "tap"}] if data["hp"] and rng.random() < 0.4 else []


def price_guess(data, bot, memory, rng):
    if data["stage"] != "ask" or data["mine"] is not None or rng.random() > 0.05:
        return []
    return [{"a": "price", "q": data["q"], "v": rng.choice((1, 5, 20, 100, 500))}]


def liar(data, bot, memory, rng):
    if data["stage"] == "write" and data["mine"] is None and rng.random() < 0.05:
        return [{"a": "lie", "text": rng.choice(("boh", "sette", "il tonno", f"bugia {bot.pid}"))}]
    if data["stage"] == "vote" and data["vote"] is None and rng.random() < 0.05:
        choices = [i for i, o in enumerate(data["options"]) if not o["own"]]
        return [{"a": "vote", "i": rng.choice(choices)}]
    return []


HANDLERS.update(tilt_ball=tilt_ball, draw_guess=draw_guess, shake_bottle=shake_bottle,
                dragon=dragon, price_guess=price_guess, liar=liar)
