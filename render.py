#!/usr/bin/env python3
"""Noderunners conference backdrop — evolves, does not loop.

Squares, thick traces, slow full-screen color wipes (black / white / #FD6D00).
Time is elapsed seconds. Motion is hashed noise, not a cycle.
"""

from __future__ import annotations

import argparse
import math
import os
import subprocess
import sys

import cairo

WIDTH = 1920
HEIGHT = 1080
FPS = 30
DURATION = 180.0

ORANGE = (253 / 255, 109 / 255, 0.0)
BLACK = (0.0, 0.0, 0.0)
WHITE = (1.0, 1.0, 1.0)
INK = (29 / 255, 29 / 255, 27 / 255)
COLORS = (ORANGE, BLACK, WHITE)
WIPE_KINDS = ("left", "right", "down", "up", "square")

HOLD_MIN, HOLD_MAX = 10.0, 18.0
WIPE_MIN, WIPE_MAX = 4.5, 7.5


def clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if v < lo else hi if v > hi else v


def ease(u: float) -> float:
    u = clamp(u)
    return u * u * (3.0 - 2.0 * u)


def hash01(n: float) -> float:
    x = math.sin(n * 127.1 + 311.7) * 43758.5453123
    return x - math.floor(x)


def value_noise(x: float) -> float:
    i = math.floor(x)
    f = x - i
    u = ease(f)
    return hash01(i) * (1.0 - u) + hash01(i + 1.0) * u


def fbm(x: float, octaves: int = 4) -> float:
    v = 0.0
    a = 0.5
    f = 1.0
    s = 0.0
    for _ in range(octaves):
        v += a * (value_noise(x * f) * 2.0 - 1.0)
        s += a
        a *= 0.5
        f *= 2.09
    return v / s if s else 0.0


def drift(sec: float, seed: float, amp: float) -> float:
    return amp * fbm(sec * 0.028 + seed * 13.17)


def set_rgb(ctx: cairo.Context, rgb, alpha: float = 1.0) -> None:
    ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], clamp(alpha))


def theme(bg):
    if bg is BLACK:
        return BLACK, ORANGE, WHITE
    if bg is WHITE:
        return WHITE, INK, ORANGE
    return ORANGE, INK, WHITE


def color_of(k: int):
    prev = 0
    c = 0
    if k <= 0:
        return ORANGE
    for j in range(1, k + 1):
        choices = [i for i in range(3) if i != prev]
        c = choices[int(hash01(j * 19.17 + 0.3) * len(choices)) % len(choices)]
        prev = c
    return COLORS[c]


def hold_len(k: int) -> float:
    return HOLD_MIN + hash01(k + 0.11) * (HOLD_MAX - HOLD_MIN)


def wipe_len(k: int) -> float:
    return WIPE_MIN + hash01(k + 0.77) * (WIPE_MAX - WIPE_MIN)


def wipe_kind(k: int) -> str:
    return WIPE_KINDS[int(hash01(k + 2.3) * len(WIPE_KINDS)) % len(WIPE_KINDS)]


def wipe_origin(k: int) -> tuple[float, float]:
    return 0.18 + 0.64 * hash01(k + 4.1), 0.18 + 0.64 * hash01(k + 5.2)


def at_seconds(sec: float):
    """bg_from, bg_to, wipe kind or None, wipe u, geometry alpha."""
    t = 0.0
    k = 0
    sec = max(0.0, sec)
    while True:
        h = hold_len(k)
        if sec < t + h:
            return color_of(k), color_of(k), None, 0.0, 1.0, (0.5, 0.5)
        t += h
        w = wipe_len(k)
        if sec < t + w:
            raw = (sec - t) / w
            fade = abs(2.0 * raw - 1.0) ** 0.65
            return color_of(k), color_of(k + 1), wipe_kind(k), ease(raw), fade, wipe_origin(k)
        t += w
        k += 1


def fill_sq(ctx: cairo.Context, x: float, y: float, half: float, rgb, alpha: float = 1.0) -> None:
    ctx.rectangle(x - half, y - half, half * 2.0, half * 2.0)
    set_rgb(ctx, rgb, alpha)
    ctx.fill()


def stroke_sq(ctx: cairo.Context, x: float, y: float, half: float, rgb, width: float, alpha: float = 1.0) -> None:
    ctx.rectangle(x - half, y - half, half * 2.0, half * 2.0)
    set_rgb(ctx, rgb, alpha)
    ctx.set_line_width(width)
    ctx.set_line_join(cairo.LINE_JOIN_MITER)
    ctx.stroke()


