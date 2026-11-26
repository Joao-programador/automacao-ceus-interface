"""Entorno, Paisagismo, Torres d'Agua e Quadra Externa builder for CEU Modelo-Padrao."""

import math
import bmesh
import spec
import utils


# ---------------------------------------------------------------------------
# Private geometry helpers
# ---------------------------------------------------------------------------

def _add_planter(bm, x0, x1, y0, y1, concrete_idx, grass_idx,
                 curb_w=0.28, curb_z0=-0.02, curb_z1=0.18, grass_z1=0.12):
    """Build a curbed raised lawn planter with zero coplanar corner overlap."""
    # South & North curb bars (full X span)
    utils.add_box(bm, x0, x1, y0, y0 + curb_w, curb_z0, curb_z1,
                  mat_idx=concrete_idx, uv_scale=3.0)
    utils.add_box(bm, x0, x1, y1 - curb_w, y1, curb_z0, curb_z1,
                  mat_idx=concrete_idx, uv_scale=3.0)
    # West & East curb bars (trimmed inside S/N bars)
    utils.add_box(bm, x0, x0 + curb_w, y0 + curb_w, y1 - curb_w, curb_z0, curb_z1,
                  mat_idx=concrete_idx, uv_scale=3.0)
    utils.add_box(bm, x1 - curb_w, x1, y0 + curb_w, y1 - curb_w, curb_z0, curb_z1,
                  mat_idx=concrete_idx, uv_scale=3.0)
    # Grass fill inside curb (lower than curb top -> zero z-fighting)
    utils.add_box(bm, x0 + curb_w, x1 - curb_w, y0 + curb_w, y1 - curb_w,
                  curb_z0, grass_z1, mat_idx=grass_idx, uv_scale=4.0)


def _add_tree_pit(bm, cx, cy, size, concrete_idx, soil_idx,
                  curb_w=0.18, curb_z0=-0.02, curb_z1=0.08, soil_z1=0.04):
    """Build a square curbed soil mulch pit for plaza specimen trees."""
    hs = size * 0.5
    _add_planter(
        bm, cx - hs, cx + hs, cy - hs, cy + hs,
        concrete_idx=concrete_idx, grass_idx=soil_idx,
        curb_w=curb_w, curb_z0=curb_z0, curb_z1=curb_z1, grass_z1=soil_z1,
    )


def _add_bench(bm, cx, cy, orientation, concrete_idx, wood_idx, length=2.2, depth=0.60):
    """Build an architectural concrete + warm timber slat bench embedded at Z=-0.02."""
    if orientation == "X":
        leg_offset = length * 0.34
        for sx in (-leg_offset, leg_offset):
            utils.add_box(bm, cx + sx - 0.11, cx + sx + 0.11,
                          cy - depth * 0.46, cy + depth * 0.46,
                          -0.02, 0.36, mat_idx=concrete_idx, uv_scale=2.0)
        for sy in (-0.19, 0.0, 0.19):
            utils.add_box(bm, cx - length * 0.5, cx + length * 0.5,
                          cy + sy - 0.075, cy + sy + 0.075,
                          0.34, 0.43, mat_idx=wood_idx, uv_scale=2.0)
    else:
        leg_offset = length * 0.34
        for sy in (-leg_offset, leg_offset):
            utils.add_box(bm, cx - depth * 0.46, cx + depth * 0.46,
                          cy + sy - 0.11, cy + sy + 0.11,
                          -0.02, 0.36, mat_idx=concrete_idx, uv_scale=2.0)
        for sx in (-0.19, 0.0, 0.19):
            utils.add_box(bm, cx + sx - 0.075, cx + sx + 0.075,
                          cy - length * 0.5, cy + length * 0.5,
                          0.34, 0.43, mat_idx=wood_idx, uv_scale=2.0)


