#!/usr/bin/env python3
"""3D-printable enclosure for the CH634X USB hub.

Run: uv run --with build123d --with shapely --with numpy python enclosure.py [--check] [--assembly] [--web]

Same construction as the openebus enclosures. Reads the board outline, the
footprint positions and the 3D model sizes from ../hub-ch634x.kicad_pcb, so
small placement changes carry over. Writes into this folder:
  hub-ch634x-base.step / .stl        base; the board drops into it
  hub-ch634x-lid.step / .stl         lid; the STL is flipped for printing
  hub-ch634x-jack-base, -jack-lid    the same with the barrel jack J7 instead of
                                     the USB-C charger input J2
                                     (taller: the jack is 10.7 mm high)
  hub-ch634x[-jack]-pipes.step / .stl  light pipes for the LEDs, on a strip
  hub-ch634x[-jack]-assembly.step    --assembly: board, base, lid, light pipes
  web/*.glb, web/manifest.json       --web: for the viewer web/index.html
                                     (needs npx: gltf-transform)
The STEP files are in board coordinates: x as in KiCad, y = -y(KiCad),
z = 0 at the board's top surface. --check lists every part that would collide.

Made for JLC3DP: base and lid in PA12-HP nylon (MJF), which stays firm at the
temperatures of a fully loaded hub, light pipes in transparent resin (SLA,
8001), which would not, but carry no load; gaps, walls and engraving follow
their design guideline for these.

Four M3 x 10 screws from below hold everything: through the base, the holes in
the board and into M3 threaded inserts in the lid's posts. The inserts sit at
the posts' lower ends, the board keeps them from being pulled out. The screw
heads sink into the floor.
Base: the board rests on a ledge along its edges and on bosses at the holes. A
tongue (the inner part of the wall) rises above the board, the lid's skirt
slides over it. Recesses in the walls take the plugs' overmoulds. Four
recesses in the floor for 8 mm stick-on feet. Closed on top and below; VENTS
adds slots above and below the hub chip.
Lid: its posts hold the board down, and pads above the USB-A shells, which are far
from the screws. Engraved: the hub's port numbers.
Light pipes: one round pin per LED, pushed into the lid from below. A collar
in a pocket of the lid stops it on its way out, the LED on its way back in; a
drop of clear glue keeps it straight. Printed on a strip with spares (single
pins are smaller than JLC3DP accepts): cut them off, trim the stubs.
"""

import math
import subprocess
import sys
import tempfile
from pathlib import Path

from build123d import (Box, Color, Compound, Cylinder, FontStyle, Polygon, Pos, Rot, Text, export_step,
                       export_stl, extrude, import_step, Plane)
from shapely.geometry import Point, Polygon as SPoly, box as sbox
from shapely.ops import nearest_points, unary_union

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from sexpr import parse  # noqa: E402

PCB = HERE.parent / "hub-ch634x.kicad_pcb"
MODELS = HERE.parent.parent / "lib" / "usbhub.3dshapes"

# ------------------------------------------------------------------- parameters
CLR = 0.4          # board edge to inner wall
WALL = 3.1         # wall thickness
CORNER = 9.0       # outside corners: size of the continuous curve (see squircle)
TONGUE = 1.5       # inner part of the wall above the joint (base)
GAP = 0.3          # tongue to skirt
FLOOR = 2.0        # base floor
TOP = 2.0          # lid top
UNDER = 3.4        # space below the board (USB-A legs: 2.9 mm)
LEDGE = 0.8        # board rests on this much of its edge
Z_SKIRT = 1.0      # lid skirt bottom = base full wall top
Z_JOINT = 3.35     # tongue top = lid wall bottom (just above the USB-C shells)
Z_CEIL = 8.0       # lid ceiling (USB-A rim: 7.75)
Z_CEIL_JACK = 11.0 # ... with the barrel jack (10.7)
FIT = 0.3          # pads stop this far from what they press on
# screws, from below: M3 x 10, any head up to 6 mm wide and 3 mm high
SCREW_D, SCREW_L = 3.6, 10.0
HEAD_D, HEAD_DEPTH = 6.5, 3.2      # recess for the head, from the outside
BOSS_D = 9.4       # base: around the head's recess
POST_D = 7.0       # lid posts, and the bosses' top just below the board
POST_NECK = 1.2    # height of that top part (the USB-C legs are close to it)
PILOT = 4.0        # for M3 inserts, up to 6 mm long; 2.6: thread cut into the plastic
PILOT_TOP = 8.6    # end of the hole in the posts
LID_GAP = 0.3      # the lid stands on its posts; its walls stop this far above the base
FEET_D, FEET_DEPTH = 8.4, 0.5
ENGRAVE = 0.8      # depth (JLC3DP's minimum); lines about 0.8 wide (bold, 6 or larger)
FONT = "DejaVu Sans"
# light pipes
PIPE_D, PIPE_HOLE = 2.2, 2.7       # pin, and its hole in the lid
COLLAR_D, COLLAR_H = 4.0, 0.8
POCKET_D, POCKET_H = 4.6, 1.0      # for the collar, in the lid's underside
PIPE_GAP = 0.4     # LED to its light pipe
PIPE_WALL = 0.5    # light pipe to the walls
PIPE_SPARES = 2
PLAY = 0.4         # around the connectors
THIN = 1.2         # thinner remains of the walls next to the openings are removed
VENTS = False      # slots above and below the hub chip

