"""Interior life, furniture, people, and warm night-lighting builder for Bloco Cultura and Bloco CEMEI.

Populates glazed interior spaces across Ground (Z=0.15), Level 2 (Z=3.50), and Level 3 (Z=7.00)
while strictly avoiding structural columns, interior partitions, stair voids, and curtain walls.

Outputs consolidated meshes parented to `Zona_Vida_Interiores`:
- SM_Vida_Cultura_Int
- SM_Vida_CEMEI_Int
- SM_Vida_Interiores_Pessoas
"""

import math
import bmesh

import spec
import utils
import vida_assets


# ==============================================================================
# MATERIAL PALETTE HELPERS
# ==============================================================================
_SHIRT_MATS = (
    "M_Cloth_Orange",
    "M_Cloth_Blue",
    "M_Cloth_Teal",
    "M_Cloth_Yellow",
    "M_Cloth_Coral",
    "M_Cloth_White",
    "M_Cloth_Navy",
)
_SKIN_MATS = ("M_Skin_Light", "M_Skin_Medium", "M_Skin_Dark")
_PANTS_MATS = ("M_Cloth_Navy", "M_Dark_Metal", "M_Furniture_Fabric")
_PLAY_MATS = ("M_Play_Yellow", "M_Play_Blue", "M_Play_Red")
_BOOK_MATS = ("M_Book_Spine", "M_Play_Blue", "M_Play_Yellow", "M_Cloth_Teal")


def _person_mats(idx: dict, seed: int) -> dict:
    return {
        "skin_idx": idx[_SKIN_MATS[seed % len(_SKIN_MATS)]],
        "hair_idx": idx["M_Hair_Dark"],
        "shirt_idx": idx[_SHIRT_MATS[(seed * 3 + 1) % len(_SHIRT_MATS)]],
        "pants_idx": idx[_PANTS_MATS[(seed * 2) % len(_PANTS_MATS)]],
        "shoes_idx": idx["M_Dark_Metal"],
    }


def _rot(cx: float, cy: float, lx: float, ly: float, yaw: float):
    ca, sa = math.cos(yaw), math.sin(yaw)
    return (cx + lx * ca - ly * sa, cy + lx * sa + ly * ca)


def _circle_pts(cx: float, cy: float, radius: float, segs: int):
    return [
        (cx + radius * math.cos(2.0 * math.pi * i / segs),
         cy + radius * math.sin(2.0 * math.pi * i / segs))
        for i in range(segs)
    ]


# ==============================================================================
# COMPACT INTERIOR FURNITURE PRIMITIVES (ZERO N-GONS, CLEAN OVERLAPS)
# ==============================================================================
def _add_round_table(bm, x: float, y: float, z_ground: float, diameter: float = 1.20,
                     h: float = 0.75, top_idx: int = 0, frame_idx: int = 0):
    """Build a triangulated-cap round pedestal table with zero n-gons."""
    r = 0.5 * diameter
    utils.add_prism_xy(bm, _circle_pts(x, y, max(0.24, r * 0.44), 8),
                       z_ground - 0.01, z_ground + 0.05, mat_idx=frame_idx)
    vida_assets.add_oriented_box(bm, x, y, 0.08, 0.08, z_ground + 0.03, z_ground + h - 0.03, mat_idx=frame_idx)
    utils.add_prism_xy(bm, _circle_pts(x, y, r, 10),
                       z_ground + h - 0.045, z_ground + h, mat_idx=top_idx)


def _add_table_lamp(bm, x: float, y: float, z_surface: float, metal_idx: int, lamp_idx: int):
    """Compact warm desk/table lamp resting cleanly on a tabletop."""
    vida_assets.add_oriented_box(bm, x, y, 0.14, 0.14, z_surface - 0.015, z_surface + 0.02, mat_idx=metal_idx)
    vida_assets.add_oriented_box(bm, x, y, 0.04, 0.04, z_surface + 0.01, z_surface + 0.21, mat_idx=metal_idx)
    vida_assets.add_oriented_box(bm, x, y, 0.20, 0.20, z_surface + 0.18, z_surface + 0.30, mat_idx=lamp_idx)


def _add_monitor_station(bm, x: float, y: float, z_surface: float, yaw: float,
                         metal_idx: int, screen_idx: int):
    """Computer workstation monitor with dark bezel and subtle warm-lit screen."""
    vida_assets.add_oriented_box(bm, x, y, 0.20, 0.16, z_surface - 0.015, z_surface + 0.02, yaw=yaw, mat_idx=metal_idx)
    vida_assets.add_oriented_box(bm, x, y, 0.05, 0.04, z_surface + 0.01, z_surface + 0.18, yaw=yaw, mat_idx=metal_idx)
    sx, sy = _rot(x, y, 0.0, 0.02, yaw)
    vida_assets.add_oriented_box(bm, sx, sy, 0.52, 0.035, z_surface + 0.14, z_surface + 0.45, yaw=yaw, mat_idx=metal_idx)
    fx, fy = _rot(x, y, 0.0, 0.038, yaw)
    vida_assets.add_oriented_box(bm, fx, fy, 0.46, 0.016, z_surface + 0.165, z_surface + 0.425, yaw=yaw, mat_idx=screen_idx)


