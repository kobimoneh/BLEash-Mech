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
| ME-6 | Buzzer: the piezo BZ1 has a sound port; Buzzer LED and Tag LED are visible through a light pipe or thin window. | Draft |
| ME-7 | Buzzer: the vibration motor is held firmly against the case so the vibration is felt. | Draft |
| ME-8 | Ingress protection: **TBD** (proposal IP54 splash-proof for the Tag, IP40 for the Buzzer). | **TBD** |
| ME-9 | Drop: survives 1.5 m onto concrete without opening or the cell falling out. | Draft |
| ME-10 | Manufacturing: **3D printed** (proposal: SLA resin or MJF nylon from JLC3DP, 1.5 mm walls). | Decided |
| ME-11 | Programming access (FFC J1, test pads) only with the case open. No external port. | Draft |
| ME-12 | Size: Tag **Ø44.2 × 13.8 mm** (set by the 7.5 mm SMTU2450N-LF holder); Buzzer v1 **34.2 × 54.2 × 14.6 mm** (59.2 mm long with the lanyard lug), to be confirmed by Kobi. | Decided (Tag), Draft (Buzzer) |
| ME-13 | Both Tag and Buzzer use a **CR2450** cell. PCBs are **1.0 mm** thick. | Decided |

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

## 5. Tag CAD (Fusion, v1 2026-12-13)
- Source: `cad/tag_enclosure.py`, a parametric Fusion script. Run it through the ClaudeRunner add-in (`fusion/addin`) by copying it into `fusion/queue`. All dimensions are Fusion user parameters (Modify > Change Parameters). The document is not saved in Fusion (Personal plan limit of 10 editable documents), so the script is the master.
- Outputs in `cad/tag/`: `Top_Shell` and `Bottom_Shell` as STEP and STL, plus `tag_enclosure.png` (assembly, Bottom_Shell see-through), `tag_enclosure_bottom.png` and `tag_enclosure_exploded.png`.
- PCB model: the script imports the EasyEDA export `cad/pcb/Tag_PCB.step` (2026-12-13) into PCB_ref. It needs no transform: the board is centred, its bottom face is at Z = 0 and the top side is +Z. If the file is missing, the old keep-out boxes are used instead. The export has no coin cell, so the script adds a CR2450N body (Ø24.5 × 5.0 mm).
- Measured from the STEP and the Renata datasheet:
  - Tallest top part: **D2 LED 2.12 mm** (LSGT676, centre (−0.76, 10.92)). Next: C1 1.30, AE1 1.10 (at (15.25, 1.52), rotated so its long side runs along Y), J1 1.01 (X −18.06…−14.06).
  - **BT1 SMTU2450N-LF**: frame 16.1 × 33.0 mm (X × Y), **7.51 mm** below the PCB (datasheet E = 7.5; A/B/C/D = 36.4/33.0/24.5/16.1). The contacts end 6.08 mm below the PCB; I took that as the cell's outer face (cell from −1.08 to −6.08). **Check this on a real holder with a cell fitted.**
- Parameters set from these: `top_clear` 2.7 (LED 2.12 + 0.5 = 2.62, rounded up to 2.7 for 3 mm of screw thread), `bt_h` 7.51 + `bt_clr` 0.2, `cell_face` 6.08, LED window at (−0.76, 10.92).
- Size: **Ø44.2 × 13.8 mm** (Z −8.9…+4.9), plus a 6 mm keyring lug on −X. Accepted by Kobi on 2026-12-13 (ME-12). The height comes mainly from the 7.5 mm holder.
- Clearances from the interference check: the LED is 0.58 mm below the roof, J1 1.27 mm. The BT1 frame is 0.20 mm above the floor and 1.25 mm from the bottom bosses. The only overlap is the planned one: the Ø18 rib presses 0.2 mm into the cell.
- Closure: 4 × **M2 × 10 pan-head self-tapping** screws from the bottom, with counterbores 2.9 mm deep and 3 mm of thread in the Top_Shell bosses. The screws are about 12 mm from the antenna.
- J1 (Molex 503480-0800 flip-lock FFC): only used with the case open (ME-11), so the actuator's travel is not modelled.

