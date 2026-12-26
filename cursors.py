"""The mouse cursor: soft filled shapes in the color of the wallpaper.

Every shape is a body with a rim around it. At least one of the two stands out from any background: with a contrast
of 9 between them, the better one never falls below 3. In the theme's own windows the rim blends in.

The names and hotspots work like Breeze's, so that KWin and apps find all of them. The drawings are original.
"""
import json
import math
import os
import shutil
import struct
import subprocess
import tempfile
import zlib
from pathlib import Path

THEME = "kde-expressive-cursors"
RIM = 1.6
CONTRAST = 9
FRAME = 40  # milliseconds
SIZES = (12, 18, 20, 22, 24, 30, 36, 42, 48, 54, 60, 66, 72)  # what Breeze offers, with 20 and 22 added


# Pieces: functions that give the SVG of a shape in a color, grown on all sides for the rim.

def line(width, *points):
    path = "M" + "L".join(f"{x:g} {y:g}" for x, y in points)
    return lambda grow, color: f'<path fill="none" stroke="{color}" stroke-width="{width + 2 * grow:g}" d="{path}"/>'


def polygon(*points):
    """Points are x, y and the radius of the corner, clockwise."""
    def draw(grow, color):
        path = []
        for (ax, ay, _), (x, y, radius), (bx, by, _) in zip(points[-1:] + points[:-1], points, points[1:] + points[:1]):
            before, after = math.atan2(y - ay, x - ax), math.atan2(by - y, bx - x)
            turn = math.remainder(after - before, 2 * math.pi)
            radius = max(radius + grow if turn > 0 else radius - grow, 0.4)
            # The corner moves out along the line that halves it.
            half, out = turn / 2, (before + after) / 2 - math.pi / 2 + (math.pi if abs(after - before) > math.pi else 0)
            x, y = x + grow / math.cos(half) * math.cos(out), y + grow / math.cos(half) * math.sin(out)
            cut = radius * abs(math.tan(half))
            path.append(f"{x - cut * math.cos(before):.2f} {y - cut * math.sin(before):.2f}"
                        f"A{radius:.2f} {radius:.2f} 0 0 {int(turn > 0)} {x + cut * math.cos(after):.2f} {y + cut * math.sin(after):.2f}")
        return f'<path fill="{color}" d="M{"L".join(path)}Z"/>'
    return draw


def disc(x, y, radius):
    return lambda grow, color: f'<circle fill="{color}" cx="{x:g}" cy="{y:g}" r="{radius + grow:g}"/>'


def blob(x, y, radius, lobes, angle=0):
    """A circle with waves. Lobes maps how many there are to how deep they go, so that shapes can melt into each other."""
    def draw(grow, color):
        points = []
        for i in range(120):
            at = 2 * math.pi * i / 120
            size = radius + grow - sum(depth * radius * (1 - math.cos(count * at)) / 2 for count, depth in lobes.items())
            points.append(f"{x + size * math.sin(at + angle):.2f} {y - size * math.cos(at + angle):.2f}")
        return f'<path fill="{color}" d="M{"L".join(points)}Z"/>'
    return draw


def turned(transform, *pieces):
    return [lambda grow, color, piece=piece: f'<g transform="{transform}">{piece(grow, color)}</g>' for piece in pieces]


# Drawings: groups of pieces from back to front. Inside a group all rims come first, so that its bodies melt into one.

def cut(*pieces):
    """A group in the color of the rim, for signs inside a body."""
    return "cut", pieces


def art(drawing, body, rim):
    parts = []
    for group in drawing:
        if group[0] == "cut":
            parts += [piece(0, rim) for piece in group[1]]
        else:
            parts += [piece(RIM, rim) for piece in group] + [piece(0, body) for piece in group]
    return f'<g stroke-linecap="round" stroke-linejoin="round">{"".join(parts)}</g>'


def svg(content, height=32):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="32" height="{height}" viewBox="0 0 32 {height}">{content}</svg>\n'


ARROW = polygon((3, 1.4, 1.2), (24.6, 20.8, 2.6), (11, 18.8, 5), (3, 30, 2.6))  # its left edge stands upright
C = 15.5  # the middle: lines of 3 around it fill whole pixels
BADGE = 24