def _add_reception_desk(bm, x: float, y: float, z_ground: float, w: float, d: float,
                        yaw: float, wood_idx: int, white_idx: int, accent_idx: int,
                        metal_idx: int, lamp_idx: int):
    """Welcoming reception counter with raised transaction top, monitor, and warm lamp."""
    z0 = z_ground - 0.012
    vida_assets.add_oriented_box(bm, x, y, w, d, z0, z_ground + 0.76, yaw=yaw, mat_idx=wood_idx)
    fx, fy = _rot(x, y, 0.0, -0.32 * d, yaw)
    vida_assets.add_oriented_box(bm, fx, fy, w + 0.06, 0.34 * d, z_ground + 0.72, z_ground + 1.04, yaw=yaw, mat_idx=white_idx)
    ax, ay = _rot(x, y, 0.0, -0.49 * d, yaw)
    vida_assets.add_oriented_box(bm, ax, ay, w * 0.72, 0.05, z_ground + 0.08, z_ground + 0.68, yaw=yaw, mat_idx=accent_idx)
    mx, my = _rot(x, y, -0.25 * w, 0.10 * d, yaw)
    _add_monitor_station(bm, mx, my, z_ground + 0.76, yaw=yaw + math.pi, metal_idx=metal_idx, screen_idx=lamp_idx)
    lx, ly = _rot(x, y, 0.32 * w, -0.32 * d, yaw)
    _add_table_lamp(bm, lx, ly, z_ground + 1.04, metal_idx=metal_idx, lamp_idx=lamp_idx)


def _add_lectern(bm, x: float, y: float, z_ground: float, yaw: float,
                 wood_idx: int, metal_idx: int, lamp_idx: int):
    """Auditorium stage lectern/pulpito facing local +Y."""
    vida_assets.add_oriented_box(bm, x, y, 0.56, 0.46, z_ground - 0.015, z_ground + 0.05, yaw=yaw, mat_idx=metal_idx)
    vida_assets.add_oriented_box(bm, x, y, 0.42, 0.32, z_ground + 0.03, z_ground + 1.08, yaw=yaw, mat_idx=wood_idx)
    vida_assets.add_oriented_box(bm, x, y, 0.60, 0.46, z_ground + 1.04, z_ground + 1.12, yaw=yaw, mat_idx=wood_idx)
    lx, ly = _rot(x, y, 0.0, 0.16, yaw)
    vida_assets.add_oriented_box(bm, lx, ly, 0.28, 0.05, z_ground + 1.10, z_ground + 1.15, yaw=yaw, mat_idx=lamp_idx)


def _add_stool(bm, x: float, y: float, z_ground: float, seat_idx: int, metal_idx: int, h: float = 0.52):
    """Lightweight studio stool (36 tris, >0.02 m wider than seated hip to avoid coplanar walls)."""
    vida_assets.add_oriented_box(bm, x, y, 0.30, 0.05, z_ground - 0.022, z_ground + h - 0.03, mat_idx=metal_idx)
    vida_assets.add_oriented_box(bm, x, y, 0.05, 0.30, z_ground - 0.026, z_ground + h - 0.03, mat_idx=metal_idx)
    vida_assets.add_oriented_box(bm, x, y, 0.38, 0.38, z_ground + h - 0.05, z_ground + h, mat_idx=seat_idx)


def _add_simple_bench(bm, x: float, y: float, z_ground: float, w: float, d: float, h: float,
                      yaw: float, seat_idx: int, metal_idx: int):
    """Lightweight cafeteria or waiting bench (36 tris)."""
    for sx in (-0.38 * w, 0.38 * w):
        lx, ly = _rot(x, y, sx, 0.0, yaw)
        vida_assets.add_oriented_box(bm, lx, ly, 0.07, d * 0.84, z_ground - 0.025, z_ground + h - 0.03,
                                     yaw=yaw, mat_idx=metal_idx)
    vida_assets.add_oriented_box(bm, x, y, w, d, z_ground + h - 0.055, z_ground + h, yaw=yaw, mat_idx=seat_idx)


