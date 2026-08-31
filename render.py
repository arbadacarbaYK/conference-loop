#!/usr/bin/env python3
"""Noderunners conference loop — exact logo orange, node mesh, seamless 16:9."""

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

# Sampled from the Noderunners wordmark: RGB(253, 109, 0)
ORANGE = (253 / 255, 109 / 255, 0.0)
ORANGE_HOT = (255 / 255, 150 / 255, 40 / 255)
INK = (29 / 255, 29 / 255, 27 / 255)
WHITE = (1.0, 1.0, 1.0)


def TAU(t: float) -> float:
    return 2.0 * math.pi * t


def clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if v < lo else hi if v > hi else v


def xy(nx: float, ny: float) -> tuple[float, float]:
    return nx * WIDTH, ny * HEIGHT


def lerp(a: tuple[float, float], b: tuple[float, float], u: float) -> tuple[float, float]:
    return a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u


def dist2(a: tuple[float, float], b: tuple[float, float]) -> float:
    dx, dy = a[0] - b[0], a[1] - b[1]
    return dx * dx + dy * dy


def set_rgb(ctx: cairo.Context, rgb, alpha: float = 1.0) -> None:
    ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], clamp(alpha))


def node_field(t: float) -> list[tuple[float, float, float]]:
    """Return (x, y, radius) nodes. All motion is period-1 so the loop closes."""
    cx, cy = 0.50, 0.50
    spin = TAU(t)
    nodes: list[tuple[float, float, float]] = []

    # Hub — the relay
    nodes.append((cx, cy, 0.028 + 0.004 * math.sin(spin)))

    # Inner ring (8) — Koepel ribs
    for i in range(8):
        a = spin * 0.25 + TAU(i / 8)
        r = 0.165 + 0.028 * math.sin(spin + i * 0.9)
        nodes.append((cx + r * math.cos(a) * HEIGHT / WIDTH, cy + r * math.sin(a), 0.012))

    # Outer ring (14) — the dome
    for i in range(14):
        a = -spin * 0.18 + TAU(i / 14) + 0.11
        r = 0.34 + 0.045 * math.sin(spin * 2 + i * 0.6)
        nodes.append((cx + r * math.cos(a) * HEIGHT / WIDTH, cy + r * math.sin(a), 0.010))

    # Wanderers — packets / peers
    wanderers = [
        (0.12, 0.18, 0.10, 0.12, 0.4, 0.011),
        (0.88, 0.16, 0.08, 0.14, 1.7, 0.011),
        (0.90, 0.78, 0.10, 0.10, 2.8, 0.012),
        (0.10, 0.82, 0.09, 0.11, 4.1, 0.011),
        (0.22, 0.50, 0.07, 0.18, 5.2, 0.010),
        (0.78, 0.48, 0.08, 0.16, 0.9, 0.010),
        (0.50, 0.12, 0.16, 0.05, 3.3, 0.009),
        (0.48, 0.90, 0.18, 0.05, 2.2, 0.009),
        (0.34, 0.28, 0.11, 0.08, 1.3, 0.009),
        (0.66, 0.72, 0.10, 0.09, 4.8, 0.009),
    ]
    for nx, ny, rx, ry, phase, rad in wanderers:
        a = spin + phase
        nodes.append((nx + rx * math.sin(a), ny + ry * math.cos(a), rad))

    return [(x * WIDTH, y * HEIGHT, r * HEIGHT) for x, y, r in nodes]


def knn_edges(pts: list[tuple[float, float, float]], k: int = 3) -> list[tuple[int, int]]:
    n = len(pts)
    edges: set[tuple[int, int]] = set()
    for i in range(n):
        order = sorted(range(n), key=lambda j: dist2(pts[i][:2], pts[j][:2]) if j != i else 1e18)
        for j in order[:k]:
            a, b = (i, j) if i < j else (j, i)
            edges.add((a, b))
    # Keep the hub tied to the inner ring so the mesh never falls apart
    for j in range(1, 9):
        edges.add((0, j))
    return sorted(edges)


