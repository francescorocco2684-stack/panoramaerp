import random

import pytest

import config
from game.board import Board
from game.engine import Game, GameError
from game.items import ITEMS
from game.prizes import draw_item, item_weights, placements, prize_places

HOSTILE_TARGETED = ["ice", "magnet", "swap", "bomb", "thief", "curse"]


def line(n=20, types=None):
    """Anello semplice di n caselle neutre, comodo per le prove."""
    return Board([(i, 0) for i in range(n)], {i: [(i + 1) % n] for i in range(n)}, types or {})


def make(n=3, board=None, seed=1, **kw):
    game = Game(list(range(1, n + 1)), board=board or line(), rng=random.Random(seed), **kw)
    game.chest = 15
    game.drain()
    return game


def give(game, pid, *items):
    game.players[pid].inventory = list(items)


def kinds(game):
    return [e["k"] for e in game.events]


# ----------------------------------------------------------------- tabellone
def test_board_is_always_walkable():
    board = Board.load()
    assert len(board) == 50
    assert sum(len(v) > 1 for v in board.next.values()) >= 3
    assert all(board.next[i] and board.prev[i] for i in range(len(board)))
    # da ogni casella si può tornare alla partenza, in avanti e all'indietro
    for graph in (board.next, board.prev):
        for square in range(len(board)):
            seen, todo = set(), [square]
            while todo:
                for nxt in graph[todo.pop()]:
                    if nxt not in seen:
                        seen.add(nxt)
                        todo.append(nxt)
            assert board.start in seen


def test_random_full_games_on_real_board_never_crash():
    for seed in range(150):
        rng = random.Random(seed)
        n = rng.randint(2, 10)
        mode = rng.choice(["rounds", "trophies"])
        game = Game(list(range(n)), mode, 10 if mode == "rounds" else 2, rng=rng)
        for _ in range(8000):
            if game.phase == "over":
                break
            if game.phase == "minigame":
                pids = list(game.players)
                rng.shuffle(pids)
                game.award([[p] for p in pids])
            elif game.phase == "discard":
                game.auto()
            elif game.step == "dueling":
                game.resolve_duel(rng.choice([None, game.current, game.choices[0]]))
            elif game.step == "action" and rng.random() < 0.7 and game.players[game.current].inventory:
                pid = game.current
                item = rng.choice(game.players[pid].inventory)
                try:
                    game.use_item(pid, item, target=rng.choice(list(game.players)),
                                  square=rng.randrange(len(game.board)), value=rng.randint(1, 6))
                except GameError:
                    game.auto()
            elif rng.random() < 0.005 and len(game.players) > 2:
                game.remove_player(rng.choice(list(game.players)))
            else:
                game.auto()
            for p in game.players.values():
                assert 0 < p.hp <= config.MAX_HP and p.coins >= 0
                assert 0 <= p.pos < len(game.board)
                assert len(p.inventory) <= config.INVENTORY_MAX + (p.id in game.pending_discard), seed
            assert game.chest != game.board.start
        assert game.phase == "over", seed
        assert game.winners


def test_square_counts_follow_the_plan():
    board = Board.load()
    counts = {t: list(board.types.values()).count(t) for t in set(board.types.values())}
    assert counts == {"empty": 25, "coins": 10, "damage": 5, "item": 4,
                      "heal": 2, "event": 2, "duel": 2}
    ring = set(range(34))
    short_damage = sum(board.types[s] == "damage" for s in range(34, 50))
    assert short_damage > sum(board.types[s] == "damage" for s in ring)


# --------------------------------------------------------------------- turni
def test_initial_state():
    game = make(2)
    for p in game.players.values():
        assert (p.hp, p.coins, p.trophies, p.inventory, p.pos) == (30, 10, 0, [], 0)


def test_only_current_player_acts():
    game = make()
    for bad in (lambda: game.roll(2), lambda: game.choose(1, 1),
                lambda: game.use_item(1, "potion"), lambda: game.discard(1, 0)):
        with pytest.raises(GameError):
            bad()


def test_roll_moves_and_passes_turn():
    game = make()
    give(game, 1, "rigged_die")
    game.use_item(1, "rigged_die", value=4)
    game.roll(1)
    assert game.players[1].pos == 4 and game.current == 2


def test_one_item_per_turn_and_must_own_it():
    game = make()
    give(game, 1, "potion", "potion")
    game.use_item(1, "potion")
    with pytest.raises(GameError):
        game.use_item(1, "potion")
    with pytest.raises(GameError):
        game.use_item(1, ["potion"])


