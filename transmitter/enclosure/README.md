# Compact transmitter housing (friction fit)

Two versions from the same generator, for the 17.78 × 60 mm CC1101 or LoRa
carrier stacked over a 102050 1000 mAh LiPo, with a small vented sensor
pocket. No screws, latches or magnets: a cap lid presses over a rabbet on
the base rim and is held by friction on six crush ribs.

| | Outer (mm) | Volume | Cell swell | Foam | Floor / lid | Gap over Pro Mini |
|---|---|---|---|---|---|---|
| [**v1**](exports/v1/) roomier | 24.8 × 69.6 × 26.6 | 46 cm³ | 0.5 | 1.0 | 1.2 / 1.2 | 0.5 |
| [**v2**](exports/v2/) tight | 24.8 × 69.6 × 25.2 | 44 cm³ | 0.2 | 0.5 | 1.0 / 1.0 | 0.3 |

Start with v2; fall back to v1 if your cell, foam or Pro Mini parts are
thicker than assumed. Everything else (walls, fit, sensor pocket, antenna)
is identical.

![v2 preview](exports/v2/preview.png)

## Print

| File (in `exports/v1/` or `exports/v2/`) | Notes |
|---|---|
| [base.stl](exports/v2/base.stl) | floor down |
| [lid.stl](exports/v2/lid.stl) | top face down |
| [fit_coupon_base.stl](exports/v2/fit_coupon_base.stl) + [fit_coupon_lid.stl](exports/v2/fit_coupon_lid.stl) | print first: the top 5 mm of the base and a lid ring, to tune the fit |

PETG or PLA, 0.2 mm layers, 0.4 mm nozzle, walls 1.6 mm (4 perimeters). No
supports. STEP files: [base](exports/v2/base.step), [lid](exports/v2/lid.step),
[assembly with content envelopes](exports/v2/assembly.step).

**Fit:** skirt-to-rabbet clearance `FIT_CLEAR` = 0.10 mm, ribs protrude
`RIB_PROTRUDE` = 0.25 mm, so 0.15 mm interference. Press the coupon together:
too loose → raise `RIB_PROTRUDE`; too tight → lower it. Regenerate.

## Layout (bottom to top, v2)

| Z (mm) | Item | Assumed size |
|---|---|---|
| 0–1.0 | floor | |
| 1.0–11.2 | 102050 cell, flat, FTDI end | 10 (+0.2 swell) × 20 × 52 max incl. PCM |
| 11.2–11.7 | foam pad under the CC1101 module | 0.5 |
| 11.7–17.0 | CC1101 / RFM95W on carrier underside | 5.3 (vendor worst case) |
| 17.0–18.6 | carrier | 1.6 |
| 18.6–23.9 | Pro Mini on headers | 5.3 (2.5 spacer + 0.8 PCB + 2 parts) |
| 24.2–25.2 | lid (0.3 above Pro Mini) | |

These are the parameters at the top of `generate.py`; per-version values live in `VERSIONS`. **Measure your module
height and cell length** and update `MOD_H`, `CELL_T`, `CELL_L`, `TOP_H`;
the box shrinks with them (e.g. a 3.5 mm module saves 1.8 mm height).

- 3.5 mm free strip on the right of the carrier carries the JST plug, the
  battery lead and the sensor wires. Coil spare battery lead beyond the cell
  under the module (Y≈60–68).
- The lid's two hold-down pads press the carrier's antenna end; the foam pad
  takes up tolerance. Nothing rests on the clipped Pro Mini pin tails.
- Clip all Pro Mini header pins flush. There is no room for a permanent
  FTDI header: program with the lid off using a pressed-in header or pogo
  adapter, battery unplugged.

## Sensor pocket

4.5 mm deep pocket at the Y=0 end, behind a 1 mm partition. Stand a
breakout up to ~20 × 20 mm upright with the sensing element facing the five
end-wall slots; two lid slots vent the top. Wires go through the slot at the
top right of the partition and along the right-hand strip to J1. Sleep
current is ~5 µA, so self-heating is negligible; avoid reading right after a
transmission. Indoor use only, not sealed.

## Antenna

U-notch in the antenna end wall, from carrier height to the rim. Lay the
86 mm wire in it before fitting the lid; the electronics lift out without
unthreading it.

## Opening

Put a fingernail in the notch under the lid edge at the sensor end and lift.

## Regenerate

```sh
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python cadquery==2.8.0 trimesh==5.2.0
for v in v1 v2; do
  ENCLOSURE_VERSION=$v .venv/bin/python generate.py
  ENCLOSURE_VERSION=$v .venv/bin/python validate.py
done
```

`validate.py` checks single valid solids, watertight meshes on the bed, zero
collisions between base, lid and every content envelope, and that the crush
ribs engage the lid ([validation.json](exports/v2/validation.json)). Envelopes
are assumptions, not measurements; check real parts before trusting the fit.