def thick_poly(ctx: cairo.Context, pts, rgb, width: float, alpha: float = 1.0) -> None:
    ctx.new_path()
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    set_rgb(ctx, rgb, alpha)
    ctx.set_line_width(width)
    ctx.set_line_cap(cairo.LINE_CAP_SQUARE)
    ctx.set_line_join(cairo.LINE_JOIN_MITER)
    ctx.stroke()


def manhattan(a, b, horizontal_first: bool = True):
    mid = (b[0], a[1]) if horizontal_first else (a[0], b[1])
    if abs(mid[0] - a[0]) < 0.5 and abs(mid[1] - a[1]) < 0.5:
        return [a, b]
    return [a, mid, b]


def layout(sec: float):
    w, h = WIDTH, HEIGHT
    cx = 0.50 * w + drift(sec, 0.2, 0.06 * w)
    cy = 0.48 * h + drift(sec, 1.1, 0.05 * h)
    n_size = 0.13 * h * (1.15 + 0.85 * (0.5 + 0.5 * fbm(sec * 0.011 + 2.0)))

    homes = (
        (0.11, 0.16, 0.055),
        (0.89, 0.15, 0.072),
        (0.09, 0.86, 0.048),
        (0.87, 0.84, 0.095),
        (0.16, 0.48, 0.018),
        (0.86, 0.50, 0.018),
        (0.84, 0.74, 0.016),
        (0.30, 0.78, 0.022),
        (0.52, 0.14, 0.028),
        (0.68, 0.88, 0.036),
    )
    pads = []
    for i, (nx, ny, nh) in enumerate(homes):
        alive = 0.55 + 0.55 * fbm(sec * 0.017 + i * 2.9)
        if alive < 0.12:
            continue
        x = nx * w + drift(sec, 3.0 + i, 0.07 * w)
        y = ny * h + drift(sec, 8.0 + i, 0.06 * h)
        half = nh * h * (0.75 + 0.55 * alive)
        pads.append((x, y, half, clamp(alive)))
    return cx, cy, n_size, pads


def draw_n(ctx: cairo.Context, cx: float, cy: float, size: float, rgb, alpha: float) -> None:
    half = size * 0.62
    stroke = max(10.0, size * 0.11)
    stroke_sq(ctx, cx, cy, half, rgb, stroke, alpha)

    left = cx - size * 0.28
    right = cx + size * 0.28
    top = cy - size * 0.32
    bot = cy + size * 0.32
    thick_poly(ctx, [(left, bot), (left, top)], rgb, stroke, alpha)
    thick_poly(ctx, [(left, top), (right, bot)], rgb, stroke, alpha)
    thick_poly(ctx, [(right, bot), (right, top)], rgb, stroke, alpha)

    pad = stroke * 0.85
    fill_sq(ctx, left, bot, pad, rgb, alpha)
    fill_sq(ctx, right, top, pad, rgb, alpha)


def draw_wipe(ctx: cairo.Context, kind: str, u: float, color, origin) -> None:
    set_rgb(ctx, color, 1.0)
    if kind == "left":
        ctx.rectangle(0, 0, WIDTH * u, HEIGHT)
    elif kind == "right":
        ctx.rectangle(WIDTH * (1.0 - u), 0, WIDTH * u, HEIGHT)
    elif kind == "down":
        ctx.rectangle(0, 0, WIDTH, HEIGHT * u)
    elif kind == "up":
        ctx.rectangle(0, HEIGHT * (1.0 - u), WIDTH, HEIGHT * u)
    else:
        ox, oy = origin
        half = (0.78 * max(WIDTH, HEIGHT)) * u
        ctx.rectangle(WIDTH * ox - half, HEIGHT * oy - half, half * 2.0, half * 2.0)
    ctx.fill()


