"""Shared Fusion builder for the BLEash Tag and Buzzer enclosures (watertight v2).

Imported by tag_enclosure.py and buzzer_enclosure.py, which run inside Fusion through
the ClaudeRunner add-in. Set `encl_lib.app = app` before calling build().

Concept (both enclosures, all dimensions are Fusion user parameters in mm):
- Split at the PCB bottom face (Z = 0). Top_Shell prints roof down, Bottom_Shell floor down.
- Seal: a standard O-ring (1.0 mm cord) in a face-seal groove in the Bottom_Shell rim.
  The Top_Shell wall lands on the rim (hard stop), so the squeeze is set by the groove depth.
- Closure: snap tabs hang down from the Top_Shell inside the Bottom_Shell wall. Each tab has
  a bead (30 deg lead-in, 45 deg release face) that clicks into a groove all round the
  Bottom_Shell wall. A pry notch at the split opens it again. No screws, no holes in floor.
- The PCB is clamped between Top_Shell bosses (with locating pins in the PCB holes) and
  Bottom_Shell posts.
- LED: a 3 mm light pipe pressed into a through-hole, flange on the inside, glued.

Coordinates: board centre (0,0), PCB bottom face Z = 0, component side +Z.
"""
import math
import os
import traceback

import adsk.core
import adsk.fusion

app = None
LOGS = []

# shared parameters: name, expression, comment (mm)
COMMON_PARAMS = [
    ('gap', '0.3 mm', 'PCB edge to Top_Shell inner wall'),
    ('floor_t', '1.2 mm', 'bottom floor thickness'),
    ('chamfer_bed', '0.6 mm', '45 deg chamfer on bed-facing outer edges'),
    ('fillet_split', '0.5 mm', 'fillet on outer edges at the split line'),
    ('ledge_w', '0.8 mm', 'Top_Shell ledge pressing on the PCB edge'),
    # ---- snap-fit ----
    ('skirt_w', '0.8 mm', 'snap tab thickness (hangs down from the Top_Shell)'),
    ('snap_clr', '0.1 mm', 'tab to Bottom_Shell inner wall clearance'),
    ('top_w', '2.2 mm', 'Top_Shell wall outside the tabs (lands on the O-ring rim)'),
    ('skirt_len', '4.5 mm', 'snap tab length below the split'),
    ('snap_u', '0.4 mm', 'bead height on the tab (engagement = snap_u - snap_clr)'),
    ('snap_gclr', '0.05 mm', 'extra depth of the wall groove beyond the bead'),
    ('snap_tip', '0.2 mm', 'tab end below the bead lead-in'),
    ('tab_w', '10 mm', 'snap tab width'),
    # ---- O-ring face seal ----
    ('oring_cs', '1.0 mm', 'O-ring cross-section'),
    ('groove_w', '1.25 mm', 'O-ring groove width (fill about 80 %)'),
    ('groove_d', '0.78 mm', 'O-ring groove depth (22 % squeeze)'),
    ('groove_land', '0.25 mm', 'rim land between snap groove side and O-ring groove'),
    # ---- pry notch ----
    ('notch_w', '8 mm', 'pry notch width'),
    ('notch_h', '1.0 mm', 'pry notch height (in the Top_Shell, at the split)'),
    ('notch_d', '0.6 mm', 'pry notch depth'),
    # ---- PCB clamp ----
    ('boss_od', '4.5 mm', 'Top_Shell boss diameter'),
    ('boss_od_b', '6.0 mm', 'Bottom_Shell support post diameter'),
    ('boss_fillet', '0.5 mm', 'boss root fillet'),
    ('pin_d', '2.0 mm', 'locating pin into the 2.2 mm PCB hole'),
    ('pin_clr', '0.1 mm', 'pin end above the PCB bottom face'),
    # ---- battery ----
    ('bt_h', '7.51 mm', 'BT1 SMTU2450N-LF frame height below PCB'),
    ('bt_clr', '0.2 mm', 'gap from BT1 frame to floor'),
    ('cell_d', '24.5 mm', 'CR2450N diameter'),
    ('cell_t', '5.0 mm', 'CR2450N thickness'),
    ('cell_face', '6.08 mm', 'cell outer face below PCB bottom (BT1 contacts)'),
    ('rib_d', '18 mm', 'cell press rib outer diameter'),
    ('rib_w', '0.8 mm', 'cell press rib width'),
    ('bt_press', '0.2 mm', 'rib interference into the cell'),
    # ---- light pipe ----
    ('lp_d', '3.0 mm', 'light pipe diameter = roof hole (press fit)'),
    ('lp_flange_d', '4.5 mm', 'light pipe flange diameter (inside)'),
    ('lp_flange_t', '0.6 mm', 'light pipe flange thickness'),
    ('lp_recess', '0.3 mm', 'flange recess into the roof underside'),
    ('lp_gap', '0.3 mm', 'light pipe end above the LED'),
    # ---- derived ----
    ('wall', 'skirt_w + snap_clr + top_w', 'total wall at the split'),
    ('bot_in', 'skirt_w + snap_clr', 'Bottom_Shell inner wall offset from r_in'),
    ('groove_off', 'bot_in + groove_land', 'O-ring groove inner edge offset from r_in'),
    ('oring_off', 'groove_off + groove_w/2', 'O-ring groove centre-line offset from r_in'),
    ('z_roof', 'pcb_t + top_clear', 'roof underside Z'),
    ('z_top', 'z_roof + roof', 'top outer face Z'),
    ('h_cav', 'bt_h + bt_clr', 'floor inner face below PCB bottom'),
    ('h_bot', 'h_cav + floor_t', 'bottom outer face below PCB bottom'),
    ('z_bot', '-h_bot', 'bottom outer face Z'),
    ('z_bead', '-(skirt_len - snap_tip - snap_u/tan(30 deg))', 'Z of the bead crest'),
    ('led_top', 'pcb_t + led_h', 'LED top Z'),
]