def _add_light_pole(bm, cx, cy, arm_dir, metal_idx, lamp_idx, height=4.20):
    """Build a pedestrian plaza light pole with cantilevered lantern head."""
    # Base collar embedded in plaza
    utils.add_cylinder(bm, cx, cy, -0.02, 0.18, radius=0.14, segs=12,
                       mat_idx=metal_idx, uv_scale=2.0)
    # Main cylindrical shaft
    utils.add_cylinder(bm, cx, cy, 0.14, height, radius=0.065, segs=12,
                       mat_idx=metal_idx, uv_scale=2.0)
    # Arm direction unit vector
    dx, dy = arm_dir
    arm_len = 0.62
    lx = cx + dx * arm_len
    ly = cy + dy * arm_len
    if abs(dx) >= abs(dy):
        x0, x1 = min(cx, lx), max(cx, lx)
        utils.add_box(bm, x0, x1, cy - 0.04, cy + 0.04,
                      height - 0.12, height - 0.02, mat_idx=metal_idx, uv_scale=2.0)
        # Lantern housing & emissive lens
        hx0, hx1 = (lx - 0.16, lx + 0.28) if dx > 0 else (lx - 0.28, lx + 0.16)
        utils.add_box(bm, hx0, hx1, ly - 0.13, ly + 0.13,
                      height - 0.16, height - 0.04, mat_idx=metal_idx, uv_scale=2.0)
        utils.add_box(bm, hx0 + 0.04, hx1 - 0.04, ly - 0.09, ly + 0.09,
                      height - 0.19, height - 0.14, mat_idx=lamp_idx, uv_scale=1.0)
    else:
        y0, y1 = min(cy, ly), max(cy, ly)
        utils.add_box(bm, cx - 0.04, cx + 0.04, y0, y1,
                      height - 0.12, height - 0.02, mat_idx=metal_idx, uv_scale=2.0)
        hy0, hy1 = (ly - 0.16, ly + 0.28) if dy > 0 else (ly - 0.28, ly + 0.16)
        utils.add_box(bm, lx - 0.13, lx + 0.13, hy0, hy1,
                      height - 0.16, height - 0.04, mat_idx=metal_idx, uv_scale=2.0)
        utils.add_box(bm, lx - 0.09, lx + 0.09, hy0 + 0.04, hy1 - 0.04,
                      height - 0.19, height - 0.14, mat_idx=lamp_idx, uv_scale=1.0)


def _add_angled_beam(bm, p0, p1, half_w, z0, z1, mat_idx, uv_scale=3.0, trim_start=0.0, trim_end=0.0):
    """Build an angled horizontal rectangular prism between 2D points p0 and p1."""
    x0, y0 = p0
    x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0
    dist = math.hypot(dx, dy)
    if dist < 1e-5 or dist <= trim_start + trim_end + 1e-4:
        return
    ux, uy = dx / dist, dy / dist
    ax0, ay0 = x0 + ux * trim_start, y0 + uy * trim_start
    ax1, ay1 = x1 - ux * trim_end, y1 - uy * trim_end
    nx, ny = -uy * half_w, ux * half_w
    bot_pts = [
        (ax0 - nx, ay0 - ny, z0),
        (ax1 - nx, ay1 - ny, z0),
        (ax1 + nx, ay1 + ny, z0),
        (ax0 + nx, ay0 + ny, z0),
    ]
    top_pts = [
        (ax0 - nx, ay0 - ny, z1),
        (ax1 - nx, ay1 - ny, z1),
        (ax1 + nx, ay1 + ny, z1),
        (ax0 + nx, ay0 + ny, z1),
    ]
    utils.add_quad_prism(bm, bot_pts, top_pts, mat_idx=mat_idx, uv_scale=uv_scale)


def _add_water_tower(bm, cx, cy, height, radius, idx):
    """Build one cylindrical concrete water tower with proud collar bands & roof cap."""
    conc_i = idx["M_Concrete"]
    dark_i = idx["M_Concrete_Dark"]
    dmet_i = idx["M_Dark_Metal"]
    lmet_i = idx["M_Light_Metal"]
    segs = 32

    # Stepped circular plinth pad at ground
    utils.add_cylinder(bm, cx, cy, -0.03, 0.12, radius=radius + 0.42, segs=segs,
                       mat_idx=dark_i, uv_scale=3.0)
    utils.add_cylinder(bm, cx, cy, 0.10, 0.28, radius=radius + 0.22, segs=segs,
                       mat_idx=dark_i, uv_scale=3.0)

    # Single continuous concrete shaft (no internal coplanar caps)
    utils.add_cylinder(bm, cx, cy, 0.26, height, radius=radius, segs=segs,
                       mat_idx=conc_i, uv_scale=4.0)

    # Proud dark architectural collar bands (r + 0.035 = 1.485 m)
    band_heights = [4.5, 9.0, 13.4, 17.5]
    if height > 19.5:
        band_heights.append(19.8)
    for bz in band_heights:
        utils.add_cylinder(bm, cx, cy, bz - 0.12, bz + 0.12, radius=radius + 0.035, segs=segs,
                           mat_idx=dark_i, uv_scale=3.0)

    # Metal collar band at bridge elevation (Z = 14.14 .. 14.50, r = 1.50 m)
    utils.add_cylinder(bm, cx, cy, 14.14, 14.50, radius=radius + 0.05, segs=segs,
                       mat_idx=dmet_i, uv_scale=3.0)

    # Roof coping rim (below roof cap) + proud metal maintenance cap & hatch
    utils.add_cylinder(bm, cx, cy, height - 0.12, height + 0.04, radius=radius + 0.06, segs=segs,
                       mat_idx=dmet_i, uv_scale=3.0)
    utils.add_cylinder(bm, cx, cy, height + 0.02, height + 0.12, radius=radius - 0.02, segs=segs,
                       mat_idx=lmet_i, uv_scale=3.0)
    # Maintenance roof hatch
    utils.add_box(bm, cx - 0.42, cx + 0.42, cy - 0.42, cy + 0.42,
                  height + 0.10, height + 0.36, mat_idx=lmet_i, uv_scale=2.0)
    # Perimeter roof safety railing posts + trimmed rail segments (zero corner overlap)
    rail_r = radius - 0.14
    num_posts = 12
    for k in range(num_posts):
        ang0 = 2.0 * math.pi * k / num_posts
        ang1 = 2.0 * math.pi * ((k + 1) % num_posts) / num_posts
        px0, py0 = cx + rail_r * math.cos(ang0), cy + rail_r * math.sin(ang0)
        px1, py1 = cx + rail_r * math.cos(ang1), cy + rail_r * math.sin(ang1)
        utils.add_cylinder(bm, px0, py0, height + 0.10, height + 1.06, radius=0.035, segs=8,
                           mat_idx=dmet_i, uv_scale=1.5)
        _add_angled_beam(bm, (px0, py0), (px1, py1), half_w=0.018,
                         z0=height + 0.99, z1=height + 1.04, mat_idx=dmet_i, uv_scale=1.5,
                         trim_start=0.020, trim_end=0.020)
        _add_angled_beam(bm, (px0, py0), (px1, py1), half_w=0.016,
                         z0=height + 0.52, z1=height + 0.57, mat_idx=dmet_i, uv_scale=1.5,
                         trim_start=0.020, trim_end=0.020)