def test_junction_choice():
    game = make(board=Board.load())
    game.players[1].pos = 2
    give(game, 1, "rigged_die")
    game.use_item(1, "rigged_die", value=2)
    game.roll(1)
    assert game.step == "choice" and sorted(game.choices) == [3, 34]
    with pytest.raises(GameError):
        game.choose(1, 7)
    game.choose(1, 34)
    assert game.players[1].pos == 35 and game.current == 2


def test_round_ends_with_minigame_then_next_round():
    game = make()
    for _ in range(3):
        game.auto()
    assert game.phase == "minigame"
    game.award([[1], [2], [3]])
    assert game.phase == "turn" and game.round == 2 and game.current == 1


def test_square_effects():
    for kind, attr, delta in (("coins", "coins", 3), ("damage", "hp", -5), ("heal", "hp", 10)):
        game = make(board=line(types={2: kind}))
        game.players[1].hp = 20
        before = getattr(game.players[1], attr)
        give(game, 1, "rigged_die")
        game.use_item(1, "rigged_die", value=2)
        game.roll(1)
        assert getattr(game.players[1], attr) == before + delta


def land(game, value=1):
    pid = game.current
    give(game, pid, "rigged_die", *game.players[pid].inventory)
    game.use_item(pid, "rigged_die", value=value)
    game.roll(pid)


def test_random_square_events():
    seen = set()
    for seed in range(80):
        game = make(board=line(types={1: "event"}), seed=seed)
        game.players[1].hp, game.players[1].coins = 2, 1
        land(game)
        seen |= {e["type"] for e in game.events if e["k"] == "event"}
        assert game.players[1].coins >= 0 and game.players[1].hp > 0
    assert seen == {e[0] for e in config.SQUARE_EVENTS}


def test_item_square_gives_an_item():
    game = make(board=line(types={1: "item"}))
    land(game)
    assert len(game.players[1].inventory) == 1 and game.current == 2


def test_item_square_with_full_inventory_waits_for_discard():
    game = make(board=line(types={1: "item"}))
    give(game, 1, "potion", "ice", "bomb")
    game.players[1].inventory.append("rigged_die")
    game.use_item(1, "rigged_die", value=1)
    game.roll(1)
    assert game.step == "discard" and game.current == 1
    with pytest.raises(GameError):
        game.roll(1)
    game.discard(1, 0)
    assert game.current == 2 and len(game.players[1].inventory) == 3


def test_duel_square():
    game = make(board=line(types={1: "duel"}))
    game.players[3].ghost = True
    land(game)
    assert game.step == "duel" and game.choices == [2]
    with pytest.raises(GameError):
        game.choose_duel(1, 3)
    game.choose_duel(1, 2)
    game.players[2].coins = 3
    game.resolve_duel(1)
    assert game.players[1].coins == 13 and game.players[2].coins == 0 and game.current == 2


def test_duel_lost_and_drawn():
    for winner, coins in ((2, (5, 15)), (None, (10, 10))):
        game = make(board=line(types={1: "duel"}))
        land(game)
        game.choose_duel(1, 2)
        game.resolve_duel(winner)
        assert (game.players[1].coins, game.players[2].coins) == coins


def test_duel_with_removed_opponent_ends_turn():
    game = make(board=line(types={1: "duel"}))
    land(game)
    game.choose_duel(1, 3)
    game.remove_player(3)
    assert game.current == 2 and game.step == "action"


# ------------------------------------------------------------- HP e forziere
def test_death_returns_to_start_with_half_coins_rounded_for_player():
    game = make()
    p = game.players[2]
    p.pos, p.hp, p.coins = 9, 5, 15
    assert game.damage(p, 5, "test")
    assert (p.pos, p.hp, p.coins) == (0, 30, 8)


def roll(game, value):
    pid = game.current
    give(game, pid, "rigged_die")
    game.item_used = False
    game.use_item(pid, "rigged_die", value=value)
    game.roll(pid)


@pytest.mark.parametrize("chest", [3, 5])          # di passaggio e arrivandoci
def test_chest_opens_with_enough_coins(chest):
    game = make()
    game.chest = chest
    game.players[1].coins = 25
    roll(game, 5)
    assert game.players[1].trophies == 1 and game.players[1].coins == 5
    assert game.chest != chest
    assert game.board.distance(chest, game.chest) >= config.CHEST_MIN_DIST
    assert game.chest not in {p.pos for p in game.players.values()}


def test_chest_needs_coins():
    game = make()
    game.chest = 3
    game.players[1].coins = 19
    roll(game, 5)
    assert game.players[1].trophies == 0 and game.players[1].coins == 19 and game.chest == 3


