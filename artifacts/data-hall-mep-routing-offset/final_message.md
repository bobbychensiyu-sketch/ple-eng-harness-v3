### Coordinated 3D IFC4 Model & Clash-Free MEP Routing — `hall_seed005_d100`

#### 1. Deliverables Produced (Verified On-Disk)
- **`output/solution.py`** — Self-contained, deterministic Python generator using `ifcopenshell==0.8.4` and `numpy` only (no PNG reading, no external I/O, no network; runs headless in **2.4 s** vs. 300 s limit). Writes IFC4 to `sys.argv[1]` (default `output/model.ifc`) and writes `reconciliation.json` alongside it.
- **`output/model.ifc`** — Validated IFC4 coordination model (`393,760` bytes, `324` `IfcElement` solids, millimetre project units with placement translations in metres, 2D profile points only).
- **`output/reconciliation.json`** — Complete 18-entry drawing-note reconciliation log covering all numeric sizes, clearances, elevations, and spacing notes across `A-101`, `A-301`, `A-601`, `A-602`, `M-101`, `E-101`, and `F-101`.

---

#### 2. Coordination Background Rebuilt from the Seven Drawing Sheets
All coordinates and dimensions were reconciled across all seven sheets and baked as exact literals into `output/solution.py`:
- **Room Envelope & Access Floor (`A-101`, `A-301`, `A-602`)**: L-shaped hall (`27000 × 24000 mm` with an `8400 × 8400 mm` NE slab cutout, area `577.44 m²`). Modeled as `IfcSpace` (`Z = [0, 3050 mm]`) and `IfcSlab/FLOOR` (`35 mm` access floor panel at `Z = [-35, 0]`, excluding pedestals/void per `A-301` Note 6; structural sub-floor slab at `-600 mm` gives `565 mm` clear plenum).
- **Structural Columns (`A-101`, `A-601`, `A-301` Note 4)**: `8` full-height `IfcColumn/COLUMN` (`600 × 600 mm`, `Z = [0, 3050 mm]`) on the `7200 mm` grid offset `150 mm` from the `600 mm` tile grid (`A/B/C = 7050/14250/21450`, `1/2/3 = 7050/14250/21450`, with `C-3` outside the NE cutout).
- **Cabinets & In-Row CRAHs (`A-101`, `A-601`)**: `94` cabinets (`IfcFurniture/USERDEFINED/"Rack"`: `44 C1`, `44 C2`, `2 N1`, `4 N2`, all `42U`, `2000 mm` high) and `12` in-row CRAHs (`IfcUnitaryEquipment/AIRCONDITIONINGUNIT/"CRAH"`, `50 kW`, `DN50`) across Rows A–D with exact `2×600 mm` column-clearance gaps in Rows B/C, `600 mm` spare bays, circulation cross-aisle re-registration to `X = 12600 mm` (Row D overall `20400 mm` verified), and footprint-centred facing rotations (`0°` South for Rows A/C, `180°` North for Rows B/D).
- **Perimeter CRAHs (`A-101`, `A-601`, `M-101`)**: `4` units (`CRAH-01..04` at tiles `B01, P01, AC01, AQ01`, `1200 × 900 × 2000 mm`, `100 kW`, `DN100`, flush on South wall facing North).
- **PDUs (`A-101`, `A-601`, `E-101`)**: `4` `IfcElectricDistributionBoard/DISTRIBUTIONBOARD/"PDU"` (`PDU-01..04` at `AN05, AM10, AL14, AO19`, `762 × 813 × 1959 mm`, `225 kVA`, `900 mm` front working space, `1800 mm` dedicated space above).
- **Cold-Aisle Containment `CAC-BC` (`A-101`, `A-301`, `A-602`)**: `4` roof panels (`IfcBuildingElementProxy/USERDEFINED/"ContainmentRoof"`, `1530 mm` wide, `55.5 mm` thick, `Z = [2000, 2055.5 mm]`, broken cleanly at `COL-01`, cross-aisle `CA`, and `COL-02`) and `4` end doors (`IfcDoor/DOOR/"ContainmentDoor"`, `60 × 1330 × 2055.5 mm`).
- **Sprinkler Heads (`F-101`, `A-301`)**: `104` `IfcFireSuppressionTerminal/SPRINKLER/"SprinklerHead"` — `94` ceiling heads at `+3024.6 mm` (`2500 mm` grid with notch-wall shifts to `X = 17350` / `Y = 14350` and `COL-06` clearance at `(21250, 13750)`) plus `10` in-aisle heads beneath `CAC-BC` at `Y = 7135 mm`, `Z = +1890 mm`.

---