def _add_futsal_goal(bm, goal_x, cy, open_dir, lmet_idx):
    """Build a futsal goal frame with >=0.015 m member offsets (zero coplanar overlaps)."""
    half_w = 1.50
    top_z = 2.04
    base_z = 0.04  # Embedded 2 cm into court playing slab (0.06)
    back_x = goal_x - open_dir * 0.85

    # Front posts (0.09 x 0.09 m)
    utils.add_box(bm, goal_x - 0.045, goal_x + 0.045, cy - half_w - 0.045, cy - half_w + 0.045,
                  base_z, top_z, mat_idx=lmet_idx, uv_scale=1.5)
    utils.add_box(bm, goal_x - 0.045, goal_x + 0.045, cy + half_w - 0.045, cy + half_w + 0.045,
                  base_z, top_z, mat_idx=lmet_idx, uv_scale=1.5)
    # Front crossbar (0.06 x 0.06 m, inset >= 0.015 m inside front posts)
    utils.add_box(bm, goal_x - 0.030, goal_x + 0.030, cy - half_w - 0.020, cy + half_w + 0.020,
                  top_z - 0.075, top_z - 0.015, mat_idx=lmet_idx, uv_scale=1.5)

    # Rear vertical posts (0.08 x 0.08 m)
    for sy in (-half_w, half_w):
        utils.add_box(bm, back_x - 0.040, back_x + 0.040, cy + sy - 0.040, cy + sy + 0.040,
                      base_z, top_z - 0.010, mat_idx=lmet_idx, uv_scale=1.5)

    # Rear ground bar (0.05 x 0.05 m, thinner than rear posts by 0.015 m/side)
    utils.add_box(bm, back_x - 0.025, back_x + 0.025, cy - half_w - 0.015, cy + half_w + 0.015,
                  base_z + 0.015, base_z + 0.065, mat_idx=lmet_idx, uv_scale=1.5)

    # Side ground & top support bars (trimmed cleanly between rear & front post centers)
    bx0 = min(goal_x, back_x) + 0.025
    bx1 = max(goal_x, back_x) - 0.025
    for sy in (-half_w, half_w):
        utils.add_box(bm, bx0, bx1, cy + sy - 0.025, cy + sy + 0.025,
                      base_z + 0.015, base_z + 0.065, mat_idx=lmet_idx, uv_scale=1.5)
        utils.add_box(bm, bx0, bx1, cy + sy - 0.025, cy + sy + 0.025,
                      top_z - 0.075, top_z - 0.025, mat_idx=lmet_idx, uv_scale=1.5)


