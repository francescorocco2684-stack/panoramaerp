"""I 15 oggetti. `target` dice cosa va scelto quando si usa: player, square, value o niente."""
import config


def _item(name, icon, desc, target=None, hostile=False):
    return {"name": name, "icon": icon, "desc": desc, "target": target, "hostile": hostile}


ITEMS = {
    "trap": _item("Trappola", "🪤", f"Piazzala su una casella: chi ci passa o ci finisce perde {config.TRAP_DAMAGE} HP, poi sparisce.", "square"),
    "ice": _item("Ghiaccio", "🧊", "Un avversario salta il prossimo turno.", "player", True),
    "magnet": _item("Calamita", "🧲", f"Rubi {config.MAGNET_COINS} monete a un avversario.", "player", True),
    "rocket": _item("Razzo", "🚀", f"Dopo il lancio avanzi di {config.ROCKET_BONUS} caselle in più."),
    "swap": _item("Scambio", "🔄", "Scambi la tua posizione con quella di un giocatore.", "player", True),
    "chest_teleport": _item("Teletrasporto del forziere", "🌀", "Il forziere salta in un punto a caso."),
    "double_die": _item("Dado doppio", "🎲", "Lanci due dadi e sommi i risultati."),
    "shield": _item("Scudo", "🛡️", "Annulla il prossimo oggetto usato contro di te."),
    "potion": _item("Pozione", "🧪", f"Recuperi {config.POTION_HEAL} HP."),
    "bomb": _item("Bomba", "💣", f"{config.BOMB_DAMAGE} HP di danno a un avversario, {config.BOMB_SPLASH} a chi gli sta vicino (anche tu).", "player", True),
    "ghost": _item("Fantasma", "👻", "Fino al tuo prossimo turno sei intoccabile e attraversi le trappole."),
    "thief": _item("Ladro di oggetti", "🦝", "Rubi un oggetto a caso a un avversario.", "player", True),
    "tornado": _item("Tornado", "🌪️", "Rimescola le posizioni di tutti."),
    "rigged_die": _item("Dado truccato", "🎯", "Scegli tu il risultato del dado, da 1 a 6.", "value"),
    "curse": _item("Maledizione", "💀", f"Per {config.CURSE_TURNS} turni il bersaglio si muove all'indietro.", "player", True),
}