def log(*a):
    s = ' '.join(str(x) for x in a)
    LOGS.append(s)
    print(s)


def VI(expr):
    return adsk.core.ValueInput.createByString(expr)


def P3(x, y, z=0.0):
    return adsk.core.Point3D.create(x, y, z)


def strip_sign(expr):
    return expr[1:] if expr.startswith('-') else expr


NEW = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
JOIN = adsk.fusion.FeatureOperations.JoinFeatureOperation
CUT = adsk.fusion.FeatureOperations.CutFeatureOperation
INTERSECT = adsk.fusion.FeatureOperations.IntersectFeatureOperation


class Builder:
    def __init__(self, design):
        self.d = design
        self.um = design.unitsManager

    def ev(self, expr):
        return self.um.evaluateExpression(expr, 'mm')  # -> cm

    def sketch(self, comp, name):
        sk = comp.sketches.add(comp.xYConstructionPlane)
        sk.name = name
        return sk

    def dia(self, sk, c, expr, label):
        try:
            r = c.radius
            p = c.centerSketchPoint.geometry
            sk.sketchDimensions.addDiameterDimension(c, P3(p.x + r, p.y + r)).parameter.expression = expr
        except Exception as e:
            log('  dim warn', label, 'dia:', e)

    def circle(self, sk, cx, cy, d, label):
        x, y, r = self.ev(cx), self.ev(cy), self.ev(d) / 2
        c = sk.sketchCurves.sketchCircles.addByCenterRadius(P3(x, y), r)
        self.dia(sk, c, d, label)
        self.place(sk, c.centerSketchPoint, cx, cy, label)
        return c

    def conc(self, sk, cx, cy, d_out, d_in, label):
        c0 = self.circle(sk, cx, cy, d_out, label + ' out')
        c1 = sk.sketchCurves.sketchCircles.addByCenterRadius(c0.centerSketchPoint, self.ev(d_in) / 2)
        self.dia(sk, c1, d_in, label + ' in')
        return c0, c1

    def place(self, sk, pt, cx, cy, label):
        gc, sd = sk.geometricConstraints, sk.sketchDimensions
        x, y = self.ev(cx), self.ev(cy)
        # distance dimensions are unsigned: wrap expressions that evaluate negative in abs()
        if x < 0 and not cx.startswith('-'):
            cx = 'abs(%s)' % cx
        if y < 0 and not cy.startswith('-'):
            cy = 'abs(%s)' % cy
        H = adsk.fusion.DimensionOrientations.HorizontalDimensionOrientation
        V = adsk.fusion.DimensionOrientations.VerticalDimensionOrientation
        try:
            if abs(x) < 1e-9 and abs(y) < 1e-9:
                gc.addCoincident(pt, sk.originPoint)
                return
            if abs(x) < 1e-9:
                gc.addVerticalPoints(sk.originPoint, pt)
            else:
                sd.addDistanceDimension(sk.originPoint, pt, H, P3(x / 2, y + 0.3)).parameter.expression = strip_sign(cx)
            if abs(y) < 1e-9:
                gc.addHorizontalPoints(sk.originPoint, pt)
            else:
                sd.addDistanceDimension(sk.originPoint, pt, V, P3(x + 0.3, y / 2)).parameter.expression = strip_sign(cy)
        except Exception as e:
            log('  dim warn', label, 'pos:', e)

    def axes(self, sk):
        ln = sk.sketchCurves.sketchLines
        gc = sk.geometricConstraints
        xl = ln.addByTwoPoints(sk.originPoint, P3(0.5, 0))
        yl = ln.addByTwoPoints(sk.originPoint, P3(0, 0.5))
        for l in (xl, yl):
            l.isConstruction = True
        gc.addHorizontal(xl)
        gc.addVertical(yl)
        return xl, yl

    def holes4(self, sk, d, label):
        """4 circles at (+-hole_x, +-hole_y): one dimensioned, three by symmetry."""
        xl, yl = self.axes(sk)
        hx, hy, r = self.ev('hole_x'), self.ev('hole_y'), self.ev(d) / 2
        sc = sk.sketchCurves.sketchCircles
        gc = sk.geometricConstraints
        c0 = self.circle(sk, 'hole_x', 'hole_y', d, label + ' ++')
        c1 = sc.addByCenterRadius(P3(hx, -hy), r)
        c2 = sc.addByCenterRadius(P3(-hx, hy), r)
        c3 = sc.addByCenterRadius(P3(-hx, -hy), r)
        for a, bb, line, nm in ((c0, c1, xl, '+-'), (c0, c2, yl, '-+'), (c2, c3, xl, '--')):
            try:
                gc.addSymmetry(a.centerSketchPoint, bb.centerSketchPoint, line)
            except Exception as e:
                log('  sym warn', label, nm, e)
        for c, nm in ((c1, '+-'), (c2, '-+'), (c3, '--')):
            self.dia(sk, c, d, label + ' ' + nm)
        return [c0, c1, c2, c3]

    def extrude(self, comp, profiles, start, dist, op, negative=False, bodies=None, name=None, taper=None):
        col = adsk.core.ObjectCollection.create()
        for p in (profiles if isinstance(profiles, (list, tuple)) else [profiles]):
            col.add(p)
        ef = comp.features.extrudeFeatures
        inp = ef.createInput(col, op)
        if start:
            inp.startExtent = adsk.fusion.OffsetStartDefinition.create(VI(start))
        dirn = (adsk.fusion.ExtentDirections.NegativeExtentDirection if negative
                else adsk.fusion.ExtentDirections.PositiveExtentDirection)
        if taper:
            inp.setOneSideExtent(adsk.fusion.DistanceExtentDefinition.create(VI(dist)), dirn, VI(taper))
        else:
            inp.setOneSideExtent(adsk.fusion.DistanceExtentDefinition.create(VI(dist)), dirn)
        if bodies:
            inp.participantBodies = list(bodies)
        f = ef.add(inp)
        if name:
            f.name = name
        return f


