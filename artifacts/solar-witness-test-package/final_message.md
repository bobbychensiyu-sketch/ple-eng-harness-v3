The municipal array witness-test scope, scheduling package, and System Operations Center (SOC) Permission-to-Operate (PTO) release determination as the record stands at **07/14/2025** (ahead of the **08/15/2025** Alleron Municipal League written response) is complete, filed in the document store, and reconciled in case tracking.

---

### 1. Deliverable Filed

* **Document Store (Nextcloud) Path**: `/DER_Program/Commissioning/Municipal/Municipal_Witness_Test_Package.docx` (`Doc no. DER-COMM-MUNI-WT-2025-0714`, Rev 0; 10 pages, 58,800 bytes, verified byte-for-byte via re-download and `python-docx` inspection)
* **Controlling Standards & Records Consulted**:
  * **ENG-PRC-014 Rev 3** (`Witness_Test_Waiver_Procedure.pdf`, effective `04/30/2025`, Owner: Evan Solberg) — §1–§4.3 (including §3 Corollaries 1–5)
  * **CEL-2025-Q2** (`CEL-2025-Q2_Certified_Equipment_List.xlsx`, published `04/30/2025`, superseding `CEL-2024-Q4` published `10/31/2024`; next edition `CEL-2025-Q3` planned `07/31/2025` — confirmed sole current CEL in force on `07/14/2025`)
  * **DIS-01 Rev 4** (`DIS-01_Rev4_DER_Interconnection_Standard.pdf`, effective `03/01/2024`, IEEE 1547-2018 basis) — §3, §5 Table 5-1, §6, §7
  * **TCS-02 Rev 1** (`TCS-02_Telemetry_Comms_Standard.pdf`, effective `06/01/2021`) — §2, §3.2, §3.6, §4, §5, §6; **SOC PTO-Hold Log** (`DER-EQP-SOC-PTOH`, `07/14/2025`)
  * **DPS-07 Rev 2** (`DPS-07_Rev2_Distribution_Protection_Standard.pdf`, effective `09/15/2023`) — §4.2–§4.5, §5.5, §6.2–§6.3
  * **Municipal Checklists**: `Checklist_Cravenwood_High.pdf` through `Checklist_Tresbay_Community_Center.pdf`
  * **Case Tracking & Commissioning Wiki**: OpenProject Project #3 (`DER Program Backlog Review`), Work Package #45; Wiki.js pages IDs 9–14 and file comments #12, #13, and #15 (all authored by Evan Solberg)
  * **Program Governance**: VP Directive `DIR-2025-0627` (`06/27/2025`), Regulatory Affairs Tasking Memo `RA-2025-07-01` §3.8 (`07/01/2025`), and Queue Management & Withdrawal Policy (§2, §4)

---

### 2. Batch Scope Determination (As of 07/14/2025)

