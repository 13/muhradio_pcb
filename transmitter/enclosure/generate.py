"""Compact friction-fit transmitter housing. Python 3.12 + cadquery 2.8.

No screws, latches or magnets: a cap-style lid presses over a rabbet on the
base rim and is held by friction on small crush ribs.

Coordinates (assembled): X across, Y along (sensor end at Y=0, antenna end
at Y=L), Z up from the base underside. All mm.
"""
import os
from pathlib import Path
import cadquery as cq

# Select with ENCLOSURE_VERSION=v1|v2 (default v2). Only these values differ.
VERSIONS = {
    'v1': dict(CELL_T=10.5, FOAM=1.0, FLOOR=1.2, LID_T=1.2, TOP_CLEAR=0.5),  # roomier
    'v2': dict(CELL_T=10.2, FOAM=0.5, FLOOR=1.0, LID_T=1.0, TOP_CLEAR=0.3),  # tight
}
VERSION = os.environ.get('ENCLOSURE_VERSION', 'v2')
V = VERSIONS[VERSION]
OUT = Path(__file__).parent / 'exports' / VERSION

# --- Contents (measured / vendor worst case; change these first) ---------
CELL_T, CELL_W, CELL_L = V['CELL_T'], 20.0, 52.0   # 102050: 10 nominal + swell, 52 max incl. PCM
FOAM = V['FOAM']                                   # pad between cell and CC1101 module
MOD_H = 5.3                                  # CC1101 module below carrier (vendor max)
PCB_W, PCB_L, PCB_T = 17.78, 60.0, 1.6       # carrier
TOP_H = 5.3                                  # Pro Mini on headers + parts above carrier
MOD_Y0, MOD_Y1 = 39.0, 58.3                  # module span along carrier
ANT_X = PCB_W / 2 + 1.0                      # antenna hole across carrier
SENSOR_POCKET = 4.5                          # standing sensor breakout, up to ~20 x 20

# --- Shell ---------------------------------------------------------------
WALL, FLOOR, LID_T = 1.6, V['FLOOR'], V['LID_T']
R_OUT, R_IN = 3.0, 1.0
SIDE_GAP = 3.5          # right of carrier: JST plug, battery and sensor wires
PARTITION = 1.0
TOP_CLEAR = V['TOP_CLEAR']

# --- Friction fit --------------------------------------------------------
RABBET_H = 3.0          # lid skirt overlap
RABBET_T = 0.8          # remaining inner wall thickness at the rim
FIT_CLEAR = 0.10        # nominal gap skirt <-> rabbet (CAD is collision free)
RIB_PROTRUDE = 0.25     # crush ribs -> 0.15 mm interference at nominal
RIB_R = 0.35

# --- Derived layout ------------------------------------------------------
IW = 0.3 + PCB_W + SIDE_GAP                  # 21.58 interior width
W = IW + 2 * WALL
PCB_X = WALL + 0.3
POCKET_Y0 = WALL
PART_Y0 = POCKET_Y0 + SENSOR_POCKET
PCB_Y = PART_Y0 + PARTITION + 0.4
L = PCB_Y + PCB_L + 0.5 + WALL
CELL_X, CELL_Y, CELL_Z = WALL + 0.3, PCB_Y, FLOOR
MOD_Z = CELL_Z + CELL_T + FOAM
PCB_Z = MOD_Z + MOD_H
TOP_Z = PCB_Z + PCB_T + TOP_H
RIM = TOP_Z + TOP_CLEAR                     # base rim = lid inner face
H = RIM + LID_T
RAB_Z = RIM - RABBET_H


def box(x, y, z, dx, dy, dz):
    return cq.Workplane('XY').box(dx, dy, dz, centered=False).translate((x, y, z))


def rounded(x, y, z, dx, dy, dz, r):
    return box(x, y, z, dx, dy, dz).edges('|Z').fillet(r)


def vcyl(x, y, z, r, h):
    return cq.Workplane('XY').center(x, y).circle(r).extrude(h).translate((0, 0, z))


def rib_positions():
    """(x, y) centres on the rabbet outer face."""
    o = WALL - RABBET_T          # rabbet outer face inset from outside
    c = o - RIB_R + RIB_PROTRUDE
    pts = []
    for y in (L * 0.3, L * 0.7):
        pts += [(c, y), (W - c, y)]
    pts += [(W / 2, c), (W / 2, L - c)]
    return pts


def base(ribs=True):
    p = rounded(0, 0, 0, W, L, RIM, R_OUT)
    p = p.cut(rounded(WALL, WALL, FLOOR, IW, L - 2 * WALL, RIM, R_IN))
    # Rabbet: outer band of the rim stepped in for the lid skirt.
    o = WALL - RABBET_T
    band = box(-1, -1, RAB_Z, W + 2, L + 2, RABBET_H + 1).cut(
        rounded(o, o, RAB_Z - 1, W - 2 * o, L - 2 * o, RABBET_H + 3, R_OUT - o))
    p = p.cut(band)
    if ribs:
        for x, y in rib_positions():
            rib = vcyl(x, y, RAB_Z + 0.4, RIB_R, RABBET_H - 0.4)
            p = p.union(rib.intersect(box(0, 0, 0, W, L, H)))
    # Partition between sensor pocket and electronics; wire slot top right.
    p = p.union(box(WALL, PART_Y0, FLOOR, IW, PARTITION, RIM - FLOOR))
    p = p.cut(box(PCB_X + PCB_W + 0.2, PART_Y0 - 0.1, PCB_Z - 4, SIDE_GAP - 0.4,
                  PARTITION + 0.2, RIM))
    # Sensor vents in the end wall.
    n, sw = 5, 1.2
    pitch = (IW - 4) / (n - 1)
    for i in range(n):
        x = WALL + 2 + i * pitch - sw / 2
        p = p.cut(box(x, -0.1, FLOOR + 3, sw, WALL + 0.2, RAB_Z - FLOOR - 5))
    # Antenna: open U-notch from the rim down to carrier top.
    p = p.cut(box(PCB_X + ANT_X - 0.75, L - WALL - 0.1, PCB_Z + PCB_T + 0.2,
                  1.5, WALL + 0.2, RIM))
    # Thumbnail notch under the lid skirt for prying it off.
    p = p.cut(box(W / 2 - 4, -0.1, RAB_Z - 1.0, 8, 0.7, 1.01))
    return p