def draw_geometry(ctx: cairo.Context, sec: float, ink, accent, alpha: float) -> None:
    if alpha < 0.02:
        return
    cx, cy, n_size, pads = layout(sec)
    w, h = WIDTH, HEIGHT
    n_left = (cx - n_size * 0.62, cy)
    n_right = (cx + n_size * 0.62, cy)
    n_bot = (cx, cy + n_size * 0.62)

    traces = []
    if pads:
        traces.append(manhattan(pads[0][:2], n_left, True))
        traces.append(manhattan(n_right, pads[min(1, len(pads) - 1)][:2], True))
        traces.append(manhattan(n_bot, pads[min(2, len(pads) - 1)][:2], False))
        for i in range(len(pads) - 1):
            if fbm(sec * 0.02 + i * 3.1) > -0.08:
                traces.append(manhattan(pads[i][:2], pads[i + 1][:2], i % 2 == 0))

    for tr in traces:
        thick_poly(ctx, tr, ink, 14.0, alpha)
        thick_poly(ctx, tr, accent, 3.0, alpha * 0.35)

    for x, y, half, alive in pads:
        a = alpha * clamp(alive)
        fill_sq(ctx, x, y, half, ink, a)
        inner = half * (0.38 if half > 0.03 * h else 0.0)
        if inner > 3:
            fill_sq(ctx, x, y, inner, accent, a)

    draw_n(ctx, cx, cy, n_size, ink, alpha)

    for i, (nx, ny, scale) in enumerate(((0.22, 0.30, 0.11), (0.74, 0.62, 0.09), (0.40, 0.70, 0.07))):
        vis = 0.5 + 0.7 * fbm(sec * 0.015 + 20 + i)
        if vis < 0.15:
            continue
        x = nx * w + drift(sec, 11 + i, 0.05 * w)
        y = ny * h + drift(sec, 14 + i, 0.04 * h)
        half = scale * h * (0.85 + 0.25 * vis)
        stroke_sq(ctx, x, y, half, ink, 10.0, alpha * clamp(vis))


def draw_scene(ctx: cairo.Context, sec: float) -> None:
    fr, to, kind, u, geom, origin = at_seconds(sec)
    set_rgb(ctx, fr, 1.0)
    ctx.paint()
    if kind:
        draw_wipe(ctx, kind, u, to, origin)

    use = to if kind and u > 0.5 else fr
    _, ink, accent = theme(use)
    draw_geometry(ctx, sec, ink, accent, geom)


def render_png(path: str, sec: float, width: int = WIDTH, height: int = HEIGHT) -> None:
    global WIDTH, HEIGHT
    old_w, old_h = WIDTH, HEIGHT
    WIDTH, HEIGHT = width, height
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, WIDTH, HEIGHT)
    ctx = cairo.Context(surface)
    ctx.set_antialias(cairo.ANTIALIAS_BEST)
    draw_scene(ctx, sec)
    surface.write_to_png(path)
    WIDTH, HEIGHT = old_w, old_h


def render_video(out_path: str, width: int, height: int, fps: int, duration: float) -> None:
    global WIDTH, HEIGHT
    WIDTH, HEIGHT = width, height
    frames = int(round(fps * duration))
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error", "-stats",
        "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{width}x{height}",
        "-r", str(fps), "-i", "-",
        "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-preset", "medium", "-crf", "17", "-movflags", "+faststart",
        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
        out_path,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)
    ctx = cairo.Context(surface)
    ctx.set_antialias(cairo.ANTIALIAS_BEST)
    try:
        for i in range(frames):
            draw_scene(ctx, i / fps)
            proc.stdin.write(surface.get_data())
        proc.stdin.close()
        code = proc.wait()
        if code != 0:
            raise SystemExit(f"ffmpeg failed with exit {code}")
    except BrokenPipeError:
        proc.wait()
        raise SystemExit("ffmpeg pipe broke — encoding failed")


def main() -> None:
    p = argparse.ArgumentParser(description="Render Noderunners conference backdrop")
    p.add_argument("--preview", action="store_true")
    p.add_argument("--out", default="dist/interval-16x9.mp4")
    p.add_argument("--width", type=int, default=WIDTH)
    p.add_argument("--height", type=int, default=HEIGHT)
    p.add_argument("--fps", type=int, default=FPS)
    p.add_argument("--duration", type=float, default=DURATION)
    args = p.parse_args()

    if args.preview:
        os.makedirs("dist", exist_ok=True)
        for name, sec in (
            ("frame-00.png", 0.0),
            ("frame-18.png", 18.0),
            ("frame-45.png", 45.0),
            ("frame-90.png", 90.0),
            ("frame-140.png", 140.0),
        ):
            path = os.path.join("dist", name)
            render_png(path, sec, args.width, args.height)
            print(path)
        return

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    print(f"rendering {args.width}x{args.height} {args.fps}fps {args.duration}s → {args.out}", file=sys.stderr)
    render_video(args.out, args.width, args.height, args.fps, args.duration)
    print(args.out)


if __name__ == "__main__":
    main()