def loops(sk, n):
    return [p for p in sk.profiles if p.profileLoops.count == n]


def all_profiles(sk):
    return [p for p in sk.profiles]


def circ_edges(body, r, z, tol=0.002):
    col = adsk.core.ObjectCollection.create()
    for e in body.edges:
        g = e.geometry
        if isinstance(g, (adsk.core.Circle3D, adsk.core.Arc3D)) and abs(g.radius - r) < tol \
                and abs(g.center.z - z) < tol:
            col.add(e)
    return col


def fillet(comp, edges, expr, name):
    if edges.count == 0:
        log('  fillet', name, ': no edges found')
        return
    try:
        ff = comp.features.filletFeatures
        inp = ff.createInput()
        try:
            inp.edgeSetInputs.addConstantRadiusEdgeSet(edges, VI(expr), False)
        except Exception:
            inp.addConstantRadiusEdgeSet(edges, VI(expr), False)
        ff.add(inp).name = name
    except Exception as e:
        log('  fillet FAILED', name, e)


def chamfer(comp, edges, expr, name):
    if edges.count == 0:
        log('  chamfer', name, ': no edges found')
        return
    cf = comp.features.chamferFeatures
    try:
        inp = cf.createInput2()
        inp.chamferEdgeSets.addEqualDistanceChamferEdgeSet(edges, VI(expr), False)
        cf.add(inp).name = name
    except Exception as e1:
        try:
            inp = cf.createInput(edges, False)
            inp.setToEqualDistance(VI(expr))
            cf.add(inp).name = name
        except Exception as e2:
            log('  chamfer FAILED', name, e1, '|', e2)


def combine(comp, target, tools, op, name):
    col = adsk.core.ObjectCollection.create()
    for t in tools:
        col.add(t)
    inp = comp.features.combineFeatures.createInput(target, col)
    inp.operation = op
    inp.isKeepToolBodies = False
    f = comp.features.combineFeatures.add(inp)
    f.name = name
    return f


def rect(sk, x0, y0, x1, y1):
    sk.sketchCurves.sketchLines.addTwoPointRectangle(P3(x0, y0), P3(x1, y1))


def rot_rect(sk, cx, cy, ang, l_rad, w_tan):
    """Rectangle centred at (cx, cy) (cm): l_rad along angle ang (rad), w_tan across it."""
    u = (math.cos(ang), math.sin(ang))
    v = (-u[1], u[0])
    pts = []
    for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        pts.append(P3(cx + su * u[0] * l_rad / 2 + sv * v[0] * w_tan / 2,
                      cy + su * u[1] * l_rad / 2 + sv * v[1] * w_tan / 2))
    ln = sk.sketchCurves.sketchLines
    for i in range(4):
        ln.addByTwoPoints(pts[i], pts[(i + 1) % 4])


# ---------------- outline shapes ----------------
def rrect(b, sk, w, h, r, label, ax):
    """Rounded rectangle centred on the origin, sides and radius driven by parameter expressions."""
    W, H, R = b.ev(w), b.ev(h), b.ev(r)
    rc = sk.sketchCurves.sketchLines.addTwoPointRectangle(P3(-W / 2, -H / 2), P3(W / 2, H / 2))
    lines = [rc.item(i) for i in range(rc.count)]
    arcs = []
    for i in range(4):
        l1, l2 = lines[i], lines[(i + 1) % 4]
        c = None
        for p1 in (l1.startSketchPoint, l1.endSketchPoint):
            for p2 in (l2.startSketchPoint, l2.endSketchPoint):
                if p1.geometry.distanceTo(p2.geometry) < 1e-6:
                    c = p1.geometry

        def near(l):
            s, e = l.startSketchPoint.geometry, l.endSketchPoint.geometry
            o = e if s.distanceTo(c) < 1e-6 else s
            return P3(c.x + (o.x - c.x) * 0.1, c.y + (o.y - c.y) * 0.1)
        try:
            arcs.append(sk.sketchCurves.sketchArcs.addFillet(l1, near(l1), l2, near(l2), R))
        except Exception as e:
            log('  rrect fillet warn', label, i, e)
    gc, sd = sk.geometricConstraints, sk.sketchDimensions
    xl, yl = ax
    vert = [l for l in lines if abs(l.startSketchPoint.geometry.x - l.endSketchPoint.geometry.x) < 1e-6]
    hor = [l for l in lines if l not in vert]
    try:
        gc.addSymmetry(vert[0], vert[1], yl)
        gc.addSymmetry(hor[0], hor[1], xl)
    except Exception as e:
        log('  rrect sym warn', label, e)
    try:
        sd.addOffsetDimension(vert[0], vert[1], P3(0, H / 2 + 0.3)).parameter.expression = w
        sd.addOffsetDimension(hor[0], hor[1], P3(W / 2 + 0.3, 0)).parameter.expression = h
    except Exception as e:
        log('  rrect dim warn', label, e)
    try:
        sd.addRadialDimension(arcs[0], P3(W / 2, H / 2)).parameter.expression = r
        for a in arcs[1:]:
            gc.addEqual(arcs[0], a)
    except Exception as e:
        log('  rrect radius warn', label, e)


