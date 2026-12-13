"""BLEash Buzzer enclosure - parametric Fusion model (v2, watertight, snap-fit).

Run inside Fusion through the ClaudeRunner add-in (copy into Mech/fusion/queue),
which provides `app`, `ui`, `adsk` and `LOG`. The shared geometry (O-ring face seal,
snap tabs, PCB clamp, light pipe, checks, exports) is in encl_lib.py next to this file.
All dimensions are Fusion user parameters (mm). The snap tab positions, the motor lead
groove and the lanyard lug are placed from parameter values when the script runs.

Coordinates: board centre (0,0), 30 x 50 mm board along Y, PCB bottom face Z=0,
component side +Z, CR2450 holder on -Z. Antenna AE1 at the -Y end (0,-23.25),
button/LED/piezo, lanyard lug and pry notch at the +Y end.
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
from encl_lib import CUT, JOIN, NEW, loops, log, rect  # noqa: E402

PARAMS = [
    # ---- board (from Buzzer_PCB.step, 2026-12-13) ----
    ('pcb_w', '30 mm', 'Buzzer PCB width (X)'),
    ('pcb_l', '50 mm', 'Buzzer PCB length (Y)'),
    ('pcb_r', '5 mm', 'PCB corner radius'),
    ('pcb_t', '1.0 mm', 'PCB thickness'),
    ('hole_x', '11.81 mm', 'PCB hole X offset (H1-H4)'),
    ('hole_y', '21.79 mm', 'PCB hole Y offset'),
    ('cell_y', '5.08 mm', 'cell / BT1 centre Y'),
    ('bz_h', '3.02 mm', 'BZ1 PKLCS1212E4001 height above PCB'),
    ('bz_y', '6.73 mm', 'BZ1 centre Y (X = 0)'),
    ('sw_h', '2.38 mm', 'SW1 PTS810 actuator top above PCB'),
    ('sw_x', '-0.12 mm', 'SW1 actuator X'),
    ('sw_y', '17.40 mm', 'SW1 actuator Y'),
    ('led_x', '7.49 mm', 'D3 LED X'),
    ('led_y', '17.27 mm', 'D3 LED Y'),
    ('led_h', '2.12 mm', 'D3 LED height above PCB'),
    ('j2_x', '10.67 mm', 'J2 motor pads X (pads at Y 5.46 and 8.00)'),
    ('j2_y', '8.00 mm', 'J2 far pad Y (end of the lead groove)'),
    # ---- vibration motor (assumed coin motor with wire leads to J2) ----
    ('motor_d', '10 mm', 'coin vibration motor diameter'),
    ('motor_t', '2.7 mm', 'coin vibration motor thickness'),
    ('motor_x', '9.2 mm', 'motor centre X'),
    ('motor_y', '-5.5 mm', 'motor centre Y (13.6 mm clear of AE1)'),
    ('motor_recess', '0.5 mm', 'motor pocket depth into the roof'),
    ('motor_clr', '0.1 mm', 'radial clearance motor to pocket/cradle'),
    ('cradle_w', '0.8 mm', 'cradle ring wall'),
    ('cradle_h', '1.5 mm', 'cradle ring height below the roof'),
    ('lead_w', '1.5 mm', 'motor lead groove width'),
    ('lead_d', '0.4 mm', 'motor lead groove depth into the roof'),
    # ---- shell ----
    ('air_gap', '0.5 mm', 'BZ1 top to roof underside'),
    ('roof', '1.8 mm', 'roof thickness (holds the button diaphragm flange and retainer)'),
    ('oring_id', '50 mm', 'O-ring inner diameter (50 x 1.0, stretched onto the rounded-rectangle groove)'),
    # ---- closed acoustic window over the piezo ----
    ('seal_d', '11 mm', 'sealing rib outer diameter around the piezo top'),
    ('seal_w', '0.8 mm', 'sealing rib width'),
    ('seal_press', '0 mm', 'sealing rib interference into the piezo top'),
    ('snd_skin', '0.6 mm', 'roof thickness over the piezo inside the sealing rib'),
    # ---- button: flexible diaphragm through the roof ----
    ('key_hole_d', '7.0 mm', 'roof hole for the diaphragm cap'),
    ('key_cb_d', '9.7 mm', 'counterbore for diaphragm flange + retainer (inside)'),
    ('key_lip', '0.6 mm', 'roof lip left around the key hole'),
    ('dia_flange_d', '9.6 mm', 'diaphragm flange diameter'),
    ('dia_flange_t', '0.8 mm', 'diaphragm flange thickness (uncompressed)'),
    ('dia_squeeze', '0.2 mm', 'flange squeeze between lip and retainer'),
    ('dia_web_t', '0.4 mm', 'diaphragm flexible web thickness'),
    ('dia_cap_d', '5.0 mm', 'diaphragm cap / plunger diameter'),
    ('dia_proud', '0.4 mm', 'cap top above the roof'),
    ('key_gap', '0.1 mm', 'plunger to SW1 actuator gap at rest'),
    ('ret_id', '7.0 mm', 'retainer ring inner diameter'),
    # ---- lanyard lug (Bottom_Shell bed face, +Y) ----
    ('lug_len', '5 mm', 'lanyard lug length beyond outer wall'),
    ('lug_w', '7 mm', 'lanyard lug width'),
    ('lug_t', '3 mm', 'lanyard lug thickness'),
    ('lug_hole', '3 mm', 'lanyard hole diameter'),
    # ---- derived ----
    ('w_in', 'pcb_w + 2*gap', 'Top_Shell inner width'),
    ('l_in', 'pcb_l + 2*gap', 'Top_Shell inner length'),
    ('r_in', 'pcb_r + gap', 'Top_Shell inner corner radius'),
    ('top_clear', 'bz_h + air_gap', 'PCB top to roof underside'),
    ('lug_cy', 'l_in/2 + wall + lug_len - lug_w/2', 'lanyard hole centre Y'),
    ('sw_top', 'pcb_t + sw_h', 'SW1 actuator top Z'),
    ('bz_top', 'pcb_t + bz_h', 'BZ1 top Z'),
    ('ret_t', 'roof - key_lip - dia_flange_t + dia_squeeze', 'retainer ring thickness'),
]


def tabs(b):
    xs = b.ev('w_in/2 + skirt_w/2')
    ys = b.ev('l_in/2 + skirt_w/2')
    out = []
    for y in (-12, 0, 12):
        out.append((xs, y / 10.0, 0.0))
        out.append((-xs, y / 10.0, math.pi))
    out.append((0.0, ys, math.pi / 2))
    out.append((0.0, -ys, -math.pi / 2))
    return out


def notch(b):
    return (0.0, b.ev('l_in/2 + wall'), math.pi / 2)


def lug(b, c):
    sk = b.sketch(c, 'bot_lug')
    lw2, y0, cy = b.ev('lug_w') / 2, b.ev('l_in/2 + wall/2'), b.ev('lug_cy')
    rect(sk, -lw2, y0, lw2, cy)
    b.circle(sk, '0', 'lug_cy', 'lug_w', 'lug end')
    return sk


def pcb_extra(b, c):
    sk = b.sketch(c, 'motor')
    b.circle(sk, 'motor_x', 'motor_y', 'motor_d', 'motor')
    b.extrude(c, sk.profiles.item(0), 'z_roof + motor_recess', 'motor_t', NEW, negative=True,
              name='Vibration motor').bodies.item(0).name = 'Motor_10x2.7'


def top_extra(b, c, top):
    ev = b.ev
    # piezo sealing rib + closed acoustic window (roof thinned inside the rib)
    sk = b.sketch(c, 'bz_seal')
    b.conc(sk, '0', 'bz_y', 'seal_d', 'seal_d - 2*seal_w', 'seal')
    b.extrude(c, loops(sk, 2), 'z_roof', 'z_roof - bz_top + seal_press', JOIN, negative=True, name='Piezo seal rib')
    sk = b.sketch(c, 'acoustic_window')
    b.circle(sk, '0', 'bz_y', 'seal_d - 2*seal_w', 'window')
    b.extrude(c, sk.profiles.item(0), 'z_roof', 'roof - snd_skin', CUT, bodies=[top], name='Acoustic window')

    # motor cradle, pocket and lead groove
    sk = b.sketch(c, 'motor_cradle')
    b.conc(sk, 'motor_x', 'motor_y', 'motor_d + 2*motor_clr + 2*cradle_w', 'motor_d + 2*motor_clr', 'cradle')
    b.extrude(c, loops(sk, 2), 'z_roof', 'cradle_h', JOIN, negative=True, name='Motor cradle')
    sk = b.sketch(c, 'motor_pocket')
    b.circle(sk, 'motor_x', 'motor_y', 'motor_d + 2*motor_clr', 'pocket')
    b.extrude(c, sk.profiles.item(0), 'z_roof', 'motor_recess', CUT, bodies=[top], name='Motor pocket')
    sk = b.sketch(c, 'lead_groove')
    mx, my, lw = ev('motor_x'), ev('motor_y'), ev('lead_w')
    jx, jy = ev('j2_x'), ev('j2_y')
    rect(sk, jx - lw / 2, my, jx + lw / 2, jy)
    b.extrude(c, [p for p in sk.profiles], 'z_roof - cradle_h', 'cradle_h + lead_d', CUT, bodies=[top],
              name='Motor lead groove')

    # button: through-hole with an inside counterbore for the diaphragm flange + retainer
    sk = b.sketch(c, 'key_cbore')
    b.circle(sk, 'sw_x', 'sw_y', 'key_cb_d', 'key cb')
    b.extrude(c, sk.profiles.item(0), 'z_roof', 'roof - key_lip', CUT, bodies=[top], name='Key counterbore')
    sk = b.sketch(c, 'key_hole')
    b.circle(sk, 'sw_x', 'sw_y', 'key_hole_d', 'key hole')
    b.extrude(c, sk.profiles.item(0), 'z_roof', 'roof', CUT, bodies=[top], name='Key hole')


def parts(b, root, new_comp, top):
    # Button_Diaphragm (TPU 85A or silicone): cap/plunger, thin web, clamped flange
    o = new_comp('Button_Diaphragm')
    c = o.component
    sk = b.sketch(c, 'diaphragm')
    c0 = b.circle(sk, 'sw_x', 'sw_y', 'dia_flange_d', 'flange')
    for d, nm in (('key_hole_d', 'web'), ('dia_cap_d', 'cap')):
        cc = sk.sketchCurves.sketchCircles.addByCenterRadius(c0.centerSketchPoint, b.ev(d) / 2)
        b.dia(sk, cc, d, nm)
    profs = sorted(sk.profiles, key=lambda p: p.areaProperties().area)
    cap = [p for p in profs if p.profileLoops.count == 1][0]
    rings = sorted([p for p in profs if p.profileLoops.count == 2], key=lambda p: p.areaProperties().area)
    web, flange = rings[0], rings[-1]
    fl_top = 'z_top - key_lip + dia_squeeze'
    body = b.extrude(c, cap, 'sw_top + key_gap', 'z_top + dia_proud - sw_top - key_gap', NEW,
                     name='Diaphragm cap').bodies.item(0)
    body.name = 'Button_Diaphragm'
    b.extrude(c, web, fl_top, 'dia_web_t', JOIN, negative=True, name='Diaphragm web')
    b.extrude(c, flange, fl_top, 'dia_flange_t', JOIN, negative=True, name='Diaphragm flange')

    # Button_Retainer (PETG/ASA, pressed + glued into the counterbore under the flange)
    o2 = new_comp('Button_Retainer')
    c2 = o2.component
    sk = b.sketch(c2, 'retainer')
    b.conc(sk, 'sw_x', 'sw_y', 'key_cb_d', 'ret_id', 'ret')
    b.extrude(c2, loops(sk, 2), 'z_roof', 'ret_t', NEW, name='Retainer').bodies.item(0).name = 'Button_Retainer'
    log('Button: hole %.1f, cap %.1f proud %.1f, web %.1f wide x %.1f, flange %.1f x %.1f squeezed %.1f, '
        'retainer %.1f/%.1f x %.2f, plunger end Z %.2f (actuator %.2f)' % (
            b.ev('key_hole_d') * 10, b.ev('dia_cap_d') * 10, b.ev('dia_proud') * 10,
            b.ev('(key_hole_d - dia_cap_d)/2') * 10, b.ev('dia_web_t') * 10, b.ev('dia_flange_d') * 10,
            b.ev('dia_flange_t') * 10, b.ev('dia_squeeze') * 10, b.ev('key_cb_d') * 10, b.ev('ret_id') * 10,
            b.ev('ret_t') * 10, b.ev('sw_top + key_gap') * 10, b.ev('sw_top') * 10))
    return [o, o2]


def report(b, pcb, nearest):
    motor = [bd for nm, bd in pcb if nm.startswith('Motor')]
    if motor:
        log('Closest to motor: ' + nearest(motor[0], [x for x in pcb if x[0] != 'Board'], 5))
    log('Motor: centre (%.2f, %.2f), Z %.2f..%.2f, roof skin over pocket %.2f mm' % (
        b.ev('motor_x') * 10, b.ev('motor_y') * 10, b.ev('z_roof + motor_recess - motor_t') * 10,
        b.ev('z_roof + motor_recess') * 10, b.ev('roof - motor_recess') * 10))


encl_lib.build(dict(
    doc_name='BLEash_Buzzer_Enclosure',
    out_dir=r'C:\Users\User\Documents\Claude\BLEash\Mech\cad\buzzer',
    pcb_step=r'C:\Users\User\Documents\Claude\BLEash\Mech\cad\pcb\Buzzer_PCB.step',
    params=PARAMS,
    shape='rr',
    tabs=tabs,
    notch=notch,
    lug=lug,
    lug_hole_xy=('0', 'lug_cy'),
    oring=('50 x 1.0 mm (ID x CS)', 50.0),
    pcb_extra=pcb_extra,
    top_extra=top_extra,
    parts=parts,
    report=report,
    prefix='buzzer_enclosure',
))
