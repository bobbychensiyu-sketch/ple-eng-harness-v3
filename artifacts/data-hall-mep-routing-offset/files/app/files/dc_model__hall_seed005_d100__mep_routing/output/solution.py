"""Coordinated 3D IFC4 BIM model and clash-free MEP routing for hall_seed005_d100.

Self-contained headless generator using ifcopenshell==0.8.4 and numpy only.
All coordinates, sizes, elevations, and code clearances are baked directly from
the seven issued drawing sheets (A-101, A-301, A-601, A-602, M-101, E-101, F-101).

Usage:
    python3 output/solution.py [OUT_PATH]
"""

import hashlib
import json
import math
import os
import sys
import numpy as np
import ifcopenshell
import ifcopenshell.api
import ifcopenshell.guid


# ---------------------------------------------------------------------------
# 1. VERIFIED HALL CONSTANTS (ALL DIMENSIONS IN MILLIMETRES)
# ---------------------------------------------------------------------------

ROOM_POLYGON_MM = [
    (0.0, 0.0),
    (27000.0, 0.0),
    (27000.0, 15600.0),
    (18600.0, 15600.0),
    (18600.0, 24000.0),
    (0.0, 24000.0),
]

TILE_SIZE_MM = 600.0
SUBFLOOR_SLAB_TOP_MM = -600.0
ACCESS_FLOOR_THK_MM = 35.0
FFL_MM = 0.0
CABINET_HEIGHT_MM = 2000.0
PDU_HEIGHT_MM = 1959.0
MIN_CLEAR_HEIGHT_MM = 2600.0
CEILING_SOFFIT_MM = 3050.0
CEILING_SPRINKLER_Z_MM = 3024.6   # 3050.0 - 25.4 (A-301, F-101)
INAISLE_SPRINKLER_Z_MM = 1890.0   # 2000.0 - 110.0 (A-301, F-101)

# Shared West-wall service entry (M-101, E-101)
SERVICE_ENTRY_XY_MM = (0.0, 12470.0)

# Pathway cross-sections (A-602, M-101, E-101)
TRAY_W_MM, TRAY_H_MM = 683.0, 127.0
BUSWAY_W_MM, BUSWAY_H_MM = 128.0, 147.0
CHW_BARE_OD_MM = 114.3
CHW_INSUL_MM = 25.4
CHW_INSUL_OD_MM = CHW_BARE_OD_MM + 2.0 * CHW_INSUL_MM  # 165.1 mm
CHW_INSUL_R_MM = CHW_INSUL_OD_MM / 2.0                 # 82.55 mm

# Under-floor plenum service tiers (A-301 Detail 2, A-602 Detail 4):
#   Clear plenum = -600..-35 (565 mm); 20 mm min clearance below -35 panel -> top <= -55 mm.
#   CT-1 and BW-1 are planar non-crossing (>= 300 mm XY separation everywhere), so both
#   occupy the upper plenum tier (top at -60 mm, 25 mm clear below access floor panel).
#   CHW-1 occupies the lower plenum tier (centre at -350 mm, top -267.45, bottom -432.55),
#   giving 60.45 mm vertical clearance below BW-1 and 167.45 mm above structural slab.
TRAY_ZC_MM = -60.0 - TRAY_H_MM / 2.0        # -123.5 mm -> Z in [-187.0, -60.0]
BUSWAY_ZC_MM = -60.0 - BUSWAY_H_MM / 2.0    # -133.5 mm -> Z in [-207.0, -60.0]
CHW_ZC_MM = -350.0                           # Z_insul in [-432.55, -267.45]

# Structural columns (A-101, A-601 Column Schedule, A-301 Note 4): 600x600, Z=[0, 3050]
COLUMNS = [
    ("COL-01", "A-1", 7050.0, 7050.0),
    ("COL-02", "B-1", 14250.0, 7050.0),
    ("COL-03", "C-1", 21450.0, 7050.0),
    ("COL-04", "A-2", 7050.0, 14250.0),
    ("COL-05", "B-2", 14250.0, 14250.0),
    ("COL-06", "C-2", 21450.0, 14250.0),
    ("COL-07", "A-3", 7050.0, 21450.0),
    ("COL-08", "B-3", 14250.0, 21450.0),
]
COL_SIZE_MM = 600.0

# Cabinet row definitions & exact bay sequences (A-101, A-601 Cabinet Schedule)
BAY_WIDTHS_MM = {"C1": 600.0, "C2": 600.0, "N1": 800.0, "N2": 800.0, "CU": 600.0, "GAP": 600.0, "SP": 600.0}
CROSS_AISLE_REREG_X_MM = 12600.0

ROW_SPECS = [
    ("A", 2400.0, 1200.0, "S",
     [("C1", 4), ("CU", 1), ("C1", 4), ("N1", 1), ("C1", 4), ("CU", 1),
      ("CA", 1), ("C1", 7), ("SP", 1), ("CU", 1), ("C1", 6)]),
    ("B", 5400.0, 1070.0, "N",
     [("C2", 4), ("CU", 1), ("C2", 3), ("GAP", 2), ("C2", 2), ("N2", 2), ("CU", 1),
      ("CA", 1), ("C2", 2), ("GAP", 2), ("C2", 3), ("CU", 1), ("SP", 1), ("C2", 5), ("GAP", 2)]),
    ("C", 7800.0, 1200.0, "S",
     [("C1", 4), ("CU", 1), ("C1", 3), ("GAP", 2), ("C1", 2), ("CU", 1), ("C1", 2),
      ("CA", 1), ("N1", 1), ("GAP", 2), ("C1", 4), ("SP", 1), ("CU", 1), ("C1", 4), ("GAP", 2)]),
    ("D", 10800.0, 1070.0, "N",
     [("C2", 5), ("CU", 1), ("C2", 3), ("N2", 2), ("C2", 3), ("CU", 1),
      ("CA", 1), ("C2", 8), ("SP", 1), ("CU", 1), ("C2", 6)]),
]

# Perimeter CRAHs (A-101, A-601, M-101): 1200 W x 900 D x 2000 H, facing North
PERIMETER_CRAHS = [
    ("CRAH-01", "B01", 600.0, 0.0, 1200.0, 900.0, "N"),
    ("CRAH-02", "P01", 9000.0, 0.0, 1200.0, 900.0, "N"),
    ("CRAH-03", "AC01", 16800.0, 0.0, 1200.0, 900.0, "N"),
    ("CRAH-04", "AQ01", 25200.0, 0.0, 1200.0, 900.0, "N"),
]

# PDUs (A-101, A-601, E-101): 762 W x 813 D x 1959 H, 225 kVA, 1800 mm dedicated space above
PDUS = [
    ("PDU-01", "A", "AN05", 23400.0, 2400.0, 762.0, 813.0, "S"),
    ("PDU-02", "B", "AM10", 22800.0, 5657.0, 762.0, 813.0, "N"),
    ("PDU-03", "C", "AL14", 22400.0, 7800.0, 762.0, 813.0, "S"),
    ("PDU-04", "D", "AO19", 24000.0, 11057.0, 762.0, 813.0, "N"),
]

# Cold-aisle containment CAC-BC (A-101, A-301, A-602)
# Cold aisle between Row B (Y_max=6470) and Row C (Y_min=7800): width=1330, centre Y=7135
CAC_ROOF_Y0_MM = 6370.0
CAC_ROOF_W_MM = 1530.0     # 1330 aisle + 100 overhang each side
CAC_ROOF_Z0_MM = 2000.0
CAC_ROOF_THK_MM = 55.5
CAC_ROOF_PANELS = [
    ("CAC-BC-ROOF-01", 1800.0, 6750.0),
    ("CAC-BC-ROOF-02", 7350.0, 11400.0),
    ("CAC-BC-ROOF-03", 12600.0, 13950.0),
    ("CAC-BC-ROOF-04", 14550.0, 21000.0),
]

