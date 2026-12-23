from game.engine import Game
from game.items import ITEMS
from minigames import REGISTRY
from server import settings
from test_room import join, make_room


def test_defaults_are_ready_to_start():
    s = settings.defaults()
    assert s["minigames"] == list(REGISTRY) and s["items"] == list(ITEMS)
    assert settings.playable(s, 2)


def test_invalid_values_are_ignored():
    base = settings.defaults()
    for patch in (None, [], {"mode": "boh"}, {"target": 11}, {"maxHp": 31}, {"maxHp": True},
                  {"startCoins": "5"}, {"sound": 1}, {"items": ["nope"]}, {"items": "trap"},
                  {"minigames": []}, {"minigames": [1]}):
        assert settings.apply(base, patch) == base


def test_valid_changes():
    s = settings.apply(settings.defaults(),
                       {"mode": "trophies", "maxHp": 50, "items": ["potion"], "sound": False})
    assert (s["mode"], s["target"], s["maxHp"], s["items"], s["sound"]) == \
        ("trophies", 3, 50, ["potion"], False)


def test_only_host_changes_settings_and_they_lock_and_persist():
    room, _ = make_room()
    a = join(room, "Ada", "gatto", "#e6394a")
    b = join(room, "Bea", "cane", "#1d8fe1")
    room.receive(b, {"t": "settings", "set": {"maxHp": 40}})
    assert room.settings["maxHp"] == 30
    room.receive(a, {"t": "settings", "set": {"maxHp": 40}})
    room.receive(a, {"t": "start"})
    assert room.match.game.max_hp == 40 and room.match.game.players[1].hp == 40
    room.receive(a, {"t": "settings", "set": {"maxHp": 20}})
    assert room.settings["maxHp"] == 40
    room.match.phase = "end"
    room.receive(a, {"t": "host", "a": "lobby"})
    assert room.match is None and room.settings["maxHp"] == 40


def test_rules_reach_the_engine():
    game = Game([1, 2], start_coins=0, chest_cost=10, max_hp=20, items=["potion"])
    assert game.players[1].coins == 0 and game.players[1].hp == 20
    game.phase = "minigame"
    game.award([[1]])
    assert game.players[1].inventory == ["potion"]


def test_no_items_means_coins_only():
    game = Game([1, 2], items=[])
    game.phase = "minigame"
    prizes = game.award([[1]])
    assert prizes[0]["item"] is None and prizes[0]["coins"] == 10
    assert game.players[1].inventory == []