# ---------------------------------------------------------------- board data
tree = parse(PCB.read_text())


def items(node, key):
    return [x for x in node if isinstance(x, list) and x and x[0] == key]


def item(node, key):
    r = items(node, key)
    return r[0] if r else None


def xy(n):
    return float(n[1]), float(n[2])


def outline():
    """Board outline from Edge.Cuts (lines and arcs) as a shapely polygon."""
    segs = []
    for g in tree:
        if not (isinstance(g, list) and g and g[0] in ("gr_line", "gr_arc", "gr_rect")):
            continue
        if item(g, "layer")[1] != "Edge.Cuts":
            continue
        if g[0] == "gr_rect":
            (x0, y0), (x1, y1) = xy(item(g, "start")), xy(item(g, "end"))
            return sbox(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
        s, e = xy(item(g, "start")), xy(item(g, "end"))
        if g[0] == "gr_line":
            segs.append([s, e])
            continue
        m = xy(item(g, "mid"))
        # circle through s, m, e
        ax, ay = s; bx, by = m; cx, cy = e
        d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
        ux = ((ax**2 + ay**2) * (by - cy) + (bx**2 + by**2) * (cy - ay) + (cx**2 + cy**2) * (ay - by)) / d
        uy = ((ax**2 + ay**2) * (cx - bx) + (bx**2 + by**2) * (ax - cx) + (cx**2 + cy**2) * (bx - ax)) / d
        r = math.hypot(ax - ux, ay - uy)
        a0, am, a1 = (math.atan2(p[1] - uy, p[0] - ux) for p in (s, m, e))

        def norm(a):
            return (a - a0) % (2 * math.pi)
        sweep = norm(a1) if norm(am) < norm(a1) else norm(a1) - 2 * math.pi
        n = max(4, int(abs(sweep) / math.radians(10)))
        segs.append([(ux + r * math.cos(a0 + sweep * i / n), uy + r * math.sin(a0 + sweep * i / n))
                     for i in range(n + 1)])
    # chain the segments
    ring = segs.pop(0)
    while segs:
        for i, sg in enumerate(segs):
            if math.dist(sg[0], ring[-1]) < 1e-3:
                ring += sg[1:]; segs.pop(i); break
            if math.dist(sg[-1], ring[-1]) < 1e-3:
                ring += sg[::-1][1:]; segs.pop(i); break
        else:
            raise SystemExit("Edge.Cuts outline is not closed")
    return SPoly(ring)


PCB_T = float(item(item(tree, "general"), "thickness")[1])
Z_FLOOR = -PCB_T - UNDER          # floor top
Z_BOT = Z_FLOOR - FLOOR           # outside bottom

footprints = {}
for fp in items(tree, "footprint"):
    ref = [p[2] for p in items(fp, "property") if p[1] == "Reference"][0]
    at = item(fp, "at")
    rot = float(at[3]) if len(at) > 3 else 0.0
    footprints[ref] = (float(at[1]), float(at[2]), rot, fp)


def at(ref, dx=0.0, dy=0.0):
    """KiCad position of a point given relative to a footprint (its own axes)."""
    fx, fy, rot, _ = footprints[ref]
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return fx + dx * c + dy * s, fy - dx * s + dy * c


def tht_pins():
    out = []
    for ref, (_, _, _, fp) in footprints.items():
        for p in items(fp, "pad"):
            if p[2] in ("thru_hole", "np_thru_hole"):
                out.append(at(ref, *xy(item(p, "at"))))
    return out


BOARD = outline()
bx0, by0, bx1, by1 = BOARD.bounds

HOLES = [at(r)[:2] for r in ("H1", "H2", "H3", "H4")]
USB_A = {"J3": "1", "J6": "4", "J5": "3"}              # opening left; hub port number
USB_C = {"J1": "back", "J2": "right", "J4": "front"}   # wall
CHARGER, JACK = "J2", "J7"     # only one of them is fitted
JACK_DNP = (CHARGER, "R5", "R6")       # not fitted with the jack: J2 and its CC resistors
LEDS = ("D4", "D7", "D6", "D5", "D3", "D13")
A_MOUTH, A_W, A_Z0, A_Z1 = 13.9, 14.6, 0.55, 7.75      # USB-A: front edge (own axes), rim
A_SHELL = 7.0
C_MOUTH, C_W, C_Z1 = 8.15, 8.94, 3.16                  # USB-C: front edge, shell
PLUG_A = (16.6, 8.6, 4.15)     # recess for the plug's overmould: width, height, z of the centre
PLUG_C = (12.8, 7.0, 1.58)

IX0, IX1 = bx0 - CLR, bx1 + CLR
IY0, IY1 = by0 - CLR, by1 + CLR
R_IN = 2.3                     # the board's corners are rounded 2 mm or more


# ----------------------------------------------------------- shape helpers
def rrect(x0, y0, x1, y1, r):
    return sbox(x0 + r, y0 + r, x1 - r, y1 - r).buffer(r, quad_segs=8) if r > 0 else sbox(x0, y0, x1, y1)


def squircle(x0, y0, x1, y1, r):
    """Rectangle with continuous corners as on Apple's devices and icons: not
    an arc, the curvature grows gradually from the straight sides. Each corner
    is three Bezier curves (the well-known iOS 7 shape) and takes 1.53 r of
    both sides; in the middle it is about as deep as an arc of radius r."""
    a, b, c, d, e, f, g, h = (1.52866498, 1.08849296, 0.86840694, 0.63149379,
                              0.07491139, 0.37282383, 0.16905956, 0.0)
    curves = [((a, h), (b, h), (c, h), (d, e)), ((d, e), (f, g), (g, f), (e, d)), ((e, d), (h, c), (h, b), (h, a))]
    corner = [(h + a, h)]
    for p in curves:
        for i in range(1, 17):
            t = i / 16
            w = ((1 - t)**3, 3 * t * (1 - t)**2, 3 * t * t * (1 - t), t**3)
            corner.append(tuple(r * sum(wk * pk[k] for wk, pk in zip(w, p)) for k in (0, 1)))
    corner[0] = (r * a, 0.0)
    back = corner[::-1]
    return SPoly([(x0 + u, y0 + v) for u, v in corner] + [(x0 + u, y1 - v) for u, v in back]
                 + [(x1 - u, y1 - v) for u, v in corner] + [(x1 - u, y0 + v) for u, v in back])


def ring_at(off, r):
    return rrect(IX0 - off, IY0 - off, IX1 + off, IY1 + off, r)


def prism(shp, z0, z1):
    """Extrude a shapely (multi)polygon in KiCad coordinates from z0 to z1."""
    if shp.is_empty:
        return None
    part = None
    for g in getattr(shp, "geoms", [shp]):
        g = g.simplify(0.002)
        face = Polygon(*[(x, -y) for x, y in list(g.exterior.coords)[:-1]], align=None)
        solid = extrude(Plane.XY.offset(z0) * face, z1 - z0, dir=(0, 0, 1))
        for hole in g.interiors:
            hf = Polygon(*[(x, -y) for x, y in list(hole.coords)[:-1]], align=None)
            solid -= extrude(Plane.XY.offset(z0 - 0.01) * hf, z1 - z0 + 0.02, dir=(0, 0, 1))
        part = solid if part is None else part + solid
    return part


def kbox(x0, y0, x1, y1, z0, z1):
    return Pos((x0 + x1) / 2, -(y0 + y1) / 2, (z0 + z1) / 2) * Box(abs(x1 - x0), abs(y1 - y0), z1 - z0)


def kcyl(x, y, d, z0, z1):
    return Pos(x, -y, (z0 + z1) / 2) * Cylinder(d / 2, z1 - z0)


OUTER = squircle(IX0 - WALL, IY0 - WALL, IX1 + WALL, IY1 + WALL, CORNER)
INNER = ring_at(0, R_IN)
# the joint follows the outside: the lid's skirt is equally thick all round, the
# tongue ends where the corners leave no room for it
SKIRT_IN = OUTER.buffer(-(WALL - TONGUE - GAP), quad_segs=16)
TONGUE_RING = OUTER.buffer(-(WALL - TONGUE), quad_segs=16).difference(INNER).buffer(-0.5).buffer(0.5)

def opening(ref, mouth, shell, plug):
    """Two boxes through the wall a connector opens to (footprint axis +y):
    around its shell, and from its mouth outwards around the plug."""
    w, z0, z1 = shell
    pw, ph, pz = plug
    out = []
    for hw, d0, a, b in ((w / 2 + PLAY, mouth - 2.2, z0 - PLAY, z1 + PLAY),
                         (pw / 2, mouth - 0.05, pz - ph / 2, pz + ph / 2)):
        p, q = at(ref, -hw, d0), at(ref, hw, mouth + 4)
        out.append(kbox(min(p[0], q[0]), min(p[1], q[1]), max(p[0], q[0]), max(p[1], q[1]), a, b))
    return out


BOXES = None


def boxes():
    global BOXES
    if BOXES is None:
        BOXES = model_boxes()
    return BOXES


def jack_box():
    return next(b for b in boxes() if b[0].startswith("BarrelJack"))


def usb_c(jack):
    """The USB-C connectors that are fitted."""
    return [r for r in USB_C if not (jack and r == CHARGER)]


def cuts(jack):
    out = []
    for r in USB_A:
        out += opening(r, A_MOUTH, (A_W, A_Z0, A_Z1), PLUG_A)
    for r in usb_c(jack):
        out += opening(r, C_MOUTH, (C_W, 0.0, C_Z1), PLUG_C)
    if jack:
        _, x0, y0, x1, y1, z0, z1 = jack_box()
        out.append(kbox(bx1 - 2, y0 - 0.2, bx1 + 5, y1 + 0.2, -0.3, z1 + 0.3))
        out.append(kbox(x1 - 0.05, y0 - 1.5, bx1 + 5, y1 + 1.5, -0.3, z1 + 0.3))      # the plug's body
    return out


def upwards(ref_cuts, z):
    """The same openings, open to the joint, so that the board drops in."""
    out = []
    for c in ref_cuts:
        b = c.bounding_box()
        if b.min.Z < z < b.max.Z + 1:
            out.append(Pos((b.min.X + b.max.X) / 2, (b.min.Y + b.max.Y) / 2, (b.min.Z + z + 1) / 2)
                       * Box(b.size.X, b.size.Y, z + 1 - b.min.Z))
    return out


def leftovers(part, ring, boxes_, z0, z1, small=0.0):
    """Remove what the openings leave of a wall (its outline: ring) between z0
    and z1 where it is thinner than THIN, and pieces smaller than small (mm2)."""
    bb = [c.bounding_box() for c in boxes_]
    levels = sorted({z0, z1, *(z for b in bb for z in (b.min.Z, b.max.Z) if z0 < z < z1)})
    for a, b in zip(levels, levels[1:]):
        gone = unary_union([sbox(c.min.X, -c.max.Y, c.max.X, -c.min.Y) for c in bb
                            if c.min.Z < (a + b) / 2 < c.max.Z])
        left = ring.difference(gone)
        good = left.buffer(-THIN / 2, join_style=2).buffer(THIN / 2, join_style=2)
        good = unary_union([g for g in getattr(good, "geoms", [good]) if g.area > small])
        for g in getattr(left.difference(good.buffer(0.02)), "geoms", []) or []:
            if g.area > 0.03:
                part -= prism(g.buffer(0.03, join_style=2), a - 0.005, b + 0.005)
    return part


def slots(z0, z1):
    if not VENTS:
        return []
    x, y = at("U1")
    return [prism(rrect(x - 9, y + k * 3.4 - 0.8, x + 9, y + k * 3.4 + 0.8, 0.79), z0, z1)
            for k in range(-2, 3)]


# ------------------------------------------------------------------- base
def make_base(jack):
    base = prism(OUTER, Z_BOT, Z_SKIRT)
    base += prism(TONGUE_RING, Z_SKIRT - 0.01, Z_JOINT)
    base -= prism(INNER.buffer(-0.001), Z_FLOOR, Z_JOINT + 1)
    keep_clear = unary_union([sbox(x - 1.2, y - 1.2, x + 1.2, y + 1.2) for x, y in tht_pins()])
    ledge = INNER.difference(BOARD.buffer(-LEDGE)).difference(keep_clear)
    base += prism(ledge, Z_FLOOR - 0.01, -PCB_T)
    for x, y in HOLES:
        base += kcyl(x, y, BOSS_D, Z_FLOOR - 0.01, -PCB_T - POST_NECK) & prism(OUTER, Z_BOT, 0)
        base += kcyl(x, y, POST_D, Z_FLOOR, -PCB_T)
    for x, y in HOLES:
        z = Z_BOT + HEAD_DEPTH
        base -= kcyl(x, y, HEAD_D, Z_BOT - 1, z)
        base -= kcyl(x, y, SCREW_D, z - 1, 0)
    ups = upwards(cuts(jack), Z_JOINT)
    for c in ups:
        base -= c
    base = leftovers(base, OUTER.difference(INNER), ups, -PCB_T, Z_SKIRT)
    base = leftovers(base, TONGUE_RING, ups, Z_SKIRT, Z_JOINT + 0.1, small=8.0)
    for s in slots(Z_BOT - 1, Z_FLOOR + 1):
        base -= s
    for x in (IX0 + 6, IX1 - 6):
        for y in (IY0 + 14, IY1 - 14):
            base -= kcyl(x, y, FEET_D, Z_BOT - 1, Z_BOT + FEET_DEPTH)
    return base


# -------------------------------------------------------------------- lid
def led_top():
    return max(b[6] for b in boxes() if b[0].startswith("LED_"))


def pipe_axes():
    """Above the LEDs, but not too close to the walls."""
    room = INNER.buffer(-PIPE_D / 2 - PIPE_WALL)
    return [nearest_points(room, Point(at(ref)))[0].coords[0] for ref in LEDS]


def make_pipe(x, y, z_ceil):
    collar_top = z_ceil + POCKET_H
    return kcyl(x, y, PIPE_D, led_top() + PIPE_GAP, z_ceil + TOP) + kcyl(x, y, COLLAR_D, collar_top - COLLAR_H, collar_top)


def make_pipes(jack):
    """The light pipes in their places."""
    return Compound(children=[make_pipe(x, y, Z_CEIL_JACK if jack else Z_CEIL) for x, y in pipe_axes()])


def pipe_strip(jack):
    """The light pipes as they are printed: side by side on a bar."""
    z_ceil, pitch, n = Z_CEIL_JACK if jack else Z_CEIL, 6.0, len(LEDS) + PIPE_SPARES
    z = (led_top() + PIPE_GAP + z_ceil) / 2
    strip = kbox(-1, 3.5, (n - 1) * pitch + 1, 5.5, z - 1, z + 1)
    for i in range(n):
        strip += make_pipe(i * pitch, 0, z_ceil)
        strip += kbox(i * pitch - .6, PIPE_D / 2 - .3, i * pitch + .6, 3.6, z - .6, z + .6)
    return strip


def label(text, x, y, size, z_top):
    return extrude(Pos(x, -y, z_top - ENGRAVE) * Text(text, font_size=size, font=FONT, font_style=FontStyle.BOLD), ENGRAVE + 1)


def make_lid(jack):
    z_ceil = Z_CEIL_JACK if jack else Z_CEIL
    z_top = z_ceil + TOP
    lid = prism(OUTER, Z_JOINT + LID_GAP, z_top)
    lid += prism(OUTER.difference(SKIRT_IN), Z_SKIRT + LID_GAP, Z_JOINT + LID_GAP + 0.01)
    lid -= prism(INNER, Z_JOINT - 0.01, z_ceil)

    for ref in USB_A:      # pads on the USB-A shells
        x, y = at(ref, 0, 5.0)
        lid += kbox(x - 4, y - 1.5, x + 4, y + 1.5, A_SHELL + FIT, z_ceil + 0.01)

    for x, y in HOLES:
        lid += kcyl(x, y, POST_D, 0, z_ceil + 0.01)
        lid -= kcyl(x, y, PILOT, -1, PILOT_TOP)
        lid -= kcyl(x, y, max(PILOT, 3.2) + 0.2, -1, 0.6)      # lead-in
    for c in cuts(jack):
        lid -= c
    lid = leftovers(lid, OUTER.difference(SKIRT_IN), cuts(jack), Z_SKIRT, Z_JOINT + LID_GAP)
    lid = leftovers(lid, OUTER.difference(INNER), cuts(jack), Z_JOINT + LID_GAP, z_ceil)
    for s in slots(z_ceil - 1, z_top + 1):
        lid -= s
    for ref, n in USB_A.items():
        lid -= label(n, 122.5, at(ref)[1], 7, z_top)
    lid -= label("2", at("J4")[0], 126.0, 7, z_top)
    lid -= label("PC", at("J1")[0], 78.5, 6, z_top)
    lid -= label("5V", 167.5, sum(jack_box()[2:5:2]) / 2 if jack else at(CHARGER)[1], 6.4, z_top)
    lid -= label("ON", 165.5, at("D3")[1], 6, z_top)
    lid -= label("ERR", 164.0, at("D13")[1], 5.7, z_top)
    for x, y in pipe_axes():
        lid -= kcyl(x, y, PIPE_HOLE, z_ceil - 1, z_top + 1)
        lid -= kcyl(x, y, POCKET_D, 0, z_ceil + POCKET_H)      # down to the edge: the collar's way in, past the wall
    return lid


# ------------------------------------------------------------------ check
def model_boxes():
    """(name, x0, y0, x1, y1, z0, z1) of every 3D model, KiCad coordinates,
    z above the board's top surface, from a VRML export of the board."""
    import re
    import numpy as np
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["kicad-cli", "pcb", "export", "vrml", "--units", "mm", "--models-dir", "models",
                        "--models-relative", "-o", f"{d}/b.wrl", str(PCB)], check=True, capture_output=True)
        s = Path(f"{d}/b.wrl").read_text()
        cache, out = {}, []
        cx, cy = (bx0 + bx1) / 2, (by0 + by1) / 2
        pat = (r"Transform \{\s*(rotation ([-\d.e ]+)\n)?\s*translation ([-\d.e ]+)\n\s*scale ([-\d.e ]+)\n"
               r"\s*children \[\s*Inline \{\s*url \"([^\"]+)\"")
        for m in re.finditer(pat, s):
            fn = m.group(5)
            if fn not in cache:
                t = Path(d, fn).read_text()
                cache[fn] = np.vstack([np.array(p.replace(",", " ").split(), float).reshape(-1, 3)
                                       for p in re.findall(r"point\s*\[([^\]]*)\]", t)])
            rot = [float(x) for x in m.group(2).split()] if m.group(2) else [0, 0, 1, 0]
            k = np.array(rot[:3]) / np.linalg.norm(rot[:3])
            K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
            R = np.eye(3) + math.sin(rot[3]) * K + (1 - math.cos(rot[3])) * K @ K
            q = (cache[fn] * np.array(m.group(4).split(), float) @ R.T + np.array(m.group(3).split(), float)) * 2.54
            lo, hi = q.min(0), q.max(0)
            out.append((Path(fn).stem, lo[0] + cx, cy - hi[1], hi[0] + cx, cy - lo[1],
                        lo[2] - PCB_T / 2, hi[2] - PCB_T / 2))
    return out