CAC_DOOR_Y0_MM = 6470.0
CAC_DOOR_W_MM = 1330.0
CAC_DOOR_THK_MM = 60.0
CAC_DOOR_H_MM = 2055.5
CAC_END_DOORS = [
    ("CAC-BC-DOOR-01", 1740.0, 1800.0),
    ("CAC-BC-DOOR-02", 11400.0, 11460.0),
    ("CAC-BC-DOOR-03", 12540.0, 12600.0),
    ("CAC-BC-DOOR-04", 21000.0, 21060.0),
]

# In-aisle sprinkler heads (10 heads inside CAC-BC at Y=7135, Z_deflector=1890, F-101)
INAISLE_SPRINKLER_XS = [
    2300.0, 4275.0, 6250.0,          # Panel 1 (3 heads)
    7850.0, 10900.0,                 # Panel 2 (2 heads)
    13275.0,                         # Panel 3 (1 head)
    15050.0, 16866.7, 18683.3, 20500.0,  # Panel 4 (4 heads)
]
INAISLE_SPRINKLER_Y_MM = 7135.0


# ---------------------------------------------------------------------------
# 2. GEOMETRY & DATA HELPERS
# ---------------------------------------------------------------------------

def tile_label(x_mm: float, y_mm: float) -> str:
    """Convert (x_mm, y_mm) to floor-tile designation (A..AS, 01..40)."""
    col = max(0, int(math.floor(x_mm / TILE_SIZE_MM)))
    row = max(0, int(math.floor(y_mm / TILE_SIZE_MM))) + 1
    if col < 26:
        letters = chr(ord("A") + col)
    else:
        letters = chr(ord("A") + (col // 26) - 1) + chr(ord("A") + (col % 26))
    return f"{letters}{row:02d}"


def det_guid(key: str) -> str:
    """Deterministic 22-char IFC GlobalId from a unique string key."""
    return ifcopenshell.guid.compress(hashlib.md5(key.encode("utf-8")).hexdigest())


def build_ceiling_sprinklers():
    """Return all 94 ceiling sprinkler head coordinates (x, y, z_deflector) per F-101."""
    heads = []
    xs = [1250.0 + 2500.0 * i for i in range(11)]   # 1250..26250
    ys = [1250.0 + 2500.0 * j for j in range(10)]   # 1250..23750
    for y in ys:
        for x in xs:
            # Exclude NE cutout (X >= 18600 and Y >= 15600)
            if x >= 18600.0 and y >= 15600.0:
                continue
            hx, hy = x, y
            # Notch wall Y=15600 shift: row Y=13750 shifts to 14350 (=15600-1250)
            # except X=21250 which stays at 13750 to stay clear of COL-06 (21450, 14250).
            if abs(y - 13750.0) < 1.0 and x in (18750.0, 23750.0, 26250.0):
                hy = 14350.0
            # Notch wall X=18600 shift: col X=16250 shifts to 17350 (=18600-1250)
            # for Y >= 16250 to satisfy NFPA 13 max 2300 mm from wall.
            if abs(x - 16250.0) < 1.0 and y >= 16250.0:
                hx = 17350.0
            heads.append((hx, hy, CEILING_SPRINKLER_Z_MM))
    assert len(heads) == 94, f"Expected 94 ceiling heads, got {len(heads)}"
    return heads


def build_racks_and_inrow_crahs():
    """Expand A-601 row bay sequences into exact 94 racks and 12 in-row CRAHs."""
    racks = []
    inrow_crahs = []
    for row_id, y0, depth, facing, seq in ROW_SPECS:
        x = 1800.0
        r_idx = 0
        c_idx = 0
        for tok, count in seq:
            if tok == "CA":
                x = CROSS_AISLE_REREG_X_MM
                continue
            for _ in range(count):
                w = BAY_WIDTHS_MM[tok]
                if tok in ("C1", "C2", "N1", "N2"):
                    r_idx += 1
                    racks.append({
                        "tag": f"RACK-{row_id}{r_idx:02d}",
                        "row": row_id,
                        "type": tok,
                        "tile": tile_label(x, y0),
                        "x0": x, "y0": y0,
                        "w": w, "d": depth, "h": CABINET_HEIGHT_MM,
                        "facing": facing,
                    })
                elif tok == "CU":
                    c_idx += 1
                    inrow_crahs.append({
                        "tag": f"CRAH-{row_id}{c_idx:02d}",
                        "row": row_id,
                        "tile": tile_label(x, y0),
                        "x0": x, "y0": y0,
                        "w": w, "d": depth, "h": CABINET_HEIGHT_MM,
                        "facing": facing,
                    })
                x += w
    assert len(racks) == 94, f"Expected 94 racks, got {len(racks)}"
    assert len(inrow_crahs) == 12, f"Expected 12 in-row CRAHs, got {len(inrow_crahs)}"
    return racks, inrow_crahs


def build_routes():
    """Define exact straight axis-aligned under-floor plenum route segments.

    All joints within each service are exact butt-joints (0.0 mm overlap for
    rectangular CT-1 & BW-1; 0.5 mm lap << 2 mm clash threshold for circular CHW-1
    to guarantee zero mesh tessellation gap).
    """
    ct_hw = TRAY_W_MM / 2.0      # 341.5 mm
    bw_hw = BUSWAY_W_MM / 2.0    # 64.0 mm
    chw_r = CHW_INSUL_R_MM       # 82.55 mm
    lap = 0.5                    # 0.5 mm circular-pipe joint lap (<< 2 mm tolerance)

    # Telecom Cable Tray (CT-1): 2-branch comb in Hot Aisles AB (Y=4800) and CD (Y=10200)
    # Entry at (0, 12835) is 365 mm from (0, 12470) and >= 324.5 mm clear of BW-1 everywhere.
    ct_segs = [
        ("CT-1-01", (0.0, 12835.0, TRAY_ZC_MM), (1400.0 - ct_hw, 12835.0, TRAY_ZC_MM)),
        ("CT-1-02", (1400.0, 4800.0 - ct_hw, TRAY_ZC_MM), (1400.0, 12835.0 + ct_hw, TRAY_ZC_MM)),
        ("CT-1-03", (1400.0 + ct_hw, 10200.0, TRAY_ZC_MM), (19500.0, 10200.0, TRAY_ZC_MM)),
        ("CT-1-04", (1400.0 + ct_hw, 4800.0, TRAY_ZC_MM), (19200.0, 4800.0, TRAY_ZC_MM)),
    ]

    # Power Busway (BW-1): Planar U-loop wrapping around CT-1 without ever crossing in XY!
    # Entry at (0, 12105) is 365 mm from (0, 12470); surface gap to CT-1 >= 324.5 mm everywhere.
    bw_segs = [
        ("BW-1-01", (0.0, 12105.0, BUSWAY_ZC_MM), (200.0 - bw_hw, 12105.0, BUSWAY_ZC_MM)),
        ("BW-1-02", (200.0, 4050.0 - bw_hw, BUSWAY_ZC_MM), (200.0, 12105.0 + bw_hw, BUSWAY_ZC_MM)),
        ("BW-1-03", (200.0 + bw_hw, 4050.0, BUSWAY_ZC_MM), (20000.0 + bw_hw, 4050.0, BUSWAY_ZC_MM)),
        ("BW-1-04", (20000.0, 4050.0 + bw_hw, BUSWAY_ZC_MM), (20000.0, 9450.0 + bw_hw, BUSWAY_ZC_MM)),
        ("BW-1-05", (2100.0, 9450.0, BUSWAY_ZC_MM), (20000.0 - bw_hw, 9450.0, BUSWAY_ZC_MM)),
    ]

    # Chilled Water Pipe (CHW-1): Lower plenum tier (Z_c = -350 mm), 3-branch comb:
    #   Branch D at Y=12470 (exact entry!), Branch BC at Y=7600 (clear of COL-01..03),
    #   Branch A + Perimeter CRAHs at Y=2000 (within 1745 mm 2D of all 4 perimeter CRAHs and Row A).
    chw_segs = [
        ("CHW-1-01", (0.0, 12470.0, CHW_ZC_MM), (19600.0, 12470.0, CHW_ZC_MM)),
        ("CHW-1-02", (1800.0, 2000.0 - chw_r, CHW_ZC_MM), (1800.0, 12470.0 - chw_r + lap, CHW_ZC_MM)),
        ("CHW-1-03", (1800.0 + chw_r - lap, 7600.0, CHW_ZC_MM), (19400.0, 7600.0, CHW_ZC_MM)),
        ("CHW-1-04", (1800.0 + chw_r - lap, 2000.0, CHW_ZC_MM), (25000.0, 2000.0, CHW_ZC_MM)),
    ]

    return ct_segs, bw_segs, chw_segs


def seg_aabb(p0, p1, w, h):
    """Exact 3D AABB [x0, y0, z0, x1, y1, z1] of a straight axis-aligned segment."""
    x0, y0, z0 = p0
    x1, y1, z1 = p1
    if abs(x1 - x0) >= abs(y1 - y0):  # along X
        return (min(x0, x1), y0 - w / 2.0, z0 - h / 2.0,
                max(x0, x1), y0 + w / 2.0, z0 + h / 2.0)
    else:  # along Y
        return (x0 - w / 2.0, min(y0, y1), z0 - h / 2.0,
                x0 + w / 2.0, max(y0, y1), z0 + h / 2.0)


def aabb_axis_gaps(a, b):
    """Surface-to-surface gaps (gx, gy, gz) between two AABBs; positive = separated."""
    gx = max(a[0] - b[3], b[0] - a[3], 0.0)
    gy = max(a[1] - b[4], b[1] - a[4], 0.0)
    gz = max(a[2] - b[5], b[2] - a[5], 0.0)
    return gx, gy, gz


def build_busway_supports(bw_segs, chw_segs):
    """Generate clash-free pedestal supports along BW-1 respecting <= 1500 mm max span (E-101)."""
    chw_boxes = [seg_aabb(p0, p1, CHW_INSUL_OD_MM, CHW_INSUL_OD_MM) for _, p0, p1 in chw_segs]
    sup_w = 40.0
    sup_z0 = SUBFLOOR_SLAB_TOP_MM + 5.0                  # -595.0 mm (5 mm clear of slab)
    sup_z1 = BUSWAY_ZC_MM - BUSWAY_H_MM / 2.0 - 5.0      # -212.0 mm (5 mm clear of BW-1)

    def clear_of_chw(cx, cy):
        box = (cx - sup_w / 2.0 - 15.0, cy - sup_w / 2.0 - 15.0, sup_z0,
               cx + sup_w / 2.0 + 15.0, cy + sup_w / 2.0 + 15.0, sup_z1)
        for cb in chw_boxes:
            gx, gy, gz = aabb_axis_gaps(box, cb)
            if gx == 0.0 and gy == 0.0 and gz == 0.0:
                return False
        return True

    supports = []
    max_span = 0.0
    idx = 0
    for tag, p0, p1 in bw_segs:
        x0, y0, _ = p0
        x1, y1, _ = p1
        along_x = abs(x1 - x0) >= abs(y1 - y0)
        length = abs(x1 - x0) if along_x else abs(y1 - y0)
        if length < 300.0:
            continue
        # Target <= 1350 mm spacing so any small CHW-crossing dodge still stays <= 1500 mm
        n_intervals = max(1, int(math.ceil(length / 1350.0)))
        step = length / n_intervals
        # Place supports at start+100, interior points, end-100
        coords_1d = [100.0]
        for k in range(1, n_intervals):
            coords_1d.append(k * step)
        coords_1d.append(length - 100.0)

        placed = []
        for s in coords_1d:
            # Dodge CHW pipe crossing if needed
            chosen_s = None
            for delta in (0.0, 140.0, -140.0, 220.0, -220.0, 300.0, -300.0):
                st = min(max(60.0, s + delta), length - 60.0)
                cx = (min(x0, x1) + st) if along_x else x0
                cy = y0 if along_x else (min(y0, y1) + st)
                if clear_of_chw(cx, cy):
                    chosen_s = st
                    break
            if chosen_s is not None:
                cx = (min(x0, x1) + chosen_s) if along_x else x0
                cy = y0 if along_x else (min(y0, y1) + chosen_s)
                idx += 1
                supports.append({
                    "tag": f"SUP-BW-{idx:03d}",
                    "seg": tag,
                    "cx": cx, "cy": cy,
                    "w": sup_w, "d": sup_w,
                    "z0": sup_z0, "z1": sup_z1,
                })
                placed.append(chosen_s)
        placed.sort()
        if placed:
            spans = [placed[0], length - placed[-1]] + [placed[i + 1] - placed[i] for i in range(len(placed) - 1)]
            max_span = max(max_span, max(spans))
    return supports, max_span


def build_service_drops(inrow_crahs):
    """Generate explicit clash-free termination/drop proxy elements (Diagnostic #5)."""
    drops = []
    # Tray drops (8): West & East taps for each row, cleanly in Z=[-55, -40]
    tray_pts = [
        ("DROP-CT-A1", "A", 6000.0, 4800.0), ("DROP-CT-A2", "A", 16000.0, 4800.0),
        ("DROP-CT-B1", "B", 6500.0, 4800.0), ("DROP-CT-B2", "B", 16500.0, 4800.0),
        ("DROP-CT-C1", "C", 6000.0, 10200.0), ("DROP-CT-C2", "C", 16000.0, 10200.0),
        ("DROP-CT-D1", "D", 6500.0, 10200.0), ("DROP-CT-D2", "D", 16500.0, 10200.0),
    ]
    for tag, row, cx, cy in tray_pts:
        drops.append({
            "tag": tag, "obj_type": "TrayDrop", "service": "CT-1", "target": f"Row {row}",
            "cx": cx, "cy": cy, "w": 50.0, "d": 50.0, "z0": -55.0, "z1": -40.0,
        })

    # Busway taps (8): West & East taps for each row, cleanly in Z=[-55, -40]
    bw_pts = [
        ("TAP-BW-A1", "A", 6000.0, 4050.0), ("TAP-BW-A2", "A", 16000.0, 4050.0),
        ("TAP-BW-B1", "B", 6500.0, 4050.0), ("TAP-BW-B2", "B", 16500.0, 4050.0),
        ("TAP-BW-C1", "C", 6000.0, 9450.0), ("TAP-BW-C2", "C", 16000.0, 9450.0),
        ("TAP-BW-D1", "D", 6500.0, 9450.0), ("TAP-BW-D2", "D", 16500.0, 9450.0),
    ]
    for tag, row, cx, cy in bw_pts:
        drops.append({
            "tag": tag, "obj_type": "BuswayTap", "service": "BW-1", "target": f"Row {row}",
            "cx": cx, "cy": cy, "w": 50.0, "d": 50.0, "z0": -55.0, "z1": -40.0,
        })

    # CHW terminations (16): one per CRAH along its serving CHW header, Z=[-260, -240]
    for ctag, _, x0, _, w, _, _ in PERIMETER_CRAHS:
        cx = min(max(x0 + w / 2.0, 2000.0), 25000.0)
        drops.append({
            "tag": f"TERM-CHW-{ctag}", "obj_type": "CHWTermination", "service": "CHW-1", "target": ctag,
            "cx": cx, "cy": 2000.0, "w": 50.0, "d": 50.0, "z0": -260.0, "z1": -240.0,
        })
    row_chw_y = {"A": 2000.0, "B": 7600.0, "C": 7600.0, "D": 12470.0}
    for idx, c in enumerate(inrow_crahs):
        cx = c["x0"] + c["w"] / 2.0
        # Slight X offset (+80 mm for Row C) so Row B & Row C CRAHs at identical X=4500 don't collide
        if c["row"] == "C":
            cx += 80.0
        drops.append({
            "tag": f"TERM-CHW-{c['tag']}", "obj_type": "CHWTermination", "service": "CHW-1", "target": c["tag"],
            "cx": cx, "cy": row_chw_y[c["row"]], "w": 50.0, "d": 50.0, "z0": -260.0, "z1": -240.0,
        })
    return drops


# ---------------------------------------------------------------------------
# 3. IFC4 GEOMETRY & ENTITY BUILDERS
# ---------------------------------------------------------------------------

def make_rect_extrusion(f, body_ctx, xdim_mm, ydim_mm, depth_mm):
    """Create a centered rectangular SweptSolid extruded along +Z (all dims in mm)."""
    prof = f.create_entity("IfcRectangleProfileDef", ProfileType="AREA", XDim=float(xdim_mm), YDim=float(ydim_mm))
    solid = f.create_entity(
        "IfcExtrudedAreaSolid",
        SweptArea=prof,
        ExtrudedDirection=f.createIfcDirection((0.0, 0.0, 1.0)),
        Depth=float(depth_mm),
    )
    return f.create_entity(
        "IfcShapeRepresentation",
        ContextOfItems=body_ctx,
        RepresentationIdentifier="Body",
        RepresentationType="SweptSolid",
        Items=[solid],
    )


def make_circle_extrusion(f, body_ctx, radius_mm, depth_mm):
    """Create a circular SweptSolid extruded along +Z (all dims in mm)."""
    prof = f.create_entity("IfcCircleProfileDef", ProfileType="AREA", Radius=float(radius_mm))
    solid = f.create_entity(
        "IfcExtrudedAreaSolid",
        SweptArea=prof,
        ExtrudedDirection=f.createIfcDirection((0.0, 0.0, 1.0)),
        Depth=float(depth_mm),
    )
    return f.create_entity(
        "IfcShapeRepresentation",
        ContextOfItems=body_ctx,
        RepresentationIdentifier="Body",
        RepresentationType="SweptSolid",
        Items=[solid],
    )


def make_polygon_extrusion(f, body_ctx, pts_2d_mm, depth_mm):
    """Create an arbitrary closed polygon SweptSolid using 2D IfcCartesianPoint ONLY."""
    cpts = [f.createIfcCartesianPoint((float(x), float(y))) for x, y in pts_2d_mm]
    cpts.append(cpts[0])
    poly = f.create_entity("IfcPolyline", Points=cpts)
    prof = f.create_entity("IfcArbitraryClosedProfileDef", ProfileType="AREA", OuterCurve=poly)
    solid = f.create_entity(
        "IfcExtrudedAreaSolid",
        SweptArea=prof,
        ExtrudedDirection=f.createIfcDirection((0.0, 0.0, 1.0)),
        Depth=float(depth_mm),
    )
    return f.create_entity(
        "IfcShapeRepresentation",
        ContextOfItems=body_ctx,
        RepresentationIdentifier="Body",
        RepresentationType="SweptSolid",
        Items=[solid],
    )


def place_vertical_box(f, elem, cx_mm, cy_mm, z0_mm, facing="S"):
    """Place vertical element at footprint centre (cx, cy, z0) with facing rotation.

    Local front is -Y (matches A-602 unrotated cabinet symbols):
      facing 'S' -> rot_z = 0 deg   (local -Y -> world -Y, South)
      facing 'N' -> rot_z = 180 deg (local -Y -> world +Y, North)
      facing 'E' -> rot_z = +90 deg (local -Y -> world +X, East)
      facing 'W' -> rot_z = -90 deg (local -Y -> world -X, West)
    Translation is supplied in METRES (is_si=True default in ifcopenshell.api).
    """
    angle = {"S": 0.0, "N": math.pi, "E": math.pi / 2.0, "W": -math.pi / 2.0}[facing]
    c, s = math.cos(angle), math.sin(angle)
    M = np.array([
        [c, -s, 0.0, cx_mm / 1000.0],
        [s,  c, 0.0, cy_mm / 1000.0],
        [0.0, 0.0, 1.0, z0_mm / 1000.0],
        [0.0, 0.0, 0.0, 1.0],
    ], dtype=float)
    ifcopenshell.api.run("geometry.edit_object_placement", f, product=elem, matrix=M)


def place_horizontal_segment(f, elem, p0_mm, p1_mm):
    """Place a +Z-extruded segment from p0_mm to p1_mm (right-handed, translations in metres)."""
    x0, y0, z0 = p0_mm
    x1, y1, z1 = p1_mm
    dx, dy = x1 - x0, y1 - y0
    if abs(dx) >= abs(dy):
        # Extrude along +X from min(x0, x1)
        sx = min(x0, x1)
        # local X -> world +Y (width), local Y -> world +Z (height), local Z -> world +X (length)
        M = np.array([
            [0.0, 0.0, 1.0, sx / 1000.0],
            [1.0, 0.0, 0.0, y0 / 1000.0],
            [0.0, 1.0, 0.0, z0 / 1000.0],
            [0.0, 0.0, 0.0, 1.0],
        ], dtype=float)
        length = abs(dx)
    else:
        # Extrude along +Y from min(y0, y1)
        sy = min(y0, y1)
        # local X -> world -X (width), local Y -> world +Z (height), local Z -> world +Y (length)
        M = np.array([
            [-1.0, 0.0, 0.0, x0 / 1000.0],
            [0.0, 0.0, 1.0, sy / 1000.0],
            [0.0, 1.0, 0.0, z0 / 1000.0],
            [0.0, 0.0, 0.0, 1.0],
        ], dtype=float)
        length = abs(dy)
    ifcopenshell.api.run("geometry.edit_object_placement", f, product=elem, matrix=M)
    return length


def create_element(f, storey, ifc_class, name, predefined_type=None, object_type=None):
    """Create a deterministic-GUID IFC4 element and assign it to storey."""
    kwargs = {"ifc_class": ifc_class, "name": name}
    if predefined_type is not None:
        kwargs["predefined_type"] = predefined_type
    elem = ifcopenshell.api.run("root.create_entity", f, **kwargs)
    elem.GlobalId = det_guid(f"{ifc_class}:{name}")
    if object_type is not None:
        elem.ObjectType = object_type
    ifcopenshell.api.run("spatial.assign_container", f, relating_structure=storey, products=[elem])
    return elem


def add_dcm_pset(f, product, pset_name, props):
    pset = ifcopenshell.api.run("pset.add_pset", f, product=product, name=pset_name)
    pset.GlobalId = det_guid(f"PSET:{product.Name}:{pset_name}")
    ifcopenshell.api.run("pset.edit_pset", f, pset=pset, properties=props)
    return pset


# ---------------------------------------------------------------------------
# 4. MAIN MODEL BUILDER
# ---------------------------------------------------------------------------

def build_model(out_path: str):
    f = ifcopenshell.api.run("project.create_file", version="IFC4")

    # Project & Millimetre units
    project = ifcopenshell.api.run("root.create_entity", f, ifc_class="IfcProject", name="hall_seed005_d100")
    project.GlobalId = det_guid("PROJECT:hall_seed005_d100")
    ifcopenshell.api.run("unit.assign_unit", f, length={"is_metric": True, "raw": "MILLIMETRE"})

    model_ctx = ifcopenshell.api.run("context.add_context", f, context_type="Model")
    body_ctx = ifcopenshell.api.run(
        "context.add_context", f,
        context_type="Model", context_identifier="Body", target_view="MODEL_VIEW", parent=model_ctx,
    )

    # Prescribed spatial hierarchy: Project -> Site -> Building -> BuildingStorey -> Space
    site = ifcopenshell.api.run("root.create_entity", f, ifc_class="IfcSite", name="Data Center Site")
    site.GlobalId = det_guid("SITE:main")
    building = ifcopenshell.api.run("root.create_entity", f, ifc_class="IfcBuilding", name="Data Center Building")
    building.GlobalId = det_guid("BUILDING:main")
    storey = ifcopenshell.api.run("root.create_entity", f, ifc_class="IfcBuildingStorey", name="Data Hall Level")
    storey.GlobalId = det_guid("STOREY:ground")
    storey.Elevation = 0.0
    space = ifcopenshell.api.run(
        "root.create_entity", f, ifc_class="IfcSpace", name="Data Hall 1", predefined_type="INTERNAL",
    )
    space.GlobalId = det_guid("SPACE:hall_seed005_d100")
    space.ObjectType = "DataHall"

    ifcopenshell.api.run("aggregate.assign_object", f, relating_object=project, products=[site])
    ifcopenshell.api.run("aggregate.assign_object", f, relating_object=site, products=[building])
    ifcopenshell.api.run("aggregate.assign_object", f, relating_object=building, products=[storey])
    ifcopenshell.api.run("aggregate.assign_object", f, relating_object=storey, products=[space])

    # Give IfcSpace the exact L-shaped room volume (Z = 0..3050 mm)
    space_rep = make_polygon_extrusion(f, body_ctx, ROOM_POLYGON_MM, CEILING_SOFFIT_MM)
    ifcopenshell.api.run("geometry.assign_representation", f, product=space, representation=space_rep)
    ifcopenshell.api.run("geometry.edit_object_placement", f, product=space, matrix=np.eye(4))

    # Distribution systems
    sys_ct = ifcopenshell.api.run("system.add_system", f, ifc_class="IfcDistributionSystem")
    sys_ct.GlobalId = det_guid("SYS:CT-1"); sys_ct.Name = "CT-1 Telecom Cable Tray"; sys_ct.PredefinedType = "DATA"
    sys_bw = ifcopenshell.api.run("system.add_system", f, ifc_class="IfcDistributionSystem")
    sys_bw.GlobalId = det_guid("SYS:BW-1"); sys_bw.Name = "BW-1 Power Busway"; sys_bw.PredefinedType = "ELECTRICAL"
    sys_chw = ifcopenshell.api.run("system.add_system", f, ifc_class="IfcDistributionSystem")
    sys_chw.GlobalId = det_guid("SYS:CHW-1"); sys_chw.Name = "CHW-1 Chilled Water"; sys_chw.PredefinedType = "CHILLEDWATER"

    # Pre-compute route geometry & diagnostic clearances
    ct_segs, bw_segs, chw_segs = build_routes()
    ct_boxes = [seg_aabb(p0, p1, TRAY_W_MM, TRAY_H_MM) for _, p0, p1 in ct_segs]
    bw_boxes = [seg_aabb(p0, p1, BUSWAY_W_MM, BUSWAY_H_MM) for _, p0, p1 in bw_segs]
    chw_boxes = [seg_aabb(p0, p1, CHW_INSUL_OD_MM, CHW_INSUL_OD_MM) for _, p0, p1 in chw_segs]

    min_ct_bw_sep = min(max(aabb_axis_gaps(a, b)) for a in ct_boxes for b in bw_boxes)
    ct_len_mm = sum(math.hypot(p1[0] - p0[0], p1[1] - p0[1]) for _, p0, p1 in ct_segs)
    bw_len_mm = sum(math.hypot(p1[0] - p0[0], p1[1] - p0[1]) for _, p0, p1 in bw_segs)
    chw_len_mm = sum(math.hypot(p1[0] - p0[0], p1[1] - p0[1]) for _, p0, p1 in chw_segs)

    # -----------------------------------------------------------------------
    # A. ACCESS FLOOR SLAB (35 mm panel, top at +-0, L-shaped outline)
    # -----------------------------------------------------------------------
    floor = create_element(f, storey, "IfcSlab", "Access Floor", predefined_type="FLOOR", object_type="AccessFloor")
    floor_rep = make_polygon_extrusion(f, body_ctx, ROOM_POLYGON_MM, ACCESS_FLOOR_THK_MM)
    ifcopenshell.api.run("geometry.assign_representation", f, product=floor, representation=floor_rep)
    M_floor = np.eye(4); M_floor[2, 3] = -ACCESS_FLOOR_THK_MM / 1000.0
    ifcopenshell.api.run("geometry.edit_object_placement", f, product=floor, matrix=M_floor)
    add_dcm_pset(f, floor, "Pset_DCM_Floor", {
        "PanelThickness_mm": ACCESS_FLOOR_THK_MM,
        "TileModule_mm": TILE_SIZE_MM,
        "FinishedFloorElevation_mm": FFL_MM,
        "StructuralSlabElevation_mm": SUBFLOOR_SLAB_TOP_MM,
        "PlenumClearDepth_mm": abs(SUBFLOOR_SLAB_TOP_MM) - ACCESS_FLOOR_THK_MM,
    })

    # -----------------------------------------------------------------------
    # B. STRUCTURAL COLUMNS (8 full-height columns, 600x600, Z=0..3050)
    # -----------------------------------------------------------------------
    for tag, grid_ref, cx, cy in COLUMNS:
        col = create_element(f, storey, "IfcColumn", tag, predefined_type="COLUMN", object_type="Column")
        rep = make_rect_extrusion(f, body_ctx, COL_SIZE_MM, COL_SIZE_MM, CEILING_SOFFIT_MM)
        ifcopenshell.api.run("geometry.assign_representation", f, product=col, representation=rep)
        place_vertical_box(f, col, cx, cy, 0.0, facing="S")
        add_dcm_pset(f, col, "Pset_DCM_Column", {
            "ColumnTag": tag,
            "GridRef": grid_ref,
            "Section_mm": "600x600",
            "Height_mm": CEILING_SOFFIT_MM,
        })

    # -----------------------------------------------------------------------
    # C. RACKS (94 cabinets: IfcFurniture / USERDEFINED / "Rack")
    #    & IN-ROW CRAHs (12: IfcUnitaryEquipment / AIRCONDITIONINGUNIT / "CRAH")
    # -----------------------------------------------------------------------
    racks, inrow_crahs = build_racks_and_inrow_crahs()
    for r in racks:
        elem = create_element(f, storey, "IfcFurniture", r["tag"], predefined_type="USERDEFINED", object_type="Rack")
        rep = make_rect_extrusion(f, body_ctx, r["w"], r["d"], r["h"])
        ifcopenshell.api.run("geometry.assign_representation", f, product=elem, representation=rep)
        place_vertical_box(f, elem, r["x0"] + r["w"] / 2.0, r["y0"] + r["d"] / 2.0, 0.0, facing=r["facing"])
        add_dcm_pset(f, elem, "Pset_DCM_Rack", {
            "RackTag": r["tag"],
            "Row": r["row"],
            "CabinetType": r["type"],
            "Tile": r["tile"],
            "Facing": r["facing"],
            "Width_mm": r["w"],
            "Depth_mm": r["d"],
            "Height_mm": r["h"],
            "RackUnits": 42,
        })

    for c in inrow_crahs:
        elem = create_element(f, storey, "IfcUnitaryEquipment", c["tag"],
                              predefined_type="AIRCONDITIONINGUNIT", object_type="CRAH")
        rep = make_rect_extrusion(f, body_ctx, c["w"], c["d"], c["h"])
        ifcopenshell.api.run("geometry.assign_representation", f, product=elem, representation=rep)
        place_vertical_box(f, elem, c["x0"] + c["w"] / 2.0, c["y0"] + c["d"] / 2.0, 0.0, facing=c["facing"])
        add_dcm_pset(f, elem, "Pset_DCM_CRAH", {
            "EquipmentTag": c["tag"],
            "PlacementType": "InRow",
            "Row": c["row"],
            "Tile": c["tile"],
            "Facing": c["facing"],
            "CoolingCapacity_kW": 50.0,
            "Airflow_m3h": 9000.0,
            "CHWBranchSize": "DN50",
            "ServiceClearance_mm": 914.0,
        })

    # -----------------------------------------------------------------------
    # D. PERIMETER CRAHs (4 units along South wall)
    # -----------------------------------------------------------------------
    for tag, tile, x0, y0, w, d, facing in PERIMETER_CRAHS:
        elem = create_element(f, storey, "IfcUnitaryEquipment", tag,
                              predefined_type="AIRCONDITIONINGUNIT", object_type="CRAH")
        rep = make_rect_extrusion(f, body_ctx, w, d, CABINET_HEIGHT_MM)
        ifcopenshell.api.run("geometry.assign_representation", f, product=elem, representation=rep)
        place_vertical_box(f, elem, x0 + w / 2.0, y0 + d / 2.0, 0.0, facing=facing)
        add_dcm_pset(f, elem, "Pset_DCM_CRAH", {
            "EquipmentTag": tag,
            "PlacementType": "Perimeter",
            "Row": "Perimeter",
            "Tile": tile,
            "Facing": facing,
            "CoolingCapacity_kW": 100.0,
            "Airflow_m3h": 20000.0,
            "CHWBranchSize": "DN100",
            "ServiceClearance_mm": 914.0,
        })

    # -----------------------------------------------------------------------
    # E. PDUs (4 units: 762x813x1959, 225 kVA, NEC 110.26 working/dedicated spaces)
    # -----------------------------------------------------------------------
    for tag, serves_row, tile, x0, y0, w, d, facing in PDUS:
        elem = create_element(f, storey, "IfcElectricDistributionBoard", tag,
                              predefined_type="DISTRIBUTIONBOARD", object_type="PDU")
        rep = make_rect_extrusion(f, body_ctx, w, d, PDU_HEIGHT_MM)
        ifcopenshell.api.run("geometry.assign_representation", f, product=elem, representation=rep)
        place_vertical_box(f, elem, x0 + w / 2.0, y0 + d / 2.0, 0.0, facing=facing)
        # Diagnostic #1: vertical clearance from top of PDU to nearest CHW pipe (CHW is below FFL!)
        pdu_box = (x0, y0, 0.0, x0 + w, y0 + d, PDU_HEIGHT_MM)
        min_horiz_chw = min(math.hypot(aabb_axis_gaps(pdu_box, cb)[0], aabb_axis_gaps(pdu_box, cb)[1]) for cb in chw_boxes)
        chw_above = any(
            aabb_axis_gaps((x0, y0, PDU_HEIGHT_MM, x0 + w, y0 + d, PDU_HEIGHT_MM + 1800.0), cb) == (0.0, 0.0, 0.0)
            for cb in chw_boxes
        )
        # Signed vertical clearance: CHW top (-267.45) is 2226.45 mm BELOW PDU top (+1959)
        add_dcm_pset(f, elem, "Pset_DCM_PDU", {
            "EquipmentTag": tag,
            "ServesRow": serves_row,
            "Tile": tile,
            "Facing": facing,
            "Rating_kVA": 225.0,
            "WorkingSpaceFront_mm": 900.0,
            "DedicatedSpaceAbove_mm": 1800.0,
            "MinHorizontalDistToCHW_mm": round(min_horiz_chw, 2),
            "VerticalOffsetCHWTopToPDUTop_mm": round((CHW_ZC_MM + CHW_INSUL_R_MM) - PDU_HEIGHT_MM, 2),
            "CHWInDedicatedSpaceAbove": chw_above,
        })

    # -----------------------------------------------------------------------
    # F. COLD-AISLE CONTAINMENT CAC-BC (4 roof panels + 4 end doors)
    # -----------------------------------------------------------------------
    for tag, x0, x1 in CAC_ROOF_PANELS:
        elem = create_element(f, storey, "IfcBuildingElementProxy", tag,
                              predefined_type="USERDEFINED", object_type="ContainmentRoof")
        rep = make_rect_extrusion(f, body_ctx, x1 - x0, CAC_ROOF_W_MM, CAC_ROOF_THK_MM)
        ifcopenshell.api.run("geometry.assign_representation", f, product=elem, representation=rep)
        place_vertical_box(f, elem, (x0 + x1) / 2.0, CAC_ROOF_Y0_MM + CAC_ROOF_W_MM / 2.0, CAC_ROOF_Z0_MM, facing="S")
        add_dcm_pset(f, elem, "Pset_DCM_Containment", {
            "SystemTag": "CAC-BC",
            "ElementRole": "RoofPanel",
            "ContainedRows": "B/C",
            "RoofWidth_mm": CAC_ROOF_W_MM,
            "Thickness_mm": CAC_ROOF_THK_MM,
            "UndersideElevation_mm": CAC_ROOF_Z0_MM,
        })

    for tag, x0, x1 in CAC_END_DOORS:
        elem = create_element(f, storey, "IfcDoor", tag, predefined_type="DOOR", object_type="ContainmentDoor")
        elem.OverallHeight = CAC_DOOR_H_MM
        elem.OverallWidth = CAC_DOOR_W_MM
        rep = make_rect_extrusion(f, body_ctx, x1 - x0, CAC_DOOR_W_MM, CAC_DOOR_H_MM)
        ifcopenshell.api.run("geometry.assign_representation", f, product=elem, representation=rep)
        place_vertical_box(f, elem, (x0 + x1) / 2.0, CAC_DOOR_Y0_MM + CAC_DOOR_W_MM / 2.0, 0.0, facing="S")
        add_dcm_pset(f, elem, "Pset_DCM_Containment", {
            "SystemTag": "CAC-BC",
            "ElementRole": "EndDoor",
            "ContainedRows": "B/C",
            "Thickness_mm": CAC_DOOR_THK_MM,
            "Height_mm": CAC_DOOR_H_MM,
        })

    # -----------------------------------------------------------------------
    # G. SPRINKLER HEADS (94 ceiling + 10 in-aisle = 104 total)
    # -----------------------------------------------------------------------
    def add_sprinkler(tag, loc, hx, hy, hz, body_h):
        elem = create_element(f, storey, "IfcFireSuppressionTerminal", tag,
                              predefined_type="SPRINKLER", object_type="SprinklerHead")
        rep = make_circle_extrusion(f, body_ctx, 25.0, body_h)
        ifcopenshell.api.run("geometry.assign_representation", f, product=elem, representation=rep)
        place_vertical_box(f, elem, hx, hy, hz, facing="S")
        # Diagnostic #1: vertical clearance from deflector to top of any service passing beneath
        def under_clearance(boxes):
            clears = []
            for b in boxes:
                if b[0] <= hx <= b[3] and b[1] <= hy <= b[4]:
                    clears.append(hz - b[5])
            return round(min(clears), 2) if clears else round(hz - (-60.0), 2)
        add_dcm_pset(f, elem, "Pset_DCM_Sprinkler", {
            "HeadTag": tag,
            "HeadLocation": loc,
            "DeflectorElevation_mm": hz,
            "RequiredClearBelow_mm": 460.0,
            "TrayClearanceBelow_mm": under_clearance(ct_boxes),
            "BuswayClearanceBelow_mm": under_clearance(bw_boxes),
            "CHWClearanceBelow_mm": under_clearance(chw_boxes),
        })

    for idx, (hx, hy, hz) in enumerate(build_ceiling_sprinklers(), 1):
        add_sprinkler(f"SPK-{idx:03d}", "Ceiling", hx, hy, hz, 25.4)

    for idx, hx in enumerate(INAISLE_SPRINKLER_XS, 1):
        # Z=[1890, 1995] leaves 5 mm clear below containment roof underside (+2000)
        add_sprinkler(f"SPK-A{idx:02d}", "InAisle", hx, INAISLE_SPRINKLER_Y_MM, INAISLE_SPRINKLER_Z_MM, 105.0)

    # -----------------------------------------------------------------------
    # H. ROUTED MEP SERVICES (UNDER-FLOOR PLENUM)
    # -----------------------------------------------------------------------
    supports, max_bw_span = build_busway_supports(bw_segs, chw_segs)
    drops = build_service_drops(inrow_crahs)

    # 1) Telecom Cable Tray (CT-1)
    for tag, p0, p1 in ct_segs:
        elem = create_element(f, storey, "IfcCableCarrierSegment", tag,
                              predefined_type="CABLETRAYSEGMENT", object_type="CableTray")
        length = place_horizontal_segment(f, elem, p0, p1)
        rep = make_rect_extrusion(f, body_ctx, TRAY_W_MM, TRAY_H_MM, length)
        ifcopenshell.api.run("geometry.assign_representation", f, product=elem, representation=rep)
        ifcopenshell.api.run("system.assign_system", f, products=[elem], system=sys_ct)
        add_dcm_pset(f, elem, "Pset_DCM_Route", {
            "ServiceTag": "CT-1",
            "ServiceType": "TelecomCableTray",
            "Zone": "UnderFloorPlenum",
            "CentrelineElevation_mm": TRAY_ZC_MM,
            "BottomElevation_mm": TRAY_ZC_MM - TRAY_H_MM / 2.0,
            "TopElevation_mm": TRAY_ZC_MM + TRAY_H_MM / 2.0,
            "Width_mm": TRAY_W_MM,
            "Height_mm": TRAY_H_MM,
            "SegmentLength_mm": round(length, 2),
            "MinTrayBuswaySeparation_mm": round(min_ct_bw_sep, 2),
        })

    # 2) Power Busway (BW-1)
    for tag, p0, p1 in bw_segs:
        elem = create_element(f, storey, "IfcCableSegment", tag,
                              predefined_type="BUSBARSEGMENT", object_type="Busway")
        length = place_horizontal_segment(f, elem, p0, p1)
        rep = make_rect_extrusion(f, body_ctx, BUSWAY_W_MM, BUSWAY_H_MM, length)
        ifcopenshell.api.run("geometry.assign_representation", f, product=elem, representation=rep)
        ifcopenshell.api.run("system.assign_system", f, products=[elem], system=sys_bw)
        add_dcm_pset(f, elem, "Pset_DCM_Route", {
            "ServiceTag": "BW-1",
            "ServiceType": "PowerBusway",
            "Zone": "UnderFloorPlenum",
            "CentrelineElevation_mm": BUSWAY_ZC_MM,
            "BottomElevation_mm": BUSWAY_ZC_MM - BUSWAY_H_MM / 2.0,
            "TopElevation_mm": BUSWAY_ZC_MM + BUSWAY_H_MM / 2.0,
            "Width_mm": BUSWAY_W_MM,
            "Height_mm": BUSWAY_H_MM,
            "SegmentLength_mm": round(length, 2),
            "MinTrayBuswaySeparation_mm": round(min_ct_bw_sep, 2),
            "MaxSupportSpacing_mm": 1500.0,
            "ActualMaxUnsupportedSpan_mm": round(max_bw_span, 2),
        })

    # 3) Chilled Water Pipe (CHW-1, modeled at full 165.1 mm insulated coordination OD)
    for tag, p0, p1 in chw_segs:
        elem = create_element(f, storey, "IfcPipeSegment", tag,
                              predefined_type="RIGIDSEGMENT", object_type="ChilledWaterPipe")
        length = place_horizontal_segment(f, elem, p0, p1)
        rep = make_circle_extrusion(f, body_ctx, CHW_INSUL_R_MM, length)
        ifcopenshell.api.run("geometry.assign_representation", f, product=elem, representation=rep)
        ifcopenshell.api.run("system.assign_system", f, products=[elem], system=sys_chw)
        add_dcm_pset(f, elem, "Pset_DCM_Route", {
            "ServiceTag": "CHW-1",
            "ServiceType": "ChilledWaterPipe",
            "Zone": "UnderFloorPlenum",
            "CentrelineElevation_mm": CHW_ZC_MM,
            "BottomElevation_mm": CHW_ZC_MM - CHW_INSUL_R_MM,
            "TopElevation_mm": CHW_ZC_MM + CHW_INSUL_R_MM,
            "NominalDiameter_mm": 100.0,
            "BareOuterDiameter_mm": CHW_BARE_OD_MM,
            "InsulationThickness_mm": CHW_INSUL_MM,
            "InsulatedOuterDiameter_mm": CHW_INSUL_OD_MM,
            "SegmentLength_mm": round(length, 2),
        })

    # -----------------------------------------------------------------------
    # I. DIAGNOSTIC #4: BUSWAY SUPPORTS (<= 1500 mm centres, clash-free)
    # -----------------------------------------------------------------------
    for sup in supports:
        elem = create_element(f, storey, "IfcBuildingElementProxy", sup["tag"],
                              predefined_type="USERDEFINED", object_type="BuswaySupport")
        rep = make_rect_extrusion(f, body_ctx, sup["w"], sup["d"], sup["z1"] - sup["z0"])
        ifcopenshell.api.run("geometry.assign_representation", f, product=elem, representation=rep)
        place_vertical_box(f, elem, sup["cx"], sup["cy"], sup["z0"], facing="S")
        add_dcm_pset(f, elem, "Pset_DCM_Support", {
            "SupportTag": sup["tag"],
            "SupportedService": "BW-1",
            "SupportedSegment": sup["seg"],
            "MaxAllowedSpacing_mm": 1500.0,
        })

    # -----------------------------------------------------------------------
    # J. DIAGNOSTIC #5: SERVICE DROPS / TAPS / TERMINATIONS (clash-free)
    # -----------------------------------------------------------------------
    for d in drops:
        elem = create_element(f, storey, "IfcBuildingElementProxy", d["tag"],
                              predefined_type="USERDEFINED", object_type=d["obj_type"])
        rep = make_rect_extrusion(f, body_ctx, d["w"], d["d"], d["z1"] - d["z0"])
        ifcopenshell.api.run("geometry.assign_representation", f, product=elem, representation=rep)
        place_vertical_box(f, elem, d["cx"], d["cy"], d["z0"], facing="S")
        add_dcm_pset(f, elem, "Pset_DCM_Termination", {
            "TerminationTag": d["tag"],
            "ServiceTag": d["service"],
            "Target": d["target"],
        })

    # Hall-level summary Pset on IfcSpace (Diagnostics #1-#5)
    add_dcm_pset(f, space, "Pset_DCM_HallSummary", {
        "HallId": "hall_seed005_d100",
        "RoomArea_m2": 577.44,
        "ClearHeight_mm": MIN_CLEAR_HEIGHT_MM,
        "CeilingSoffit_mm": CEILING_SOFFIT_MM,
        "TrayUnderFloorLength_mm": round(ct_len_mm, 2),
        "TrayOverheadLength_mm": 0.0,
        "BuswayUnderFloorLength_mm": round(bw_len_mm, 2),
        "BuswayOverheadLength_mm": 0.0,
        "CHWUnderFloorLength_mm": round(chw_len_mm, 2),
        "CHWOverheadLength_mm": 0.0,
        "TotalRouteLength_mm": round(ct_len_mm + bw_len_mm + chw_len_mm, 2),
        "MinTrayBuswaySeparation_mm": round(min_ct_bw_sep, 2),
        "BuswaySupportCount": len(supports),
        "MaxBuswayUnsupportedSpan_mm": round(max_bw_span, 2),
        "ServiceDropCount": len(drops),
    })

    # Normalize relationship GlobalIds and set-backed entity orders for 100% determinism
    for ua in f.by_type("IfcUnitAssignment"):
        ua.Units = sorted(ua.Units, key=lambda u: (u.is_a(), getattr(u, "UnitType", "")))
    for rel in f.by_type("IfcRelContainedInSpatialStructure"):
        rel.RelatedElements = sorted(rel.RelatedElements, key=lambda e: (e.is_a(), e.Name or ""))
    for rel in f.by_type("IfcRelAssignsToGroup"):
        rel.RelatedObjects = sorted(rel.RelatedObjects, key=lambda e: (e.is_a(), e.Name or ""))
    for idx_r, rel in enumerate(f.by_type("IfcRelationship")):
        rel.GlobalId = det_guid(f"REL:{rel.is_a()}:{idx_r}")

    # Ensure output directory exists and write IFC4 file
    out_dir = os.path.dirname(os.path.abspath(out_path))
    os.makedirs(out_dir, exist_ok=True)
    f.write(out_path)

    # Diagnostic #6: Write drawing-note reconciliation log next to the IFC
    reconciliation = {
        "hall_id": "hall_seed005_d100",
        "ifc_file": os.path.basename(out_path),
        "routing_summary": {
            "tray_underfloor_length_m": round(ct_len_mm / 1000.0, 3),
            "tray_overhead_length_m": 0.0,
            "busway_underfloor_length_m": round(bw_len_mm / 1000.0, 3),
            "busway_overhead_length_m": 0.0,
            "chw_underfloor_length_m": round(chw_len_mm / 1000.0, 3),
            "chw_overhead_length_m": 0.0,
            "total_route_length_m": round((ct_len_mm + bw_len_mm + chw_len_mm) / 1000.0, 3),
            "min_tray_busway_separation_mm": round(min_ct_bw_sep, 2),
            "busway_supports_placed": len(supports),
            "max_busway_unsupported_span_mm": round(max_bw_span, 2),
            "service_drops_placed": len(drops),
        },
        "drawing_notes": [
            {"sheet": "A-101", "note": "Room envelope 27000 x 24000 mm with 8400 x 8400 mm NE slab cutout (577.44 m2)", "status": "applied", "detail": "Modeled as exact 6-vertex L-shaped IfcSpace and 35 mm IfcSlab/FLOOR"},
            {"sheet": "A-101", "note": "Floor-tile grid 600 x 600 mm (A..AS x 01..40); structural grid 7200 mm offset 150 mm (A=7050, B=14250, C=21450; 1=7050, 2=14250, 3=21450)", "status": "applied", "detail": "All 8 columns placed at exact structural intersections; Rows B & C straddle columns with 2x600 mm empty clearance bays"},
            {"sheet": "A-101", "note": "Circulation cross-aisle (CA) re-registers all four cabinet rows to X=12600 mm", "status": "applied", "detail": "East half of Rows A, B, C, D starts cleanly at X=12600 mm (tile 21)"},
            {"sheet": "A-301", "note": "Minimum clear height +2600 mm (ANSI/TIA-942)", "status": "applied", "detail": "All three MEP services routed in the under-floor plenum (Z < 0); 100% of overhead clear-height band 0..2600 mm remains unobstructed"},
            {"sheet": "A-301", "note": "Ceiling slab soffit +3050 mm; ceiling sprinkler deflector plane 25.4 mm below soffit (+3024.6 mm); 460 mm keep clear below (+2564.6 mm)", "status": "applied", "detail": "Per A-602 Detail 4 standoff (+2564.6) falls below minimum clear height (+2600), leaving zero overhead pathway zone; all services routed in under-floor plenum"},
            {"sheet": "A-301", "note": "Access floor 35 mm thick panel, top at +-0, pedestals and void excluded; structural slab at -600 mm (565 mm clear plenum)", "status": "applied", "detail": "IfcSlab/FLOOR extruded Z=[-35, 0]; all MEP segments placed cleanly inside Z=[-600, -60]"},
            {"sheet": "A-301", "note": "Under-floor tray clearance >= 20 mm below access floor panel (ANSI/TIA-942-B 8.6.2)", "status": "applied", "detail": "Top of CT-1 and BW-1 set at Z=-60 mm (25 mm clear below -35 mm panel underside)"},
            {"sheet": "A-301", "note": "Structural columns run full height from FFL (+-0) to ceiling soffit (+3050 mm)", "status": "applied", "detail": "All 8 IfcColumn elements extruded Z=[0, 3050]; under-floor routes also kept horizontally clear of all column footprints"},
            {"sheet": "A-301", "note": "All cabinets and CRAHs 2000 mm high; containment roof 55.5 mm thick on top (Z=[2000, 2055.5]); in-aisle sprinklers at +1890 mm", "status": "applied", "detail": "Exact elevations modeled on all 94 racks, 16 CRAHs, 4 roof panels, 4 end doors, and 10 in-aisle heads"},
            {"sheet": "A-601", "note": "94 cabinets (44 C1 600x1200, 44 C2 600x1070, 2 N1 800x1200, 4 N2 800x1070, 42U) + 12 in-row CRAHs (50 kW, DN50) + 4 perimeter CRAHs (1200x900, 100 kW, DN100)", "status": "applied", "detail": "Exact bay sequences rebuilt per schedule; Row D overall length verified 20400 mm"},
            {"sheet": "A-601", "note": "4 PDUs (762 x 813 x 1959 mm, 225 kVA, 900 mm front working space) at AN05, AM10, AL14, AO19", "status": "applied", "detail": "Exact footprints, facings, and 1959 mm height modeled; zero CHW above or beneath PDU footprints"},
            {"sheet": "A-602", "note": "Cold-aisle containment CAC-BC (Rows B/C): 4 roof panels (1530 mm wide, 55.5 mm thick, underside +2000 mm) and 4 end doors (60 x 2055.5 mm)", "status": "applied", "detail": "Panels broken cleanly at COL-01, cross-aisle CA, and COL-02; 4 doors placed clear of racks and columns"},
            {"sheet": "A-602", "note": "CT-1 cable tray 683 x 127 mm, >= 300 mm separation from power, overhead or plenum", "status": "applied", "detail": "Routed in upper plenum tier Z=[-187, -60] as planar 2-branch comb; min separation from BW-1 = 324.5 mm >= 300 mm"},
            {"sheet": "A-602", "note": "BW-1 busway 128 x 147 mm, support at 1500 mm max, overhead or plenum", "status": "applied", "detail": "Routed in upper plenum tier Z=[-207, -60] as non-crossing planar U-loop; supports placed at <= 1500 mm max span"},
            {"sheet": "A-602", "note": "CHW-1 DN100 steel pipe OD 114.3 mm + 25.4 mm insulation = 165.1 mm coordination OD, overhead or plenum", "status": "applied", "detail": "Modeled at full 165.1 mm insulated OD in lower plenum tier Z=[-432.55, -267.45]; serves all 4 rows and all 16 CRAHs within 1745 mm (2D)"},
            {"sheet": "E-101", "note": "Busway and telecom service entry on West wall at Y=12470 mm; NEC 110.26(E) 1800 mm dedicated space above PDUs", "status": "applied", "detail": "CT-1 enters at (0, 12835) and BW-1 at (0, 12105), both 365 mm from (0, 12470) with 324.5 mm surface separation; zero CHW in dedicated PDU space"},
            {"sheet": "M-101", "note": "CHW service entry on West wall at Y=12470 mm; 25.4 mm closed-cell insulation; 914 mm CRAH service clearance", "status": "applied", "detail": "CHW-1 enters at exact (0, 12470, -350) and serves all 4 perimeter CRAHs and all 12 in-row CRAHs"},
            {"sheet": "F-101", "note": "104 pendent sprinkler heads (94 ceiling at +3024.6 mm on 2500 mm grid with notch/column relocations + 10 in-aisle at +1890 mm under CAC-BC); 460 mm standoff & NFPA 13 450 mm obstruction rule", "status": "applied", "detail": "All 104 heads rebuilt at exact sheet coordinates; under-floor routing achieves > 1950 mm vertical clearance below every in-aisle deflector and > 3084 mm below every ceiling deflector"},
        ],
    }
    recon_path = os.path.join(out_dir, "reconciliation.json")
    with open(recon_path, "w", encoding="utf-8") as rf:
        json.dump(reconciliation, rf, indent=2)


if __name__ == "__main__":
    out_ifc = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "model.ifc"
    )
    build_model(out_ifc)
