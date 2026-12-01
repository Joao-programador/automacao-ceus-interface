"""Shared low-poly architectural life props, stylized human figures, and PBR material helpers.

All geometry helpers build directly into caller-owned bmesh instances using Blender Z-up
metric coordinates, slight joint/floor overlap (>= 0.01 m) to prevent floating/back-to-back
artifacts in qa_check, zero n-gons, and explicit box UVs via utils primitives.
"""

import math
import bpy
import bmesh
from mathutils import Matrix

import spec
import utils


# Additional PBR materials for CEU architectural life & night warmth (sRGB base colors -> linear)
LIFE_MATERIAL_SPECS = {
    "M_Skin_Light": {"base": (0.85, 0.67, 0.55), "rough": 0.62, "metal": 0.0},
    "M_Skin_Medium": {"base": (0.64, 0.44, 0.31), "rough": 0.62, "metal": 0.0},
    "M_Skin_Dark": {"base": (0.32, 0.20, 0.14), "rough": 0.65, "metal": 0.0},
    "M_Hair_Dark": {"base": (0.09, 0.08, 0.08), "rough": 0.78, "metal": 0.0},
    "M_Cloth_Orange": {"base": (0.94, 0.51, 0.02), "rough": 0.72, "metal": 0.0},
    "M_Cloth_Blue": {"base": (0.06, 0.28, 0.72), "rough": 0.72, "metal": 0.0},
    "M_Cloth_Teal": {"base": (0.07, 0.52, 0.56), "rough": 0.72, "metal": 0.0},
    "M_Cloth_Yellow": {"base": (0.92, 0.72, 0.12), "rough": 0.72, "metal": 0.0},
    "M_Cloth_Coral": {"base": (0.86, 0.30, 0.24), "rough": 0.72, "metal": 0.0},
    "M_Cloth_Navy": {"base": (0.10, 0.14, 0.26), "rough": 0.76, "metal": 0.0},
    "M_Cloth_White": {"base": (0.86, 0.87, 0.89), "rough": 0.72, "metal": 0.0},
    "M_Play_Red": {"base": (0.86, 0.18, 0.16), "rough": 0.36, "metal": 0.05},
    "M_Play_Yellow": {"base": (0.94, 0.74, 0.08), "rough": 0.36, "metal": 0.05},
    "M_Play_Blue": {"base": (0.10, 0.42, 0.86), "rough": 0.36, "metal": 0.05},
    "M_Play_Rubber": {"base": (0.18, 0.52, 0.44), "rough": 0.88, "metal": 0.0},
    "M_Furniture_Wood": {"base": (0.58, 0.39, 0.22), "rough": 0.52, "metal": 0.0},
    "M_Furniture_White": {"base": (0.88, 0.88, 0.86), "rough": 0.42, "metal": 0.0},
    "M_Furniture_Fabric": {"base": (0.24, 0.32, 0.44), "rough": 0.84, "metal": 0.0},
    "M_Chrome_Metal": {"base": (0.76, 0.78, 0.81), "rough": 0.26, "metal": 0.90},
    "M_Book_Spine": {"base": (0.68, 0.26, 0.20), "rough": 0.68, "metal": 0.0},
    "M_Leaf_Shrub": {"base": (0.19, 0.44, 0.18), "rough": 0.78, "metal": 0.0},
    "M_Lamp_Interior_Warm": {
        "base": (1.00, 0.92, 0.78),
        "rough": 0.20,
        "metal": 0.0,
        "emissive": (1.00, 0.86, 0.62),
        "emissive_strength": 0.20,
    },
}

LIFE_MAT_ORDER = list(LIFE_MATERIAL_SPECS.keys())


def _srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _create_life_material(name: str, cfg: dict):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    lin = tuple(_srgb_to_linear(v) for v in cfg["base"]) + (1.0,)
    if "Base Color" in bsdf.inputs:
        bsdf.inputs["Base Color"].default_value = lin
    if "Roughness" in bsdf.inputs:
        bsdf.inputs["Roughness"].default_value = cfg["rough"]
    if "Metallic" in bsdf.inputs:
        bsdf.inputs["Metallic"].default_value = cfg["metal"]
    if "emissive" in cfg:
        elin = tuple(_srgb_to_linear(v) for v in cfg["emissive"]) + (1.0,)
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = elin
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = cfg.get("emissive_strength", 0.2)
    return mat


