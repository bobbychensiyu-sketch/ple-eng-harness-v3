The complete electrical device takeoff and priced bill of materials for **Meridian Data Center — Phase 1, Data Hall 1** has been compiled, independently verified against all drawings, specifications, addenda, and criteria clauses, and packaged into the required deliverable archive:

- **Deliverable:** `/filesystem/final_batch4__electrical_task17_ec_0205_d100__blind/output/submission.zip` (15,077 bytes; 5 files at archive root: `takeoff.csv`, `locations.csv`, `bom.csv`, `register.csv`, `basis.md`).

---

### 1. Governing Issue & Scope Dispositions

- **Governing Issue (Convention C6 / Clause E-07):** All 17 drawing sheets carry Rev 1 (`2026-07-24`, Issued for Construction) and Rev 2 (`2026-07-27`: `IN-ROW CRAH UNITS ADDED` on architectural/MEP sheets; `ADDENDUM 1 — SEE CLOUDS` on electrical plans). **Addendum No. 02** (`addenda/ADD-02_addendum_two.md`, dated `2026-08-07`) postdates Rev 2 on every sheet and therefore governs for Item 02-1:
  - **Deleted:** 4 duplex receptacles (`R1`) inside the Revision 2 cloud in Grid Bay `A1` on `E-201` serving withdrawn cabinet positions (2 in `DRY-MASONRY`, 2 in `RATED-2HR`). The 4 weather-resistant receptacles (`R5`) in the Entry Vestibule and the emergency receptacle (`R6`) are unaffected.
  - **Added:** 2 quadraplex receptacles (`R2`) on `E-201` at the positions of the 1st and 2nd deleted `R1` receptacles measured from the south (both in Grid Bay `A1`, nearest South exterior masonry wall `W-S` / `P2` → `DRY-MASONRY`).
- **In-Scope Keyed-Note Censuses (Convention C5 / Clause E-06 — 46 devices):**
  - **Keynote `<1>` (`E-211`, echoed on `E-201`–`E-204`):** 1 visible notification appliance (`F1`) at each structural column bay on the North (`D1`–`D4`) and South (`A1`–`A4`) walls = **8 × `F1`** (`DRY-MASONRY`, wall type `P2` on `A-102`), recorded once on `E-211`.
  - **Keynote `<2>` (`E-201`–`E-204`):** 1 weather-resistant receptacle (`R5`) within 7.6 m of each CRAH unit = **28 × `R5`** (4 perimeter `CRAH-01`–`CRAH-04` + 24 in-row units across Rows A–F per Rev 2 `A-101`, `A-102`, `M-101`, and `E-211`), assigned condition **`DRY-STUD`** per `task.md` (*drawn nowhere, note names no wall → `DRY-STUD`*), carrying `DEV-GFCI-20` per `E-002`.
  - **Keynote `<3>` (`E-201`–`E-204`):** 1 two-gang recessed floor box (`R7`) at each PDU = **6 × `R7`** (`PDU-01`–`PDU-06` per `A-101`, `A-102`, `A-601`), assigned condition **`ACCESS-FLOOR`** per `E-002`.
  - **Keynote `<4>` (`E-211`):** 1 visible notification appliance (`F1`) at each egress door (`A-102` Door Schedule `EGRESS = YES`: `D-01`, `D-02`, `D-04`, `D-05`; `D-03` is `EGRESS = NO` and excluded) = **4 × `F1`** (`D-01` Bay `A1` and `D-02` Bay `D1` in `P-R1`/`P3` → `RATED-2HR`; `D-04` Bay `A1` in `W-W`/`P1` and `D-05` Bay `B4` in `W-E`/`P1` → `DRY-STUD`), recorded on `E-211`.
