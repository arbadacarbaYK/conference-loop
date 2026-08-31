#!/usr/bin/env python3
"""Seamless looping 16:9 conference backdrop — orange, black, white."""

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
DURATION = 16.0

ORANGE = (0.969, 0.576, 0.102)
ORANGE_DEEP = (0.72, 0.38, 0.04)
WARM_WHITE = (0.96, 0.94, 0.90)
INK = (0.02, 0.02, 0.02)


def TAU(t: float) -> float:
    return 2.0 * math.pi * t


def clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if v < lo else hi if v > hi else v


def mix(a: tuple[float, ...], b: tuple[float, ...], u: float) -> tuple[float, ...]:
    return tuple(a[i] + (b[i] - a[i]) * u for i in range(len(a)))


def xy(nx: float, ny: float) -> tuple[float, float]:
    return nx * WIDTH, ny * HEIGHT


def orbit(nx: float, ny: float, rx: float, ry: float, t: float, phase: float, freq: int = 1) -> tuple[float, float]:
    a = TAU(t) * freq + phase
    return xy(nx + rx * math.sin(a), ny + ry * math.cos(a))


def set_color(ctx: cairo.Context, rgb: tuple[float, ...], alpha: float = 1.0) -> None:
    ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], clamp(alpha))


def poly(ctx: cairo.Context, pts: list[tuple[float, float]]) -> None:
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    ctx.close_path()


def fill_poly(ctx: cairo.Context, pts: list[tuple[float, float]], rgb, alpha: float) -> None:
    ctx.new_path()
    poly(ctx, pts)
    set_color(ctx, rgb, alpha)
    ctx.fill()


def stroke_poly(ctx: cairo.Context, pts: list[tuple[float, float]], rgb, alpha: float, width: float, dash: list[float] | None = None) -> None:
    ctx.new_path()
    poly(ctx, pts)
    set_color(ctx, rgb, alpha)
    ctx.set_line_width(width)
    ctx.set_dash(dash or [])
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.stroke()
    ctx.set_dash([])


def line(ctx: cairo.Context, a: tuple[float, float], b: tuple[float, float], rgb, alpha: float, width: float) -> None:
    ctx.new_path()
    ctx.move_to(*a)
    ctx.line_to(*b)
    set_color(ctx, rgb, alpha)
    ctx.set_line_width(width)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.stroke()


def bezier(ctx: cairo.Context, p0, c1, c2, p3, rgb, alpha: float, width: float) -> None:
    ctx.new_path()
    ctx.move_to(*p0)
    ctx.curve_to(*c1, *c2, *p3)
    set_color(ctx, rgb, alpha)
    ctx.set_line_width(width)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.stroke()


def draw_vignette(ctx: cairo.Context) -> None:
    cx, cy = WIDTH * 0.5, HEIGHT * 0.52
    g = cairo.RadialGradient(cx, cy, HEIGHT * 0.18, cx, cy, HEIGHT * 0.92)
    g.add_color_stop_rgba(0.0, 0, 0, 0, 0.0)
    g.add_color_stop_rgba(0.55, 0, 0, 0, 0.12)
    g.add_color_stop_rgba(1.0, 0, 0, 0, 0.62)
    ctx.set_source(g)
    ctx.paint()


def draw_glow(ctx: cairo.Context, t: float) -> None:
    cx = WIDTH * (0.56 + 0.07 * math.sin(TAU(t)))
    cy = HEIGHT * (0.44 + 0.05 * math.cos(TAU(t) * 1))
    breath = 0.10 + 0.04 * math.sin(TAU(t))
    g = cairo.RadialGradient(cx, cy, 0, cx, cy, HEIGHT * 0.72)
    g.add_color_stop_rgba(0.0, *ORANGE, breath)
    g.add_color_stop_rgba(0.35, *ORANGE_DEEP, breath * 0.45)
    g.add_color_stop_rgba(1.0, 0, 0, 0, 0.0)
    ctx.set_source(g)
    ctx.paint()