def ensure_life_materials(mats: dict):
    """Ensure all base + life materials exist and return (mat_list, idx_map)."""
    for name, cfg in LIFE_MATERIAL_SPECS.items():
        if name not in mats:
            mats[name] = _create_life_material(name, cfg)
    all_names = list(spec.MAT_NAMES) + [n for n in LIFE_MAT_ORDER if n not in spec.MAT_NAMES]
    mat_list = [mats[n] for n in all_names]
    idx_map = {n: i for i, n in enumerate(all_names)}
    return mat_list, idx_map


def _rot_xy(cx: float, cy: float, lx: float, ly: float, yaw: float):
    ca, sa = math.cos(yaw), math.sin(yaw)
    return (cx + lx * ca - ly * sa, cy + lx * sa + ly * ca)


def add_oriented_box(bm, cx: float, cy: float, dx: float, dy: float, z0: float, z1: float,
                     yaw: float = 0.0, mat_idx: int = 0, uv_scale: float = 4.0):
    """Build a box centered at (cx, cy) rotated by yaw (radians around Z)."""
    if z1 < z0:
        z0, z1 = z1, z0
    hx, hy = 0.5 * abs(dx), 0.5 * abs(dy)
    corners = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
    bot = [(_rot_xy(cx, cy, lx, ly, yaw) + (z0,)) for lx, ly in corners]
    top = [(_rot_xy(cx, cy, lx, ly, yaw) + (z1,)) for lx, ly in corners]
    return utils.add_quad_prism(bm, bot, top, mat_idx=mat_idx, uv_scale=uv_scale)


def add_oriented_slab_tilt(bm, p0_xy, p1_xy, width: float, z0: float, z1: float,
                           thick: float = 0.08, mat_idx: int = 0, uv_scale: float = 4.0):
    """Build a tilted plank/slide deck from p0_xy@z0 to p1_xy@z1 with vertical thickness."""
    x0, y0 = p0_xy
    x1, y1 = p1_xy
    vx, vy = x1 - x0, y1 - y0
    dist = max(1e-4, math.hypot(vx, vy))
    nx, ny = -vy / dist * (0.5 * width), vx / dist * (0.5 * width)
    b_pts = [(x0 - nx, y0 - ny, z0), (x1 - nx, y1 - ny, z1),
             (x1 + nx, y1 + ny, z1), (x0 + nx, y0 + ny, z0)]
    t_pts = [(x, y, z + thick) for (x, y, z) in b_pts]
    return utils.add_quad_prism(bm, b_pts, t_pts, mat_idx=mat_idx, uv_scale=uv_scale)


