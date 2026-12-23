"""Ogni minigioco: partite senza rete, classifiche e casi limite."""
import random

import pytest

import config
from minigames import REGISTRY, Bag
from minigames.data.estimates_it import QUESTIONS
from minigames.duel import Duel
from minigames.estimate import precision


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
    return run_until(game, lambda: game.done, now, limit=config.MINIGAME_HARD_LIMIT)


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
            {"a": "guess", "v": -1}, {"a": "vote", "i": 1e9}, {"a": "lie", "text": None},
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
    while not game.challenge.passed:
        game.on_input(holder, {"a": "hit", "i": game.challenge.hits, "s": game.serial}, 100.2)
    game.on_input(holder, {"a": "pass", "to": other, "s": game.serial}, 100.3)
    assert game.holder == other
    finish(game, 100.3)
    assert len(game.order) == 3
    assert len(game.ranking()[0]) == 1 and game.ranking()[-1] == [game.order[0]]


def test_hot_potato_fuse_starts_when_seen_and_lasts_at_least_ten_seconds():
    for seed in range(30):
        game = make("hot_potato", 3, seed)
        assert not game.fuse
        game.on_input(game.holder, {"a": "seen", "s": game.serial}, 101.0)
        assert 111.0 <= game.fuse <= 121.0
    unseen = make("hot_potato", 3)
    now = run_until(unseen, lambda: unseen.fuse, 100.0)
    assert now - 100 <= config.POTATO_SEEN_WAIT + 0.1 and unseen.fuse - now >= 10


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


# --- minigiochi 3, 7, 10, 11, 12, 13 ---

def test_text_tolerance():
    from minigames.text import clean, close, matches
    assert matches("  Perché ", "perche")
    assert matches("ellefante", "elefante")
    assert not matches("cane", "pane")           # parole corte: nessun errore ammesso
    assert close("elefanti!!", "elefante") or matches("elefanti!!", "elefante")
    assert clean("x" * 100, 10) == "x" * 10
    assert clean(7, 10) == ""


def draw_turn(game, now):
    drawer = game.drawer
    game.handle(drawer, {"a": "choose", "i": 0}, now)
    assert game.stage == "draw"
    return drawer


def test_draw_everyone_draws_once_and_scores():
    game = make("draw_guess", 4)
    now, drawers = 100.0, []
    while not game.done:
        drawer = draw_turn(game, now)
        drawers.append(drawer)
        others = [p for p in game.pids if p != drawer]
        game.handle(others[0], {"a": "guess", "text": game.word.upper()}, now)
        assert game.guessed[others[0]] == 100
        now += game.draw_time / 2
        game.handle(others[1], {"a": "guess", "text": game.word}, now)
        assert game.guessed[others[1]] == 75
        game.handle(others[2], {"a": "guess", "text": "zzzzzz"}, now)
        now = run_until(game, lambda: game.stage == "reveal", now)
        assert game.drawer_points == 67
        now = run_until(game, lambda: game.done or game.stage == "choose", now)
    assert sorted(drawers) == game.pids


def test_draw_next_at_once_when_all_guessed_and_skips_absent_drawer():
    game = make("draw_guess", 3)
    drawer = draw_turn(game, 100.0)
    for p in game.pids:
        if p != drawer:
            game.handle(p, {"a": "guess", "text": game.word}, 101.0)
    assert game.stage == "reveal"
    absent = game.queue[0]
    game.set_connected(absent, False, 101.0)
    run_until(game, lambda: game.stage == "choose", 101.0)
    assert game.drawer != absent and game.turn == 3


def test_draw_automatic_word_and_time_by_players():
    assert [make("draw_guess", n).draw_time for n in (3, 5, 6, 7, 8, 10)] == [45, 45, 35, 35, 25, 25]
    game = make("draw_guess", 3)
    run_until(game, lambda: game.stage == "draw", 100.0)
    assert game.word in game.options


def test_draw_rejects_bad_strokes():
    game = make("draw_guess", 3)
    drawer = draw_turn(game, 100.0)
    game.drain_tv()
    other = next(p for p in game.pids if p != drawer)
    stroke = {"a": "stroke", "pts": [[1, 2]], "new": True, "c": 0, "w": 0}
    game.handle(other, stroke, 100.0)
    game.handle(drawer, {**stroke, "pts": [[1, 2000]]}, 100.0)
    game.handle(drawer, {**stroke, "c": 99}, 100.0)
    assert not game.strokes and not game.drain_tv()
    game.handle(drawer, stroke, 100.0)
    assert game.tv_snapshot()[0]["strokes"][0]["pts"] == [[1, 2]]
    assert game.phone_state(other)["word"] is None


