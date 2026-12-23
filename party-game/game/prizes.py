"""Premi dei minigiochi: quanti, quante monete e quale oggetto."""
import config


def prize_places(players):
    for limit, places in config.PRIZE_PLACES:
        if players <= limit:
            return places
    return config.PRIZE_PLACES[-1][1]


def placements(groups, players):
    """Da una classifica a gruppi di pari merito ai premiati: [(pid, posizione)].

    I pari merito prendono tutti il premio della posizione condivisa e le
    posizioni successive scalano (1°, 1°, 3°).
    """
    places, rank, out = prize_places(players), 1, []
    for group in groups:
        if rank > places:
            break
        out += [(pid, rank) for pid in group]
        rank += len(group)
    return out


def item_weights(rank, places):
    t = (rank - 1) / (places - 1) if places > 1 else 0.0
    weights = {
        item: config.ITEM_WEIGHTS_FIRST[item] * (1 - t) + config.ITEM_WEIGHTS_LAST[item] * t
        for item in config.ITEM_WEIGHTS_FIRST
    }
    if rank == 1:
        weights["tornado"] = 0
    return weights


def draw_item(rng, rank, places, enabled=None):
    """Un oggetto fra quelli attivi, o None se non ce ne sono."""
    weights = {i: w for i, w in item_weights(rank, places).items()
               if enabled is None or i in enabled}
    if rank == 1 and not any(weights.values()):
        weights = {i: 1 for i in weights if i != "tornado"}
    if not any(weights.values()):
        return None
    return rng.choices(list(weights), weights=list(weights.values()))[0]