def add_person(bm, x: float, y: float, z_ground: float, yaw: float = 0.0,
               pose: str = "stand", scale: float = 1.0,
               skin_idx: int = 0, hair_idx: int = 0, shirt_idx: int = 0,
               pants_idx: int = 0, shoes_idx: int = 0):
    """Add a clean stylized low-poly architectural human (~1.72 m * scale, ~80-108 tris).

    All body segments slightly overlap at joints (>= 0.01 m) and feet penetrate floor by 0.01 m
    so qa_check sees zero floating parts and zero back-to-back coplanar faces.
    pose: 'stand', 'walk', 'sit', 'sport', 'swim'
    """
    s = scale
    zf = z_ground - 0.012 * s
    z_ankle = z_ground + 0.04 * s

    if pose == "swim":
        # Swimmer along local +Y direction at water line z_ground
        torso_len = 0.56 * s
        add_oriented_box(bm, x, y, 0.34 * s, torso_len, z_ground - 0.10 * s, z_ground + 0.08 * s,
                         yaw=yaw, mat_idx=shirt_idx)
        hx, hy = _rot_xy(x, y, 0.0, 0.36 * s, yaw)
        add_oriented_box(bm, hx, hy, 0.19 * s, 0.21 * s, z_ground - 0.04 * s, z_ground + 0.14 * s,
                         yaw=yaw, mat_idx=skin_idx)
        add_oriented_box(bm, hx, hy, 0.20 * s, 0.22 * s, z_ground + 0.09 * s, z_ground + 0.16 * s,
                         yaw=yaw, mat_idx=hair_idx)
        ax, ay = _rot_xy(x, y, -0.20 * s, 0.56 * s, yaw)
        add_oriented_box(bm, ax, ay, 0.08 * s, 0.48 * s, z_ground - 0.04 * s, z_ground + 0.05 * s,
                         yaw=yaw, mat_idx=skin_idx)
        lx, ly = _rot_xy(x, y, 0.0, -0.44 * s, yaw)
        add_oriented_box(bm, lx, ly, 0.26 * s, 0.42 * s, z_ground - 0.09 * s, z_ground + 0.05 * s,
                         yaw=yaw, mat_idx=pants_idx)
        return

    if pose == "sit":
        # Seated person: seat top around z_ground + 0.45*s (legs/shoes clear chair frame cleanly)
        seat_z = z_ground + 0.45 * s
        for side in (-1.0, 1.0):
            kx, ky = _rot_xy(x, y, side * 0.09 * s, 0.19 * s, yaw)
            add_oriented_box(bm, kx, ky, 0.11 * s, 0.14 * s, z_ankle, seat_z + 0.025 * s,
                             yaw=yaw, mat_idx=pants_idx)
            add_oriented_box(bm, kx, ky, 0.125 * s, 0.21 * s, zf, z_ground + 0.075 * s,
                             yaw=yaw, mat_idx=shoes_idx)
        tx, ty = _rot_xy(x, y, 0.0, 0.03 * s, yaw)
        add_oriented_box(bm, tx, ty, 0.32 * s, 0.35 * s, seat_z - 0.035 * s, seat_z + 0.14 * s,
                         yaw=yaw, mat_idx=pants_idx)
        bx, by = _rot_xy(x, y, 0.0, -0.055 * s, yaw)
        add_oriented_box(bm, bx, by, 0.37 * s, 0.21 * s, seat_z + 0.11 * s, seat_z + 0.60 * s,
                         yaw=yaw, mat_idx=shirt_idx)
        for side in (-1.0, 1.0):
            ax, ay = _rot_xy(x, y, side * 0.21 * s, 0.04 * s, yaw)
            add_oriented_box(bm, ax, ay, 0.10 * s, 0.26 * s, seat_z + 0.22 * s, seat_z + 0.46 * s,
                             yaw=yaw, mat_idx=shirt_idx)
        add_oriented_box(bm, bx, by, 0.19 * s, 0.20 * s, seat_z + 0.58 * s, seat_z + 0.81 * s,
                         yaw=yaw, mat_idx=skin_idx)
        add_oriented_box(bm, bx, by, 0.225 * s, 0.235 * s, seat_z + 0.75 * s, seat_z + 0.85 * s,
                         yaw=yaw, mat_idx=hair_idx)
        return

    # Standing / Walking / Sport active stances (+Y local facing)
    stride = 0.14 * s if pose == "walk" else (0.18 * s if pose == "sport" else 0.0)
    hip_z = z_ground + 0.84 * s
    sh_z = z_ground + 1.41 * s
    head_top = z_ground + 1.70 * s

    for side in (-1.0, 1.0):
        fy = side * stride
        lx, ly = _rot_xy(x, y, side * 0.10 * s, fy, yaw)
        add_oriented_box(bm, lx, ly, 0.125 * s, 0.145 * s, z_ankle, hip_z + 0.03 * s,
                         yaw=yaw, mat_idx=pants_idx)
        add_oriented_box(bm, lx, ly, 0.145 * s, 0.215 * s, zf, z_ground + 0.085 * s,
                         yaw=yaw, mat_idx=shoes_idx)

    # Torso / shirt (overlaps hips by 0.02 m)
    add_oriented_box(bm, x, y, 0.40 * s, 0.23 * s, hip_z - 0.02 * s, sh_z + 0.02 * s,
                     yaw=yaw, mat_idx=shirt_idx)

    # Arms
    for side in (-1.0, 1.0):
        arm_z0 = z_ground + (1.10 if (pose == "sport" and side > 0) else 0.78) * s
        arm_z1 = z_ground + (1.56 if (pose == "sport" and side > 0) else 1.38) * s
        arm_y = (-side * 0.12 * s) if stride > 0 else (0.08 * s if pose == "sport" else 0.0)
        ax, ay = _rot_xy(x, y, side * 0.225 * s, arm_y, yaw)
        add_oriented_box(bm, ax, ay, 0.10 * s, 0.115 * s, arm_z0, arm_z1, yaw=yaw, mat_idx=shirt_idx)
        add_oriented_box(bm, ax, ay, 0.072 * s, 0.082 * s, arm_z0 - 0.10 * s, arm_z0 + 0.025 * s,
                         yaw=yaw, mat_idx=skin_idx)

    # Neck + head + hair cap (>= 0.015 * s overhang prevents <= 0.005 m z-fighting)
    add_oriented_box(bm, x, y, 0.19 * s, 0.20 * s, sh_z - 0.02 * s, head_top - 0.03 * s,
                     yaw=yaw, mat_idx=skin_idx)
    add_oriented_box(bm, x, y, 0.225 * s, 0.235 * s, head_top - 0.09 * s, head_top + 0.02 * s,
                     yaw=yaw, mat_idx=hair_idx)


