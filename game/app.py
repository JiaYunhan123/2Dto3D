"""Game shell: fixed-step-ish loop, state machine, HUD and input.

The world is rendered by game.raster.SoftRenderer, whose default path is a
per-pixel textured z-buffer.  Pygame is used for the window, input, the HUD and
the final upscale, never as a substitute for 3D visibility.
"""

from __future__ import annotations

import math
import os
import time

import numpy as np
import pygame

from .art import THEMES
from .camera import Camera
from .particles import ParticleSystem
from .raster import SoftRenderer
from .world import World, PLAYER_R

WINDOW = (1120, 700)  #中文 窗口尺寸，内部低分辨率再放大 English window size; the low-res buffer is upscaled
QUALITIES = [(640, 400), (576, 360), (512, 320), (480, 300), (448, 280),
             (384, 240), (360, 225)]  #中文 可选内部渲染分辨率，默认 360x225 English selectable internal resolutions, default 360x225
DEFAULT_QUALITY = 6  #中文 默认 360x225，保证 20+ FPS English default 360x225 keeps 20+ FPS

INK = (34, 24, 42)
CREAM = (255, 246, 238)
DIM = (222, 210, 220)
GOLD = (236, 188, 112)


def _fmt_time(t):
    t = max(0.0, float(t))
    return f"{int(t) // 60:02d}:{int(t) % 60:02d}"