def connectors(jack):
    """The USB connectors' real shapes, placed (not just bounding boxes)."""
    out = []
    for refs, name in ((USB_A, "USB3_A_Receptacle_HCTL_HC-ST-003-01-J"),
                       (usb_c(jack), "USB_C_Receptacle_SHOUHAN_TYPE-C-24P-QCHT")):
        model = import_step(MODELS / f"{name}.step")
        for r in refs:
            x, y, rot, _ = footprints[r]
            out.append((r, Pos(x, -y, 0) * Rot(0, 0, rot) * model))
    return out


def volume(part, body):
    r = part & body
    return 0.0 if r is None else sum(s.volume for s in r.solids()) if hasattr(r, "solids") else r.volume


def tiles(part, n=5):
    """The part cut into n x n tiles with their bounding boxes: a small body
    only has to be intersected with the tiles it can touch."""
    b = part.bounding_box()
    w, h, m = b.size.X / n, b.size.Y / n, 1.0
    out = []
    for i in range(n):
        for j in range(n):
            x, y = b.min.X + (i + .5) * w, b.min.Y + (j + .5) * h
            t = part & Pos(x, y, (b.min.Z + b.max.Z) / 2) * Box(w, h, b.size.Z + m)
            if t is not None and t.solids():
                out += [(s, s.bounding_box()) for s in t.solids()]
    return out