def _add_basketball_hoop(bm, post_x, cy, open_dir, dmet_idx, lmet_idx, rim_idx):
    """Build a cantilevered basketball stanchion behind the futsal goal."""
    # Stanchion planted behind futsal goal rear frame (embedded in playing slab)
    utils.add_box(bm, post_x - 0.08, post_x + 0.08, cy - 0.08, cy + 0.08,
                  0.04, 3.45, mat_idx=dmet_idx, uv_scale=2.0)
    board_x = post_x + open_dir * 1.35
    arm_x0, arm_x1 = min(post_x, board_x), max(post_x, board_x)
    # Horizontal overhang boom at Z = 3.28..3.42
    utils.add_box(bm, arm_x0, arm_x1, cy - 0.06, cy + 0.06,
                  3.28, 3.42, mat_idx=dmet_idx, uv_scale=2.0)
    # Backboard (1.80 m wide x 1.05 m tall)
    utils.add_box(bm, board_x - 0.03, board_x + 0.03, cy - 0.90, cy + 0.90,
                  2.92, 3.97, mat_idx=lmet_idx, uv_scale=2.0)
    # Orange/terracotta hoop ring & bracket at Z = 3.05 (distinct Z bounds so zero overlap)
    rim_cx = board_x + open_dir * 0.30
    bracket_end = rim_cx - open_dir * 0.19
    utils.add_box(bm, min(board_x, bracket_end), max(board_x, bracket_end),
                  cy - 0.05, cy + 0.05, 3.03, 3.06, mat_idx=rim_idx, uv_scale=1.0)
    utils.add_cylinder(bm, rim_cx, cy, 3.01, 3.08, radius=0.23, segs=14,
                       mat_idx=rim_idx, uv_scale=1.0)


def _add_fence_run(bm, p0, p1, metal_idx, height=2.62, max_span=2.85,
                   skip_start=False, skip_end=False):
    """Build a perimeter fence run with non-overlapping posts and trimmed horizontal rails."""
    x0, y0 = p0
    x1, y1 = p1
    dist = math.hypot(x1 - x0, y1 - y0)
    if dist < 0.2:
        return
    n_segs = max(1, int(math.ceil(dist / max_span)))
    start_i = 1 if skip_start else 0
    end_i = n_segs - 1 if skip_end else n_segs
    for i in range(start_i, end_i + 1):
        t = i / n_segs
        px = x0 + (x1 - x0) * t
        py = y0 + (y1 - y0) * t
        utils.add_box(bm, px - 0.045, px + 0.045, py - 0.045, py + 0.045,
                      0.01, height, mat_idx=metal_idx, uv_scale=2.0)
    # Horizontal rails trimmed 0.025 m inside corner/end posts (never collide at corners)
    for rz0, rz1 in ((0.10, 0.15), (1.28, 1.33), (height - 0.10, height - 0.05)):
        _add_angled_beam(bm, p0, p1, half_w=0.022, z0=rz0, z1=rz1,
                         mat_idx=metal_idx, uv_scale=2.0,
                         trim_start=0.025, trim_end=0.025)


# ---------------------------------------------------------------------------
# Zone builders
# ---------------------------------------------------------------------------

