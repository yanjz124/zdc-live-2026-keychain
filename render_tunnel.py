"""Dimensioned render of the tunnel keychain (needs pyvista: pip install pyvista).

    python tunnel_keychain.py && python render_tunnel.py
Reads the STLs from out/tunnel_keychain/ and writes docs/render_tunnel_keychain_dims.png: a straight-on
front view and a side view, both true to scale, with the main dimensions drawn on.
"""
import argparse
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pyvista as pv

import keychain as kc
import tunnel_keychain as tk

HERE = os.path.dirname(os.path.abspath(__file__))
COL = {"white": "#f4f3ef", "blue": "#1f3f94"}
DIM = "#1a1a1a"
PX_PER_MM = 24


def ortho(meshes, center, size, direction, up):
    """Orthographic shot. Returns an RGB image covering exactly `size` (w, h) mm around `center`."""
    w, h = (int(round(s * PX_PER_MM)) for s in size)
    p = pv.Plotter(off_screen=True, window_size=(w, h), lighting="none")
    p.set_background("white")
    for c, m in meshes.items():
        p.add_mesh(m, color=COL[c], ambient=0.35, diffuse=0.75, specular=0.15)
    eye = np.array(center) + 200 * np.array(direction)
    for off, i in (((-60, 80, 0), 0.75), ((60, -40, 0), 0.35)):
        p.add_light(pv.Light(position=tuple(eye + np.array(off)), focal_point=center, intensity=i))
    p.add_light(pv.Light(position=tuple(eye), focal_point=center, intensity=0.35))
    p.enable_parallel_projection()
    p.camera_position = [tuple(eye), center, up]
    p.camera.parallel_scale = size[1] / 2
    p.enable_anti_aliasing("ssaa")
    img = p.screenshot(return_img=True)
    p.close()
    return img


def dim(ax, a, b, off, text, side="out"):
    """Linear dimension from a to b, drawn `off` mm away (perpendicular), with extension lines."""
    a, b = np.array(a, float), np.array(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    n = np.array([-d[1], d[0]])
    pa, pb = a + n * off, b + n * off
    for p0, p1 in ((a, pa), (b, pb)):
        ax.plot(*zip(p0 + n * 0.6 * np.sign(off), p1 + n * 0.8 * np.sign(off)), color=DIM, lw=0.6)
    ax.annotate("", pa, pb, arrowprops=dict(arrowstyle="<|-|>", color=DIM, lw=0.8, shrinkA=0, shrinkB=0,
                                            mutation_scale=7))
    mid = (pa + pb) / 2 + n * 1.4 * np.sign(off)
    rot = np.degrees(np.arctan2(d[1], d[0]))
    rot = rot - 180 if rot > 90 else rot + 180 if rot < -90 else rot
    ax.text(*mid, text, rotation=rot, ha="center", va="center", fontsize=9, color=DIM)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--diameter", type=float, default=tk.DIAMETER)
    ap.add_argument("--out", default=os.path.join(HERE, "docs", "render_tunnel_keychain_dims.png"))
    args = ap.parse_args()

    folder = os.path.join(HERE, "out", "tunnel_keychain")
    slug = f"iad_tunnel_keychain_{args.diameter:g}mm"
    meshes = {c: pv.read(os.path.join(folder, f"{slug}_{c}.stl")) for c in COL}
    R, T = args.diameter / 2, kc.THICK
    cy = R + tk.LOOP_REACH
    top = cy + tk.BOSS_R
    hr = tk.HOLE_D / 2

    pad = 2.0
    fx0, fx1, fy0, fy1 = -R - pad, R + pad, -R - pad, top + pad
    front = ortho(meshes, (0, (fy0 + fy1) / 2, T / 2), (fx1 - fx0, fy1 - fy0), (0, 0, 1), (0, 1, 0))
    sx0, sx1 = -T / 2 - pad, T / 2 + pad
    side = ortho(meshes, (0, (fy0 + fy1) / 2, T / 2), (sx1 - sx0, fy1 - fy0), (1, 0, 0), (0, 1, 0))

    fig = plt.figure(figsize=(9, 8.2), facecolor="white")
    ax = fig.add_axes([0.04, 0.06, 0.66, 0.86])
    ax.imshow(front, extent=(fx0, fx1, fy0, fy1))
    ax2 = fig.add_axes([0.72, 0.06, 0.24, 0.86], sharey=ax)
    ax2.imshow(side, extent=(-T / 2 - pad, T / 2 + pad, fy0, fy1))   # side view: model z across

    dim(ax, (-R, -R), (R, -R), -4.5, f"{2 * R:.1f}")
    dim(ax, (R, -R), (R, top), -5.0, f"{top + R:.1f}")
    # hole: leader to the loop
    ax.annotate(f"Ø{tk.HOLE_D:.1f} hole\nfits an 8 mm split ring", (hr * 0.7, cy + hr * 0.7), (9, top + 1.5),
                fontsize=9, color=DIM, ha="left", va="center",
                arrowprops=dict(arrowstyle="-|>", color=DIM, lw=0.7, mutation_scale=7))
    dim(ax2, (-T / 2, -R), (T / 2, -R), -4.5, f"{T:.2f}")
    ax2.text(0, top + 1.0, "side", ha="center", fontsize=9, color=DIM)

    for a in (ax, ax2):
        a.set_aspect("equal")
        a.axis("off")
    ax.set_xlim(fx0 - 9, fx1 + 9); ax.set_ylim(fy0 - 9, fy1 + 6)
    ax2.set_xlim(-T / 2 - 8, T / 2 + 8)
    fig.suptitle(f"IAD PenFed tunnel keychain, {2 * R:g} mm  (mm, both faces alike)", fontsize=11, y=0.97)
    fig.savefig(args.out, dpi=200)
    print("wrote", args.out)


if __name__ == "__main__":
    main()
