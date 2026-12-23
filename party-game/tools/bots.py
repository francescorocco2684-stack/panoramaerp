#!/usr/bin/env python3
"""Bot WebSocket che giocano partite intere, con disconnessioni e rientri.

    python tools/bots.py                  # 10 bot, entrambe le modalità
    python tools/bots.py --speed 20 --players 6 --seed 3
"""
import argparse
import asyncio
import json
import random
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import websockets

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from bot_inputs import mg_inputs                      # noqa: E402
from game.players import ANIMALS, COLORS              # noqa: E402

stats = {"turns": set(), "minigames": {}, "items": {}, "duels": 0, "drops": {}, "errors": {},
         "phases": set()}


class Bot:
    def __init__(self, index, url, rng, speed):
        self.index, self.url, self.rng, self.speed = index, url, rng, speed
        self.ws = self.token = self.state = self.static = self.pid = None
        self.memory = {}                # appunti del minigioco in corso
        self.last_act = 0.0
        self.offline_until = 0.0
        self.role = "tv" if index < 0 else "phone"

    async def connect(self):
        self.ws = await websockets.connect(self.url, max_size=None)
        self.state = None
        await self.send({"t": "hello", "role": self.role, "token": self.token})

    async def send(self, msg):
        try:
            await self.ws.send(json.dumps(msg))
        except websockets.ConnectionClosed:
            pass

    async def read(self):
        while True:
            if self.ws is None:
                await asyncio.sleep(0.01)
                continue
            ws = self.ws
            try:
                async for raw in ws:
                    self.receive(json.loads(raw))
            except websockets.ConnectionClosed:
                pass
            if self.ws is ws:
                self.ws = None

    def receive(self, msg):
        kind = msg["t"]
        if kind == "state":
            self.state = msg
            self.pid = msg["you"]
        elif kind == "static":
            self.static = msg
        elif kind == "welcome":
            self.token = msg["token"]
        elif kind == "error":
            stats["errors"][msg["m"]] = stats["errors"].get(msg["m"], 0) + 1
        elif kind == "events" and self.role == "tv":
            for event in msg["list"]:
                if event["k"] == "turn":
                    stats["turns"].add((event["pid"], time.monotonic()))
                elif event["k"] == "item":
                    stats["items"][event["item"]] = stats["items"].get(event["item"], 0) + 1
                elif event["k"] == "duel":
                    stats["duels"] += 1

    async def drop(self, seconds):
        ws, self.ws = self.ws, None
        self.offline_until = time.monotonic() + seconds
        if ws:
            await ws.close()

    # ---------------------------------------------------------------- cervello
    async def think(self):
        state, now = self.state, time.monotonic()
        if self.ws is None:
            if now >= self.offline_until:
                await self.connect()
            return
        if not state or self.role == "tv":
            return
        phase = state["phase"]
        # ogni tanto qualcuno perde il Wi-Fi e poi torna
        if self.token and phase in ("turn", "prelobby", "minigame", "results"):
            busy_turn = phase == "turn" and state["turn"]["pid"] == self.pid
            chance = 0.004 if busy_turn else 0.0008 if phase == "minigame" else 0.0004
            if self.rng.random() < chance:
                stats["drops"][phase] = stats["drops"].get(phase, 0) + 1
                return await self.drop(self.rng.uniform(0.1, 1.0))
        if phase == "minigame":
            data = state.get("data")
            if data is None:
                return
            key = state["mg"]["n"]
            if self.memory.get("n") != key:
                self.memory = {"n": key}
            for payload in mg_inputs(state["mg"]["id"], data, self):
                await self.send({"t": "mg", "d": payload})
        elif phase == "turn":
            duel = state.get("duel")
            if duel and self.pid in duel["pids"]:
                for payload in mg_inputs("duel", duel, self):
                    await self.send({"t": "mg", "d": payload})
            elif now - self.last_act > 0.15:
                await self.play_turn(state, now)
        elif phase == "prelobby":
            if self.pid not in state["ready"] and self.rng.random() < 0.2:
                await self.send({"t": "ready"})
        elif phase == "results":
            await self.maybe_discard(state, now)

    async def maybe_discard(self, state, now):
        me = state.get("me")
        if me and me["mustDiscard"] and now - self.last_act > 0.2:
            self.last_act = now
            await self.send({"t": "act", "a": "discard",
                             "index": self.rng.randrange(len(me["inventory"]))})

    async def play_turn(self, state, now):
        turn, me = state["turn"], state.get("me")
        if me and me["mustDiscard"]:
            return await self.maybe_discard(state, now)
        if not me or turn["pid"] != self.pid or turn["busy"]:
            return
        self.last_act = now
        step = turn["step"]
        if step == "choice":
            await self.send({"t": "act", "a": "choose", "square": self.rng.choice(turn["choices"])})
        elif step == "duel":
            await self.send({"t": "act", "a": "duel", "target": self.rng.choice(turn["choices"])})
        elif step == "action":
            if me["inventory"] and not turn["itemUsed"] and self.rng.random() < 0.6:
                item = self.rng.choice(me["inventory"])
                rivals = [p["id"] for p in state["players"] if p["id"] != self.pid]
                await self.send({"t": "act", "a": "use", "item": item,
                                 "target": self.rng.choice(rivals),
                                 "square": self.rng.randrange(len(self.static["board"])),
                                 "value": self.rng.randint(1, 6)})
            else:
                await self.send({"t": "act", "a": "roll"})


