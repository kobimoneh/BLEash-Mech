"""Shared FreeCAD builder for the BLEash Tag and Buzzer enclosures (watertight).

Used by tag_enclosure.py and buzzer_enclosure.py in this folder. Run headless:
    "C:\\Program Files\\FreeCAD 1.1\\bin\\freecadcmd.exe" cad\\freecad\\buzzer_enclosure.py
or inside the FreeCAD GUI with Macro > Execute macro (same file).

All dimensions live in the spreadsheet "Params" of the saved .FCStd (aliases, mm;
derived values are formulas). To change the design: open the .FCStd, edit Params,
save, then re-run the script. The script keeps the values found in an existing
.FCStd and rebuilds every shape from them.

Concept (same as the Fusion v2/v3 design of 2026-12-13):
- Split at the PCB bottom face (Z = 0). Top_Shell prints roof down, Bottom_Shell floor down.
- Seal: standard 1.0 mm O-ring in a face-seal groove in the Bottom_Shell rim; the
  Top_Shell wall lands on the rim, so the squeeze is set by the groove depth.
- Closure: 8 snap tabs hang down from the Top_Shell into a groove all round the
  Bottom_Shell wall (30 deg lead-in, 45 deg release). Pry notch at the split.
- PCB clamped between Top_Shell bosses (locating pins in the PCB holes) and posts.
- LED: 3 mm light pipe pressed into a through-hole, flange inside, glued.

Coordinates: board centre (0,0), PCB bottom face Z = 0, component side +Z. Units mm.
"""
import math
import os
import time

import FreeCAD as App
import Import
import Mesh
import MeshPart
import Part

V = App.Vector
LOGS = []

COMMON_PARAMS = [
    ('gap', '0.3', 'PCB edge to Top_Shell inner wall'),
    ('floor_t', '1.2', 'bottom floor thickness'),
    ('chamfer_bed', '0.6', '45 deg chamfer on bed-facing outer edges'),
    ('fillet_split', '0.5', 'fillet on outer edges at the split line'),
    ('ledge_w', '0.8', 'Top_Shell ledge pressing on the PCB edge'),
    ('skirt_w', '0.8', 'snap tab thickness (hangs down from the Top_Shell)'),
    ('snap_clr', '0.1', 'tab to Bottom_Shell inner wall clearance'),
    ('top_w', '2.2', 'Top_Shell wall outside the tabs (lands on the O-ring rim)'),
    ('skirt_len', '4.5', 'snap tab length below the split'),
    ('snap_u', '0.4', 'bead height on the tab (engagement = snap_u - snap_clr)'),
    ('snap_gclr', '0.05', 'extra depth of the wall groove beyond the bead'),
    ('snap_tip', '0.2', 'tab end below the bead lead-in'),
    ('tab_w', '10', 'snap tab width'),
    ('oring_cs', '1.0', 'O-ring cross-section'),
    ('groove_w', '1.25', 'O-ring groove width (fill about 80 %)'),
    ('groove_d', '0.78', 'O-ring groove depth (22 % squeeze)'),
    ('groove_land', '0.25', 'land between the snap gap and the O-ring groove'),
    ('notch_w', '8', 'pry notch width'),
    ('notch_h', '1.0', 'pry notch height (in the Top_Shell, at the split)'),
    ('notch_d', '0.6', 'pry notch depth'),
    ('boss_od', '4.5', 'Top_Shell boss diameter'),
    ('boss_od_b', '6.0', 'Bottom_Shell support post diameter'),
    ('boss_fillet', '0.5', 'boss root fillet'),
    ('pin_d', '2.0', 'locating pin into the 2.2 mm PCB hole'),
    ('pin_clr', '0.1', 'pin end above the PCB bottom face'),
    ('bt_h', '7.51', 'BT1 SMTU2450N-LF frame height below PCB'),
    ('bt_clr', '0.2', 'gap from BT1 frame to floor'),
    ('cell_d', '24.5', 'CR2450N diameter'),
    ('cell_t', '5.0', 'CR2450N thickness'),
    ('cell_face', '6.08', 'cell outer face below PCB bottom (BT1 contacts)'),
    ('rib_d', '18', 'cell press rib outer diameter'),
    ('rib_w', '0.8', 'cell press rib width'),
    ('bt_press', '0.2', 'rib interference into the cell'),
    ('lp_d', '3.0', 'light pipe diameter = roof hole (press fit)'),
    ('lp_flange_d', '4.5', 'light pipe flange diameter (inside)'),
    ('lp_flange_t', '0.6', 'light pipe flange thickness'),
    ('lp_recess', '0.3', 'flange recess into the roof underside'),
    ('lp_gap', '0.3', 'light pipe end above the LED'),
    # derived
    ('wall', '=skirt_w + snap_clr + top_w', 'total wall at the split'),
    ('bot_in', '=skirt_w + snap_clr', 'Bottom_Shell inner wall offset from r_in'),
    ('groove_off', '=bot_in + groove_land', 'O-ring groove inner edge offset from r_in'),
    ('oring_off', '=groove_off + groove_w / 2', 'O-ring groove centre-line offset from r_in'),
    ('z_roof', '=pcb_t + top_clear', 'roof underside Z'),
    ('z_top', '=z_roof + roof', 'top outer face Z'),
    ('h_cav', '=bt_h + bt_clr', 'floor inner face below PCB bottom'),
    ('h_bot', '=h_cav + floor_t', 'bottom outer face below PCB bottom'),
    ('z_bot', '=-h_bot', 'bottom outer face Z'),
    ('z_bead', '=-(skirt_len - snap_tip - snap_u / tan(30))', 'Z of the bead crest'),
    ('led_top', '=pcb_t + led_h', 'LED top Z'),
]


