The delegated seismic lateral load-path design package for **Building B — Continental Divide Data Center (Lewis and Clark County, Montana)** is complete, verified against **DAP-2 Rev 1** across all required and held-out load cases, and packaged flat (no enclosing folder) at:

- `/filesystem/final_batch4__structural_task6_seismic_diaphragm_shear__blind/output/submission.zip` (52,253 bytes)

### Deliverables Included in `output/submission.zip`

| File | Contents & Verification Status |
|---|---|
| `design_record.json` | Machine-readable LRFD design, seismic basis, 79-panel as-built piers/spandrels, 12 deck zones, 20 chord/collector lines, wall connections/subdiaphragms, erection bracing, 9 resolved document conflicts, and all `S01`–`S12` reported quantities; 100% schema match with zero nulls. |
| `diaphragm_plan.dxf` | Two complete roof plan views in feet (**E-W** and **N-S** loading) on all required layers (`DIAPHRAGM_SHEAR`, `WALL_FORCE`, `CHORD`, `COLLECTOR`, `DECK_ZONE`, `GRID`, `TITLE`, plus `OPENING`, `NOTE`), showing distributed diaphragm forces $w_{px}$ (plf), zone unit shears and patterns, applied wall loads $F_x$ (kips), chords/collectors/drag struts with design axial forces, revision block, and explicit **LRFD** designation; visually verified from the final zip. |
| `seismic_calculations.xlsx` | Six sheets (`WEIGHTS`, `BASE_SHEAR`, `DIAPHRAGM_FORCES`, `WALL_FORCES`, `PARAPET_ANCHORAGE`, `CHORD_FORCES`) containing 166 live Excel formulas with populated cached values, zero formula errors, and exact reconciliation with `design_record.json`. |
| `constraint_register.xlsx` | Sheet `CONSTRAINT REGISTER` with **64 governing requirements** (61 hard, 3 soft) traced strictly to active governing Building B seismic documents and standards, with **zero** superseded, Building A, Parcel 4B, or wind-memorandum citations. |
| `design_basis.md` | Complete 9-section design basis narrative citing every governing clause, SFRS cost-efficiency justification, all 9 document conflicts resolved, DAP-2 verification, wall anchorage/parapet cantilever mechanics, governing check per wall line, installed cost vs. capital cap, and rejected alternatives. |

---

### Governing Seismic Basis, Scope Boundaries & Document Conflict Resolutions

- **Governing Codes & Format:** 2024 IBC (ARM 24.301.131), ASCE/SEI 7-22, ACI 318-19, AISI S310, and AISC 360-22 (`SDC-02 Rev 2 §1`), consistently designed in **LRFD** (`SDC-02 Rev 2 §9`).
- **Risk Category & Ground Motion:** **Risk Category III ($I_e = 1.25$)** per `OBD-CDDC-B Rev 4 §1.4` and `SDC-02 Rev 2 §2` (911 emergency communications tenant, superseding schematic Risk Category II); **Site Class D** ($V_{s,100} = 905\text{ ft/s}$) per `GEO-2026-071 §4`; **$S_{DS} = 0.44\text{ g}$, $S_{D1} = 0.24\text{ g}$, $T_L = 6\text{ s}$, Seismic Design Category D** (governed by $S_{D1} = 0.24 \ge 0.20$ under ASCE/SEI 7-22 Table 11.6-2) per `USGS_ASCE7-22_RiskCatIII_SiteClassD_46.6832_-111.9756.json`.
- **Explicitly Excluded / Superseded Sources (not applied and not cited in `constraint_register.xlsx`):** `GEO-2019-118` and `USGS_ASCE7-16` (adjacent Parcel 4B, Site Class C, ASCE 7-16), `USGS_ASCE7-22_RiskCatII` (superseded Risk Cat II), `90_archive/A-101_REV1_SUPERSEDED` (missing RTU-5 & RTU-6), `90_archive/SM-2019-04` (Building A), and `90_archive/WM-2026-09` (wind base shears 184/138 kips do not govern).
- **As-Built Geometry Verified via 3D Point Cloud:** Registering `ScanB_2026-08-07_interior.ply` to `CP_control_points.csv` (`CDDC-SV-2026-041`, RMSE = 0.0040 ft) confirmed all three field modifications accepted by `RFI-041`, `ERL-2026-08`, and `PCS-014 Rev B`:
  - **South wall:** `D-3` widened to **15.5 ft** (`[78.0, 93.5]`), `D-4` shifted 1.5 ft east (`[109.5, 123.5]`), reducing pier `S-P5` to **14.5 ft** (`[123.5, 138.0]`).
  - **North wall:** louver `L-2` recast to **16.0 ft** (`[154.0, 170.0]`, spandrel solid height fraction $18/28$), leaving `N-P3 = 82.0 ft` and `N-P4 = 70.0 ft`.
  - **West wall:** electrical yard opening `EY-1` widened on site to **44.0 ft** (`[66.0, 110.0]`), leaving `W-P3 = 70.0 ft`.
  - Total erected shell: **79 precast panels** (19 S, 27 N, 14 W, 19 E).

