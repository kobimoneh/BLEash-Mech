# BLEash Mechanical – Change History

## 2026-12-13
- Buzzer enclosure v1 (`cad/buzzer_enclosure.py`): parametric two-part fob around the real Buzzer PCB STEP, 34.2 × 54.2 × 14.6 mm (59.2 mm with the lanyard lug). Coin motor (assumed Ø10 × 2.7) in a roof pocket and cradle at (9.2, −5.5) with no extra height, cantilever key over SW1 (hinged toward −X so the nub is 8.9 mm from the hinge), 5 sound holes and a sealing rib over BZ1, LED window over D3, M2 × 10 screws. No clashes except the planned cell press; prints without supports. STEP/STL and screenshots in `cad/buzzer/`. README §6 added; J2 must not get the header.
- Kobi accepted the Tag size Ø44.2 × 13.8 mm. ME-12 is now Decided for the Tag. Buzzer target changed to ≤ 34 × 54 × 16 mm (to be confirmed).
- Tag enclosure fitted to the real PCB: the script now imports Kobi's EasyEDA export `cad/pcb/Tag_PCB.step` and adds a CR2450N cell body. The Renata datasheet and the STEP give BT1 SMTU2450N-LF as 7.51 mm tall (not the assumed 5.8) with a 16.1 × 33.0 mm frame. The tallest top part is D2 at 2.12 mm. Bottom_Shell is 1.9 mm deeper, so the enclosure is now Ø44.2 × 13.8 mm. The screws are now M2 × 10. No clashes with the real parts except the planned 0.2 mm cell press.
- Fusion 360 set up for scripted CAD: ClaudeRunner add-in (`fusion/addin`) runs scripts dropped into `fusion/queue`. The queue, out and done folders are git-ignored.
- Tag enclosure v1 (`cad/tag_enclosure.py`): parametric two-part puck, Ø44.2 × 11.9 mm, made FDM-printable without supports (roof down / floor down, 0.6 mm bed chamfers, 1.8 mm wall, 0.8 mm tongue with 0.2 mm clearance, sacrificial layer over the counterbores). Keyring lug moved to the Bottom_Shell bed face so it needs no support. 4 × M2 × 8 screws from below. STEP/STL and screenshots in `cad/tag/`. README §5–6 added.

## 2026-12-12
- Tag board data updated from the HW thread: outline grown to Ø40 mm, BT1 = SMTU2450N-LF centred on the bottom, holes H1–H4 at (±11.5, ±11.5) mm, both PCBs 1.0 mm 4-layer. Tag enclosure target is now Ø44 × 11 mm.
- Kobi's decisions: Tag for keys and bags; CR2450 on both Tag and Buzzer (Tag BT1 to change from SMTU2032-C to SMTU2450N-LF, requested from the HW thread); 3D printed; cell held in its holder by the bottom half of the enclosure, no battery door; PCBs 1.0 mm thick. README ME-3, ME-4, ME-10, ME-13 and concepts updated.
- Created the Mech folder docs (README.md, HISTORY.md).
- Extracted board outlines, mounting holes and key part positions for Tag_PCB and Buzzer_PCB from `HW\backup\ProPrj_BLEash_2026-12-12.epro2` (README §3).
- Drafted enclosure requirements ME-1 to ME-12 and concepts for the Tag (round puck) and Buzzer (key fob). Open questions listed in README §5.
- Found: Tag battery holder footprint is SMTU2032-C (CR2032), HW docs say CR2450. Buzzer BZ1 is a Murata PKLCS1212E4001 piezo. Buzzer motor is off-board on J2.
