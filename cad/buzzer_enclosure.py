"""BLEash Buzzer enclosure - parametric Fusion model (v1, FDM-printable).

Run inside Fusion through the ClaudeRunner add-in (copy into Mech/fusion/queue),
which provides `app`, `ui`, `adsk` and `LOG`. All dimensions are Fusion user
parameters (mm); edit them in Modify > Change Parameters and the timeline rebuilds.
The key slot, lead groove and lanyard lug rectangles are placed from the
parameter values when the script runs: re-run the script after moving them.

Coordinates: board centre (0,0), 30 x 50 mm board along Y, PCB bottom face Z=0,
component side +Z, CR2450 holder on -Z. Antenna AE1 at the -Y end (0,-23.25),
button/LED/piezo at the +Y end, lanyard lug on +Y.

Print orientation (no supports): Top_Shell roof down, Bottom_Shell floor down.
"""
import math
import os
import traceback

import adsk.core
import adsk.fusion

OUT_DIR = r'C:\Users\User\Documents\Claude\BLEash\Mech\cad\buzzer'
DOC_NAME = 'BLEash_Buzzer_Enclosure'
PCB_STEP = r'C:\Users\User\Documents\Claude\BLEash\Mech\cad\pcb\Buzzer_PCB.step'

# name, expression, comment  (all mm)
PARAMS = [
    # ---- board (from Buzzer_PCB.step, 2026-12-13) ----
    ('pcb_w', '30 mm', 'Buzzer PCB width (X)'),
    ('pcb_l', '50 mm', 'Buzzer PCB length (Y)'),
    ('pcb_r', '5 mm', 'PCB corner radius'),
    ('pcb_t', '1.0 mm', 'PCB thickness'),
    ('hole_x', '11.81 mm', 'mounting hole X offset (H1-H4, M2)'),
    ('hole_y', '21.79 mm', 'mounting hole Y offset'),
    ('bt_h', '7.51 mm', 'BT1 SMTU2450N-LF frame height below PCB'),
    ('bt_clr', '0.2 mm', 'gap from BT1 frame to Bottom_Shell floor'),
    ('cell_d', '24.5 mm', 'CR2450N diameter'),
    ('cell_t', '5.0 mm', 'CR2450N thickness'),
    ('cell_face', '6.08 mm', 'cell outer face below PCB bottom (BT1 contacts, as on the Tag)'),
    ('cell_y', '5.08 mm', 'cell / BT1 centre Y'),
    ('bz_h', '3.02 mm', 'BZ1 PKLCS1212E4001 height above PCB'),
    ('bz_y', '6.73 mm', 'BZ1 centre Y (X = 0)'),
    ('sw_h', '2.38 mm', 'SW1 PTS810 actuator top above PCB'),
    ('sw_x', '-0.12 mm', 'SW1 actuator X'),
    ('sw_y', '17.40 mm', 'SW1 actuator Y'),
    ('led_x', '7.49 mm', 'D3 LED X'),
    ('led_y', '17.27 mm', 'D3 LED Y'),
    ('j2_x', '10.67 mm', 'J2 motor pads X (pads at Y 5.46 and 8.00)'),
    ('j2_y', '8.00 mm', 'J2 far pad Y (end of the lead groove)'),
    # ---- vibration motor (assumed coin motor with wire leads to J2) ----
    ('motor_d', '10 mm', 'coin vibration motor diameter'),
    ('motor_t', '2.7 mm', 'coin vibration motor thickness'),
    ('motor_x', '9.2 mm', 'motor centre X (beside BZ1, over parts <= 0.5 mm tall)'),
    ('motor_y', '-5.5 mm', 'motor centre Y (14 mm clear of AE1)'),
    ('motor_recess', '0.5 mm', 'motor pocket depth into the roof'),
    ('motor_clr', '0.1 mm', 'radial clearance motor to pocket/cradle'),
    ('cradle_w', '0.8 mm', 'cradle ring wall'),
    ('cradle_h', '1.5 mm', 'cradle ring height below the roof'),
    ('lead_w', '1.5 mm', 'motor lead groove width'),
    ('lead_d', '0.4 mm', 'motor lead groove depth into the roof'),
    # ---- shell ----
    ('wall', '1.8 mm', 'side wall (>= lip_w + lip_clr + 0.8 skirt)'),
    ('gap', '0.3 mm', 'PCB edge to inner wall'),
    ('air_gap', '0.5 mm', 'BZ1 top to roof underside'),
    ('floor_t', '1.2 mm', 'bottom floor thickness'),
    ('roof', '1.2 mm', 'top roof thickness'),
    ('chamfer_bed', '0.6 mm', '45 deg chamfer on bed-facing outer edges'),
    ('fillet_split', '0.5 mm', 'fillet on outer edges at the split line'),
    ('ledge_w', '0.8 mm', 'ledge ring width the PCB rests against'),
    ('lip_w', '0.8 mm', 'tongue width (Bottom_Shell)'),
    ('lip_h', '1.0 mm', 'tongue height'),
    ('lip_clr', '0.2 mm', 'tongue/groove clearance (side and top)'),
    ('boss_od', '4.5 mm', 'Top_Shell boss diameter'),
    ('boss_od_b', '6.0 mm', 'Bottom_Shell boss diameter'),
    ('boss_fillet', '0.5 mm', 'boss root fillet'),
    ('screw_pilot', '1.7 mm', 'M2 self-tapping pilot in Top_Shell bosses'),
    ('pilot_skin', '0.6 mm', 'roof left above the pilot hole'),
    ('screw_clear', '2.4 mm', 'M2 clearance hole in Bottom_Shell'),
    ('cb_d', '4.2 mm', 'counterbore for M2 pan head'),
    ('screw_len', '10 mm', 'M2 pan-head self-tapping screw length'),
    ('pilot_margin', '0.3 mm', 'gap from screw tip to end of pilot hole'),
    ('sac_layer', '0.2 mm', 'sacrificial bridge layer over counterbore (drill out)'),
    ('rib_d', '18 mm', 'cell press rib outer diameter'),
    ('rib_w', '0.8 mm', 'cell press rib width'),
    ('bt_press', '0.2 mm', 'rib interference into the cell'),
    # ---- sound port ----
    ('snd_d', '1.2 mm', 'sound hole diameter'),
    ('snd_p', '2.0 mm', 'sound hole X/Y offset of the 4 outer holes (plus one centre hole)'),
    ('seal_d', '11 mm', 'sealing rib outer diameter around the piezo top'),
    ('seal_w', '0.8 mm', 'sealing rib width'),
    ('seal_press', '0 mm', 'sealing rib interference into the piezo top'),
    # ---- button key (cantilever in the roof, hinge toward -X; -Y is blocked by the piezo seal rib) ----
    ('key_w', '4 mm', 'key tongue width'),
    ('key_len', '10.9 mm', 'key tongue length (hinge to tip, along X)'),
    ('key_tip', '2.0 mm', 'tongue tip beyond the actuator centre (+X)'),
    ('key_slot', '0.5 mm', 'U-slot width around the tongue'),
    ('key_t', '1.0 mm', 'tongue thickness'),
    ('key_gap', '0.1 mm', 'nub to actuator gap at rest'),
    ('nub_d', '2.0 mm', 'key nub diameter'),
    # ---- LED window ----
    ('led_d', '3 mm', 'LED thin-window diameter'),
    ('led_skin', '0.6 mm', 'roof thickness at LED window'),
    # ---- lanyard lug (Bottom_Shell bed face, +Y) ----
    ('lug_len', '5 mm', 'lanyard lug length beyond outer wall'),
    ('lug_w', '7 mm', 'lanyard lug width'),
    ('lug_t', '3 mm', 'lanyard lug thickness'),
    ('lug_hole', '3 mm', 'lanyard hole diameter'),
    # ---- derived ----
    ('w_in', 'pcb_w + 2*gap', 'inner width'),
    ('l_in', 'pcb_l + 2*gap', 'inner length'),
    ('r_in', 'pcb_r + gap', 'inner corner radius'),
    ('w_out', 'w_in + 2*wall', 'outer width'),
    ('l_out', 'l_in + 2*wall', 'outer length'),
    ('r_out', 'r_in + wall', 'outer corner radius'),
    ('top_clear', 'bz_h + air_gap', 'PCB top to roof underside'),
    ('z_roof', 'pcb_t + top_clear', 'roof underside Z'),
    ('z_top', 'z_roof + roof', 'top outer face Z'),
    ('h_cav', 'bt_h + bt_clr', 'floor inner face below PCB bottom'),
    ('h_bot', 'h_cav + floor_t', 'bottom outer face below PCB bottom'),
    ('z_bot', '-h_bot', 'bottom outer face Z'),
    ('cb_depth', 'z_top - pilot_skin - pilot_margin - screw_len - z_bot', 'counterbore depth'),
    ('lug_cy', 'l_out/2 + lug_len - lug_w/2', 'lanyard hole centre Y'),
    ('sw_top', 'pcb_t + sw_h', 'SW1 actuator top Z'),
    ('bz_top', 'pcb_t + bz_h', 'BZ1 top Z'),
]