def on_rr(x, y, W, H, R, tol=0.002):
    qx, qy = abs(x) - W / 2 + R, abs(y) - H / 2 + R
    d = math.hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0) - R
    return abs(d) < tol


class RoundShape:
    """Circle of radius r_in + offset."""
    def __init__(self, b):
        self.b = b

    def _c(self, sk, off, label, ref=None):
        b = self.b
        d = '2*(r_in + %s)' % off
        if ref is None:
            return b.circle(sk, '0', '0', d, label)
        c = sk.sketchCurves.sketchCircles.addByCenterRadius(ref.centerSketchPoint, b.ev(d) / 2)
        b.dia(sk, c, d, label)
        return c

    def ring(self, comp, name, a, c):
        sk = self.b.sketch(comp, name)
        c0 = self._c(sk, a, name + ' a')
        self._c(sk, c, name + ' b', c0)
        return sk

    def plate(self, comp, name, a):
        sk = self.b.sketch(comp, name)
        self._c(sk, a, name)
        return sk

    def edges(self, body, off, z):
        return circ_edges(body, self.b.ev('r_in + %s' % off), z)

    def max_x(self, off):
        return self.b.ev('r_in + %s' % off)

    def perimeter(self, off):
        return 2 * math.pi * self.b.ev('r_in + %s' % off)

    def size(self):
        return 'diameter %.2f mm' % (self.b.ev('2*(r_in + wall)') * 10)


class RRShape:
    """Rounded rectangle w_in x l_in, corner r_in, offset outward by `off`."""
    def __init__(self, b):
        self.b = b

    def dims(self, off):
        return ('w_in + 2*(%s)' % off, 'l_in + 2*(%s)' % off, 'r_in + %s' % off)

    def ring(self, comp, name, a, c):
        sk = self.b.sketch(comp, name)
        ax = self.b.axes(sk)
        rrect(self.b, sk, *self.dims(a), label=name + ' a', ax=ax)
        rrect(self.b, sk, *self.dims(c), label=name + ' b', ax=ax)
        return sk

    def plate(self, comp, name, a):
        sk = self.b.sketch(comp, name)
        rrect(self.b, sk, *self.dims(a), label=name, ax=self.b.axes(sk))
        return sk

    def edges(self, body, off, z, tol=0.002):
        W, H, R = [self.b.ev(e) for e in self.dims(off)]
        col = adsk.core.ObjectCollection.create()
        for e in body.edges:
            bb = e.boundingBox
            if abs(bb.minPoint.z - z) > tol or abs(bb.maxPoint.z - z) > tol:
                continue
            p = e.pointOnEdge
            if on_rr(p.x, p.y, W, H, R, tol):
                col.add(e)
        return col

    def max_x(self, off):
        return self.b.ev('w_in/2 + %s' % off)

    def perimeter(self, off):
        W, H, R = [self.b.ev(e) for e in self.dims(off)]
        return 2 * (W + H) - 8 * R + 2 * math.pi * R

    def size(self):
        return '%.2f x %.2f mm' % (self.b.ev('w_in + 2*wall') * 10, self.b.ev('l_in + 2*wall') * 10)


# ---------------- checks ----------------
def pcb_bodies(o_pcb):
    """Board, the cell, the motor and every part body that sticks out more than 0.25 mm."""
    out = []
    occs = [o_pcb] + list(o_pcb.component.allOccurrences)
    for occ in occs:
        try:
            ctx = occ if occ is o_pcb else occ.createForAssemblyContext(o_pcb)
        except Exception:
            ctx = occ
        for bd in ctx.bRepBodies:
            bb = bd.boundingBox
            if bb.maxPoint.z > 0.125 or bb.minPoint.z < -0.001 or bd.volume > 1.0:
                out.append((occ.name.split('~')[0] if occ is not o_pcb else bd.name, bd))
    return out


def print_check(body, down, bed_z, label, tol_deg=1.0):
    """Faces that face the bed more steeply than 45 deg (and are not on the bed)."""
    lim = math.cos(math.radians(45 - tol_deg))
    issues = []
    for f in body.faces:
        ok, n = f.evaluator.getNormalAtPoint(f.pointOnFace)
        if not ok:
            continue
        dot = n.x * down[0] + n.y * down[1] + n.z * down[2]
        if dot <= lim:
            continue
        bb = f.boundingBox
        on_bed = abs((bb.maxPoint.z if down[2] > 0 else bb.minPoint.z) - bed_z) < 1e-4 and \
            abs(bb.maxPoint.z - bb.minPoint.z) < 1e-4
        if on_bed:
            continue
        span = math.hypot(bb.maxPoint.x - bb.minPoint.x, bb.maxPoint.y - bb.minPoint.y) * 10
        h = abs((bb.minPoint.z if down[2] > 0 else bb.maxPoint.z) * 10 - bed_z * 10)
        kind = 'bridge' if dot > 0.999 else 'overhang'
        issues.append('%s %s: area %.2f mm2, span %.2f mm, %.2f mm above bed, angle %.0f deg from vertical'
                      % (label, kind, f.area * 100, span, h, math.degrees(math.acos(min(1, dot)))))
    return issues