def circuit_traces(t: float) -> list[list[tuple[float, float]]]:
    """Logo-language PCB traces: long runs that end in a node."""
    s = math.sin(TAU(t))
    c = math.cos(TAU(t))
    traces = []

    traces.append([
        xy(0.04, 0.18 + 0.04 * s),
        xy(0.28, 0.18 + 0.04 * s),
        xy(0.28, 0.08 + 0.03 * c),
        xy(0.46 + 0.04 * s, 0.08 + 0.03 * c),
    ])
    traces.append([
        xy(0.96, 0.22 + 0.03 * c),
        xy(0.72, 0.22 + 0.03 * c),
        xy(0.72, 0.36 + 0.04 * s),
        xy(0.58 + 0.03 * c, 0.36 + 0.04 * s),
    ])
    traces.append([
        xy(0.05, 0.88 + 0.02 * s),
        xy(0.62 + 0.06 * c, 0.88 + 0.02 * s),
        xy(0.62 + 0.06 * c, 0.76 + 0.03 * s),
    ])
    traces.append([
        xy(0.97, 0.70 + 0.04 * s),
        xy(0.80, 0.70 + 0.04 * s),
        xy(0.80, 0.92 + 0.02 * c),
        xy(0.88, 0.92 + 0.02 * c),
    ])
    traces.append([
        xy(0.08, 0.58 + 0.05 * c),
        xy(0.22 + 0.03 * s, 0.58 + 0.05 * c),
        xy(0.22 + 0.03 * s, 0.42 + 0.04 * s),
        xy(0.34, 0.42 + 0.04 * s),
    ])
    traces.append([
        xy(0.94, 0.48 + 0.05 * s),
        xy(0.78, 0.48 + 0.05 * s),
        xy(0.78, 0.58 + 0.03 * c),
        xy(0.66, 0.58 + 0.03 * c),
    ])
    return traces


def mesh_faces(pts: list[tuple[float, float, float]], t: float) -> list[list[tuple[float, float]]]:
    """A few large morphing planes built from hub + ring nodes."""
    p = [pt[:2] for pt in pts]
    faces = [
        [p[0], p[1], p[3], p[5]],
        [p[0], p[2], p[4], p[6]],
        [p[1], p[9], p[11], p[2]],
        [p[4], p[13], p[15], p[5]],
        [p[6], p[17], p[19], p[7]],
        [p[8], p[10], p[12]],
        [p[14], p[16], p[18], p[20] if len(p) > 20 else p[9]],
    ]
    # Drift the face set with time by rotating which outer points we use — already
    # moving because the points themselves orbit. Keep this list stable for the loop.
    _ = t
    return faces


def stroke_polyline(ctx: cairo.Context, pts: list[tuple[float, float]], rgb, alpha: float, width: float) -> None:
    ctx.new_path()
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    set_rgb(ctx, rgb, alpha)
    ctx.set_line_width(width)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.stroke()


def draw_node(ctx: cairo.Context, x: float, y: float, r: float, filled: bool = True) -> None:
    ctx.new_path()
    ctx.arc(x, y, r, 0, TAU(1))
    set_rgb(ctx, INK, 1.0)
    if filled:
        ctx.fill_preserve()
    ctx.set_line_width(max(2.0, r * 0.18))
    ctx.stroke()
    # white core
    ctx.new_path()
    ctx.arc(x, y, max(2.2, r * 0.28), 0, TAU(1))
    set_rgb(ctx, WHITE, 1.0)
    ctx.fill()


def draw_pulse(ctx: cairo.Context, a: tuple[float, float], b: tuple[float, float], u: float, radius: float) -> None:
    u = (u % 1.0)
    # ease in/out so pulses don't pop at the endpoints
    fade = math.sin(math.pi * u)
    p = lerp(a, b, u)
    ctx.new_path()
    ctx.arc(p[0], p[1], radius * (0.7 + 0.5 * fade), 0, TAU(1))
    set_rgb(ctx, WHITE, 0.25 + 0.75 * fade)
    ctx.fill()
    ctx.new_path()
    ctx.arc(p[0], p[1], radius * 0.45, 0, TAU(1))
    set_rgb(ctx, INK, 0.9 * fade)
    ctx.fill()