def _build_praca_entorno(collection, zone_empty, mat_list, idx):
    objs = []

    # 1. SM_Praca_Plinto ------------------------------------------------------
    bm = bmesh.new()
    x0, x1 = spec.SITE_X0, spec.SITE_X1
    y0, y1 = spec.SITE_Y0, spec.SITE_Y1
    # Lower architectural plinth skirt
    utils.add_box(bm, x0, x1, y0, y1, spec.Z_PLINTH_BOTTOM, -0.22,
                  mat_idx=idx["M_Concrete_Dark"], uv_scale=6.0)
    # Shadow reveal neck
    utils.add_box(bm, x0 + 0.15, x1 - 0.15, y0 + 0.15, y1 - 0.15, -0.24, -0.10,
                  mat_idx=idx["M_Concrete_Dark"], uv_scale=6.0)
    # Stepped overhang coping edge
    utils.add_box(bm, x0 - 0.12, x1 + 0.12, y0 - 0.12, y1 + 0.12, -0.12, -0.04,
                  mat_idx=idx["M_Concrete_Dark"], uv_scale=6.0)
    # Main paved civic plaza deck (Z = -0.05 .. 0.00)
    utils.add_box(bm, x0, x1, y0, y1, -0.05, spec.Z_PLAZA,
                  mat_idx=idx["M_Plaza_Paver"], uv_scale=4.0)

    ob_plinto = utils.finalize_bmesh(
        bm, "SM_Praca_Plinto", collection, mat_list, parent=zone_empty, uv_scale=4.0
    )
    if ob_plinto:
        objs.append(ob_plinto)

    # 2. SM_Praca_Paisagismo --------------------------------------------------
    bm = bmesh.new()
    t_idx = idx["M_Terracotta"]
    c_idx = idx["M_Concrete"]
    g_idx = idx["M_Grass"]
    s_idx = idx["M_Soil_Mulch"]

    # Terracotta civic walkway ribbon (Z = -0.02 .. +0.025 -> 2.5 cm proud)
    # Strictly disjoint XY rectangles so zero coplanar top-face z-fighting!
    terracotta_rects = [
        (-16.0, -9.0, -44.5, -41.0),   # South arrival pad near Totem
        (-9.0, -3.5, -44.5, -31.2),    # South main promenade
        (-24.0, 16.6, -31.2, -26.5),   # South CEMEI forecourt cross-walk
        (16.6, 20.0, -31.2, -2.6),     # East N-S spine (South -> Courtyard)
        (20.0, 30.2, -28.0, -24.5),    # Link to Outdoor Court West gate
        (-52.0, -22.5, -2.6, 2.6),     # Courtyard central axis (West)
        (-22.5, -17.5, -7.6, 7.6),     # Courtyard central hub (CEMEI <-> Cultura)
        (-17.5, 30.5, -2.6, 2.6),      # Courtyard central axis (East) + link to Esportivo
        (16.6, 20.0, 2.6, 28.0),       # East N-S spine (Courtyard -> North)
        (-23.0, -17.0, 26.4, 30.0),    # North Cultura plaza threshold
    ]
    for rx0, rx1, ry0, ry1 in terracotta_rects:
        utils.add_box(bm, rx0, rx1, ry0, ry1, -0.02, 0.025,
                      mat_idx=t_idx, uv_scale=3.0)

    # Curbed raised lawn planters (M_Concrete curb -0.02..0.18, M_Grass -0.02..0.12)
    planters = [
        # South entrance flanks
        (-63.0, -30.0, -43.5, -34.0),  # SW Civic Forecourt Lawn
        (-63.0, -28.0, -31.5, -27.2),  # SW CEMEI Flank Lawn
        (-26.5, -18.5, -43.5, -34.0),  # Totem West Flank Lawn
        (1.0, 26.5, -43.5, -33.5),     # SE Civic Forecourt Lawn
        # Central courtyard islands (avoiding Passarelas [-48.6,-44.2] & [4.2,8.6])
        (-41.5, -25.5, -6.0, -3.2),    # Courtyard Island 1 (W-S)
        (-41.5, -25.5, 3.2, 6.0),      # Courtyard Island 2 (W-N)
        (-14.5, 1.5, -6.0, -3.2),      # Courtyard Island 3 (E-S)
        (-14.5, 1.5, 3.2, 6.0),        # Courtyard Island 4 (E-N)
        (21.5, 29.0, -12.5, -4.0),     # East Courtyard Island 5 (S)
        (21.5, 29.0, 4.0, 18.0),       # East Courtyard Island 6 (N)
        # North green strip (Y in [28, 43])
        (-63.0, -25.0, 28.5, 43.0),    # North-West Lawn
        (-15.0, 15.5, 28.5, 43.0),     # North-Central Lawn
        (20.5, 29.0, 28.5, 43.0),      # North-East Gap Lawn
        (31.0, 64.0, 39.5, 43.5),      # North of Bloco Esportivo Lawn
        # East & West perimeter lawns
        (55.0, 64.5, -5.5, 36.5),      # East Edge Lawn
        (-64.5, -58.5, -24.0, 24.0),   # West Perimeter Lawn
    ]
    for px0, px1, py0, py1 in planters:
        _add_planter(bm, px0, px1, py0, py1, concrete_idx=c_idx, grass_idx=g_idx)

    # Square curbed soil mulch pits in paved forecourts
    soil_pits = [
        (-1.0, -37.5, 2.2),
        (25.5, -30.8, 2.2),
    ]
    for sx, sy, sz in soil_pits:
        _add_tree_pit(bm, sx, sy, sz, concrete_idx=c_idx, soil_idx=s_idx)

    ob_paisagismo = utils.finalize_bmesh(
        bm, "SM_Praca_Paisagismo", collection, mat_list, parent=zone_empty, uv_scale=4.0
    )
    if ob_paisagismo:
        objs.append(ob_paisagismo)

    # 3. SM_Praca_Arvores -----------------------------------------------------
    bm = bmesh.new()
    trunk_i = idx["M_Wood_Warm"]
    foliage_i = idx["M_Tree_Foliage"]

    # 25 varied trees: (cx, cy, z_base, height, crown_r)
    trees = [
        # SW Forecourt Lawn
        (-58.0, -38.5, 0.12, 7.4, 2.5),
        (-48.5, -40.0, 0.12, 6.2, 2.1),
        (-39.0, -37.5, 0.12, 7.8, 2.6),
        (-33.0, -40.2, 0.12, 5.8, 2.0),
        # Totem West Flank Lawn
        (-22.5, -38.5, 0.12, 6.6, 2.2),
        # SE Forecourt Lawn
        (5.2, -38.5, 0.12, 7.2, 2.4),
        (14.5, -39.5, 0.12, 6.4, 2.1),
        (22.8, -37.5, 0.12, 7.0, 2.3),
        # Soil mulch plaza pits
        (-1.0, -37.5, 0.04, 5.6, 1.9),
        (25.5, -30.8, 0.04, 5.4, 1.8),
        # Central Courtyard Islands
        (-36.5, -4.6, 0.12, 5.8, 1.9),
        (-29.0, 4.6, 0.12, 6.2, 2.0),
        (-10.5, -4.6, 0.12, 6.0, 1.9),
        (-2.5, 4.6, 0.12, 5.5, 1.8),
        # East Courtyard Islands
        (25.2, -8.2, 0.12, 6.5, 2.1),
        (25.2, 11.0, 0.12, 7.5, 2.4),
        # North Green Strip
        (-57.0, 36.0, 0.12, 7.6, 2.5),
        (-43.5, 34.5, 0.12, 6.8, 2.3),
        (-31.5, 37.5, 0.12, 7.9, 2.7),
        (-7.5, 35.5, 0.12, 6.4, 2.2),
        (7.5, 37.0, 0.12, 7.4, 2.4),
        (24.8, 35.0, 0.12, 6.9, 2.3),
        # East & West Perimeter Lawns
        (60.0, 4.0, 0.12, 7.2, 2.4),
        (60.0, 22.0, 0.12, 7.6, 2.5),
        (-61.5, 0.0, 0.12, 6.8, 2.2),
    ]
    for seed_i, (tx, ty, zb, th, tr) in enumerate(trees):
        utils.add_tree_stylized(
            bm, tx, ty, zb, height=th, crown_r=tr,
            trunk_idx=trunk_i, foliage_idx=foliage_i, seed=seed_i + 1
        )

    ob_arvores = utils.finalize_bmesh(
        bm, "SM_Praca_Arvores", collection, mat_list, parent=zone_empty, uv_scale=3.0
    )
    if ob_arvores:
        objs.append(ob_arvores)

    # 4. SM_Praca_Totem -------------------------------------------------------
    bm = bmesh.new()
    # Build around local (0, 0, 0) so object origin sits at totem base center
    # Concrete footing embedded -0.02 .. 0.22
    utils.add_box(bm, -1.60, 1.60, -0.75, 0.75,
                  -0.02, 0.22, mat_idx=idx["M_Concrete"], uv_scale=2.0)
    # Dark metal base collar
    utils.add_box(bm, -1.26, 1.26, -0.28, 0.28,
                  0.20, 0.28, mat_idx=idx["M_Dark_Metal"], uv_scale=2.0)
    # Monolith 2.4 m wide x 0.45 m thick x 4.4 m tall facing South (-Y)
    utils.add_sign_panel(
        bm,
        -1.20, 1.20,
        -0.225, 0.225,
        0.26, 4.66,
        front_axis="-Y",
        mat_idx=idx["M_Totem_CEU"],
        frame_mat_idx=idx["M_Dark_Metal"],
    )

    ob_totem = utils.finalize_bmesh(
        bm, "SM_Praca_Totem", collection, mat_list, parent=zone_empty, uv_scale=2.0
    )
    if ob_totem:
        ob_totem.location = (spec.TOTEM_XY[0], spec.TOTEM_XY[1], 0.0)
        objs.append(ob_totem)

    # 5. SM_Praca_Mobiliario --------------------------------------------------
    bm = bmesh.new()
    w_idx = idx["M_Wood_Warm"]
    dmet_i = idx["M_Dark_Metal"]
    lamp_i = idx["M_Lamp_Emissive"]

    # Benches: (cx, cy, orientation)
    benches = [
        (-52.2, -4.6, "X"),
        (-52.2, 4.6, "X"),
        (-24.0, -4.6, "Y"),
        (-24.0, 4.6, "Y"),
        (-16.0, -4.6, "Y"),
        (-16.0, 4.6, "Y"),
        (12.5, -4.6, "X"),
        (12.5, 4.6, "X"),
        (-16.0, -35.0, "X"),
        (-2.0, -41.5, "Y"),
        (25.0, -23.0, "X"),
        (27.5, -14.5, "Y"),
    ]
    for bx, by, orient in benches:
        _add_bench(bm, bx, by, orient, concrete_idx=c_idx, wood_idx=w_idx)

    # Pedestrian light poles: (cx, cy, arm_dir)
    poles = [
        (-3.1, -43.0, (-1.0, 0.0)),
        (-3.1, -33.0, (-1.0, 0.0)),
        (-17.5, -42.5, (1.0, 0.0)),
        (-17.5, -32.8, (1.0, 0.0)),
        (-43.0, -2.95, (0.0, 1.0)),
        (-23.5, -2.95, (0.0, 1.0)),
        (-16.5, 2.95, (0.0, -1.0)),
        (2.5, -2.95, (0.0, 1.0)),
        (14.0, 2.95, (0.0, -1.0)),
        (20.4, -30.0, (-1.0, 0.0)),
        (20.4, -14.0, (-1.0, 0.0)),
        (20.4, 3.4, (-1.0, 0.0)),
        (20.4, 20.0, (-1.0, 0.0)),
        (28.5, -3.2, (0.0, 1.0)),
        (28.5, -23.8, (0.0, -1.0)),
    ]
    for px, py, adir in poles:
        _add_light_pole(bm, px, py, adir, metal_idx=dmet_i, lamp_idx=lamp_i, height=4.20)

    ob_mob = utils.finalize_bmesh(
        bm, "SM_Praca_Mobiliario", collection, mat_list, parent=zone_empty,
        uv_scale=2.0, shade_smooth=True, smooth_angle_deg=35.0
    )
    if ob_mob:
        objs.append(ob_mob)

    return objs