class Game:
    def __init__(self, window=WINDOW, quality=DEFAULT_QUALITY, headless=False):
        pygame.init()
        pygame.font.init()
        self.headless = bool(headless)
        self.window = tuple(window)
        flags = pygame.RESIZABLE if not headless else 0
        self.screen = pygame.display.set_mode(self.window, flags)
        pygame.display.set_caption("Rose Ribbon - A Castle Maze")
        self.clock = pygame.time.Clock()

        self.quality = int(quality) % len(QUALITIES)
        w, h = QUALITIES[self.quality]
        self.renderer = SoftRenderer(w, h)  #中文 默认渲染器就是逐像素 z-buffer English the default renderer is the per-pixel z-buffer
        self.camera = Camera()
        self.particles = ParticleSystem()
        self.world = World(0)

        self.state = "playing"        # playing | paused | levelclear | victory
        self.running = True
        self.time = 0.0
        self.level_time = 0.0
        self.total_time = 0.0
        self.level = 0
        self.score = 0
        self.resets = 0
        self.shots = 0
        self.fps = 0.0
        self.frame_ms = 0.0
        self.fire_cd = 0.0
        self.ignore_motion = 0
        self.grabbed = False
        self.wireframe = False
        self.depth_view = False
        self.water_anim = True
        self.aim_mode = True
        self.jump_request = False
        self.level_bonus = 0
        self.level_time_done = 0.0
        self.message = ""
        self.message_t = 0.0
        self.flash = 0.0
        self.frame_rect = (0, 0, *self.screen.get_size())
        self.paused_from = "playing"

        self.fonts = {}
        self.small_surface = None
        self._last_small_key = None

        # No title or instruction screen: the player opens straight into the
        # first garden, with the level name as a short in-world banner.
        self.new_game()

    # ------------------------------------------------------------------
    # fonts and text
    def _font(self, size, bold=False):
        key = (int(size), bool(bold))
        f = self.fonts.get(key)
        if f is None:
            try:
                f = pygame.font.SysFont("georgia", int(size), bold=bold)
            except Exception:
                f = pygame.font.Font(None, int(size))
            self.fonts[key] = f
        return f

    def _text(self, s, size, color, pos, anchor="topleft", bold=False, shadow=True):
        f = self._font(size, bold)
        img = f.render(str(s), True, color)
        rect = img.get_rect()
        setattr(rect, anchor, (int(pos[0]), int(pos[1])))
        if shadow:
            sh = f.render(str(s), True, (12, 8, 18))
            shr = sh.get_rect()
            setattr(shr, anchor, (int(pos[0]) + 1, int(pos[1]) + 1))
            self.screen.blit(sh, shr)
        self.screen.blit(img, rect)
        return rect

    def _panel(self, rect, alpha=170, border=GOLD, radius=10):
        x, y, w, h = [int(v) for v in rect]
        s = pygame.Surface((max(1, w), max(1, h)), pygame.SRCALPHA)
        s.fill((24, 16, 32, alpha))
        pygame.draw.rect(s, (14, 9, 20, min(255, alpha + 30)), s.get_rect(), 0,
                         border_radius=radius)
        pygame.draw.rect(s, (*border, 110), s.get_rect(), 1, border_radius=radius)
        self.screen.blit(s, (x, y))

    # ------------------------------------------------------------------
    # state helpers
    def _grab(self):
        if self.headless:
            self.grabbed = True
            return
        try:
            pygame.event.set_grab(True)
            pygame.mouse.set_visible(False)
            pygame.mouse.set_pos(self.screen.get_width() // 2,
                                 self.screen.get_height() // 2)
            self.ignore_motion = 4
            self.grabbed = True
        except pygame.error:
            self.grabbed = False

    def _release(self):
        self.grabbed = False
        if self.headless:
            return
        try:
            pygame.event.set_grab(False)
            pygame.mouse.set_visible(True)
        except pygame.error:
            pass

    def _queue_message(self, text, seconds=2.4):
        self.message = text
        self.message_t = float(seconds)
        self.world.message = text
        self.world.message_t = float(seconds)

    def new_game(self):
        self.score = 0
        self.total_time = 0.0
        self.resets = 0
        self.load_level(0)

    def load_level(self, index):
        self.level = int(index) % len(THEMES)
        self.world = World(self.level)
        self.camera = Camera()
        self.camera.yaw = self.world.player.yaw
        self.camera.pitch = math.radians(-5)
        self.camera.fov_y = math.radians(72)
        self.camera.set_mode(0)
        self.particles.clear()
        self.level_time = 0.0
        self.level_bonus = 0
        self.level_time_done = 0.0
        self.state = "playing"
        self.fire_cd = 0.0
        self.jump_request = False
        self.message = ""
        self.message_t = 0.0
        self.world.message = ""
        self.world.message_t = 0.0
        self._grab()
        theme = self.world.theme
        self._queue_message(f"LEVEL {theme['name']}  -  {theme['title']}", 3.2)

    def _next_level(self):
        if self.level + 1 < len(THEMES):
            self.load_level(self.level + 1)
        else:
            self.state = "victory"
            self._release()
            self._queue_message("All three gardens restored", 5.0)

    def toggle_pause(self):
        if self.state == "playing":
            self.paused_from = "playing"
            self.state = "paused"
            self._release()
        elif self.state == "paused":
            self.state = "playing"
            self._grab()

    # ------------------------------------------------------------------
    # interaction
    def teleport(self, cell, yaw=None):
        """Debug/test helper: move the player to a maze cell."""
        p = self.world.player
        p.pos = np.array([cell[0] + 0.5, 0.0, cell[1] + 0.5], dtype=np.float32)
        p.y = 0.0
        p.vy = 0.0
        if yaw is not None:
            p.yaw = float(yaw)
        self.camera.yaw = p.yaw

    def fire(self):
        if self.state != "playing" or self.fire_cd > 0:
            return
        self.fire_cd = 0.11  #中文 攻击冷却，避免一次点击刷出太多粒子 English attack cooldown prevents particle spam
        eye = np.asarray(self.camera.eye, dtype=np.float32)
        fwd = np.asarray(self.camera.fwd, dtype=np.float32)
        palette = self.world.theme["key"]
        if self.aim_mode:
            hit = self._aim_point(eye, fwd)  #中文 从相机发射射线，命中墙或地面 English cast a ray from the camera to wall or floor
        else:
            hit = eye + fwd * 1.05
            hit[1] = max(0.04, float(hit[1]))
        self.particles.burst(hit, power=1.0, palette=palette)
        # a little ripple if the rose lands in a puddle
        for p in self.world.puddles:
            dx = hit[0] - p.pos[0]; dz = hit[2] - p.pos[2]
            if dx * dx + dz * dz < (p.radius * 1.15) ** 2 and hit[1] < 0.20:
                self.particles.ring(np.array([p.pos[0], 0.05, p.pos[2]], dtype=np.float32))
                break
        self.flash = 0.10

    def _aim_point(self, eye, fwd):
        h = math.hypot(float(fwd[0]), float(fwd[2]))
        t_wall = 99.0
        if h > 1e-4:
            dist = self.world.raycast_xz(float(eye[0]), float(eye[2]),
                                         float(fwd[0]) / h, float(fwd[2]) / h, 8.0)
            t_wall = dist / h
        t_floor = 99.0
        if fwd[1] < -1e-4:
            t_floor = max(0.0, -float(eye[1]) / float(fwd[1]))
        t = min(t_wall, t_floor, 7.0)
        if t >= 98.0:
            t = 1.6
        hit = eye + fwd * t
        if t_wall <= t_floor:
            hit -= fwd * 0.06
        else:
            hit[1] = 0.045
        return hit

    def screenshot(self):
        folder = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                              "assets", "screenshots")
        os.makedirs(folder, exist_ok=True)
        self.shots += 1
        path = os.path.join(folder, f"shot_{self.shots:02d}.png")
        pygame.image.save(self.screen, path)
        self._queue_message(f"Saved {os.path.basename(path)}", 1.8)
        return path

    def _set_quality(self, index):
        self.quality = int(index) % len(QUALITIES)
        self.renderer.resize(*QUALITIES[self.quality])
        self._small_surface = None
        self._queue_message(f"Internal resolution {QUALITIES[self.quality][0]}x"
                            f"{QUALITIES[self.quality][1]}", 1.8)

    # ------------------------------------------------------------------
    def handle_event(self, e):
        if e.type == pygame.QUIT:
            self.running = False
            return
        if e.type == pygame.VIDEORESIZE:
            try:
                self.screen = pygame.display.set_mode((max(480, e.w), max(360, e.h)),
                                                      pygame.RESIZABLE)
            except pygame.error:
                pass
            return
        if e.type == pygame.KEYDOWN:
            self._on_key(e.key)
        elif e.type == pygame.MOUSEMOTION:
            if self.state == "playing" and self.grabbed:
                if self.ignore_motion > 0:
                    self.ignore_motion -= 1
                else:
                    self.camera.look(e.rel[0], e.rel[1])  #中文 鼠标移动控制视角 English mouse movement controls the view
        elif e.type == pygame.MOUSEBUTTONDOWN:
            if e.button == 1:
                if self.state == "playing":
                    if not self.grabbed:
                        self._grab()
                    else:
                        self.fire()

    def _on_key(self, key):
        if key in (pygame.K_ESCAPE,):
            if self.state in ("playing", "paused"):
                self.toggle_pause()
            return
        if key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if self.state == "paused":
                self.toggle_pause()
            elif self.state == "levelclear":
                self._next_level()
            elif self.state == "victory":
                self.new_game()
            return
        if key == pygame.K_SPACE:
            if self.state == "playing":
                self.jump_request = True
            return
        if key == pygame.K_r and self.state in ("playing", "paused", "levelclear"):
            self.new_game()
            return
        if self.state not in ("playing", "paused"):
            return
        if key in (pygame.K_F1, pygame.K_j):
            self.wireframe = not self.wireframe
        elif key in (pygame.K_F3, pygame.K_k):
            self.depth_view = not self.depth_view
            self.renderer.depth_view = self.depth_view
        elif key in (pygame.K_F5, pygame.K_l):
            self._set_quality(self.quality - 1)
        elif key == pygame.K_F6:
            self.water_anim = not self.water_anim
        elif key == pygame.K_F7:
            self.aim_mode = not self.aim_mode
        elif key == pygame.K_F12:
            self.screenshot()
        elif key == pygame.K_p:
            self.camera.ortho = not self.camera.ortho
        elif key in (pygame.K_1, pygame.K_KP1):
            self.camera.set_mode(0)
        elif key in (pygame.K_2, pygame.K_KP2):
            self.camera.set_mode(1)
        elif key in (pygame.K_3, pygame.K_KP3):
            self.camera.set_mode(2)
        elif key == pygame.K_f:
            self.fire()

    # ------------------------------------------------------------------
    def update(self, dt):
        dt = max(0.0, min(0.05, float(dt)))
        self.time += dt
        self.fire_cd = max(0.0, self.fire_cd - dt)
        self.flash = max(0.0, self.flash - dt * 6.0)
        if self.message_t > 0:
            self.message_t = max(0.0, self.message_t - dt)
        if self.state == "paused":
            return
        if self.state == "playing":
            self.level_time += dt
            self.total_time += dt
            keys = pygame.key.get_pressed()
            forward = float(keys[pygame.K_w]) - float(keys[pygame.K_s])  #中文 W/S 沿视线前后移动 English W/S move along the view direction
            strafe = float(keys[pygame.K_d]) - float(keys[pygame.K_a])  #中文 A/D 相对相机左右平移 English A/D strafe left and right relative to the camera
            sprint = bool(keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT])
            player = self.world.player
            player.move(dt, forward, strafe, self.jump_request, sprint, self.world,
                        self.camera.yaw)
            self.jump_request = False
            self.camera.update(player, self.world, dt)
            events = self.world.update(dt, player, self.water_anim)
            self.particles.update(dt)
            if events["apple"]:
                self.score += 50 if events["apple"] == "silver" else 100
                self._queue_message(f"{'Gold' if events['apple'] == 'gold' else 'Silver'}"
                                    f" apple  +{100 if events['apple'] == 'gold' else 50}", 1.8)
            if events["reset"]:
                self.resets += 1
                player.reset(self.world.start)
                self.camera.yaw = player.yaw
                self.camera.pitch = math.radians(-5)
                if events["reset"] == "bird":
                    self._queue_message("A castle bird bumped you back to the start", 2.2)
                else:
                    self._queue_message("The water pulled you back to the start", 2.2)
                self.flash = 0.35
            if events.get("locked") and self.message_t <= 0.05:
                left = sum(1 for a in self.world.apples if not a.taken)
                self._queue_message(f"The finish is sealed - {left} apple{'s' if left != 1 else ''} remaining", 2.4)
            if events["finish"]:
                self.level_bonus = 250
                self.score += self.level_bonus
                self.level_time_done = self.level_time
                self.state = "levelclear"
                self._release()
                self._queue_message(f"Level {self.world.theme['name']} complete", 3.0)
        else:
            # level clear / victory: keep the garden breathing, but do not move
            self.particles.update(dt)

    # ------------------------------------------------------------------
    def draw(self):
        cam = self.camera
        mode = cam.mode
        W, H = self.renderer.w, self.renderer.h
        fpx = None if cam.ortho else H * 0.5 / math.tan(cam.fov_y * 0.5)  #中文 透视焦距；正交模式不使用它 English perspective focal length; unused in orthographic mode
        ortho_scale = H / (8.6 if mode < 2 else 11.5)
        dyn = self.world.build_dynamic(self.world.player, self.time, mode, self.particles.items)
        img = self.renderer.render(  #中文 所有静态和动态几何都走同一条渲染管线 English all static and dynamic geometry share one pipeline
            (self.world.static, dyn), cam.view_matrix(), cam.eye,
            self.world.atlas.rgba, self.world.atlas, fpx, ortho_scale,
            self.world.theme["light"], self.world.theme["fog"],
            fog_density=0.090, god=(mode == 2),
            time=(self.time if self.water_anim else 0.0), max_dist=11.0)
        small = pygame.image.frombuffer(img, (W, H), "RGB")
        if self.wireframe:
            layer = small.copy()
            for poly in self.renderer.wire_polys:
                if len(poly[0]) < 2:
                    continue
                pts = [(float(x), float(y)) for x, y in zip(poly[0], poly[1])]
                pygame.draw.lines(layer, (255, 226, 148), True, pts, 1)
            small = layer
        elif self.depth_view:
            # renderer already replaced the image with its depth palette
            pass
        self.small_surface = small
        self._present(small, (W, H))
        self._draw_hud()  #中文 HUD 最后画，不参与 3D 深度测试 English HUD is drawn last and bypasses 3D depth
        return small

    def _present(self, small, source_size):
        sw, sh = source_size
        win_w, win_h = self.screen.get_size()
        scale = min(win_w / sw, win_h / sh)
        tw, th = max(1, int(sw * scale)), max(1, int(sh * scale))
        if (tw, th) != (sw, sh):
            frame = pygame.transform.smoothscale(small, (tw, th))  #中文 低分辨率画面平滑放大到窗口 English upscale the low-res frame to the window
        else:
            frame = small
        x = (win_w - tw) // 2
        y = (win_h - th) // 2
        self.screen.fill((10, 7, 14))
        self.screen.blit(frame, (x, y))
        self.frame_rect = (x, y, tw, th)

    # ------------------------------------------------------------------
    def _draw_hud(self):
        win_w, win_h = self.screen.get_size()
        th = self.world.theme
        accent = th["gold"]
        # top-left garden name
        self._panel((18, 16, 328, 66), alpha=150, border=accent)
        self._text(f"{th['name']}   {th['title'].upper()}", 19, CREAM, (34, 27), bold=True)
        self._text(th["subtitle"], 13, DIM, (35, 53))
        # top-right score / time / level
        self._panel((win_w - 278, 16, 260, 66), alpha=150, border=accent)
        self._text(f"SCORE  {self.score:04d}", 19, CREAM, (win_w - 258, 27), bold=True)
        self._text(f"TIME  {_fmt_time(self.total_time)}     LEVEL {self.level + 1}/3",
                   13, DIM, (win_w - 258, 55))
        # apples, under the score panel
        taken = [a.taken for a in self.world.apples]
        for i, gold in enumerate([False, False, False, True]):
            x = win_w - 256 + i * 30
            y = 98
            col = (246, 196, 82) if gold else (232, 96, 132)
            if i < len(taken) and taken[i]:
                pygame.draw.circle(self.screen, (110, 96, 108), (x, y), 6, 1)
            else:
                pygame.draw.circle(self.screen, col, (x, y), 6)
                pygame.draw.circle(self.screen, (255, 244, 226), (x - 2, y - 2), 2)
        # controls
        self._panel((18, win_h - 116, 556, 98), alpha=142, border=accent)
        lines = [
            "WASD move   SPACE jump   SHIFT sprint",
            "MOUSE look   LMB / F rose fireworks   1 2 3 camera",
            "P projection   F1 wire   F3 depth   F5 quality",
            "F6 water   F7 aim   F12 shot   ESC pause   R restart",
        ]
        for i, line in enumerate(lines):
            self._text(line, 13, CREAM if i < 2 else DIM,
                       (34, win_h - 103 + i * 20), bold=False)
        # right: diagnostics + sprint
        self._panel((win_w - 286, win_h - 116, 268, 98), alpha=142, border=accent)
        self._text(f"FPS {self.fps:5.1f}   frame {self.frame_ms:5.1f} ms", 14, CREAM,
                   (win_w - 268, win_h - 103), bold=True)
        self._text(f"{QUALITIES[self.quality][0]}x{QUALITIES[self.quality][1]} internal",
                   13, DIM, (win_w - 268, win_h - 82))
        self._text(f"{self.camera.mode_name()}  |  {self.camera.projection_name()}", 12,
                   DIM, (win_w - 268, win_h - 64))
        self._text(f"water {'ON' if self.water_anim else 'OFF'}   aim {'RAY' if self.aim_mode else 'FRONT'}",
                   12, DIM, (win_w - 268, win_h - 46))
        # stamina bar
        bx = win_w // 2 - 90
        by = win_h - 28
        pygame.draw.rect(self.screen, (40, 28, 42), (bx, by, 180, 9), border_radius=4)
        f = max(0.0, min(1.0, self.world.player.stamina))
        pygame.draw.rect(self.screen, (226, 150, 182), (bx, by, int(180 * f), 9),
                         border_radius=4)
        self._text("SPRINT", 10, DIM, (bx + 188, by - 2))
        # crosshair
        fx, fy, fw, fh = self.frame_rect
        cx, cy = fx + fw // 2, fy + fh // 2
        pygame.draw.circle(self.screen, (255, 240, 230), (cx, cy), 5, 1)
        pygame.draw.circle(self.screen, (255, 240, 230), (cx, cy), 1)
        pygame.draw.line(self.screen, (255, 240, 230), (cx - 9, cy), (cx - 6, cy), 1)
        pygame.draw.line(self.screen, (255, 240, 230), (cx + 6, cy), (cx + 9, cy), 1)
        # status message
        if self.message_t > 0 and self.message:
            f = self._font(16)
            w = f.size(self.message)[0] + 34
            self._panel((win_w // 2 - w // 2, 96, w, 34), alpha=168, border=accent, radius=8)
            self._text(self.message, 16, CREAM, (win_w // 2, 113), anchor="center")
        if self.state == "paused":
            self._overlay_card("PAUSED", "The garden waits for you.",
                               "ENTER or ESC resume   R restart")
        elif self.state == "levelclear":
            self._overlay_card(f"LEVEL {th['name']} COMPLETE",
                               f"Apples collected.  Score {self.score}  -  Time {_fmt_time(self.level_time_done)}",
                               "ENTER next garden")
        elif self.state == "victory":
            self._overlay_card("ALL THREE GARDENS RESTORED",
                               f"Final score {self.score}  -  Total time {_fmt_time(self.total_time)}",
                               "ENTER play again")
        if self.flash > 0:
            s = pygame.Surface((win_w, win_h), pygame.SRCALPHA)
            s.fill((210, 120, 150, int(50 * self.flash)))
            self.screen.blit(s, (0, 0))

    def _overlay_card(self, title, line, hint):
        win_w, win_h = self.screen.get_size()
        w, h = 640, 210
        x, y = (win_w - w) // 2, (win_h - h) // 2
        self._panel((x, y, w, h), alpha=210, border=self.world.theme["gold"], radius=14)
        self._text(title, 30, CREAM, (win_w // 2, y + 54), anchor="center", bold=True)
        self._text(line, 17, DIM, (win_w // 2, y + 102), anchor="center")
        self._text(hint, 15, self.world.theme["gold"], (win_w // 2, y + 156),
                   anchor="center", bold=True)

    # ------------------------------------------------------------------
    def step(self, dt):
        t0 = time.perf_counter()
        self.update(dt)
        self.draw()
        pygame.display.flip()
        self.frame_ms = (time.perf_counter() - t0) * 1000.0
        inst = 1000.0 / max(0.0001, self.frame_ms)
        self.fps = self.fps * 0.88 + inst * 0.12 if self.fps > 0 else inst
        return self.frame_ms

    def run(self, max_frames=None):
        frames = 0
        while self.running:
            dt = self.clock.tick(60) / 1000.0
            for e in pygame.event.get():
                self.handle_event(e)
            self.step(dt)
            frames += 1
            if max_frames is not None and frames >= max_frames:
                break
        return frames


def main(argv=None):
    import sys
    argv = sys.argv[1:] if argv is None else argv
    Game().run()


if __name__ == "__main__":
    main()