def draw_scene(ctx: cairo.Context, t: float) -> None:
    ctx.set_source_rgb(*INK)
    ctx.paint()
    draw_glow(ctx, t)

    s = math.sin(TAU(t))
    c = math.cos(TAU(t))
    s2 = math.sin(TAU(t) * 2)

    # Large left plane — shears and breathes
    a = [
        orbit(0.05, 0.12, 0.04, 0.07, t, 0.2),
        orbit(0.44, 0.08, 0.055, 0.06, t, 1.1),
        orbit(0.48, 0.90, 0.05, 0.055, t, 2.4),
        orbit(0.04, 0.86, 0.04, 0.08, t, 3.6),
    ]
    fill_poly(ctx, a, ORANGE, 0.22 + 0.05 * s)
    fill_poly(ctx, a, ORANGE_DEEP, 0.12)
    stroke_poly(ctx, a, ORANGE, 0.92, 2.4)

    # Right shard
    b = [
        orbit(0.58, 0.10, 0.05, 0.08, t, 0.7),
        orbit(0.96, 0.30, 0.04, 0.07, t, 2.0),
        orbit(0.76, 0.92, 0.06, 0.05, t, 4.1),
        orbit(0.54, 0.58, 0.07, 0.08, t, 5.2),
    ]
    fill_poly(ctx, b, WARM_WHITE, 0.08 + 0.03 * c)
    stroke_poly(ctx, b, WARM_WHITE, 0.70 + 0.15 * s, 1.8)

    # Horizon band — the stage slice
    h = [
        orbit(0.06, 0.40 + 0.035 * s, 0.04, 0.05, t, 0.4),
        orbit(0.96, 0.33 + 0.03 * c, 0.03, 0.045, t, 1.8),
        orbit(0.94, 0.58 + 0.035 * s, 0.04, 0.04, t, 3.1),
        orbit(0.08, 0.63 + 0.03 * c, 0.035, 0.05, t, 4.8),
    ]
    fill_poly(ctx, h, ORANGE, 0.34 + 0.07 * s2)
    stroke_poly(ctx, h, WARM_WHITE, 0.82, 1.6)

    # Small accent plane
    d = [
        orbit(0.72, 0.14, 0.045, 0.05, t, 2.7),
        orbit(0.92, 0.10, 0.04, 0.04, t, 0.9),
        orbit(0.90, 0.34, 0.05, 0.045, t, 3.9),
        orbit(0.70, 0.32, 0.04, 0.05, t, 5.5),
    ]
    fill_poly(ctx, d, WARM_WHITE, 0.16 + 0.06 * s)
    stroke_poly(ctx, d, ORANGE, 0.95, 2.0)

    # Lower right triangle
    e = [
        orbit(0.62, 0.68, 0.055, 0.07, t, 1.3),
        orbit(0.95, 0.72, 0.045, 0.055, t, 2.8),
        orbit(0.74, 0.96, 0.05, 0.04, t, 4.4),
    ]
    fill_poly(ctx, e, ORANGE, 0.26 + 0.06 * c)
    stroke_poly(ctx, e, WARM_WHITE, 0.55, 1.5)

    # Crease / morph lines across planes
    creases = [
        (a[0], b[0], ORANGE, 1.8, 0.35),
        (a[1], d[0], WARM_WHITE, 1.2, 0.40),
        (h[0], h[1], WARM_WHITE, 2.4, 0.55),
        (a[2], e[0], ORANGE, 1.5, 0.28),
        (b[2], e[1], WARM_WHITE, 1.1, 0.32),
        (d[2], b[1], ORANGE, 1.3, 0.38),
        (a[3], h[3], WARM_WHITE, 1.0, 0.25),
        (e[2], h[2], ORANGE, 1.6, 0.30),
    ]
    for p0, p1, rgb, w, base in creases:
        pulse = base + 0.18 * (0.5 + 0.5 * math.sin(TAU(t) + p0[0] * 0.01))
        line(ctx, p0, p1, rgb, pulse, w)

    # Independent traveling lines (integer frequencies so the loop closes)
    travelers = [
        (orbit(0.18, 0.22, 0.16, 0.20, t, 0.0), orbit(0.38, 0.78, 0.14, 0.16, t, 2.2), WARM_WHITE, 1.15),
        (orbit(0.82, 0.18, 0.12, 0.18, t, 1.1, 1), orbit(0.64, 0.86, 0.13, 0.14, t, 3.3), ORANGE, 1.8),
        (orbit(0.30, 0.08, 0.20, 0.08, t, 0.6), orbit(0.88, 0.50, 0.10, 0.22, t, 4.0), WARM_WHITE, 1.0),
        (orbit(0.12, 0.55, 0.08, 0.24, t, 5.0), orbit(0.48, 0.48, 0.18, 0.10, t, 1.7), ORANGE, 1.5),
        (orbit(0.55, 0.92, 0.22, 0.06, t, 2.5), orbit(0.22, 0.40, 0.09, 0.14, t, 0.3), WARM_WHITE, 0.9),
    ]
    for p0, p1, rgb, w in travelers:
        line(ctx, p0, p1, rgb, 0.42, w)

    # Morphing bezier ribbons
    ribbons = [
        (
            orbit(0.06, 0.72, 0.04, 0.08, t, 0.2),
            orbit(0.28, 0.30, 0.10, 0.12, t, 1.4),
            orbit(0.62, 0.22, 0.08, 0.10, t, 2.8),
            orbit(0.94, 0.64, 0.04, 0.08, t, 4.1),
            ORANGE,
            2.4,
            0.55,
        ),
        (
            orbit(0.10, 0.18, 0.05, 0.06, t, 3.2),
            orbit(0.40, 0.58, 0.12, 0.08, t, 4.6),
            orbit(0.70, 0.78, 0.10, 0.06, t, 0.8),
            orbit(0.92, 0.88, 0.04, 0.05, t, 2.1),
            WARM_WHITE,
            1.5,
            0.40,
        ),
    ]
    for p0, c1, c2, p3, rgb, w, alpha in ribbons:
        bezier(ctx, p0, c1, c2, p3, rgb, alpha, w)

    # Sparse construction marks at vertices
    marks = a + b + d + e + h
    for i, p in enumerate(marks):
        rgb = ORANGE if i % 2 == 0 else WARM_WHITE
        line(ctx, (p[0] - 11, p[1]), (p[0] + 11, p[1]), rgb, 0.40, 1.1)
        line(ctx, (p[0], p[1] - 11), (p[0], p[1] + 11), rgb, 0.40, 1.1)

    draw_vignette(ctx)


