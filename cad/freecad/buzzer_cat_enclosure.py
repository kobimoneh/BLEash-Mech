"""BLEash cat-shaped Buzzer enclosure for Buzzer_PCB_1 (cat-head board) - FreeCAD build script.

Headless:  "C:\\Program Files\\FreeCAD 1.1\\bin\\freecadcmd.exe" cad\\freecad\\buzzer_cat_enclosure.py
Parameters: spreadsheet "Params" in cad/freecad/Buzzer_Cat_Enclosure.FCStd (kept between runs).

Outline: Kobi's cat silhouette (cad/ref/buzzer_kitty_outline_px.json, pixels, y up), turned
180 deg so the ears are at the antenna end (-Y) of the board, scaled by cat_scale and moved by
(cat_tx, cat_ty). On the first run the scale and position are fitted so the whole board sits
inside the Bottom_Shell cavity with gap + 0.3 mm to spare, and written to Params. Then the
outline is smoothed (concave radius cat_rc, convex radius cat_ro) so the O-ring groove and the
snap groove can follow it.

Top cover: raised zones (bow, head, arms, torso, neck, legs) from the regions in the same json,
each with its own height (Params h_*), rounded with radius dome_r. Inside, the roof follows the
outside at roof thickness. Built as 0.2 mm slabs (the same as the print layers).
The Top_Shell prints opening DOWN (split face on the bed) with supports under the ceiling.
The Bottom_Shell prints floor down without supports. The snap tabs stand up from the
Bottom_Shell and click into a groove in the Top_Shell wall.

Coordinates: Buzzer_PCB_1 frame (same as Buzzer_PCB), PCB bottom face Z = 0.
"""
import importlib
import json
import math
import os
import sys
import time

import FreeCAD as App
import Part
import numpy as np
from shapely import affinity
from shapely.geometry import MultiPolygon, Point, Polygon
from shapely.ops import unary_union

HERE = r'C:\Users\User\Documents\Claude\BLEash\Mech\cad\freecad'
MECH = r'C:\Users\User\Documents\Claude\BLEash\Mech'
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import encl_lib as L  # noqa: E402
importlib.reload(L)
log = L.log
V = App.Vector

REF = MECH + r'\cad\ref\buzzer_kitty_outline_px.json'
FCSTD = HERE + r'\Buzzer_Cat_Enclosure.FCStd'
OUT = MECH + r'\cad\buzzer_cat'
PCB_STEP = MECH + r'\cad\pcb\Buzzer_PCB.step'   # parts moved to their Buzzer_PCB_1 places (json)
HW_BOARD = MECH + r'\cad\ref\buzzer_pcb_1_outline_mm.json'

# Buzzer_PCB_1 (from HW backup BLEash_2026-12-13_kitty.epro2): holes and part positions
HOLES = [(-18.0, 11.0), (18.0, 11.0), (-18.5, -21.0), (18.5, -21.0)]

