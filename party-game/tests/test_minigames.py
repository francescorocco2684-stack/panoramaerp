"""Ogni minigioco: partite senza rete, classifiche e casi limite."""
import random

import pytest

import config
from minigames import REGISTRY, Bag
from minigames.duel import Duel


def make(game_id, n=4, seed=1):
    game = REGISTRY[game_id](list(range(1, n + 1)), random.Random(seed))
    game.start(100.0)
    return game


def run_until(game, condition, now, step=0.05, limit=300):
    end = now + limit
    while not condition() and now < end:
        now += step
        game.tick(now)
    assert condition(), "il gioco non avanza"
    return now


def finish(game, now):
    return run_until(game, lambda: game.done, now)


def flat(groups):
    return [p for g in groups for p in g]


@pytest.mark.parametrize("game_id", list(REGISTRY))
@pytest.mark.parametrize("players", [2, 3, 7, 10])
def test_ends_by_itself_and_nobody_wins_by_doing_nothing(game_id, players):
    if REGISTRY[game_id].min_players > players:
        pytest.skip("troppo pochi")
    game = make(game_id, players)
    game.tv_state()
    game.phone_state(1)
    now = finish(game, 100.0)
    assert now - 100 <= config.MINIGAME_HARD_LIMIT
    everyone = flat(game.ranking())
    assert sorted(everyone) == list(range(1, players + 1))
    assert set(flat(game.result())) == set(everyone) - game.inactive()
    for pid in everyone:
        assert isinstance(game.score_text(pid), str)


@pytest.mark.parametrize("game_id", list(REGISTRY))
def test_garbage_input_and_disconnections(game_id):
    game = make(game_id, 5)
    rng = random.Random(3)
    junk = [None, 1, "x", [], {}, {"a": None}, {"a": "tap", "x": []}, {"a": "press", "ms": "1"},
            {"a": "press", "c": 99, "r": "1"}, {"a": "pick", "door": -1}, {"a": "answer", "c": []},
            {"a": "pass", "to": "1", "s": 1}, {"a": "guess", "text": 5}, {"a": "stroke", "pts": "a"},
            {"a": "tilt", "x": float("nan"), "y": {}}, {"a": "shake", "n": float("inf")},
            {"a": "price", "v": -1}, {"a": "vote", "i": 1e9}, {"a": "lie", "text": None},
            {"a": "choose", "i": "0"}, {"a": "hit", "i": None, "s": None}]
    now = 100.0
    for i in range(2000):
        now += 0.05
        game.on_input(rng.randrange(0, 7), rng.choice(junk), now)
        game.tick(now)
        if i == 20:
            game.set_connected(2, False, now)
        if i == 40:
            game.remove_player(3, now)
        if i == 60:
            game.set_connected(2, True, now)
        if game.done:
            break
    finish(game, now)
    assert 3 not in flat(game.ranking())


def test_bag_draws_everything_before_repeating():
    bag = Bag(random.Random(1))
    for _ in range(3):
        assert {bag.draw(5).id for _ in range(len(REGISTRY))} == set(REGISTRY)


def test_bag_respects_minimum_and_choice():
    bag = Bag(random.Random(1))
    assert all(bag.draw(2).min_players <= 2 for _ in range(40))
    only = Bag(random.Random(1), enabled=["quiz", "memory"])
    assert {only.draw(4).id for _ in range(6)} == {"quiz", "memory"}


def test_tap_race_ranking_and_anti_autoclick():
    game = make("tap_race", 3)
    for i in range(1000):                            # 1000 tocchi in un secondo
        game.on_input(1, {"a": "tap"}, 100 + i / 1000)
    assert game.taps[1] <= config.MAX_TAPS_PER_SEC + config.TAP_BURST + 1
    for i in range(5):
        game.on_input(2, {"a": "tap"}, 102 + i)
    assert game.ranking() == [[1], [2], [3]]
    assert game.result() == [[1], [2]]


def test_reflex_early_press_eliminates_and_fastest_wins():
    game = make("reflex", 3)
    game.on_input(3, {"a": "press", "r": 1, "early": True}, 100.1)
    now = 100.0
    for round_ in range(1, config.REFLEX_ROUNDS + 1):
        now = run_until(game, lambda: game.stage == "green" and game.round == round_, now, 0.01)
        game.on_input(1, {"a": "press", "r": round_, "ms": 300}, now + 0.32)
        game.on_input(2, {"a": "press", "r": round_, "ms": 250}, now + 0.27)
        game.on_input(2, {"a": "press", "r": round_, "ms": 100}, now + 0.3)    # doppio: ignorato
    finish(game, now + 0.4)
    assert game.result() == [[2], [1]]
    assert game.score_text(3) == "partenza falsa"


