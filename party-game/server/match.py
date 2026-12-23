"""Svolgimento della partita (completato nella tappa 3)."""


class Match:
    over = True

    def __init__(self, room, mode, target):
        self.room = room

    def receive(self, conn, msg):
        pass

    def set_connected(self, pid, connected):
        pass

    def tv_joined(self, conn):
        pass

    def remove_player(self, pid):
        pass

    def skip(self):
        pass

    def tick(self):
        pass

    def view(self, conn):
        return {"phase": "starting", "players": self.room.public_players()}
