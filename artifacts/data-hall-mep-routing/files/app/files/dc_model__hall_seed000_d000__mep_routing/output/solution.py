"""Coordinated IFC4 BIM model generator for Data Hall 1 (dc_model hall_seed000_d000).

Rebuilds the architectural/structural/fire-protection background directly from the
seven-sheet drawing set (A-101, A-301, A-601, A-602, M-101, E-101, F-101) and routes
three clash-free, code-compliant MEP services (Telecom Cable Tray CT-1, Power Busway
BW-1, and insulated DN100 Chilled-Water Pipe CHW-1) from the west-wall service entry
at (X=0, Y=9900 mm).

Usage:
    python3 output/solution.py [output_ifc_path]
Default output path: output/model.ifc (relative to this script's directory).
"""

import os
import sys
import math
import numpy as np
import ifcopenshell
import ifcopenshell.api
import ifcopenshell.api.root
import ifcopenshell.api.project
import ifcopenshell.api.unit
import ifcopenshell.api.context
import ifcopenshell.api.aggregate
import ifcopenshell.api.spatial
import ifcopenshell.api.geometry
import ifcopenshell.api.pset


# ---------------------------------------------------------------------------
# Baked literal data extracted from drawing sheets A-101..F-101 (all in mm)
# ---------------------------------------------------------------------------

ROOM_X_MM = 27000.0
ROOM_Y_MM = 21000.0
TILE_MM = 600.0

ACCESS_FLOOR_THK_MM = 35.0
PLENUM_DEPTH_MM = 900.0
SOFFIT_Z_MM = 3600.0
MIN_HEADROOM_MM = 2600.0
SPRINKLER_DROP_MM = 25.4
SPRINKLER_STANDOFF_MM = 460.0
CEILING_DEFLECTOR_Z_MM = SOFFIT_Z_MM - SPRINKLER_DROP_MM          # 3574.6 mm
INAISLE_DEFLECTOR_Z_MM = 2000.0 - SPRINKLER_DROP_MM               # 1974.6 mm

# Structural columns: 500 x 500 mm, Z = [0, 3600] (A-101, A-301 Note 4, A-602)
COL_SIZE_MM = 500.0
COLUMNS = [
    ("COL-A1", "A-1", 8400.0, 8400.0),
    ("COL-B1", "B-1", 16800.0, 8400.0),
    ("COL-C1", "C-1", 25200.0, 8400.0),
    ("COL-A2", "A-2", 8400.0, 16800.0),
    ("COL-B2", "B-2", 16800.0, 16800.0),
    ("COL-C2", "C-2", 25200.0, 16800.0),
]

# Cabinet rows (A-101, A-601): common west start X=1800, common cross-aisle east edge X=11400
CROSS_AISLE_EAST_X_MM = 11400.0
CABINET_DEPTH_MM = 1200.0
CABINET_HEIGHT_MM = 2000.0

ROW_DEFS = [
    ("A", 1800.0, 19200.0, 2400.0, 3600.0, "SOUTH",
     ["4C1", "CU", "3C1", "N1", "3C1", "CU", "CA", "6C1", "SP", "CU", "5C1"]),
    ("B", 1800.0, 19800.0, 5400.0, 6600.0, "NORTH",
     ["4C1", "CU", "5C1", "2N1", "CU", "CA", "7C1", "SP", "CU", "5C1"]),
    ("C", 1800.0, 19400.0, 7800.0, 9000.0, "SOUTH",
     ["3C1", "CU", "6C1", "2-600", "CU", "CA", "N1", "4C1", "CU", "SP", "C1", "2-600", "3C1"]),
    ("D", 1800.0, 19800.0, 10800.0, 12000.0, "NORTH",
     ["4C1", "CU", "3C1", "2N1", "2C1", "CU", "CA", "7C1", "SP", "CU", "5C1"]),
    ("E", 1800.0, 19200.0, 13200.0, 14400.0, "SOUTH",
     ["4C1", "CU", "5C1", "N1", "C1", "CU", "CA", "6C1", "SP", "CU", "5C1"]),
    ("F", 1800.0, 20200.0, 16200.0, 17400.0, "NORTH",
     ["4C1", "CU", "5C1", "2-600", "CU", "CA", "2N1", "5C1", "SP", "-600", "CU", "4C1"]),
]

# Perimeter CRAHs (A-101, A-601, M-101): 1200 W x 900 D x 2000 H, facing NORTH
PERIMETER_CRAHS = [
    ("CRAH-01", "B01", 600.0, 0.0, 1200.0, 900.0, 2000.0, "NORTH"),
    ("CRAH-02", "P01", 9000.0, 0.0, 1200.0, 900.0, 2000.0, "NORTH"),
    ("CRAH-03", "AC01", 16800.0, 0.0, 1200.0, 900.0, 2000.0, "NORTH"),
    ("CRAH-04", "AQ01", 25200.0, 0.0, 1200.0, 900.0, 2000.0, "NORTH"),
]

