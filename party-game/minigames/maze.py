"""Labirinto a griglia e urti della pallina (coordinate in caselle)."""
from collections import deque

# bit di muro per ogni casella
N, E, S, W = 1, 2, 4, 8
STEPS = ((N, S, 0, -1), (E, W, 1, 0), (S, N, 0, 1), (W, E, -1, 0))


class Maze:
    def __init__(self, cols, rows, rng):
        self.cols, self.rows = cols, rows
        self.cells = [15] * (cols * rows)
        seen, stack = {(0, 0)}, [(0, 0)]
        while stack:
            x, y = stack[-1]
            options = [(wall, back, x + dx, y + dy) for wall, back, dx, dy in STEPS
                       if 0 <= x + dx < cols and 0 <= y + dy < rows and (x + dx, y + dy) not in seen]
            if not options:
                stack.pop()
                continue
            wall, back, nx, ny = rng.choice(options)
            self.cells[y * cols + x] &= ~wall
            self.cells[ny * cols + nx] &= ~back
            seen.add((nx, ny))
            stack.append((nx, ny))
        self.to_goal = self._distances((cols - 1, rows - 1))

    def _distances(self, goal):
        dist, queue = {goal: 0}, deque([goal])
        while queue:
            x, y = queue.popleft()
            for wall, _, dx, dy in STEPS:
                nxt = (x + dx, y + dy)
                if not self.cells[y * self.cols + x] & wall and nxt not in dist:
                    dist[nxt] = dist[(x, y)] + 1
                    queue.append(nxt)
        return dist

    def segments(self, x, y):
        """Muri (segmenti) delle caselle attorno a quella indicata."""
        for cy in range(max(0, y - 1), min(self.rows, y + 2)):
            for cx in range(max(0, x - 1), min(self.cols, x + 2)):
                walls = self.cells[cy * self.cols + cx]
                if walls & N:
                    yield cx, cy, cx + 1, cy
                if walls & S:
                    yield cx, cy + 1, cx + 1, cy + 1
                if walls & W:
                    yield cx, cy, cx, cy + 1
                if walls & E:
                    yield cx + 1, cy, cx + 1, cy + 1

    def collide(self, x, y, vx, vy, radius):
        """Spinge la pallina fuori dai muri e ferma la velocità contro di essi."""
        for _ in range(2):
            for x1, y1, x2, y2 in self.segments(int(x), int(y)):
                px = min(max(x, x1), x2)
                py = min(max(y, y1), y2)
                dx, dy = x - px, y - py
                dist = (dx * dx + dy * dy) ** 0.5
                if 0 < dist < radius:
                    nx, ny = dx / dist, dy / dist
                    x, y = px + nx * radius, py + ny * radius
                    into = vx * nx + vy * ny
                    if into < 0:
                        vx, vy = vx - into * nx, vy - into * ny
        x = min(max(x, radius), self.cols - radius)
        y = min(max(y, radius), self.rows - radius)
        return x, y, vx, vy
