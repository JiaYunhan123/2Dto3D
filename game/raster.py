"""Textured software rasteriser with a real per-pixel z-buffer.

The whole world (walls, floor, ceiling, characters, apples, birds, water and
particles) goes through the same pipeline:

    world -> camera (4x4) -> near clip -> perspective/ortho projection
          -> triangle setup -> per-pixel depth test -> texture + light + fog

No painter's algorithm is used for the normal image.  Every visible triangle
writes depth, so a sprite behind a wall is hidden even when it is drawn later.
"""

from __future__ import annotations

import math

import numpy as np

from . import math3d as m3

WORLD_UP = np.array([0.0, 1.0, 0.0], dtype=np.float32)

BILLBOARD = 1
ALPHA = 2
WATER = 4
NOBACK = 8
GOD_ONLY = 16
CEILING = 32
ADDITIVE = 64
NO_DEPTH_WRITE = 128
HUGE = 256
REPEAT = 512

_QUAD_UV = np.array([(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], dtype=np.float32)
_QUAD_SIGN = np.array([(-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)], dtype=np.float32)


class Mesh:
    """A collection of textured quads."""

    __slots__ = ("rows", "center", "normal", "corners", "uv", "tex", "rect", "flags",
                 "tint", "bright", "light")

    def __init__(self):
        self.rows = []
        self.center = None

    def add(self, center, normal, hw, hh, tex, flags=0, repeat=(1.0, 1.0),
            uv=None, tint=(1.0, 1.0, 1.0), emissive=0.0):
        self.rows.append((float(center[0]), float(center[1]), float(center[2]),
                          float(normal[0]), float(normal[1]), float(normal[2]),
                          float(hw), float(hh), tex, int(flags),
                          float(repeat[0]), float(repeat[1]),
                          float(uv[0]) if uv else 0.0, float(uv[1]) if uv else 0.0,
                          float(tint[0]), float(tint[1]), float(tint[2]),
                          float(emissive)))

    def quad_wall(self, x, z, normal, height=1.55, hw=0.5, tex="wall", flags=0,
                  y=0.0, repeat=(1.0, 1.0), tint=(1.0, 1.0, 1.0), emissive=0.0):
        self.add((x, y + height * 0.5, z), normal, hw, height * 0.5, tex,
                 flags=flags, repeat=repeat, tint=tint, emissive=emissive)

    def freeze(self, atlas, light_dir, ambient=0.46, diffuse=0.54):
        n = len(self.rows)
        if n == 0:
            self.center = self.normal = self.corners = self.uv = None
            self.tex = self.rect = self.flags = self.tint = self.bright = None
            return self
        numeric = []
        for row in self.rows:
            row = list(row)
            if isinstance(row[8], str):
                row[8] = atlas.slots[row[8]]
            numeric.append(row)
        arr = np.array(numeric, dtype=np.float32)
        self.center = arr[:, 0:3]
        self.normal = arr[:, 3:6]
        self.flags = arr[:, 9].astype(np.int32)
        self.tex = arr[:, 8].astype(np.int32)
        self.tint = arr[:, 14:17]
        rep = arr[:, 10:12]
        # in-plane basis (works for vertical walls and horizontal floors)
        nrm = self.normal
        tang = np.cross(np.broadcast_to(WORLD_UP, nrm.shape), nrm)
        tl = np.linalg.norm(tang, axis=1)
        flat = tl < 1e-6
        if flat.any():
            tang[flat] = (1.0, 0.0, 0.0)
            tl[flat] = 1.0
        tang = tang / tl[:, None]
        bit = np.cross(nrm, tang)
        hw = arr[:, 6:7]
        hh = arr[:, 7:8]
        self.corners = (self.center[:, None, :]
                        + tang[:, None, :] * hw[:, :, None] * _QUAD_SIGN[None, :, 0:1]
                        + bit[:, None, :] * hh[:, :, None] * _QUAD_SIGN[None, :, 1:2])
        self.uv = _QUAD_UV[None, :, :] * rep[:, None, :]
        # texture rectangle (u0,v0,u1,v1) in atlas coordinates
        self.rect = np.zeros((n, 4), dtype=np.float32)
        for i, t in enumerate(self.tex):
            self.rect[i] = atlas.rects_by_index[int(t)] if hasattr(atlas, "rects_by_index") else atlas.rects[atlas.names[int(t)]]
        light = np.asarray(light_dir, dtype=np.float32)
        light = light / (np.linalg.norm(light) + 1e-9)
        base = ambient + diffuse * np.clip(self.normal @ light, 0.0, None)
        base = np.where((self.flags & BILLBOARD) != 0, 1.12, base)
        self.light = np.clip(base + arr[:, 17], 0.0, 2.4).astype(np.float32)
        self.bright = self.light
        return self


class SoftRenderer:
    def __init__(self, width=720, height=450, fov_y=math.radians(70), near=0.055):
        self.w = int(width)
        self.h = int(height)
        self.fov_y = fov_y
        self.near = near
        self.rgb = np.zeros((self.h, self.w, 3), dtype=np.float32)
        self.zbuf = np.zeros((self.h, self.w), dtype=np.float32)
        self.stats = {}
        self.wire_polys = []
        self.atlas = None
        self.atlas_rgb = None
        self._atlas_rgb = None
        self._atlas_f32 = None
        self._atlas_src = None
        self.depth_view = False
        self.wireframe = False
        self.last_near_clips = 0

    def resize(self, width, height):
        width, height = int(width), int(height)
        if (width, height) != (self.w, self.h):
            self.w, self.h = width, height
            self.rgb = np.zeros((self.h, self.w, 3), dtype=np.float32)
            self.zbuf = np.zeros((self.h, self.w), dtype=np.float32)

    # ------------------------------------------------------------------
    def render(self, meshes, view, eye, atlas_rgba, atlas, fpx, ortho_scale,
               light_dir, fog_colour, fog_density=0.06, god=False, time=0.0,
               max_dist=17.0):
        self.atlas = atlas_rgba
        if self._atlas_rgb is None or self._atlas_src is not atlas_rgba:
            self._atlas_rgb = np.ascontiguousarray(atlas_rgba[:, :, :3])
            self._atlas_f32 = self._atlas_rgb.astype(np.float32)
            self._atlas_src = atlas_rgba
        self.atlas_rgb = self._atlas_rgb
        self.atlas_f32 = self._atlas_f32
        self.rgb[:] = np.asarray(fog_colour, dtype=np.float32)[None, None, :]  #中文 用雾色填满背景，远处自然淡出 English fill the background with fog colour
        self.zbuf[:] = 0.0  #中文 每帧清空深度缓冲 English clear the depth buffer every frame
        self.wire_polys = []
        self.stats = {"faces": 0, "tri": 0, "pixels": 0}
        self.last_near_clips = 0
        W, H = self.w, self.h
        rot = view[:3, :3].astype(np.float32)
        tr = view[:3, 3].astype(np.float32)
        eye = np.asarray(eye, dtype=np.float32)
        fog_col = np.asarray(fog_colour, dtype=np.float32)
        for mesh in meshes:
            if mesh.center is None:
                continue
            n = len(mesh.center)
            cc = mesh.center @ rot.T + tr  #中文 面中心从世界空间变到相机空间 English move face centres from world to camera space
            nc = mesh.normal @ rot.T
            flags = mesh.flags
            # cheap cull: centre depth + back face (huge floor/ceiling quads skip depth cull)
            center_z = cc[:, 2]
            valid = np.ones(n, dtype=bool)
            nonhuge = (flags & HUGE) == 0
            valid &= (~nonhuge) | (center_z > self.near - 1.2)
            bb = (flags & BILLBOARD) == 0
            if bb.any():
                facing = np.einsum("ij,ij->i", nc, -cc)
                valid &= (~bb) | ((flags & NOBACK) != 0) | (facing > -0.15)
            if (flags & GOD_ONLY).any():
                if not god:
                    valid &= (flags & GOD_ONLY) == 0
            if (flags & CEILING).any():
                if god:
                    valid &= (flags & CEILING) == 0
            # distance cut for normal props, not the giant floor
            dist2 = np.sum((mesh.center - eye) ** 2, axis=1)
            if max_dist > 0:
                valid &= (~nonhuge) | (dist2 < max_dist * max_dist)
            if not valid.any():
                continue
            idx = np.nonzero(valid)[0]
            corners = mesh.corners[idx]
            if (flags[idx] & BILLBOARD).any():
                # build camera-facing billboards from the current camera axes
                right = view[0, :3].astype(np.float32)
                up = view[1, :3].astype(np.float32)
                bmask = (flags[idx] & BILLBOARD) != 0
                if bmask.any():
                    j = np.nonzero(bmask)[0]
                    c = mesh.center[idx[j]]
                    hw = np.linalg.norm(mesh.corners[idx[j], 1] - mesh.corners[idx[j], 0], axis=1) * 0.5
                    hh = np.linalg.norm(mesh.corners[idx[j], 3] - mesh.corners[idx[j], 0], axis=1) * 0.5
                    corners[j] = (c[:, None, :]
                                  + right[None, None, :] * hw[:, None, None] * _QUAD_SIGN[None, :, 0:1]
                                  + up[None, None, :] * hh[:, None, None] * _QUAD_SIGN[None, :, 1:2])
            cam = corners @ rot.T + tr
            zc = cam[:, :, 2]
            near_hit = (zc < self.near).any(axis=1)
            for k in range(len(idx)):
                i = idx[k]
                fl = flags[i]
                if fl & CEILING and god:
                    continue
                ccam = cam[k]
                if near_hit[k]:
                    self.last_near_clips += 1
                    ccam, uv = _clip_with_uv(ccam, mesh.uv[i], self.near)  #中文 近平面裁剪后再投影，避免除以零 English clip at the near plane before projecting
                    if len(ccam) < 3:
                        continue
                else:
                    uv = mesh.uv[i]
                z = ccam[:, 2]
                if fpx is not None:
                    invz = 1.0 / np.maximum(z, self.near)
                    px = W * 0.5 + fpx * ccam[:, 0] * invz  #中文 透视投影：屏幕 x 由 x/z 决定 English perspective projection: screen x comes from x/z
                    py = H * 0.5 - fpx * ccam[:, 1] * invz
                else:
                    invz = 1.0 / np.maximum(z, self.near)
                    px = W * 0.5 + ortho_scale * ccam[:, 0]  #中文 正交投影使用固定像素比例 English orthographic projection uses a fixed pixel scale
                    py = H * 0.5 - ortho_scale * ccam[:, 1]
                if px.max() < 0 or px.min() > W or py.max() < 0 or py.min() > H:
                    continue
                self.wire_polys.append((px, py))
                self.stats["faces"] += 1
                tex_id = int(mesh.tex[i])
                u0, v0, u1, v1 = mesh.rect[i]
                bright = float(mesh.bright[i])
                tint = mesh.tint[i]
                self._draw_poly(px, py, invz, uv[:, 0], uv[:, 1], tex_id,
                                u0, v0, u1, v1, bright, tint, fl,
                                fog_col, fog_density, time)
        # depth debug image
        if self.depth_view:
            self._make_depth_image()
        self.rgb = np.clip(self.rgb, 0, 255).astype(np.uint8)  #中文 转成 8 位 RGB 交给 pygame 显示 English convert to 8-bit RGB for pygame
        return self.rgb

    # ------------------------------------------------------------------
    def _draw_poly(self, px, py, invz, s, t, tex_id, u0, v0, u1, v1, bright,
                   tint, flags, fog_col, fog_density, time):
        soz = s * invz
        toz = t * invz
        for k in range(1, len(px) - 1):
            self._tri(px[0], py[0], px[k], py[k], px[k + 1], py[k + 1],
                      invz[0], invz[k], invz[k + 1],
                      soz[0], soz[k], soz[k + 1],
                      toz[0], toz[k], toz[k + 1],
                      tex_id, u0, v0, u1, v1, bright, tint, flags,
                      fog_col, fog_density, time)
            self.stats["tri"] += 1

    # ------------------------------------------------------------------
    def _tri(self, x0, y0, x1, y1, x2, y2,
             iz0, iz1, iz2, s0, s1, s2, t0, t1, t2,
             tex_id, u0, v0, u1, v1, bright, tint, flags,
             fog_col, fog_density, time):
        W, H = self.w, self.h
        minx = int(max(0, math.floor(min(x0, x1, x2))))
        maxx = int(min(W - 1, math.ceil(max(x0, x1, x2))))
        miny = int(max(0, math.floor(min(y0, y1, y2))))
        maxy = int(min(H - 1, math.ceil(max(y0, y1, y2))))
        if minx > maxx or miny > maxy:
            return
        area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(area) < 1e-7:
            return
        xs = np.arange(minx, maxx + 1, dtype=np.float32)[None, :] + np.float32(0.5)
        ys = np.arange(miny, maxy + 1, dtype=np.float32)[:, None] + np.float32(0.5)
        inv_area = np.float32(1.0 / area)
        w0 = ((x1 - xs) * (y2 - ys) - (x2 - xs) * (y1 - ys)) * inv_area
        w1 = ((x2 - xs) * (y0 - ys) - (x0 - xs) * (y2 - ys)) * inv_area
        w2 = np.float32(1.0) - w0 - w1
        inside = (w0 >= 0.0) & (w1 >= 0.0) & (w2 >= 0.0)
        invz = w0 * iz0 + w1 * iz1 + w2 * iz2
        sub = self.zbuf[miny:maxy + 1, minx:maxx + 1]
        mask = inside & (invz > sub)  #中文 通过覆盖测试和深度测试的像素才保留 English keep pixels that pass coverage and depth tests
        if not mask.any():
            return
        # Only shade pixels that survived both coverage and the depth test.
        ww0 = w0[mask]
        ww1 = w1[mask]
        ww2 = np.float32(1.0) - ww0 - ww1
        inv = invz[mask]
        s = (ww0 * s0 + ww1 * s1 + ww2 * s2) / inv
        t = (ww0 * t0 + ww1 * t1 + ww2 * t2) / inv
        if flags & WATER:
            s = s + np.float32(0.018) * np.sin(t * np.float32(10.0) + np.float32(time * 2.2))
            t = t + np.float32(0.018) * np.sin(s * np.float32(13.0) - np.float32(time * 1.7))
        wrap = bool(flags & REPEAT)
        if not wrap:
            wrap = s.max() > 1.0005 or s.min() < -0.0005 or t.max() > 1.0005 or t.min() < -0.0005
        if wrap:
            s -= np.floor(s)
            t -= np.floor(t)
        else:
            s = np.clip(s, 0.0, np.float32(0.9999))
            t = np.clip(t, 0.0, np.float32(0.9999))
        TW = np.float32(1024.0)
        ui = ((u0 + s * np.float32(u1 - u0)) * TW).astype(np.intp)
        vi = ((v0 + t * np.float32(v1 - v0)) * TW).astype(np.intp)
        rows, cols = np.nonzero(mask)
        if flags & ALPHA:
            texel = self.atlas[vi, ui]
            a = texel[:, 3].astype(np.float32) * np.float32(1.0 / 255.0)
            keep = a > np.float32(0.08)
            if not keep.any():
                return
            if not keep.all():
                rows = rows[keep]; cols = cols[keep]
                ui = ui[keep]; vi = vi[keep]
                a = a[keep]
                inv = inv[keep]
                texel = texel[keep]
            rgb = texel[:, :3].astype(np.float32)
        else:
            rgb = self.atlas_f32[vi, ui]
            a = None
        rgb *= np.float32(bright)  #中文 纹理颜色乘以 Lambert 光照 English multiply texture colour by Lambert lighting
        if tint[0] != 1.0 or tint[1] != 1.0 or tint[2] != 1.0:
            rgb *= tint[None, :]
        if fog_density > 0:
            # Cheap quadratic fog: visually equivalent in these short castle
            # corridors and avoids a per-pixel exp() in the software pipeline.
            depth = np.float32(1.0) / np.maximum(inv, np.float32(1e-7))
            fog = np.minimum((depth * np.float32(fog_density)) ** 2, np.float32(0.88))
            rgb += (fog_col[None, :] - rgb) * fog[:, None]
        self.stats["pixels"] += int(rows.size)
        flat = (rows + miny) * W + (cols + minx)
        rgbflat = self.rgb.reshape(-1, 3)
        if flags & ADDITIVE:
            alpha = np.ones_like(rgb[:, 0]) if a is None else a
            add = rgb * alpha[:, None]
            rgbflat[flat] = np.clip(rgbflat[flat] + add, 0, 255)
        elif flags & ALPHA:
            aa = a[:, None]
            rgbflat[flat] = np.clip(rgbflat[flat] * (np.float32(1.0) - aa) + rgb * aa, 0, 255)
        else:
            rgbflat[flat] = np.clip(rgb, 0, 255)
        if not (flags & NO_DEPTH_WRITE):
            zflat = self.zbuf.reshape(-1)
            zflat[flat] = np.maximum(zflat[flat], inv)  #中文 写入 1/z，数值越大表示越靠近相机 English store 1/z; larger means closer to the camera

    # ------------------------------------------------------------------
    def _make_depth_image(self):
        iz = self.zbuf
        z = np.where(iz > 1e-6, 1.0 / np.maximum(iz, 1e-6), 0.0)
        valid = z[z > 0.0]
        if valid.size:
            zmin, zmax = float(np.percentile(valid, 2.0)), float(np.percentile(valid, 99.5))
        else:
            zmin, zmax = 0.3, 11.0
        v = np.clip((z - zmin) / max(zmax - zmin, 1e-4), 0.0, 1.0)
        v = np.floor(v * 32.0) / 32.0          # posterised bands make depth readable
        # near = near-black, far = warm ivory, so every wall plane is distinct
        lo = np.array([20, 18, 36], dtype=np.float32)
        hi = np.array([252, 244, 228], dtype=np.float32)
        self.rgb = lo[None, None, :] + (hi - lo)[None, None, :] * v[..., None]


# ---------------------------------------------------------------------------
def _clip_with_uv(poly, uv, near):
    n = len(poly)
    if n == 0:
        return poly, uv
    out_p = []
    out_uv = []
    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]
        ua = uv[i]
        ub = uv[(i + 1) % n]
        da = a[2] - near
        db = b[2] - near
        if da >= 0:
            out_p.append(a)
            out_uv.append(ua)
        if (da >= 0) != (db >= 0):
            f = da / (da - db)
            out_p.append(a + f * (b - a))
            out_uv.append(ua + f * (ub - ua))
    if not out_p:
        return np.zeros((0, 3), dtype=np.float32), np.zeros((0, 2), dtype=np.float32)
    return np.asarray(out_p, dtype=np.float32), np.asarray(out_uv, dtype=np.float32)


def build_view(eye, fwd, right, up):
    view = np.eye(4, dtype=np.float32)
    view[0, :3] = right
    view[1, :3] = up
    view[2, :3] = fwd
    view[0, 3] = -np.dot(right, eye)
    view[1, 3] = -np.dot(up, eye)
    view[2, 3] = -np.dot(fwd, eye)
    return view


def camera_rays(view, fpx, W, H, ortho_scale=None):
    """Return a function that maps a screen pixel to a world ray."""
    inv = np.linalg.inv(view)
    origin = inv[:3, 3]

    def ray(sx, sy):
        if ortho_scale is None:
            nx = (sx - W * 0.5) / fpx
            ny = -(sy - H * 0.5) / fpx
            d = inv[:3, :3] @ np.array([nx, ny, 1.0], dtype=np.float32)
            return origin.copy(), d / np.linalg.norm(d)
        nx = (sx - W * 0.5) / ortho_scale
        ny = -(sy - H * 0.5) / ortho_scale
        o = origin + inv[:3, 0] * nx + inv[:3, 1] * ny
        d = inv[:3, :3] @ np.array([0.0, 0.0, 1.0], dtype=np.float32)
        return o, d / np.linalg.norm(d)

    return ray