def _add_easel(bm, x: float, y: float, z_ground: float, yaw: float, wood_idx: int, canvas_idx: int):
    """Compact artist easel with A-frame legs, tray, and canvas (72 tris, zero floating/z-fighting)."""
    for sx in (-0.22, 0.22):
        bx, by = _rot(x, y, sx, -0.12, yaw)
        tx, ty = _rot(x, y, 0.45 * sx, 0.02, yaw)
        vida_assets.add_oriented_slab_tilt(bm, (bx, by), (tx, ty), width=0.05,
                                           z0=z_ground - 0.01, z1=z_ground + 1.60, thick=0.045, mat_idx=wood_idx)
    rx, ry = _rot(x, y, 0.0, 0.36, yaw)
    tx, ty = _rot(x, y, 0.0, 0.02, yaw)
    vida_assets.add_oriented_slab_tilt(bm, (rx, ry), (tx, ty), width=0.05,
                                       z0=z_ground - 0.01, z1=z_ground + 1.58, thick=0.045, mat_idx=wood_idx)
    hx, hy = _rot(x, y, 0.0, 0.02, yaw)
    vida_assets.add_oriented_box(bm, hx, hy, 0.28, 0.08, z_ground + 1.50, z_ground + 1.62, yaw=yaw, mat_idx=wood_idx)
    px, py = _rot(x, y, 0.0, -0.115, yaw)
    vida_assets.add_oriented_box(bm, px, py, 0.62, 0.12, z_ground + 0.72, z_ground + 0.78, yaw=yaw, mat_idx=wood_idx)
    cx, cy = _rot(x, y, 0.0, -0.05, yaw)
    vida_assets.add_oriented_box(bm, cx, cy, 0.54, 0.055, z_ground + 0.75, z_ground + 1.38, yaw=yaw, mat_idx=canvas_idx)


def _add_seated_person_on_chair(bm_furn, bm_people, x: float, y: float, z_ground: float,
                                yaw: float, scale: float, seat_idx: int, frame_idx: int,
                                p_mats: dict, add_person: bool = True):
    """Place a chair and optionally a seated person offset cleanly to avoid coplanar leg/back faces."""
    vida_assets.add_chair(bm_furn, x, y, z_ground, yaw=yaw, scale=scale, seat_idx=seat_idx, frame_idx=frame_idx)
    if add_person:
        px, py = _rot(x, y, 0.0, 0.025 * scale, yaw)
        vida_assets.add_person(bm_people, px, py, z_ground, yaw=yaw, pose="sit", scale=scale, **p_mats)


def _add_ceiling_lamps(bm, x_centers, y_lines, z_ceiling: float, lamp_idx: int, w: float = 1.80, d: float = 0.26):
    """Attach warm linear ceiling luminaires under floor slabs."""
    hw, hd = 0.5 * w, 0.5 * d
    for xc in x_centers:
        for yc in y_lines:
            vida_assets.add_emissive_fixture(bm, xc - hw, xc + hw, yc - hd, yc + hd,
                                             z_ceiling, thick=0.05, mat_idx=lamp_idx)