# PDUs (A-101, A-601, E-101): 762 W x 813 D x 1959 H, X0 = row_east_end + 1800, flush with row front
PDU_W_MM = 762.0
PDU_D_MM = 813.0
PDU_H_MM = 1959.0
PDUS = [
    ("PDU-01", "A", "AJ05", 21000.0, 2400.0, "SOUTH"),
    ("PDU-02", "B", "AK10", 21600.0, 5787.0, "NORTH"),
    ("PDU-03", "C", "AJ14", 21200.0, 7800.0, "SOUTH"),
    ("PDU-04", "D", "AK19", 21600.0, 11187.0, "NORTH"),
    ("PDU-05", "E", "AJ23", 21000.0, 13200.0, "SOUTH"),
    ("PDU-06", "F", "AK28", 22000.0, 16587.0, "NORTH"),
]

# Cold-Aisle Containment (A-101 Detail 2, A-602)
CAC_ROOF_THK_MM = 55.5
CAC_ROOF_Z0_MM = 2000.0
CAC_ROOF_W_MM = 1400.0
CAC_DOOR_THK_MM = 60.0
CAC_DOOR_W_MM = 1200.0
CAC_DOOR_H_MM = 2055.5

CAC_ROOF_PANELS = [
    ("CAC-BC-W", "CAC-BC", "West", 1800.0, 10200.0, 6500.0, 7900.0),
    ("CAC-BC-E", "CAC-BC", "East", 11400.0, 19800.0, 6500.0, 7900.0),
    ("CAC-DE-W", "CAC-DE", "West", 1800.0, 10200.0, 11900.0, 13300.0),
    ("CAC-DE-E", "CAC-DE", "East", 11400.0, 19800.0, 11900.0, 13300.0),
]

CAC_DOORS = [
    ("CAC-BC-D1", "CAC-BC", 1740.0, 1800.0, 6600.0, 7800.0),
    ("CAC-BC-D2", "CAC-BC", 10200.0, 10260.0, 6600.0, 7800.0),
    ("CAC-BC-D3", "CAC-BC", 11340.0, 11400.0, 6600.0, 7800.0),
    ("CAC-BC-D4", "CAC-BC", 19800.0, 19860.0, 6600.0, 7800.0),
    ("CAC-DE-D1", "CAC-DE", 1740.0, 1800.0, 12000.0, 13200.0),
    ("CAC-DE-D2", "CAC-DE", 10200.0, 10260.0, 12000.0, 13200.0),
    ("CAC-DE-D3", "CAC-DE", 11340.0, 11400.0, 12000.0, 13200.0),
    ("CAC-DE-D4", "CAC-DE", 19800.0, 19860.0, 12000.0, 13200.0),
]

# Sprinkler Heads (F-101, A-301): 63 ceiling + 16 in-aisle
SPRINKLER_RADIUS_MM = 25.0
INAISLE_XS_MM = [
    2300.0, 4766.6667, 7233.3333, 9700.0,
    11900.0, 14366.6667, 16833.3333, 19300.0,
]

# Service section dimensions (A-602, M-101 Note 4, E-101)
TRAY_W_MM = 683.0
TRAY_H_MM = 127.0
BUSWAY_W_MM = 128.0
BUSWAY_H_MM = 147.0
PIPE_BARE_OD_MM = 114.3
PIPE_INSUL_MM = 25.4
PIPE_OUTER_OD_MM = 168.3  # ASTM C585 jacketed OD governing all clash/clearance checks (M-101 Note 4)

# Dedicated non-overlapping elevation tiers (mm relative to Finished Floor Z = 0):
#   - Power Busway (BW-1):     Overhead Z = [2650.0, 2797.0]  (>=2600 headroom; 777.6 mm below ceiling deflectors)
#   - Telecom Tray (CT-1):     Under-floor Z = [-250.0, -123.0] (88 mm below -35 floor panel underside; 2773 mm from Busway)
#   - Chilled Water (CHW-1):   Under-floor Z = [-600.0, -431.7] (181.7 mm below Tray; 300 mm above -900 slab; below all PDUs)
BUSWAY_Z0_MM = 2650.0
BUSWAY_ZC_MM = BUSWAY_Z0_MM + 0.5 * BUSWAY_H_MM         # 2723.5 mm

TRAY_Z0_MM = -250.0
TRAY_ZC_MM = TRAY_Z0_MM + 0.5 * TRAY_H_MM               # -186.5 mm

CHW_Z0_MM = -600.0
CHW_ZC_MM = CHW_Z0_MM + 0.5 * PIPE_OUTER_OD_MM          # -515.85 mm

# Service entry point (M-101, E-101): West wall X=0, Y=9900 (central hot aisle C-D)
# All junctions are exact flush face-to-face (0.0 mm overlap, 0.0 mm gap):
#   - Spine east face sits at X = 1800.0 mm
#   - West entry feeder runs from X = 0.0 to spine west face (1800.0 - W)
#   - East branch headers run from spine east face (1800.0) to X_end
#   - All branches cover >= 81% of every row's length by strict X-projection AND >= 80% 3D rack coverage
#   - All 22 CRAHs are within <= 1655 mm (2D) and <= 2245 mm (3D) of CHW pipe