def add_bench_slatted(bm, x: float, y: float, z_ground: float, yaw: float = 0.0,
                      length: float = 2.1, wood_idx: int = 0, metal_idx: int = 0):
    """Build a crisp architectural park/courtyard bench with legs anchored cleanly."""
    z0 = z_ground - 0.015
    for lx in (-0.38 * length, 0.38 * length):
        px, py = _rot_xy(x, y, lx, 0.0, yaw)
        add_oriented_box(bm, px, py, 0.08, 0.48, z0, z_ground + 0.445, yaw=yaw, mat_idx=metal_idx)
    # Seat plank + backrest (clear overlap >= 0.015 m)
    add_oriented_box(bm, x, y, length, 0.52, z_ground + 0.42, z_ground + 0.49, yaw=yaw, mat_idx=wood_idx)
    bx, by = _rot_xy(x, y, 0.0, -0.22, yaw)
    add_oriented_box(bm, bx, by, length, 0.055, z_ground + 0.52, z_ground + 0.84, yaw=yaw, mat_idx=wood_idx)
    for lx in (-0.38 * length, 0.38 * length):
        px, py = _rot_xy(x, y, lx, -0.22, yaw)
        add_oriented_box(bm, px, py, 0.075, 0.08, z_ground + 0.46, z_ground + 0.85, yaw=yaw, mat_idx=metal_idx)


def add_table(bm, x: float, y: float, z_ground: float, w: float = 1.4, d: float = 0.8,
              h: float = 0.75, yaw: float = 0.0, top_idx: int = 0, frame_idx: int = 0,
              round_top: bool = False):
    """Build a clean table with 4 legs or pedestal penetrating floor by 0.015 m (zero n-gons)."""
    z0 = z_ground - 0.015
    if round_top:
        r = 0.5 * min(w, d)
        c_faces = []
        c_faces.extend(utils.add_cylinder(bm, x, y, z0, z_ground + 0.05, radius=max(0.24, r * 0.45), segs=8, mat_idx=frame_idx))
        c_faces.extend(utils.add_cylinder(bm, x, y, z_ground + 0.03, z_ground + h - 0.02, radius=0.045, segs=8, mat_idx=frame_idx))
        c_faces.extend(utils.add_cylinder(bm, x, y, z_ground + h - 0.045, z_ground + h, radius=r, segs=12, mat_idx=top_idx))
        ngons = [f for f in c_faces if f.is_valid and len(f.verts) > 4]
        if ngons:
            bmesh.ops.triangulate(bm, faces=ngons)
    else:
        add_oriented_box(bm, x, y, w, d, z_ground + h - 0.045, z_ground + h, yaw=yaw, mat_idx=top_idx)
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                lx, ly = _rot_xy(x, y, sx * (0.5 * w - 0.08), sy * (0.5 * d - 0.08), yaw)
                add_oriented_box(bm, lx, ly, 0.05, 0.05, z0, z_ground + h - 0.025, yaw=yaw, mat_idx=frame_idx)