def label_of(e, shells):
    ctx = e.assemblyContext
    if ctx is None:
        return e.name
    parts = ctx.fullPathName.split('+')
    if parts[0].split(':')[0] in shells:
        return e.name
    seg = parts[2] if len(parts) > 2 else parts[-1]
    return seg.split('~')[0] if '~' in seg else e.name


def interference(design, a_list, b_list, shells, title):
    """Interference between every body in a_list and every body in b_list."""
    col = adsk.core.ObjectCollection.create()
    for _, bd in a_list + b_list:
        col.add(bd)
    a_ids = set(id(bd) for _, bd in a_list)
    try:
        ii = design.createInterferenceInput(col)
        ii.areCoincidentFacesIncluded = False
        res = design.analyzeInterference(ii)
    except Exception:
        log('Interference %s failed:\n%s' % (title, traceback.format_exc()))
        return
    names_a = set(n for n, _ in a_list)
    names_b = set(n for n, _ in b_list)
    hits = []
    for r in res:
        l1, l2 = label_of(r.entityOne, shells), label_of(r.entityTwo, shells)
        if (l1 in names_a and l2 in names_b) or (l2 in names_a and l1 in names_b):
            if l1 == l2:
                continue
            hits.append((l1, l2, r))
    log('Interference %s: %d' % (title, len(hits)))
    for l1, l2, r in hits:
        bb = r.interferenceBody.boundingBox
        log('  %s <-> %s : %.3f mm3 at X %.1f..%.1f Y %.1f..%.1f Z %.2f..%.2f' % (
            l1, l2, r.interferenceBody.volume * 1000, bb.minPoint.x * 10, bb.maxPoint.x * 10,
            bb.minPoint.y * 10, bb.maxPoint.y * 10, bb.minPoint.z * 10, bb.maxPoint.z * 10))


def nearest(body, others, n=8):
    near = []
    for nm, bd in others:
        if bd is body:
            continue
        try:
            near.append((app.measureManager.measureMinimumDistance(body, bd).value * 10, nm))
        except Exception:
            pass
    near.sort()
    return ', '.join('%s %.2f mm' % (nm, d) for d, nm in near[:n])


# ---------------- features ----------------
def snap_bead(b, comp, shape, target, z_mid, inner_off, outer_off, name, op_target):
    """Ring with a 45 deg face above z_mid and a 30 deg lead-in below it, made as a new
    body and joined to / cut from target. Taper sign is checked against the bounding box."""
    sk = shape.ring(comp, name + '_sk', inner_off, outer_off)
    prof = loops(sk, 2)
    u = b.ev('%s - %s' % (outer_off, 'skirt_w')) * 10  # mm, crest beyond the tab face
    want = shape.max_x(outer_off)
    bodies = []
    for part, neg, dist, ang in (('release', False, '(%s) - (skirt_w)' % outer_off, 45),
                                 ('leadin', True, '((%s) - (skirt_w))/tan(30 deg)' % outer_off, 30)):
        f = None
        for sign in (1, -1):
            f = b.extrude(comp, prof, z_mid, dist, NEW, negative=neg, name='%s %s' % (name, part),
                          taper='%d deg' % (sign * ang))
            bx = f.bodies.item(0).boundingBox.maxPoint.x
            if bx <= want + 0.0005:
                break
            f.deleteMe()
            f = None
        if f is None:
            raise RuntimeError('taper sign check failed for ' + name)
        bodies.append(f.bodies.item(0))
    combine(comp, target, bodies, op_target, name)
    return u


def build_light_pipe(b, root, new_comp, top):
    """Through-hole and flange recess in the roof, plus the Light_Pipe part."""
    c = top.parentComponent
    sk = b.sketch(c, 'lp_hole')
    b.circle(sk, 'led_x', 'led_y', 'lp_d', 'lp hole')
    b.extrude(c, sk.profiles.item(0), 'z_roof', 'roof', CUT, bodies=[top], name='Light pipe hole')
    sk = b.sketch(c, 'lp_recess')
    b.circle(sk, 'led_x', 'led_y', 'lp_flange_d + 0.2 mm', 'lp recess')
    b.extrude(c, sk.profiles.item(0), 'z_roof', 'lp_recess', CUT, bodies=[top], name='Light pipe flange recess')

    o = new_comp('Light_Pipe')
    pc = o.component
    sk = b.sketch(pc, 'light_pipe')
    b.conc(sk, 'led_x', 'led_y', 'lp_flange_d', 'lp_d', 'lp')
    rod = [p for p in sk.profiles if p.profileLoops.count == 1][0]
    fl = loops(sk, 2)
    body = b.extrude(pc, rod, 'led_top + lp_gap', 'z_top - led_top - lp_gap', NEW, name='Light pipe rod').bodies.item(0)
    body.name = 'Light_Pipe'
    b.extrude(pc, fl, 'z_roof + lp_recess', 'lp_flange_t', JOIN, negative=True, name='Light pipe flange')
    log('Light pipe: rod %.1f x %.2f mm (Z %.2f..%.2f), flange %.1f x %.1f, %.2f mm above the LED'
        % (b.ev('lp_d') * 10, b.ev('z_top - led_top - lp_gap') * 10, b.ev('led_top + lp_gap') * 10,
           b.ev('z_top') * 10, b.ev('lp_flange_d') * 10, b.ev('lp_flange_t') * 10, b.ev('lp_gap') * 10))
    return o


