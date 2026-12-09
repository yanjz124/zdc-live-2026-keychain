"""'I survived the IAD PenFed tunnel' coaster: two-color STL / Bambu 3MF generator.

Traces the artwork in art/iad_penfed_tunnel.png (blue on white) into vector outlines and builds a
round coaster from it: a white disc with the blue artwork inlaid flush into the face. The coaster
is cut at the outer edge of the artwork's outer blue ring, so that ring becomes the rim.

    python coaster.py                       # one 95 mm coaster
    python coaster.py --count 3 --preview   # a full plate of three, plus a PNG of the face
    python coaster.py --diameter 100

The DECORATED face prints against the plate (mirrored, so it reads correctly once flipped): it comes
out as flat and even as the plate itself, and all the color changes happen in the first three
layers. Everything above them is plain white, so a coaster costs only six filament changes.

Model coordinates: mm, Z up, decorated face at z = 0.
"""
import argparse
import math
import os
from functools import reduce

import manifold3d as m3d
import numpy as np
from shapely import affinity
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

import keychain as kc

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "art", "iad_penfed_tunnel.png")

WHITE, BLUE = "white", "blue"
COLORS = (WHITE, BLUE)
HEX = {WHITE: "#FFFFFF", BLUE: "#1F3F94"}   # the artwork's blue, sampled from the image

DIAMETER = 95.0          # fits three on a P2S plate with the purge tower in the fourth quadrant
THICK = kc.THICK         # 4.16 mm, 30 layers, same layer plan as the keychain
INLAY = kc.INLAY_BOTTOM  # 0.38 mm: layers 1-3 carry the artwork
EDGE_CHAMFER = 0.6       # 45-degree chamfer on the top (back) edge, so it does not feel sharp


# ---- tracing ----
def trace(path=ART, blur=1.0, level=0.5):
    """Blue regions of the artwork as shapely geometry in pixel coordinates (y down), plus the
    centre and outer radius of the outer ring, which is where the coaster is cut."""
    from PIL import Image
    from skimage.filters import gaussian
    from skimage.measure import find_contours

    img = np.asarray(Image.open(path).convert("L"), dtype=float) / 255.0
    ink = gaussian(1.0 - img, sigma=blur)          # 1 = blue, 0 = white; blur takes out JPEG noise
    ink = np.pad(ink, 2)                           # so every contour closes
    rings = []
    for c in find_contours(ink, level):
        if len(c) < 8:
            continue
        p = Polygon(c[:, ::-1] - 2)                # (row, col) -> (x, y)
        if not p.is_valid:
            p = p.buffer(0)
        if p.area > 4:                             # specks
            rings.append(p)
    rings.sort(key=lambda p: -p.area)
    blue = reduce(lambda a, b: a.symmetric_difference(b), rings)   # even-odd: holes nest inside
    outer = rings[0]                               # the outer edge of the outer ring
    c = outer.centroid
    r = math.sqrt(outer.area / math.pi)
    return blue.simplify(0.25), (c.x, c.y), r


def face_layers(diameter):
    """{color: region} for the decorated face, in mm, centred on the origin, as seen (y up)."""
    blue, (cx, cy), r = trace()
    s = diameter / 2 / r
    g = affinity.translate(blue, -cx, -cy)
    g = affinity.scale(g, s, -s, origin=(0, 0))    # image y down -> model y up
    disc = Point(0, 0).buffer(diameter / 2, quad_segs=64)
    blue = g.intersection(disc)
    layers = {WHITE: disc.difference(blue), BLUE: blue}
    layers = {k: kc.clean(v) for k, v in layers.items()}
    return kc.merge_slivers(layers), disc


def solids_for(diameter):
    face, disc = face_layers(diameter)
    mirror = lambda g: affinity.scale(g, -1, 1, origin=(0, 0))   # face-down, reads right once flipped
    solids = {}
    for c in COLORS:
        piece = kc.extrude(mirror(face[c]), 0, INLAY)
        if c == WHITE:
            body = kc.extrude(disc, INLAY, THICK - EDGE_CHAMFER)
            top = chamfer_cap(diameter / 2, THICK - EDGE_CHAMFER, THICK)
            parts = [p for p in (piece, body, top) if p is not None]
            piece = m3d.Manifold.batch_boolean(parts, m3d.OpType.Add)
        if piece is not None and not piece.is_empty():
            solids[c] = piece
    return solids, face, disc