---

### Selected Lateral System & Verified Engineering Results (LRFD)

1. **SFRS (`ASCE/SEI 7-22 Table 12.2-1 Row A.6` / `UFC 3-301-01 Table 3-1 Row A.6`):**
   - **Intermediate precast shear walls (`intermediate_precast`)**: $R = 4$, $C_d = 4$, tabulated $\Omega_0 = 2.5$ reduced to **$\Omega_0 = 2.0$** for collectors/drag struts under **Table 12.2-1 Footnote b** and **§12.3.1.1** (`SDC-02 §4`). Permitted in SDC D up to $h_n = 40\text{ ft}$ ($h_n = 28.0\text{ ft} \le 40\text{ ft}$). Ordinary precast is **NP** in SDC D; Special precast ($4,120/panel premium) exceeds the $395,000 capital cap.
2. **Weights, Base Shear & Diaphragm Forces (`ASCE/SEI 7-22 §§12.8, 12.10.1–12.10.2`; `FEMA P-2192-V1 §7.6.1`):**
   - Wall tributary height with 3 ft parapet cantilever: $h_{\text{trib}} = 31^2/(2\times 28) = \mathbf{17.1607\text{ ft}}$ ($1,716.07\text{ plf}$); parapet transfer $= 100 \times 3 \times 29.5 / 28 = \mathbf{316.07\text{ plf}}$ on all four walls.
   - Base seismic weight: $W = \mathbf{2,270.50\text{ kips}}$ (net roof 784.0 k + 6 Phase 1 RTUs 45.0 k + 4 walls 1,441.5 k); Future ($S07$–$S10$): $W = \mathbf{2,286.50\text{ kips}}$.
   - $T_a = 0.020(28)^{0.75} = \mathbf{0.2434\text{ s}}$; $C_s = 0.44/(4/1.25) = \mathbf{0.1375}$; base shear $V = \mathbf{312.19\text{ kips}}$ (base) / $314.39\text{ kips}$ (future).
   - Traditional diaphragm design force ($F_{px}/w_{px} = 0.1375$, within $[0.110, 0.220]$):
     - **E-W (X):** $w_{px,X} = 1,446.79\text{ kips}$, $F_{px,X} = 198.93\text{ kips}$, span $= 180\text{ ft}$, **$w_{px,X} = 1,105.18\text{ plf}$**.
     - **N-S (Y):** $w_{px,Y} = 1,652.71\text{ kips}$, $F_{px,Y} = 227.25\text{ kips}$, span $= 240\text{ ft}$, **$w_{px,Y} = 946.87\text{ plf}$**.