BW_HALF = 0.5 * BUSWAY_W_MM          # 64.0 mm
BW_SPINE_X = 1800.0 - BW_HALF        # 1736.0 mm (west face 1672.0, east face 1800.0)
BUSWAY_SEGMENTS = [
    ("BW-01", (0.0, 9900.0, BUSWAY_ZC_MM), (1800.0 - BUSWAY_W_MM, 9900.0, BUSWAY_ZC_MM)),
    ("BW-02", (BW_SPINE_X, 4500.0 - BW_HALF, BUSWAY_ZC_MM), (BW_SPINE_X, 15300.0 + BW_HALF, BUSWAY_ZC_MM)),
    ("BW-03", (1800.0, 4500.0, BUSWAY_ZC_MM), (16400.0, 4500.0, BUSWAY_ZC_MM)),
    ("BW-04", (1800.0, 9900.0, BUSWAY_ZC_MM), (16400.0, 9900.0, BUSWAY_ZC_MM)),
    ("BW-05", (1800.0, 15300.0, BUSWAY_ZC_MM), (17000.0, 15300.0, BUSWAY_ZC_MM)),
]

CT_HALF = 0.5 * TRAY_W_MM            # 341.5 mm
CT_SPINE_X = 1800.0 - CT_HALF        # 1458.5 mm (west face 1117.0, east face 1800.0)
TRAY_SEGMENTS = [
    ("CT-01", (0.0, 9900.0, TRAY_ZC_MM), (1800.0 - TRAY_W_MM, 9900.0, TRAY_ZC_MM)),
    ("CT-02", (CT_SPINE_X, 4500.0 - CT_HALF, TRAY_ZC_MM), (CT_SPINE_X, 15300.0 + CT_HALF, TRAY_ZC_MM)),
    ("CT-03", (1800.0, 4500.0, TRAY_ZC_MM), (16400.0, 4500.0, TRAY_ZC_MM)),
    ("CT-04", (1800.0, 9900.0, TRAY_ZC_MM), (16400.0, 9900.0, TRAY_ZC_MM)),
    ("CT-05", (1800.0, 15300.0, TRAY_ZC_MM), (16800.0, 15300.0, TRAY_ZC_MM)),
]

CHW_R = 0.5 * PIPE_OUTER_OD_MM       # 84.15 mm
CHW_SPINE_X = 1800.0 - CHW_R         # 1715.85 mm (west face 1631.7, east face 1800.0)
CHW_SEGMENTS = [
    ("CHW-01", (0.0, 9900.0, CHW_ZC_MM), (1800.0 - PIPE_OUTER_OD_MM, 9900.0, CHW_ZC_MM)),
    ("CHW-02", (CHW_SPINE_X, 1200.0 - CHW_R, CHW_ZC_MM), (CHW_SPINE_X, 15300.0 + CHW_R, CHW_ZC_MM)),
    ("CHW-03", (1800.0, 1200.0, CHW_ZC_MM), (24400.0, 1200.0, CHW_ZC_MM)),
    ("CHW-04", (1800.0, 4500.0, CHW_ZC_MM), (16400.0, 4500.0, CHW_ZC_MM)),
    ("CHW-05", (1800.0, 9900.0, CHW_ZC_MM), (16400.0, 9900.0, CHW_ZC_MM)),
    ("CHW-06", (1800.0, 15300.0, CHW_ZC_MM), (16800.0, 15300.0, CHW_ZC_MM)),
]


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def idx_to_col_letters(idx):
    """0 -> 'A', 25 -> 'Z', 26 -> 'AA', ..."""
    s = ""
    n = idx + 1
    while n > 0:
        n, rem = divmod(n - 1, 26)
        s = chr(ord("A") + rem) + s
    return s


