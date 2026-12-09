# vZDC Live 2026 keychain

A personalized, four-color 3D-printed souvenir keychain for **vZDC Live 2026** (Virtual Washington
ARTCC, October 17, 2026, Vinton, VA). Shaped like the Capitol dome, printed on a Bambu Lab P2S with
a 0.2 mm nozzle.

One Python script turns a table of attendees into print-ready files: a Bambu Studio project (`.3mf`)
with the four colors already assigned to filament slots, plus one STL per color.

![Front and back of the keychain](docs/render_front_hero_orb.png)

## What it looks like

| | |
|---|---|
| ![Front, straight on](docs/render_front_flat_orb.png) | ![Back with rating, CID and name](docs/render_back_hero_orb.png) |
| **Front** — the same on every keychain | **Back** — rating, CID and one free text line |

The front carries the dome, the event name and the date. The back carries a rating badge, a CID,
"Virtual Washington ARTCC", and one free text field on the ribbon, so each attendee gets their own
(for example `Carson B. (CB)`).

## Three tops, for the split ring you have

A split ring has to loop from the hole around the material above it, so **the material above the
hole plus the 4 mm thickness must fit through the ring's inner opening**. That decides which top you
can use:

| Version | Height | Material above hole | Smallest ring | Notes |
|---|---|---|---|---|
| `orb` | 57.6 mm | 2.3 mm | **8 mm** | Shortest. The finial itself is the ring boss, so there is nothing thin to snap off. |
| `spire` | 65.4 mm | 2.3 mm | **8 mm** | Keeps the full statue and spire, with the ring boss added above them. |
| `dome` | 57.4 mm | 13.3 mm | **20 mm** (25 mm is comfortable) | The original look: hole through the upper dome, no boss. |

![orb](docs/render_front_hero_orb.png) ![spire](docs/render_front_hero_spire.png) ![dome](docs/render_front_hero_dome.png)

The hole is Ø3.4 mm, which takes a doubled 1.2 mm split-ring wire, with at least 2.2 mm of material
all around it.

## Printing

- **Size**: 49.2 mm wide, 4.16 mm thick (30 layers), height per the table above.
- **Colors**: black (body), white (windows, hole ring, text), gray (lines, shading), red (ribbon and
  badge). The ribbon is red through its full thickness; the rest of the core is black.
- **Inlays**: 3 layers of flush color on each face, 0.38 mm on the back and 0.42 mm on the front, so
  both faces stay flat and the top can be ironed.
- **Orientation**: BACK face down on the plate, front face up and ironed. Layer 1 is nothing but
  small colour islands, and the back has about half as many as the front (41 vs 78), so it is the
  safer face to start on. The back is mirrored in the model so it reads correctly once flipped.
- **Layer 1 is all small colour islands**, so it gets special treatment:
  - any island narrower than 0.3 mm is merged into the colour around it (hair-thin slivers lift,
    catch the nozzle and turn the print into spaghetti after a layer or two);
  - **elephant-foot compensation is 0**. The stock profile shaves 0.15 mm off every island, which
    takes a 0.63 mm letter stroke down to 0.33 mm, thinner than one bead, and the text prints
    malformed. With it off, islands ending under 0.5 mm go from 73% to 9%;
  - one wall on layer 1, an 8 mm brim, and 25 mm/s;
  - **cooling off while the part takes hold**: the part fan is off for 4 layers and the side fan for
    6, then capped at 40%. PLA shrinks as it cools, and on a P2S the side fan blows from the left,
    so the leftmost part on the plate lifts first - for us the ribbon, which is the widest region;
  - **filament order is fixed to black, red, gray, white on every layer**, so the background is down
    before the small text goes in and each text bead is laid against walls that already exist
    (`first_layer_print_sequence` / `other_layers_print_sequence`, the latter with `_nums = 1`);
  - **always lift on travel** (`z_hop_types = Normal Lift`, 0.6 mm) so the nozzle cannot clip an edge
    that has lifted.
- **No sharp tips on the plate**: the ribbon's swallowtail ends are chamfered. A point there has only
  18% of the surrounding 1 mm filled, so it curls up and the nozzle eventually catches it, which is
  what took out a plate halfway through.
- **Slicing**: 0.10 mm first layer then 0.14 mm, 3 walls, ironing on the top (front) surface, purge
  tower on, purge into infill where it fits. The included `.3mf` already sets these. 0.14 mm is the
  most a 0.2 mm nozzle should do and it keeps the colour boundaries to 3 layers a side; printing the
  whole part at 0.10 mm costs 1.6 h and 5 g more purge per plate for no gain, because each face then
  needs 4 colour layers instead of 3.