def overlap(pieces, body):
    b, v = body.bounding_box(), 0.0
    for piece, p in pieces:
        if all(getattr(b.min, a) < getattr(p.max, a) and getattr(p.min, a) < getattr(b.max, a) for a in "XYZ"):
            v += volume(piece, body)
    return v


def check(base, lid, pipes, jack, i, n):
    bodies = [("board", prism(BOARD, -PCB_T + 0.01, -0.01))]
    for name, x0, y0, x1, y1, z0, z1 in boxes():
        if name.startswith("USB") or (name.startswith("BarrelJack") and not jack):
            continue
        bodies.append((name, kbox(x0 + 0.02, y0 + 0.02, x1 - 0.02, y1 - 0.02, max(z0, 0) + 0.02, z1 - 0.02)))
    for ref, (_, _, _, fp) in footprints.items():      # solder tails
        if ref.startswith("J") and not (jack and ref == CHARGER):
            tail = 0.9 if ref in USB_C else 2.9
            bodies += [("pin of " + ref, kcyl(*at(ref, *xy(item(p, "at"))), 1.2, -PCB_T - tail, -PCB_T))
                       for p in items(fp, "pad") if p[2] in ("thru_hole", "np_thru_hole")]
    for r, m in connectors(jack):
        bodies += [(r, s) for s in m.solids()]
    for r in USB_A:       # plugs fully inserted: overmould up to the connector's mouth
        p, q = at(r, -8, A_MOUTH), at(r, 8, A_MOUTH + 20)
        bodies.append((f"plug in {r}", kbox(min(p[0], q[0]), min(p[1], q[1]), max(p[0], q[0]), max(p[1], q[1]), 0.15, 8.15)))
    for r in usb_c(jack):
        p, q = at(r, -6.17, C_MOUTH), at(r, 6.17, C_MOUTH + 20)
        bodies.append((f"plug in {r}", kbox(min(p[0], q[0]), min(p[1], q[1]), max(p[0], q[0]), max(p[1], q[1]), -1.67, 4.83)))
    jobs = [(name, body, pname, part) for name, body in bodies for pname, part in (("base", base), ("lid", lid), ("light pipes", pipes))]
    # dropping the board in: the connectors on their way down into the base
    for r, m in connectors(jack):
        for dz in (1, 2, 3, 4, 5):
            jobs += [(f"{r} raised by {dz} mm", Pos(0, 0, dz) * s, "base", base) for s in m.solids()]
    if jack:
        _, x0, y0, x1, y1, z0, z1 = jack_box()
        jobs.append(("jack going in", kbox(x0, y0, x1, y1, 0.02, z1), "base", base))
    jobs.append(("lid", lid, "base", base))
    jobs += [("lid", lid, "light pipes", pipes), ("base", base, "light pipes", pipes)]
    # pushing the light pipes into the lid from below
    jobs += [(f"light pipe lowered by {dz} mm", Pos(0, 0, -dz) * s, "lid", lid)
             for s in pipes.solids() for dz in (0.5, 1, 2, 4, 6, 8)]
    z = Z_BOT + HEAD_DEPTH
    for k, (x, y) in enumerate(HOLES):
        jobs.append((f"screw {k + 1}", kcyl(x, y, 6.0, z - 3, z) + kcyl(x, y, 3.0, z - 1, 0), "base", base))
    assert z + SCREW_L < PILOT_TOP - 0.5, "the screws reach the end of their holes"
    bad = 0
    cut = {"base": tiles(base), "lid": tiles(lid), "light pipes": [(s, s.bounding_box()) for s in pipes.solids()]}
    for pname, part in (("base", base), ("lid", lid)):      # the tiles are the whole part
        assert abs(sum(t.volume for t, _ in cut[pname]) - part.volume) < 0.01, "tiles"
    for name, body, pname, part in jobs[i::n]:
        v = overlap(cut[pname], body)
        if v > 0.01:
            bad += 1
            print(f"  {name} hits the {pname}: {v:.2f} mm3")
    if i == 0:
        for pname, part in (("base", base), ("lid", lid)):
            k = len(part.solids())
            if k != 1 or not part.is_valid:
                bad += 1
                print(f"  {pname}: {k} solids, valid {part.is_valid}")
        if len(pipes.solids()) != len(LEDS) or len(pipe_strip(jack).solids()) != 1:
            bad += 1
            print("  light pipes: wrong number of solids")
    print(f"  {'jack' if jack else 'no jack'}: {len(jobs[i::n])} of {len(jobs)} pairs checked, {bad} problems")
    return bad