def head(tip, size=7):
    """A soft arrowhead that points left, or right if the size is negative. Turned by 45 degrees, its front fills whole pixels."""
    return polygon((tip, C, 1), (tip + size, C - size, 1.5), (tip + size * 1.15, C, 1), (tip + size, C + size, 1.5))


def badge(*sign):
    return [[ARROW], [disc(BADGE, BADGE, 6)], cut(*sign)]


def quarter(angle, *pieces):
    return turned(f"rotate({angle} {C} {C})", *pieces)


BOTH_WAYS = [head(3.5), head(27.5, -7), line(3, (9, C), (22, C))]
DIAGONAL = [head(2.065, 6), head(28.935, -6), line(3, (8, C), (23, C))]  # turned, its heads look bigger, so they are smaller
APART = [head(3), head(28, -7), line(3, (C, 6), (C, 25))]
MOVE = [head(2.5, 6.1), head(28.5, -6.1), line(3, (8, C), (23, C))]
SIDE = [line(3, (5.5, 7), (5.5, 24)), head(10.5), line(3, (16, C), (26.5, C))]
CORNER = [line(3, (6.5, 16), (6.5, 6.5), (16, 6.5)), *quarter(45, head(10.55), line(3, (17, C), (28.5, C)))]
LONG_ARROW = [head(4), line(3, (10, C), (24.5, C))]
BEAM = [line(2, (16, 7), (16, 25)), line(2, (13, 7), (19, 7)), line(2, (13, 25), (19, 25))]

# The hands: a palm with its thumb, and the fingers melt into it.
POINTING = [polygon((11, 4, 2), (15, 4, 2), (15, 12.8, 0.5), (18, 13, 0.5), (24.1, 14.9, 1), (23, 26, 4), (12.6, 26, 4), (8.4, 20, 8), (4.4, 15.4, 1.8), (7, 12.8, 1.8), (11, 16.6, 1.4)),
            disc(16.5, 12.5, 1.6), disc(19.5, 13.5, 1.6), disc(22.4, 14.8, 1.6)]
OPEN = [polygon((10, 10.6, 1), (14.4, 8.6, 1), (18.8, 9, 1), (24.6, 10, 1), (22.6, 27, 4), (12.6, 27, 4), (8.4, 21, 8), (4.4, 16.4, 1.8), (7, 13.8, 1.8), (11, 17.6, 0.8)),
        line(4, (10, 9), (11.8, 16)), line(4, (14.3, 6), (14.8, 12)), line(4, (18.6, 6.5), (18.4, 12)), disc(22.6, 10, 2)]
CLOSED = [polygon((10, 13, 1), (14, 11.4, 1), (20, 11.4, 1), (24.6, 13, 1), (23, 25, 4), (12.8, 25, 5), (7, 19.6, 3), (7.6, 14.4, 2), (10.4, 15.8, 0.5)),
          line(3.8, (10.9, 12.6), (11, 17)), disc(14.9, 10.9, 1.9), disc(19.1, 10.9, 1.9), disc(22.7, 12.6, 1.9)]
PEN = turned("rotate(-45 4 28)", polygon((4, 28, 0.6), (11, 24.4, 0.8), (33, 24.4, 2.2), (33, 31.6, 2.2), (11, 31.6, 0.8)))
PICKER = turned("rotate(-45 4 28)", line(3, (5.5, 28), (20, 28)), line(3, (20, 23), (20, 33)), polygon((21, 24.4, 1), (33, 24.4, 3.6), (33, 31.6, 3.6), (21, 31.6, 1)))
CROSS = [line(3, (6.5, C), (24.5, C)), line(3, (C, 6.5), (C, 24.5))]
LENS = [[line(3.6, (13, 13), (26.5, 26.5)), disc(13, 13, 9.5)], cut(disc(13, 13, 7.5))]
MINUS = line(2, (9.5, 13), (16.5, 13))
STOP = [[disc(16, 16, 10)], cut(line(4, (12, 16), (20, 16)))]