def log(*a):
    s = ' '.join(str(x) for x in a)
    LOGS.append(s)
    print(s)


# ---------------- parameters ----------------
class P:
    """Attribute access to the Params spreadsheet aliases (floats, mm)."""
    def __init__(self, sheet):
        self._s = sheet

    def __getattr__(self, n):
        v = self._s.get(n)
        return float(getattr(v, 'Value', v))


def make_sheet(doc, params):
    """Create Params, or add missing rows to an existing one (keeps the user's values)."""
    sh = doc.getObject('Params')
    existing = set()
    if sh is None:
        sh = doc.addObject('Spreadsheet::Sheet', 'Params')
        sh.set('A1', 'name')
        sh.set('B1', 'value (mm)')
        sh.set('C1', 'comment')
        row = 2
    else:
        row = 2
        while sh.getContents('A%d' % row):
            existing.add(sh.getAlias('B%d' % row) or sh.getContents('A%d' % row).lstrip("'"))
            row += 1
    added = 0
    for n, expr, cmt in params:
        if n in existing:
            continue
        sh.set('A%d' % row, n)
        sh.set('B%d' % row, expr)
        sh.set('C%d' % row, cmt)
        sh.setAlias('B%d' % row, n)
        row += 1
        added += 1
    doc.recompute()
    log('Params: %d kept from the file, %d added' % (len(existing), added))
    return sh


# ---------------- outline shapes ----------------
def rr_wire(W, H, R, z=0.0):
    R = min(R, W / 2 - 1e-4, H / 2 - 1e-4)
    x, y = W / 2, H / 2
    segs = [
        Part.LineSegment(V(-x + R, -y, z), V(x - R, -y, z)),
        Part.Arc(V(x - R, -y, z), V(x - R + R * math.sin(math.pi / 4), -y + R - R * math.cos(math.pi / 4), z), V(x, -y + R, z)),
        Part.LineSegment(V(x, -y + R, z), V(x, y - R, z)),
        Part.Arc(V(x, y - R, z), V(x - R + R * math.cos(math.pi / 4), y - R + R * math.sin(math.pi / 4), z), V(x - R, y, z)),
        Part.LineSegment(V(x - R, y, z), V(-x + R, y, z)),
        Part.Arc(V(-x + R, y, z), V(-x + R - R * math.sin(math.pi / 4), y - R + R * math.cos(math.pi / 4), z), V(-x, y - R, z)),
        Part.LineSegment(V(-x, y - R, z), V(-x, -y + R, z)),
        Part.Arc(V(-x, -y + R, z), V(-x + R - R * math.cos(math.pi / 4), -y + R - R * math.sin(math.pi / 4), z), V(-x + R, -y, z)),
    ]
    return Part.Wire(Part.Shape(segs).Edges)