def fitted(jack):
    """kicad-cli options: with the barrel jack or with the USB-C charger input."""
    if jack:
        dnp = {r for r, (_, _, _, fp) in footprints.items() if "dnp" in (item(fp, "attr") or [])}
        return ["--component-filter", ",".join(r for r in footprints if r == JACK or r not in dnp.union(JACK_DNP))]
    return ["--no-dnp"]


def board_model(jack):
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["kicad-cli", "pcb", "export", "step", "--subst-models", "-f", "-o", f"{d}/b.step"]
                       + fitted(jack) + [str(PCB)], check=True, capture_output=True)
        m = import_step(f"{d}/b.step")
    pcb = max(m.solids(), key=lambda s: s.bounding_box().size.X * s.bounding_box().size.Y).bounding_box()
    return Pos(0, 0, -pcb.max.Z) * m


# ------------------------------------------------------------------- web
# The web viewer (web/index.html): one GLB per part, in glTF's frame (metres,
# y up: x as in KiCad, y = z here, z = y(KiCad)), compressed with Draco by
# gltf-transform; web/manifest.json names them and holds EXPLODE.
WEB = HERE / "web"
GLTF_TRANSFORM = ["npx", "--yes", "@gltf-transform/cli@4.5.1"]
EXPLODE = {"base": 0.0, "pcb": 22.0, "pipes": 36.0, "lid": 50.0}      # exploded view: how far each part moves up (mm)