- **Waste**: a plate needs 42 filament changes whether it holds one keychain or eleven, so always
  print in batches. Measured on a plate of 11: 60.5 g total, 46 g in the parts and 14 g purged, i.e.
  about 1.4 g of purge per keychain instead of about 22 g when printed one at a time. 12.3 h per plate.

Load the `.3mf` straight into Bambu Studio. If you prefer the STLs, select all four at once and
answer **yes** when asked to load them as a single object with multiple parts, then assign a filament
per part.

## Usage

```bash
pip install shapely manifold3d numpy fonttools matplotlib
python keychain.py                                   # every row in attendees.csv, all three tops
python plates.py --csv attendees.csv --top orb       # arrange them onto print plates
python keychain.py --top orb --preview               # one top, plus a PNG of both faces
python keychain.py --text "Carson B. (CB)" --cid 1652726 --rating SUP --top orb
```

`attendees.csv` is the table. One row per keychain:

```csv
text,cid,rating
Carson B. (CB),1652726,SUP
```

- `text` — free text on the ribbon, printed as typed. It shrinks automatically to fit and errors out
  if it cannot (about 14 characters fit at full size).
- `cid`, `rating` — optional; leave either blank and it is left off that keychain.

Output lands in `out/<text>_<cid>_<top>/` as a `.3mf` plus four `.stl` files.

### Plates

`plates.py` packs the keychains onto 256 x 256 mm plates (11 per plate, rotated 90 degrees, with the
purge tower above them) and writes one `.3mf` per plate into `out/plates/`. Add a `group` column to
the CSV and each group starts its own plate, which is how a confirmed list prints before a tentative
one:

```csv
text,cid,rating,group
CARSON BERGET,,,going
ROWAN A YOUNG,,,tentative
```

For a one-off plate, skip the CSV:

```bash
python plates.py --names "KYLE TAM,JUNZHE YAN,CARSON BERGET"
python plates.py --names "KYLE TAM" --blanks 8            # plus spares with an empty ribbon
python plates.py --csv roster.csv --skip-rear-left        # leave the windiest cell empty
python plates.py --csv roster.csv --per-plate 10          # cap how many go on a plate
```

`--skip-rear-left` leaves the rear-left cell unused. It sits in the strongest airflow from the side
fan and is where a part lifts if one is going to, so it is worth giving up a slot on a long plate.

### Drawings and renders

```bash
python drawing.py --top orb --text "Carson B. (CB)" --cid 1652726 --rating SUP
pip install pyvista
python render.py out/carson_b_cb_1652726_orb --all
```

`drawing.py` writes an A3 engineering drawing at 2:1 ([PDF](docs/keychain_drawing_orb.pdf)) with
dimensioned views, a section through the hole, the layer stack, and a filament table. `render.py`
writes the renders in `docs/`.

## Coaster: "I survived the IAD PenFed tunnel"

![The coaster](docs/render_coaster.png)

`coaster.py` traces the artwork in `art/iad_penfed_tunnel.png` into vector outlines and builds a
round two-color coaster from it: a white disc with the blue artwork inlaid flush into the face, cut at
the outer edge of the artwork's outer ring so that ring becomes the rim ([flat view](docs/coaster_face.png)).

```bash
pip install pillow scikit-image                  # on top of the keychain's requirements
python coaster.py                                # one 95 mm coaster
python coaster.py --count 3 --preview            # a full plate of three, plus a PNG of the face
python coaster.py --diameter 100 --count 2
```

- **Size**: 95 mm by default, 4.16 mm thick (the keychain's 30 layers), 0.6 mm chamfer on the back
  edge. Up to 3 per plate; the purge tower takes the fourth quadrant.
- **Colors**: slot 1 white (body and background), slot 2 blue. The body has to be white: white PLA is
  translucent at 0.38 mm, so white over a blue core would look tinted.
- **Orientation**: decorated face down, mirrored in the model so it reads correctly once flipped. The
  face comes out as flat as the plate, and all six color changes are in the first three layers;
  everything above is plain white.
- **Settings**: the keychain's P2S 0.2 mm profile, except no brim (a 95 mm disc holds on its own and
  a brim would scar the visible rim) and no ironing (the plain side sits on the table).
- The thinnest lines in the globe are about 0.6 mm wide at 95 mm, and the tapering tips go finer;
  anything under 0.3 mm is merged into the surrounding color, as on the keychain. Below about 60 mm
  more of the globe starts to disappear that way.
- To use different artwork, replace the PNG with any dark-on-light circular badge; the outermost
  dark ring sets the cut.

