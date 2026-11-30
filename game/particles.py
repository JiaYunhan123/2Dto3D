"""Small CPU particle system rendered as 3D billboards."""

from __future__ import annotations

import math
import random

import numpy as np


class Particle:
    __slots__ = ("pos", "vel", "life", "max_life", "size", "tex", "additive", "tint")

    def __init__(self, pos, vel, life, size, tex, additive, tint):
        self.pos = np.asarray(pos, dtype=np.float32).copy()
        self.vel = np.asarray(vel, dtype=np.float32).copy()
        self.life = float(life)
        self.max_life = float(life)
        self.size = float(size)
        self.tex = tex
        self.additive = bool(additive)
        self.tint = tint


class ParticleSystem:
    def __init__(self, limit=240, seed=7):
        self.items = []
        self.limit = limit
        self.rng = random.Random(seed)

    def clear(self):
        self.items.clear()

    def burst(self, pos, power=1.0, palette="rose"):
        """Rose fireworks: a few glowing sparks plus a swirl of petals."""
        if palette == "rose":
            glows = (1.0, 0.58, 0.70)
            petals = ("petal", "petal_white")
        elif palette == "star":
            glows = (0.70, 0.80, 1.0)
            petals = ("star_white", "petal_white")
        else:
            glows = (0.65, 1.0, 0.96)
            petals = ("petal", "star_white")
        n = 30
        for i in range(n):
            ang = self.rng.uniform(0.0, math.tau)
            up = self.rng.uniform(-0.15, 1.0)
            rad = math.sqrt(max(0.0, 1.0 - up * up))
            speed = self.rng.uniform(0.55, 1.65) * power
            vel = np.array([math.cos(ang) * rad, up * 0.95 + 0.35,
                            math.sin(ang) * rad], dtype=np.float32) * speed  #中文 在球面上随机取方向作为初速度 English random spherical direction becomes initial velocity
            additive = i < 12
            if additive:
                life = self.rng.uniform(0.50, 0.95)
                size = self.rng.uniform(0.080, 0.130)
                tex = "glow"
                tint = glows
            else:
                life = self.rng.uniform(0.95, 1.55)
                size = self.rng.uniform(0.055, 0.095)
                tex = petals[i % 2]
                tint = (1.0, 1.0, 1.0)
            self.items.append(Particle(pos, vel, life, size, tex, additive, tint))  #中文 前 12 个是发光火花，其余是花瓣 English the first 12 are glows, the rest are petals
        if len(self.items) > self.limit:
            del self.items[:len(self.items) - self.limit]

    def ring(self, pos, count=16):
        """A flat ripple of sparks, used when the player clicks a puddle."""
        for i in range(count):
            ang = i / count * math.tau
            vel = np.array([math.cos(ang), 0.25, math.sin(ang)], dtype=np.float32) * 0.75
            self.items.append(Particle(pos, vel, 0.7, 0.05, "glow", True,
                                       (0.55, 0.92, 1.0)))
        if len(self.items) > self.limit:
            del self.items[:len(self.items) - self.limit]

    def update(self, dt):
        alive = []
        for p in self.items:
            p.life -= dt
            if p.life <= 0.0:
                continue
            p.vel[1] -= 1.55 * dt  #中文 重力让粒子下落 English gravity pulls particles down
            p.vel *= (1.0 - 1.2 * dt)
            p.pos += p.vel * dt
            if p.pos[1] < 0.025:
                p.pos[1] = 0.025
                p.vel[1] = abs(p.vel[1]) * 0.28  #中文 落地后轻微反弹并损失能量 English particles bounce slightly and lose energy on impact
                p.vel[0] *= 0.80
                p.vel[2] *= 0.80
            alive.append(p)
        self.items = alive