# Name: hotspot and drawing
SHAPES = {
    "default": (4, 3, [[ARROW]]),
    "right_ptr": (27, 3, [turned("matrix(-1 0 0 1 32 0)", ARROW)]),
    "center_ptr": (16, 4, [turned("translate(13 0.6) rotate(24 3 1.4)", ARROW)]),
    "context-menu": (4, 3, badge(disc(21, 24, 1.2), disc(24, 24, 1.2), disc(27, 24, 1.2))),
    "copy": (4, 3, badge(line(2, (21, 24), (27, 24)), line(2, (24, 21), (24, 27)))),
    "alias": (4, 3, badge(line(2, (21.4, 26.6), (25, 23)), line(2, (22, 22), (26, 22), (26, 26)))),
    "no-drop": (4, 3, badge(line(2, (21, 24), (27, 24)))),
    "help": (4, 3, badge(line(2, (22, 22), (22.6, 20.6), (24, 20), (25.4, 20.6), (26, 22), (25.4, 23.4), (24, 24)), disc(24, 27, 1))),
    "pointer": (13, 4, [POINTING]),
    "openhand": (16, 16, [OPEN]),
    "dnd-move": (16, 16, [CLOSED]),
    "dnd-no-drop": (16, 16, [CLOSED, [disc(BADGE, BADGE, 6)], cut(line(2, (21, 24), (27, 24)))]),
    "text": (16, 16, [BEAM]),
    "vertical-text": (16, 16, [turned("rotate(90 16 16)", *BEAM)]),
    "not-allowed": (16, 16, STOP),
    "size_hor": (C, C, [BOTH_WAYS]),
    "size_ver": (C, C, [quarter(90, *BOTH_WAYS)]),
    "size_fdiag": (C, C, [quarter(45, *DIAGONAL)]),
    "size_bdiag": (C, C, [quarter(135, *DIAGONAL)]),
    "col-resize": (C, C, [APART]),
    "row-resize": (C, C, [quarter(90, *APART)]),
    "fleur": (C, C, [[piece for angle in (0, 90) for piece in quarter(angle, *MOVE)]]),
    "all-scroll": (C, C, [[piece for angle in (0, 90) for piece in quarter(angle, head(2.5, 6.1), head(28.5, -6.1))] + [disc(C, C, 2.5)]]),
    "left_side": (5.5, C, [SIDE]), "top_side": (C, 5.5, [quarter(90, *SIDE)]),
    "right_side": (25.5, C, [quarter(180, *SIDE)]), "bottom_side": (C, 25.5, [quarter(270, *SIDE)]),
    "top_left_corner": (6.5, 6.5, [CORNER]), "top_right_corner": (24.5, 6.5, [quarter(90, *CORNER)]),
    "bottom_right_corner": (24.5, 24.5, [quarter(180, *CORNER)]), "bottom_left_corner": (6.5, 24.5, [quarter(270, *CORNER)]),
    "left-arrow": (4, C, [LONG_ARROW]), "up-arrow": (C, 4, [quarter(90, *LONG_ARROW)]),
    "right-arrow": (26, C, [quarter(180, *LONG_ARROW)]), "down-arrow": (C, 26, [quarter(270, *LONG_ARROW)]),
    "cell": (C, C, [CROSS]),
    "crosshair": (C, C, [[piece for angle in (0, 90, 180, 270) for piece in quarter(angle, line(3, (4.5, C), (10.5, C)))]]),
    "x-cursor": (C, C, [quarter(45, line(4, (6, C), (25, C)), line(4, (C, 6), (C, 25)))]),
    "pencil": (4, 27, [PEN, cut(*turned("rotate(-45 4 28)", line(2, (27, 25), (27, 31))))]),
    "color-picker": (4, 27, [PICKER]),
    "zoom-in": (13, 13, LENS + [cut(), [MINUS, line(2, (13, 9.5), (13, 16.5))]]),
    "zoom-out": (13, 13, LENS + [[MINUS]]),
}