def test_trophy_mode_ends_immediately():
    game = make(mode="trophies", target=1)
    game.chest = 3
    game.players[1].coins = 20
    roll(game, 6)
    assert game.phase == "over" and game.winners == [1] and game.players[1].pos == 3


def test_rounds_mode_tiebreak_on_coins():
    game = make(mode="rounds", target=1)
    game.players[1].trophies = game.players[2].trophies = 2
    game.players[2].coins = 50
    for _ in range(3):
        game.auto()
    game.award([[3]])
    assert game.phase == "over" and game.winners == [2]


def test_full_tie_shares_the_win():
    game = make(2, mode="rounds", target=1)
    game.auto()
    game.auto()
    for p in game.players.values():
        p.coins, p.trophies = 10, 0
    game.award([])
    assert sorted(game.winners) == [1, 2]


# ------------------------------------------------------------------- oggetti
def test_catalogue_has_15_items():
    assert len(ITEMS) == 15
    assert set(ITEMS) == set(config.ITEM_WEIGHTS_FIRST) == set(config.ITEM_WEIGHTS_LAST)


def test_trap_triggers_only_when_stopping_on_it():
    game = make()
    game.traps = {3}
    roll(game, 5)                                   # giocatore 1 ci passa sopra: niente
    assert game.players[1].hp == 30 and game.players[1].pos == 5 and game.traps == {3}
    roll(game, 3)                                   # giocatore 2 ci si ferma
    assert game.players[2].hp == 20 and game.players[2].pos == 3 and not game.traps


def test_trap_cannot_be_placed_on_start_chest_or_twice():
    game = make()
    give(game, 1, "trap")
    game.traps = {4}
    for square in (0, 15, 4, 99, -1, "3", None):
        with pytest.raises(GameError):
            game.use_item(1, "trap", square=square)
    assert game.players[1].inventory == ["trap"]


def test_trap_kills_and_sends_to_start():
    game = make()
    game.traps = {2}
    game.players[1].hp = 10
    roll(game, 2)
    assert game.players[1].pos == 0 and game.players[1].hp == 30 and game.current == 2


def test_ice_skips_next_turn():
    game = make()
    give(game, 1, "ice")
    game.use_item(1, "ice", target=2)
    game.roll(1)
    assert game.current == 3 and "frozen" in kinds(game)
    assert not game.players[2].frozen


def test_frozen_last_player_goes_to_minigame():
    game = make(2)
    game.players[2].frozen = True
    game.auto()
    assert game.phase == "minigame" and not game.players[2].frozen


def test_magnet_steals_up_to_five():
    game = make()
    game.players[2].coins = 3
    give(game, 1, "magnet")
    game.use_item(1, "magnet", target=2)
    assert game.players[1].coins == 13 and game.players[2].coins == 0


def test_rocket_adds_five():
    game = make()
    give(game, 1, "rocket")
    game.use_item(1, "rocket")
    game.roll(1)
    dice = [e for e in game.events if e["k"] == "dice"][0]
    assert game.players[1].pos == dice["values"][0] + 5


def test_double_die_sums_two():
    game = make()
    give(game, 1, "double_die")
    game.use_item(1, "double_die")
    game.roll(1)
    dice = [e for e in game.events if e["k"] == "dice"][0]["values"]
    assert len(dice) == 2 and game.players[1].pos == sum(dice)


@pytest.mark.parametrize("value", [None, 0, 7, "3", 2.0, True])
def test_rigged_die_rejects_bad_values(value):
    game = make()
    give(game, 1, "rigged_die")
    with pytest.raises(GameError):
        game.use_item(1, "rigged_die", value=value)


def test_potion_caps_at_max():
    game = make()
    game.players[1].hp = 25
    give(game, 1, "potion")
    game.use_item(1, "potion")
    assert game.players[1].hp == 30


def test_swap_and_chest_teleport():
    game = make()
    game.players[2].pos = 7
    give(game, 1, "swap")
    game.use_item(1, "swap", target=2)
    assert game.players[1].pos == 7 and game.players[2].pos == 0
    game.item_used = False
    give(game, 1, "chest_teleport")
    old = game.chest
    game.use_item(1, "chest_teleport")
    assert game.chest != old and game.chest not in (0, 7)


def test_bomb_damages_target_and_neighbours_including_thrower():
    game = make(5)
    positions = {1: 6, 2: 5, 3: 3, 4: 8, 5: 5}
    for pid, pos in positions.items():
        game.players[pid].pos = pos
    give(game, 1, "bomb")
    game.use_item(1, "bomb", target=2)
    assert [game.players[i].hp for i in range(1, 6)] == [25, 15, 25, 30, 25]


