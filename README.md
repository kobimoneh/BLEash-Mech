> **Moved:** this repo is archived. BLEash now lives in [kobimoneh/bleash](https://github.com/kobimoneh/bleash) under `Mech/`, with this repo's full history.

# BLEash – Mechanical (enclosures)

Enclosures for the **Tag** and the **Buzzer**. The Programmer is a bench tool and gets no enclosure for now.

> Status: **concept draft** (2026-12-12), decisions from Kobi added 2026-12-12. Board data below is taken from the EasyEDA backup `HW\backup\ProPrj_BLEash_2026-12-12.epro2`. Layouts are not final, so every position here must be re-checked against the live Tag_PCB / Buzzer_PCB before CAD. Items marked **TBD** need a decision from Kobi.

## 1. Use case (from SW README)
BLEash = "BLE leash". The **Tag** is attached to something you must not lose (bag, keys, child, pet). The **Buzzer** stays with the owner and alerts (sound, vibration, red LED) when the Tag goes out of range. The Tag has no button: it enters pairing for 60 s when the coin cell is inserted (SW B-7), so the user must be able to remove and re-insert the Tag cell.

## 2. Requirements

| ID | Requirement | Status |
|---|---|---|
| ME-1 | No metal (screws, inserts, key ring, magnets, clips) within **TBD (proposal 5 mm)** of the W3008C chip antenna or in the antenna's keep-out area. Antenna end of the case is plain plastic. | Draft |
| ME-2 | Antenna matching is re-tuned (VNA) with the board inside the closed enclosure. | Draft |
| ME-3 | The CR2450 sits in the PCB holder and is held in place by the bottom half of the enclosure (rib or boss pressing on the cell). The cell is changed by opening the enclosure. No separate battery door. | Decided |
| ME-4 | Tag is used on **keys and bags**: keyring loop (split ring / lanyard hole), on the side away from the antenna. | Decided |
| ME-5 | Buzzer: the button SW1 is operable through the case. | Draft |
| ME-6 | Buzzer: the piezo BZ1 sounds through a closed, thinned acoustic window (no open holes, ME-14). Buzzer LED and Tag LED shine through press-fit light pipes. | Draft |
| ME-7 | Buzzer: the vibration motor is held firmly against the case so the vibration is felt. | Draft |
| ME-8 | Ingress protection: see ME-14. | Superseded |
| ME-9 | Drop: survives 1.5 m onto concrete without opening or the cell falling out. | Draft |
| ME-10 | Manufacturing: **3D printed** (proposal: SLA resin or MJF nylon from JLC3DP, 1.5 mm walls). | Decided |
| ME-11 | Programming access (FFC J1, test pads) only with the case open. No external port. | Draft |
| ME-12 | Size: Tag **Ø46.8 × 13.9 mm** (was Ø44.2 × 13.8, accepted 2026-12-13; the O-ring seal and snap tabs added 2.6 mm); Buzzer **36.8 × 56.8 × 15.2 mm** (61.8 mm long with the lanyard lug). Both to be re-confirmed by Kobi. | Draft |
| ME-13 | Both Tag and Buzzer use a **CR2450** cell. PCBs are **1.0 mm** thick. | Decided |
| ME-14 | **Watertight by design** (Kobi, 2026-12-13): no open holes; O-ring seal at the split, sealed button and light pipes. Design target IPX7 (1 m, 30 min); no certification. The halves **snap together** (no screws) and can be opened to change the cell. | Decided |

## 3. Board data (from backup, re-check before CAD)
Coordinates are mm from the board centre, X right, Y up, as in EasyEDA. "Top" = component side.

### 3.1 Tag_PCB
- Outline: **round, Ø40.0 mm**, centred at (0, 0), 1.0 mm thick, 4-layer (grown from Ø34 on 2026-12-12 so the CR2450 holder fits).
- Holes H1–H4: Ø2.2 mm NPTH (M2) at (±11.5, ±11.5), a 23 × 23 mm square, keep-out radius 2.49 mm. The nearest holes are about 12 mm from the antenna.
- AE1 antenna W3008C at about (+15.2, 0), top, about 4.8 mm from the +X edge.
- BT1 **Renata SMTU2450N-LF (CR2450)** on **bottom**, centred at (0, 0). Pads at Y ±16.9 mm (3.5 × 4.0 mm), strap edges at about X ±8.1 mm.
- D2 LED (1210 red/green) at (−0.8, +10.9), top.
- J1 FFC 0.5 mm 8-pin at about (−14.5, 0), top, −X edge.
- U1 nRF54L15 at (−0.8, 0), top.

### 3.2 Buzzer_PCB
- Outline: **30.0 × 50.0 mm rectangle, R5 corners**, 1.0 mm thick, 4-layer.
- Holes H1–H4: Ø2.2 mm NPTH (M2) at (±11.8, ±21.8).
- AE1 antenna at (0, −23.2), top, at the −Y end (short edge). **H3/H4 at Y = −21.8 are close to the antenna.**
- BT1 **Renata SMTU2450N-LF (CR2450)** on bottom at (0, +5.1).
- BZ1 Murata **PKLCS1212E4001** piezo (12 × 12 × 3 mm, SMD) on top at (0, +6.7). This is a piezo, which closes HW open item 7.
- SW1 **PTS810** tactile switch (4.2 × 3.2 mm, top-actuated) at (−0.1, +17.4), top.
- D3 bicolor LED (1210) at (+7.5, +17.3), top.
- J2 2-pin 2.54 mm footprint (68000-102HLF) at (+10.7, +6.7), pads at Y 5.46 and 8.00: the vibration motor is **off-board**, wired to J2. **Do not fit the 8 mm header**: the motor leads are soldered straight into the J2 holes (the header would not fit under the 3.5 mm roof). Motor type still **TBD**; the CAD assumes a Ø10 × 2.7 mm coin motor with wire leads.
- J1 FFC at (−11.9, +10.7), top.
- Test pads TP1–TP9 spread on both ends.

## 4. Concepts (proposal)

### 4.1 Tag – "puck"
- Two-part round shell, outer Ø ≈ 44 mm (Ø40 PCB + 0.3 mm gap + 1.5 mm wall), height ≈ 11 mm.
- Top shell holds the PCB on 4 posts through H1–H4. The holes are now about 12 mm from the antenna. Nylon M2 screws or plastic heat-stakes are still preferred.
- Bottom half closes over the CR2450 and holds it in the holder. Opening the case (to change the cell or re-pair) splits top and bottom halves.
- Attachment lug on the **−X side** (opposite the antenna), Ø4 mm hole for a split ring or a collar strap slot. Any metal ring stays ≥ 15 mm from the antenna.
- LED: 0.8 mm thin window, or a clear light pipe above D2.

### 4.2 Buzzer – "key fob"
- Two-part shell around the 30 × 50 board, outer ≈ 34 × 54 × 13 mm.
- Antenna end (−Y) is solid plastic. Close the shells with **2 screws at the +Y end (H1/H2)** and a snap hook at the −Y end instead of H3/H4.
- Button: cantilever "living hinge" key in the top shell over SW1 (or a TPU overmolded key in a later molded version).
- Piezo: 3–4 × Ø1.5 mm sound holes above BZ1, with a small front chamber; a mesh or membrane if IP54 is wanted.
- Motor: pocket in the bottom shell, motor glued to the shell wall, away from the antenna end.
- Battery: held in BT1 by the bottom half; change it by opening the case.
- LED: light pipe over D3, next to the button.

## 5. Watertight enclosure concept (v2/v3, 2026-12-13)
Both enclosures are built in **FreeCAD 1.1** (since 2026-12-13; Fusion 360 before that) by one shared script library, `cad/freecad/encl_lib.py`. `cad/freecad/tag_enclosure.py` and `cad/freecad/buzzer_enclosure.py` hold only the board data and the parts specific to each device. Every dimension is a row in the spreadsheet **Params** inside `cad/freecad/Tag_Enclosure.FCStd` / `Buzzer_Enclosure.FCStd` (derived values are formulas).

**To change the design:** open the `.FCStd` in FreeCAD, double-click **Params**, change a value, save and close, then rebuild. The script keeps the values it finds in the file and rebuilds every shape, runs the checks, saves the `.FCStd` and overwrites the STEP/STL/PNG files and `*_build.log` in `cad/tag/` or `cad/buzzer/`:

```powershell
& "C:\Program Files\FreeCAD 1.1\bin\freecadcmd.exe" cad\freecad\tag_enclosure.py
```
```powershell
& "C:\Program Files\FreeCAD 1.1\bin\freecadcmd.exe" cad\freecad\buzzer_enclosure.py
```
Each takes about 10 minutes (mostly the interference checks against the PCB parts). Inside the FreeCAD GUI, Macro > Execute macro on the same file does the same. The shapes in the `.FCStd` are plain solids (no feature tree), so edit dimensions in Params, not by dragging geometry. The PCB parts are in the group `PCB_ref`, imported from `cad/pcb/*.step`. The old Fusion scripts are kept in `cad/fusion_legacy/` for reference only.

- **Split** at the PCB bottom face (Z = 0). Top_Shell prints roof down, Bottom_Shell floor down, both without supports.
- **Seal**: a standard **1.0 mm cord O-ring** in a face-seal groove in the Bottom_Shell rim (groove 1.25 wide × 0.78 deep: 22 % squeeze, about 80 % fill). The Top_Shell wall lands on the rim, so the squeeze is set by the groove depth, not by how hard the snap pulls. The O-ring is stretched 2.6–2.7 % so it sits against the inner groove wall (the right side for water pressure from outside). There are no holes through the floor or the walls.
- **Snap-fit**: 8 tabs, 10 mm wide × 0.8 mm thick, hang 4.5 mm down from the Top_Shell inside the Bottom_Shell wall. Each has a 0.4 mm bead (0.30 mm engagement after the 0.1 mm clearance), with a **30° lead-in** and a **45° release face**, which clicks into a groove that runs all the way round the Bottom_Shell wall. 45° is the steepest face that still prints without support on both parts. Estimate (PETG, E = 2 GPa, μ = 0.3): 17 N to push each tab on, 30 N to pull it off, 2.8 % bending strain. All 8 tabs: about 140 N to close and 240 N to open. The O-ring pushes the halves apart with an estimated 40–100 N (0.3–0.6 N/mm at 22 % squeeze, 70 Shore A), so the hold margin is about 2.5–5×. **Check this on a print.** If the case pops open or creeps open over time, raise `snap_u` or `tab_w`; if it is too hard to close, lower `snap_u`. PETG or ASA, not PLA (PLA creeps under the steady O-ring load).
- **Opening**: an 8 × 1 × 0.6 mm pry notch in the Top_Shell at the split, on the side away from the antenna (Tag −X, Buzzer +Y). Twist a coin or a flat screwdriver in it to pop the nearest tabs, then work round. The notch is outside the O-ring.
- **PCB clamp**: the Top_Shell bosses (Ø4.5) press on the PCB top at H1–H4. Ø2.0 locating pins go into the Ø2.2 holes, and a 0.8 mm ledge presses on the board edge. Ø6 posts in the Bottom_Shell support the board from below. No screws and no metal parts.
- **LED light pipe**: a Ø3.0 through-hole over the LED, with a 0.3 mm recess on the inside for the Ø4.5 × 0.6 flange of the Light_Pipe part. The rod ends 0.3 mm above the LED and is flush with the top. Press it in from the inside and seal it with a drop of UV resin or clear epoxy on the flange. Print it in clear resin, or use a Ø3 mm clear PMMA (acrylic) rod cut to length, glued in (no flange then).

## 6. Tag CAD (v3 2026-12-13, FreeCAD)
- Board from `cad/pcb/Tag_PCB.step`: tallest top part D2 LED 2.12 mm at (−0.76, 10.92); BT1 SMTU2450N-LF 7.51 mm below the PCB; holes (±11.5, ±11.5). The cell's outer face is taken as 6.08 mm below the PCB (**check on a real holder**).
- Size: **Ø46.8 × 13.9 mm** (Z −8.91…+4.95), plus a 6 mm keyring lug on −X (Ø4 hole, on the Bottom_Shell bed face). Roof 3.75 mm above the PCB (LED 2.12 + light pipe flange and gap), roof 1.2 mm. Wall at the split 3.1 mm (tabs 0.8 + 0.1 + 2.2 O-ring land).
- O-ring: **42 × 1.0 mm** (ID × cross-section, OD 44), NBR 70 or silicone. Groove centre-line Ø44.15, stretch 2.7 %.
- Tabs at 22.5° + n·45°; pry notch at −X, between two tabs.
- Light pipe over D2: rod Ø3.0 × 1.53 mm (Z 3.42…4.95), flange Ø4.5 × 0.6.
- Checks: no interference except the planned 0.2 mm press of the Ø18 rib into the cell (8.6 mm³); Top_Shell and Bottom_Shell do not overlap when closed; light pipe 0.30 mm above D2. Print check: no face steeper than 45° toward the bed, no bridges.
- Outputs in `cad/tag/`: `Top_Shell`, `Bottom_Shell`, `Light_Pipe` (STEP + STL) `tag_enclosure_build.log` (all checks) and `tag_enclosure*.png` (assembly, top, bottom, exploded, open, inside of each shell).

## 7. Buzzer CAD (v2 2026-12-13, FreeCAD)
- Board from `cad/pcb/Buzzer_PCB.step`: 30 × 50 mm, R5, holes (±11.81, ±21.79). Tallest top parts: **BZ1 3.02 mm** (12 × 12, centre (0, 6.73)), SW1 actuator 2.38 (centre (−0.12, 17.40)), D3 2.12 (7.49, 17.27), C1/C6–C8 1.30, AE1 1.10 at (0, −23.25). Bottom: only BT1 (7.51 mm).
- Size: **36.8 × 56.8 × 15.2 mm** (Z −8.91…+6.32), 61.8 mm long with the lanyard lug (+Y end, Ø3 hole). Roof 3.52 mm above the PCB (BZ1 + 0.5 mm air gap), roof 1.8 mm (thicker than the Tag so it can hold the button diaphragm).
- O-ring: **50 × 1.0 mm** (ID × cross-section, OD 52), NBR 70 or silicone, stretched onto a rounded-rectangle groove (centre-line 34.15 × 54.15 mm, corner R7.1 = 7 × cord, perimeter 164.5 mm, stretch 2.6 %).
- Tabs: 3 on each long side (Y −12, 0, +12) and one at each end; pry notch at the +Y end.
- **Piezo**: no sound holes. An Ø11 × 0.8 mm sealing rib under the roof rests on the BZ1 top, and inside it the roof is thinned to **0.6 mm** over Ø9.4 mm as an acoustic window. **The buzzer will be quieter than with open holes: measure the loudness on a print.** If it is too quiet, the next step is a thinner window or a vent membrane.
- **Button**: Ø7.0 hole in the roof over SW1 with a Ø9.7 counterbore on the inside. The **Button_Diaphragm** (TPU 85A or cast silicone) has a Ø5 cap standing 0.4 mm proud of the top, a 1.0 mm wide × 0.4 mm flexible web and a Ø9.6 × 0.8 mm flange. Its plunger ends 0.1 mm above the SW1 actuator. The **Button_Retainer** ring (Ø9.7 / Ø7.0 × 0.6, PETG/ASA) presses the flange 0.2 mm against the roof lip; push it in and glue it. The flange squeeze is the seal. I found no off-the-shelf sealed cap for this size, so both are custom parts. The diaphragm needs support under its flange when printed in TPU (cap down); casting it in silicone in a printed two-part mould works better.
- **Motor** (assumed Ø10 × 2.7 mm coin motor, leads soldered into J2; **J2 gets no header**): centre (9.2, −5.5) in a Ø10.2 pocket 0.5 mm deep in the roof (1.3 mm skin) inside a 1.5 mm cradle ring, held by its own adhesive pad. 13.6 mm from AE1. A 1.5 × 0.4 mm groove takes the leads to J2.
- Light pipe over D3: rod Ø3.0 × 2.90 mm (Z 3.42…6.32), flange Ø4.5 × 0.6.
- Checks: interference only where designed (cell press 8.6 mm³; diaphragm flange 0.2 mm into the roof lip); motor clear of all parts (closest Q1 0.68 mm); BZ1 seal rib touching (0.01 mm); diaphragm plunger 0.10 mm above SW1; retainer 0.51 mm from BZ1; J1 0.25 mm from the ledge; BT1 0.20 mm above the floor. Print check: nothing steeper than 45° toward the bed, no bridges.
- Outputs in `cad/buzzer/`: `Top_Shell`, `Bottom_Shell`, `Light_Pipe`, `Button_Diaphragm`, `Button_Retainer` (STEP + STL), `buzzer_enclosure_build.log` and `buzzer_enclosure*.png`.

## 8. Parts list (per device)
| Part | Tag | Buzzer | Notes |
|---|---|---|---|
| Top_Shell, Bottom_Shell | printed | printed | PETG or ASA, 0.2 mm layers, 4 perimeters, 30 % infill |
| O-ring, 1.0 mm cross-section | **42 × 1.0** (OD 44) | **50 × 1.0** (OD 52) | NBR 70 or silicone 70, metric, off the shelf. A light smear of silicone grease helps it seal. |
| Light_Pipe Ø3.0 | 1 (rod 1.5 mm + flange) | 1 (rod 2.9 mm + flange) | clear resin print, or a Ø3 mm clear acrylic rod cut to length; glue in with UV resin |
| Button_Diaphragm | – | 1 | TPU 85A print or cast silicone |
| Button_Retainer | – | 1 | PETG/ASA, push in and glue |
| Vibration motor | – | Ø10 × 2.7 coin motor (assumed) | leads straight into J2 |
| Screws, inserts | none | none | snap-fit |

## 9. Printing
- Orientation: **Top_Shell roof down, Bottom_Shell floor down**. Neither needs supports: the snap tabs grow up from the roof, the bead and groove faces are 45°/30°, and the O-ring groove opens upward. The lugs sit on the Bottom_Shell bed face.
- Bed-facing outer edges have a 0.6 mm 45° chamfer; the outer edges at the split have 0.5 mm fillets.
- Rules used (FDM, 0.4 mm nozzle): wall ≥ 1.2 mm, features ≥ 0.8 mm (tabs, ledge, ribs), roof skin ≥ 0.6 mm (acoustic window, lip), 0.5 mm boss root fillets.
- Watertightness of a print: use 4 perimeters and 5 top/bottom layers, and check that the O-ring land on the Bottom_Shell rim comes out flat (no elephant's foot or seam blob there). FDM walls can weep under pressure; dip-test before relying on IPX7.

## 10. Open questions
1. ~~Tag closure~~: answered 2026-12-13, snap-fit with an O-ring (ME-14).
2. Which vibration motor (part number / size)? The Buzzer CAD assumes Ø10 × 2.7 mm with wire leads.
3. ~~CAD tool~~: FreeCAD 1.1, scripted (moved from Fusion 360 on 2026-12-13).

Answered 2026-12-12: Tag use = keys and bags; CR2450 on both boards; 3D printed; battery held by bottom half; PCB 1.0 mm.

See [HISTORY.md](HISTORY.md) for the change log.