3. **DAP-2 Analysis Verification & Envelope Demands:**
   - Stage A matches **DAP-2 Appendix A (VP-1)** to full published precision ($k_{\text{seg}} = 1,279.4\text{ kip/in}$, isolated $769.2\text{ kip/in}$, joint shears $0.2630 / 0.2527\text{ kip/kip}$, panel 1 axial $0.2630\text{ kip/kip}$, base moment $88.91\text{ kip-in/kip}$).
   - Analyzed as the **envelope of flexible, rigid ($10^7$ membrane stiffness), and semi-rigid** models (`PR-07`, `DAP-2 §6.3`) across all 12 required cases (`S01`–`S12`) **plus all 12 held-out sign/stage/100-30 combinations** (24 total cases).
   - **Deck Attachment Zones (`BDS-2026-DT Table 4`, LRFD $\phi = 0.60$):** `Z1 = P5` (1,101 plf, max 978.3 plf, DCR = 0.889), `Z7 = P3` (663 plf, max 391.4 plf, DCR = 0.590), `Z2–Z6, Z8–Z12 = P4` (852 plf, max 817.4 plf in `Z4`, DCR = 0.959).
   - **Chords, Collectors & Opening Framing (All 20 Lines):** Continuous **`C1` (`L4x4x3/8`, A36, $\phi P_n = 92.66\text{ kips}$)** on all 4 perimeter chords (`CH-*`, max 56.0 kips, DCR = 0.604), all 8 roof opening chords (`OP-*`, max $\Omega_0$-amplified 11.4 kips), and all 8 perimeter drag struts (`DR-*`, required across wall openings $\ge 12\text{ ft}$ wide on every wall half; max $\Omega_0$-amplified 32.1 kips on `DR-W2`, DCR = 0.346).
   - **Panel Joints & Base Tie-Downs (`RPC-CAT-2026 §§2, 5`, LRFD $\phi = 0.75$):** Isolated panel piers (**`JC0`, 0 connectors/joint**) eliminate $22k–$71k in joint connector cost while maintaining low drift and lower tie-down demand. Base tie-downs govern all four walls: **S = `BA2`** (54.56 / 66.0 k, DCR = 0.827), **N = `BA1`** (31.61 / 33.0 k, DCR = 0.958), **W = `BA2`** (49.90 / 66.0 k, DCR = 0.756), **E = `BA2`** (42.98 / 66.0 k, DCR = 0.651).
   - **Out-of-Plane Wall Anchorage & Subdiaphragms (`ASCE/SEI 7-22 §§12.11.2.1–12.11.2.2.1`, `UFC 3-301-01 Fig. 3-1`):** $k_a = \min(1 + L_f/100, 2.0) = 2.0$ ($L_f = 240, 180\text{ ft}$); code floor $0.2 k_a I_e W_p$ governs over $0.4 S_{DS} k_a I_e W_p$ ($0.176 < 0.20$), yielding **$F_p = 858.04\text{ plf}$**. Selected **`WA2` @ 10.0 ft o.c.** ($\phi T_n = 13.95\text{ kips}$ vs. 8.58 kips demand, DCR = 0.615; also satisfies 1.4× steel factor at 12.01 kips). Perimeter subdiaphragms **30.0 ft × 30.0 ft** ($L/d = 1.0 \le 2.5$) clear both roof openings RO-1 and RO-2.
   - **Deflection, Drift & Erection Bracing (`SDC-02 §7`, `ERC-07`, `29 CFR 1926.704(a)`):** Maximum semi-rigid amplified diaphragm + wall deflection $C_d \delta / I_e$ is **3.314 in** across `S01`–`S12` (**3.690 in** component / **3.844 in** scalar across all 24 cases including held-out `erection Y +1 100/30`), strictly below the **4.00 in** limit. Maximum wall storey drift is **0.187 in** $\ll$ **5.04 in** ($0.015 h_{sx}$). Temporary raking braces specified at **12.0 kip** capacity and **20.0 ft** maximum spacing.
   - **Installed Cost (`PROC-114 Rev 2`):** **$321,742.00** (deck $76,072 + chords/collectors $23,712 + joint connectors $0 + base tie-downs $61,360 + wall anchors $14,448 + SFRS detailing premium $146,150), **$73,258 (18.5%) under the $395,000 capital cap**.