@pytest.mark.parametrize("reaction", [10, 5000, -1, None, "200", True])
def test_reflex_rejects_implausible_times(reaction):
    game = make("reflex", 2)
    now = run_until(game, lambda: game.stage == "green", 100.0, 0.01)
    game.on_input(1, {"a": "press", "r": 1, "ms": reaction}, now + 0.4)
    assert 1 not in game.times and 1 not in game.out


def test_quiz_scores_correctness_and_speed():
    game = make("quiz", 3)
    now = 100.0
    for q in range(config.QUIZ_QUESTIONS):
        now = run_until(game, lambda: game.stage == "ask" and game.index == q, now)
        right = game.questions[q][2]
        game.on_input(1, {"a": "answer", "q": q, "c": right}, now + 1)
        game.on_input(2, {"a": "answer", "q": q, "c": right}, now + 5)
        game.on_input(3, {"a": "answer", "q": q, "c": (right + 1) % 4}, now + 1)
    finish(game, now + 6)
    assert game.ranking() == [[1], [2], [3]] and game.points[3] == 0


def test_quiz_data():
    from minigames.data.quiz_it import QUESTIONS
    assert len(QUESTIONS) >= 100
    assert len({q[0] for q in QUESTIONS}) == len(QUESTIONS)
    assert all(len(q) == 5 and len(set(q[1:])) == 4 for q in QUESTIONS)


def test_trap_doors_always_leaves_a_survivor():
    for seed in range(40):
        game = make("trap_doors", 6, seed)
        now, rng = 100.0, random.Random(seed)
        while not game.done:
            if game.stage == "choose":
                for pid in game._alive():
                    game.on_input(pid, {"a": "pick", "door": rng.randrange(game.doors)}, now)
            now += 0.5
            game.tick(now)
        assert game._alive()
        winners = game.ranking()[0]
        assert set(winners) == set(game._alive())


def test_hot_potato_pass_and_single_winner():
    game = make("hot_potato", 4)
    holder = game.holder
    other = next(p for p in game.pids if p != holder)
    game.on_input(holder, {"a": "pass", "to": other, "s": game.serial}, 100.1)
    assert game.holder == holder                     # prima va superata la prova
    while not game.passed_challenge:
        if game.challenge["type"] == "sum":
            game.on_input(holder, {"a": "answer", "v": game.answer, "s": game.serial}, 100.2)
        else:
            game.on_input(holder, {"a": "hit", "i": game.hits, "s": game.serial}, 100.2)
    game.on_input(holder, {"a": "pass", "to": other, "s": game.serial}, 100.3)
    assert game.holder == other
    now = finish(game, 100.3)
    assert len(game.order) == 3 and now - 100 < 90
    assert len(game.ranking()[0]) == 1 and game.ranking()[-1] == [game.order[0]]


def test_memory_wrong_color_is_out():
    game = make("memory", 3)
    now = run_until(game, lambda: game.stage == "input", 100.0)
    for i, color in enumerate(game.sequence):
        game.on_input(1, {"a": "press", "c": color}, now + i * 0.1)
    game.on_input(2, {"a": "press", "c": (game.sequence[0] + 1) % 4}, now)
    finish(game, now + 1)
    assert game.ranking()[0] == [1] and 2 in game.failed
    assert 3 in game.inactive()


def test_tug_uses_team_average_and_contribution():
    game = make("tug_of_war", 3)
    team = {s: [p for p in game.pids if game.team[p] == s] for s in (0, 1)}
    big, small = sorted(team.values(), key=len, reverse=True)
    assert (len(big), len(small)) == (2, 1)
    for i in range(20):
        game.on_input(small[0], {"a": "tap"}, 101 + i * 0.5)
    for i in range(12):
        game.on_input(big[0], {"a": "tap"}, 101 + i * 0.5)
    for i in range(10):
        game.on_input(big[1], {"a": "tap"}, 101 + i * 0.5)
    finish(game, 115.0)
    # 20 di media contro 11: vince il giocatore da solo anche con meno tocchi totali
    assert game.ranking() == [[small[0]], [big[0]], [big[1]]]


def test_duel_fastest_wins_and_early_loses():
    duel = Duel([1, 2], random.Random(1))
    duel.start(10.0)
    now = run_until(duel, lambda: duel.green, 10.0, 0.01)
    duel.on_input(1, {"a": "press", "ms": 200}, now + 0.22)
    duel.on_input(2, {"a": "press", "ms": 190}, now + 0.23)
    assert duel.done and duel.winner == 2

    duel = Duel([1, 2], random.Random(1))
    duel.start(10.0)
    duel.on_input(1, {"a": "press", "early": True}, 10.1)
    assert duel.done and duel.winner == 2

    duel = Duel([1, 2], random.Random(1))
    duel.start(10.0)
    finish(duel, 10.0)
    assert duel.winner is None