async def play_game(bots, host, mode, target, timeout):
    """Avvia una partita dalla lobby e la segue fino alla fine."""
    for _ in range(200):
        if host.state and host.state["phase"] == "lobby" \
                and len(host.state["players"]) == len(bots) - 1:
            break
        await asyncio.sleep(0.05)
    else:
        raise RuntimeError("la lobby non si è riempita")
    await host.send({"t": "settings", "set": {"mode": mode, "target": target}})
    await host.send({"t": "start"})
    tv = bots[-1]
    started = changed = time.monotonic()
    signature = None
    while True:
        await asyncio.sleep(0.03)
        for bot in bots:
            await bot.think()
        state = tv.state
        now = time.monotonic()
        if not state:
            continue
        stats["phases"].add(state["phase"])
        if state["phase"] == "minigame":
            stats["minigames"].setdefault(state["mg"]["id"], set()).add((mode, state["mg"]["n"]))
        current = json.dumps([state["phase"], state.get("round"), state.get("turn", {}).get("n"),
                              state.get("turn", {}).get("step"), state.get("mg", {}).get("n")])
        if current != signature:
            signature, changed = current, now
        if state["phase"] == "end":
            break
        if now - changed > 300 / bots[0].speed + 15:
            raise RuntimeError(f"partita bloccata in {current}")
        if now - started > timeout:
            raise RuntimeError(f"tempo scaduto in {current}")
    names = {p["id"]: p["name"] for p in state["players"]}
    print(f"  finita in {time.monotonic() - started:.0f}s al round {state['round']}: "
          f"vince {', '.join(names[w] for w in state['winners'])}; "
          f"trofei {[p['trophies'] for p in state['players']]}")


async def main(args, port, log):
    url = f"ws://127.0.0.1:{port}/ws"
    rng = random.Random(args.seed)
    bots = [Bot(i, url, random.Random(rng.random()), args.speed) for i in range(args.players)]
    bots.append(Bot(-1, url, random.Random(0), args.speed))         # la TV, per ultima
    for _ in range(100):
        try:
            await bots[-1].connect()
            break
        except OSError:
            await asyncio.sleep(0.1)
    for bot in bots[:-1]:
        await bot.connect()
    readers = [asyncio.create_task(bot.read()) for bot in bots]
    for i, bot in enumerate(bots[:-1]):
        await bot.send({"t": "join", "name": f"Bot{i + 1}", "animal": ANIMALS[i], "color": COLORS[i]})
        while i == 0 and bot.pid is None:          # il primo a entrare è l'host
            await asyncio.sleep(0.01)
    host = bots[0]
    for number, (mode, target) in enumerate((("rounds", args.rounds), ("trophies", args.trophies))):
        print(f"Partita {number + 1}: {mode} {target}, {args.players} bot")
        await play_game(bots, host, mode, target, args.timeout)
        if number == 0:
            for bot in bots:
                if bot.ws is None:
                    await bot.connect()
            await asyncio.sleep(0.3)
            await bots[-1].send({"t": "host", "a": "lobby"})
    for task in readers:
        task.cancel()


def report(log_text):
    from minigames import REGISTRY
    print("Turni giocati:", len(stats["turns"]))
    print("Minigiochi giocati:", {k: len(v) for k, v in sorted(stats["minigames"].items())})
    print("Oggetti usati:", sum(stats["items"].values()), f"({len(stats['items'])} tipi su 15)")
    print("Duelli:", stats["duels"])
    print("Disconnessioni per fase:", stats["drops"])
    missing = set(REGISTRY) - set(stats["minigames"])
    problems = []
    if missing:
        problems.append(f"minigiochi mai giocati: {sorted(missing)}")
    if "Traceback" in log_text or "Exception" in log_text:
        problems.append("errori nel log del server:\n" + log_text[-4000:])
    return problems


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--players", type=int, default=10)
    parser.add_argument("--speed", type=float, default=15)
    parser.add_argument("--rounds", type=int, default=15)
    parser.add_argument("--trophies", type=int, default=3)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--timeout", type=float, default=900, help="secondi reali per partita")
    args = parser.parse_args()
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    with tempfile.TemporaryFile("w+") as log:
        server = subprocess.Popen(
            [sys.executable, str(ROOT / "run.py"), "--no-browser", "--ip", "127.0.0.1",
             "--port", str(port), "--speed", str(args.speed)], stdout=log, stderr=log)
        failure = None
        try:
            asyncio.run(main(args, port, log))
        except Exception as err:            # va riportato insieme al log del server
            failure = f"{type(err).__name__}: {err}"
        finally:
            server.terminate()
            server.wait()
        log.seek(0)
        text = log.read()
        problems = report(text)
    if failure:
        problems.insert(0, failure)
        problems.append("log del server: " + text[-3000:])
        problems.append(f"errori ricevuti dai client: {stats['errors']}")
    for p in problems:
        print("PROBLEMA:", p)
    print("ESITO:", "FALLITO" if problems else "OK")
    sys.exit(1 if problems else 0)