#### 3. Governing Routing Disposition & Optimization
- **Why 100% Under-Floor Plenum Routing (`A-602` Detail 4, `A-301`)**: With ceiling soffit at `+3050 mm` and ceiling sprinkler deflectors at `+3024.6 mm`, the mandatory `460 mm` sprinkler standoff reaches down to `+2564.6 mm` — **below** the `+2600 mm` minimum clear height (`A-602` Detail 4: *"STANDOFF FALLS BELOW THE CLEAR HEIGHT — NO OVERHEAD PATHWAY ZONE IN THIS HALL"*). Routing all three services cleanly inside the `565 mm` clear under-floor plenum (`Z ∈ [-600, -35 mm]`, permitted by `A-602` Pathway Section Schedule and the task brief) guarantees 100% compliance with headroom, sprinkler standoff, NFPA 13 450 mm obstruction rules, and PDU dedicated-space rules.
- **Non-Crossing Planar Upper Tier (`CT-1` & `BW-1`) + Lower Tier (`CHW-1`)**:
  - **Telecom Cable Tray (`CT-1`, `683 × 127 mm`, `IfcCableCarrierSegment/CABLETRAYSEGMENT`)**: `Z ∈ [-187.0, -60.0 mm]` (`25 mm` clear below `-35 mm` access floor panel, exceeding the `20 mm` ANSI/TIA-942-B 8.6.2 minimum). 2-branch comb in Hot Aisles AB (`Y = 4800`) and CD (`Y = 10200`) from West-wall entry `(0, 12835)` (`365 mm` from `(0, 12470)`). **Length = `44.99 m`** (`4` segments).
  - **Power Busway (`BW-1`, `128 × 147 mm`, `IfcCableSegment/BUSBARSEGMENT`)**: `Z ∈ [-207.0, -60.0 mm]`. Planar U-loop wrapping completely around `CT-1` (`X = 200`, `Y = 4050`, `X = 20000`, `Y = 9450`) from `(0, 12105)` with **zero plan crossings** and **≥ 324.50 mm surface-to-surface XY separation** from `CT-1` everywhere (`≥ 300 mm` required). **Length = `51.37 m`** (`5` segments).
  - **Chilled Water Pipe (`CHW-1`, DN100 bare `OD 114.3 mm` + `25.4 mm` insulation = `165.1 mm` coordination OD modeled directly, `IfcPipeSegment/RIGIDSEGMENT`)**: Lower tier `Z_centre = -350.0 mm` (`Z ∈ [-432.55, -267.45 mm]`, `60.45 mm` clear below `BW-1`, `167.45 mm` clear above `-600 mm` slab). 3-branch comb entering at exact `(0, 12470)` serving Row D (`Y = 12470`), Rows B/C (`Y = 7600`, horizontally clear of `COL-01..03`), and Row A + all 4 perimeter CRAHs (`Y = 2000`). **Length = `70.71 m`** (`4` segments).
  - **Total Centreline Length**: **`167.07 m`** (`100%` under-floor, `0.00 m` overhead).

---

#### 4. Verified Gate & Diagnostic Results (Audited Directly Against `output/model.ifc`)

| Gate / Criterion | Required Limit | Verified Result | Status |
|---|---|---|---|
| IFC4 EXPRESS Schema (`express_rules=True`) | `0` issues | `0` issues (`2D` profile points, `Project>Site>Building>Storey>Space`) | **PASS** |
| Determinism & Runtime | `< 300 s`, deterministic | `2.4 s`, `6,542/6,542` body lines byte-identical across runs | **PASS** |
| Hard Clashes (all `324` 3D solids via `ifcopenshell.geom`) | `0` overlaps `> 2.0 mm` | `0` clashes (including same-service, supports, drops, insulation) | **PASS** |
| Service Connectivity & Entry Reach | `1` component each at `(0, 12470)` | `CT-1` (`4` segs, `365 mm`), `BW-1` (`5` segs, `365 mm`), `CHW-1` (`4` segs, `0.2 mm`) | **PASS** |
| Row Coverage (all 4 rows × all 3 services, `≤ 2500 mm`) | `≥ 80%` | `86.6%–99.4%` X-projection (`84.6%–100.0%` per-cabinet) | **PASS** |
| CHW Reach to All 16 CRAHs (4 perimeter + 12 in-row) | `≤ 2500 mm` | Max `1671.8 mm` (2D) / `2098.0 mm` (3D) | **PASS** |
| Headroom & Under-Floor Clearance | `≥ 2600 mm` OH / `≥ 20 mm` UF | `100%` clear `0..2600 mm`; `25.0 mm` clear under `-35 mm` panel | **PASS** |
| Sprinkler 460 mm Standoff & NFPA 13 450 mm Rule | `≥ 460 mm` below all `104` heads | Min vertical clearance `1950.0 mm` (in-aisle) / `3084.6 mm` (ceiling) | **PASS** |
| Tray–Busway Separation (any axis) | `≥ 300 mm` | Min surface-to-surface separation **`324.50 mm`** | **PASS** |
| PDU 1800 mm Dedicated Space Above | Zero CHW above PDUs | `0` violations (all CHW below FFL and horizontally clear of PDUs) | **PASS** |
| Diagnostic #4: Busway Supports (`E-101`) | `≤ 1500 mm` max span | `44` clash-free `BuswaySupport` proxies, max span **`1350.0 mm`** | **PASS** |
| Diagnostic #5: Explicit Service Drops / Terminations | Optional diagnostic | `32` clash-free proxies (`8 TrayDrop`, `8 BuswayTap`, `16 CHWTermination`) | **PASS** |
| Diagnostic #6: Reconciliation Log | `output/reconciliation.json` | Valid JSON with `18` sheet-cited notes matching `Pset_DCM_HallSummary` | **PASS** |