# ==============================================================================
# BLOCO CULTURA INTERIORS
# ==============================================================================
def _build_cultura_interiors(bm_furn, bm_people, idx):
    """Populate Bloco Cultura across Ground (Z=0.15), Level 2 (Z=3.50), and Level 3 (Z=7.00)."""
    m_wood = idx["M_Furniture_Wood"]
    m_white = idx["M_Furniture_White"]
    m_fabric = idx["M_Furniture_Fabric"]
    m_chrome = idx["M_Chrome_Metal"]
    m_dark = idx["M_Dark_Metal"]
    m_terra = idx["M_Terracotta"]
    m_lamp = idx["M_Lamp_Interior_Warm"]
    m_orange = idx["M_Cloth_Orange"]
    book_idxs = [idx[n] for n in _BOOK_MATS]

    # ------------------------------------------------------------------
    # 1. TERREO (Z = 0.15, ceiling = 3.22)
    # ------------------------------------------------------------------
    zg = spec.Z_GROUND_TOP

    # Foyer glazed Bay 5/6 reception desk (X ~ -9.4, Y ~ 13.0, south of foyer stair)
    _add_reception_desk(bm_furn, -9.4, 13.0, zg, w=2.70, d=0.72, yaw=0.0,
                        wood_idx=m_wood, white_idx=m_white, accent_idx=m_terra,
                        metal_idx=m_dark, lamp_idx=m_lamp)
    vida_assets.add_person(bm_people, -9.4, 13.78, zg, yaw=math.pi, pose="stand", **_person_mats(idx, 1))
    vida_assets.add_person(bm_people, -10.1, 11.95, zg, yaw=0.20, pose="stand", **_person_mats(idx, 2))
    _add_simple_bench(bm_furn, -12.0, 14.8, zg, w=1.9, d=0.52, h=0.45,
                      yaw=-math.pi * 0.5, seat_idx=m_wood, metal_idx=m_dark)
    vida_assets.add_person(bm_people, -11.95, 14.4, zg, yaw=-math.pi * 0.5, pose="sit", **_person_mats(idx, 4))

    # Existing library shelves (tx = -31.5, -26.5, -22.0, -16.5): reading tables & readers
    lib_spots = [
        (-29.0, 15.3, True, 5),
        (-24.2, 18.3, True, 6),
        (-18.8, 15.3, False, 7),
    ]
    for lx, ly, is_round, pseed in lib_spots:
        if is_round:
            _add_round_table(bm_furn, lx, ly, zg, diameter=1.20, h=0.75, top_idx=m_wood, frame_idx=m_chrome)
            _add_table_lamp(bm_furn, lx, ly, zg + 0.75, metal_idx=m_dark, lamp_idx=m_lamp)
            _add_seated_person_on_chair(bm_furn, bm_people, lx - 0.65, ly, zg, -math.pi * 0.5, 1.0,
                                        m_fabric, m_chrome, _person_mats(idx, pseed), add_person=(pseed != 6))
            vida_assets.add_chair(bm_furn, lx + 0.65, ly, zg, yaw=math.pi * 0.5, seat_idx=m_fabric, frame_idx=m_chrome)
        else:
            vida_assets.add_table(bm_furn, lx, ly, zg, w=1.80, d=0.82, h=0.75,
                                  top_idx=m_wood, frame_idx=m_chrome, round_top=False)
            _add_table_lamp(bm_furn, lx + 0.45, ly, zg + 0.75, metal_idx=m_dark, lamp_idx=m_lamp)
            _add_seated_person_on_chair(bm_furn, bm_people, lx - 0.45, ly - 0.55, zg, 0.0, 1.0,
                                        m_fabric, m_chrome, _person_mats(idx, pseed), add_person=True)
            vida_assets.add_chair(bm_furn, lx + 0.45, ly + 0.55, zg, yaw=math.pi, seat_idx=m_fabric, frame_idx=m_chrome)

    vida_assets.add_person(bm_people, -31.5, 21.0, zg, yaw=math.pi, pose="stand", **_person_mats(idx, 9))

    # Bays 6-8 glazed library/reading zones (X in [-4.8, 4.8], avoiding Y=17.0 wall, X=-5.6/5.5, and doors X=-3.8..-1.8)
    for bx in (-3.2, 3.4):
        vida_assets.add_bookshelf(bm_furn, bx, 16.52, zg, yaw=math.pi, w=2.0, d=0.38, h=1.80,
                                  wood_idx=m_wood, frame_idx=m_dark, book_idxs=book_idxs)
        vida_assets.add_bookshelf(bm_furn, bx, 17.48, zg, yaw=0.0, w=2.0, d=0.38, h=1.80,
                                  wood_idx=m_wood, frame_idx=m_dark, book_idxs=book_idxs)

    east_lib_tables = [
        (-3.2, 13.8, True, 11),
        (3.4, 13.8, False, 13),
        (-3.2, 20.1, True, 0),
        (3.4, 20.1, False, 15),
    ]
    for tx, ty, is_round, pseed in east_lib_tables:
        if is_round:
            _add_round_table(bm_furn, tx, ty, zg, diameter=1.24, h=0.75, top_idx=m_wood, frame_idx=m_chrome)
            _add_table_lamp(bm_furn, tx, ty, zg + 0.75, metal_idx=m_dark, lamp_idx=m_lamp)
            _add_seated_person_on_chair(bm_furn, bm_people, tx - 0.68, ty, zg, -math.pi * 0.5, 1.0,
                                        m_fabric, m_chrome, _person_mats(idx, pseed), add_person=bool(pseed))
            vida_assets.add_chair(bm_furn, tx + 0.68, ty, zg, yaw=math.pi * 0.5, seat_idx=m_fabric, frame_idx=m_chrome)
        else:
            vida_assets.add_table(bm_furn, tx, ty, zg, w=1.80, d=0.84, h=0.75,
                                  top_idx=m_wood, frame_idx=m_chrome, round_top=False)
            _add_table_lamp(bm_furn, tx, ty, zg + 0.75, metal_idx=m_dark, lamp_idx=m_lamp)
            _add_seated_person_on_chair(bm_furn, bm_people, tx - 0.45, ty - 0.55, zg, 0.0, 1.0,
                                        m_fabric, m_chrome, _person_mats(idx, pseed), add_person=True)
            vida_assets.add_chair(bm_furn, tx + 0.45, ty + 0.55, zg, yaw=math.pi, seat_idx=m_fabric, frame_idx=m_chrome)

    # ------------------------------------------------------------------
    # 2. NIVEL 2 (Z = 3.50, ceiling = 6.72)
    # ------------------------------------------------------------------
    z2 = spec.Z_LVL2

    # Cine-Teatro Stage (X in [-45.6, -39.2], Z_top = 4.30)
    z_stage = 4.30
    _add_lectern(bm_furn, -40.7, 15.2, z_stage, yaw=-math.pi * 0.5,
                 wood_idx=m_wood, metal_idx=m_dark, lamp_idx=m_lamp)
    vida_assets.add_person(bm_people, -41.4, 15.2, z_stage, yaw=-math.pi * 0.5, pose="stand", **_person_mats(idx, 18))
    vida_assets.add_emissive_fixture(bm_furn, -39.65, -39.35, 12.2, 15.8, z_stage + 0.03, thick=0.04, mat_idx=m_lamp)
    vida_assets.add_emissive_fixture(bm_furn, -39.65, -39.35, 18.2, 21.8, z_stage + 0.03, thick=0.04, mat_idx=m_lamp)

    # Cine-Teatro Tiered Seating (8 tiers ti=0..7, Z = 3.50 + 0.32*(ti+1); avoid Y=17.0 columns)
    seat_slots = [
        (0, 13.2, True), (0, 19.0, True),
        (1, 14.6, True), (1, 20.6, True),
        (2, 13.0, True), (2, 19.2, True),
        (3, 14.4, True), (3, 20.8, False),
        (4, 13.4, True), (4, 19.4, True),
        (5, 14.8, True), (5, 20.6, True),
        (6, 13.4, False), (6, 19.4, True),
    ]
    for idx_s, (ti, sy, has_person) in enumerate(seat_slots):
        tx = -36.5 + ti * 1.45 + 0.72
        tz = z2 + 0.32 * (ti + 1)
        _add_seated_person_on_chair(bm_furn, bm_people, tx, sy, tz, math.pi * 0.5, 1.0,
                                    m_terra, m_dark, _person_mats(idx, 20 + idx_s), add_person=has_person)

    # East Glazed Atelier / Workshop (X in [-5.0, 8.2], avoiding foyer stair hole X < -5.6)
    atelier_tables = [
        (-2.8, 13.6, 2.10, 0.90),
        (0.8, 13.6, 1.90, 0.90),
        (-2.6, 20.2, 2.00, 0.90),
    ]
    for ai, (tx, ty, tw, td) in enumerate(atelier_tables):
        vida_assets.add_table(bm_furn, tx, ty, z2, w=tw, d=td, h=0.76,
                              top_idx=m_wood, frame_idx=m_dark, round_top=False)
        _add_table_lamp(bm_furn, tx + 0.55, ty, z2 + 0.76, metal_idx=m_dark, lamp_idx=m_lamp)
        _add_stool(bm_furn, tx - 0.50, ty - 0.62, z2, seat_idx=m_orange, metal_idx=m_dark, h=0.45)
        _add_stool(bm_furn, tx + 0.45, ty + 0.62, z2, seat_idx=m_fabric, metal_idx=m_dark, h=0.45)
        if ai in (0, 2):
            vida_assets.add_person(bm_people, tx - 0.50, ty - 0.62, z2, yaw=0.0, pose="sit",
                                   **_person_mats(idx, 40 + ai))

    easels = [
        (3.3, 12.6, 0.35, True),
        (0.2, 19.8, 2.80, True),
        (7.1, 20.2, -1.60, False),
    ]
    for ei, (ex, ey, eyaw, has_artist) in enumerate(easels):
        _add_easel(bm_furn, ex, ey, z2, yaw=eyaw, wood_idx=m_wood, canvas_idx=m_white)
        if has_artist:
            px, py = _rot(ex, ey, 0.0, -0.62, eyaw)
            vida_assets.add_person(bm_people, px, py, z2, yaw=eyaw, pose="stand", **_person_mats(idx, 45 + ei))

    # East Passarela arrival visitor (Bay 8 South vestibule X in [5.8, 8.2])
    vida_assets.add_person(bm_people, 6.8, 13.2, z2, yaw=-0.4, pose="walk", **_person_mats(idx, 49))

    # ------------------------------------------------------------------
    # 3. NIVEL 3 (Z = 7.00, ceiling = 10.22) - Digital Lab & Multiuso (Bays 5-8, corridor 16..18 free)
    # ------------------------------------------------------------------
    z3 = spec.Z_LVL3
    lab_benches = [
        (-16.2, 12.6, 2.2, 0.75, 0.0, True),
        (-9.2, 12.6, 2.2, 0.75, 0.0, True),
        (-16.2, 20.2, 2.2, 0.75, math.pi, True),
        (-9.2, 20.2, 2.2, 0.75, math.pi, False),
    ]
    for li, (bx, by, bw, bd, byaw, add_p) in enumerate(lab_benches):
        vida_assets.add_table(bm_furn, bx, by, z3, w=bw, d=bd, h=0.75,
                              top_idx=m_white, frame_idx=m_dark, round_top=False)
        for mx_off in (-0.55, 0.55):
            mx, my = _rot(bx, by, mx_off, 0.12, byaw)
            _add_monitor_station(bm_furn, mx, my, z3 + 0.75, yaw=byaw, metal_idx=m_dark, screen_idx=m_lamp)
            cx, cy = _rot(bx, by, mx_off, -0.52, byaw)
            _add_seated_person_on_chair(bm_furn, bm_people, cx, cy, z3, byaw, 1.0,
                                        m_fabric, m_chrome, _person_mats(idx, 50 + li), add_person=(add_p and mx_off < 0))

    # Multiuso seminar tables (Bay 7-8)
    vida_assets.add_table(bm_furn, -2.0, 13.5, z3, w=2.20, d=0.92, h=0.75,
                          top_idx=m_wood, frame_idx=m_chrome, round_top=False)
    _add_table_lamp(bm_furn, -2.0, 13.5, z3 + 0.75, metal_idx=m_dark, lamp_idx=m_lamp)
    _add_seated_person_on_chair(bm_furn, bm_people, -2.5, 12.85, z3, 0.0, 1.0,
                                m_fabric, m_chrome, _person_mats(idx, 56), add_person=True)
    vida_assets.add_chair(bm_furn, -1.5, 14.15, z3, yaw=math.pi, seat_idx=m_fabric, frame_idx=m_chrome)
    vida_assets.add_person(bm_people, -14.0, 13.8, z3, yaw=math.pi * 0.5, pose="stand", **_person_mats(idx, 57))
    _add_round_table(bm_furn, -2.0, 20.4, z3, diameter=1.22, h=0.75, top_idx=m_wood, frame_idx=m_chrome)

    # ------------------------------------------------------------------
    # 4. WARM CEILING LUMINAIRES FOR NIGHT MODE (Z = 3.22, 6.72, 10.22)
    # ------------------------------------------------------------------
    _add_ceiling_lamps(bm_furn, (-30.8, -23.6, -16.4, -9.2, -2.0, 3.6), (12.4, 21.6),
                       spec.Z_LVL2 - spec.SLAB_THICK, m_lamp)
    _add_ceiling_lamps(bm_furn, (-16.4, -9.2, -2.0, 4.2), (12.4, 21.6),
                       spec.Z_LVL3 - spec.SLAB_THICK, m_lamp)
    _add_ceiling_lamps(bm_furn, (-42.0, -31.0, -16.4, -9.2, -2.0, 3.6), (12.6, 21.4),
                       spec.Z_ROOF - spec.SLAB_THICK, m_lamp)


