"""Pure-NumPy 3D maths for the castle maze.

World convention (student handbook, section 4):
    X = east, Y = up, Z = south.  One world unit per maze cell.
Every transform below returns a 4x4 matrix used with *column* vectors, so
``M = T @ R @ S`` means "scale, then rotate, then translate".
"""

import numpy as np

WORLD_UP = np.array([0.0, 1.0, 0.0])


# --------------------------------------------------------------------------
# 4x4 matrix builders
# --------------------------------------------------------------------------
def translation(tx, ty, tz):
    m = np.eye(4)
    m[0, 3], m[1, 3], m[2, 3] = tx, ty, tz  #平移量放在矩阵第四列 translation goes in column four
    return m


def rotation_x(angle):
    c, s = np.cos(angle), np.sin(angle)
    return np.array([[1, 0, 0, 0], [0, c, -s, 0], [0, s, c, 0], [0, 0, 0, 1]], dtype=float)


def rotation_y(angle):
    """Rotation about +Y (increases yaw towards +X)."""
    c, s = np.cos(angle), np.sin(angle)
    return np.array([[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1]], dtype=float)


def rotation_z(angle):
    c, s = np.cos(angle), np.sin(angle)
    return np.array([[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]], dtype=float)


def scaling(sx, sy, sz):
    return np.diag([sx, sy, sz, 1.0])  #对角线缩放矩阵 diagonal scaling matrix


def transform_point(m, p):
    """Apply a 4x4 matrix to a position (w = 1)."""
    v = np.asarray(p, dtype=float)
    return (m @ np.append(v, 1.0))[:3]  #点用 w=1，平移才会生效 points use w=1, so translation applies


def transform_direction(m, d):
    """Apply only the upper-left 3x3 to a direction (w = 0)."""
    v = np.asarray(d, dtype=float)
    return (m @ np.append(v, 0.0))[:3]  #方向用 w=0，忽略平移 directions use w=0, ignoring translation


def transform_points(m, pts):
    """Vectorised transform of an (N,3) array of positions."""
    p = np.asarray(pts, dtype=float)
    h = np.concatenate([p, np.ones((p.shape[0], 1))], axis=1)
    return (h @ m.T)[:, :3]  #一次批量变换所有顶点 transform all vertices in one batch


def normalize(v):
    v = np.asarray(v, dtype=float)
    n = np.linalg.norm(v)
    if n < 1e-12:
        raise ValueError("Zero-length vector")
    return v / n


# --------------------------------------------------------------------------
# Camera basis and projections
# --------------------------------------------------------------------------
def camera_basis(eye, yaw, pitch):
    """Return forward, right and up unit vectors for an FPS camera.

    ``yaw`` grows from +Z towards +X, ``pitch`` is positive looking up.
    """
    f = np.array([np.cos(pitch) * np.sin(yaw), np.sin(pitch), np.cos(pitch) * np.cos(yaw)])
    r = normalize(np.cross(WORLD_UP, f))  #右向量由前向和世界上方叉乘得到 right vector comes from forward crossed with world up
    u = np.cross(f, r)
    return f, r, u


def look_at(eye, target, up=WORLD_UP):
    f = normalize(np.asarray(target, dtype=float) - np.asarray(eye, dtype=float))
    r = normalize(np.cross(f, up))
    u = np.cross(r, f)
    return f, r, u


def camera_matrix(f, r, u, eye):
    """World -> camera matrix using the handbook convention.

    Row 1 = dot with right, row 2 = up, row 3 = forward, so positive camera
    Z is in front of the camera.
    """
    m = np.eye(4)
    m[0, :3] = r
    m[1, :3] = u
    m[2, :3] = f
    m[0, 3] = -np.dot(r, eye)
    m[1, 3] = -np.dot(u, eye)
    m[2, 3] = -np.dot(f, eye)  #视图矩阵把世界坐标变到相机坐标 the view matrix moves world space into camera space
    return m