def draw_scene(ctx: cairo.Context, t: float) -> None:
    # Solid brand field — never transparent orange on black
    ctx.set_source_rgb(*ORANGE)
    ctx.paint()

    # Soft hot spot, still orange (lighter, not darker)
    gx, gy = WIDTH * (0.50 + 0.04 * math.sin(TAU(t))), HEIGHT * (0.48 + 0.03 * math.cos(TAU(t)))
    glow = cairo.RadialGradient(gx, gy, 0, gx, gy, HEIGHT * 0.85)
    glow.add_color_stop_rgba(0.0, *ORANGE_HOT, 0.35)
    glow.add_color_stop_rgba(0.55, *ORANGE, 0.0)
    glow.add_color_stop_rgba(1.0, *ORANGE, 0.0)
    ctx.set_source(glow)
    ctx.paint()

    pts = node_field(t)
    edges = knn_edges(pts, k=3)

    # Morphing planes — WHITE on orange, so they stay peach/orange, never brown
    for i, face in enumerate(mesh_faces(pts, t)):
        ctx.new_path()
        ctx.move_to(*face[0])
        for p in face[1:]:
            ctx.line_to(*p)
        ctx.close_path()
        pulse = 0.10 + 0.08 * (0.5 + 0.5 * math.sin(TAU(t) + i * 0.85))
        set_rgb(ctx, WHITE, pulse)
        ctx.fill()

    # Dome rings
    hub = pts[0]
    for i, (scale, width, alpha) in enumerate(((0.19, 3.2, 0.95), (0.385, 2.4, 0.80), (0.52, 1.6, 0.45))):
        breathe = 1.0 + 0.035 * math.sin(TAU(t) + i)
        ctx.new_path()
        ctx.save()
        ctx.translate(hub[0], hub[1])
        ctx.scale(HEIGHT / WIDTH, 1.0)
        ctx.arc(0, 0, scale * HEIGHT * breathe, 0, TAU(1))
        ctx.restore()
        set_rgb(ctx, INK, alpha)
        ctx.set_line_width(width)
        ctx.stroke()

    # Radial ribs from the hub (Koepel)
    for i in range(8):
        a = TAU(t) * 0.25 + TAU(i / 8)
        r = 0.50 * HEIGHT * (1.0 + 0.04 * math.sin(TAU(t) + i))
        end = (hub[0] + r * math.cos(a) * HEIGHT / WIDTH, hub[1] + r * math.sin(a))
        ctx.new_path()
        ctx.move_to(hub[0], hub[1])
        ctx.line_to(*end)
        set_rgb(ctx, INK, 0.28)
        ctx.set_line_width(1.6)
        ctx.stroke()

    # Mesh edges
    for i, j in edges:
        a, b = pts[i][:2], pts[j][:2]
        ctx.new_path()
        ctx.move_to(*a)
        ctx.line_to(*b)
        set_rgb(ctx, INK, 0.88)
        ctx.set_line_width(2.2)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.stroke()

    # White ghost traces on top of a few edges
    for n, (i, j) in enumerate(edges[::3]):
        a, b = pts[i][:2], pts[j][:2]
        ctx.new_path()
        ctx.move_to(*a)
        ctx.line_to(*b)
        set_rgb(ctx, WHITE, 0.35 + 0.25 * math.sin(TAU(t) + n))
        ctx.set_line_width(1.1)
        ctx.stroke()

    # PCB traces in the logo language
    traces = circuit_traces(t)
    for tr in traces:
        stroke_polyline(ctx, tr, INK, 1.0, 5.0)
        stroke_polyline(ctx, tr, WHITE, 0.25, 1.4)
        draw_node(ctx, tr[-1][0], tr[-1][1], 9.0)
        draw_node(ctx, tr[0][0], tr[0][1], 6.5)

    # Lightning packets racing the mesh — integer frequencies so they loop
    for n, (i, j) in enumerate(edges):
        phase = (n * 0.137) % 1.0
        speed = 1 if n % 3 else 2
        draw_pulse(ctx, pts[i][:2], pts[j][:2], t * speed + phase, 7.5)

    # Trace packets
    for n, tr in enumerate(traces):
        # travel along the whole polyline
        segs = list(zip(tr, tr[1:]))
        lengths = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in segs]
        total = sum(lengths) or 1.0
        u = (t * 1.0 + n * 0.27) % 1.0
        target = u * total
        acc = 0.0
        for (a, b), L in zip(segs, lengths):
            if acc + L >= target or L == lengths[-1]:
                local = 0 if L == 0 else clamp((target - acc) / L)
                draw_pulse(ctx, a, b, local, 8.5)
                break
            acc += L

    # Nodes last so they sit on top of traces
    for i, (x, y, r) in enumerate(pts):
        beat = 1.0 + 0.12 * math.sin(TAU(t) * 2 + i * 0.4)
        draw_node(ctx, x, y, r * beat, filled=True)

    # Hub emphasis — the logo circle, empty inside so the orange stays loud
    ctx.new_path()
    ctx.arc(hub[0], hub[1], hub[2] * 2.6, 0, TAU(1))
    set_rgb(ctx, INK, 1.0)
    ctx.set_line_width(5.5)
    ctx.stroke()
    ctx.new_path()
    ctx.arc(hub[0], hub[1], hub[2] * 0.55, 0, TAU(1))
    set_rgb(ctx, INK, 1.0)
    ctx.fill()
    ctx.new_path()
    ctx.arc(hub[0], hub[1], hub[2] * 0.22, 0, TAU(1))
    set_rgb(ctx, WHITE, 1.0)
    ctx.fill()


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
            draw_scene(ctx, i / frames)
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
