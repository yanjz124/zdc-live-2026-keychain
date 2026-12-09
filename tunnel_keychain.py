"""'I survived the IAD PenFed tunnel' keychain: the coaster artwork, double sided, with a ring loop.

A small disc with the same blue artwork inlaid flush on BOTH faces and a loop on top for a split
ring. The loop and the outer ring are blue all the way through, so the edge reads blue too; the rest
of the core is white.

    python tunnel_keychain.py                       # one 50 mm keychain
    python tunnel_keychain.py --count 12 --preview  # a plate of twelve, plus a PNG of the face
    python tunnel_keychain.py --diameter 55

Same layer plan and print settings as the vZDC keychain (0.14 mm, 3 inlay layers a face, brim,
ironed top). One face prints against the plate, mirrored, so it reads correctly once flipped.
"""
import argparse
import math
import os

import manifold3d as m3d
from shapely import affinity
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

import coaster as co
import keychain as kc
import plates

WHITE, BLUE = co.WHITE, co.BLUE
DIAMETER = 50.0      # about as wide as the vZDC keychain (49.2 mm)
BOSS_R = 4.0         # the loop: same boss as the vZDC "orb" top, takes an 8 mm split ring
HOLE_D = kc.HOLE_D   # 3.4 mm, a doubled 1.2 mm split-ring wire
LOOP_REACH = 3.0     # boss centre sits this far above the disc edge
RING_FRAC = 15 / 488  # the artwork's outer ring, as a fraction of its outer radius (from the image)
# Narrowest line or gap allowed on a face: two beads of a 0.2 mm nozzle. Anything thinner can print
# as a single wobbly bead, or not at all, and the neighbouring color closes over it.
MIN_WIDTH = 0.42


def _opening(g, r):
    return g.buffer(-r, quad_segs=8).buffer(r, quad_segs=8)


def _thin(g, r, floor):
    """Pieces of g narrower than 2r, ignoring the hairline differences the opening leaves along
    every edge (pieces under `floor` thick)."""
    return [p for p in kc._polys(g.difference(_opening(g, r))) if not p.buffer(-floor).is_empty]


TIP = 1.2   # a thin piece shorter than this is a pointed corner, not a line


def _length(p):
    return p.length / 2          # half the perimeter: about the length of a long thin piece


ICON = 3.0  # an island smaller than this (the two planes) is an icon, made bolder rather than trimmed


def _bolden(p, r):
    """Grow a small icon just enough that nothing in it is thinner than 2r, so its wings and tail
    keep their shape instead of being cut back like the corners of a big shape."""
    x0, y0, x1, y1 = p.bounds
    if max(x1 - x0, y1 - y0) >= ICON:
        return p
    for grow in (0.02, 0.04, 0.06, 0.08, 0.10, 0.12, 0.14, 0.16, 0.18, 0.20):
        g = p.buffer(grow, quad_segs=8)
        if not _thin(g, r, 0.06):
            return g
    return g


def thicken(face, region, wmin=MIN_WIDTH):
    """Bring every blue line and white gap up to wmin without changing the drawing more than needed.

    Small icons are drawn bolder first. Pointed corners (short thin pieces) are blunted: a blue point is cut back, a white wedge between
    two blue shapes is filled. Real thin lines (long thin pieces) are widened instead: a blue line
    grows, a white gap is opened up by trimming the blue on both sides of it.
    """
    r = wmin / 2
    blue = unary_union([_bolden(p, r) for p in kc._polys(face[BLUE])])
    for _ in range(3):
        thin = _thin(blue, r, 0.06)
        grow = [p.buffer(0.6 * r, quad_segs=8) for p in thin if _length(p) >= TIP]
        cut = [p for p in thin if _length(p) < TIP]
        blue = unary_union([blue] + grow).difference(unary_union(cut) if cut else Polygon())
        blue = blue.intersection(region)
        gaps = _thin(region.difference(blue), r, 0.03)
        fill = [p for p in gaps if _length(p) < TIP]
        widen = [p.buffer(0.6 * r, quad_segs=8) for p in gaps if _length(p) >= TIP]
        blue = unary_union([blue] + fill).difference(unary_union(widen) if widen else Polygon())
        blue = blue.intersection(region)
    blue = kc.clean(blue)
    return kc.merge_slivers({WHITE: kc.clean(region.difference(blue)), BLUE: blue})


