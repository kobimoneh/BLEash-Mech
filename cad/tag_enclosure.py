"""BLEash Tag enclosure - parametric Fusion model (v2, FDM-printable).

Run inside Fusion through the ClaudeRunner add-in (copy into Mech/fusion/queue),
which provides `app`, `ui`, `adsk` and `LOG`. All dimensions are Fusion user
parameters (mm); edit them in Modify > Change Parameters and the timeline rebuilds.

Coordinates: board centre (0,0), PCB bottom face Z=0, component side +Z,
CR2450 holder on -Z. Antenna AE1 on +X, keyring lug on -X.

Print orientation (no supports): Top_Shell roof down, Bottom_Shell floor down.
The keyring lug sits on the Bottom_Shell bed face so it needs no support.
"""
import math
import os
import traceback

import adsk.core
import adsk.fusion

OUT_DIR = r'C:\Users\User\Documents\Claude\BLEash\Mech\cad\tag'
DOC_NAME = 'BLEash_Tag_Enclosure'
PCB_STEP = r'C:\Users\User\Documents\Claude\BLEash\Mech\cad\pcb\Tag_PCB.step'

# name, expression, comment  (all mm)
PARAMS = [
    # ---- board (re-check against live Tag_PCB) ----
    ('pcb_d', '40 mm', 'Tag PCB diameter'),
    ('pcb_t', '1.0 mm', 'PCB thickness'),
    ('hole_d', '2.2 mm', 'PCB mounting holes H1-H4 (M2 NPTH)'),
    ('hole_x', '11.5 mm', 'hole X offset from centre'),
    ('hole_y', '11.5 mm', 'hole Y offset from centre'),
    ('hole_ko', '2.49 mm', 'hole keep-out radius on PCB'),
    ('top_ko_h', '2.12 mm', 'fallback top keep-out height (D2 LED, from STEP)'),
    ('top_ko_r', '19.0 mm', 'top component keep-out radius (inside ledge)'),
    ('bt_d', '26 mm', 'fallback BT1 keep-out diameter (only without the PCB STEP)'),
    ('bt_h', '7.51 mm', 'BT1 SMTU2450N-LF frame height below PCB (datasheet E 7.5, STEP 7.51)'),
    ('bt_clr', '0.2 mm', 'gap from BT1 frame to Bottom_Shell floor'),
    ('cell_d', '24.5 mm', 'CR2450N diameter'),
    ('cell_t', '5.0 mm', 'CR2450N thickness'),
    ('cell_face', '6.08 mm', 'cell outer face below PCB bottom (end of BT1 contacts in STEP)'),
    ('ae_x', '15.25 mm', 'fallback AE1 W3008C centre X'),
    ('ae_l', '1.6 mm', 'fallback AE1 X size'),
    ('ae_w', '3.2 mm', 'fallback AE1 Y size'),
    ('ae_h', '1.1 mm', 'fallback AE1 height'),
    ('led_x', '0.76 mm', 'D2 LED X (at -led_x), from STEP'),
    ('led_y', '10.92 mm', 'D2 LED Y, from STEP'),
    # ---- shell ----
    ('wall', '1.8 mm', 'side wall (>= lip_w + lip_clr + 0.8 skirt)'),
    ('gap', '0.3 mm', 'radial PCB-to-wall gap'),
    ('top_clear', '2.7 mm', 'PCB top to roof underside (D2 2.12 + 0.5 = 2.62; 2.7 for 3 mm screw thread)'),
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
    ('lug_len', '6 mm', 'keyring lug length beyond outer wall'),
    ('lug_w', '8 mm', 'keyring lug width'),
    ('lug_t', '3 mm', 'keyring lug thickness (on Bottom_Shell bed face)'),
    ('lug_hole', '4 mm', 'keyring hole diameter'),
    ('led_d', '3 mm', 'LED thin-window diameter'),
    ('led_skin', '0.6 mm', 'roof thickness at LED window'),
    # ---- derived ----
    ('r_in', 'pcb_d/2 + gap', 'shell inner radius'),
    ('r_out', 'r_in + wall', 'shell outer radius'),
    ('od', '2*r_out', 'outer diameter'),
    ('z_roof', 'pcb_t + top_clear', 'roof underside Z'),
    ('z_top', 'z_roof + roof', 'top outer face Z'),
    ('h_cav', 'bt_h + bt_clr', 'floor inner face below PCB bottom'),
    ('h_bot', 'h_cav + floor_t', 'bottom outer face below PCB bottom'),
    ('z_bot', '-h_bot', 'bottom outer face Z'),
    ('cb_depth', 'z_top - pilot_skin - pilot_margin - screw_len - z_bot', 'counterbore depth (screw tip ends pilot_margin short of the pilot end)'),
    ('lug_cx', 'r_out + lug_len - lug_w/2', 'keyring hole centre distance (-X)'),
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


def ring(b, comp, name, ra, rb):
    sk = b.sketch(comp, name)
    b.circle(sk, '0', '0', '2*(%s)' % ra, name + ' a')
    b.circle(sk, '0', '0', '2*(%s)' % rb, name + ' b')
    return sk


def disc(b, comp, name, r):
    sk = b.sketch(comp, name)
    b.circle(sk, '0', '0', '2*(%s)' % r, name)
    return sk


def lug_sketch(b, comp, name):
    sk = b.sketch(comp, name)
    cx, w, x0 = b.ev('lug_cx'), b.ev('lug_w'), b.ev('r_out - wall/2')
    sk.sketchCurves.sketchLines.addTwoPointRectangle(P3(-x0, -w / 2), P3(-cx, w / 2))
    b.circle(sk, '-lug_cx', '0', 'lug_w', name + ' end')
    return sk


def build_keepouts(b, c, NEW):
    """Fallback PCB model when the EasyEDA STEP is missing."""
    sk = b.sketch(c, 'pcb_outline')
    b.circle(sk, '0', '0', 'pcb_d', 'pcb')
    b.holes4(sk, 'hole_d', 'pcb hole')
    pr = max(sk.profiles, key=lambda p: p.areaProperties().area)
    b.extrude(c, pr, None, 'pcb_t', NEW, name='PCB').bodies.item(0).name = 'PCB'

    sk = b.sketch(c, 'top_keepout')
    b.circle(sk, '0', '0', '2*top_ko_r', 'top ko')
    b.holes4(sk, '2*hole_ko', 'top ko hole')
    pr = max(sk.profiles, key=lambda p: p.areaProperties().area)
    b.extrude(c, pr, 'pcb_t', 'top_ko_h', NEW, name='KO_top').bodies.item(0).name = 'KO_top_components'

    sk = disc(b, c, 'bt1_keepout', 'bt_d/2')
    b.extrude(c, sk.profiles.item(0), None, 'bt_h', NEW, negative=True, name='KO_BT1').bodies.item(0).name = 'KO_BT1'

    sk = b.sketch(c, 'ae1_keepout')
    ax, al, aw = b.ev('ae_x'), b.ev('ae_l'), b.ev('ae_w')
    sk.sketchCurves.sketchLines.addCenterPointRectangle(P3(ax, 0), P3(ax + al / 2, aw / 2))
    b.extrude(c, sk.profiles.item(0), 'pcb_t', 'ae_h', NEW, name='KO_AE1').bodies.item(0).name = 'KO_AE1'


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


def main():
    if not os.path.isdir(OUT_DIR):
        os.makedirs(OUT_DIR)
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

    def new_comp(name):
        occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
        occ.component.name = name
        return occ

    # ================= PCB_ref =================
    o_pcb = new_comp('PCB_ref')
    c = o_pcb.component
    pcb_step = os.path.isfile(PCB_STEP)
    if pcb_step:
        # EasyEDA export: board centred at (0,0), bottom face Z=0, top +Z (checked 2026-12-13
        # against AE1 (+15.2,0), J1 (-16,0), D2 (-0.76,10.92), holes (+-11.5,+-11.5)).
        im = app.importManager
        im.importToTarget(im.createSTEPImportOptions(PCB_STEP), c)
        log('PCB STEP imported:', PCB_STEP)
    else:
        log('PCB STEP missing, using keep-out boxes')
        build_keepouts(b, c, NEW)

    # CR2450N cell (not in the EasyEDA model): outer face at Z = -cell_face
    sk = disc(b, c, 'cr2450_cell', 'cell_d/2')
    b.extrude(c, sk.profiles.item(0), '-(cell_face - cell_t)', 'cell_t', NEW, negative=True,
              name='CR2450N cell').bodies.item(0).name = 'CR2450N_cell'

    # ================= Top_Shell (prints roof down) =================
    o_top = new_comp('Top_Shell')
    c = o_top.component
    sk = ring(b, c, 'top_wall', 'r_out', 'r_in')
    top = b.extrude(c, loops(sk, 2), None, 'z_top', NEW, name='Top wall').bodies.item(0)
    top.name = 'Top_Shell'
    b.extrude(c, loops(sk, 1), 'z_roof', 'roof', JOIN, name='Top roof')

    sk = ring(b, c, 'top_groove', 'r_in', 'r_in + lip_w + lip_clr')
    b.extrude(c, loops(sk, 2), None, 'lip_h + lip_clr', CUT, bodies=[top], name='Top groove')

    sk = ring(b, c, 'top_ledge', 'r_in', 'r_in - ledge_w')
    b.extrude(c, loops(sk, 2), 'pcb_t', 'top_clear', JOIN, name='Top ledge')

    sk = b.sketch(c, 'top_bosses')
    b.holes4(sk, 'boss_od', 'top boss')
    b.extrude(c, all_profiles(sk), 'pcb_t', 'top_clear', JOIN, name='Top bosses')
    fillet(c, circ_edges(top, b.ev('boss_od') / 2, b.ev('z_roof')), 'boss_fillet', 'Top boss root fillet')

    sk = b.sketch(c, 'top_pilots')
    b.holes4(sk, 'screw_pilot', 'pilot')
    b.extrude(c, all_profiles(sk), 'pcb_t', 'top_clear + roof - pilot_skin', CUT, bodies=[top], name='Pilot holes')

    sk = b.sketch(c, 'led_window')
    b.circle(sk, '-led_x', 'led_y', 'led_d', 'led')
    b.extrude(c, sk.profiles.item(0), 'z_roof', 'roof - led_skin', CUT, bodies=[top], name='LED window')

    chamfer(c, circ_edges(top, b.ev('r_out'), b.ev('z_top')), 'chamfer_bed', 'Top bed chamfer')
    fillet(c, circ_edges(top, b.ev('r_out'), 0.0), 'fillet_split', 'Top split fillet')

    # ================= Bottom_Shell (prints floor down) =================
    o_bot = new_comp('Bottom_Shell')
    c = o_bot.component
    sk = ring(b, c, 'bot_wall', 'r_out', 'r_in')
    bot = b.extrude(c, loops(sk, 2), None, 'h_bot', NEW, negative=True, name='Bottom wall').bodies.item(0)
    bot.name = 'Bottom_Shell'
    b.extrude(c, loops(sk, 1), '-h_cav', 'floor_t', JOIN, negative=True, name='Bottom floor')

    sk = ring(b, c, 'bot_tongue', 'r_in', 'r_in + lip_w')
    b.extrude(c, loops(sk, 2), None, 'lip_h', JOIN, name='Tongue')

    sk = lug_sketch(b, c, 'bot_lug')
    b.extrude(c, all_profiles(sk), 'z_bot', 'lug_t', JOIN, name='Keyring lug')
    sk = disc(b, c, 'bot_cavity_trim', 'r_in')
    b.extrude(c, sk.profiles.item(0), None, 'h_cav', CUT, negative=True, bodies=[bot], name='Cavity trim (lug)')

    sk = b.sketch(c, 'bot_bosses')
    b.holes4(sk, 'boss_od_b', 'bot boss')
    b.extrude(c, all_profiles(sk), '-h_cav', 'h_cav', JOIN, name='Bottom bosses')
    fillet(c, circ_edges(bot, b.ev('boss_od_b') / 2, -b.ev('h_cav')), 'boss_fillet', 'Bottom boss root fillet')

    sk = ring(b, c, 'press_rib', 'rib_d/2', 'rib_d/2 - rib_w')
    b.extrude(c, loops(sk, 2), '-h_cav', 'h_cav - cell_face + bt_press', JOIN, name='Cell press rib')

    sk = b.sketch(c, 'bot_clear')
    b.holes4(sk, 'screw_clear', 'clear')
    b.extrude(c, all_profiles(sk), 'z_bot + cb_depth + sac_layer', 'h_bot - cb_depth - sac_layer',
              CUT, bodies=[bot], name='Screw clearance')

    sk = b.sketch(c, 'bot_cbore')
    b.holes4(sk, 'cb_d', 'cbore')
    b.extrude(c, all_profiles(sk), 'z_bot', 'cb_depth', CUT, bodies=[bot], name='Counterbores')

    sk = b.sketch(c, 'lug_hole')
    b.circle(sk, '-lug_cx', '0', 'lug_hole', 'lug hole')
    b.extrude(c, sk.profiles.item(0), 'z_bot', 'lug_t', CUT, bodies=[bot], name='Keyring hole')

    chamfer(c, circ_edges(bot, b.ev('r_out'), b.ev('z_bot')), 'chamfer_bed', 'Bottom bed chamfer')
    fillet(c, circ_edges(bot, b.ev('r_out'), 0.0), 'fillet_split', 'Bottom split fillet')

    # ================= checks =================
    def mm(v):
        return v * 10

    bad = [t.name for t in design.timeline
           if t.healthState != adsk.fusion.FeatureHealthStates.HealthyFeatureHealthState]
    log('Timeline features:', design.timeline.count, ' unhealthy:', bad or 'none')

    for occ in (o_top, o_bot):
        bd = occ.bRepBodies.item(0)
        bb = bd.boundingBox
        log('%s: volume %.0f mm3, bbox X %.2f..%.2f  Y %.2f..%.2f  Z %.2f..%.2f' % (
            occ.component.name, bd.volume * 1000, mm(bb.minPoint.x), mm(bb.maxPoint.x), mm(bb.minPoint.y),
            mm(bb.maxPoint.y), mm(bb.minPoint.z), mm(bb.maxPoint.z)))
    log('Outer diameter %.2f mm, height %.2f mm (Z %.2f..%.2f), with lug %.2f mm long in X'
        % (mm(b.ev('od')), mm(b.ev('z_top') - b.ev('z_bot')), mm(b.ev('z_bot')), mm(b.ev('z_top')),
           mm(b.ev('od/2 + r_out + lug_len'))))

    head_z, pilot_end = b.ev('z_bot + cb_depth'), b.ev('z_top - pilot_skin')
    log('Screw M2x%g, counterbore depth %.2f mm' % (mm(b.ev('screw_len')), mm(b.ev('cb_depth'))))
    for L in (8, 10, 12):
        tip = head_z + L / 10.0
        log('  with this counterbore, M2x%d: tip Z %.2f, thread in Top boss %.2f mm, pilot end Z %.2f%s' % (
            L, mm(tip), mm(tip - b.ev('pcb_t')), mm(pilot_end), '  TOO LONG' if tip > pilot_end else ''))

    log('Thin features (design values, mm): wall %.2f, top skirt %.2f, tongue %.2f, ledge %.2f, rib %.2f, '
        'pilot wall %.2f, Top boss wall %.2f, counterbore wall %.2f, lug around hole %.2f, LED skin %.2f' % (
            mm(b.ev('wall')), mm(b.ev('wall - lip_w - lip_clr')), mm(b.ev('lip_w')), mm(b.ev('ledge_w')),
            mm(b.ev('rib_w')), mm(b.ev('(boss_od - screw_pilot)/2')), mm(b.ev('(boss_od - screw_pilot)/2')),
            mm(b.ev('(boss_od_b - cb_d)/2')), mm(b.ev('lug_w/2 - lug_hole/2')), mm(b.ev('led_skin'))))

    # print orientation: Top roof down (bed direction +Z, bed at z_top); Bottom floor down (-Z, bed at z_bot)
    issues = print_check(top, (0, 0, 1), b.ev('z_top'), 'Top_Shell') + \
        print_check(bot, (0, 0, -1), b.ev('z_bot'), 'Bottom_Shell')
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
            log('Interference %s vs PCB: %d' % (shell_occ.component.name, len(hits)))
            for r in hits:
                bb = r.interferenceBody.boundingBox
                log('  %s <-> %s : %.3f mm3 at X %.1f..%.1f Y %.1f..%.1f Z %.1f..%.1f' % (
                    label(r.entityOne), label(r.entityTwo), r.interferenceBody.volume * 1000,
                    mm(bb.minPoint.x), mm(bb.maxPoint.x), mm(bb.minPoint.y), mm(bb.maxPoint.y),
                    mm(bb.minPoint.z), mm(bb.maxPoint.z)))
        except Exception:
            log('Interference check failed:\n' + traceback.format_exc())

    # clearances that matter (min distance shell <-> part)
    mmgr = app.measureManager
    for shell_occ in (o_top, o_bot):
        shell = shell_occ.bRepBodies.item(0)
        near = []
        for nm, bd in pcb:
            try:
                d = mmgr.measureMinimumDistance(shell, bd).value * 10
                near.append((d, nm))
            except Exception:
                pass
        near.sort()
        log('Closest parts to %s: %s' % (shell_occ.component.name,
                                         ', '.join('%s %.2f mm' % (n, d) for d, n in near[:6])))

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

        for bd in o_bot.bRepBodies:
            bd.opacity = 0.35
        shot(adsk.core.ViewOrientations.IsoTopRightViewOrientation, 'tag_enclosure.png')
        for bd in o_bot.bRepBodies:
            bd.opacity = 1.0
        shot(adsk.core.ViewOrientations.IsoBottomLeftViewOrientation, 'tag_enclosure_bottom.png')
        # exploded: Bottom_Shell 15 mm down
        m = adsk.core.Matrix3D.create()
        m.translation = adsk.core.Vector3D.create(0, 0, -1.5)
        o_bot.transform2 = m
        shot(adsk.core.ViewOrientations.IsoTopRightViewOrientation, 'tag_enclosure_exploded.png')
        o_bot.transform2 = adsk.core.Matrix3D.create()
        log('Screenshots saved')
    except Exception:
        log('Screenshot failed:\n' + traceback.format_exc())

    log('Document (unsaved):', doc.name)


main()