- **Enlarged Plans & Match Lines (Conventions C1 & C7 / Clauses E-05 & E-08):** All 8 electrical plans (`E-201`–`E-204`, `E-211`, `E-231`–`E-233`, including all 14 enlarged panels) were projected into the common `A-102` coordinate system. Screened reference devices beyond Match Lines A and B were excluded; zero cross-sheet duplicates exist.
- **Explicit Exclusions:**
  - **Unused Legend Marks (Clause E-03):** `R8` (50 A receptacle) and `F6` (projected beam smoke detector) have `0` drawn and `0` keyed-note instances (`quantity = 0` in `takeoff.csv`, absent from `locations.csv` and `bom.csv`).
  - **Unresolved Non-Legend Symbols (Clauses E-04 & E-04b):** Two instances of a **square with an inscribed 45° diamond** (not defined in `E-001`, distinct from `R7`'s square-with-inscribed-circle) appear on **`E-232`** (`PDU GALLERY — 2 OF 7`, Grid Bay **`A4`**) and **`E-233`** (`PDU GALLERY — 6 OF 7`, Grid Bay **`C4`**). Both carry zero quantity in `takeoff.csv`, `locations.csv`, and `bom.csv`, and are documented in `basis.md`.
  - **While-in-Use Hoods (`task.md` & Clause E-13):** `product_data/device_catalogue_2026.md` carries no extra-duty while-in-use hood or gasketed cover; per `task.md`, the spec requirement (`UFGS 26 20 00` 2.12.2 & 2.9 h; Spec `26 20 00` 2.3 & 2.5) is stated in `basis.md` with no BOM line carried for the hood, while all damp/WR receptacles carry `DEV-GFCI-20`.
  - **Division 23 Duct Smoke Detector Material (Spec `28 31 76` 1.3):** All 27 drawn `D1` detectors (25 on `E-211`, 1 on `E-231`, 1 on `E-232`; `CRAH-F01` on `E-211` has only `F4` drawn and no `D1`) are carried under `CEILING` with `INS-DUCT-DET` (Division 26 installation, wiring, and interlock labour only; detector furnished under Division 23).

---

### 2. Verified Device Takeoff (`takeoff.csv` & `locations.csv` — 242 Total Devices)

| Type Mark | Description | Qty | Sheets Counted From |
|---|---|---:|---|
| `R1` | RECEPTACLE, DUPLEX, 20 A, 125 V, WALL-MOUNTED | 51 | E-201 (7 post-ADD-02), E-202 (14), E-203 (4), E-204 (4), E-231 (9), E-232 (7), E-233 (6) |
| `R2` | RECEPTACLE, QUADRAPLEX, 20 A, 125 V, WALL-MOUNTED | 8 | E-201 (2 via ADD-02), E-232 (3), E-233 (3) |
| `R3` | RECEPTACLE, DUPLEX, GROUND-FAULT CIRCUIT INTERRUPTER, 20 A | 8 | E-231 (3), E-232 (3), E-233 (2) |
| `R4` | RECEPTACLE, DUPLEX, ISOLATED GROUND, 20 A, 125 V | 6 | E-202 (4), E-233 (2) |
| `R5` | RECEPTACLE, DUPLEX, WEATHER-RESISTANT, WITH EXTRA-DUTY WHILE-IN-USE COVER | 32 | E-201 (4 drawn + 16 KN2), E-202 (8 KN2), E-203 (2 KN2), E-204 (2 KN2) |
| `R6` | RECEPTACLE, DUPLEX, EMERGENCY BRANCH, 20 A, 125 V | 4 | E-201 (1), E-203 (1), E-231 (1), E-233 (1) |
| `R7` | BOX, OUTLET, FLOOR, TWO-GANG, IN ACCESS FLOOR | 6 | E-202 (5 KN3), E-204 (1 KN3) |
| `R8` | RECEPTACLE, SINGLE, 50 A, 250 V, WALL-MOUNTED | 0 | None |
| `J1` | BOX, JUNCTION, 100 MM SQUARE, CONCEALED | 38 | E-201 (11), E-202 (7), E-203 (7), E-204 (8), E-231 (4), E-232 (1) |
| `P1` | BOX, PULL, 300 X 300 X 150 MM, SURFACE | 7 | E-201 (1), E-202 (1), E-203 (1), E-231 (2), E-232 (1), E-233 (1) |
| `F1` | APPLIANCE, NOTIFICATION, VISIBLE, WALL-MOUNTED | 12 | E-211 (8 KN1 + 4 KN4) |
| `F2` | APPLIANCE, NOTIFICATION, AUDIBLE-VISIBLE, WALL-MOUNTED | 4 | E-211 (1), E-231 (2), E-233 (1) |
| `F3` | STATION, MANUAL, FIRE ALARM, WALL-MOUNTED | 3 | E-211 (2), E-233 (1) |
| `F4` | DETECTOR, SMOKE, PHOTOELECTRIC, CEILING-MOUNTED | 6 | E-211 (6) |
| `F5` | DETECTOR, SMOKE, PHOTOELECTRIC, IN ACCESS FLOOR | 30 | E-211 (25), E-232 (2), E-233 (3) |
| `F6` | DETECTOR, SMOKE, PROJECTED BEAM, WALL-MOUNTED | 0 | None |
| `D1` | DETECTOR, SMOKE, DUCT, FURNISHED UNDER DIVISION 23 | 27 | E-211 (25), E-231 (1), E-232 (1) |
| **TOTAL** | **15 Active Type Marks (2 Zero-Count Marks)** | **242** | **141 aggregated rows in `locations.csv`** |

---

### 3. Priced Bill of Materials & Compliance Verification (`bom.csv` & `register.csv`)

Every `(type_mark, condition)` pair uses the lowest-cost assembly permitted by `spec/07_84_00_firestopping.md`, `spec/26_05_33_raceways_and_boxes.md`, `spec/26_20_00_wiring_devices.md`, `spec/28_31_76_fire_detection_and_alarm.md`, `UFGS 26 20 00`, `UFGS 28 31 76`, `UFC 3-520-01`, and `UFC 3-600-01` (including `DEV-DUP-20` multiplicity `2` for quadraplex `R2` and two-gang floor box `R7`, `ACC-FIRESTOP-PAD` on all 29 `RATED-2HR` boxes, `ACC-IG-CONDUCTOR` on all 6 `R4` devices, dedicated separate `BOX-4SQ-15` boxes for all 4 `R6` emergency devices, `BOX-MAS-4KO` with no plaster ring for all 48 `DRY-MASONRY` boxes, and `DEV-GFCI-20` on all 43 GFCI/WR/DAMP receptacles).

- **Basket Total (Work Required — Attribution Rows Only, Clauses E-20 & E-21):** **`$17,995.21`**
- **Purchase Total (With ≥5% Owner Spare Stock & Whole-Carton Rounding, Clauses E-18 & E-19):** `$21,168.10`
- **Final-Bytes Verification (`submission.zip`):** Programmatically verified 100% pass across all 23 clauses (`E-01` through `E-22`, including `E-04b`) directly from the on-disk archive: exact schema headers, 100% `takeoff.csv` ↔ `locations.csv` ↔ `bom.csv` reconciliation, exact per-item band rates from `product_data/price_list_2026Q2.md`, exact `qty * unit_price = extended_price`, `buy_qty >= 1.05 * req_qty` and `buy_qty % carton == 0` on all 17 catalogue items, and zero stray files in `output/`.