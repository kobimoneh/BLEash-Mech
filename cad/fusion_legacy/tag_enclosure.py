"""BLEash Tag enclosure - parametric Fusion model (v3, watertight, snap-fit).

Run inside Fusion through the ClaudeRunner add-in (copy into Mech/fusion/queue),
which provides `app`, `ui`, `adsk` and `LOG`. The shared geometry (O-ring face seal,
snap tabs, PCB clamp, light pipe, checks, exports) is in encl_lib.py next to this file.
All dimensions are Fusion user parameters (mm).

Coordinates: board centre (0,0), PCB bottom face Z=0, component side +Z,
CR2450 holder on -Z. Antenna AE1 on +X, keyring lug and pry notch on -X.
Print orientation (no supports): Top_Shell roof down, Bottom_Shell floor down.
"""
import importlib
import math
import sys

CAD = r'C:\Users\User\Documents\Claude\BLEash\Mech\cad\fusion_legacy'
if CAD not in sys.path:
    sys.path.insert(0, CAD)
import encl_lib  # noqa: E402
importlib.reload(encl_lib)
encl_lib.app = app

PARAMS = [
    # ---- board (from Tag_PCB.step, 2026-12-13) ----
    ('pcb_d', '40 mm', 'Tag PCB diameter'),
    ('pcb_t', '1.0 mm', 'PCB thickness'),
    ('hole_x', '11.5 mm', 'PCB hole X offset (H1-H4)'),
    ('hole_y', '11.5 mm', 'PCB hole Y offset'),
    ('cell_y', '0 mm', 'cell / BT1 centre Y'),
    ('led_x', '-0.76 mm', 'D2 LED X'),
    ('led_y', '10.92 mm', 'D2 LED Y'),
    ('led_h', '2.12 mm', 'D2 LED height above PCB (tallest top part)'),
    # ---- shell ----
    ('top_clear', '2.75 mm', 'PCB top to roof underside (LED 2.12 + light pipe gap 0.3 + flange 0.6 - recess 0.3)'),
    ('roof', '1.2 mm', 'top roof thickness'),
    ('oring_id', '42 mm', 'O-ring inner diameter (42 x 1.0)'),
    # ---- keyring lug (Bottom_Shell bed face, -X) ----
    ('lug_len', '6 mm', 'keyring lug length beyond outer wall'),
    ('lug_w', '8 mm', 'keyring lug width'),
    ('lug_t', '3 mm', 'keyring lug thickness'),
    ('lug_hole', '4 mm', 'keyring hole diameter'),
    # ---- derived ----
    ('r_in', 'pcb_d/2 + gap', 'Top_Shell inner radius'),
    ('lug_cx', 'r_in + wall + lug_len - lug_w/2', 'keyring hole centre distance (-X)'),
]


def tabs(b):
    r = b.ev('r_in + skirt_w/2')
    return [(r * math.cos(a), r * math.sin(a), a) for a in [math.radians(22.5 + 45 * k) for k in range(8)]]


def notch(b):
    return (-b.ev('r_in + wall'), 0.0, math.pi)


def lug(b, c):
    sk = b.sketch(c, 'bot_lug')
    cx, w, x0 = b.ev('lug_cx'), b.ev('lug_w'), b.ev('r_in + wall/2')
    sk.sketchCurves.sketchLines.addTwoPointRectangle(encl_lib.P3(-x0, -w / 2), encl_lib.P3(-cx, w / 2))
    b.circle(sk, '-lug_cx', '0', 'lug_w', 'lug end')
    return sk


encl_lib.build(dict(
    doc_name='BLEash_Tag_Enclosure',
    out_dir=r'C:\Users\User\Documents\Claude\BLEash\Mech\cad\tag',
    pcb_step=r'C:\Users\User\Documents\Claude\BLEash\Mech\cad\pcb\Tag_PCB.step',
    params=PARAMS,
    shape='round',
    tabs=tabs,
    notch=notch,
    lug=lug,
    lug_hole_xy=('-lug_cx', '0'),
    oring=('42 x 1.0 mm (ID x CS)', 42.0),
    prefix='tag_enclosure',
))