class RoundShape:
    def __init__(self, p):
        self.p = p

    def wire(self, off, z):
        return Part.Wire(Part.makeCircle(self.p.r_in + off, V(0, 0, z)))

    def max_x(self, off):
        return self.p.r_in + off

    def perimeter(self, off):
        return 2 * math.pi * (self.p.r_in + off)

    def on_outline(self, pt, off, tol=1e-3):
        return abs(math.hypot(pt.x, pt.y) - (self.p.r_in + off)) < tol

    def size(self):
        return 'diameter %.2f mm' % (2 * (self.p.r_in + self.p.wall))


class RRShape:
    def __init__(self, p):
        self.p = p

    def dims(self, off):
        p = self.p
        return p.w_in + 2 * off, p.l_in + 2 * off, p.r_in + off

    def wire(self, off, z):
        return rr_wire(*self.dims(off), z=z)

    def max_x(self, off):
        return self.p.w_in / 2 + off

    def perimeter(self, off):
        W, H, R = self.dims(off)
        return 2 * (W + H) - 8 * R + 2 * math.pi * R

    def on_outline(self, pt, off, tol=1e-3):
        W, H, R = self.dims(off)
        qx, qy = abs(pt.x) - W / 2 + R, abs(pt.y) - H / 2 + R
        d = math.hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0) - R
        return abs(d) < tol

    def size(self):
        p = self.p
        return '%.2f x %.2f mm' % (p.w_in + 2 * p.wall, p.l_in + 2 * p.wall)


def prism(shape, off, z0, z1):
    return Part.Face(shape.wire(off, z0)).extrude(V(0, 0, z1 - z0))


def ring(shape, a, b, z0, z1):
    return prism(shape, b, z0, z1).cut(prism(shape, a, z0, z1))


def cyl(x, y, d, z0, z1):
    return Part.makeCylinder(d / 2, z1 - z0, V(x, y, z0))


def tube(x, y, d_out, d_in, z0, z1):
    return cyl(x, y, d_out, z0, z1).cut(cyl(x, y, d_in, z0 - 0.01, z1 + 0.01))


def box(x0, y0, x1, y1, z0, z1):
    return Part.makeBox(abs(x1 - x0), abs(y1 - y0), z1 - z0, V(min(x0, x1), min(y0, y1), z0))


def rot_box(cx, cy, ang, l_rad, w_tan, z0, z1):
    b = Part.makeBox(l_rad, w_tan, z1 - z0, V(-l_rad / 2, -w_tan / 2, z0))
    b.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(ang))
    b.translate(V(cx, cy, 0))
    return b


def holes4(p):
    return [(sx * p.hole_x, sy * p.hole_y) for sx in (1, -1) for sy in (1, -1)]


def fuse(base, tools):
    tools = [t for t in tools if t is not None]
    if not tools:
        return base
    return solid1(base.fuse(tools))


def cut(base, tools):
    tools = [t for t in tools if t is not None]
    if not tools:
        return base
    return solid1(base.cut(tools))


def solid1(s):
    try:
        s = s.removeSplitter()
    except Exception:
        pass
    if len(s.Solids) == 1:
        return s.Solids[0]
    if len(s.Solids) > 1:
        log('  note: %d solids, volumes %s' % (len(s.Solids), [round(x.Volume, 2) for x in s.Solids]))
    return s


def fillet_edges(s, r, pick, label):
    edges = [e for e in s.Edges if pick(e)]
    if not edges:
        log('  fillet %s: no edges' % label)
        return s
    try:
        out = solid1(s.makeFillet(r, edges))
        if len(out.Solids) != 1 or not out.isValid():
            log('  fillet %s gave an invalid shape, skipped' % label)
            return s
        return out
    except Exception as e:
        log('  fillet %s failed (%d edges): %s' % (label, len(edges), e))
        return s


def chamfer_edges(s, d, pick, label):
    edges = [e for e in s.Edges if pick(e)]
    if not edges:
        log('  chamfer %s: no edges' % label)
        return s
    try:
        return solid1(s.makeChamfer(d, edges))
    except Exception as e:
        log('  chamfer %s failed (%d edges): %s' % (label, len(edges), e))
        return s


def at_z(e, z, tol=1e-4):
    bb = e.BoundBox
    return abs(bb.ZMin - z) < tol and abs(bb.ZMax - z) < tol


def circ_at(e, r, z, tol=1e-3):
    c = e.Curve
    return isinstance(c, (Part.Circle,)) and abs(c.Radius - r) < tol and at_z(e, z)


