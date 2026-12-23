import config
from minigames.base import Minigame, TapLimiter, group_by, ms


class Dragon(Minigame):
    id = "dragon"
    name = "Contrattacco del drago"
    summary = "Colpite il drago, ma fermatevi quando alza lo scudo!"
    rules = ("Toccate a raffica per colpire il drago.",
             "Quando alza lo scudo FERMATEVI (lo vedete sul telefono).",
             f"Colpire lo scudo costa un cuore: ne avete {config.DRAGON_HP}.",
             "Vince chi fa più danni.")

    def start(self, now):
        self.end = now + config.DRAGON_DURATION
        self.shields = []
        t = now + self.rng.uniform(*config.DRAGON_SHIELD_GAP)
        while t < self.end:
            length = self.rng.uniform(*config.DRAGON_SHIELD_LEN)
            self.shields.append((t, t + length))
            t += length + self.rng.uniform(*config.DRAGON_SHIELD_GAP)
        self.damage = {p: 0 for p in self.pids}
        self.hp = {p: config.DRAGON_HP for p in self.pids}
        self.hurt_at = {}
        self.limiter = TapLimiter()
        self.shield_up = False

    def _shield_at(self, now):
        return next(((a, b) for a, b in self.shields if a <= now < b), None)

    def handle(self, pid, data, now):
        if data.get("a") != "tap" or now > self.end or self.hp[pid] <= 0 \
                or not self.limiter.allow(pid, now):
            return
        self.acted.add(pid)
        shield = self._shield_at(now)
        if not shield:
            self.damage[pid] += 1
        elif now >= shield[0] + config.DRAGON_GRACE \
                and now - self.hurt_at.get(pid, 0) >= config.DRAGON_PENALTY_GAP:
            self.hp[pid] -= 1
            self.hurt_at[pid] = now

    def tick(self, now):
        self.shield_up = self._shield_at(now) is not None
        standing = [p for p in self.waiting_for(self.pids) if self.hp[p] > 0]
        if now >= self.end or (self.acted and not standing and self.connected):
            self.done = True

    def ranking(self):
        return group_by(self.pids, lambda p: (self.damage[p], self.hp[p]))

    def score_text(self, pid):
        return f"{self.damage[pid]} danni"

    def tv_state(self):
        return {"deadline": ms(self.end), "shield": self.shield_up, "pids": self.pids,
                "damage": self.damage, "hp": self.hp, "maxHp": config.DRAGON_HP,
                "total": sum(self.damage.values())}

    def phone_state(self, pid):
        # gli orari dello scudo arrivano in anticipo: il telefono lo mostra senza ritardi
        return {"deadline": ms(self.end), "shields": [[ms(a), ms(b)] for a, b in self.shields],
                "damage": self.damage.get(pid, 0), "hp": self.hp.get(pid, 0),
                "maxHp": config.DRAGON_HP}