LOGS = []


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

    def extrude(self, comp, profiles, start, dist, op, negative=False, bodies=None, name=None):
        col = adsk.core.ObjectCollection.create()
        for p in (profiles if isinstance(profiles, (list, tuple)) else [profiles]):
            col.add(p)
        ef = comp.features.extrudeFeatures
        inp = ef.createInput(col, op)
        if start:
            inp.startExtent = adsk.fusion.OffsetStartDefinition.create(VI(start))
        dirn = (adsk.fusion.ExtentDirections.NegativeExtentDirection if negative
                else adsk.fusion.ExtentDirections.PositiveExtentDirection)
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
        return
    except Exception as e1:
        try:
            inp = cf.createInput(edges, False)
            inp.setToEqualDistance(VI(expr))
            cf.add(inp).name = name
        except Exception as e2:
            log('  chamfer FAILED', name, e1, '|', e2)


def pcb_bodies(o_pcb):
    """Board, the CR2450 cell and every part body that sticks out more than 0.25 mm."""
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



# ---------------- rounded-rectangle helpers ----------------
def rrect(b, sk, w, h, r, label, ax):
    """Rounded rectangle centred on the origin, sides and radius driven by parameter expressions."""
    W, H, R = b.ev(w), b.ev(h), b.ev(r)
    rect = sk.sketchCurves.sketchLines.addTwoPointRectangle(P3(-W / 2, -H / 2), P3(W / 2, H / 2))
    lines = [rect.item(i) for i in range(rect.count)]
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
    return lines + arcs


