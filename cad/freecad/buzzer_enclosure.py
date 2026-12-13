"""BLEash Buzzer enclosure - FreeCAD build script (watertight, snap-fit).

Headless:  "C:\\Program Files\\FreeCAD 1.1\\bin\\freecadcmd.exe" cad\\freecad\\buzzer_enclosure.py
GUI:       Macro > Execute macro... > this file.
Parameters: spreadsheet "Params" in cad/freecad/Buzzer_Enclosure.FCStd (kept between runs).

Coordinates: board centre (0,0), 30 x 50 mm board along Y, PCB bottom face Z=0,
component side +Z, CR2450 holder on -Z. Antenna AE1 at the -Y end (0,-23.25),
button/LED/piezo, lanyard lug and pry notch at the +Y end.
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
log = L.log

PARAMS = [
    # ---- board (from Buzzer_PCB.step, 2026-12-13) ----
    ('pcb_w', '30', 'Buzzer PCB width (X)'),
    ('pcb_l', '50', 'Buzzer PCB length (Y)'),
    ('pcb_r', '5', 'PCB corner radius'),
    ('pcb_t', '1.0', 'PCB thickness'),
    ('hole_x', '11.81', 'PCB hole X offset (H1-H4)'),
    ('hole_y', '21.79', 'PCB hole Y offset'),
    ('cell_y', '5.08', 'cell / BT1 centre Y'),
    ('bz_h', '3.02', 'BZ1 PKLCS1212E4001 height above PCB'),
    ('bz_y', '6.73', 'BZ1 centre Y (X = 0)'),
    ('sw_h', '2.38', 'SW1 PTS810 actuator top above PCB'),
    ('sw_x', '-0.12', 'SW1 actuator X'),
    ('sw_y', '17.40', 'SW1 actuator Y'),
    ('led_x', '7.49', 'D3 LED X'),
    ('led_y', '17.27', 'D3 LED Y'),
    ('led_h', '2.12', 'D3 LED height above PCB'),
    ('j2_x', '10.67', 'J2 motor pads X (pads at Y 5.46 and 8.00)'),
    ('j2_y', '8.00', 'J2 far pad Y (end of the lead groove)'),
    # ---- vibration motor (assumed coin motor with wire leads to J2) ----
    ('motor_d', '10', 'coin vibration motor diameter'),
    ('motor_t', '2.7', 'coin vibration motor thickness'),
    ('motor_x', '9.2', 'motor centre X'),
    ('motor_y', '-5.5', 'motor centre Y (13.6 mm clear of AE1)'),
    ('motor_recess', '0.5', 'motor pocket depth into the roof'),
    ('motor_clr', '0.1', 'radial clearance motor to pocket/cradle'),
    ('cradle_w', '0.8', 'cradle ring wall'),
    ('cradle_h', '1.5', 'cradle ring height below the roof'),
    ('lead_w', '1.5', 'motor lead groove width'),
    ('lead_d', '0.4', 'motor lead groove depth into the roof'),
    # ---- shell ----
    ('air_gap', '0.5', 'BZ1 top to roof underside'),
    ('roof', '1.8', 'roof thickness (holds the button diaphragm flange and retainer)'),
    ('oring_id', '50', 'O-ring inner diameter (50 x 1.0, stretched onto the rounded-rectangle groove)'),
    # ---- closed acoustic window over the piezo ----
    ('seal_d', '11', 'sealing rib outer diameter around the piezo top'),
    ('seal_w', '0.8', 'sealing rib width'),
    ('seal_press', '0', 'sealing rib interference into the piezo top'),
    ('snd_skin', '0.6', 'roof thickness over the piezo inside the sealing rib'),
    # ---- button: flexible diaphragm through the roof ----
    ('key_hole_d', '7.0', 'roof hole for the diaphragm cap'),
    ('key_cb_d', '9.7', 'counterbore for diaphragm flange + retainer (inside)'),
    ('key_lip', '0.6', 'roof lip left around the key hole'),
    ('dia_flange_d', '9.6', 'diaphragm flange diameter'),
    ('dia_flange_t', '0.8', 'diaphragm flange thickness (uncompressed)'),
    ('dia_squeeze', '0.2', 'flange squeeze between lip and retainer'),
    ('dia_web_t', '0.4', 'diaphragm flexible web thickness'),
    ('dia_cap_d', '5.0', 'diaphragm cap / plunger diameter'),
    ('dia_proud', '0.4', 'cap top above the roof'),
    ('key_gap', '0.1', 'plunger to SW1 actuator gap at rest'),
    ('ret_id', '7.0', 'retainer ring inner diameter'),
    # ---- lanyard lug (Bottom_Shell bed face, +Y) ----
    ('lug_len', '5', 'lanyard lug length beyond outer wall'),
    ('lug_w', '7', 'lanyard lug width'),
    ('lug_t', '3', 'lanyard lug thickness'),
    ('lug_hole', '3', 'lanyard hole diameter'),
    # ---- derived ----
    ('w_in', '=pcb_w + 2 * gap', 'Top_Shell inner width'),
    ('l_in', '=pcb_l + 2 * gap', 'Top_Shell inner length'),
    ('r_in', '=pcb_r + gap', 'Top_Shell inner corner radius'),
    ('top_clear', '=bz_h + air_gap', 'PCB top to roof underside'),
    ('lug_cy', '=l_in / 2 + wall + lug_len - lug_w / 2', 'lanyard hole centre Y'),
    ('sw_top', '=pcb_t + sw_h', 'SW1 actuator top Z'),
    ('bz_top', '=pcb_t + bz_h', 'BZ1 top Z'),
    ('ret_t', '=roof - key_lip - dia_flange_t + dia_squeeze', 'retainer ring thickness'),
]


def tabs(p):
    xs = p.w_in / 2 + p.skirt_w / 2
    ys = p.l_in / 2 + p.skirt_w / 2
    out = []
    for y in (-12.0, 0.0, 12.0):
        out.append((xs, y, 0.0))
        out.append((-xs, y, math.pi))
    out.append((0.0, ys, math.pi / 2))
    out.append((0.0, -ys, -math.pi / 2))
    return out


def notch(p):
    return (0.0, p.l_in / 2 + p.wall, math.pi / 2)


def lug(p):
    y0 = p.l_in / 2 + p.wall / 2
    return L.box(-p.lug_w / 2, y0, p.lug_w / 2, p.lug_cy, p.z_bot, p.z_bot + p.lug_t).fuse(
        L.cyl(0, p.lug_cy, p.lug_w, p.z_bot, p.z_bot + p.lug_t))


def lug_hole(p):
    return L.cyl(0, p.lug_cy, p.lug_hole, p.z_bot - 0.01, p.z_bot + p.lug_t + 0.01)


def pcb_extra(p):
    top = p.z_roof + p.motor_recess
    return [('Motor_10x2.7', L.cyl(p.motor_x, p.motor_y, p.motor_d, top - p.motor_t, top))]


def top_extra(p, top):
    zr = p.z_roof
    # piezo sealing rib + closed acoustic window (roof thinned inside the rib)
    top = L.fuse(top, [L.tube(0, p.bz_y, p.seal_d, p.seal_d - 2 * p.seal_w, p.bz_top - p.seal_press, zr + 0.01),
                       L.tube(p.motor_x, p.motor_y, p.motor_d + 2 * p.motor_clr + 2 * p.cradle_w,
                              p.motor_d + 2 * p.motor_clr, zr - p.cradle_h, zr + 0.01)])
    lw = p.lead_w
    top = L.cut(top, [
        L.cyl(0, p.bz_y, p.seal_d - 2 * p.seal_w, zr - 0.01, zr + p.roof - p.snd_skin),
        L.cyl(p.motor_x, p.motor_y, p.motor_d + 2 * p.motor_clr, zr - 0.01, zr + p.motor_recess),
        L.box(p.j2_x - lw / 2, p.motor_y, p.j2_x + lw / 2, p.j2_y, zr - p.cradle_h - 0.01, zr + p.lead_d),
        L.cyl(p.sw_x, p.sw_y, p.key_cb_d, zr - 0.01, zr + p.roof - p.key_lip),
        L.cyl(p.sw_x, p.sw_y, p.key_hole_d, zr - 0.01, p.z_top + 0.01),
    ])
    return top


def parts(p):
    fl_top = p.z_top - p.key_lip + p.dia_squeeze
    x, y = p.sw_x, p.sw_y
    dia = L.fuse(L.cyl(x, y, p.dia_cap_d, p.sw_top + p.key_gap, p.z_top + p.dia_proud), [
        L.tube(x, y, p.key_hole_d, p.dia_cap_d - 0.02, fl_top - p.dia_web_t, fl_top),
        L.tube(x, y, p.dia_flange_d, p.key_hole_d - 0.02, fl_top - p.dia_flange_t, fl_top)])
    ret = L.tube(x, y, p.key_cb_d, p.ret_id, p.z_roof, p.z_roof + p.ret_t)
    log('Button: hole %.1f, cap %.1f proud %.1f, web %.2f wide x %.1f, flange %.1f x %.1f squeezed %.1f, '
        'retainer %.1f/%.1f x %.2f, plunger end Z %.2f (actuator %.2f)' % (
            p.key_hole_d, p.dia_cap_d, p.dia_proud, (p.key_hole_d - p.dia_cap_d) / 2, p.dia_web_t,
            p.dia_flange_d, p.dia_flange_t, p.dia_squeeze, p.key_cb_d, p.ret_id, p.ret_t,
            p.sw_top + p.key_gap, p.sw_top))
    return [('Button_Diaphragm', dia), ('Button_Retainer', ret)]


def report(p, pcb, nearest):
    motor = [s for nm, s in pcb if nm.startswith('Motor')]
    if motor:
        log('Closest to motor: ' + nearest(motor[0], [x for x in pcb if x[0] not in ('Board',) and
                                                       not x[0].startswith('Motor')], 5))
    log('Motor: centre (%.2f, %.2f), Z %.2f..%.2f, roof skin over pocket %.2f mm' % (
        p.motor_x, p.motor_y, p.z_roof + p.motor_recess - p.motor_t, p.z_roof + p.motor_recess,
        p.roof - p.motor_recess))


L.build(dict(
    doc_name='Buzzer_Enclosure',
    fcstd=HERE + r'\Buzzer_Enclosure.FCStd',
    out_dir=MECH + r'\cad\buzzer',
    pcb_step=MECH + r'\cad\pcb\Buzzer_PCB.step',
    params=PARAMS,
    shape='rr',
    tabs=tabs,
    notch=notch,
    lug=lug,
    lug_hole=lug_hole,
    oring=('50 x 1.0 mm (ID x CS)', 50.0),
    pcb_extra=pcb_extra,
    top_extra=top_extra,
    parts=parts,
    report=report,
    prefix='buzzer_enclosure',
))