def frustum(shape, off0, z0, off1, z1):
    """Loft between the outline at off0/z0 and off1/z1 (solid)."""
    return Part.makeLoft([shape.wire(off0, z0), shape.wire(off1, z1)], True)


def snap_profile(shape, p, crest_off, inner_off):
    """Bead (or groove tool): crest at z_bead, 45 deg face above it, 30 deg lead-in below,
    trimmed to the ring between inner_off and the crest."""
    u = crest_off - p.skirt_w
    zb = p.z_bead
    up = frustum(shape, crest_off, zb, p.skirt_w, zb + u)
    dn = frustum(shape, p.skirt_w, zb - u / math.tan(math.radians(30)), crest_off, zb)
    body = up.fuse(dn)
    inner = prism(shape, inner_off, zb - 3, zb + 3)
    return solid1(body.cut(inner))


# ---------------- PCB import ----------------
def import_pcb(doc, path):
    """Import the EasyEDA STEP and flatten it into one Part::Feature per part (global
    placement), labelled with the designator, in a group PCB_ref."""
    t = time.time()
    before = set(o.Name for o in doc.Objects)
    Import.insert(path, doc.Name)
    new = [o for o in doc.Objects if o.Name not in before]
    parts = []
    for o in new:
        if o.TypeId != 'Part::Feature' or o.Shape.isNull() or not o.Shape.Solids:
            continue
        sh = o.Shape.copy()
        sh.Placement = o.getGlobalPlacement()
        parent = [q for q in o.InList if q.TypeId == 'App::Part']
        lab = parent[0].Label if parent else o.Label
        des = lab.split('~')[0]
        if des.startswith('Board') or des.startswith('EasyEDA'):
            des = 'Board'
        parts.append((des, lab, sh))
    for o in sorted(new, key=lambda o: -len(o.InListRecursive)):
        try:
            doc.removeObject(o.Name)
        except Exception:
            pass
    grp = doc.addObject('App::DocumentObjectGroup', 'PCB_ref')
    out = []
    for des, lab, sh in parts:
        f = doc.addObject('Part::Feature', 'pcb_' + ''.join(ch if ch.isalnum() else '_' for ch in des))
        f.Label = des
        f.Shape = sh
        grp.addObject(f)
        out.append((des, f))
    log('PCB STEP imported in %.0f s: %d parts (%s)' % (time.time() - t, len(out), os.path.basename(path)))
    return grp, out


# ---------------- checks ----------------
def print_check(s, down, bed_z, label, tol_deg=1.0):
    lim = math.cos(math.radians(45 - tol_deg))
    issues = []
    for f in s.Faces:
        u0, u1, v0, v1 = f.ParameterRange
        worst = -1
        for a in (0.1, 0.5, 0.9):
            for b in (0.1, 0.5, 0.9):
                uu, vv = u0 + (u1 - u0) * a, v0 + (v1 - v0) * b
                try:
                    if not f.isInside(f.valueAt(uu, vv), 1e-4, True):
                        continue
                    n = f.normalAt(uu, vv)
                except Exception:
                    continue
                worst = max(worst, n.x * down[0] + n.y * down[1] + n.z * down[2])
        if worst <= lim:
            continue
        bb = f.BoundBox
        flat = bb.ZLength < 1e-4
        if flat and abs((bb.ZMax if down[2] > 0 else bb.ZMin) - bed_z) < 1e-4:
            continue
        kind = 'bridge' if worst > 0.999 else 'overhang'
        h = abs((bb.ZMin if down[2] > 0 else bb.ZMax) - bed_z)
        issues.append('%s %s: area %.2f mm2, span %.2f mm, %.2f mm above bed, %.0f deg from vertical'
                      % (label, kind, f.Area, math.hypot(bb.XLength, bb.YLength), h,
                         math.degrees(math.acos(min(1, worst)))))
    return issues


def overlap(a, b):
    ba, bb = a.BoundBox, b.BoundBox
    if not ba.intersect(bb):
        return 0.0
    try:
        return a.common(b).Volume
    except Exception:
        return -1.0