def baked(shape, label, colour):
    """A copy with its placement in the geometry: build123d's glTF export
    turns the geometry to y up but not the placement."""
    from build123d import Shape
    try:        # build123d 0.15 and later
        from nanocct.BRepBuilderAPI import BRepBuilderAPI_Transform
        from nanocct.TopLoc import TopLoc_Location
    except ImportError:
        from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
        from OCP.TopLoc import TopLoc_Location
    trsf = shape.wrapped.Location().Transformation()
    out = Shape.cast(BRepBuilderAPI_Transform(shape.wrapped.Located(TopLoc_Location()), trsf, True).Shape())
    out.label, out.color = label, colour
    return out


def leaves(shape):
    """The parts of an assembly, with their placements combined."""
    if not shape.children:
        return [shape]
    out = []
    for ch in shape.children:
        for leaf in leaves(ch):
            moved = shape.location * leaf
            moved.label, moved.color = leaf.label or shape.label, leaf.color or shape.color
            out.append(moved)
    return out


def pbr(path, metal):
    """Sets metalness and roughness in a GLB where a material has none
    (build123d writes none, KiCad none for the parts; glTF then means: all
    metal, which mirrors the viewer's white environment and looks white):
    plastic, or metal where metal(rgb) says so (0..1, linear)."""
    import json
    import struct
    data = path.read_bytes()
    n = struct.unpack("<I", data[12:16])[0]
    doc = json.loads(data[20:20 + n])
    for m in doc.get("materials", []):
        p = m.setdefault("pbrMetallicRoughness", {})
        if "metallicFactor" in p:
            continue
        is_metal = metal(p.get("baseColorFactor", [1, 1, 1, 1])[:3])
        p["metallicFactor"], p["roughnessFactor"] = (1.0, 0.45) if is_metal else (0.0, 0.6)
        c = p.get("baseColorFactor", [1, 1, 1, 1])
        if is_metal and max(c[:3]) - min(c[:3]) < 0.15 * max(c[:3]):
            # the models' silver is nearly white: a darker metal (gold stays)
            p["baseColorFactor"] = [x * 0.45 for x in c[:3]] + c[3:]
    js = json.dumps(doc, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    rest = data[20 + n:]
    path.write_bytes(data[:8] + struct.pack("<I", 20 + len(js) + len(rest)) + struct.pack("<I", len(js))
                     + data[16:20] + js + rest)


def metallic(rgb):
    """Silver (light grey, not white) and gold or brass (yellow, light,
    not pure yellow)."""
    import colorsys
    h, s, v = colorsys.rgb_to_hsv(*(c ** (1 / 2.2) for c in rgb))   # as seen (sRGB)
    return (s < 0.12 and 0.55 < v < 0.97) or (0.08 < h < 0.17 and 0.3 < s < 0.9 and v > 0.6)


def web(base, lid, pipes, jack):
    """Writes the GLB files of one variant."""
    from build123d import export_gltf
    WEB.mkdir(exist_ok=True)
    suffix = "-jack" if jack else ""
    with tempfile.TemporaryDirectory() as d:
        raw = Path(d)
        for name, part, colour in (("base", base, Color(0.22, 0.23, 0.25)), ("lid", lid, Color(0.22, 0.23, 0.25)),
                                   ("pipes", pipes, Color(0.75, 0.85, 0.9))):
            export_gltf(Compound(children=[baked(part, name, colour)], label=name), str(raw / f"{name}.glb"),
                        binary=True, linear_deflection=0.02, angular_deflection=0.2)
            pbr(raw / f"{name}.glb", lambda rgb: False)
        subprocess.run(["kicad-cli", "pcb", "export", "glb", "--user-origin", "0x0mm", "--subst-models",
                        "--include-tracks", "--include-pads", "--include-zones", "--include-silkscreen",
                        "--include-soldermask", *fitted(jack), "-f", "-o", str(raw / "pcb.glb"),
                        str(PCB)], check=True, capture_output=True)
        pbr(raw / "pcb.glb", metallic)
        for name in EXPLODE:
            out = WEB / f"{name}{suffix}.glb"
            subprocess.run(GLTF_TRANSFORM + ["optimize", str(raw / f"{name}.glb"), str(out), "--compress", "draco",
                                             "--simplify", "false", "--texture-compress", "false"],
                           check=True, capture_output=True)
            print(f"  web/{out.name}: {out.stat().st_size / 1e6:.2f} MB")


def web_manifest():
    import json
    (WEB / "manifest.json").write_text(json.dumps({
        "variants": {v: {g: f"{g}{x}.glb" for g in EXPLODE} for v, x in (("plain", ""), ("jack", "-jack"))},
        "explode": {g: d / 1000 for g, d in EXPLODE.items()},      # metres, along y
        "shift": {"pcb": -PCB_T / 1000},                           # KiCad's GLB: board bottom at y = 0
        "centre": [(bx0 + bx1) / 2000, 0.0, (by0 + by1) / 2000],
    }, indent=1) + "\n")


def job(jack, i, n):
    """One variant: slice 0 writes the files, every slice does 1/n of the check."""
    name = "hub-ch634x" + ("-jack" if jack else "")
    base, lid, pipes = make_base(jack), make_lid(jack), make_pipes(jack)
    if i == 0:
        base.color = lid.color = Color(0.12, 0.12, 0.13)
        strip = pipe_strip(jack)
        strip.color = pipes.color = Color(0.85, 0.92, 0.95, 0.45)
        pipes.label = "pipes"
        for part, p in (("base", base), ("lid", lid), ("pipes", strip)):
            p.label = part
            export_step(p, HERE / f"{name}-{part}.step")
        export_stl(base, HERE / f"{name}-base.stl", tolerance=0.01, angular_tolerance=0.2)
        export_stl(Rot(180, 0, 0) * lid, HERE / f"{name}-lid.stl", tolerance=0.01, angular_tolerance=0.2)
        export_stl(strip, HERE / f"{name}-pipes.stl", tolerance=0.01, angular_tolerance=0.1)
        a, b = base.bounding_box(), lid.bounding_box()
        print(f"{name}: outside {a.size.X:.1f} x {a.size.Y:.1f} x {b.max.Z - a.min.Z:.1f} mm")
        if "--web" in sys.argv:
            web(base, lid, pipes, jack)
        if "--assembly" in sys.argv:
            export_step(Compound(label=name, children=[base, lid, pipes, board_model(jack)]), HERE / f"{name}-assembly.step")
    return check(base, lid, pipes, jack, i, n) if "--check" in sys.argv else 0


def main():
    if "--job" in sys.argv:
        k = sys.argv.index("--job")
        jack, i, n = map(int, sys.argv[k + 1:k + 4])
        sys.exit(1 if job(bool(jack), i, n) else 0)
    n = 3 if "--check" in sys.argv else 1      # processes per variant
    ps = [subprocess.Popen([sys.executable, __file__, *sys.argv[1:], "--job", str(j), str(i), str(n)])
          for j in (0, 1) for i in range(n)]
    bad = [p.wait() for p in ps]
    if "--web" in sys.argv:
        web_manifest()
    if "--check" in sys.argv:
        print("check: " + ("PROBLEMS, see above" if any(bad) else "no collisions"))
    sys.exit(1 if any(bad) else 0)


if __name__ == "__main__":
    main()
