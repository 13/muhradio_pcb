"""Check solids, meshes, part/contents collisions and the friction fit."""
import itertools
import json
import generate as g
import trimesh

report = {'outer_mm': [round(g.W, 2), round(g.L, 2), round(g.H, 2)],
          'intersections_mm3': {}, 'mesh_checks': {}, 'fit': {}}


def vol(a, b):
    s = a.intersect(b).solids().vals()
    return round(sum(x.Volume() for x in s), 6)


# Without ribs the nominal CAD must be collision free; ribs are the press fit.
solids = {'base': g.base(ribs=False), 'lid': g.lid(), **g.contents()}
for (a, p), (b, q) in itertools.combinations(solids.items(), 2):
    if {a, b} <= set(g.contents()):
        continue            # contents envelopes touch each other by design
    v = vol(p, q)
    report['intersections_mm3'][f'{a}/{b}'] = v
    assert v < 1e-4, (a, b, v)

rib_overlap = vol(g.base(), g.lid())
report['fit']['crush_rib_interference_mm'] = round(g.RIB_PROTRUDE - g.FIT_CLEAR, 3)
report['fit']['crush_rib_overlap_mm3'] = rib_overlap
assert rib_overlap > 0, 'ribs do not engage the skirt'

for f in sorted(g.OUT.glob('*.stl')):
    m = trimesh.load_mesh(f)
    ok = bool(m.is_watertight and m.volume > 0)
    report['mesh_checks'][f.name] = {'watertight_positive_volume': ok,
                                     'size_mm': [round(x, 2) for x in m.extents]}
    assert ok, f.name
    assert abs(m.bounds[0][2]) < 1e-3, f'{f.name} not on bed'

(g.OUT / 'validation.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