def rr_ring(b, comp, name, outer, inner):
    """outer/inner = (w, h, r) expressions."""
    sk = b.sketch(comp, name)
    ax = b.axes(sk)
    rrect(b, sk, *outer, label=name + ' out', ax=ax)
    rrect(b, sk, *inner, label=name + ' in', ax=ax)
    return sk


def rr_plate(b, comp, name, dims):
    sk = b.sketch(comp, name)
    rrect(b, sk, *dims, label=name, ax=b.axes(sk))
    return sk


def rect(sk, x0, y0, x1, y1):
    sk.sketchCurves.sketchLines.addTwoPointRectangle(P3(x0, y0), P3(x1, y1))


def on_rr(x, y, W, H, R, tol=0.002):
    qx, qy = abs(x) - W / 2 + R, abs(y) - H / 2 + R
    d = math.hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0) - R
    return abs(d) < tol


def rr_edges(body, W, H, R, z, tol=0.002):
    col = adsk.core.ObjectCollection.create()
    for e in body.edges:
        bb = e.boundingBox
        if abs(bb.minPoint.z - z) > tol or abs(bb.maxPoint.z - z) > tol:
            continue
        p = e.pointOnEdge
        if on_rr(p.x, p.y, W, H, R, tol):
            col.add(e)
    return col


def conc(b, sk, cx, cy, d_out, d_in, label):
    """Two concentric circles sharing one centre point (avoids over-constraining)."""
    c0 = b.circle(sk, cx, cy, d_out, label + ' out')
    c1 = sk.sketchCurves.sketchCircles.addByCenterRadius(c0.centerSketchPoint, b.ev(d_in) / 2)
    b.dia(sk, c1, d_in, label + ' in')
    return c0, c1


def holes4(b, comp, name, d):
    sk = b.sketch(comp, name)
    b.holes4(sk, d, name)
    return sk