def project_perspective(cam, width, height, fov_y, near=0.05):
    """Camera-space points (N,3) -> screen (N,2, pixels) using section 7.3.

    sx = W/2 + f * x/z,  sy = H/2 - f * y/z,  f = H / (2 tan(fov/2)).
    Points must already be clipped to z > 0.
    """
    f = (height * 0.5) / np.tan(fov_y * 0.5)
    z = np.maximum(cam[:, 2], near)  #透视投影必须保证 z 在近平面之前 perspective projection requires z in front of the near plane
    sx = width * 0.5 + f * cam[:, 0] / z  #透视除法让近处物体更大 perspective divide makes nearer objects larger
    sy = height * 0.5 - f * cam[:, 1] / z
    return np.stack([sx, sy], axis=1), f


def project_orthographic(cam, width, height, pixels_per_unit, near=0.05):
    """Camera-space points -> screen with a constant scale (section 7.4)."""
    sx = width * 0.5 + pixels_per_unit * cam[:, 0]  #正交投影不除以 z，平行线保持平行 orthographic projection does not divide by z
    sy = height * 0.5 - pixels_per_unit * cam[:, 1]
    return np.stack([sx, sy], axis=1), pixels_per_unit


def focal_pixels(height, fov_y):
    return (height * 0.5) / np.tan(fov_y * 0.5)


# --------------------------------------------------------------------------
# Near-plane clipping (Sutherland-Hodgman, handbook section 7.6)
# --------------------------------------------------------------------------
def clip_near(poly, near=0.05):
    """Clip a camera-space polygon (N,3) against z >= near.

    Returns a new (M,3) polygon with 0 <= M <= N.  Vertices exactly on the
    plane survive.  Attributes must be interpolated by the same parameter t.
    """
    n = len(poly)
    if n == 0:
        return poly
    out = []
    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]
        da = a[2] - near
        db = b[2] - near
        if da >= 0:
            out.append(a)
        if (da >= 0) != (db >= 0):
            t = da / (da - db)
            out.append(a + t * (b - a))
    return np.array(out, dtype=float) if out else np.zeros((0, 3))


def clip_near_with_attrs(poly, attrs, near=0.05):
    """Clip position+attributes together; attrs is (N,k)."""
    n = len(poly)
    if n == 0:
        return poly, attrs
    out_p, out_a = [], []
    for i in range(n):
        a, at_a = poly[i], attrs[i]
        b, at_b = poly[(i + 1) % n], attrs[(i + 1) % n]
        da = a[2] - near
        db = b[2] - near
        if da >= 0:
            out_p.append(a)
            out_a.append(at_a)
        if (da >= 0) != (db >= 0):
            t = da / (da - db)
            out_p.append(a + t * (b - a))
            out_a.append(at_a + t * (at_b - at_a))
    if not out_p:
        return np.zeros((0, 3)), np.zeros((0, attrs.shape[1]))
    return np.array(out_p), np.array(out_a)


def signed_area(points):
    """Positive area means counter-clockwise in pygame's y-down screen space."""
    x = points[:, 0]
    y = points[:, 1]
    return 0.5 * float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def backface(points):
    """True when the projected polygon faces away from the viewer."""
    return signed_area(points) <= 0.0


# --------------------------------------------------------------------------
# Lighting helpers (section 9.1)
# --------------------------------------------------------------------------
def lambert_normal(normal, light_dir, ambient=0.25, diffuse=0.75):
    """Light direction points FROM the surface TOWARDS the light."""
    n = normalize(normal)
    nl = float(np.dot(n, normalize(light_dir)))
    return ambient + diffuse * max(0.0, nl)  #环境光加上 Lambert 漫反射 ambient light plus Lambert diffuse


def face_normal(a, b, c):
    """Outward normal from a counter-clockwise triangle (right handed)."""
    return normalize(np.cross(b - a, c - a))  #三角形叉乘得到面法线 triangle cross product produces the face normal