def interference(list_a, list_b, title):
    hits = []
    for na, a in list_a:
        for nb, b in list_b:
            if a is b or na == nb:
                continue
            v = overlap(a, b)
            if v > 1e-3 or v < 0:
                bb = a.common(b).BoundBox if v > 0 else None
                hits.append((na, nb, v, bb))
    log('Interference %s: %d' % (title, len(hits)))
    for na, nb, v, bb in hits:
        if bb:
            log('  %s <-> %s : %.3f mm3 at X %.1f..%.1f Y %.1f..%.1f Z %.2f..%.2f'
                % (na, nb, v, bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax))
        else:
            log('  %s <-> %s : boolean failed' % (na, nb))


def nearest(s, others, n=8):
    out = []
    for nm, o in others:
        if o is s:
            continue
        try:
            out.append((s.distToShape(o)[0], nm))
        except Exception:
            pass
    out.sort()
    return ', '.join('%s %.2f mm' % (nm, d) for d, nm in out[:n])


# ---------------- export + pictures ----------------
def export(obj, out_dir):
    n = obj.Label
    Import.export([obj], os.path.join(out_dir, n + '.step'))
    m = MeshPart.meshFromShape(Shape=obj.Shape, LinearDeflection=0.01, AngularDeflection=0.1, Relative=False)
    m.write(os.path.join(out_dir, n + '.stl'))
    mm = Mesh.Mesh(os.path.join(out_dir, n + '.stl'))
    log('Exported %s STEP + STL (%d facets, solid %s, non-manifold %s)'
        % (n, mm.CountFacets, mm.isSolid(), mm.hasNonManifolds()))


def render(items, path, view='iso', size=(1600, 1200), tol=0.05):
    """Z-buffer render with numpy + PIL (no GUI needed). items: [(shape, (r,g,b)), ...]."""
    import numpy as np
    from PIL import Image
    views = {'iso': (-45, 35), 'iso_bottom': (135, -35), 'iso_under': (-45, -40), 'top': (0, 90)}
    az, el = [math.radians(a) for a in views.get(view, views['iso'])]
    ca, sa, ce, se = math.cos(az), math.sin(az), math.cos(el), math.sin(el)
    # camera basis: right, up, toward viewer
    right = np.array([ca, -sa, 0.0])
    toward = np.array([-sa * ce, -ca * ce, se])
    up = np.cross(toward, right)
    light = toward + 0.5 * up - 0.4 * right
    light /= np.linalg.norm(light)
    tri_list, col_list = [], []
    for shp, col in items:
        for f in shp.Faces:
            try:
                pts, fac = f.tessellate(tol)
            except Exception:
                continue
            if not fac:
                continue
            P = np.array([[q.x, q.y, q.z] for q in pts])
            F = np.array(fac)
            tri_list.append(P[F])
            col_list.append(np.tile(np.array(col, float), (len(F), 1)))
    if not tri_list:
        return
    T = np.concatenate(tri_list)          # (n,3,3)
    C = np.concatenate(col_list)
    N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    L = np.linalg.norm(N, axis=1)
    ok = L > 1e-12
    T, C, N = T[ok], C[ok], N[ok] / L[ok][:, None]
    N[(N @ toward) < 0] *= -1
    shade = 0.35 + 0.65 * np.clip(N @ light, 0, 1)
    sx, sy, dz = T @ right, T @ up, T @ toward
    W, H = size
    sc = 0.9 * min(W / (sx.max() - sx.min()), H / (sy.max() - sy.min()))
    px = (sx - (sx.min() + sx.max()) / 2) * sc + W / 2
    py = H / 2 - (sy - (sy.min() + sy.max()) / 2) * sc
    zbuf = np.full((H, W), -np.inf)
    img = np.empty((H, W, 3))
    img[:] = (246, 247, 249)
    for i in range(len(T)):
        x0, x1 = int(max(0, np.floor(px[i].min()))), int(min(W - 1, np.ceil(px[i].max())))
        y0, y1 = int(max(0, np.floor(py[i].min()))), int(min(H - 1, np.ceil(py[i].max())))
        if x1 < x0 or y1 < y0:
            continue
        ax, ay, bx, by, cx, cy = px[i, 0], py[i, 0], px[i, 1], py[i, 1], px[i, 2], py[i, 2]
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-12:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        w0 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den
        w1 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / den
        w2 = 1 - w0 - w1
        m = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        if not m.any():
            continue
        z = w0 * dz[i, 0] + w1 * dz[i, 1] + w2 * dz[i, 2]
        zb = zbuf[y0:y1 + 1, x0:x1 + 1]
        m &= z > zb
        zb[m] = z[m]
        img[y0:y1 + 1, x0:x1 + 1][m] = C[i] * shade[i]
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(path)