def test_death_on_someone_elses_turn():
    game = make()
    game.players[2].pos, game.players[2].hp, game.players[2].coins = 5, 10, 9
    give(game, 1, "bomb")
    game.use_item(1, "bomb", target=2)
    assert (game.players[2].pos, game.players[2].hp, game.players[2].coins) == (0, 30, 5)
    assert game.current == 1 and game.step == "action"


def test_thrower_can_die_from_own_bomb_and_still_rolls():
    game = make()
    game.players[1].pos = game.players[2].pos = 5
    game.players[1].hp = 5
    give(game, 1, "bomb")
    game.use_item(1, "bomb", target=2)
    assert game.players[1].pos == 0 and game.current == 1
    game.roll(1)
    assert game.players[1].pos > 0


@pytest.mark.parametrize("item", HOSTILE_TARGETED)
def test_shield_blocks_every_targeted_item_once(item):
    game = make()
    victim = game.players[2]
    victim.shield, victim.pos, victim.inventory = True, 6, ["potion"]
    game.players[3].pos = 12
    give(game, 1, item)
    game.use_item(1, item, target=2)
    assert not victim.shield and "blocked" in kinds(game)
    assert (victim.hp, victim.coins, victim.pos, victim.frozen, victim.curse,
            victim.inventory) == (30, 10, 6, False, 0, ["potion"])
    assert game.players[1].inventory == [] and game.players[1].coins == 10


@pytest.mark.parametrize("item", HOSTILE_TARGETED)
def test_ghost_cannot_be_targeted(item):
    game = make()
    game.players[2].ghost = True
    give(game, 1, item)
    with pytest.raises(GameError):
        game.use_item(1, item, target=2)
    assert game.players[1].inventory == [item] and not game.item_used


@pytest.mark.parametrize("target", [1, 99, None, "2", True])
def test_bad_targets(target):
    game = make()
    give(game, 1, "ice")
    with pytest.raises(GameError):
        game.use_item(1, "ice", target=target)


def test_shield_blocks_bomb_splash_but_not_own_bomb():
    game = make()
    for p in game.players.values():
        p.pos, p.shield = 5, False
    game.players[1].shield = game.players[3].shield = True
    give(game, 1, "bomb")
    game.use_item(1, "bomb", target=2)
    assert [game.players[i].hp for i in (1, 2, 3)] == [25, 15, 30]
    assert game.players[1].shield and not game.players[3].shield


def test_shield_blocks_trap():
    game = make()
    game.traps = {2}
    game.players[1].shield = True
    roll(game, 2)
    assert game.players[1].hp == 30 and not game.traps and not game.players[1].shield


def test_ghost_crosses_traps_and_expires():
    game = make()
    game.traps = {2}
    give(game, 1, "ghost")
    game.use_item(1, "ghost")
    roll(game, 2)                                   # si ferma sulla trappola: non scatta
    assert game.players[1].hp == 30 and game.traps == {2}
    assert game.players[1].ghost                    # dura fino al suo prossimo turno
    game.players[2].pos = game.players[1].pos
    give(game, 2, "bomb")
    game.players[3].pos = 0
    game.use_item(2, "bomb", target=3)
    assert game.players[1].hp == 30                 # niente schizzi
    game.auto()
    game.auto()
    game.award([])
    assert not game.players[1].ghost


def test_tornado_skips_shielded_and_ghost():
    moved = False
    for seed in range(20):
        game = make(5, seed=seed)
        for pid in game.players:
            game.players[pid].pos = pid * 2
        game.players[2].shield = True
        game.players[3].ghost = True
        give(game, 1, "tornado")
        game.use_item(1, "tornado")
        assert game.players[2].pos == 4 and not game.players[2].shield
        assert game.players[3].pos == 6 and game.players[3].ghost
        rest = sorted(game.players[i].pos for i in (1, 4, 5))
        assert rest == [2, 8, 10]
        moved |= game.players[1].pos != 2
    assert moved


def test_thief_with_full_inventory_needs_no_discard():
    game = make()
    give(game, 1, "thief", "potion", "ice")
    give(game, 2, "bomb")
    game.use_item(1, "thief", target=2)
    assert sorted(game.players[1].inventory) == ["bomb", "ice", "potion"]
    assert game.players[2].inventory == [] and not game.pending_discard


def test_thief_on_empty_pockets():
    game = make()
    give(game, 1, "thief")
    game.use_item(1, "thief", target=2)
    assert game.players[1].inventory == []