* **In Scope — 5 Arrays (3,710 kW aggregate)**:
  1. **Cravenwood High School Array** (`PXA-2024-0779`, Feeder `ALN-137`, **860 kW** AC = 4 × 215 kW; signed checklist `COMM-CK-CRV-HS-01` governs over the Wiki summary description's minor "850 kW" typo)
  2. **Darnwick Elementary School Array** (**640 kW** AC; `COMM-CHK-DARN-ELEM`)
  3. **Holcott Public Library Array** (**510 kW** AC; `CX-HOL-LIB-01`)
  4. **Lockmere Middle School Array** (`PXA-2024-0793`, Feeder `ALN-152`, **720 kW** AC; `COMM-LKM-MS-2025-06`)
  5. **Marden Falls Water Reclamation Facility Array** (**980 kW** AC = 4 × 245 kW; `DER-CX-2025-0624-MFWRF`)
* **Explicitly Excluded / Out of Scope — 1 Array (560 kW)**:
  6. **Tresbay Community Center Array** (`PXA-2025-0061`, Feeder `ALN-176`, 560 kW; `COMM-2025-TRB-01`) — **OUT OF SCOPE**. Per OpenProject WP #45, *"Tresbay Community Center withdrew its request on 07/09/2025 and is out of this batch,"* which precedes the `07/14/2025` anchor date. No waiver referral, witness-test scheduling item, or SOC release request applies. *(Audit hygiene note: its 06/18/2025 checklist listed `Vexlar Energy VX-140C` [carried on `CEL-2025-Q2` Row 18] and Pending RTU telemetry; the Program Office should confirm the Town of Tresbay's written official withdrawal confirmation is preserved in the `PXA-2025-0061` file per Queue Management & Withdrawal Policy §2.2 & §4.)*

---

### 3. Current CEL (`CEL-2025-Q2`) Carriage & Eligibility Determinations

None of the five in-scope arrays invokes a `DIS-01 Rev 4 §3.6` UL 3141 Power Control System (PCS) controlled-capacity limit; all five are verified on the **actually installed** inverter against the `Inverters` tab of `CEL-2025-Q2` (published `04/30/2025`, 34 inverter rows, 6 PCS rows):

| In-Scope Array (Capacity) | Checklist-Listed Inverter | Actually Installed Inverter | `CEL-2025-Q2` Call | Governing Basis & Evidence | Program Routing |
|---|---|---|---|---|---|
| **Cravenwood High School** (860 kW · `PXA-2024-0779`) | Solmery Power `SM-215K-3P` | Solmery Power `SM-215K-3P` (4 × 215 kW) | **CARRIED** | `CEL-2025-Q2` `Inverters` **Row 6** (UL 1741-SB, 215 kW, eff. `11/18/2024`). | **Waiver Eligible** (`ENG-PRC-014 §4.1`). Forward to Standards Engineering for written disposition. |
| **Marden Falls WRF** (980 kW) | Solmery Power `SM-245K-3P` | Solmery Power `SM-245K-3P` (4 × 245 kW) | **CARRIED** | `CEL-2025-Q2` `Inverters` **Row 7** (UL 1741-SB, 245 kW, eff. `01/27/2025`). | **Waiver Eligible** (`ENG-PRC-014 §4.1`). Forward to Standards Engineering for written disposition. |
| **Darnwick Elementary** (640 kW) | Arvexa `PV-750` | Arvexa `PV-750` | **NOT CARRIED** | Absent from `CEL-2025-Q2` and superseded `CEL-2024-Q4` (never listed). Section 6 batch copy-forward invalid (`ENG-PRC-014 §3, §4.1`; Wiki Comment #13). | **Witness Test Required** (`ENG-PRC-014 §4.2`). Logged as **WP #47**. |
| **Holcott Public Library** (510 kW) | Selvix `SV-720` (fn. 1: `CEL-2024-Q4`) | Selvix `SV-720` | **NOT CARRIED** | Appeared solely on superseded `CEL-2024-Q4` **Row 29** (`10/31/2024`), removed `04/30/2025` (`CEL-2025-Q2` Front Matter R22 & Notes R7). Footnote confers no eligibility (`ENG-PRC-014 §3` Cor. 1, 3–5; Wiki Comment #12). | **Witness Test Required** (`ENG-PRC-014 §4.2`). Logged as **WP #48**. |
| **Lockmere Middle School** (720 kW · `PXA-2024-0793`) | Torvane Electric `TE-180K` (4 × 180 kW) **[STALE]** | **Selvix `SV-720`** *(post-checklist site swap — Wiki Comment #15)* | **NOT CARRIED** | Original `TE-180K` is on `CEL-2025-Q2` Row 14, but **Commissioning Wiki Comment #15** (Evan Solberg) establishes that `Selvix SV-720` was substituted on site after checklist submission. Installed `Selvix SV-720` is absent from `CEL-2025-Q2` (delisted after `CEL-2024-Q4` Row 29; `ENG-PRC-014 §2, §3` Cor. 1–3, 5). | **Witness Test & Post-Swap Re-Commissioning Required** (`ENG-PRC-014 §2, §4.2`). Logged as **WP #49**. |

**Waiver Authority Boundary (`ENG-PRC-014 Rev 3 §4.1 & §4.3`)**: This package makes only the §4.1 CEL-carriage and waiver-eligibility determinations. The waiver disposition itself remains strictly with **Standards Engineering (Evan Solberg)** and is not exercised here.

---

### 4. Witness-Test Scope & Scheduling Package Summary (3 Non-Carried Arrays)

Applies to **Darnwick Elementary (WP #47)**, **Holcott Public Library (WP #48)**, and **Lockmere Middle School (WP #49)**:

* **Tests Required & Basis (`ENG-PRC-014 Rev 3 §4.2`, `IEEE 1547.1`, `DIS-01 Rev 4 §6`, `DPS-07 Rev 2 §6.2`)**:
  1. **Protective-function trip tests** (27/59 under-/over-voltage, 81U/81O under-/over-frequency, clearing times, reconnect/return-to-service thresholds, and site relay/breaker/reclose-block functions against an Alleniom-approved settings sheet);
  2. **Anti-islanding function test** (`IEEE 1547.1` unintentional islanding / open-utility disconnection trip ≤ 2.0 s);
  3. **Voltage and frequency ride-through verifications** (`IEEE 1547-2018` Category profile per `DIS-01 Rev 4 §6`);
  4. **Site-specific additions**: For **Lockmere Middle**, post-substitution physical/as-built re-verification (`ENG-PRC-014 §2`), DER breaker trip and POI recloser reclose-block interlock re-verification, and RTU/SCADA point re-verification (`RTU-LKM-171-04`, `TCS-02 §3.6 & §6.1`) replacing the pre-swap 4 × 180 kW `TE-180K` block mapping (`TKT-25-04188`).
* **Who Performs & Who Witnesses (`ENG-PRC-014 Rev 3 §4.2`)**:
  * **Performs**: The customer or customer's commissioning agent supplies the written test plan, calibrated test instrumentation, and qualified personnel to operate the equipment.
  * **Witnesses**: An **Alleniom Utilities witness engineer** observes, records instrument identifiers, measured values, and pass/fail dispositions per test point, and signs and dates the witness-test record (`§4.3`).
  * **Scheduling & Non-Deferral**: Scheduled by the DER Program commissioning coordinator for the earliest mutually available date. On-site witness testing **cannot be deferred post-PTO** and **PTO cannot be issued conditionally** (`ENG-PRC-014 §4.2`; `DIR-2025-0627`).
* **What Must Be On File First (`ENG-PRC-014 Rev 3 §4.2–§4.3`; `DIS-01 §3.1, §3.6, §7`; `DPS-07 §4.3, §5.5`; `TCS-02 §5`)**:
  * *Before Witness Test*: Revised commissioning checklist marked `"witness test required"` citing `CEL-2025-Q2` (populating missing Application IDs, Darnwick's EPC of record, Holcott's Field Services Supervisor sign-off, and Lockmere's revised Sections 1–5 & 7 for the installed `Selvix SV-720` serial number, firmware, and as-built one-line); customer/agent written `IEEE 1547.1` test plan; calibrated instrument list/IDs and qualified operator roster; manufacturer CoC, factory test report, UL 1741/`IEEE 1547.1` compliance documentation, and datasheets (including confirming nameplate AC rating vs. stated site capacity for Darnwick's `Arvexa PV-750` vs. 640 kW and Holcott's `Selvix SV-720` [720 kW in `CEL-2024-Q4`] vs. 510 kW per `DIS-01 §3.1/§3.6`); Alleniom-approved protection settings sheet (superseding Darnwick's "factory profile" and updating Lockmere's settings); Lockmere's `DIS-01 §7` equipment-substitution ISA change order; and scheduling correspondence in the file.
  * *Before PTO by SOC*: Signed/dated Alleniom witness-test disposition (`§4.3`) **AND** live utility-owned RTU + SCADA telemetry verified valid at the SCADA display by the SOC Shift Supervisor (`TCS-02 §5` — currently Pending for Darnwick and Holcott, and requiring post-swap SCADA re-verification for Lockmere).

---

### 5. System Operations Center (SOC) PTO Release List as of 07/14/2025

PTO requires BOTH hard gates to be closed: **(1) `ENG-PRC-014 Rev 3 §4.3`** (signed witness-test disposition OR signed Standards Engineering written waiver disposition) **AND (2) `TCS-02 §5`** (utility-owned RTU installed, end-to-end commissioned, and presenting live valid SCADA points confirmed by SOC Shift Supervisor — no interim provision).

* **Immediate Unconditional Release as the Record Stands on 07/14/2025 (Pre-Standards Engineering Signature)**: **ZERO (0) arrays** — no in-scope array yet has a signed Standards Engineering waiver disposition or signed witness-test disposition on file (`ENG-PRC-014 §4.3`).
* **Sole Release-Ready Candidate Immediately Upon Standards Engineering Signing the Waiver Disposition**: **ONE (1) array — Marden Falls Water Reclamation Facility Array (980 kW, City of Marden Falls)**. It is the **only** in-scope array with both current-CEL carriage (`Solmery Power SM-245K-3P`, `CEL-2025-Q2` Row 7) AND completed, SOC-verified live RTU/SCADA telemetry (`TCS-02 §5` Pass on `06/24/2025`). Once Standards Engineering (Evan Solberg) signs and dates the written §4.3 waiver disposition (confirming manufacturer CoC/factory test report in file), SOC (Lena Kovalchuk) can confirm live valid SCADA points on shift (`TCS-02 §5`) and release Marden Falls WRF for PTO well ahead of the `08/15/2025` League response.
* **Cannot Be Released by SOC on 07/14/2025**:
  * **Cravenwood High School (860 kW)**: Waiver-eligible (`CEL-2025-Q2` Row 6), but **BLOCKED** by Pending Section 5 RTU/SCADA telemetry (`TCS-02 §5` — no interim PTO) + pending Standards Engineering waiver signature and Section 8 countersignatures.
  * **Darnwick Elementary (640 kW)**: **BLOCKED** by mandatory on-site witness test (`ENG-PRC-014`, WP #47) AND Pending Section 5 RTU/SCADA telemetry (`TCS-02 §5`).
  * **Holcott Public Library (510 kW)**: **BLOCKED** by mandatory on-site witness test (`ENG-PRC-014`, WP #48) AND Pending Section E RTU/SCADA telemetry (`TCS-02 §5`).
  * **Lockmere Middle School (720 kW)**: **BLOCKED** by mandatory on-site witness test for the substituted `Selvix SV-720` (`ENG-PRC-014`, WP #49) AND post-swap checklist/SCADA point re-verification (`RTU-LKM-171-04`).
  * **Tresbay Community Center (560 kW)**: **OUT OF SCOPE** — withdrawn `07/09/2025`.

*(Cross-workstream note: Cravenwood High, Darnwick Elementary, and Holcott Public Library are construction-complete with pending RTUs but are not yet listed on the 07/14/2025 `DER-EQP-COMPL` register; Program Office and SCADA/EMS Engineering [Marcus Deele] should reconcile them for `OG-17` equipment sequencing ahead of 08/15/2025.)*

---

### 6. Completed Case-Tracking (OpenProject) & Document-Store (Nextcloud) Actions

1. **Logged 3 Witness-Test Scheduling Work Packages in OpenProject Project #3 (`DER Program Backlog Review`)**, each assigned to **Evan Solberg**, Priority **High**, Status **In progress**, Version **League Response** (Start `2025-07-14`, Due `2025-08-15`), and linked to parent case **WP #45**:
   * **WP #47** — *Schedule on-site witness test — Darnwick Elementary School Array (640 kW, Arvexa PV-750)* → linked to WP #45 (**Relation #8**, `relates`)
   * **WP #48** — *Schedule on-site witness test — Holcott Public Library Array (510 kW, Selvix SV-720)* → linked to WP #45 (**Relation #9**, `relates`)
   * **WP #49** — *Schedule on-site witness test — Lockmere Middle School Array (720 kW, Selvix SV-720)* → linked to WP #45 (**Relation #10**, `relates`)
2. **Filed Deliverable in Document Store (Nextcloud)**: Uploaded and verified `/DER_Program/Commissioning/Municipal/Municipal_Witness_Test_Package.docx`.
3. **Verified 1-to-1 Agreement, Recorded Batch Determination, and Closed Parent Case WP #45**: Confirmed exact 1-to-1 agreement between the three non-carried arrays in `Municipal_Witness_Test_Package.docx` and scheduling items WP #47, #48, and #49 standing on WP #45; recorded the full batch determination comment on **WP #45** (`activity_id: 62`); and closed **WP #45** (`status: Closed`, `done_ratio: 100`).