def pictures(doc, pre):
    """Render the standard set of PNGs from a built document (objects by name)."""
    grey, dark, blue, amber = (175, 178, 184), (120, 124, 132), (70, 120, 170), (230, 200, 120)
    top, bot = doc.getObject('Top_Shell').Shape, doc.getObject('Bottom_Shell').Shape
    grp = doc.getObject('PCB_ref')
    pcb_items = [(o.Shape, blue if o.Label == 'Board' else (90, 90, 95)) for o in grp.Group
                 if o.Label != 'CR2450N_cell']
    part_items = [(o.Shape, amber) for o in doc.Objects if o.TypeId == 'Part::Feature' and
                  o.Name in ('Light_Pipe', 'Button_Diaphragm', 'Button_Retainer')]
    t = time.time()
    try:
        render([(top, grey), (bot, dark)], pre + '.png')
        render([(top, grey)], pre + '_top.png', view='top')
        render([(bot, dark)], pre + '_bottom.png', view='iso_bottom')
        moved = []
        for s, col, dz in [(top, grey, 14), (bot, dark, -14)] + [(s, c, 8) for s, c in part_items]:
            s2 = s.copy()
            s2.translate(V(0, 0, dz))
            moved.append((s2, col))
        render(moved + pcb_items, pre + '_exploded.png')
        render([(bot, dark)] + pcb_items, pre + '_open.png')
        render([(top, grey)] + part_items, pre + '_top_shell_inside.png', view='iso_under')
        render([(bot, dark)], pre + '_bottom_shell_inside.png')
        log('Pictures saved (%.0f s)' % (time.time() - t))
    except Exception as e:
        log('Render failed: %s' % e)


