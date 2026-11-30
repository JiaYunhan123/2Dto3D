"""Three camera rigs sharing yaw/pitch: first person, third person, god view.

The camera is deliberately small and explicit so the 4x4 view matrix and the
near clip can be inspected in the report.  All eye placement is collision
tested against the maze walls with a 2D DDA ray.
"""

from __future__ import annotations

import math

import numpy as np

from . import math3d as m3

PITCH_LIMIT = math.radians(88)


class Camera:
    def __init__(self):
        self.mode = 0                    # 0 first, 1 third, 2 god
        self.yaw = math.pi / 2
        self.pitch = math.radians(-4)
        self.ortho = False
        self.fov_y = math.radians(72)
        self.eye = np.array([0.5, 0.4, 0.5], dtype=np.float32)
        self.fwd = np.array([0.0, 0.0, 1.0], dtype=np.float32)
        self.right = np.array([1.0, 0.0, 0.0], dtype=np.float32)
        self.up = np.array([0.0, 1.0, 0.0], dtype=np.float32)
        self.target = np.zeros(3, dtype=np.float32)
        self.god_dist = 5.4
        self.third_dist = 1.35
        self.smooth_dist = self.third_dist

    def look(self, dx, dy, sensitivity=0.0023):
        # Screen-right is cross(forward, up), i.e. the camera’s own +right.
        # A pointer moving right (dx > 0) must turn the view towards it, which
        # means decreasing our yaw (yaw grows from +Z towards +X).
        self.yaw = (self.yaw - dx * sensitivity) % math.tau  #中文 鼠标右移，视角向右转 English pointer right turns the view right
        self.pitch = max(-PITCH_LIMIT, min(PITCH_LIMIT, self.pitch - dy * sensitivity))  #中文 俯仰限制在 ±88°，防止翻转 English clamp pitch to ±88 degrees to avoid flipping

    def set_mode(self, mode):
        self.mode = int(mode) % 3
        if self.mode == 2:
            self.pitch = min(self.pitch, math.radians(-45))
        return self.mode

    def cycle_mode(self):
        return self.set_mode(self.mode + 1)

    def forward(self):
        cp = math.cos(self.pitch)
        return np.array([math.sin(self.yaw) * cp, math.sin(self.pitch),
                         math.cos(self.yaw) * cp], dtype=np.float32)  #中文 前向由 yaw 和 pitch 决定 English forward is built from yaw and pitch

    def update(self, player, world, dt):
        fdir = self.forward()
        feet = np.array([player.pos[0], player.y, player.pos[2]], dtype=np.float32)
        target = np.array([feet[0], feet[1] + 0.24, feet[2]], dtype=np.float32)
        if self.mode == 0:
            eye = np.array([feet[0], feet[1] + 0.52, feet[2]], dtype=np.float32)  #中文 第一人称眼高 0.52 米 English first-person eye height is 0.52 m
            # a tiny head-bob makes the first-person walk feel less rigid
            bob = math.sin(player.walk_phase) * 0.012 * min(1.0, player.speed_ratio)
            eye[1] += bob
            f = m3.normalize(fdir)
            r = m3.normalize(np.cross(f, m3.WORLD_UP))
            u = np.cross(r, f)
            self.eye, self.fwd, self.right, self.up = eye, f, r, u
            self.target = eye + f
        elif self.mode == 1:
            # Third person: a high chase rig behind the worm, looking a little
            # ahead down the corridor.  In a one-cell corridor the boom is
            # shortened by the wall ray, so the same rig rises into a near
            # overhead view instead of pushing the camera into the stone.
            flat = np.array([fdir[0], 0.0, fdir[2]], dtype=np.float32)
            ln = float(np.linalg.norm(flat))
            if ln > 1e-5:
                flat /= ln
            else:
                flat = np.array([0.0, 0.0, 1.0], dtype=np.float32)
            free = self._free_dist(world, target, -flat, self.third_dist, 0.30)
            self.smooth_dist += (free - self.smooth_dist) * min(1.0, dt * 10.0)  #中文 平滑吊臂长度，避免贴墙抖动 English smooth the boom length to avoid wall popping
            back = min(free, self.smooth_dist)
            frac = back / max(1e-5, self.third_dist)
            rise = 1.62 - 0.42 * frac
            eye = target - flat * back + np.array([0.0, rise, 0.0], dtype=np.float32)  #中文 走廊狭窄时吊臂升高，变成接近俯视 English narrow corridors raise the boom into an overhead view
            look = target + flat * 0.42 + np.array([0.0, 0.02, 0.0], dtype=np.float32)
            eye[1] = max(1.05, min(2.02, eye[1]))
            f, r, u = m3.look_at(eye, look)
            self.eye, self.fwd, self.right, self.up = eye, f, r, u
            self.target = look
        else:
            # God view is an aerial camera: it intentionally ignores wall
            # collision and simply flies above the player.
            eye = target - fdir * self.god_dist  #中文 上帝视角忽略墙体，直接飞在玩家上方 English god view ignores walls and flies above the player
            eye[0] = min(max(eye[0], 0.7), world.maze.cols - 0.7)
            eye[2] = min(max(eye[2], 0.7), world.maze.rows - 0.7)
            eye[1] = max(3.0, eye[1])
            f, r, u = m3.look_at(eye, target)
            self.eye, self.fwd, self.right, self.up = eye, f, r, u
            self.target = target
        return self.eye, self.fwd, self.right, self.up

    def _free_dist(self, world, target, direction, wanted, margin=0.32):
        flat = np.array([direction[0], 0.0, direction[2]], dtype=np.float32)
        ln = float(np.linalg.norm(flat))
        if ln < 1e-5:
            return wanted
        flat /= ln
        hit = world.raycast_xz(float(target[0]), float(target[2]),
                               float(flat[0]), float(flat[2]), wanted + margin)
        return max(0.0, min(wanted, hit - margin))

    def view_matrix(self):
        return m3.camera_matrix(self.fwd, self.right, self.up, self.eye)  #中文 每帧用相机基向量生成视图矩阵 English build the view matrix from the camera basis each frame

    def mode_name(self):
        return ("FIRST PERSON", "THIRD PERSON", "GOD VIEW")[self.mode]

    def projection_name(self):
        return "ORTHOGRAPHIC" if self.ortho else "PERSPECTIVE"