def test_curse_moves_backwards_for_two_turns():
    game = make(2)
    give(game, 1, "curse")
    game.use_item(1, "curse", target=2)
    game.roll(1)
    game.players[2].pos = 10
    roll(game, 3)
    assert game.players[2].pos == 7 and game.players[2].curse == 1
    game.award([])
    game.auto()
    roll(game, 3)
    assert game.players[2].pos == 4 and game.players[2].curse == 0


def test_curse_not_consumed_while_frozen():
    game = make(2)
    p = game.players[2]
    p.curse, p.frozen = 2, True
    game.auto()
    assert game.phase == "minigame" and p.curse == 2


def test_curse_with_rocket_and_junction():
    game = make(board=Board.load())
    p = game.players[1]
    p.pos, p.curse = 10, 1
    give(game, 1, "rocket")
    game.use_item(1, "rocket")
    game.roll(1)                       # indietro: 10, 9, 8 e poi bivio
    assert game.step == "choice" and sorted(game.choices) == [7, 43]
    game.choose(1, 43)
    while game.step == "choice" and game.current == 1:
        game.auto()
    assert game.current == 2 and p.curse == 0 and p.pos != 10


def test_backwards_past_chest_opens_it():
    game = make()
    p = game.players[1]
    p.pos, p.curse, p.coins, game.chest = 10, 2, 20, 8
    roll(game, 4)
    assert p.trophies == 1 and p.pos == 6


# --------------------------------------------------------------------- premi
@pytest.mark.parametrize("players,places", [(2, 1), (3, 1), (4, 1), (5, 3), (6, 3),
                                            (7, 3), (8, 5), (9, 5), (10, 5)])
def test_prizes_from_2_to_10_players(players, places):
    assert prize_places(players) == places
    game = make(players)
    for _ in range(players):
        game.auto()
    coins = {p.id: p.coins for p in game.players.values()}
    order = list(game.players)
    prizes = game.award([[pid] for pid in order])
    assert [p["pid"] for p in prizes] == order[:places]
    assert [p["coins"] for p in prizes] == list(config.PRIZE_COINS[:places])
    for i, pid in enumerate(order):
        won = i < places
        assert game.players[pid].coins == coins[pid] + (config.PRIZE_COINS[i] if won else 0)


def test_ties_share_the_position():
    assert placements([[1, 2], [3], [4]], 6) == [(1, 1), (2, 1), (3, 3)]
    assert placements([[1], [2, 3, 4, 5]], 7) == [(1, 1), (2, 2), (3, 2), (4, 2), (5, 2)]
    assert placements([[1, 2], [3]], 4) == [(1, 1), (2, 1)]
    assert placements([], 8) == []


def test_tornado_never_to_first_and_rare_items():
    for places in (1, 3, 5):
        assert item_weights(1, places)["tornado"] == 0
    rng = random.Random(3)
    first = [draw_item(rng, 1, 5) for _ in range(4000)]
    last = [draw_item(rng, 5, 5) for _ in range(4000)]
    assert "tornado" not in first and last.count("tornado") > 200
    assert first.count("rocket") > first.count("swap") * 4
    assert last.count("swap") < last.count("magnet")


def test_full_inventory_asks_to_discard():
    game = make()
    give(game, 1, "potion", "ice", "bomb")
    game.phase = "minigame"
    game.award([[1]])
    assert game.phase == "discard" and len(game.players[1].inventory) == 4
    with pytest.raises(GameError):
        game.discard(2, 0)
    with pytest.raises(GameError):
        game.discard(1, 9)
    game.discard(1, 0)
    assert game.phase == "turn" and len(game.players[1].inventory) == 3 and game.round == 2


def test_auto_discard_drops_the_new_item():
    game = make()
    give(game, 1, "potion", "ice", "bomb")
    game.phase = "minigame"
    game.award([[1]])
    game.auto()
    assert game.players[1].inventory == ["potion", "ice", "bomb"] and game.phase == "turn"


# ----------------------------------------------------------------- rimozioni
def test_remove_current_and_last_players():
    game = make()
    game.remove_player(1)
    assert game.current == 2
    game.remove_player(2)
    assert game.phase == "over" and game.winners == [3]


def test_remove_player_already_played_keeps_order():
    game = make()
    game.auto()
    game.remove_player(1)
    assert game.current == 2
    game.auto()
    assert game.current == 3


def test_remove_player_who_must_discard():
    game = make()
    give(game, 1, "potion", "ice", "bomb")
    game.phase = "minigame"
    game.award([[1]])
    game.remove_player(1)
    assert game.phase == "turn" and game.current == 2