def test_maze_is_the_same_for_all_and_changes_every_game():
    a, b = make("tilt_ball", 3, seed=1), make("tilt_ball", 3, seed=2)
    assert a.phone_state(1)["maze"] == a.phone_state(2)["maze"] != b.phone_state(1)["maze"]
    assert a.motion and make("shake_bottle").motion and not make("quiz").motion


def test_tilting_moves_only_your_own_ball():
    game = make("tilt_ball", 2)
    before = game.tv_state()["balls"]
    now = 100.0
    for _ in range(20):
        now += 0.05
        game.handle(1, {"a": "tilt", "x": 1, "y": 1}, now)
        game.tick(now)
    after = game.tv_state()["balls"]
    assert after[1] != before[1] and after[2] == before[2]


def test_shaking_faster_fills_the_bottle_first():
    game = make("shake_bottle", 2)
    now = 100.0
    while not game.done:
        now += 0.1
        game.handle(1, {"a": "shake", "n": 2}, now)
        if int(now * 10) % 4 == 0:
            game.handle(2, {"a": "shake", "n": 0.5}, now)
        game.tick(now)
    assert game.ranking() == [[1], [2]]


def test_dragon_punishes_hits_on_the_shield():
    game = make("dragon", 2)
    start, end = (t / 1000 for t in game.phone_state(1)["shields"][0])
    game.handle(1, {"a": "tap"}, 100.5)
    hp = game.phone_state(1)["hp"]
    game.handle(1, {"a": "tap"}, start + 0.1)            # entro la tolleranza
    assert game.phone_state(1)["hp"] == hp
    game.handle(1, {"a": "tap"}, (start + end) / 2)
    assert game.phone_state(1)["hp"] == hp - 1
    assert game.phone_state(2)["hp"] == hp


def test_estimate_closest_wins():
    game = make("estimate", 3)
    now = 100.0
    while not game.done:
        if game.stage == "ask":
            answer = game.items[game.index][2]
            game.handle(1, {"a": "guess", "q": game.index, "v": answer}, now)
            game.handle(2, {"a": "guess", "q": game.index, "v": answer * 1.5}, now)
        now += 0.5
        game.tick(now)
    assert game.ranking() == [[1], [2], [3]]


def test_estimate_half_and_double_are_equally_wrong():
    assert precision(50, 100) == precision(200, 100) == 0.5
    assert precision(None, 100) == precision(0, 100) == 0 < precision(100000, 100)


def test_estimate_questions_are_usable():
    assert len(QUESTIONS) >= 40 and len({q[1] for q in QUESTIONS}) == len(QUESTIONS)
    assert all(q[2] > 0 and q[3] and round(q[2], 2) == q[2] < 1e7 for q in QUESTIONS)


def test_liar_rejects_the_truth_and_your_own_lie():
    game = make("liar", 3)
    truth = game.questions[0][1]
    game.handle(1, {"a": "lie", "text": truth.upper()}, 100.0)
    assert game.phone_state(1)["mine"] is None and game.phone_state(1)["rejected"] == 1
    for p, text in ((1, "bugia uno"), (2, "bugia due"), (3, "bugia tre")):
        game.handle(p, {"a": "lie", "text": text}, 101.0)
    assert game.stage == "vote"
    options = game.phone_state(1)["options"]
    assert len(options) == 4
    own = next(i for i, o in enumerate(options) if o["own"])
    game.handle(1, {"a": "vote", "i": own}, 102.0)
    assert game.phone_state(1)["vote"] is None
    true = next(i for i, o in enumerate(options) if o["text"].lower() == truth.lower())
    two = next(i for i, o in enumerate(options) if o["text"] == "bugia due")
    game.handle(1, {"a": "vote", "i": true}, 102.0)
    game.handle(3, {"a": "vote", "i": two}, 102.0)
    game.handle(2, {"a": "vote", "i": true}, 102.0)
    assert game.stage == "reveal"
    assert game.tv_state()["points"] == {1: 100, 2: 160, 3: 0}