def chamfer_cap(r, z0, z1):
    """A frustum from radius r at z0 to r - (z1 - z0) at z1."""
    h = z1 - z0
    return m3d.Manifold.cylinder(h, r, r - h, 256).translate((0, 0, z0))


# ---- plate and 3MF ----
def use_palette():
    """Point the keychain's 3MF writer at this two-color palette."""
    kc.COLORS = COLORS
    kc.PRINT_ORDER = (WHITE, BLUE)                  # background first, then the artwork
    kc.FILAMENT_SLOT = {WHITE: 1, BLUE: 2}
    kc.FILAMENT_HEX = HEX
    kc.FLUSH_INTO = {WHITE: 450, BLUE: 300}
    kc.PROCESS_NAME = "0.14mm IAD tunnel coaster @BBL P2S 0.2 nozzle"
    # a 95 mm disc face-down holds the plate on its own; a brim would only scar the visible rim,
    # and the plain underside sits on the table, so ironing it is time for nothing
    kc.EXTRA_SETTINGS = {"brim_type": "no_brim", "ironing_type": "no ironing"}


def positions(count, diameter):
    """Up to three coasters in a 2 x 2 grid on the 256 mm plate; the purge tower takes the fourth
    cell (rear right)."""
    cell = kc.PLATE_CENTER[0] / 2                   # quadrant centres at 64 and 192
    spots = [(cell, cell), (3 * cell, cell), (cell, 3 * cell)]
    if count > len(spots):
        raise SystemExit(f"at most {len(spots)} coasters fit on a plate with the purge tower")
    if diameter + 2 * 4 > 2 * cell:          # 4 mm clear of the quadrant edges
        if count > 1:
            raise SystemExit(f"a {diameter:g} mm coaster with its brim does not fit two to a row; use --count 1")
        return [kc.PLATE_CENTER], (215, 215)   # one big coaster, tower in the corner
    return spots[:count], (3 * cell - 15, 3 * cell - 15)


def render_preview(face, disc, path, title="FACE (as seen, printed face down)"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path
    fig, ax = plt.subplots(figsize=(7, 7), facecolor="#E6E3DA")
    for c in COLORS:
        for p in kc._polys(face[c]):
            verts, codes = [], []
            for r in [p.exterior] + list(p.interiors):
                xy = list(r.coords)
                verts += xy
                codes += [Path.MOVETO] + [Path.LINETO] * (len(xy) - 2) + [Path.CLOSEPOLY]
            ax.add_patch(PathPatch(Path(verts, codes), facecolor=HEX[c], edgecolor="none"))
    x0, y0, x1, y1 = disc.bounds
    ax.set_xlim(x0 - 2, x1 + 2); ax.set_ylim(y0 - 2, y1 + 2)
    ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(title, fontsize=10)
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--diameter", type=float, default=DIAMETER, help="coaster diameter in mm (default 95)")
    ap.add_argument("--count", type=int, default=1, help="coasters on the plate, 1-3 (default 1)")
    ap.add_argument("--out", default=os.path.join(HERE, "out", "coaster"))
    ap.add_argument("--preview", action="store_true", help="also write a PNG of the face")
    args = ap.parse_args()

    use_palette()
    solids, face, disc = solids_for(args.diameter)
    os.makedirs(args.out, exist_ok=True)
    slug = f"iad_tunnel_coaster_{args.diameter:g}mm"
    for c, s in solids.items():
        kc.write_stl(s, os.path.join(args.out, f"{slug}_{c}.stl"))
    spots, tower = positions(args.count, args.diameter)
    entries = [(f"IAD tunnel coaster {i + 1}", solids, xy, 0) for i, xy in enumerate(spots)]
    name = f"{slug}_x{args.count}.3mf" if args.count > 1 else f"{slug}.3mf"
    kc.write_3mf(entries, os.path.join(args.out, name), tower=tower)
    if args.preview:
        render_preview(face, disc, os.path.join(args.out, f"{slug}_preview.png"))
    vol = sum(s.volume() for s in solids.values())
    print(f"{slug}: " + ", ".join(f"{c} {s.volume() / 1000:.1f} cm3 (genus {s.genus()})" for c, s in solids.items())
          + f"; {vol * 1.24e-3:.0f} g each at solid fill; written to {args.out}")


if __name__ == "__main__":
    main()