## 6. Buzzer CAD (Fusion, v1 2026-12-13)
- Source: `cad/buzzer_enclosure.py`, built the same way as the Tag (ClaudeRunner queue, user parameters, document not saved). It imports `cad/pcb/Buzzer_PCB.step` (EasyEDA export 2026-12-13) into PCB_ref and adds a CR2450N cell (centre (0, 5.08)) and the assumed motor body. The key slot, the motor lead groove and the lanyard lug are placed from the parameter values when the script runs, so re-run the script after changing them; everything else follows the parameters live.
- Outputs in `cad/buzzer/`: `Top_Shell` and `Bottom_Shell` as STEP and STL, plus `buzzer_enclosure.png`, `buzzer_enclosure_top.png`, `buzzer_enclosure_bottom.png`, `buzzer_enclosure_exploded.png`, `buzzer_enclosure_open.png` (Top_Shell hidden) and `buzzer_top_shell_inside.png` (key nub, piezo seal rib, motor cradle).
- Board data from the STEP: 30 × 50 mm, R5, holes Ø2.2 at (±11.81, ±21.79). Tallest top parts: **BZ1 3.02 mm** (12 × 12, centre (0, 6.73)), SW1 actuator 2.38 (centre (−0.12, 17.40)), D3 2.12 (7.49, 17.27), C1/C6–C8 1.30, AE1 1.10 at (0, −23.25). Bottom: only BT1 (7.51 mm, same SMTU2450N-LF as the Tag).
- Size: **34.2 × 54.2 × 14.6 mm** (Z −8.9…+5.7), 59.2 mm long with the lanyard lug. Roof 3.52 mm above the PCB (BZ1 3.02 + 0.5 mm air gap), floor as on the Tag. Wall 1.8, gap 0.3, outer corner R7.1.
- **Motor** (assumed Ø10 × 2.7 mm coin motor, leads soldered into J2): centre **(9.2, −5.5)**, beside BZ1 and over parts no taller than 1.05 mm (Q1 is 0.27 mm from the motor's edge in plan, under it only 0.5 mm parts). It sits in a Ø10.2 pocket 0.5 mm deep in the roof (0.7 mm skin left) and inside a 0.8 mm cradle ring 1.5 mm tall, so its own adhesive pad sticks it to the roof and the vibration goes straight into the Top_Shell. Motor Z 2.32…5.02: **no extra height**. 13.6 mm from AE1 in plan. A 1.5 mm wide, 0.4 mm deep lead groove in the roof runs from the pocket to above J2 and cuts a notch in the cradle.
- **Button**: cantilever key in the roof over SW1. Tongue 4.0 × 10.9 mm, 1.0 mm thick (roof thinned by 0.2 mm), running along X with the **hinge toward −X** (at X −9.0) and the tip at X +1.9, 0.5 mm U-slot around it. A Ø2 nub under the tongue, 8.9 mm from the hinge, ends 0.1 mm above the actuator (Z 3.48 vs 3.38). A hinge toward −Y was the first plan, but the piezo seal rib allows a hinge no lower than Y 12.8, which puts the nub only 4.6 mm from the hinge (about 5 N to press). Along X the tongue adds about 0.7 N (PETG) to the 1.6 N switch force.
- **Sound port**: 5 × Ø1.2 holes (centre plus four at ±2 mm) over the BZ1 centre, with an Ø11 × 0.8 mm sealing rib under the roof that rests on the piezo top (0.5 mm tall, 0 interference; `seal_press` adds a squeeze). The rib closes the 0.5 mm chamber so the sound goes out through the holes. The Murata drawing places the sound opening on the top face; its exact position is not clear from the catalogue, and the rib encloses everything within 4.7 mm of the centre.
- **LED**: Ø3 window over D3 with a 0.6 mm skin; D3 is 1.4 mm below the roof.
- Closure: 4 × **M2 × 10** pan-head self-tapping screws from the bottom, counterbores 3.73 mm deep, 3.8 mm of thread in the Top_Shell bosses. H3/H4 are 11.8 mm from the antenna; no metal or motor near the −Y end.
- Lanyard: lug 7 mm wide on the +Y end of the Bottom_Shell bed face, Ø3 hole. Set `lug_len` smaller (and re-run) for a shorter fob.
- Interference check (shells against all PCB parts, the motor and the cell): Top_Shell 0, motor against PCB parts 0, Bottom_Shell only the planned 0.2 mm press of the Ø18 rib into the cell (8.6 mm³). Closest: piezo seal rib 0.01 mm (touching by design), SW1 nub 0.10 mm, J1 0.25 mm to the ledge, D2 0.39 mm; BT1 0.20 mm above the floor.
- Printing as for the Tag (section 7): Top_Shell roof down, Bottom_Shell floor down. The print check finds only the four 0.2 mm sacrificial layers over the counterbores. The key nub, seal rib and cradle all grow up from the roof, and the pocket, groove and LED window ceilings face away from the bed.

## 7. Printing
- Orientation: **Top_Shell roof down, Bottom_Shell floor down**. Both print without supports. The keyring lug sits on the Bottom_Shell bed face, and its hole is vertical.
- Bed-facing outer edges have a 0.6 mm 45° chamfer. The outer edges at the split line have 0.5 mm fillets.
- The only bridges are the 0.2 mm sacrificial layers over the four Ø4.2 counterbores. Pierce them with a Ø2.4 drill or the screw.
- Rules used (FDM, 0.4 mm nozzle; this also suits JLC3DP SLA/MJF): wall ≥ 1.2 mm (main wall 1.8), features ≥ 0.8 mm (tongue, skirt, ledge, rib), tongue/groove clearance 0.2 mm, M2 pilot Ø1.7 with 1.4 mm wall around it, 0.5 mm boss root fillets, 0.6 mm LED window (3 layers).
- Settings: 0.2 mm layers, 4 perimeters, 30 % infill.
- Material: **PETG or ASA** for keys and bags and outdoor use. PLA creeps in a hot car.
- No heat-set inserts: the M2 screws self-tap into the bosses.

## 8. Open questions
1. Tag closure: 2 nylon M2 screws away from the antenna plus a snap, or a full snap-fit / twist-lock? (needs to open for cell change and re-pairing)
2. Which vibration motor (part number / size)? The Buzzer CAD assumes Ø10 × 2.7 mm with wire leads.
3. CAD tool preference (Fusion 360, FreeCAD, Onshape, OpenSCAD)?

Answered 2026-12-12: Tag use = keys and bags; CR2450 on both boards; 3D printed; battery held by bottom half; PCB 1.0 mm.

See [HISTORY.md](HISTORY.md) for the change log.
