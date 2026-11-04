"""3D models (STL + STEP) of the assembled CC1101 and LoRa carriers.

The KiCad footprints have no 3D models, so the exact board body (outline and
holes) comes from `kicad-cli pcb export step --board-only` and every part is a
plain box at its footprint position with a nominal/worst-case height. Use the
models for enclosure fit checks, not as photoreal renders.

Run from transmitter/ with the enclosure venv (cadquery 2.8):
    enclosure/.venv/bin/python pcb_models.py

Output frame: KiCad top view, X right, Y = 60 - y_kicad (FTDI end at Y=60),
Z up, carrier underside at Z=0. mm.
"""
import subprocess
import tempfile
from pathlib import Path
import cadquery as cq

HERE = Path(__file__).parent
BOARD_L = 60.0

# Heights (mm). Change after measuring real parts.
HEADER_SPACER = 2.5      # plastic of the Pro Mini male headers
PROMINI_PCB = 0.8
PROMINI_PARTS = 2.0      # tallest part on the Pro Mini (reset button / caps)
PIN_TAIL = 1.0           # clipped header pins below the carrier
JST_H = 4.8              # JST PH S2B-PH-SM4-TB receptacle
PLUG_OUT = 3.0           # PHR-2 plug sticking out past the receptacle (+X)

BOARDS = {
    'cc1101': dict(pcb='cc1101/promini_cc1101.kicad_pcb',
                   module=dict(cx=17.78 / 2, cy=39.0 + 9.65, w=17.0, l=19.3,
                               pcb=1.0, h=5.3),      # vendor 19.3 x 17 x 5.3
                   c1=(3.5, 41.0)),
    'lora': dict(pcb='lora/promini_rfm95w.kicad_pcb',
                 module=dict(cx=17.78 / 2 - 0.4, cy=39.0 + 8.0, w=16.0, l=16.0,
                             pcb=0.8, h=2.2),        # RFM95W, height assumed
                 c1=(4.3, 41.0)),
}


def box(x0, y0, z0, x1, y1, z1):
    """Box from KiCad-coordinate corners (y downwards) and Z range."""
    xa, xb = sorted((x0, x1))
    ya, yb = sorted((BOARD_L - y0, BOARD_L - y1))
    za, zb = sorted((z0, z1))
    return (cq.Workplane('XY').box(xb - xa, yb - ya, zb - za, centered=False)
            .translate((xa, ya, za)))


def cbox(cx, cy, dx, dy, z0, z1):
    return box(cx - dx / 2, cy - dy / 2, z0, cx + dx / 2, cy + dy / 2, z1)


def board_body(pcb):
    with tempfile.TemporaryDirectory() as d:
        step = Path(d) / 'board.step'
        subprocess.run(['kicad-cli', 'pcb', 'export', 'step', '--board-only', '-f',
                        '-o', str(step), str(HERE / pcb)], check=True,
                       capture_output=True)
        body = cq.importers.importStep(str(step))
    return body.translate((0, BOARD_L, 0))


def parts(cfg, top):
    p = {}
    # Pro Mini on two 12-pin male headers, pins clipped flush.
    hz0, hz1 = top, top + HEADER_SPACER
    pz1 = hz1 + PROMINI_PCB
    for x in (1.27, 16.51):
        p[f'header_{x}'] = cbox(x, 3.81 + 5.5 * 2.54, 2.54, 12 * 2.54, hz0, hz1)
        p[f'pins_{x}'] = cbox(x, 3.81 + 5.5 * 2.54, 0.64, 11 * 2.54 + 0.64, -PIN_TAIL, pz1 + 0.3)
    p['promini_pcb'] = box(0, 0, hz1, 17.78, 33.02, pz1)
    p['promini_parts'] = box(2.5, 3.0, pz1, 15.3, 30.0, pz1 + PROMINI_PARTS)
    # Radio module on the underside.
    m = cfg['module']
    p['module_pcb'] = cbox(m['cx'], m['cy'], m['w'], m['l'], -m['pcb'], 0)
    p['module_parts'] = cbox(m['cx'], m['cy'], m['w'] - 2, m['l'] - 2, -m['h'], -m['pcb'])
    # Battery connector J2 (body per KiCad fab outline) and mated plug.
    p['jst'] = box(12.8 - 3.2, 48.5 - 3.95, top, 12.8 + 4.4, 48.5 + 3.95, top + JST_H)
    p['jst_plug'] = box(12.8 + 4.4, 48.5 - 2.9, top + 0.3, 12.8 + 4.4 + PLUG_OUT,
                        48.5 + 2.9, top + JST_H - 0.3)
    # Small SMD parts on top.
    p['q1'] = cbox(5.95, 44.5, 2.9, 2.4, top, top + 1.1)
    p['c1'] = cbox(*cfg['c1'], 2.0, 1.25, top, top + 1.25)
    p['c2'] = cbox(6.0, 28.0, 2.0, 1.25, top, top + 1.25)
    p['r1'] = cbox(5.6, 30.3, 2.0, 1.25, top, top + 0.6)
    p['r2'] = cbox(3.6, 25.0, 1.25, 2.0, top, top + 0.6)
    return p


def main():
    for name, cfg in BOARDS.items():
        out = HERE / cfg['pcb'].split('/')[0] / 'fab' / '3d'
        out.mkdir(parents=True, exist_ok=True)
        stem = Path(cfg['pcb']).stem
        body = board_body(cfg['pcb'])
        top = body.val().BoundingBox().zmax
        cq.exporters.export(body, str(out / f'{stem}_board.stl'), tolerance=0.02)
        asm = cq.Assembly(name=stem)
        asm.add(body, name='carrier', color=cq.Color(0.1, 0.45, 0.2))
        full = body
        for pname, solid in parts(cfg, top).items():
            asm.add(solid, name=pname, color=cq.Color(0.2, 0.2, 0.25))
            full = full.union(solid)
        assert full.val().isValid(), name
        cq.exporters.export(full, str(out / f'{stem}_assembled.stl'), tolerance=0.02)
        asm.save(str(out / f'{stem}_assembled.step'))
        bb = full.val().BoundingBox()
        print(f'{stem}: {bb.xlen:.2f} x {bb.ylen:.2f} x {bb.zlen:.2f} mm '
              f'(Z {bb.zmin:.2f}..{bb.zmax:.2f}) -> {out}')


if __name__ == '__main__':
    main()
