"""Tabellone: grafo orientato con un anello esterno e tre bivi interni.

Le coordinate sono in un riquadro 1420 x 1080 (la parte sinistra della TV).
"""
from collections import deque

_OUTER = (
    [(110 + 150 * i, 140) for i in range(9)]             # 0-8   in alto, verso destra
    + [(1310, 300 + 160 * i) for i in range(4)]          # 9-12  a destra, in giù
    + [(1310 - 150 * i, 940) for i in range(9)]          # 13-21 in basso, verso sinistra
    + [(110, 780 - 160 * i) for i in range(4)]           # 22-25 a sinistra, in su
)
_A = [(430, 300), (570, 390), (730, 375), (880, 325), (1025, 370), (1150, 470)]   # 26-31
_B = [(990, 790), (860, 690), (710, 680), (560, 725), (420, 650), (270, 540)]     # 32-37
_C = [(720, 525)]                                                                  # 38

_POINTS = _OUTER + _A + _B + _C

_EDGES = {i: [(i + 1) % 26] for i in range(26)}
_EDGES[2].append(26)
_EDGES.update({26: [27], 27: [28], 28: [29, 38], 29: [30], 30: [31], 31: [10]})
_EDGES[15].append(32)
_EDGES.update({32: [33], 33: [34], 34: [35], 35: [36], 36: [37], 37: [24], 38: [34]})

_TYPES = {
    "coins": (1, 4, 7, 11, 14, 19, 22, 27, 30, 33, 36, 38),
    "damage": (5, 12, 18, 23, 29, 35),
    "heal": (8, 16, 25, 31, 34),
    "event": (3, 9, 13, 21, 28, 37),
}


class Board:
    def __init__(self, points=_POINTS, edges=_EDGES, types=None, start=0):
        types = types if types is not None else {s: t for t, ids in _TYPES.items() for s in ids}
        self.start = start
        self.points = list(points)
        self.next = {i: list(edges[i]) for i in range(len(points))}
        self.prev = {i: [] for i in range(len(points))}
        for src, dests in self.next.items():
            for dst in dests:
                self.prev[dst].append(src)
        self.types = {i: types.get(i, "neutral") for i in range(len(points))}

    def __len__(self):
        return len(self.points)

    def distance(self, a, b):
        """Distanza in caselle senza tener conto del verso di marcia."""
        seen, queue = {a: 0}, deque([a])
        while queue:
            node = queue.popleft()
            if node == b:
                return seen[node]
            for other in self.next[node] + self.prev[node]:
                if other not in seen:
                    seen[other] = seen[node] + 1
                    queue.append(other)
        return len(self)

    def to_dict(self):
        return [{"id": i, "x": x, "y": y, "type": self.types[i], "next": self.next[i]}
                for i, (x, y) in enumerate(self.points)]