# ==============================================================================
# BLOCO CEMEI INTERIORS
# ==============================================================================
def _build_cemei_interiors(bm_furn, bm_people, idx):
    """Populate Bloco CEMEI across Ground (Z=0.15), Level 2 (Z=3.50), and Level 3 (Z=7.00)."""
    m_wood = idx["M_Furniture_Wood"]
    m_white = idx["M_Furniture_White"]
    m_fabric = idx["M_Furniture_Fabric"]
    m_chrome = idx["M_Chrome_Metal"]
    m_dark = idx["M_Dark_Metal"]
    m_yellow = idx["M_Play_Yellow"]
    m_blue = idx["M_Play_Blue"]
    m_lamp = idx["M_Lamp_Interior_Warm"]
    play_mats = [idx[n] for n in _PLAY_MATS]
    book_idxs = [idx[n] for n in _BOOK_MATS]

    # ------------------------------------------------------------------
    # 1. TERREO (Z = 0.15, ceiling = 3.22)
    # ------------------------------------------------------------------
    zg = spec.Z_GROUND_TOP

    # Portaria / Reception in South Portal Bays 5-6 (X in [-19.0, -6.2], Y in [-22.6, -18.2])
    _add_reception_desk(bm_furn, -12.8, -19.1, zg, w=3.20, d=0.76, yaw=0.0,
                        wood_idx=m_wood, white_idx=m_white, accent_idx=m_yellow,
                        metal_idx=m_dark, lamp_idx=m_lamp)
    vida_assets.add_person(bm_people, -12.8, -18.35, zg, yaw=math.pi, pose="stand", **_person_mats(idx, 60))
    vida_assets.add_person(bm_people, -13.3, -20.3, zg, yaw=0.0, pose="stand", **_person_mats(idx, 61))
    vida_assets.add_person(bm_people, -12.35, -20.4, zg, yaw=0.0, pose="stand", scale=0.68, **_person_mats(idx, 62))

    # Colorful waiting benches clearly visible through Bays 5-6 portal glazing
    _add_simple_bench(bm_furn, -18.1, -20.5, zg, w=1.9, d=0.52, h=0.45,
                      yaw=-math.pi * 0.5, seat_idx=m_yellow, metal_idx=m_chrome)
    _add_simple_bench(bm_furn, -7.5, -20.5, zg, w=1.9, d=0.52, h=0.45,
                      yaw=math.pi * 0.5, seat_idx=m_blue, metal_idx=m_chrome)
    vida_assets.add_bookshelf(bm_furn, -12.8, -14.2, zg, yaw=math.pi, w=2.2, d=0.38, h=1.20,
                              wood_idx=m_wood, frame_idx=m_blue, book_idxs=book_idxs)

    # Infant Classrooms in Bays 1-4 (aligned with glazed window halves)
    bay_rooms_g = [
        (-44.6, -21.2, True, True),
        (-38.6, -21.2, True, False),
        (-30.2, -21.2, False, True),
        (-24.2, -21.2, True, False),
        (-44.6, -12.8, False, False),
        (-30.2, -12.8, False, False),
    ]
    for ri, (rx, ry, has_child, has_teacher) in enumerate(bay_rooms_g):
        c_mat = play_mats[ri % len(play_mats)]
        c_mat2 = play_mats[(ri + 1) % len(play_mats)]
        vida_assets.add_table(bm_furn, rx, ry, zg, w=1.30, d=0.84, h=0.52,
                              top_idx=m_white, frame_idx=c_mat, round_top=False)
        _add_seated_person_on_chair(bm_furn, bm_people, rx - 0.36, ry - 0.52, zg, 0.0, 0.68,
                                    c_mat, m_chrome, _person_mats(idx, 65 + ri), add_person=has_child)
        vida_assets.add_chair(bm_furn, rx + 0.36, ry + 0.52, zg, yaw=math.pi, scale=0.68, seat_idx=c_mat2, frame_idx=m_chrome)
        if has_teacher:
            ty = ry + 1.55 if ry < -17.0 else ry - 1.55
            vida_assets.add_person(bm_people, rx + 0.95, ty, zg, yaw=math.pi if ry < -17.0 else 0.0,
                                   pose="stand", **_person_mats(idx, 75 + ri))
        if ri == 0:
            vida_assets.add_bookshelf(bm_furn, rx, -18.15, zg, yaw=math.pi, w=1.70, d=0.36, h=1.05,
                                      wood_idx=m_wood, frame_idx=c_mat2, book_idxs=book_idxs)

    # Refeitorio in Terreo East (Bays 7-8: X in [-5.0, 8.0], clear of X=1.6 wall)
    ref_tables = [
        (-2.0, -21.3, True),
        (4.8, -21.3, True),
        (4.8, -12.9, False),
    ]
    for ti, (tx, ty, add_kids) in enumerate(ref_tables):
        vida_assets.add_table(bm_furn, tx, ty, zg, w=2.35, d=0.82, h=0.62,
                              top_idx=m_white, frame_idx=m_chrome, round_top=False)
        _add_simple_bench(bm_furn, tx, ty - 0.60, zg, w=2.10, d=0.34, h=0.31,
                          yaw=0.0, seat_idx=m_yellow if ti % 2 == 0 else m_blue, metal_idx=m_chrome)
        _add_simple_bench(bm_furn, tx, ty + 0.60, zg, w=2.10, d=0.34, h=0.31,
                          yaw=math.pi, seat_idx=m_blue if ti % 2 == 0 else m_yellow, metal_idx=m_chrome)
        if add_kids:
            vida_assets.add_person(bm_people, tx - 0.55, ty - 0.60, zg, yaw=0.0, pose="sit",
                                   scale=0.68, **_person_mats(idx, 80 + ti))
            if ti == 0:
                vida_assets.add_person(bm_people, tx + 0.55, ty + 0.60, zg, yaw=math.pi, pose="sit",
                                       scale=0.68, **_person_mats(idx, 85 + ti))
    vida_assets.add_person(bm_people, -2.0, -14.4, zg, yaw=math.pi, pose="stand", **_person_mats(idx, 90))

    # ------------------------------------------------------------------
    # 2. NIVEL 2 (Z = 3.50, ceiling = 6.72) - Pre-escola + Portal Atrium
    # ------------------------------------------------------------------
    z2 = spec.Z_LVL2

    for pi, px in enumerate((-16.2, -9.4)):
        vida_assets.add_table(bm_furn, px, -20.6, z2, w=1.40, d=1.00, h=0.68,
                              top_idx=m_white, frame_idx=play_mats[pi], round_top=False)
        _add_table_lamp(bm_furn, px, -20.6, z2 + 0.68, metal_idx=m_dark, lamp_idx=m_lamp)
        _add_seated_person_on_chair(bm_furn, bm_people, px - 0.40, -21.25, z2, 0.0, 0.78,
                                    play_mats[pi], m_chrome, _person_mats(idx, 92 + pi), add_person=True)
        vida_assets.add_chair(bm_furn, px + 0.40, -19.95, z2, yaw=math.pi, scale=0.78,
                              seat_idx=play_mats[(pi + 1) % 3], frame_idx=m_chrome)
    vida_assets.add_person(bm_people, -12.8, -19.4, z2, yaw=math.pi, pose="stand", **_person_mats(idx, 95))

    l2_rooms = [
        (-44.6, -21.2, True),
        (-38.6, -21.2, False),
        (-30.2, -21.2, False),
        (-24.2, -21.2, False),
        (-1.8, -21.2, True),
        (4.8, -21.2, False),
        (-38.6, -12.8, False),
    ]
    for ri, (rx, ry, add_p) in enumerate(l2_rooms):
        c_mat = play_mats[ri % len(play_mats)]
        vida_assets.add_table(bm_furn, rx, ry, z2, w=1.28, d=0.82, h=0.52,
                              top_idx=m_white, frame_idx=c_mat, round_top=False)
        _add_seated_person_on_chair(bm_furn, bm_people, rx - 0.35, ry - 0.50, z2, 0.0, 0.68,
                                    c_mat, m_chrome, _person_mats(idx, 98 + ri), add_person=add_p)
        vida_assets.add_chair(bm_furn, rx + 0.35, ry + 0.50, z2, yaw=math.pi, scale=0.68,
                              seat_idx=play_mats[(ri + 1) % 3], frame_idx=m_chrome)
        if ri == 0:
            vida_assets.add_bookshelf(bm_furn, rx, -18.15, z2, yaw=math.pi, w=1.70, d=0.36, h=1.05,
                                      wood_idx=m_wood, frame_idx=c_mat, book_idxs=book_idxs)

    # ------------------------------------------------------------------
    # 3. NIVEL 3 (Z = 7.00, ceiling = 10.22) - Uso Multiplo / UAB / Contraturno
    # ------------------------------------------------------------------
    z3 = spec.Z_LVL3
    l3_desks = [
        (-44.6, -21.2, False, False),
        (-30.2, -21.2, False, False),
        (-16.2, -21.0, True, True),
        (-9.4, -21.0, False, True),
        (-1.8, -21.2, False, True),
        (4.8, -21.2, True, False),
        (-12.8, -13.0, False, True),
    ]
    for ri, (rx, ry, add_p, has_mon) in enumerate(l3_desks):
        vida_assets.add_table(bm_furn, rx, ry, z3, w=1.75, d=0.80, h=0.75,
                              top_idx=m_wood, frame_idx=m_dark, round_top=False)
        if has_mon:
            _add_monitor_station(bm_furn, rx - 0.35, ry + 0.12, z3 + 0.75, yaw=0.0, metal_idx=m_dark, screen_idx=m_lamp)
        else:
            _add_table_lamp(bm_furn, rx + 0.45, ry, z3 + 0.75, metal_idx=m_dark, lamp_idx=m_lamp)
        _add_seated_person_on_chair(bm_furn, bm_people, rx - 0.35, ry - 0.52, z3, 0.0, 1.0,
                                    m_fabric, m_chrome, _person_mats(idx, 110 + ri), add_person=add_p)

    vida_assets.add_bookshelf(bm_furn, -16.2, -14.2, z3, yaw=math.pi, w=2.0, d=0.38, h=1.80,
                              wood_idx=m_wood, frame_idx=m_dark, book_idxs=book_idxs)

    # ------------------------------------------------------------------
    # 4. WARM CEILING LUMINAIRES FOR NIGHT MODE (Z = 3.22, 6.72, 10.22)
    # ------------------------------------------------------------------
    cemei_x_all = (-44.6, -38.6, -30.2, -24.2, -16.2, -9.4, -1.8, 4.8)
    for z_ceil in (spec.Z_LVL2 - spec.SLAB_THICK, spec.Z_LVL3 - spec.SLAB_THICK, spec.Z_ROOF - spec.SLAB_THICK):
        _add_ceiling_lamps(bm_furn, cemei_x_all, (-21.2, -12.8), z_ceil, m_lamp)
        _add_ceiling_lamps(bm_furn, (-16.2, -9.4), (-18.6,), z_ceil, m_lamp)