def build(cfg):
    """cfg: dict with doc_name, out_dir, pcb_step, params, shape ('round'|'rr'), tabs(b) ->
    [(x_cm, y_cm, angle_rad)], notch(b) -> (x_cm, y_cm, angle_rad), lug(b, c) -> sketch,
    oring (id_mm text, id_mm value), pcb_extra(b, c), top_extra(b, c, top),
    parts(b, root, new_comp, top) -> [occ], prefix."""
    LOGS[:] = []
    out_dir = cfg['out_dir']
    if not os.path.isdir(out_dir):
        os.makedirs(out_dir)
    for d in list(app.documents):
        if d.name.startswith(cfg['doc_name']) and not d.isSaved:
            d.close(False)
    doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    try:
        doc.name = cfg['doc_name']
    except Exception as e:
        log('doc name warn:', e)
    design = adsk.fusion.Design.cast(app.activeProduct)
    design.designType = adsk.fusion.DesignTypes.ParametricDesignType
    root = design.rootComponent
    b = Builder(design)
    ev = b.ev

    up = design.userParameters
    params = cfg['params'] + COMMON_PARAMS
    todo = list(params)
    while todo:  # add in dependency order: retry the ones that refer to parameters not made yet
        left, err = [], None
        for n, expr, cmt in todo:
            try:
                up.add(n, VI(expr), 'mm', cmt)
            except Exception as e:
                left.append((n, expr, cmt))
                err = '%s: %s' % (n, e)
        if len(left) == len(todo):
            raise RuntimeError('parameters ' + err)
        todo = left
    log('Parameters created:', len(params))
    shape = RoundShape(b) if cfg['shape'] == 'round' else RRShape(b)

    def new_comp(name):
        occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
        occ.component.name = name
        return occ

    # ================= PCB_ref =================
    o_pcb = new_comp('PCB_ref')
    c = o_pcb.component
    im = app.importManager
    im.importToTarget(im.createSTEPImportOptions(cfg['pcb_step']), c)
    log('PCB STEP imported:', cfg['pcb_step'])
    sk = b.sketch(c, 'cr2450_cell')
    b.circle(sk, '0', 'cell_y', 'cell_d', 'cell')
    b.extrude(c, sk.profiles.item(0), '-(cell_face - cell_t)', 'cell_t', NEW, negative=True,
              name='CR2450N cell').bodies.item(0).name = 'CR2450N_cell'
    if cfg.get('pcb_extra'):
        cfg['pcb_extra'](b, c)

    # ================= Top_Shell (prints roof down) =================
    o_top = new_comp('Top_Shell')
    c = o_top.component
    sk = shape.ring(c, 'top_wall', '0', 'wall')
    top = b.extrude(c, loops(sk, 2), None, 'z_top', NEW, name='Top wall').bodies.item(0)
    top.name = 'Top_Shell'
    sk = shape.plate(c, 'top_roof', '0')
    b.extrude(c, sk.profiles.item(0), 'z_roof', 'roof', JOIN, name='Top roof')
    sk = shape.ring(c, 'top_ledge', '-ledge_w', '0')
    b.extrude(c, loops(sk, 2), 'pcb_t', 'top_clear', JOIN, name='Top ledge')

    sk = b.sketch(c, 'top_bosses')
    b.holes4(sk, 'boss_od', 'top boss')
    b.extrude(c, all_profiles(sk), 'pcb_t', 'top_clear', JOIN, name='Top bosses')
    fillet(c, circ_edges(top, ev('boss_od') / 2, ev('z_roof')), 'boss_fillet', 'Top boss root fillet')
    sk = b.sketch(c, 'top_pins')
    b.holes4(sk, 'pin_d', 'pin')
    b.extrude(c, all_profiles(sk), 'pcb_t', 'pcb_t - pin_clr', JOIN, negative=True, name='Locating pins')

    # snap tabs: skirt ring + bead as a separate body, trimmed to the tab windows, joined
    sk = shape.ring(c, 'snap_skirt', '0', 'skirt_w')
    skirt = b.extrude(c, loops(sk, 2), None, 'skirt_len', NEW, negative=True, name='Snap skirt').bodies.item(0)
    skirt.name = 'snap_skirt'
    snap_bead(b, c, shape, skirt, 'z_bead', 'skirt_w - 0.7 mm', 'skirt_w + snap_u', 'Snap bead', JOIN)
    sk = b.sketch(c, 'snap_tabs')
    tabs = cfg['tabs'](b)
    for x, y, ang in tabs:
        rot_rect(sk, x, y, ang, ev('skirt_w + snap_u') * 2 + 0.2, ev('tab_w'))
    b.extrude(c, all_profiles(sk), None, 'skirt_len', INTERSECT, negative=True, bodies=[skirt], name='Snap tab windows')
    tab_bodies = [bd for bd in c.bRepBodies if bd.name != 'Top_Shell']
    for bd in c.bRepBodies:
        bb = bd.boundingBox
        log('  body %s vol %.2f Z %.2f..%.2f X %.2f..%.2f' % (bd.name, bd.volume * 1000, bb.minPoint.z * 10,
                                                        bb.maxPoint.z * 10, bb.minPoint.x * 10, bb.maxPoint.x * 10))
    combine(c, top, tab_bodies, JOIN, 'Join snap tabs')

    if cfg.get('top_extra'):
        cfg['top_extra'](b, c, top)

    chamfer(c, shape.edges(top, 'wall', ev('z_top')), 'chamfer_bed', 'Top bed chamfer')
    fillet(c, shape.edges(top, 'wall', 0.0), 'fillet_split', 'Top split fillet')
    sk = b.sketch(c, 'pry_notch')
    nx, ny, na = cfg['notch'](b)
    rot_rect(sk, nx, ny, na, ev('2*notch_d'), ev('notch_w'))
    b.extrude(c, all_profiles(sk), None, 'notch_h', CUT, bodies=[top], name='Pry notch')

    # ================= Bottom_Shell (prints floor down) =================
    o_bot = new_comp('Bottom_Shell')
    c = o_bot.component
    sk = shape.ring(c, 'bot_wall', 'bot_in', 'wall')
    bot = b.extrude(c, loops(sk, 2), None, 'h_bot', NEW, negative=True, name='Bottom wall').bodies.item(0)
    bot.name = 'Bottom_Shell'
    sk = shape.plate(c, 'bot_floor', 'bot_in')
    b.extrude(c, sk.profiles.item(0), '-h_cav', 'floor_t', JOIN, negative=True, name='Bottom floor')

    sk = shape.ring(c, 'oring_groove', 'groove_off', 'groove_off + groove_w')
    b.extrude(c, loops(sk, 2), None, 'groove_d', CUT, negative=True, bodies=[bot], name='O-ring groove')

    # snap groove all round the inner wall (same profile as the bead, snap_gclr deeper)
    snap_bead(b, c, shape, bot, 'z_bead', 'skirt_w - 0.7 mm', 'skirt_w + snap_u + snap_gclr', 'Snap groove', CUT)

    sk = cfg['lug'](b, c)
    b.extrude(c, all_profiles(sk), 'z_bot', 'lug_t', JOIN, name='Lug')

    sk = b.sketch(c, 'bot_posts')
    b.holes4(sk, 'boss_od_b', 'post')
    b.extrude(c, all_profiles(sk), '-h_cav', 'h_cav', JOIN, name='PCB support posts')
    fillet(c, circ_edges(bot, ev('boss_od_b') / 2, -ev('h_cav')), 'boss_fillet', 'Post root fillet')

    sk = b.sketch(c, 'press_rib')
    b.conc(sk, '0', 'cell_y', 'rib_d', 'rib_d - 2*rib_w', 'rib')
    b.extrude(c, loops(sk, 2), '-h_cav', 'h_cav - cell_face + bt_press', JOIN, name='Cell press rib')

    sk = b.sketch(c, 'lug_hole')
    b.circle(sk, cfg['lug_hole_xy'][0], cfg['lug_hole_xy'][1], 'lug_hole', 'lug hole')
    b.extrude(c, sk.profiles.item(0), 'z_bot', 'lug_t', CUT, bodies=[bot], name='Lug hole')

    chamfer(c, shape.edges(bot, 'wall', ev('z_bot')), 'chamfer_bed', 'Bottom bed chamfer')
    fillet(c, shape.edges(bot, 'wall', 0.0), 'fillet_split', 'Bottom split fillet')

    # ================= loose parts =================
    o_lp = build_light_pipe(b, root, new_comp, top)
    part_occs = [o_lp] + (cfg['parts'](b, root, new_comp, top) if cfg.get('parts') else [])

    # ================= checks =================
    def mm(v):
        return v * 10

    bad = [t.name for t in design.timeline
           if t.healthState != adsk.fusion.FeatureHealthStates.HealthyFeatureHealthState]
    log('Timeline features:', design.timeline.count, ' unhealthy:', bad or 'none')
    for occ in [o_top, o_bot] + part_occs:
        for bd in occ.bRepBodies:
            bb = bd.boundingBox
            log('%s/%s: volume %.1f mm3, bbox X %.2f..%.2f  Y %.2f..%.2f  Z %.2f..%.2f' % (
                occ.component.name, bd.name, bd.volume * 1000, mm(bb.minPoint.x), mm(bb.maxPoint.x),
                mm(bb.minPoint.y), mm(bb.maxPoint.y), mm(bb.minPoint.z), mm(bb.maxPoint.z)))
    log('Outer %s, height %.2f mm (Z %.2f..%.2f)' % (shape.size(), mm(ev('z_top - z_bot')), mm(ev('z_bot')), mm(ev('z_top'))))

    # seal and snap numbers
    perim = shape.perimeter('oring_off') * 10
    oid = cfg['oring'][1]
    cs = mm(ev('oring_cs'))
    stretch = perim / (math.pi * (oid + cs)) - 1
    squeeze = 1 - ev('groove_d') / ev('oring_cs')
    fill = math.pi * cs ** 2 / 4 / (mm(ev('groove_w')) * mm(ev('groove_d')))
    log('O-ring %s: groove centre-line %.1f mm, stretch %.1f %%, squeeze %.0f %%, groove fill %.0f %%'
        % (cfg['oring'][0], perim, stretch * 100, squeeze * 100, fill * 100))
    E, mu = 2000.0, 0.3
    t, w, L = mm(ev('skirt_w')), mm(ev('tab_w')), -mm(ev('z_bead'))
    dlt = mm(ev('snap_u - snap_clr'))
    P = 3 * E * (w * t ** 3 / 12) * dlt / L ** 3
    t30, t45 = math.tan(math.radians(30)), 1.0
    ins = P * (t30 + mu) / (1 - mu * t30)
    ret = P * (t45 + mu) / (1 - mu * t45)
    strain = 1.5 * t * dlt / L ** 2
    n = len(tabs)
    log('Snap: %d tabs %.1f wide x %.1f thick, bead crest %.2f below the split, engagement %.2f mm; per tab '
        'deflection force %.1f N, push-on %.1f N, pull-off %.1f N (PETG E 2 GPa, mu 0.3), strain %.1f %%; '
        'all tabs: push-on %.0f N, pull-off %.0f N' % (n, w, t, L, dlt, P, ins, ret, strain * 100, n * ins, n * ret))
    log('O-ring load estimate at 22 %% squeeze, 70 Shore A: %.0f-%.0f N (0.3-0.6 N/mm); pull-off margin %.1f-%.1fx'
        % (perim * 0.3, perim * 0.6, n * ret / (perim * 0.6), n * ret / (perim * 0.3)))

    issues = print_check(top, (0, 0, 1), ev('z_top'), 'Top_Shell') + \
        print_check(bot, (0, 0, -1), ev('z_bot'), 'Bottom_Shell')
    log('Print check (faces steeper than 45 deg toward the bed, not on the bed):', len(issues))
    for s in issues:
        log('  ' + s)

    shells = ('Top_Shell', 'Bottom_Shell')
    pcb = pcb_bodies(o_pcb)
    extra = [(occ.component.name, bd) for occ in part_occs for bd in occ.bRepBodies]
    log('PCB bodies checked:', len(pcb))
    top_b = [('Top_Shell', o_top.bRepBodies.item(0))]
    bot_b = [('Bottom_Shell', o_bot.bRepBodies.item(0))]
    interference(design, top_b, pcb + extra, shells, 'Top_Shell vs PCB/parts')
    interference(design, bot_b, pcb + extra, shells, 'Bottom_Shell vs PCB/parts')
    interference(design, top_b, bot_b, shells, 'Top_Shell vs Bottom_Shell')
    if extra:
        interference(design, extra, pcb, shells, 'loose parts vs PCB')
    log('Closest to Top_Shell: ' + nearest(top_b[0][1], pcb + extra))
    log('Closest to Bottom_Shell: ' + nearest(bot_b[0][1], pcb + extra + top_b))
    for nm, bd in extra:
        log('Closest to %s: %s' % (nm, nearest(bd, pcb + top_b, 5)))
    if cfg.get('report'):
        cfg['report'](b, pcb, nearest)

    # ================= exports =================
    em = design.exportManager
    for occ in [o_top, o_bot] + part_occs:
        n_ = occ.component.name
        try:
            em.execute(em.createSTEPExportOptions(os.path.join(out_dir, n_ + '.step'), occ.component))
            so = em.createSTLExportOptions(occ, os.path.join(out_dir, n_ + '.stl'))
            so.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
            so.sendToPrintUtility = False
            em.execute(so)
            log('Exported', n_, 'STEP + STL')
        except Exception:
            log('Export failed for', n_, '\n' + traceback.format_exc())

    # ================= screenshots =================
    try:
        shots(cfg['prefix'], out_dir, o_pcb, o_top, o_bot, part_occs)
        log('Screenshots saved')
    except Exception:
        log('Screenshot failed:\n' + traceback.format_exc())
    log('Document (unsaved):', doc.name)
    return LOGS


