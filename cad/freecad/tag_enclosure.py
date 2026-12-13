"""BLEash Tag enclosure - FreeCAD build script (watertight, snap-fit).

Headless:  "C:\Program Files\FreeCAD 1.1\bin\freecadcmd.exe" cad\freecad\tag_enclosure.py
GUI:       Macro > Execute macro... > this file (with Tag_Enclosure.FCStd open or closed).
Parameters: spreadsheet "Params" in cad/freecad/Tag_Enclosure.FCStd (kept between runs).

Coordinates: board centre (0,0), PCB bottom face Z=0, component side +Z,
CR2450 holder on -Z. Antenna AE1 on +X, keyring lug and pry notch on -X.
Print orientation (no supports): Top_Shell roof down, Bottom_Shell floor down.
"""
import importlib
import math
import sys

HERE = r'C:\Users\User\Documents\Claude\BLEash\Mech\cad\freecad'
MECH = r'C:\Users\User\Documents\Claude\BLEash\Mech'
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import encl_lib as L  # noqa: E402
importlib.reload(L)

PARAMS = [
    ('pcb_d', '40', 'Tag PCB diameter'),
    ('pcb_t', '1.0', 'PCB thickness'),
    ('hole_x', '11.5', 'PCB hole X offset (H1-H4)'),
    ('hole_y', '11.5', 'PCB hole Y offset'),
    ('cell_y', '0', 'cell / BT1 centre Y'),
    ('led_x', '-0.76', 'D2 LED X'),
    ('led_y', '10.92', 'D2 LED Y'),
    ('led_h', '2.12', 'D2 LED height above PCB (tallest top part)'),
    ('top_clear', '2.75', 'PCB top to roof underside (LED 2.12 + light pipe gap/flange)'),
    ('roof', '1.2', 'roof thickness'),
    ('oring_id', '42', 'O-ring inner diameter (42 x 1.0)'),
    ('lug_len', '6', 'keyring lug length beyond outer wall'),
    ('lug_w', '8', 'keyring lug width'),
    ('lug_t', '3', 'keyring lug thickness'),
    ('lug_hole', '4', 'keyring hole diameter'),
    ('r_in', '=pcb_d / 2 + gap', 'Top_Shell inner radius'),
    ('lug_cx', '=r_in + wall + lug_len - lug_w / 2', 'keyring hole centre distance (-X)'),
]


def tabs(p):
    r = p.r_in + p.skirt_w / 2
    return [(r * math.cos(a), r * math.sin(a), a) for a in [math.radians(22.5 + 45 * k) for k in range(8)]]


def notch(p):
    return (-(p.r_in + p.wall), 0.0, math.pi)


def lug(p):
    x0 = p.r_in + p.wall / 2
    return L.box(-x0, -p.lug_w / 2, -p.lug_cx, p.lug_w / 2, p.z_bot, p.z_bot + p.lug_t).fuse(
        L.cyl(-p.lug_cx, 0, p.lug_w, p.z_bot, p.z_bot + p.lug_t))


def lug_hole(p):
    return L.cyl(-p.lug_cx, 0, p.lug_hole, p.z_bot - 0.01, p.z_bot + p.lug_t + 0.01)


L.build(dict(
    doc_name='Tag_Enclosure',
    fcstd=HERE + r'\Tag_Enclosure.FCStd',
    out_dir=MECH + r'\cad\tag',
    pcb_step=MECH + r'\cad\pcb\Tag_PCB.step',
    params=PARAMS,
    shape='round',
    tabs=tabs,
    notch=notch,
    lug=lug,
    lug_hole=lug_hole,
    oring=('42 x 1.0 mm (ID x CS)', 42.0),
    prefix='tag_enclosure',
))
