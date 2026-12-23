import config
from minigames.base import Minigame, group_by, ms
from minigames.maze import Maze


def _unit(value):
    if type(value) not in (int, float) or value != value:
        return None
    return max(-1.0, min(1.0, float(value)))


class TiltBall(Minigame):
    id = "tilt_ball"
    name = "Pallina inclinabile"
    summary = "Inclina il telefono (o usa il joystick) e porta la pallina all'uscita."
    rules = ("Ognuno ha sul telefono lo stesso labirinto e la sua pallina.",
             "Inclina il telefono, oppure trascina il joystick.",
             "Vince chi arriva prima all'uscita, in basso a destra.")
    motion = True

    def start(self, now):
        self.end = now + config.BALL_DURATION
        self.maze = Maze(config.BALL_COLS, config.BALL_ROWS, self.rng)
        self.balls = {p: [0.5, 0.5, 0.0, 0.0] for p in self.pids}
        self.tilt = {p: (0.0, 0.0) for p in self.pids}
        self.finished = {}
        self.begin = self.last = now

    def handle(self, pid, data, now):
        if data.get("a") != "tilt":
            return
        x, y = _unit(data.get("x")), _unit(data.get("y"))
        if x is None or y is None:
            return
        self.tilt[pid] = (x, y)
        if abs(x) + abs(y) > 0.2:
            self.acted.add(pid)

    def set_connected(self, pid, connected, now):
        super().set_connected(pid, connected, now)
        if not connected and hasattr(self, "tilt"):
            self.tilt[pid] = (0.0, 0.0)

    def tick(self, now):
        if self.done:
            return
        elapsed = min(1.0, now - self.last)
        self.last = now
        steps = max(1, int(elapsed / 0.02) + 1)
        for pid in self.pids:
            if pid not in self.finished:
                self._move(pid, elapsed / steps, steps, now)
        waiting = [p for p in self.waiting_for(self.pids) if p not in self.finished]
        if now >= self.end or (self.finished and not waiting):
            self.done = True

    def _move(self, pid, dt, steps, now):
        x, y, vx, vy = self.balls[pid]
        ax, ay = self.tilt[pid]
        top = config.BALL_MAX_SPEED
        for _ in range(steps):
            vx += (ax * config.BALL_ACCEL - vx * config.BALL_FRICTION) * dt
            vy += (ay * config.BALL_ACCEL - vy * config.BALL_FRICTION) * dt
            vx, vy = max(-top, min(top, vx)), max(-top, min(top, vy))
            x, y, vx, vy = self.maze.collide(x + vx * dt, y + vy * dt, vx, vy, config.BALL_RADIUS)
            if abs(x - (self.maze.cols - 0.5)) < 0.3 and abs(y - (self.maze.rows - 0.5)) < 0.3:
                self.finished[pid] = now - self.begin
                break
        self.balls[pid] = [x, y, vx, vy]

    def _left(self, pid):
        """Caselle che mancano all'uscita."""
        if pid in self.finished:
            return 0
        x, y = self.balls[pid][:2]
        return self.maze.to_goal[(int(x), int(y))]

    def _progress(self, pid):
        total = self.maze.to_goal[(0, 0)]
        return round(max(0.0, 1 - self._left(pid) / total), 2) if total else 1.0

    def ranking(self):
        return group_by(self.pids, lambda p: (-self.finished.get(p, float("inf")), -self._left(p)))

    def score_text(self, pid):
        if pid in self.finished:
            return f"uscito in {self.finished[pid]:.1f} s"
        return f"a {self._left(pid)} caselle"

    def _state(self):
        return {"deadline": ms(self.end), "cols": self.maze.cols, "rows": self.maze.rows,
                "maze": self.maze.cells, "r": config.BALL_RADIUS}

    def tv_state(self):
        return {"deadline": ms(self.end), "pids": self.pids,
                "progress": {p: self._progress(p) for p in self.pids},
                "finished": {p: round(t, 1) for p, t in self.finished.items()},
                "cols": self.maze.cols, "rows": self.maze.rows, "maze": self.maze.cells,
                "balls": {p: [round(b[0], 1), round(b[1], 1)] for p, b in self.balls.items()}}

    def phone_state(self, pid):
        state = self._state()
        ball = self.balls.get(pid, [0.5, 0.5])
        state.update(x=round(ball[0], 2), y=round(ball[1], 2), done=pid in self.finished)
        return state