def add_chair(bm, x: float, y: float, z_ground: float, yaw: float = 0.0, scale: float = 1.0,
              seat_idx: int = 0, frame_idx: int = 0):
    """Build a compact institutional chair with clean overlap and floor contact."""
    s = scale
    z0 = z_ground - 0.028 * s
    sh = z_ground + 0.44 * s
    add_oriented_box(bm, x, y, 0.50 * s, 0.48 * s, sh - 0.04 * s, sh, yaw=yaw, mat_idx=seat_idx)
    # Two centered backrest uprights + wide backrest clear of legs & seated torso by >= 0.02 * s
    for sx in (-1.0, 1.0):
        px, py = _rot_xy(x, y, sx * 0.195 * s, -0.175 * s, yaw)
        add_oriented_box(bm, px, py, 0.034 * s, 0.034 * s, z0, z_ground + 0.72 * s, yaw=yaw, mat_idx=frame_idx)
        fx, fy = _rot_xy(x, y, sx * 0.195 * s, 0.175 * s, yaw)
        add_oriented_box(bm, fx, fy, 0.034 * s, 0.034 * s, z0, sh - 0.015 * s, yaw=yaw, mat_idx=frame_idx)
    bx, by = _rot_xy(x, y, 0.0, -0.21 * s, yaw)
    add_oriented_box(bm, bx, by, 0.50 * s, 0.05 * s, sh + 0.08 * s, z_ground + 0.82 * s,
                     yaw=yaw, mat_idx=seat_idx)


def add_bookshelf(bm, x: float, y: float, z_ground: float, yaw: float = 0.0,
                  w: float = 2.0, d: float = 0.38, h: float = 1.80,
                  wood_idx: int = 0, frame_idx: int = 0, book_idxs: list = None):
    """Build a library shelving unit with back/shelf boards and colorful book blocks."""
    z0 = z_ground - 0.015
    add_oriented_box(bm, x, y, w - 0.04, d - 0.03, z_ground - 0.005, z_ground + 0.075, yaw=yaw, mat_idx=frame_idx)
    for sx in (-0.5 * w + 0.03, 0.5 * w - 0.03):
        px, py = _rot_xy(x, y, sx, 0.0, yaw)
        add_oriented_box(bm, px, py, 0.055, d, z0, z_ground + h, yaw=yaw, mat_idx=wood_idx)
    add_oriented_box(bm, x, y, w + 0.02, d + 0.02, z_ground + h - 0.045, z_ground + h + 0.012, yaw=yaw, mat_idx=wood_idx)
    n_shelves = 4
    book_h = min(0.24, (h / n_shelves) * 0.62)
    books = book_idxs or [wood_idx]
    for si in range(1, n_shelves):
        sz = z_ground + (h * si) / n_shelves
        add_oriented_box(bm, x, y, w - 0.045, d - 0.025, sz - 0.02, sz + 0.02, yaw=yaw, mat_idx=wood_idx)
        # Colored book blocks resting cleanly on shelf top without touching shelf above
        for bi in range(3):
            bx_local = -0.30 * w + bi * (0.28 * w)
            bx, by = _rot_xy(x, y, bx_local, 0.0, yaw)
            b_idx = books[(si + bi) % len(books)]
            add_oriented_box(bm, bx, by, 0.20 * w, d * 0.58, sz + 0.008, sz + 0.008 + book_h, yaw=yaw, mat_idx=b_idx)


def add_shrub(bm, x: float, y: float, z_ground: float, radius: float = 0.55, leaf_idx: int = 0):
    """Build a lightweight 1-subdiv faceted architectural shrub anchored into terrain/soil."""
    uv_layer = bm.loops.layers.uv.verify()
    mat_xf = Matrix.Translation((x, y, z_ground + radius * 0.42)) @ Matrix.Diagonal((1.0, 1.0, 0.78, 1.0))
    res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=radius, matrix=mat_xf)
    for v in res["verts"]:
        for f in v.link_faces:
            f.material_index = leaf_idx
            f.normal_update()
            utils._box_uv_face(f, uv_layer, 2.0)


def add_emissive_fixture(bm, x0: float, x1: float, y0: float, y1: float,
                         z_ceiling: float, thick: float = 0.05, mat_idx: int = 0):
    """Attach a warm ceiling light strip slightly overlapping ceiling soffit."""
    return utils.add_box(bm, x0, x1, y0, y1, z_ceiling - thick, z_ceiling + 0.015, mat_idx=mat_idx)