Output lands in `out/coaster/`.

### As a keychain

![The tunnel keychain](docs/render_tunnel_keychain.png)

`tunnel_keychain.py` makes a smaller, double-sided version: a 50 mm disc with the artwork inlaid on
both faces and a loop on top, the same ring boss as the vZDC `orb` top (Ø3.4 mm hole, 2.3 mm of
material above it, takes an 8 mm split ring). The loop and the outer ring are blue all the way
through, so the edge reads blue; the rest of the core is white.

```bash
python tunnel_keychain.py                        # one keychain
python tunnel_keychain.py --count 12 --preview   # a full plate (12), plus a PNG of the face
python tunnel_keychain.py --diameter 55          # a little bigger, for more detail in the globe
```

- **Size**: 50.0 x 57.0 x 4.16 mm at the default diameter.
- **Printing**: the vZDC keychain's settings as they are (8 mm brim, ironed top, same layer plan),
  with white in slot 1 and blue in slot 2. One face prints against the plate, mirrored. Color changes
  happen only on the three layers of each face, so a plate costs about 12 changes, not 42.
- **Line widths**: every blue line and white gap on a face is at least 0.42 mm, two beads of a
  0.2 mm nozzle, so no color has to be laid as a single wobbly bead that the neighboring color then
  closes over. The traced artwork is adjusted only where it falls short: the sharp points of the
  globe stripes are blunted, a few thin stripe ends are widened, a few narrow gaps are opened up,
  and the two plane icons are drawn slightly bolder. About 11 mm2 of the 707 mm2 of blue changes.
- **Nozzle**: use the 0.2 mm. A 0.4 mm nozzle needs about 0.8 mm per feature (two 0.42 mm beads);
  at 50 mm the lettering is about 0.85 mm, the rings about 0.75 mm and the globe stripes 0.45 to
  0.5 mm, so most of the globe would print as single beads or not at all. It would take a disc of
  about 95 mm (the coaster) for the 0.4 mm nozzle to do this artwork justice.
- **Bigger**: `--diameter 55` or 60 needs fewer adjustments, but a plate then holds 9 (55 mm) or
  6 (60 mm) instead of 12.

![Dimensions](docs/render_tunnel_keychain_dims.png)

`render_tunnel.py` draws that dimensioned view from the STLs (needs pyvista).

Output lands in `out/tunnel_keychain/`.

## Editing a plate in Bambu Studio

Open the `.3mf` and edit it, then **Save project as**. Do not build a new project and import the
geometry into it: the print settings do not come along, everything reverts to the stock profile
(0.15 mm elephant foot, no ironing, 5 mm auto brim, fans on from layer 2, default filament order)
and the prints fail exactly as they did before those were fixed. If it happens anyway, either rerun
`plates.py`, or copy `Metadata/project_settings.config` from a known-good `.3mf` into the edited one
and keep the edited file's `wipe_tower_x` / `wipe_tower_y`.

## Working on another machine

Nothing generated needs to travel; `out/` is about 190 MB and rebuilds in two minutes.

```bash
git clone https://github.com/yanjz124/zdc-live-2026-keychain
cd zdc-live-2026-keychain
pip install shapely manifold3d numpy fonttools matplotlib     # pyvista too, for render.py
python keychain.py --csv roster.csv --top orb --preview       # per-person files
python plates.py  --csv roster.csv --top orb                  # print plates
```

The roster is the only thing the repo does not carry, because it holds real attendee names. Copy
your `*.local.csv` across by hand (USB, password manager, private message) and it stays out of git.

## Files

| Path | What it is |
|---|---|
| `keychain.py` | Geometry, text layout, STL and Bambu 3MF writers |
| `drawing.py` | The engineering drawing |
| `render.py` | The 3D renders |
| `attendees.csv` | The table of keychains to make |
| `plates.py` | Packs keychains onto print plates |
| `coaster.py` | The "I survived the IAD PenFed tunnel" coaster |
| `tunnel_keychain.py` | The same artwork as a double-sided keychain with a loop |
| `render_tunnel.py` | Its dimensioned render |
| `art/iad_penfed_tunnel.png` | The coaster artwork it traces |
| `bambu/p2s_0.2_template.json` | P2S 0.2 mm nozzle print settings the 3MF is built from |
| `fonts/` | B612 and B612 Mono (SIL Open Font License, see `fonts/OFL.txt`) |
| `docs/` | Drawings and renders |

## License

Code and model: MIT, see [LICENSE](LICENSE). The B612 fonts are under the SIL Open Font License; see
`fonts/OFL.txt`. vZDC and VATSIM names and marks belong to their owners.
