import json
import random

import config
from server.room import Conn, Room


class Clock:
    t = 0.0

    def __call__(self):
        return self.t


def make_room():
    clock = Clock()
    return Room(clock, url="http://x/", rng=random.Random(1)), clock


def phone(room, token=None):
    conn = Conn()
    room.add_conn(conn)
    room.receive(conn, {"t": "hello", "role": "phone", "token": token})
    return conn


def join(room, name, animal, color):
    conn = phone(room)
    room.receive(conn, {"t": "join", "name": name, "animal": animal, "color": color})
    return conn


def last(conn, kind):
    return [json.loads(m) for m in conn.outbox if json.loads(m)["t"] == kind][-1]


def test_names_are_truncated_and_unique():
    room, _ = make_room()
    a = join(room, "  Un nome davvero lunghissimo ", "gatto", "#e6394a")
    assert room.players[a.pid].name == "Un nome davv"
    b = join(room, "un NOME davv", "cane", "#1d8fe1")
    assert b.pid is None and "Nome" in last(b, "error")["m"]
    c = join(room, "Bea", "gatto", "#1d8fe1")
    assert c.pid is None
    d = join(room, "Bea", "cane", "#e6394a")
    assert d.pid is None


def test_reconnect_with_token():
    room, _ = make_room()
    a = join(room, "Ada", "gatto", "#e6394a")
    token = last(a, "welcome")["token"]
    pid = a.pid
    room.drop_conn(a)
    assert not room.players[pid].connected
    again = phone(room, token)
    assert again.pid == pid and room.players[pid].connected


def test_host_is_first_connected_phone_and_tv_only_from_pc():
    room, _ = make_room()
    a = join(room, "Ada", "gatto", "#e6394a")
    b = join(room, "Bea", "cane", "#1d8fe1")
    assert room.is_host(a) and not room.is_host(b)
    room.drop_conn(a)
    assert room.is_host(b)
    remote_tv = Conn(local=False)
    room.add_conn(remote_tv)
    room.receive(remote_tv, {"t": "hello", "role": "tv"})
    assert not room.is_host(remote_tv)
    room.receive(remote_tv, {"t": "start"})
    assert room.match is None


def test_rate_limit_and_garbage():
    room, _ = make_room()
    conn = phone(room)
    for junk in (None, 3, [], {"t": 9}, {"t": "join"}, {"t": "host", "a": "remove", "pid": "x"},
                 {"t": "ping", "c": float("nan")}, {"t": "settings", "mode": [], "target": {}}):
        room.receive(conn, junk)
    conn.outbox.clear()
    for _ in range(500):
        room.receive(conn, {"t": "ping", "c": 1})
    assert len(conn.outbox) <= config.MSG_BURST


def test_pages_show_the_game_name():
    from server.app import page
    for name in ("phone.html", "tv.html"):
        body = page(name).body.decode()
        assert config.GAME_NAME in body and "{{" not in body