# Other names for the same shapes: CSS, X11, Qt and the numbers that old X11 apps use.
ALIASES = {
    "default": "arrow left_ptr top_left_arrow size-bdiag size-fdiag size-hor size-ver wayland-cursor",
    "copy": "dnd-copy 1081e37283d90000800003c07f3ef6bf 6407b0e94181790501fd1e167b474872 b66166c04f8c3109214a4fbd64a50fc8",
    "alias": "link 3085a0e285430894940527032f8b26df 640fb0e74195791501fd1ed57b41487f a2a266d0498c3104214a47bd64ab0fc8",
    "context-menu": "dnd-ask",
    "no-drop": "forbidden",
    "help": "left_ptr_help question_arrow whats_this 5c6cd98b3f3ebcb1f9c7f1c204630408 d9ce0ab605698f320427677b458ad60b",
    "pointer": "hand1 hand2 pointing_hand 9d800788f1b08800ae810202380a0822 e29285e634086352946a0e7090d73106",
    "openhand": "grab",
    "dnd-move": "closedhand grabbing dnd-none move 4498f0e0c1937ffe01fd06f973665830 9081237383d90e509aa00f00170e968f fcf21c00b30f7e3f83fe0dfd12e71cff",
    "text": "ibeam xterm",
    "not-allowed": "circle crossed_circle 03b6e0fcb3499374a867c041f52298f0",
    "size_hor": "e-resize ew-resize w-resize h_double_arrow sb_h_double_arrow",
    "size_ver": "n-resize ns-resize s-resize v_double_arrow sb_v_double_arrow 00008160000006810000408080010102",
    "size_fdiag": "nw-resize nwse-resize se-resize",
    "size_bdiag": "ne-resize nesw-resize sw-resize",
    "col-resize": "split_h", "row-resize": "split_v",
    "fleur": "size_all all-resize",
    "cell": "plus", "crosshair": "cross tcross",
    "x-cursor": "pirate", "pencil": "draft",
    "wait": "watch",
    "progress": "half-busy left_ptr_watch 00000000000000020006000e7e9ffc3f 08e8e1c95fe2fc01f976f1e063a24ccd 3ecb610c1bf2410f44200f48c40d3599",
}

# Material's loading indicator: shapes that melt into each other while they turn.
LOOP = {7: 0.26}, {4: 0.32}, {2: 0.38}, {5: 0.3}, {3: 0.34}
STEP = 10  # frames per shape: an even total, because X11 takes every second frame