PARAMS = [
    # ---- outline fit (0 = fit on the next run) ----
    ('cat_scale', '0', 'mm per pixel of the cat image (0 = fit automatically)'),
    ('cat_tx', '0', 'image centre X on the board (mm)'),
    ('cat_ty', '0', 'image centre Y on the board (mm)'),
    ('cat_rc', '4.0', 'outline smoothing: smallest concave radius'),
    ('cat_ro', '4.5', 'outline smoothing: smallest convex radius'),
    ('fit_margin', '0.3', 'extra board clearance used by the fit'),
    # ---- board ----
    ('pcb_t', '1.0', 'PCB thickness'),
    ('cell_y', '5.08', 'cell / BT1 centre Y'),
    ('bz_h', '3.02', 'BZ1 PKLCS1212E4001 height above PCB'),
    ('bz_y', '17.7', 'BZ1 centre Y (X = 0), the chin'),
    ('sw_h', '2.38', 'SW1 actuator top above PCB'),
    ('led_h', '0.8', 'D3/D4 LSG T676 0603 LED height above PCB (check datasheet)'),
    ('j2_x', '10.67', 'J2 motor pads X'),
    ('j2_y', '6.73', 'J2 pads Y'),
    # ---- eyes (LEDs + light pipes) and nose (button); default = image features ----
    ('eye_l_x', '15.0', 'D3 LED X (left eye as seen; light pipe)'),
    ('eye_l_y', '1.0', 'D3 LED Y'),
    ('eye_r_x', '-15.0', 'D4 LED X (light pipe)'),
    ('eye_r_y', '1.0', 'D4 LED Y'),
    ('nose_x', '0.0', 'SW1 actuator X (nose button)'),
    ('nose_y', '8.0', 'SW1 actuator Y'),
    # ---- vibration motor (assumed coin motor) ----
    ('motor_d', '10', 'coin vibration motor diameter'),
    ('motor_t', '2.7', 'coin vibration motor thickness'),
    ('motor_x', '9.2', 'motor centre X'),
    ('motor_y', '-5.5', 'motor centre Y'),
    ('motor_recess', '0.5', 'motor pocket depth into the roof'),
    ('motor_clr', '0.1', 'radial clearance motor to pocket/cradle'),
    ('cradle_w', '0.8', 'cradle ring wall'),
    ('cradle_h', '1.5', 'cradle ring height below the roof'),
    ('lead_w', '1.5', 'motor lead groove width'),
    ('lead_d', '0.4', 'motor lead groove depth into the roof'),
    # ---- top cover heights ----
    ('air_gap', '0.5', 'BZ1 top to the lowest ceiling'),
    ('roof', '1.2', 'roof thickness (everywhere, follows the outside)'),
    ('top_clear', '=bz_h + air_gap', 'PCB top to the lowest ceiling'),
    ('z0', '=pcb_t + top_clear + roof', 'lowest top surface Z'),
    ('sw_top', '=pcb_t + sw_h', 'SW1 actuator top Z'),
    ('bz_top', '=pcb_t + bz_h', 'BZ1 top Z'),
    ('dome_r', '2.0', 'rounding radius of the top edges and zone steps'),
    ('h_neck', '=z0', 'neck top Z (lowest, the collar)'),
    ('h_legs', '=z0', 'legs top Z'),
    ('h_torso', '=z0 + 0.5', 'torso top Z'),
    ('h_arms', '=z0 + 1.0', 'arms top Z'),
    ('h_head', '=z0 + 2.0', 'head top Z'),
    ('h_bow', '=h_head + 2.0', 'bow top Z (higher than the face)'),
    ('slab', '0.2', 'slab height for the rounded top (print layer)'),
    # ---- piezo window ----
    ('seal_d', '11', 'sealing rib outer diameter around the piezo top'),
    ('seal_w', '0.8', 'sealing rib width'),
    ('snd_skin', '0.6', 'roof thickness over the piezo inside the rib'),
    # ---- nose button ----
    ('key_pad', '1.8', 'roof thickness around the key (local pad under the roof)'),
    ('key_hole_d', '7.0', 'roof hole for the diaphragm cap'),
    ('key_cb_d', '9.7', 'counterbore for the diaphragm flange + retainer'),
    ('key_lip', '0.6', 'roof lip left around the key hole'),
    ('dia_flange_d', '9.6', 'diaphragm flange diameter'),
    ('dia_flange_t', '0.8', 'diaphragm flange thickness (uncompressed)'),
    ('dia_squeeze', '0.2', 'flange squeeze between lip and retainer'),
    ('dia_web_t', '0.4', 'diaphragm web thickness'),
    ('dia_cap_d', '5.0', 'diaphragm cap / plunger diameter'),
    ('dia_proud', '0.4', 'cap top above the roof'),
    ('key_gap', '0.1', 'plunger to SW1 actuator gap'),
    ('ret_id', '7.0', 'retainer ring inner diameter'),
    # ---- lanyard lug (Bottom_Shell bed face, at the feet) ----
    ('lug_len', '5', 'lanyard lug length beyond the outer wall'),
    ('lug_w', '7', 'lanyard lug width'),
    ('lug_t', '3', 'lanyard lug thickness'),
    ('lug_hole', '3', 'lanyard hole diameter'),
    ('n_tabs', '10', 'number of snap tabs'),
]
# common rows from encl_lib that apply here (ledge/round-specific ones are unused)
SKIP = {'z_roof', 'z_top', 'z_bead'}
COMMON = [r for r in L.COMMON_PARAMS if r[0] not in SKIP]
COMMON.append(('z_bead', '=skirt_len - snap_tip - snap_u / tan(30)', 'Z of the bead crest (tabs point up)'))
ZONE_KEYS = [('bow', 'h_bow'), ('head', 'h_head'), ('arm_left', 'h_arms'), ('arm_right', 'h_arms'),
             ('torso', 'h_torso'), ('neck', 'h_neck'), ('leg_left', 'h_legs'), ('leg_right', 'h_legs')]


# ---------------------------------------------------------------- geometry helpers
def to_board(g, s, tx, ty):
    return affinity.affine_transform(g, [-s, 0, 0, -s, tx, ty])


def smooth(g, rc, ro):
    return g.buffer(rc, 64).buffer(-rc, 64).buffer(-ro, 64).buffer(ro, 64)


def largest(g):
    if isinstance(g, MultiPolygon):
        return max(g.geoms, key=lambda q: q.area)
    return g