def shots(prefix, out_dir, o_pcb, o_top, o_bot, parts):
    vp = app.activeViewport
    V = adsk.core.ViewOrientations
    allocc = [o_pcb, o_top, o_bot] + parts
    for o in allocc:
        o.component.isSketchFolderLightBulbOn = False

    def settle():
        for _ in range(5):
            adsk.doEvents()
            vp.refresh()

    def shot(orient, fname):
        cam = vp.camera
        cam.viewOrientation = orient
        cam.isFitView = True
        vp.camera = cam
        settle()
        vp.fit()
        settle()
        vp.saveAsImageFile(os.path.join(out_dir, fname), 1600, 1200)

    def move(o, dz):
        m = adsk.core.Matrix3D.create()
        m.translation = adsk.core.Vector3D.create(0, 0, dz)
        o.transform2 = m

    shot(V.IsoTopRightViewOrientation, prefix + '.png')
    shot(V.TopViewOrientation, prefix + '_top.png')
    shot(V.IsoBottomLeftViewOrientation, prefix + '_bottom.png')
    move(o_bot, -1.6)
    move(o_top, 1.6)
    for o in parts:
        move(o, 0.8)
    shot(V.IsoTopRightViewOrientation, prefix + '_exploded.png')
    o_top.isLightBulbOn = False
    shot(V.IsoTopRightViewOrientation, prefix + '_open.png')
    o_top.isLightBulbOn = True
    for o in allocc:
        o.isLightBulbOn = (o is o_top)
    shot(V.IsoBottomRightViewOrientation, prefix + '_top_shell_inside.png')
    for o in allocc:
        o.isLightBulbOn = (o is o_bot)
    shot(V.IsoTopRightViewOrientation, prefix + '_bottom_shell_inside.png')
    for o in allocc:
        o.isLightBulbOn = True
        o.transform2 = adsk.core.Matrix3D.create()
    settle()