# ==============================================================================
# MODULE ENTRYPOINT
# ==============================================================================
def build(collection, root_parent, mats: dict) -> list:
    """Build interior furnishings, people, and warm night lighting for Cultura and CEMEI."""
    mat_list, idx = vida_assets.ensure_life_materials(mats)

    zone_empty = utils.create_empty(
        "Zona_Vida_Interiores",
        collection,
        parent=root_parent,
        location=(0.0, 0.0, 0.0),
        props={
            "ceu_zone": "vida_interiores",
            "ceu_label": "Vida e Mobiliario dos Interiores",
        },
    )

    bm_cultura = bmesh.new()
    bm_cemei = bmesh.new()
    bm_people = bmesh.new()

    _build_cultura_interiors(bm_cultura, bm_people, idx)
    _build_cemei_interiors(bm_cemei, bm_people, idx)

    created = [zone_empty]
    for bm, name in (
        (bm_cultura, "SM_Vida_Cultura_Int"),
        (bm_cemei, "SM_Vida_CEMEI_Int"),
        (bm_people, "SM_Vida_Interiores_Pessoas"),
    ):
        ob = utils.finalize_bmesh(bm, name, collection, mat_list, parent=zone_empty, uv_scale=4.0)
        if ob is not None:
            created.append(ob)

    return created