def _build_torres_agua(collection, zone_empty, mat_list, idx):
    bm = bmesh.new()
    t1 = spec.TOWER_1_XY
    t2 = spec.TOWER_2_XY
    r = spec.TOWER_R

    _add_water_tower(bm, t1[0], t1[1], spec.TOWER_1_H, r, idx)
    _add_water_tower(bm, t2[0], t2[1], spec.TOWER_2_H, r, idx)

    # Slender concrete/metal connecting bridge (Z = 14.2 .. 15.2) embedded into both shafts
    dx = t2[0] - t1[0]
    dy = t2[1] - t1[1]
    dist = math.hypot(dx, dy)
    ux, uy = dx / dist, dy / dist
    vx, vy = -uy, ux

    # Bridge endpoints embedded cleanly at staggered depths inside tower shafts (no coplanar end caps)
    embed_deck = r - 0.32
    embed_girder = r - 0.24
    embed_rail = r - 0.16
    b0 = (t1[0] + ux * embed_deck, t1[1] + uy * embed_deck)
    b1 = (t2[0] - ux * embed_deck, t2[1] - uy * embed_deck)

    # Concrete deck slab + dark metal edge girders (>= 0.02 m Z & side offset)
    _add_angled_beam(bm, b0, b1, half_w=0.56, z0=14.20, z1=14.42,
                     mat_idx=idx["M_Concrete"], uv_scale=3.0)
    g0 = (t1[0] + ux * embed_girder, t1[1] + uy * embed_girder)
    g1 = (t2[0] - ux * embed_girder, t2[1] - uy * embed_girder)
    r0 = (t1[0] + ux * embed_rail, t1[1] + uy * embed_rail)
    r1 = (t2[0] - ux * embed_rail, t2[1] - uy * embed_rail)
    for side in (-0.58, 0.58):
        s0 = (g0[0] + vx * side, g0[1] + vy * side)
        s1 = (g1[0] + vx * side, g1[1] + vy * side)
        _add_angled_beam(bm, s0, s1, half_w=0.045, z0=14.16, z1=14.48,
                         mat_idx=idx["M_Dark_Metal"], uv_scale=2.0)
        rs0 = (r0[0] + vx * side, r0[1] + vy * side)
        rs1 = (r1[0] + vx * side, r1[1] + vy * side)
        # Bridge guardrails (Z = 14.45 .. 15.26, thinner than 0.035 m radius posts)
        _add_angled_beam(bm, rs0, rs1, half_w=0.018, z0=15.19, z1=15.24,
                         mat_idx=idx["M_Dark_Metal"], uv_scale=2.0)
        _add_angled_beam(bm, rs0, rs1, half_w=0.016, z0=14.80, z1=14.84,
                         mat_idx=idx["M_Dark_Metal"], uv_scale=2.0)
        # Intermediate cylindrical stanchion posts along bridge
        for frac in (0.18, 0.50, 0.82):
            px = rs0[0] + (rs1[0] - rs0[0]) * frac
            py = rs0[1] + (rs1[1] - rs0[1]) * frac
            utils.add_cylinder(bm, px, py, 14.45, 15.26, radius=0.035, segs=8,
                               mat_idx=idx["M_Dark_Metal"], uv_scale=1.5)

    ob_torres = utils.finalize_bmesh(
        bm, "SM_Torres_Agua", collection, mat_list, parent=zone_empty,
        uv_scale=4.0, shade_smooth=True, smooth_angle_deg=35.0
    )
    return [ob_torres] if ob_torres else []