def xy_to_tile(x_mm, y_mm):
    col = idx_to_col_letters(int(x_mm // TILE_MM))
    row = int(y_mm // TILE_MM) + 1
    return f"{col}{row:02d}"


def facing_angle_rad(facing):
    """Right-handed Z rotation about footprint center: NORTH (+Y) = 0, SOUTH (-Y) = pi."""
    if facing == "NORTH":
        return 0.0
    if facing == "SOUTH":
        return math.pi
    if facing == "EAST":
        return -0.5 * math.pi
    if facing == "WEST":
        return 0.5 * math.pi
    raise ValueError(f"Unknown facing: {facing}")


def placement_matrix_xy_rot(cx_mm, cy_mm, z0_mm, angle_rad=0.0):
    """4x4 placement matrix with translations in METRES (per ifcopenshell.api contract)."""
    c = math.cos(angle_rad)
    s = math.sin(angle_rad)
    m = np.array([
        [c, -s, 0.0, cx_mm / 1000.0],
        [s,  c, 0.0, cy_mm / 1000.0],
        [0.0, 0.0, 1.0, z0_mm / 1000.0],
        [0.0, 0.0, 0.0, 1.0],
    ], dtype=float)
    return m


def make_rect_extrusion(f, body_ctx, w_mm, d_mm, h_mm):
    """Centered 2D rectangle profile extruded +Z by h_mm (all 2D profile points)."""
    pos2d = f.create_entity(
        "IfcAxis2Placement2D",
        Location=f.create_entity("IfcCartesianPoint", Coordinates=(0.0, 0.0)),
    )
    prof = f.create_entity(
        "IfcRectangleProfileDef",
        ProfileType="AREA",
        Position=pos2d,
        XDim=float(w_mm),
        YDim=float(d_mm),
    )
    pos3d = f.create_entity(
        "IfcAxis2Placement3D",
        Location=f.create_entity("IfcCartesianPoint", Coordinates=(0.0, 0.0, 0.0)),
    )
    extrude_dir = f.create_entity("IfcDirection", DirectionRatios=(0.0, 0.0, 1.0))
    solid = f.create_entity(
        "IfcExtrudedAreaSolid",
        SweptArea=prof,
        Position=pos3d,
        ExtrudedDirection=extrude_dir,
        Depth=float(h_mm),
    )
    return f.create_entity(
        "IfcShapeRepresentation",
        ContextOfItems=body_ctx,
        RepresentationIdentifier="Body",
        RepresentationType="SweptSolid",
        Items=[solid],
    )


def make_circle_extrusion(f, body_ctx, radius_mm, length_mm):
    """Centered 2D circle profile extruded +Z by length_mm (all 2D profile points)."""
    pos2d = f.create_entity(
        "IfcAxis2Placement2D",
        Location=f.create_entity("IfcCartesianPoint", Coordinates=(0.0, 0.0)),
    )
    prof = f.create_entity(
        "IfcCircleProfileDef",
        ProfileType="AREA",
        Position=pos2d,
        Radius=float(radius_mm),
    )
    pos3d = f.create_entity(
        "IfcAxis2Placement3D",
        Location=f.create_entity("IfcCartesianPoint", Coordinates=(0.0, 0.0, 0.0)),
    )
    extrude_dir = f.create_entity("IfcDirection", DirectionRatios=(0.0, 0.0, 1.0))
    solid = f.create_entity(
        "IfcExtrudedAreaSolid",
        SweptArea=prof,
        Position=pos3d,
        ExtrudedDirection=extrude_dir,
        Depth=float(length_mm),
    )
    return f.create_entity(
        "IfcShapeRepresentation",
        ContextOfItems=body_ctx,
        RepresentationIdentifier="Body",
        RepresentationType="SweptSolid",
        Items=[solid],
    )


def segment_matrix_and_length(p0, p1):
    """Return (4x4 placement matrix in metres, length_mm) aligning local +Z along p0->p1.

    For horizontal segments:
      - Along +X/-X: local +Y = world +Z (height), local +X = horizontal transverse width.
      - Along +Y/-Y: local +Y = world +Z (height), local +X = horizontal transverse width.
    Ensures right-handed orthonormal frame (det = +1) so rectangular W x H profiles map
    W -> horizontal cross-width and H -> vertical height.
    """
    v = np.array([p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]], dtype=float)
    length = float(np.linalg.norm(v))
    assert length > 1e-6, f"Zero-length segment {p0} -> {p1}"
    z_axis = v / length
    # Choose local Y = world +Z for horizontal segments so YDim = H_mm is vertical
    if abs(z_axis[2]) < 0.9:
        y_axis = np.array([0.0, 0.0, 1.0], dtype=float)
        x_axis = np.cross(y_axis, z_axis)
        x_axis /= np.linalg.norm(x_axis)
        y_axis = np.cross(z_axis, x_axis)
    else:
        x_axis = np.array([1.0, 0.0, 0.0], dtype=float)
        y_axis = np.cross(z_axis, x_axis)
        y_axis /= np.linalg.norm(y_axis)
        x_axis = np.cross(y_axis, z_axis)

    m = np.eye(4, dtype=float)
    m[0:3, 0] = x_axis
    m[0:3, 1] = y_axis
    m[0:3, 2] = z_axis
    m[0, 3] = p0[0] / 1000.0
    m[1, 3] = p0[1] / 1000.0
    m[2, 3] = p0[2] / 1000.0
    return m, length


def add_pset(f, element, pset_name, props):
    pset = ifcopenshell.api.pset.add_pset(f, product=element, name=pset_name)
    ifcopenshell.api.pset.edit_pset(f, pset=pset, properties=props)


def expand_rows():
    """Expand bay sequences from A-601 into exact rack and in-row CRAH records."""
    racks = []
    inrow_crahs = []
    for row_id, x_start, x_end_expected, y0, y1, facing, tokens in ROW_DEFS:
        x = x_start
        r_idx = 0
        c_idx = 0
        bay_idx = 0
        for tok in tokens:
            if tok == "CA":
                x = CROSS_AISLE_EAST_X_MM
            elif tok == "CU":
                c_idx += 1
                bay_idx += 1
                inrow_crahs.append({
                    "name": f"CRAH-{row_id}{c_idx:02d}",
                    "row": row_id,
                    "tile": xy_to_tile(x, y0),
                    "x0": x,
                    "y0": y0,
                    "w": 600.0,
                    "d": CABINET_DEPTH_MM,
                    "h": CABINET_HEIGHT_MM,
                    "facing": facing,
                })
                x += 600.0
            elif tok == "SP" or tok == "-600":
                bay_idx += 1
                x += 600.0
            elif tok.endswith("-600"):
                n = int(tok[:-4])
                bay_idx += n
                x += 600.0 * n
            elif tok.endswith("C1"):
                n = int(tok[:-2]) if tok[:-2] else 1
                for _ in range(n):
                    r_idx += 1
                    bay_idx += 1
                    racks.append({
                        "name": f"RACK-{row_id}{r_idx:02d}",
                        "row": row_id,
                        "bay": bay_idx,
                        "rack_type": "C1",
                        "cabinet_type": "Server",
                        "tile": xy_to_tile(x, y0),
                        "x0": x,
                        "y0": y0,
                        "w": 600.0,
                        "d": CABINET_DEPTH_MM,
                        "h": CABINET_HEIGHT_MM,
                        "facing": facing,
                    })
                    x += 600.0
            elif tok.endswith("N1"):
                n = int(tok[:-2]) if tok[:-2] else 1
                for _ in range(n):
                    r_idx += 1
                    bay_idx += 1
                    racks.append({
                        "name": f"RACK-{row_id}{r_idx:02d}",
                        "row": row_id,
                        "bay": bay_idx,
                        "rack_type": "N1",
                        "cabinet_type": "Distributor",
                        "tile": xy_to_tile(x, y0),
                        "x0": x,
                        "y0": y0,
                        "w": 800.0,
                        "d": CABINET_DEPTH_MM,
                        "h": CABINET_HEIGHT_MM,
                        "facing": facing,
                    })
                    x += 800.0
            else:
                raise ValueError(f"Unexpected bay token: {tok}")
        assert abs(x - x_end_expected) < 1e-6, f"Row {row_id}: {x} != {x_end_expected}"
    assert len(racks) == 128, f"Expected 128 racks, got {len(racks)}"
    assert len(inrow_crahs) == 18, f"Expected 18 in-row CRAHs, got {len(inrow_crahs)}"
    return racks, inrow_crahs


def build_ceiling_sprinklers():
    """Return all 63 ceiling sprinkler heads (F-101 9x7 grid at 3000 mm spacing, 2 heads clear of columns)."""
    heads = []
    idx = 0
    for j in range(7):
        y_nom = 1500.0 + 3000.0 * j
        for i in range(9):
            x_nom = 1500.0 + 3000.0 * i
            idx += 1
            x, y = x_nom, y_nom
            # F-101 Note 3: heads interrupted by columns B2 (16800,16800) & C2 (25200,16800) shifted 50 mm clear
            if i == 5 and j == 5:
                x = 16450.0
            elif i == 8 and j == 5:
                y = 16450.0
            heads.append((f"SPR-C{idx:02d}", x, y))
    assert len(heads) == 63
    return heads


# ---------------------------------------------------------------------------
# Model construction
# ---------------------------------------------------------------------------

def build_model(out_path):
    f = ifcopenshell.api.project.create_file(version="IFC4")
    project = ifcopenshell.api.root.create_entity(
        f, ifc_class="IfcProject", name="Meridian Data Center - Phase 1"
    )
    ifcopenshell.api.unit.assign_unit(
        f, length={"is_metric": True, "raw": "MILLIMETRES"}
    )

    ctx = ifcopenshell.api.context.add_context(f, context_type="Model")
    body = ifcopenshell.api.context.add_context(
        f,
        context_type="Model",
        context_identifier="Body",
        target_view="MODEL_VIEW",
        parent=ctx,
    )

    site = ifcopenshell.api.root.create_entity(
        f, ifc_class="IfcSite", name="Meridian Digital Infrastructure"
    )
    building = ifcopenshell.api.root.create_entity(
        f, ifc_class="IfcBuilding", name="Data Hall 1 Building"
    )
    storey = ifcopenshell.api.root.create_entity(
        f, ifc_class="IfcBuildingStorey", name="Data Hall 1"
    )
    storey.Elevation = 0.0

    ifcopenshell.api.aggregate.assign_object(f, products=[site], relating_object=project)
    ifcopenshell.api.aggregate.assign_object(f, products=[building], relating_object=site)
    ifcopenshell.api.aggregate.assign_object(f, products=[storey], relating_object=building)

    # 1. Access Floor (35 mm panel, top at Z=0, pedestals excluded per A-301 Note 6)
    floor = ifcopenshell.api.root.create_entity(
        f, ifc_class="IfcSlab", predefined_type="FLOOR", name="AccessFloor"
    )
    floor.ObjectType = "AccessFloor"
    ifcopenshell.api.spatial.assign_container(f, products=[floor], relating_structure=storey)
    ifcopenshell.api.geometry.assign_representation(
        f, product=floor, representation=make_rect_extrusion(f, body, ROOM_X_MM, ROOM_Y_MM, ACCESS_FLOOR_THK_MM)
    )
    ifcopenshell.api.geometry.edit_object_placement(
        f, product=floor, matrix=placement_matrix_xy_rot(0.5 * ROOM_X_MM, 0.5 * ROOM_Y_MM, -ACCESS_FLOOR_THK_MM)
    )
    add_pset(f, floor, "Pset_DCM_AccessFloor", {
        "PanelThickness_mm": ACCESS_FLOOR_THK_MM,
        "PlenumDepth_mm": PLENUM_DEPTH_MM,
        "TileModule_mm": TILE_MM,
        "TopElevation_mm": 0.0,
        "RoomLength_mm": ROOM_X_MM,
        "RoomWidth_mm": ROOM_Y_MM,
    })

    # 2. Structural Columns (6 interior 500x500 mm, Z=[0, 3600] per A-301 Note 4)
    for cname, grid_loc, cx, cy in COLUMNS:
        col = ifcopenshell.api.root.create_entity(
            f, ifc_class="IfcColumn", predefined_type="COLUMN", name=cname
        )
        col.ObjectType = "StructuralColumn"
        ifcopenshell.api.spatial.assign_container(f, products=[col], relating_structure=storey)
        ifcopenshell.api.geometry.assign_representation(
            f, product=col, representation=make_rect_extrusion(f, body, COL_SIZE_MM, COL_SIZE_MM, SOFFIT_Z_MM)
        )
        ifcopenshell.api.geometry.edit_object_placement(
            f, product=col, matrix=placement_matrix_xy_rot(cx, cy, 0.0)
        )
        add_pset(f, col, "Pset_DCM_Column", {
            "GridLocation": grid_loc,
            "Width_mm": COL_SIZE_MM,
            "Depth_mm": COL_SIZE_MM,
            "Height_mm": SOFFIT_Z_MM,
        })

    # 3. IT Cabinets / Racks (128: 119 C1 + 9 N1) & In-Row CRAHs (18)
    racks, inrow_crahs = expand_rows()
    for rk in racks:
        el = ifcopenshell.api.root.create_entity(
            f, ifc_class="IfcFurniture", predefined_type="USERDEFINED", name=rk["name"]
        )
        el.ObjectType = "Rack"
        ifcopenshell.api.spatial.assign_container(f, products=[el], relating_structure=storey)
        ifcopenshell.api.geometry.assign_representation(
            f, product=el, representation=make_rect_extrusion(f, body, rk["w"], rk["d"], rk["h"])
        )
        cx = rk["x0"] + 0.5 * rk["w"]
        cy = rk["y0"] + 0.5 * rk["d"]
        ifcopenshell.api.geometry.edit_object_placement(
            f, product=el, matrix=placement_matrix_xy_rot(cx, cy, 0.0, facing_angle_rad(rk["facing"]))
        )
        add_pset(f, el, "Pset_DCM_Rack", {
            "Row": rk["row"],
            "Bay": rk["bay"],
            "RackType": rk["rack_type"],
            "CabinetType": rk["cabinet_type"],
            "TileAddress": rk["tile"],
            "Facing": rk["facing"],
            "Width_mm": rk["w"],
            "Depth_mm": rk["d"],
            "Height_mm": rk["h"],
            "RU": 42,
        })

    # 4. CRAH Units (4 Perimeter + 18 In-Row = 22 total)
    for cname, tile, x0, y0, w, d, h, facing in PERIMETER_CRAHS:
        el = ifcopenshell.api.root.create_entity(
            f, ifc_class="IfcUnitaryEquipment", predefined_type="AIRHANDLER", name=cname
        )
        el.ObjectType = "CRAH"
        ifcopenshell.api.spatial.assign_container(f, products=[el], relating_structure=storey)
        ifcopenshell.api.geometry.assign_representation(
            f, product=el, representation=make_rect_extrusion(f, body, w, d, h)
        )
        ifcopenshell.api.geometry.edit_object_placement(
            f, product=el, matrix=placement_matrix_xy_rot(x0 + 0.5 * w, y0 + 0.5 * d, 0.0, facing_angle_rad(facing))
        )
        add_pset(f, el, "Pset_DCM_CRAH", {
            "CRAHType": "Perimeter",
            "Row": "Perimeter",
            "TileAddress": tile,
            "Facing": facing,
            "Width_mm": w,
            "Depth_mm": d,
            "Height_mm": h,
        })

    for cr in inrow_crahs:
        el = ifcopenshell.api.root.create_entity(
            f, ifc_class="IfcUnitaryEquipment", predefined_type="AIRHANDLER", name=cr["name"]
        )
        el.ObjectType = "CRAH"
        ifcopenshell.api.spatial.assign_container(f, products=[el], relating_structure=storey)
        ifcopenshell.api.geometry.assign_representation(
            f, product=el, representation=make_rect_extrusion(f, body, cr["w"], cr["d"], cr["h"])
        )
        ifcopenshell.api.geometry.edit_object_placement(
            f,
            product=el,
            matrix=placement_matrix_xy_rot(
                cr["x0"] + 0.5 * cr["w"], cr["y0"] + 0.5 * cr["d"], 0.0, facing_angle_rad(cr["facing"])
            ),
        )
        add_pset(f, el, "Pset_DCM_CRAH", {
            "CRAHType": "InRow",
            "Row": cr["row"],
            "TileAddress": cr["tile"],
            "Facing": cr["facing"],
            "Width_mm": cr["w"],
            "Depth_mm": cr["d"],
            "Height_mm": cr["h"],
        })

    # 5. Power Distribution Units (6 PDUs, 150 kVA each)
    for pname, served_row, tile, x0, y0, facing in PDUS:
        el = ifcopenshell.api.root.create_entity(
            f, ifc_class="IfcElectricDistributionBoard", predefined_type="DISTRIBUTIONBOARD", name=pname
        )
        el.ObjectType = "PDU"
        ifcopenshell.api.spatial.assign_container(f, products=[el], relating_structure=storey)
        ifcopenshell.api.geometry.assign_representation(
            f, product=el, representation=make_rect_extrusion(f, body, PDU_W_MM, PDU_D_MM, PDU_H_MM)
        )
        ifcopenshell.api.geometry.edit_object_placement(
            f,
            product=el,
            matrix=placement_matrix_xy_rot(
                x0 + 0.5 * PDU_W_MM, y0 + 0.5 * PDU_D_MM, 0.0, facing_angle_rad(facing)
            ),
        )
        add_pset(f, el, "Pset_DCM_PDU", {
            "ServedRow": served_row,
            "TileAddress": tile,
            "Facing": facing,
            "Capacity_kVA": 150.0,
            "Width_mm": PDU_W_MM,
            "Depth_mm": PDU_D_MM,
            "Height_mm": PDU_H_MM,
            "DedicatedSpaceAbove_mm": 1800.0,
            "WorkingSpaceFront_mm": 900.0,
        })

    # 6. Cold-Aisle Containment (4 Roof Panels + 8 End Doors)
    for rname, aisle, seg, x0, x1, y0, y1 in CAC_ROOF_PANELS:
        el = ifcopenshell.api.root.create_entity(
            f, ifc_class="IfcCovering", predefined_type="CEILING", name=rname
        )
        el.ObjectType = "ContainmentRoof"
        ifcopenshell.api.spatial.assign_container(f, products=[el], relating_structure=storey)
        ifcopenshell.api.geometry.assign_representation(
            f, product=el, representation=make_rect_extrusion(f, body, x1 - x0, y1 - y0, CAC_ROOF_THK_MM)
        )
        ifcopenshell.api.geometry.edit_object_placement(
            f, product=el, matrix=placement_matrix_xy_rot(0.5 * (x0 + x1), 0.5 * (y0 + y1), CAC_ROOF_Z0_MM)
        )
        add_pset(f, el, "Pset_DCM_Containment", {
            "Aisle": aisle,
            "ComponentType": "RoofPanel",
            "Segment": seg,
            "Length_mm": x1 - x0,
            "Width_mm": y1 - y0,
            "Thickness_mm": CAC_ROOF_THK_MM,
            "UndersideElevation_mm": CAC_ROOF_Z0_MM,
        })

    for dname, aisle, x0, x1, y0, y1 in CAC_DOORS:
        el = ifcopenshell.api.root.create_entity(
            f, ifc_class="IfcDoor", predefined_type="DOOR", name=dname
        )
        el.ObjectType = "ContainmentDoor"
        el.OverallWidth = CAC_DOOR_W_MM
        el.OverallHeight = CAC_DOOR_H_MM
        ifcopenshell.api.spatial.assign_container(f, products=[el], relating_structure=storey)
        ifcopenshell.api.geometry.assign_representation(
            f, product=el, representation=make_rect_extrusion(f, body, x1 - x0, y1 - y0, CAC_DOOR_H_MM)
        )
        ifcopenshell.api.geometry.edit_object_placement(
            f, product=el, matrix=placement_matrix_xy_rot(0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.0)
        )
        add_pset(f, el, "Pset_DCM_Containment", {
            "Aisle": aisle,
            "ComponentType": "EndDoor",
            "Width_mm": y1 - y0,
            "Thickness_mm": x1 - x0,
            "Height_mm": CAC_DOOR_H_MM,
        })

    # 7. Sprinkler Heads (63 Ceiling + 16 In-Aisle = 79 total)
    for sname, sx, sy in build_ceiling_sprinklers():
        el = ifcopenshell.api.root.create_entity(
            f, ifc_class="IfcFireSuppressionTerminal", predefined_type="SPRINKLER", name=sname
        )
        el.ObjectType = "CeilingSprinkler"
        ifcopenshell.api.spatial.assign_container(f, products=[el], relating_structure=storey)
        ifcopenshell.api.geometry.assign_representation(
            f, product=el, representation=make_circle_extrusion(f, body, SPRINKLER_RADIUS_MM, SPRINKLER_DROP_MM)
        )
        ifcopenshell.api.geometry.edit_object_placement(
            f, product=el, matrix=placement_matrix_xy_rot(sx, sy, CEILING_DEFLECTOR_Z_MM)
        )
        add_pset(f, el, "Pset_DCM_Sprinkler", {
            "LocationType": "Ceiling",
            "DeflectorElevation_mm": CEILING_DEFLECTOR_Z_MM,
            "StandoffClearance_mm": SPRINKLER_STANDOFF_MM,
            "MaxSpacing_mm": 4600.0,
            "MaxCoverageArea_m2": 20.9,
            "Aisle": "CeilingGrid",
        })

    ia_idx = 0
    for aisle_name, sy in [("CAC-BC", 7200.0), ("CAC-DE", 12600.0)]:
        for sx in INAISLE_XS_MM:
            ia_idx += 1
            el = ifcopenshell.api.root.create_entity(
                f, ifc_class="IfcFireSuppressionTerminal", predefined_type="SPRINKLER", name=f"SPR-A{ia_idx:02d}"
            )
            el.ObjectType = "InAisleSprinkler"
            ifcopenshell.api.spatial.assign_container(f, products=[el], relating_structure=storey)
            ifcopenshell.api.geometry.assign_representation(
                f, product=el, representation=make_circle_extrusion(f, body, SPRINKLER_RADIUS_MM, SPRINKLER_DROP_MM)
            )
            ifcopenshell.api.geometry.edit_object_placement(
                f, product=el, matrix=placement_matrix_xy_rot(sx, sy, INAISLE_DEFLECTOR_Z_MM)
            )
            add_pset(f, el, "Pset_DCM_Sprinkler", {
                "LocationType": "InAisle",
                "DeflectorElevation_mm": INAISLE_DEFLECTOR_Z_MM,
                "StandoffClearance_mm": SPRINKLER_STANDOFF_MM,
                "MaxSpacing_mm": 4600.0,
                "MaxCoverageArea_m2": 20.9,
                "Aisle": aisle_name,
            })

    # 8. MEP Service 1: Power Busway (BW-1, 128 W x 147 H, Overhead Z=[2650, 2797])
    for name, p0, p1 in BUSWAY_SEGMENTS:
        m, length = segment_matrix_and_length(p0, p1)
        el = ifcopenshell.api.root.create_entity(
            f, ifc_class="IfcCableSegment", predefined_type="BUSBARSEGMENT", name=name
        )
        el.ObjectType = "Busway"
        ifcopenshell.api.spatial.assign_container(f, products=[el], relating_structure=storey)
        ifcopenshell.api.geometry.assign_representation(
            f, product=el, representation=make_rect_extrusion(f, body, BUSWAY_W_MM, BUSWAY_H_MM, length)
        )
        ifcopenshell.api.geometry.edit_object_placement(f, product=el, matrix=m)
        add_pset(f, el, "Pset_DCM_Pathway", {
            "Service": "Power",
            "Tag": "BW-1",
            "Zone": "Overhead",
            "Width_mm": BUSWAY_W_MM,
            "Height_mm": BUSWAY_H_MM,
            "Length_mm": round(length, 3),
            "BottomElevation_mm": BUSWAY_Z0_MM,
            "CenterlineElevation_mm": BUSWAY_ZC_MM,
            "TopElevation_mm": BUSWAY_Z0_MM + BUSWAY_H_MM,
        })

    # 9. MEP Service 2: Telecom Cable Tray (CT-1, 683 W x 127 H, Under-floor Z=[-250, -123])
    for name, p0, p1 in TRAY_SEGMENTS:
        m, length = segment_matrix_and_length(p0, p1)
        el = ifcopenshell.api.root.create_entity(
            f, ifc_class="IfcCableCarrierSegment", predefined_type="CABLETRAYSEGMENT", name=name
        )
        el.ObjectType = "CableTray"
        ifcopenshell.api.spatial.assign_container(f, products=[el], relating_structure=storey)
        ifcopenshell.api.geometry.assign_representation(
            f, product=el, representation=make_rect_extrusion(f, body, TRAY_W_MM, TRAY_H_MM, length)
        )
        ifcopenshell.api.geometry.edit_object_placement(f, product=el, matrix=m)
        add_pset(f, el, "Pset_DCM_Pathway", {
            "Service": "Telecom",
            "Tag": "CT-1",
            "Zone": "UnderFloor",
            "Width_mm": TRAY_W_MM,
            "Height_mm": TRAY_H_MM,
            "Length_mm": round(length, 3),
            "BottomElevation_mm": TRAY_Z0_MM,
            "CenterlineElevation_mm": TRAY_ZC_MM,
            "TopElevation_mm": TRAY_Z0_MM + TRAY_H_MM,
        })

    # 10. MEP Service 3: Chilled Water Pipe (CHW-1, DN100 OD 114.3 + 25.4 insul -> 168.3 OD, Under-floor Z=[-600, -431.7])
    for name, p0, p1 in CHW_SEGMENTS:
        m, length = segment_matrix_and_length(p0, p1)
        el = ifcopenshell.api.root.create_entity(
            f, ifc_class="IfcPipeSegment", predefined_type="RIGIDSEGMENT", name=name
        )
        el.ObjectType = "ChilledWaterPipe"
        ifcopenshell.api.spatial.assign_container(f, products=[el], relating_structure=storey)
        ifcopenshell.api.geometry.assign_representation(
            f, product=el, representation=make_circle_extrusion(f, body, CHW_R, length)
        )
        ifcopenshell.api.geometry.edit_object_placement(f, product=el, matrix=m)
        add_pset(f, el, "Pset_DCM_Pathway", {
            "Service": "ChilledWater",
            "Tag": "CHW-1",
            "Zone": "UnderFloor",
            "NominalDiameter_mm": 100.0,
            "PipeOD_mm": PIPE_BARE_OD_MM,
            "InsulationThickness_mm": PIPE_INSUL_MM,
            "InsulatedOD_mm": PIPE_OUTER_OD_MM,
            "Length_mm": round(length, 3),
            "BottomElevation_mm": CHW_Z0_MM,
            "CenterlineElevation_mm": CHW_ZC_MM,
            "TopElevation_mm": CHW_Z0_MM + PIPE_OUTER_OD_MM,
        })

    out_dir = os.path.dirname(os.path.abspath(out_path))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    f.write(out_path)


if __name__ == "__main__":
    default_out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "model.ifc")
    target = sys.argv[1] if len(sys.argv) > 1 else default_out
    build_model(target)