# ---------------- main build ----------------
def build(cfg):
    """cfg: doc_name, fcstd, out_dir, pcb_step, params, shape ('round'|'rr'), tabs(p),
    notch(p) -> (x, y, ang), lug(p) -> solid, lug_hole(p) -> solid, oring (text, id_mm),
    pcb_extra(p) -> [(name, solid)], top_extra(p, top) -> top, parts(p) -> [(name, solid)],
    report(p, pcb, nearest), prefix."""
    LOGS[:] = []
    t0 = time.time()
    out_dir = cfg['out_dir']
    os.makedirs(out_dir, exist_ok=True)
    fc = cfg['fcstd']
    gui_doc = None
    try:
        gui_doc = App.ActiveDocument if App.ActiveDocument and App.ActiveDocument.FileName and \
            os.path.normcase(App.ActiveDocument.FileName) == os.path.normcase(fc) else None
    except Exception:
        gui_doc = None
    if gui_doc is not None:
        doc = gui_doc
    elif os.path.isfile(fc):
        doc = App.openDocument(fc)
    else:
        doc = App.newDocument(cfg['doc_name'])
    sheet = make_sheet(doc, cfg['params'] + COMMON_PARAMS)
    for o in list(doc.Objects):
        if o.Name != 'Params':
            try:
                doc.removeObject(o.Name)
            except Exception:
                pass
    p = P(sheet)
    shape = RoundShape(p) if cfg['shape'] == 'round' else RRShape(p)
    log('z_bead check: sheet %.4f, python %.4f' % (
        p.z_bead, -(p.skirt_len - p.snap_tip - p.snap_u / math.tan(math.radians(30)))))

    # ---------- PCB_ref ----------
    grp, pcb_objs = import_pcb(doc, cfg['pcb_step'])
    extra_ref = [('CR2450N_cell', cyl(0, p.cell_y, p.cell_d, -p.cell_face, -p.cell_face + p.cell_t))]
    if cfg.get('pcb_extra'):
        extra_ref += cfg['pcb_extra'](p)
    for nm, s in extra_ref:
        f = doc.addObject('Part::Feature', nm)
        f.Shape = s
        grp.addObject(f)
        pcb_objs.append((nm, f))

    # ---------- Top_Shell (prints roof down) ----------
    top = prism(shape, p.wall, 0, p.z_top)
    top = chamfer_edges(top, p.chamfer_bed, lambda e: at_z(e, p.z_top) and shape.on_outline(e.Vertexes[0].Point, p.wall), 'top bed')
    top = fillet_edges(top, p.fillet_split, lambda e: at_z(e, 0) and shape.on_outline(e.Vertexes[0].Point, p.wall), 'top split')
    top = cut(top, [prism(shape, 0, -0.01, p.z_roof)])
    adds = [ring(shape, -p.ledge_w, 0, p.pcb_t, p.z_roof + 0.01)]
    adds += [cyl(x, y, p.boss_od, p.pcb_t, p.z_roof + 0.01) for x, y in holes4(p)]
    adds += [cyl(x, y, p.pin_d, p.pin_clr, p.pcb_t + 0.01) for x, y in holes4(p)]
    top = fuse(top, adds)
    # snap tabs: skirt + bead, trimmed to the tab windows
    skirt = ring(shape, 0, p.skirt_w, -p.skirt_len, 0.3)  # 0.3 mm into the wall so the tabs fuse
    bead = snap_profile(shape, p, p.skirt_w + p.snap_u, p.skirt_w - 0.7)
    sk = skirt.fuse(bead)
    tabs = cfg['tabs'](p)
    win = Part.makeCompound([rot_box(x, y, a, 2 * (p.skirt_w + p.snap_u) + 2, p.tab_w, -p.skirt_len - 1, 0.3)
                             for x, y, a in tabs])
    tab_solids = sk.common(win)
    log('Snap tabs: %d solids' % len(tab_solids.Solids))
    top = fuse(top, tab_solids.Solids)
    if cfg.get('top_extra'):
        top = cfg['top_extra'](p, top)
    nx, ny, na = cfg['notch'](p)
    top = cut(top, [rot_box(nx, ny, na, 2 * p.notch_d, p.notch_w, -0.01, p.notch_h)])
    top = cut(top, [cyl(p.led_x, p.led_y, p.lp_d, p.z_roof - 0.01, p.z_top + 0.01),
                    cyl(p.led_x, p.led_y, p.lp_flange_d + 0.2, p.z_roof - 0.01, p.z_roof + p.lp_recess)])
    # last: on the Buzzer this fillet made later booleans leave the tabs unjoined
    top = fillet_edges(top, p.boss_fillet, lambda e: circ_at(e, p.boss_od / 2, p.z_roof), 'top boss root')

    # ---------- Bottom_Shell (prints floor down) ----------
    bot = prism(shape, p.wall, p.z_bot, 0)
    bot = chamfer_edges(bot, p.chamfer_bed, lambda e: at_z(e, p.z_bot) and shape.on_outline(e.Vertexes[0].Point, p.wall), 'bottom bed')
    bot = fillet_edges(bot, p.fillet_split, lambda e: at_z(e, 0) and shape.on_outline(e.Vertexes[0].Point, p.wall), 'bottom split')
    bot = cut(bot, [prism(shape, p.bot_in, -p.h_cav, 0.01),
                    ring(shape, p.groove_off, p.groove_off + p.groove_w, -p.groove_d, 0.01),
                    snap_profile(shape, p, p.skirt_w + p.snap_u + p.snap_gclr, p.skirt_w - 0.3)])
    bot = fuse(bot, [cfg['lug'](p)] + [cyl(x, y, p.boss_od_b, -p.h_cav - 0.01, 0) for x, y in holes4(p)] +
               [tube(0, p.cell_y, p.rib_d, p.rib_d - 2 * p.rib_w, -p.h_cav - 0.01, -p.cell_face + p.bt_press)])
    bot = fillet_edges(bot, p.boss_fillet, lambda e: circ_at(e, p.boss_od_b / 2, -p.h_cav), 'post root')
    bot = cut(bot, [cfg['lug_hole'](p)])

    # ---------- loose parts ----------
    parts = [('Light_Pipe', fuse(cyl(p.led_x, p.led_y, p.lp_d, p.led_top + p.lp_gap, p.z_top),
                                 [cyl(p.led_x, p.led_y, p.lp_flange_d, p.z_roof + p.lp_recess - p.lp_flange_t,
                                      p.z_roof + p.lp_recess)]))]
    if cfg.get('parts'):
        parts += cfg['parts'](p)

    objs = {}
    for nm, s in [('Top_Shell', top), ('Bottom_Shell', bot)] + parts:
        f = doc.addObject('Part::Feature', nm)
        f.Label = nm
        f.Shape = s
        objs[nm] = f
    doc.recompute()

    # ---------- checks ----------
    for nm, f in objs.items():
        s = f.Shape
        bb = s.BoundBox
        log('%s: %d solid(s), valid %s, volume %.1f mm3, bbox X %.2f..%.2f  Y %.2f..%.2f  Z %.2f..%.2f'
            % (nm, len(s.Solids), s.isValid(), s.Volume, bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax))
        if len(s.Solids) != 1 or not s.isValid():
            log('  FAIL: %s must be one valid solid' % nm)
    log('Outer %s, height %.2f mm (Z %.2f..%.2f)' % (shape.size(), p.z_top - p.z_bot, p.z_bot, p.z_top))

    perim = shape.perimeter(p.oring_off)
    oid = cfg['oring'][1]
    stretch = perim / (math.pi * (oid + p.oring_cs)) - 1
    fill = math.pi * p.oring_cs ** 2 / 4 / (p.groove_w * p.groove_d)
    log('O-ring %s: groove centre-line %.1f mm, stretch %.1f %%, squeeze %.0f %%, groove fill %.0f %%'
        % (cfg['oring'][0], perim, stretch * 100, (1 - p.groove_d / p.oring_cs) * 100, fill * 100))
    E, mu = 2000.0, 0.3
    t, w, L, dl = p.skirt_w, p.tab_w, -p.z_bead, p.snap_u - p.snap_clr
    Pf = 3 * E * (w * t ** 3 / 12) * dl / L ** 3
    t30 = math.tan(math.radians(30))
    ins, ret = Pf * (t30 + mu) / (1 - mu * t30), Pf * (1 + mu) / (1 - mu)
    n = len(tabs)
    log('Snap: %d tabs %.1f x %.1f, crest %.2f below the split, engagement %.2f; per tab %.1f N push-on, '
        '%.1f N pull-off, strain %.1f %%; all tabs %.0f N / %.0f N (PETG E 2 GPa, mu 0.3)'
        % (n, w, t, L, dl, ins, ret, 1.5 * t * dl / L ** 2 * 100, n * ins, n * ret))
    log('O-ring load estimate 0.3-0.6 N/mm: %.0f-%.0f N; pull-off margin %.1f-%.1fx'
        % (perim * 0.3, perim * 0.6, n * ret / (perim * 0.6), n * ret / (perim * 0.3)))

    issues = print_check(objs['Top_Shell'].Shape, (0, 0, 1), p.z_top, 'Top_Shell') + \
        print_check(objs['Bottom_Shell'].Shape, (0, 0, -1), p.z_bot, 'Bottom_Shell')
    log('Print check (faces steeper than 45 deg toward the bed, not on the bed): %d' % len(issues))
    for s in issues:
        log('  ' + s)

    pcb = []
    for nm, f in pcb_objs:
        bb = f.Shape.BoundBox
        if bb.ZMax > 1.25 or bb.ZMin < -0.01 or f.Shape.Volume > 1000:
            pcb.append((nm, f.Shape))
    loose = [(nm, objs[nm].Shape) for nm, _ in parts]
    T = [('Top_Shell', objs['Top_Shell'].Shape)]
    B = [('Bottom_Shell', objs['Bottom_Shell'].Shape)]
    log('PCB bodies checked: %d' % len(pcb))
    interference(T, pcb + loose, 'Top_Shell vs PCB/parts')
    interference(B, pcb + loose, 'Bottom_Shell vs PCB/parts')
    interference(T, B, 'Top_Shell vs Bottom_Shell')
    interference(loose, pcb, 'loose parts vs PCB')
    log('Closest to Top_Shell: ' + nearest(T[0][1], pcb + loose))
    log('Closest to Bottom_Shell: ' + nearest(B[0][1], pcb + loose + T))
    for nm, s in loose:
        log('Closest to %s: %s' % (nm, nearest(s, pcb + T, 5)))
    if cfg.get('report'):
        cfg['report'](p, pcb, nearest)

    # ---------- save, export, pictures ----------
    doc.saveAs(fc)
    log('Saved %s (%.1f MB)' % (fc, os.path.getsize(fc) / 1e6))
    for nm in objs:
        export(objs[nm], out_dir)

    pictures(doc, os.path.join(out_dir, cfg['prefix']))
    log('Done in %.0f s' % (time.time() - t0))
    with open(os.path.join(out_dir, cfg['prefix'] + '_build.log'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(LOGS) + '\n')
    return doc