def _build_quadra_externa(collection, zone_empty, mat_list, idx):
    objs = []

    # 1. SM_Quadra_Externa_Piso -----------------------------------------------
    bm = bmesh.new()
    # Concrete court perimeter apron (X in [30.5, 58.5], Y in [-38.5, -22.5], Z = -0.02 .. +0.03)
    utils.add_box(
        bm, spec.OUT_COURT_X0, spec.OUT_COURT_X1, spec.OUT_COURT_Y0, spec.OUT_COURT_Y1,
        -0.02, 0.03, mat_idx=idx["M_Concrete"], uv_scale=4.0
    )
    # Raised playing slab (X in [31.0, 58.0], Y in [-38.0, -23.0], Z = 0.01 .. 0.06, top_uv_01=True)
    utils.add_box(
        bm, 31.0, 58.0, -38.0, -23.0,
        0.01, 0.06, mat_idx=idx["M_Court_Outdoor"], top_uv_01=True
    )

    ob_piso = utils.finalize_bmesh(
        bm, "SM_Quadra_Externa_Piso", collection, mat_list, parent=zone_empty, uv_scale=4.0
    )
    if ob_piso:
        objs.append(ob_piso)

    # 2. SM_Quadra_Externa_Equip ----------------------------------------------
    bm = bmesh.new()
    lmet_i = idx["M_Light_Metal"]
    dmet_i = idx["M_Dark_Metal"]
    rim_i = idx["M_Terracotta"]

    # Painted end-lines sit 92/1024 * 27.0 m = 2.43 m inside [31.0, 58.0] -> 33.43 & 55.57
    court_cy = -30.5
    _add_futsal_goal(bm, 33.43, court_cy, open_dir=1.0, lmet_idx=lmet_i)
    _add_futsal_goal(bm, 55.57, court_cy, open_dir=-1.0, lmet_idx=lmet_i)
    _add_basketball_hoop(bm, 32.15, court_cy, open_dir=1.0,
                         dmet_idx=dmet_i, lmet_idx=lmet_i, rim_idx=rim_i)
    _add_basketball_hoop(bm, 56.85, court_cy, open_dir=-1.0,
                         dmet_idx=dmet_i, lmet_idx=lmet_i, rim_idx=rim_i)

    # Perimeter fence (H = 2.62 m posts, trimmed rails) on apron edge with entry openings
    fx0, fx1 = 30.65, 58.35
    fy0, fy1 = -38.35, -22.65
    # North edge (entry opening at X in [31.8, 34.4])
    _add_fence_run(bm, (fx0, fy1), (31.8, fy1), dmet_i, height=2.62)
    _add_fence_run(bm, (34.4, fy1), (fx1, fy1), dmet_i, height=2.62)
    # East edge (full span, corner posts already placed by N/S runs)
    _add_fence_run(bm, (fx1, fy0), (fx1, fy1), dmet_i, height=2.62, skip_start=True, skip_end=True)
    # South edge (entry opening near West-South at X in [31.8, 34.4])
    _add_fence_run(bm, (fx0, fy0), (31.8, fy0), dmet_i, height=2.62)
    _add_fence_run(bm, (34.4, fy0), (fx1, fy0), dmet_i, height=2.62)
    # West edge ball-stop behind goal with wide entry opening at Y in [-28.0, -24.5]
    _add_fence_run(bm, (fx0, fy0), (fx0, -28.0), dmet_i, height=2.62, skip_start=True)
    _add_fence_run(bm, (fx0, -24.5), (fx0, fy1), dmet_i, height=2.62, skip_end=True)

    ob_equip = utils.finalize_bmesh(
        bm, "SM_Quadra_Externa_Equip", collection, mat_list, parent=zone_empty,
        uv_scale=2.0, shade_smooth=True, smooth_angle_deg=35.0
    )
    if ob_equip:
        objs.append(ob_equip)

    return objs


# ---------------------------------------------------------------------------
# Public entrypoint
# ---------------------------------------------------------------------------

def build(collection, root_parent, mats: dict) -> list:
    """Build Zona_Praca_Entorno, Zona_Torres_Agua, and Zona_Quadra_Externa."""
    mat_list = [mats[name] for name in spec.MAT_NAMES]
    idx = {name: i for i, name in enumerate(spec.MAT_NAMES)}

    z_praca = utils.create_empty(
        "Zona_Praca_Entorno", collection, parent=root_parent,
        props=spec.ZONES["Zona_Praca_Entorno"],
    )
    z_torres = utils.create_empty(
        "Zona_Torres_Agua", collection, parent=root_parent,
        props=spec.ZONES["Zona_Torres_Agua"],
    )
    z_quadra = utils.create_empty(
        "Zona_Quadra_Externa", collection, parent=root_parent,
        props=spec.ZONES["Zona_Quadra_Externa"],
    )

    created = [z_praca, z_torres, z_quadra]
    created.extend(_build_praca_entorno(collection, z_praca, mat_list, idx))
    created.extend(_build_torres_agua(collection, z_torres, mat_list, idx))
    created.extend(_build_quadra_externa(collection, z_quadra, mat_list, idx))
    return created