def render_png(path: str, t: float, width: int = WIDTH, height: int = HEIGHT) -> None:
    global WIDTH, HEIGHT
    old_w, old_h = WIDTH, HEIGHT
    WIDTH, HEIGHT = width, height
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, WIDTH, HEIGHT)
    ctx = cairo.Context(surface)
    ctx.set_antialias(cairo.ANTIALIAS_BEST)
    draw_scene(ctx, t)
    surface.write_to_png(path)
    WIDTH, HEIGHT = old_w, old_h


def render_video(out_path: str, width: int, height: int, fps: int, duration: float) -> None:
    global WIDTH, HEIGHT
    WIDTH, HEIGHT = width, height
    frames = int(round(fps * duration))
    cmd = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-stats",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "bgra",
        "-s",
        f"{width}x{height}",
        "-r",
        str(fps),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-preset",
        "medium",
        "-crf",
        "17",
        "-movflags",
        "+faststart",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-colorspace",
        "bt709",
        out_path,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)
    ctx = cairo.Context(surface)
    ctx.set_antialias(cairo.ANTIALIAS_BEST)
    try:
        for i in range(frames):
            t = i / frames
            draw_scene(ctx, t)
            proc.stdin.write(bytes(surface.get_data()))
        proc.stdin.close()
        code = proc.wait()
        if code != 0:
            raise SystemExit(f"ffmpeg failed with exit {code}")
    except BrokenPipeError:
        proc.wait()
        raise SystemExit("ffmpeg pipe broke — encoding failed")


def main() -> None:
    p = argparse.ArgumentParser(description="Render looping conference backdrop")
    p.add_argument("--preview", action="store_true", help="Write three stills instead of a video")
    p.add_argument("--out", default="dist/interval-16x9.mp4")
    p.add_argument("--width", type=int, default=WIDTH)
    p.add_argument("--height", type=int, default=HEIGHT)
    p.add_argument("--fps", type=int, default=FPS)
    p.add_argument("--duration", type=float, default=DURATION)
    args = p.parse_args()

    if args.preview:
        os.makedirs("dist", exist_ok=True)
        for name, t in (("frame-00.png", 0.0), ("frame-33.png", 0.33), ("frame-66.png", 0.66)):
            path = os.path.join("dist", name)
            render_png(path, t, args.width, args.height)
            print(path)
        return

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    print(f"rendering {args.width}x{args.height} {args.fps}fps {args.duration}s → {args.out}", file=sys.stderr)
    render_video(args.out, args.width, args.height, args.fps, args.duration)
    print(args.out)


if __name__ == "__main__":
    main()