def loading(x, y, radius):
    frames = []
    for i in range(len(LOOP) * STEP):
        now, after = LOOP[i // STEP], LOOP[(i // STEP + 1) % len(LOOP)]
        share = min(i % STEP / (STEP - 3), 1)
        share = share * share * (3 - 2 * share)
        lobes = {count: depth * (1 - share) for count, depth in now.items()}
        for count, depth in after.items():
            lobes[count] = lobes.get(count, 0) + depth * share
        # Half of the turn is steady, the other half comes with the melting.
        frames.append(blob(x, y, radius, lobes, math.pi * (i / STEP + i // STEP + share) / len(LOOP)))
    return frames


def contrast(one, other):
    def light(color):
        r, g, b = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in (int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)))
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    dark, bright = sorted((light(one), light(other)))
    return (bright + 0.05) / (dark + 0.05)


def pair(roles, mode):
    """Body and rim: the pale accent on dark in dark mode, the deep accent on pale in light mode."""
    pale, deep = (roles["primary"], roles["on_primary_fixed"]) if mode == "dark" else (roles["on_primary"], roles["on_primary_fixed_variant"])
    while contrast(pale, deep) < CONTRAST:
        deep = "#" + "".join(f"{int(int(deep[i:i + 2], 16) * 0.97):02x}" for i in (1, 3, 5))
    return (pale, deep) if mode == "dark" else (deep, pale)


def pixels(png):
    """The pixels of a picture from ksvgtopng, as blue, green, red and alpha with the alpha multiplied in."""
    width, height = struct.unpack(">II", png[16:24])
    packed, at = b"", 8
    while at < len(png):
        length, = struct.unpack(">I", png[at:at + 4])
        if png[at + 4:at + 8] == b"IDAT":
            packed += png[at + 8:at + 8 + length]
        at += 12 + length
    data, size, above, out = zlib.decompress(packed), width * 4, bytes(width * 4), bytearray()
    for start in range(0, height * (size + 1), size + 1):
        # Every row says how it was predicted from the pixels to the left and above.
        kind, row = data[start], bytearray(data[start + 1:start + 1 + size])
        for i in range(size) if kind and (kind != 2 or any(row)) else ():
            left, up = row[i - 4] if i > 3 else 0, above[i]
            if kind == 1:
                row[i] = row[i] + left & 255
            elif kind == 2:
                row[i] = row[i] + up & 255
            elif kind == 3:
                row[i] = row[i] + (left + up) // 2 & 255
            else:  # whichever of the three is closest to left + up - corner
                corner = above[i - 4] if i > 3 else 0
                by_left, by_up, by_corner = abs(up - corner), abs(left - corner), abs(left + up - corner - corner)
                row[i] = row[i] + (left if by_left <= by_up and by_left <= by_corner else up if by_up <= by_corner else corner) & 255
        if kind == 2 and not any(row):
            row = above
        out += row
        above = row
    for i, alpha in enumerate(out[3::4]):
        if 0 < alpha < 255:
            out[4 * i:4 * i + 3] = bytes(color * alpha // 255 for color in out[4 * i:4 * i + 3])
    out[0::4], out[2::4] = out[2::4], out[0::4]
    return bytes(out)


def write_fixed_sizes(folder, drawings, body, rim):
    """Xcursor files, for X11 apps and GTK 3. All drawings go into one tall picture, because starting a program for each is slow."""
    frames = [(name, x, y, drawing, len(all_frames)) for name, (x, y, all_frames) in drawings.items()
              for drawing in all_frames[::2]]  # every second one keeps the files small
    sheet = "".join(f'<g transform="translate(0 {32 * i})">{art(drawing, body, rim)}</g>' for i, (_, _, _, drawing, _) in enumerate(frames))
    images = {name: [] for name in drawings}
    with tempfile.TemporaryDirectory() as scratch:
        source, target = Path(scratch, "sheet.svg"), Path(scratch, "sheet.png")
        source.write_text(svg(sheet, 32 * len(frames)))
        for size in SIZES:
            side = round(size * 32 / 24)
            subprocess.run(["ksvgtopng", str(side), str(side * len(frames)), source, target], check=True, env=os.environ | {"QT_QPA_PLATFORM": "offscreen"})
            data, length = pixels(target.read_bytes()), side * side * 4
            for i, (name, x, y, _, count) in enumerate(frames):
                header = struct.pack("<9I", 36, 0xfffd0002, size, 1, side, side, int(x * side / 32), int(y * side / 32), 2 * FRAME if count > 1 else 0)
                images[name].append((size, header + data[i * length:(i + 1) * length]))
    for name, parts in images.items():
        at, index = 16 + 12 * len(parts), b""
        for size, image in parts:
            index += struct.pack("<3I", 0xfffd0002, size, at)
            at += len(image)
        (folder / name).write_bytes(b"Xcur" + struct.pack("<3I", 16, 0x10000, len(parts)) + index + b"".join(image for _, image in parts))


def write(theme, roles, mode):
    """Writes the pictures that KWin draws at any size, and the fixed sizes for X11 apps and GTK 3.

    This takes a second or two, so the old cursor stays in place until the new one is complete.
    """
    old, theme = theme, theme.with_name(theme.name + ".new")
    body, rim = pair(roles, mode)
    drawings = {name: (x, y, [drawing]) for name, (x, y, drawing) in SHAPES.items()}
    drawings["wait"] = (16, 16, [[[frame]] for frame in loading(16, 16, 11)])
    drawings["progress"] = (4, 3, [[[ARROW], [frame]] for frame in loading(BADGE, BADGE, 6.2)])
    shutil.rmtree(theme, ignore_errors=True)
    for name, (x, y, frames) in drawings.items():
        folder = theme / "cursors_scalable" / name
        folder.mkdir(parents=True)
        entries = []
        for i, frame in enumerate(frames):
            file = f"{name}-{i:02}.svg" if len(frames) > 1 else f"{name}.svg"
            (folder / file).write_text(svg(art(frame, body, rim)))
            entries.append({"filename": file, "hotspot_x": x, "hotspot_y": y, "nominal_size": 24} | ({"delay": FRAME} if len(frames) > 1 else {}))
        (folder / "metadata.json").write_text(json.dumps(entries))
    (theme / "cursors").mkdir()
    write_fixed_sizes(theme / "cursors", drawings, body, rim)
    for name, others in ALIASES.items():
        for other in others.split():
            for folder in ("cursors", "cursors_scalable"):
                (theme / folder / other).symlink_to(name)
    (theme / "index.theme").write_text("[Icon Theme]\nName=Expressive\nComment=In the color of the wallpaper\nInherits=breeze_cursors\n")
    shutil.rmtree(old, ignore_errors=True)
    theme.rename(old)