def polys(g):
    if g is None or g.is_empty:
        return []
    if isinstance(g, Polygon):
        return [g]
    return [q for q in getattr(g, 'geoms', []) if isinstance(q, Polygon) and q.area > 1e-4]


def face_of(poly, z):
    def wire(coords):
        pts = [V(x, y, z) for x, y in coords]
        if (pts[0] - pts[-1]).Length > 1e-9:
            pts.append(pts[0])
        return Part.makePolygon(pts)
    ws = [wire(poly.exterior.coords)] + [wire(r.coords) for r in poly.interiors]
    return Part.Face(ws) if len(ws) > 1 else Part.Face(ws[0])


def prism2(g, z0, z1):
    out = [face_of(q, z0).extrude(V(0, 0, z1 - z0)) for q in polys(g)]
    if not out:
        return None
    return out[0] if len(out) == 1 else Part.makeCompound(out)


class Curve:
    """Smoothed outer outline resampled to N points with outward normals; offsets are exact
    point-by-point parallels, so every wall/groove/tab polygon shares the same vertex count."""
    def __init__(self, outer, wall, n=720):
        ring = outer.exterior
        if not outer.exterior.is_ccw:
            ring = Polygon(list(outer.exterior.coords)[::-1]).exterior
        L_ = ring.length
        pts = np.array([ring.interpolate(L_ * i / n).coords[0] for i in range(n)])
        t = np.roll(pts, -1, 0) - np.roll(pts, 1, 0)
        t /= np.linalg.norm(t, axis=1)[:, None]
        self.nrm = np.stack([t[:, 1], -t[:, 0]], 1)      # outward for a CCW ring
        self.pts, self.wall, self.n = pts, wall, n
        self.cache = {}

    def xy(self, o):
        """Polygon at offset o from the inner wall (o = wall is the outer surface)."""
        return self.pts + self.nrm * (o - self.wall)

    def poly(self, o):
        k = round(o, 6)
        if k not in self.cache:
            self.cache[k] = Polygon(self.xy(o))
        return self.cache[k]

    def wire(self, o, z):
        pts = [V(x, y, z) for x, y in self.xy(o)]
        return Part.makePolygon(pts + [pts[0]])

    def prism(self, o, z0, z1):
        return Part.Face(self.wire(o, z0)).extrude(V(0, 0, z1 - z0))

    def ring(self, a, b, z0, z1):
        return self.prism(b, z0, z1).cut(self.prism(a, z0, z1))

    def frustum(self, o0, z0, o1, z1):
        return Part.makeLoft([self.wire(o0, z0), self.wire(o1, z1)], True, True)

    def length(self, o):
        return self.poly(o).exterior.length

    def at(self, o, i):
        return self.xy(o)[i % self.n], self.nrm[i % self.n]


def snap_profile(C, crest, inner, zb, u):
    """Bead (or groove tool) for tabs pointing UP: crest at zb, 45 deg face below it
    (toward the split), 30 deg lead-in above it (toward the tab tip)."""
    lo = C.frustum(crest - u, zb - u, crest, zb)
    hi = C.frustum(crest, zb, crest - u, zb + u / math.tan(math.radians(30)))
    body = lo.fuse(hi)
    return L.solid1(body.cut(C.prism(inner, zb - 3, zb + 3)))