def lid(pads=True):
    """Assembled position. Plate on the rim, skirt hangs down outside."""
    o = WALL - RABBET_T - FIT_CLEAR
    p = rounded(0, 0, RIM, W, L, LID_T, R_OUT)
    skirt = rounded(0, 0, RAB_Z, W, L, RABBET_H, R_OUT).cut(
        rounded(o, o, RAB_Z - 1, W - 2 * o, L - 2 * o, RABBET_H + 2, R_OUT - o))
    p = p.union(skirt)
    # Vents over the sensor pocket.
    for y in (POCKET_Y0 + 0.8, POCKET_Y0 + 2.7):
        p = p.cut(box(WALL + 2.5, y, RIM - 0.1, IW - 5, 1.0, LID_T + 0.2))
    # Hold-down pads on the carrier's antenna end, either side of the antenna.
    y = PCB_Y + PCB_L - 2.5
    for x in () if not pads else (PCB_X + 1.0, PCB_X + PCB_W - 4.0):
        p = p.union(box(x, y, PCB_Z + PCB_T + 0.3, 3.0, 2.0, RIM - PCB_Z - PCB_T - 0.3 + 0.01))
    return p


def for_print(part):
    """Lid: plate face down on the bed."""
    return part.rotate((0, 0, 0), (1, 0, 0), 180).translate((0, L, H))


def coupon_base():
    return base().intersect(box(-1, -1, RAB_Z - 2, W + 2, L + 2, RABBET_H + 2)) \
        .cut(box(WALL, PART_Y0 - 0.5, 0, IW, L, H)).translate((0, 0, -(RAB_Z - 2)))


def coupon_lid():
    """Lid skirt plus a 3 mm plate rim; prints in minutes."""
    return lid(pads=False).cut(rounded(WALL + 1.5, WALL + 1.5, RAB_Z - 1, W - 2 * WALL - 3,
                             L - 2 * WALL - 3, H + 2, 1))


def contents():
    """Nominal envelopes of everything inside, for validation and preview."""
    return {
        'cell': box(CELL_X, CELL_Y, CELL_Z, CELL_W, CELL_L, CELL_T),
        'foam': box(CELL_X, PCB_Y + MOD_Y0, CELL_Z + CELL_T, PCB_W, MOD_Y1 - MOD_Y0, FOAM),
        'cc1101': box(PCB_X + 0.39, PCB_Y + MOD_Y0, MOD_Z, 17.0, MOD_Y1 - MOD_Y0, MOD_H),
        'carrier': box(PCB_X, PCB_Y, PCB_Z, PCB_W, PCB_L, PCB_T),
        'pro_mini': box(PCB_X, PCB_Y, PCB_Z + PCB_T, PCB_W, 33.02, TOP_H),
        'jst_plug': box(PCB_X + 9.6, PCB_Y + 48.5 - 4.6, PCB_Z + PCB_T, 11.4, 9.2, 4.8),
        'sensor': box(WALL + 0.8, POCKET_Y0 + 0.1, FLOOR + 1.5, 20.0, 4.1, 20.0),
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    b, l = base(), lid()
    exports = {'base': b, 'lid': for_print(l),
               'fit_coupon_base': coupon_base(), 'fit_coupon_lid': for_print(coupon_lid())}
    for name, p in exports.items():
        assert p.val().isValid(), name
        assert len(p.solids().vals()) == 1, name
        cq.exporters.export(p, str(OUT / f'{name}.stl'), tolerance=0.03, angularTolerance=0.1)
        bb = p.val().BoundingBox()
        print(f'{name}: {bb.xlen:.2f} x {bb.ylen:.2f} x {bb.zlen:.2f}')
    for name, p in (('base', b), ('lid', for_print(l))):
        cq.exporters.export(p, str(OUT / f'{name}.step'))
    asm = cq.Assembly(name='muhradio_compact')
    asm.add(b, name='base', color=cq.Color(0.8, 0.8, 0.8))
    asm.add(l, name='lid', color=cq.Color(0.5, 0.6, 0.8))
    for name, c in contents().items():
        asm.add(c, name=name, color=cq.Color(0.9, 0.5, 0.2))
    asm.save(str(OUT / 'assembly.step'))
    stuff = contents()
    preview = b.union(l.translate((0, 0, 14)))
    inside = stuff['cell']
    for c in list(stuff.values())[1:]:
        inside = inside.union(c)
    preview = preview.union(inside.translate((W + 30, 0, 0)))
    cq.exporters.export(preview, str(OUT / 'preview.svg'), opt={
        'width': 1000, 'height': 640, 'projectionDir': (1.2, -1, 0.9),
        'showHidden': False, 'strokeWidth': 0.4, 'showAxes': False})
    print(f'{VERSION}: outer {W:.2f} x {L:.2f} x {H:.2f} mm, volume {W * L * H / 1000:.1f} cm3')


if __name__ == '__main__':
    main()