def shapes(diameter):
    """Face layers {color: region} as seen, the outline, and the through-blue core region."""
    face, disc = co.face_layers(diameter)
    face = thicken(face, disc)
    R = diameter / 2
    cy = R + LOOP_REACH
    boss = Point(0, cy).buffer(BOSS_R, quad_segs=32)
    # a 1.5 mm fillet where the loop meets the disc, instead of two sharp notches
    body = unary_union([disc, boss]).buffer(1.5, quad_segs=16).buffer(-1.5, quad_segs=16)
    body = unary_union([body, disc])           # closing nudges the disc edge; keep it exact
    hole = Point(0, cy).buffer(HOLE_D / 2, quad_segs=32)
    outline = body.difference(hole)
    loop = outline.difference(disc)
    rim = disc.difference(disc.buffer(-RING_FRAC * R, quad_segs=64))
    face = {WHITE: kc.clean(face[WHITE]), BLUE: kc.clean(unary_union([face[BLUE], loop]))}
    core_blue = unary_union([loop, rim])
    core = {WHITE: kc.clean(disc.difference(core_blue)), BLUE: kc.clean(core_blue)}
    return face, core, outline, cy


def solids_for(diameter):
    face, core, outline, cy = shapes(diameter)
    mirror = lambda g: affinity.scale(g, -1, 1, origin=(0, 0))   # about the vertical axis: loop stays on top
    solids = {}
    for c in co.COLORS:
        pieces = [kc.extrude(mirror(face[c]), 0, kc.INLAY_BOTTOM),
                  kc.extrude(core[c], kc.INLAY_BOTTOM, kc.THICK - kc.INLAY_TOP),
                  kc.extrude(face[c], kc.THICK - kc.INLAY_TOP, kc.THICK)]
        pieces = [p for p in pieces if p is not None and not p.is_empty()]
        if pieces:
            solids[c] = m3d.Manifold.batch_boolean(pieces, m3d.OpType.Add)
    return solids, face, outline, cy


def use_palette():
    co.use_palette()
    kc.PROCESS_NAME = "0.14mm IAD tunnel keychain @BBL P2S 0.2 nozzle"
    kc.EXTRA_SETTINGS = {}   # double sided: keep the keychain's brim and ironed top


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--diameter", type=float, default=DIAMETER, help="disc diameter in mm (default 50)")
    ap.add_argument("--count", type=int, default=1, help="keychains on the plate (default 1)")
    ap.add_argument("--out", default=os.path.join(co.HERE, "out", "tunnel_keychain"))
    ap.add_argument("--preview", action="store_true", help="also write a PNG of the face")
    args = ap.parse_args()

    use_palette()
    solids, face, outline, cy = solids_for(args.diameter)
    os.makedirs(args.out, exist_ok=True)
    slug = f"iad_tunnel_keychain_{args.diameter:g}mm"
    for c, s in solids.items():
        kc.write_stl(s, os.path.join(args.out, f"{slug}_{c}.stl"))
    x0, y0, x1, y1 = outline.bounds
    if args.count == 1:
        spots, tower, rot = [kc.PLATE_CENTER], None, 0
    else:
        spots, tower, capacity = plates.grid(x1 - x0, y1 - y0, args.count)
        if args.count > capacity:
            raise SystemExit(f"at most {capacity} fit on a plate at {args.diameter:g} mm")
        rot = 1
    entries = [(f"IAD tunnel keychain {i + 1}", solids, xy, rot) for i, xy in enumerate(spots)]
    name = f"{slug}_x{args.count}.3mf" if args.count > 1 else f"{slug}.3mf"
    kc.write_3mf(entries, os.path.join(args.out, name), tower=tower)
    if args.preview:
        co.render_preview(face, outline, os.path.join(args.out, f"{slug}_preview.png"), "FACE (both sides alike)")
    above = cy + BOSS_R - (cy + HOLE_D / 2)
    print(f"{slug}: {x1 - x0:.1f} x {y1 - y0:.1f} x {kc.THICK:.2f} mm, {above:.1f} mm above the hole; "
          + ", ".join(f"{c} {s.volume():.0f} mm3 (genus {s.genus()})" for c, s in solids.items())
          + f"; {name} written to {args.out}")


if __name__ == "__main__":
    main()