# ---------------------------------------------------------------- build
def build():
    L.LOGS[:] = []
    t0 = time.time()
    os.makedirs(OUT, exist_ok=True)
    ref = json.load(open(REF))
    hw = json.load(open(HW_BOARD))
    board = Polygon(hw['outline_mm'])
    doc = App.openDocument(FCSTD) if os.path.isfile(FCSTD) else App.newDocument('Buzzer_Cat_Enclosure')
    sheet = L.make_sheet(doc, PARAMS + COMMON)
    for o in list(doc.Objects):
        if o.Name != 'Params':
            try:
                doc.removeObject(o.Name)
            except Exception:
                pass
    p = L.P(sheet)
    img = Polygon(ref['points'])

    # ---------- fit (first run only) ----------
    need_off = p.wall + p.gap + p.fit_margin
    if p.cat_scale <= 0:
        need = board.buffer(need_off, 32)
        head = Polygon(ref['regions_px']['head']).centroid
        c = board.centroid

        def viol(s, tx, ty):
            return need.difference(smooth(to_board(img, s, tx, ty), p.cat_rc, p.cat_ro)).area
        el = ref['features_px']['eye_left']
        er = ref['features_px']['eye_right']
        tgt = ((p.eye_l_x, p.eye_l_y), (p.eye_r_x, p.eye_r_y))

        def eye_err(s, tx, ty):
            return sum((-s * e[0] + tx - q[0]) ** 2 + (-s * e[1] + ty - q[1]) ** 2 for e, q in zip((el, er), tgt))

        def cost(s, tx, ty):
            return viol(s, tx, ty) * 100 + eye_err(s, tx, ty)
        fit = None
        s_eye = math.hypot(*tgt[0]) * 2 / math.hypot(el[0] - er[0], el[1] - er[1])
        for s in np.arange(round(s_eye, 3), 0.30, 0.0025):
            tx = (tgt[0][0] + tgt[1][0]) / 2 + s * (el[0] + er[0]) / 2
            ty = (tgt[0][1] + tgt[1][1]) / 2 + s * (el[1] + er[1]) / 2
            f, st = cost(s, tx, ty), 4.0
            while st > 0.02:
                for dx, dy in ((st, 0), (-st, 0), (0, st), (0, -st), (st, st), (-st, -st), (st, -st), (-st, st)):
                    g = cost(s, tx + dx, ty + dy)
                    if g < f - 1e-9:
                        f, tx, ty = g, tx + dx, ty + dy
                        break
                else:
                    st /= 2
            log('  fit s %.4f: board outside by %.2f mm2, eye error %.2f mm' % (s, viol(s, tx, ty), math.sqrt(eye_err(s, tx, ty) / 2)))
            if viol(s, tx, ty) < 1e-6:
                fit = (s, tx, ty)
                break
        s, tx, ty = fit
        sheet.set('cat_scale', '%.5f' % s)
        sheet.set('cat_tx', '%.3f' % tx)
        sheet.set('cat_ty', '%.3f' % ty)
        doc.recompute()
        log('Fit: scale %.4f mm/px, image centre at (%.2f, %.2f)' % (s, tx, ty))
    s, tx, ty = p.cat_scale, p.cat_tx, p.cat_ty
    outer = largest(smooth(to_board(img, s, tx, ty), p.cat_rc, p.cat_ro))
    C = Curve(outer, p.wall)
    outer = C.poly(p.wall)
    ob = outer.bounds
    log('Outline: scale %.4f mm/px, %.1f x %.1f mm (X %.1f..%.1f, Y %.1f..%.1f), perimeter %.1f mm'
        % (s, ob[2] - ob[0], ob[3] - ob[1], ob[0], ob[2], ob[1], ob[3], outer.exterior.length))
    cav_b = C.poly(0)
    log('Board inside the Bottom_Shell cavity: %s, smallest gap %.2f mm (needs >= %.2f)'
        % (cav_b.contains(board), cav_b.exterior.distance(board), p.gap))
    log('Eyes (light pipes): D3 (%.2f, %.2f), D4 (%.2f, %.2f); nose key SW1 (%.2f, %.2f); board frame, ears at -Y'
        % (p.eye_l_x, p.eye_l_y, p.eye_r_x, p.eye_r_y, p.nose_x, p.nose_y))
    for k, (qx, qy) in (('eye_left', (p.eye_l_x, p.eye_l_y)), ('eye_right', (p.eye_r_x, p.eye_r_y)), ('nose', (p.nose_x, p.nose_y))):
        x, y = ref['features_px'][k]
        log('  image %s lands at (%.2f, %.2f), %.2f mm from the part' % (k, -s * x + tx, -s * y + ty,
                                                                      math.hypot(-s * x + tx - qx, -s * y + ty - qy)))

    # ---------- zones ----------
    zones = {}
    for k, hk in ZONE_KEYS:
        g = to_board(Polygon(ref['regions_px'][k]), s, tx, ty).buffer(0.8).buffer(-0.8)
        zones[k] = (g.intersection(outer), getattr(p, hk))
    levels = sorted(set(h for _, h in zones.values()), reverse=True)
    R = []
    for H in levels:
        reg = unary_union([g for g, h in zones.values() if h >= H - 1e-9]).intersection(outer)
        R.append((H, reg))
    R[-1] = (levels[-1], outer)        # the lowest level covers the whole outline
    for k, (g, h) in zones.items():
        log('  zone %-9s top Z %.2f, area %.0f mm2' % (k, h, g.area))
    r = p.dome_r

    cacheA = {}

    def A(z):
        k = round(z, 4)
        if k in cacheA:
            return cacheA[k]
        parts = []
        for H, reg in R:
            if z > H + 1e-9:
                continue
            d = 0.0
            if z > H - r:
                d = r - math.sqrt(max(r * r - (z - (H - r)) ** 2, 0.0))
            parts.append(reg if d < 1e-6 else reg.buffer(-d, 32))
        g = unary_union(parts) if parts else Polygon()
        cacheA[k] = g
        return g

    t = p.roof
    inner_top = C.poly(p.bot_in)

    def Cav(z):
        g = inner_top
        for dz in (0.0, 0.3, 0.6, 0.9, 1.2):
            if dz > t:
                continue
            e = math.sqrt(max(t * t - dz * dz, 0.0))
            a = A(z + dz)
            g = g.intersection(a.buffer(-e, 32) if e > 1e-6 else a)
            if g.is_empty:
                break
        return g

    # ---------- Top_Shell outer + cavity as slabs ----------
    t1 = time.time()
    z_hi = max(levels)
    z_lo = min(levels) - r - t - 0.4
    dz = p.slab
    slabs = []
    nz = int(math.ceil((z_hi - z_lo) / dz))
    z_lo = z_hi - nz * dz
    full = outer.difference(inner_top)
    slabs.append(prism2(full, 0.0, z_lo))
    ceil_slabs = []
    for i in range(nz):
        za, zb_ = z_lo + i * dz, z_lo + (i + 1) * dz
        zm = (za + zb_) / 2
        a = A(zm)
        c = Cav(zm)
        if a.symmetric_difference(outer).area < 1e-6:
            a = outer
        if c.symmetric_difference(inner_top).area < 1e-6:
            c = inner_top
        sh = a.difference(c) if not c.is_empty else a
        ceil_slabs.append((za, zb_, c))
        pr = prism2(sh, za, zb_)
        if pr is not None:
            slabs.append(pr)
    solids = []
    for sl in slabs:
        solids += sl.Solids
    top = solids[0].multiFuse(solids[1:])
    top = L.solid1(top)
    log('Top cover: %d slabs of %.1f mm, Z %.2f..%.2f, built in %.0f s (%d solid)'
        % (len(slabs), dz, z_lo, z_hi, time.time() - t1, len(top.Solids)))

    def ceiling(x, y):
        pt = Point(x, y)
        zc = None
        for za, zb_, c in ceil_slabs:
            if c.contains(pt):
                zc = zb_
        return zc if zc is not None else z_lo

    def top_z(x, y):
        pt = Point(x, y)
        zt = 0.0
        for H, reg in R:
            pass
        for i in range(nz):
            zm = z_lo + (i + 0.5) * dz
            if A(zm).contains(pt):
                zt = z_lo + (i + 1) * dz
        return zt

    def disk_range(fn, x, y, d):
        vals = [fn(x + d / 2 * math.cos(a), y + d / 2 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 12)]
        vals.append(fn(x, y))
        return min(vals), max(vals)

    # bosses + locating pins
    adds = []
    for x, y in HOLES:
        cmin, cmax = disk_range(ceiling, x, y, p.boss_od)
        adds.append(L.cyl(x, y, p.boss_od, p.pcb_t, cmax + 0.3))
        adds.append(L.cyl(x, y, p.pin_d, p.pin_clr, p.pcb_t + 0.01))
    # piezo sealing rib (from the BZ1 top up into the roof)
    cmin, cmax = disk_range(ceiling, 0, p.bz_y, p.seal_d)
    adds.append(L.tube(0, p.bz_y, p.seal_d, p.seal_d - 2 * p.seal_w, p.bz_top, cmax + 0.3))
    bz_c = cmin
    # motor cradle
    mc_min, mc_max = disk_range(ceiling, p.motor_x, p.motor_y, p.motor_d + 2 * p.motor_clr + 2 * p.cradle_w)
    adds.append(L.tube(p.motor_x, p.motor_y, p.motor_d + 2 * p.motor_clr + 2 * p.cradle_w,
                       p.motor_d + 2 * p.motor_clr, mc_min - p.cradle_h, mc_max + 0.3))
    # key pad: thickens the roof around the nose key to key_pad
    kx, ky = p.nose_x, p.nose_y
    k_cmin, k_cmax = disk_range(ceiling, kx, ky, p.key_cb_d + 2.4)
    k_tmin, k_tmax = disk_range(top_z, kx, ky, p.key_hole_d)
    z_pad = k_tmin - p.key_pad
    adds.append(L.cyl(kx, ky, p.key_cb_d + 2.4, z_pad, k_cmax + 0.3))
    top = L.fuse(top, adds)

    cuts = []
    # acoustic window
    w_tmin, _ = disk_range(top_z, 0, p.bz_y, p.seal_d - 2 * p.seal_w)
    cuts.append(L.cyl(0, p.bz_y, p.seal_d - 2 * p.seal_w, p.bz_top - 0.01, w_tmin - p.snd_skin))
    # motor pocket and lead groove
    cuts.append(L.cyl(p.motor_x, p.motor_y, p.motor_d + 2 * p.motor_clr, mc_min - p.cradle_h - 0.01,
                      mc_min + p.motor_recess))
    m_top = mc_min + p.motor_recess
    lw = p.lead_w
    cuts.append(L.box(p.j2_x - lw / 2, min(p.motor_y, p.j2_y), p.j2_x + lw / 2, max(p.motor_y, p.j2_y),
                      mc_min - p.cradle_h - 0.01, mc_min + p.lead_d))
    # key: counterbore from below + through-hole
    cuts.append(L.cyl(kx, ky, p.key_cb_d, z_pad - 0.01, k_tmin - p.key_lip))
    cuts.append(L.cyl(kx, ky, p.key_hole_d, z_pad - 0.01, k_tmax + 0.5))
    # eye light pipes
    eyes = []
    for nm, ex, ey in (('L', p.eye_l_x, p.eye_l_y), ('R', p.eye_r_x, p.eye_r_y)):
        e_cmin, e_cmax = disk_range(ceiling, ex, ey, p.lp_flange_d + 0.2)
        e_tmin, e_tmax = disk_range(top_z, ex, ey, p.lp_d)
        cuts.append(L.cyl(ex, ey, p.lp_d, e_cmin - 0.5, e_tmax + 0.5))
        cuts.append(L.cyl(ex, ey, p.lp_flange_d + 0.2, e_cmin - 0.5, e_cmin + p.lp_recess))
        eyes.append((nm, ex, ey, e_cmin, e_tmin))
    # snap groove in the Top_Shell wall (tabs come up from the Bottom_Shell)
    u = p.snap_u
    cuts.append(snap_profile(C, p.skirt_w + u + p.snap_gclr, p.skirt_w - 0.3, p.z_bead, u + p.snap_gclr))
    top = L.cut(top, cuts)

    # pry notch at the split, at the feet (far from the antenna): right foot bottom
    i_max = int(np.argmax(C.xy(p.wall)[:, 1]))
    feet = [i for i in range(C.n) if C.xy(p.wall)[i, 1] > ob[3] - 2.0]
    xs = C.xy(p.wall)[:, 0]
    i_lug = min(feet, key=lambda i: abs(xs[i] - (min(xs[j] for j in feet) + max(xs[j] for j in feet)) / 2))
    i_notch = min(feet, key=lambda i: xs[i])
    (nx_, ny_), nn = C.at(p.wall, i_notch)
    top = L.cut(top, [L.rot_box(nx_, ny_, math.atan2(nn[1], nn[0]), 2 * p.notch_d, p.notch_w, -0.01, p.notch_h)])

    # ---------- Bottom_Shell (floor down) ----------
    h_cav = p.h_cav
    bot = L.solid1(C.prism(p.wall, p.z_bot + p.chamfer_bed, 0).fuse(
        C.frustum(p.wall - p.chamfer_bed, p.z_bot, p.wall, p.z_bot + p.chamfer_bed)))   # 45 deg bed chamfer
    bot = L.cut(bot, [C.prism(0, -h_cav, 0.01),
                      C.ring(p.groove_off, p.groove_off + p.groove_w, -p.groove_d, 0.01)])
    # snap tabs: skirt ring standing up, with the bead on its outside
    skirt = C.ring(0, p.skirt_w, -0.3, p.skirt_len)
    bead = snap_profile(C, p.skirt_w + u, p.skirt_w - 0.7, p.z_bead, u)
    sk = skirt.fuse(bead)
    n_t = int(p.n_tabs)
    Ltot = C.n
    avoid = [i_notch, i_lug]
    idx = []
    for k in range(n_t):
        i = int(round((k + 0.5) * Ltot / n_t)) % Ltot
        for _ in range(Ltot):
            if all(min(abs(i - a), Ltot - abs(i - a)) * outer.exterior.length / Ltot > p.tab_w / 2 + 6 for a in avoid):
                break
            i = (i + 1) % Ltot
        idx.append(i)
    wins = []
    for i in idx:
        (x, y), nv = C.at(p.skirt_w / 2, i)
        wins.append(L.rot_box(x, y, math.atan2(nv[1], nv[0]), 2 * (p.skirt_w + u) + 2, p.tab_w, -0.31,
                              p.skirt_len + 0.5))
    tabs = sk.common(Part.makeCompound(wins))
    log('Snap tabs: %d (%d solids)' % (n_t, len(tabs.Solids)))
    bot = L.fuse(bot, tabs.Solids)
    # lug, posts, cell press rib
    (lx, ly), ln = C.at(p.wall, i_lug)
    la = math.atan2(ln[1], ln[0])
    lc = (lx + ln[0] * (p.lug_len - p.lug_w / 2), ly + ln[1] * (p.lug_len - p.lug_w / 2))
    s0 = (lx - ln[0] * p.wall / 2, ly - ln[1] * p.wall / 2)
    lug = L.rot_box((s0[0] + lc[0]) / 2, (s0[1] + lc[1]) / 2, la, math.hypot(lc[0] - s0[0], lc[1] - s0[1]),
                    p.lug_w, p.z_bot, p.z_bot + p.lug_t)
    lug = lug.fuse(L.cyl(lc[0], lc[1], p.lug_w, p.z_bot, p.z_bot + p.lug_t))
    bot = L.fuse(bot, [lug] + [L.cyl(x, y, p.boss_od_b, -h_cav - 0.01, 0) for x, y in HOLES] +
                 [L.tube(0, p.cell_y, p.rib_d, p.rib_d - 2 * p.rib_w, -h_cav - 0.01, -p.cell_face + p.bt_press)])
    bot = L.fillet_edges(bot, p.boss_fillet, lambda e: L.circ_at(e, p.boss_od_b / 2, -h_cav), 'post root')
    bot = L.cut(bot, [L.cyl(lc[0], lc[1], p.lug_hole, p.z_bot - 0.01, p.z_bot + p.lug_t + 0.01)])

    # ---------- loose parts ----------
    parts = []
    for nm, ex, ey, e_c, e_t in eyes:
        lp = L.fuse(L.cyl(ex, ey, p.lp_d, p.led_top + p.lp_gap, e_t),
                    [L.cyl(ex, ey, p.lp_flange_d, e_c + p.lp_recess - p.lp_flange_t, e_c + p.lp_recess)])
        parts.append(('Light_Pipe_' + nm, lp))
        log('Light pipe %s at (%.2f, %.2f): rod Z %.2f..%.2f (%.2f mm), flange under the roof at Z %.2f'
            % (nm, ex, ey, p.led_top + p.lp_gap, e_t, e_t - p.led_top - p.lp_gap, e_c + p.lp_recess))
    fl_top = k_tmin - p.key_lip + p.dia_squeeze
    dia = L.fuse(L.cyl(kx, ky, p.dia_cap_d, p.sw_top + p.key_gap, k_tmin + p.dia_proud), [
        L.tube(kx, ky, p.key_hole_d, p.dia_cap_d - 0.02, fl_top - p.dia_web_t, fl_top),
        L.tube(kx, ky, p.dia_flange_d, p.key_hole_d - 0.02, fl_top - p.dia_flange_t, fl_top)])
    ret_t = (k_tmin - p.key_lip - p.dia_flange_t + p.dia_squeeze) - z_pad
    ret = L.tube(kx, ky, p.key_cb_d, p.ret_id, z_pad, z_pad + ret_t)
    parts += [('Button_Diaphragm', dia), ('Button_Retainer', ret)]
    log('Nose key at (%.2f, %.2f): roof top Z %.2f, pad from Z %.2f (%.1f mm), plunger %.2f long from Z %.2f '
        '(SW1 top %.2f), retainer %.2f thick' % (kx, ky, k_tmin, z_pad, p.key_pad, k_tmin + p.dia_proud - p.sw_top -
                                                 p.key_gap, p.sw_top + p.key_gap, p.sw_top, ret_t))
    log('Piezo: ceiling over BZ1 at Z %.2f, rib %.2f mm tall, window skin %.1f mm' % (bz_c, bz_c - p.bz_top, p.snd_skin))
    log('Motor: top at Z %.2f (pocket %.1f into the ceiling at Z %.2f), bottom Z %.2f'
        % (m_top, p.motor_recess, mc_min, m_top - p.motor_t))

    # ---------- document ----------
    grp, pcb_objs = L.import_pcb(doc, PCB_STEP)
    for nm, f in list(pcb_objs):
        if nm in hw['moved_from_buzzer_pcb_mm'] and nm != 'D3':
            dx, dy = hw['moved_from_buzzer_pcb_mm'][nm]
            sh = f.Shape.copy()
            sh.translate(V(dx, dy, 0))
            f.Shape = sh
        if nm == 'D3':
            doc.removeObject(f.Name)
            pcb_objs.remove((nm, f))
        if nm == 'Board':
            f.Shape = face_of(board, 0).extrude(V(0, 0, p.pcb_t)).cut(
                Part.makeCompound([L.cyl(x, y, 2.2, -1, 2) for x, y in HOLES]))
            f.Label = 'Board'
    ref_extra = [('D3_LED_0603', L.box(p.eye_l_x - 0.8, p.eye_l_y - 0.4, p.eye_l_x + 0.8, p.eye_l_y + 0.4, p.pcb_t, p.led_top)),
                 ('D4_LED_0603', L.box(p.eye_r_x - 0.8, p.eye_r_y - 0.4, p.eye_r_x + 0.8, p.eye_r_y + 0.4, p.pcb_t, p.led_top)),
                 ('CR2450N_cell', L.cyl(0, p.cell_y, p.cell_d, -p.cell_face, -p.cell_face + p.cell_t)),
                 ('Motor_10x2.7', L.cyl(p.motor_x, p.motor_y, p.motor_d, m_top - p.motor_t, m_top))]
    for nm, sh in ref_extra:
        f = doc.addObject('Part::Feature', nm)
        f.Shape = sh
        grp.addObject(f)
        pcb_objs.append((nm, f))
    objs = {}
    for nm, sh in [('Top_Shell', top), ('Bottom_Shell', bot)] + parts:
        f = doc.addObject('Part::Feature', nm)
        f.Label = nm
        f.Shape = sh
        objs[nm] = f
    doc.recompute()

    # ---------- checks ----------
    for nm, f in objs.items():
        sh = f.Shape
        bb = sh.BoundBox
        log('%s: %d solid(s), valid %s, volume %.1f mm3, bbox X %.2f..%.2f  Y %.2f..%.2f  Z %.2f..%.2f'
            % (nm, len(sh.Solids), sh.isValid(), sh.Volume, bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax))
        if len(sh.Solids) != 1 or not sh.isValid():
            log('  FAIL: %s must be one valid solid' % nm)
    log('Overall %.1f x %.1f x %.2f mm (Z %.2f..%.2f), %.1f mm long with the lug'
        % (ob[2] - ob[0], ob[3] - ob[1], z_hi - p.z_bot, p.z_bot, z_hi,
           objs['Bottom_Shell'].Shape.BoundBox.YLength))
    perim = C.length(p.oring_off)
    cs = p.oring_cs
    oid = round(perim / math.pi / 1.025 - cs)
    stretch = perim / (math.pi * (oid + cs)) - 1
    log('O-ring: groove centre-line %.1f mm -> %d x %.1f mm (ID x CS), stretch %.1f %%, squeeze %.0f %%, fill %.0f %%'
        % (perim, oid, cs, stretch * 100, (1 - p.groove_d / cs) * 100,
           math.pi * cs ** 2 / 4 / (p.groove_w * p.groove_d) * 100))
    E, mu = 2000.0, 0.3
    tt, w, Lb, dl = p.skirt_w, p.tab_w, p.z_bead, p.snap_u - p.snap_clr
    Pf = 3 * E * (w * tt ** 3 / 12) * dl / Lb ** 3
    t30 = math.tan(math.radians(30))
    ins, rt = Pf * (t30 + mu) / (1 - mu * t30), Pf * (1 + mu) / (1 - mu)
    log('Snap: %d tabs, per tab %.1f N push-on, %.1f N pull-off; all %.0f N / %.0f N; O-ring load %.0f-%.0f N, '
        'margin %.1f-%.1fx' % (n_t, ins, rt, n_t * ins, n_t * rt, perim * 0.3, perim * 0.6,
                               n_t * rt / (perim * 0.6), n_t * rt / (perim * 0.3)))
    iss_b = L.print_check(objs['Bottom_Shell'].Shape, (0, 0, -1), p.z_bot, 'Bottom_Shell')
    log('Print check Bottom_Shell (floor down, no supports): %d' % len(iss_b))
    for x in iss_b:
        log('  ' + x)
    iss_t = L.print_check(objs['Top_Shell'].Shape, (0, 0, -1), 0.0, 'Top_Shell')
    area = sum(float(x.split('area ')[1].split(' ')[0]) for x in iss_t)
    log('Print check Top_Shell (opening down): %d down-facing faces, %.0f mm2 in all (ceiling, bosses: supports)'
        % (len(iss_t), area))
    pcb = [(nm, f.Shape) for nm, f in pcb_objs]
    loose = [(nm, objs[nm].Shape) for nm, _ in parts]
    T = [('Top_Shell', objs['Top_Shell'].Shape)]
    B = [('Bottom_Shell', objs['Bottom_Shell'].Shape)]
    L.interference(T, pcb + loose, 'Top_Shell vs PCB/parts')
    L.interference(B, pcb + loose, 'Bottom_Shell vs PCB/parts')
    L.interference(T, B, 'Top_Shell vs Bottom_Shell')
    L.interference(loose, pcb, 'loose parts vs PCB')
    for nm, sh in loose:
        log('Closest to %s: %s' % (nm, L.nearest(sh, pcb + T, 5)))

    doc.saveAs(FCSTD)
    log('Saved %s (%.1f MB)' % (FCSTD, os.path.getsize(FCSTD) / 1e6))
    for nm in objs:
        L.export(objs[nm], OUT)
    L.pictures(doc, os.path.join(OUT, 'buzzer_cat_enclosure'))
    log('Done in %.0f s' % (time.time() - t0))
    with open(os.path.join(OUT, 'buzzer_cat_enclosure_build.log'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(L.LOGS) + '\n')


build()