def main():
    if not os.path.isdir(OUT_DIR):
        os.makedirs(OUT_DIR)
    if not os.path.isfile(PCB_STEP):
        raise RuntimeError('Buzzer PCB STEP missing: ' + PCB_STEP)
    for d in list(app.documents):
        if d.name.startswith(DOC_NAME) and not d.isSaved:
            d.close(False)
    doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    try:
        doc.name = DOC_NAME
    except Exception as e:
        log('doc name warn:', e)
    design = adsk.fusion.Design.cast(app.activeProduct)
    design.designType = adsk.fusion.DesignTypes.ParametricDesignType
    root = design.rootComponent
    b = Builder(design)
    ev = b.ev

    up = design.userParameters
    for n, expr, cmt in PARAMS:
        try:
            up.add(n, VI(expr), 'mm', cmt)
        except Exception as e:
            raise RuntimeError('parameter %s: %s' % (n, e))
    log('Parameters created:', len(PARAMS))

    NEW = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
    JOIN = adsk.fusion.FeatureOperations.JoinFeatureOperation
    CUT = adsk.fusion.FeatureOperations.CutFeatureOperation

    OUT = ('w_out', 'l_out', 'r_out')
    IN = ('w_in', 'l_in', 'r_in')
    GROOVE = ('w_in + 2*(lip_w + lip_clr)', 'l_in + 2*(lip_w + lip_clr)', 'r_in + lip_w + lip_clr')
    TONGUE = ('w_in + 2*lip_w', 'l_in + 2*lip_w', 'r_in + lip_w')
    LEDGE = ('w_in - 2*ledge_w', 'l_in - 2*ledge_w', 'r_in - ledge_w')

    def new_comp(name):
        occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
        occ.component.name = name
        return occ

    # ================= PCB_ref =================
    o_pcb = new_comp('PCB_ref')
    c = o_pcb.component
    # EasyEDA export: board centred at (0,0), bottom face Z=0, top +Z (checked 2026-12-13:
    # holes (+-11.81,+-21.79), AE1 (0,-23.25), BZ1 (0,6.73), SW1 (-0.12,17.40)).
    im = app.importManager
    im.importToTarget(im.createSTEPImportOptions(PCB_STEP), c)
    log('PCB STEP imported:', PCB_STEP)

    sk = b.sketch(c, 'cr2450_cell')
    b.circle(sk, '0', 'cell_y', 'cell_d', 'cell')
    b.extrude(c, sk.profiles.item(0), '-(cell_face - cell_t)', 'cell_t', NEW, negative=True,
              name='CR2450N cell').bodies.item(0).name = 'CR2450N_cell'

    sk = b.sketch(c, 'motor')
    b.circle(sk, 'motor_x', 'motor_y', 'motor_d', 'motor')
    b.extrude(c, sk.profiles.item(0), 'z_roof + motor_recess', 'motor_t', NEW, negative=True,
              name='Vibration motor').bodies.item(0).name = 'Motor_10x2.7'

    # ================= Top_Shell (prints roof down) =================
    o_top = new_comp('Top_Shell')
    c = o_top.component
    sk = rr_ring(b, c, 'top_wall', OUT, IN)
    top = b.extrude(c, loops(sk, 2), None, 'z_top', NEW, name='Top wall').bodies.item(0)
    top.name = 'Top_Shell'
    b.extrude(c, loops(sk, 1), 'z_roof', 'roof', JOIN, name='Top roof')

    sk = rr_ring(b, c, 'top_groove', GROOVE, IN)
    b.extrude(c, loops(sk, 2), None, 'lip_h + lip_clr', CUT, bodies=[top], name='Top groove')

    sk = rr_ring(b, c, 'top_ledge', IN, LEDGE)
    b.extrude(c, loops(sk, 2), 'pcb_t', 'top_clear', JOIN, name='Top ledge')

    sk = holes4(b, c, 'top_bosses', 'boss_od')
    b.extrude(c, all_profiles(sk), 'pcb_t', 'top_clear', JOIN, name='Top bosses')
    fillet(c, circ_edges(top, ev('boss_od') / 2, ev('z_roof')), 'boss_fillet', 'Top boss root fillet')

    # piezo sealing rib (rests on the BZ1 top, closes the chamber behind the sound holes)
    sk = b.sketch(c, 'bz_seal')
    conc(b, sk, '0', 'bz_y', 'seal_d', 'seal_d - 2*seal_w', 'seal')
    b.extrude(c, loops(sk, 2), 'z_roof', 'z_roof - bz_top + seal_press', JOIN, negative=True, name='Piezo seal rib')

    # motor cradle ring
    sk = b.sketch(c, 'motor_cradle')
    conc(b, sk, 'motor_x', 'motor_y', 'motor_d + 2*motor_clr + 2*cradle_w', 'motor_d + 2*motor_clr', 'cradle')
    b.extrude(c, loops(sk, 2), 'z_roof', 'cradle_h', JOIN, negative=True, name='Motor cradle')

    # ---- cuts ----
    sk = holes4(b, c, 'top_pilots', 'screw_pilot')
    b.extrude(c, all_profiles(sk), 'pcb_t', 'top_clear + roof - pilot_skin', CUT, bodies=[top], name='Pilot holes')

    sk = b.sketch(c, 'motor_pocket')
    b.circle(sk, 'motor_x', 'motor_y', 'motor_d + 2*motor_clr', 'pocket')
    b.extrude(c, sk.profiles.item(0), 'z_roof', 'motor_recess', CUT, bodies=[top], name='Motor pocket')

    sk = b.sketch(c, 'lead_groove')
    mx, my, lw = ev('motor_x'), ev('motor_y'), ev('lead_w')
    jx, jy = ev('j2_x'), ev('j2_y')
    gx = (mx + jx) / 2 if abs(mx - jx) < lw else jx
    rect(sk, gx - lw / 2, my, gx + lw / 2, jy)
    b.extrude(c, all_profiles(sk), 'z_roof - cradle_h', 'cradle_h + lead_d', CUT, bodies=[top], name='Motor lead groove')

    sk = b.sketch(c, 'sound_holes')
    b.circle(sk, '0', 'bz_y', 'snd_d', 'snd c')
    for sx in ('snd_p', '-snd_p'):
        for sy in ('bz_y + snd_p', 'bz_y - snd_p'):
            b.circle(sk, sx, sy, 'snd_d', 'snd ' + sx + sy)
    b.extrude(c, all_profiles(sk), 'z_roof', 'roof', CUT, bodies=[top], name='Sound holes')

    sk = b.sketch(c, 'led_window')
    b.circle(sk, 'led_x', 'led_y', 'led_d', 'led')
    b.extrude(c, sk.profiles.item(0), 'z_roof', 'roof - led_skin', CUT, bodies=[top], name='LED window')

    # button key: U-slot through the roof, tongue along X hinged toward -X, thinned to key_t, nub over SW1
    kx, ky = ev('sw_x'), ev('sw_y')
    kw, ks = ev('key_w'), ev('key_slot')
    k_tip = kx + ev('key_tip')
    k_hinge = k_tip - ev('key_len')
    sk = b.sketch(c, 'key_slot')
    rect(sk, k_hinge, ky - kw / 2 - ks, k_tip + ks, ky - kw / 2)
    rect(sk, k_hinge, ky + kw / 2, k_tip + ks, ky + kw / 2 + ks)
    rect(sk, k_tip, ky - kw / 2, k_tip + ks, ky + kw / 2)
    b.extrude(c, all_profiles(sk), 'z_roof', 'roof', CUT, bodies=[top], name='Key U-slot')
    sk = b.sketch(c, 'key_thin')
    rect(sk, k_hinge, ky - kw / 2, k_tip, ky + kw / 2)
    b.extrude(c, all_profiles(sk), 'z_roof', 'roof - key_t', CUT, bodies=[top], name='Key tongue thinning')
    sk = b.sketch(c, 'key_nub')
    b.circle(sk, 'sw_x', 'sw_y', 'nub_d', 'nub')
    b.extrude(c, sk.profiles.item(0), 'z_top - key_t', 'z_top - key_t - sw_top - key_gap', JOIN,
              negative=True, name='Key nub')

    W, L, R = ev('w_out'), ev('l_out'), ev('r_out')
    chamfer(c, rr_edges(top, W, L, R, ev('z_top')), 'chamfer_bed', 'Top bed chamfer')
    fillet(c, rr_edges(top, W, L, R, 0.0), 'fillet_split', 'Top split fillet')

    # ================= Bottom_Shell (prints floor down) =================
    o_bot = new_comp('Bottom_Shell')
    c = o_bot.component
    sk = rr_ring(b, c, 'bot_wall', OUT, IN)
    bot = b.extrude(c, loops(sk, 2), None, 'h_bot', NEW, negative=True, name='Bottom wall').bodies.item(0)
    bot.name = 'Bottom_Shell'
    b.extrude(c, loops(sk, 1), '-h_cav', 'floor_t', JOIN, negative=True, name='Bottom floor')

    sk = rr_ring(b, c, 'bot_tongue', TONGUE, IN)
    b.extrude(c, loops(sk, 2), None, 'lip_h', JOIN, name='Tongue')

    sk = b.sketch(c, 'bot_lug')
    lw2, y0, cy = ev('lug_w') / 2, ev('l_out/2 - wall/2'), ev('lug_cy')
    rect(sk, -lw2, y0, lw2, cy)
    b.circle(sk, '0', 'lug_cy', 'lug_w', 'lug end')
    b.extrude(c, all_profiles(sk), 'z_bot', 'lug_t', JOIN, name='Lanyard lug')

    sk = holes4(b, c, 'bot_bosses', 'boss_od_b')
    b.extrude(c, all_profiles(sk), '-h_cav', 'h_cav', JOIN, name='Bottom bosses')
    fillet(c, circ_edges(bot, ev('boss_od_b') / 2, -ev('h_cav')), 'boss_fillet', 'Bottom boss root fillet')

    sk = b.sketch(c, 'press_rib')
    conc(b, sk, '0', 'cell_y', 'rib_d', 'rib_d - 2*rib_w', 'rib')
    b.extrude(c, loops(sk, 2), '-h_cav', 'h_cav - cell_face + bt_press', JOIN, name='Cell press rib')

    sk = holes4(b, c, 'bot_clear', 'screw_clear')
    b.extrude(c, all_profiles(sk), 'z_bot + cb_depth + sac_layer', 'h_bot - cb_depth - sac_layer',
              CUT, bodies=[bot], name='Screw clearance')
    sk = holes4(b, c, 'bot_cbore', 'cb_d')
    b.extrude(c, all_profiles(sk), 'z_bot', 'cb_depth', CUT, bodies=[bot], name='Counterbores')

    sk = b.sketch(c, 'lug_hole')
    b.circle(sk, '0', 'lug_cy', 'lug_hole', 'lug hole')
    b.extrude(c, sk.profiles.item(0), 'z_bot', 'lug_t', CUT, bodies=[bot], name='Lanyard hole')

    chamfer(c, rr_edges(bot, W, L, R, ev('z_bot')), 'chamfer_bed', 'Bottom bed chamfer')
    fillet(c, rr_edges(bot, W, L, R, 0.0), 'fillet_split', 'Bottom split fillet')

    # ================= checks =================
    def mm(v):
        return v * 10

    bad = [t.name for t in design.timeline
           if t.healthState != adsk.fusion.FeatureHealthStates.HealthyFeatureHealthState]
    log('Timeline features:', design.timeline.count, ' unhealthy:', bad or 'none')

    for occ in (o_top, o_bot):
        bd = occ.bRepBodies.item(0)
        bb = bd.boundingBox
        log('%s: bodies %d, volume %.0f mm3, bbox X %.2f..%.2f  Y %.2f..%.2f  Z %.2f..%.2f' % (
            occ.component.name, occ.bRepBodies.count, bd.volume * 1000, mm(bb.minPoint.x), mm(bb.maxPoint.x),
            mm(bb.minPoint.y), mm(bb.maxPoint.y), mm(bb.minPoint.z), mm(bb.maxPoint.z)))
    log('Outer %.2f x %.2f mm, height %.2f mm (Z %.2f..%.2f); with lanyard lug %.2f mm long'
        % (mm(W), mm(L), mm(ev('z_top') - ev('z_bot')), mm(ev('z_bot')), mm(ev('z_top')),
           mm(ev('l_out + lug_len'))))
    log('Key: tongue %.1f x %.1f mm, %.2f thick, hinge X %.2f, tip X %.2f, nub bottom Z %.2f (actuator top %.2f)'
        % (mm(kw), mm(ev('key_len')), mm(ev('key_t')), mm(k_hinge), mm(k_tip),
           mm(ev('sw_top + key_gap')), mm(ev('sw_top'))))
    log('Motor: centre (%.2f, %.2f), Z %.2f..%.2f, roof skin over pocket %.2f mm'
        % (mm(mx), mm(my), mm(ev('z_roof + motor_recess - motor_t')), mm(ev('z_roof + motor_recess')),
           mm(ev('roof - motor_recess'))))

    head_z, pilot_end = ev('z_bot + cb_depth'), ev('z_top - pilot_skin')
    log('Screw M2x%g, counterbore depth %.2f mm' % (mm(ev('screw_len')), mm(ev('cb_depth'))))
    for Ls in (8, 10, 12):
        tip = head_z + Ls / 10.0
        log('  M2x%d: tip Z %.2f, thread in Top boss %.2f mm, pilot end Z %.2f%s' % (
            Ls, mm(tip), mm(tip - ev('pcb_t')), mm(pilot_end), '  TOO LONG' if tip > pilot_end else ''))

    log('Thin features (design values, mm): wall %.2f, top skirt %.2f, tongue %.2f, ledge %.2f, rib %.2f, '
        'pilot wall %.2f, counterbore wall %.2f, seal rib %.2f, cradle %.2f, key slot %.2f, key tongue %.2f, '
        'LED skin %.2f, groove skin %.2f, lug around hole %.2f' % (
            mm(ev('wall')), mm(ev('wall - lip_w - lip_clr')), mm(ev('lip_w')), mm(ev('ledge_w')),
            mm(ev('rib_w')), mm(ev('(boss_od - screw_pilot)/2')), mm(ev('(boss_od_b - cb_d)/2')),
            mm(ev('seal_w')), mm(ev('cradle_w')), mm(ev('key_slot')), mm(ev('key_t')),
            mm(ev('led_skin')), mm(ev('roof - lead_d')), mm(ev('lug_w/2 - lug_hole/2'))))

    issues = print_check(top, (0, 0, 1), ev('z_top'), 'Top_Shell') + \
        print_check(bot, (0, 0, -1), ev('z_bot'), 'Bottom_Shell')
    log('Print check (faces steeper than 45 deg toward the bed, not on the bed):', len(issues))
    for s in issues:
        log('  ' + s)

    def label(e):
        ctx = e.assemblyContext
        if ctx is None:
            return e.name
        parts = ctx.fullPathName.split('+')
        if parts[0] in ('Top_Shell:1', 'Bottom_Shell:1'):
            return e.name
        seg = parts[2] if len(parts) > 2 else parts[-1]
        return seg.split('~')[0] if '~' in seg else e.name

    pcb = pcb_bodies(o_pcb)
    log('PCB bodies checked:', len(pcb))
    for shell_occ in (o_top, o_bot):
        shell = shell_occ.bRepBodies.item(0)
        col = adsk.core.ObjectCollection.create()
        col.add(shell)
        for _, bd in pcb:
            col.add(bd)
        try:
            ii = design.createInterferenceInput(col)
            ii.areCoincidentFacesIncluded = False
            res = design.analyzeInterference(ii)
            hits = [r for r in res if shell_occ.component.name in (label(r.entityOne), label(r.entityTwo))]
            log('Interference %s vs PCB/motor/cell: %d' % (shell_occ.component.name, len(hits)))
            for r in hits:
                bb = r.interferenceBody.boundingBox
                log('  %s <-> %s : %.3f mm3 at X %.1f..%.1f Y %.1f..%.1f Z %.1f..%.1f' % (
                    label(r.entityOne), label(r.entityTwo), r.interferenceBody.volume * 1000,
                    mm(bb.minPoint.x), mm(bb.maxPoint.x), mm(bb.minPoint.y), mm(bb.maxPoint.y),
                    mm(bb.minPoint.z), mm(bb.maxPoint.z)))
            if shell_occ is o_top:
                other = [r for r in res if 'Motor' in label(r.entityOne) + label(r.entityTwo)
                         and shell_occ.component.name not in (label(r.entityOne), label(r.entityTwo))]
                log('Interference motor vs PCB parts: %d %s' % (len(other), ', '.join(
                    '%s<->%s %.3f mm3' % (label(r.entityOne), label(r.entityTwo), r.interferenceBody.volume * 1000)
                    for r in other)))
        except Exception:
            log('Interference check failed:\n' + traceback.format_exc())

    mmgr = app.measureManager
    motor = [bd for nm, bd in pcb if nm.startswith('Motor')]
    for shell_occ in (o_top, o_bot):
        shell = shell_occ.bRepBodies.item(0)
        near = []
        for nm, bd in pcb:
            try:
                near.append((mmgr.measureMinimumDistance(shell, bd).value * 10, nm))
            except Exception:
                pass
        near.sort()
        log('Closest parts to %s: %s' % (shell_occ.component.name,
                                         ', '.join('%s %.2f mm' % (n, d) for d, n in near[:8])))
    if motor:
        near = []
        for nm, bd in pcb:
            if bd is motor[0] or nm in ('Board',):
                continue
            try:
                near.append((mmgr.measureMinimumDistance(motor[0], bd).value * 10, nm))
            except Exception:
                pass
        near.sort()
        log('Closest parts to motor: %s' % ', '.join('%s %.2f mm' % (n, d) for d, n in near[:6]))
        ae = [bd for nm, bd in pcb if nm.startswith('AE1')]
        if ae:
            log('Motor to AE1 antenna: %.2f mm' % (mmgr.measureMinimumDistance(motor[0], ae[0]).value * 10))

    # quick parametric test: widen the wall, read the size, restore
    try:
        p = up.itemByName('wall')
        p.expression = '2.2 mm'
        bb = o_top.bRepBodies.item(0).boundingBox
        log('Param test wall=2.2: Top X %.2f..%.2f Y %.2f..%.2f, unhealthy: %s' % (
            mm(bb.minPoint.x), mm(bb.maxPoint.x), mm(bb.minPoint.y), mm(bb.maxPoint.y),
            [t.name for t in design.timeline
             if t.healthState != adsk.fusion.FeatureHealthStates.HealthyFeatureHealthState] or 'none'))
        p.expression = '1.8 mm'
        bb = o_top.bRepBodies.item(0).boundingBox
        log('Restored wall=1.8: Top X %.2f..%.2f' % (mm(bb.minPoint.x), mm(bb.maxPoint.x)))
    except Exception:
        log('Param test failed:\n' + traceback.format_exc())

    # ================= exports =================
    em = design.exportManager
    for occ in (o_top, o_bot):
        n = occ.component.name
        try:
            em.execute(em.createSTEPExportOptions(os.path.join(OUT_DIR, n + '.step'), occ.component))
            so = em.createSTLExportOptions(occ, os.path.join(OUT_DIR, n + '.stl'))
            so.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
            so.sendToPrintUtility = False
            em.execute(so)
            log('Exported', n, 'STEP + STL')
        except Exception:
            log('Export failed for', n, '\n' + traceback.format_exc())

    # ================= screenshots =================
    try:
        for occ in (o_pcb, o_top, o_bot):
            occ.component.isSketchFolderLightBulbOn = False
        vp = app.activeViewport

        def shot(orient, fname):
            cam = vp.camera
            cam.viewOrientation = orient
            cam.isFitView = True
            vp.camera = cam
            vp.fit()
            adsk.doEvents()
            vp.saveAsImageFile(os.path.join(OUT_DIR, fname), 1600, 1200)

        V = adsk.core.ViewOrientations
        for bd in o_bot.bRepBodies:
            bd.opacity = 0.35
        shot(V.IsoTopRightViewOrientation, 'buzzer_enclosure.png')
        for bd in o_bot.bRepBodies:
            bd.opacity = 1.0
        shot(V.TopViewOrientation, 'buzzer_enclosure_top.png')
        shot(V.IsoBottomLeftViewOrientation, 'buzzer_enclosure_bottom.png')
        m = adsk.core.Matrix3D.create()
        m.translation = adsk.core.Vector3D.create(0, 0, -1.5)
        o_bot.transform2 = m
        m2 = adsk.core.Matrix3D.create()
        m2.translation = adsk.core.Vector3D.create(0, 0, 1.2)
        o_top.transform2 = m2
        shot(V.IsoTopRightViewOrientation, 'buzzer_enclosure_exploded.png')
        o_top.isLightBulbOn = False
        shot(V.IsoTopRightViewOrientation, 'buzzer_enclosure_open.png')
        o_top.isLightBulbOn = True
        o_bot.transform2 = adsk.core.Matrix3D.create()
        o_top.transform2 = adsk.core.Matrix3D.create()
        log('Screenshots saved')
    except Exception:
        log('Screenshot failed:\n' + traceback.format_exc())

    log('Document (unsaved):', doc.name)


main()
