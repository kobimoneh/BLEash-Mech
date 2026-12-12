# BLEash Mechanical – Change History

## 2026-12-12
- Tag board data updated from the HW thread: outline grown to Ø40 mm, BT1 = SMTU2450N-LF centred on the bottom, holes H1–H4 at (±11.5, ±11.5) mm, both PCBs 1.0 mm 4-layer. Tag enclosure target is now Ø44 × 11 mm.
- Kobi's decisions: Tag for keys and bags; CR2450 on both Tag and Buzzer (Tag BT1 to change from SMTU2032-C to SMTU2450N-LF, requested from the HW thread); 3D printed; cell held in its holder by the bottom half of the enclosure, no battery door; PCBs 1.0 mm thick. README ME-3, ME-4, ME-10, ME-13 and concepts updated.
- Created the Mech folder docs (README.md, HISTORY.md).
- Extracted board outlines, mounting holes and key part positions for Tag_PCB and Buzzer_PCB from `HW\backup\ProPrj_BLEash_2026-12-12.epro2` (README §3).
- Drafted enclosure requirements ME-1 to ME-12 and concepts for the Tag (round puck) and Buzzer (key fob). Open questions listed in README §5.
- Found: Tag battery holder footprint is SMTU2032-C (CR2032), HW docs say CR2450. Buzzer BZ1 is a Murata PKLCS1212E4001 piezo. Buzzer motor is off-board on J2.
