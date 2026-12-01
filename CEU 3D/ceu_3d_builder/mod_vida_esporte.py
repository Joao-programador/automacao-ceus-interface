"""Interior life props, sports equipment, spectators, and athletes for Bloco Esportivo.

Populates Zona_Vida_Esporte (parented to root_parent) with two merged objects:
- SM_Vida_Esporte_Equipamentos: pool deck furniture/racks/lifeguard stand, court bleachers,
  team benches, ball cart with balls, electronic scoreboard, and warm/emissive lighting strips.
- SM_Vida_Esporte_Pessoas: swimmers in lanes, pool coach/students, lifeguard, court players
  (Orange vs Blue), referee, coaches, bench reserves, and bleacher spectators.
"""

import math
import bmesh
from mathutils import Matrix

import utils
import vida_assets


# ---------------------------------------------------------------------------
# Private Geometry Helpers (strict >= 0.012 m overlap / offset margins)
# ---------------------------------------------------------------------------

def _add_ball(bm, cx: float, cy: float, cz: float, radius: float, mat_idx: int):
    """Add a low-poly icosphere (subdiv 1, 80 tris) sports ball with box UVs."""
    uv_layer = utils._ensure_uv_layer(bm)
    mat_xf = Matrix.Translation((cx, cy, cz))
    res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=radius, matrix=mat_xf)
    for v in res["verts"]:
        for f in v.link_faces:
            f.material_index = mat_idx
            f.normal_update()
            utils._box_uv_face(f, uv_layer, 1.0)


def _add_person(bm, x: float, y: float, z_ground: float, yaw: float = 0.0,
                pose: str = "stand", scale: float = 1.0,
                skin_idx: int = 0, hair_idx: int = 0, shirt_idx: int = 0,
                pants_idx: int = 0, shoes_idx: int = 0):
    """Add a stylized low-poly human (~1.72 m * scale) with >= 0.012 m joint/cap clearances."""
    s = scale
    zf = z_ground - 0.015 * s
    z_ankle = z_ground + 0.04 * s

    if pose == "swim":
        # Swimmer along local +Y direction at water line z_ground (penetrates water surface)
        vida_assets.add_oriented_box(
            bm, x, y, 0.34 * s, 0.56 * s, z_ground - 0.10 * s, z_ground + 0.08 * s,
            yaw=yaw, mat_idx=shirt_idx,
        )
        hx, hy = vida_assets._rot_xy(x, y, 0.0, 0.36 * s, yaw)
        vida_assets.add_oriented_box(
            bm, hx, hy, 0.18 * s, 0.20 * s, z_ground - 0.04 * s, z_ground + 0.14 * s,
            yaw=yaw, mat_idx=skin_idx,
        )
        vida_assets.add_oriented_box(
            bm, hx, hy, 0.21 * s, 0.23 * s, z_ground + 0.09 * s, z_ground + 0.17 * s,
            yaw=yaw, mat_idx=hair_idx,
        )
        ax, ay = vida_assets._rot_xy(x, y, -0.20 * s, 0.52 * s, yaw)
        vida_assets.add_oriented_box(
            bm, ax, ay, 0.08 * s, 0.54 * s, z_ground - 0.03 * s, z_ground + 0.05 * s,
            yaw=yaw, mat_idx=skin_idx,
        )
        lx, ly = vida_assets._rot_xy(x, y, 0.0, -0.44 * s, yaw)
        vida_assets.add_oriented_box(
            bm, lx, ly, 0.26 * s, 0.42 * s, z_ground - 0.08 * s, z_ground + 0.05 * s,
            yaw=yaw, mat_idx=pants_idx,
        )
        return

    if pose == "sit":
        seat_z = z_ground + 0.45 * s
        for side in (-1.0, 1.0):
            kx, ky = vida_assets._rot_xy(x, y, side * 0.10 * s, 0.175 * s, yaw)
            vida_assets.add_oriented_box(
                bm, kx, ky, 0.11 * s, 0.12 * s, z_ankle, seat_z + 0.02 * s,
                yaw=yaw, mat_idx=pants_idx,
            )
            vida_assets.add_oriented_box(
                bm, kx, ky, 0.14 * s, 0.18 * s, zf, z_ground + 0.08 * s,
                yaw=yaw, mat_idx=shoes_idx,
            )
        tx, ty = vida_assets._rot_xy(x, y, 0.0, 0.04 * s, yaw)
        vida_assets.add_oriented_box(
            bm, tx, ty, 0.34 * s, 0.36 * s, seat_z - 0.03 * s, seat_z + 0.14 * s,
            yaw=yaw, mat_idx=pants_idx,
        )
        bx, by = vida_assets._rot_xy(x, y, 0.0, -0.06 * s, yaw)
        vida_assets.add_oriented_box(
            bm, bx, by, 0.38 * s, 0.22 * s, seat_z + 0.10 * s, seat_z + 0.60 * s,
            yaw=yaw, mat_idx=shirt_idx,
        )
        for side in (-1.0, 1.0):
            ax, ay = vida_assets._rot_xy(x, y, side * 0.22 * s, 0.04 * s, yaw)
            vida_assets.add_oriented_box(
                bm, ax, ay, 0.09 * s, 0.26 * s, seat_z + 0.22 * s, seat_z + 0.46 * s,
                yaw=yaw, mat_idx=shirt_idx,
            )
        vida_assets.add_oriented_box(
            bm, bx, by, 0.18 * s, 0.19 * s, seat_z + 0.58 * s, seat_z + 0.81 * s,
            yaw=yaw, mat_idx=skin_idx,
        )
        vida_assets.add_oriented_box(
            bm, bx, by, 0.21 * s, 0.22 * s, seat_z + 0.74 * s, seat_z + 0.85 * s,
            yaw=yaw, mat_idx=hair_idx,
        )
        return

    # Standing / Walking / Sport stances (+Y local facing)
    stride = 0.14 * s if pose == "walk" else (0.18 * s if pose == "sport" else 0.0)
    hip_z = z_ground + 0.84 * s
    sh_z = z_ground + 1.41 * s
    head_top = z_ground + 1.70 * s

    for side in (-1.0, 1.0):
        fy = side * stride
        lx, ly = vida_assets._rot_xy(x, y, side * 0.10 * s, fy, yaw)
        vida_assets.add_oriented_box(
            bm, lx, ly, 0.12 * s, 0.14 * s, z_ankle, hip_z + 0.03 * s,
            yaw=yaw, mat_idx=pants_idx,
        )
        sx_p, sy_p = vida_assets._rot_xy(x, y, side * 0.10 * s, fy + 0.02 * s, yaw)
        vida_assets.add_oriented_box(
            bm, sx_p, sy_p, 0.15 * s, 0.21 * s, zf, z_ground + 0.085 * s,
            yaw=yaw, mat_idx=shoes_idx,
        )

    vida_assets.add_oriented_box(
        bm, x, y, 0.40 * s, 0.23 * s, hip_z - 0.02 * s, sh_z + 0.02 * s,
        yaw=yaw, mat_idx=shirt_idx,
    )

    for side in (-1.0, 1.0):
        arm_z0 = z_ground + (1.10 if (pose == "sport" and side > 0) else 0.78) * s
        arm_z1 = z_ground + (1.56 if (pose == "sport" and side > 0) else 1.38) * s
        arm_y = (-side * 0.12 * s) if stride > 0 else (0.08 * s if pose == "sport" else 0.0)
        ax, ay = vida_assets._rot_xy(x, y, side * 0.24 * s, arm_y, yaw)
        vida_assets.add_oriented_box(
            bm, ax, ay, 0.095 * s, 0.115 * s, arm_z0, arm_z1, yaw=yaw, mat_idx=shirt_idx,
        )
        vida_assets.add_oriented_box(
            bm, ax, ay, 0.070 * s, 0.085 * s, arm_z0 - 0.10 * s, arm_z0 + 0.02 * s,
            yaw=yaw, mat_idx=skin_idx,
        )

    vida_assets.add_oriented_box(
        bm, x, y, 0.18 * s, 0.19 * s, sh_z - 0.02 * s, head_top - 0.03 * s,
        yaw=yaw, mat_idx=skin_idx,
    )
    vida_assets.add_oriented_box(
        bm, x, y, 0.21 * s, 0.22 * s, head_top - 0.09 * s, head_top + 0.02 * s,
        yaw=yaw, mat_idx=hair_idx,
    )


def _add_bench_slatted(bm, x: float, y: float, z_ground: float, yaw: float = 0.0,
                       length: float = 2.1, wood_idx: int = 0, metal_idx: int = 0):
    """Build a slatted architectural bench with >= 0.015 m frame-to-plank step clearances."""
    z0 = z_ground - 0.015
    for lx in (-0.38 * length, 0.38 * length):
        px, py = vida_assets._rot_xy(x, y, lx, 0.02, yaw)
        vida_assets.add_oriented_box(bm, px, py, 0.08, 0.42, z0, z_ground + 0.44, yaw=yaw, mat_idx=metal_idx)
    sx_p, sy_p = vida_assets._rot_xy(x, y, 0.0, 0.02, yaw)
    vida_assets.add_oriented_box(
        bm, sx_p, sy_p, length, 0.48, z_ground + 0.42, z_ground + 0.49, yaw=yaw, mat_idx=wood_idx,
    )
    bx, by = vida_assets._rot_xy(x, y, 0.0, -0.22, yaw)
    vida_assets.add_oriented_box(
        bm, bx, by, length, 0.05, z_ground + 0.52, z_ground + 0.84, yaw=yaw, mat_idx=wood_idx,
    )
    for lx in (-0.38 * length, 0.38 * length):
        px, py = vida_assets._rot_xy(x, y, lx, -0.22, yaw)
        vida_assets.add_oriented_box(
            bm, px, py, 0.06, 0.09, z_ground + 0.46, z_ground + 0.82, yaw=yaw, mat_idx=metal_idx,
        )


def _add_lifeguard_chair(bm, cx: float, cy: float, z_deck: float, yaw: float, idx: dict):
    """Build an elevated lifeguard stand with front ladder, platform, seat, and red parasol."""
    m_metal = idx["M_Chrome_Metal"]
    m_white = idx["M_Furniture_White"]
    m_red = idx["M_Play_Red"]

    z0 = z_deck - 0.015
    z_plat_bot = z_deck + 1.22
    z_plat_top = z_deck + 1.27

    for sx in (-0.34, 0.34):
        for sy in (-0.34, 0.34):
            lx, ly = vida_assets._rot_xy(cx, cy, sx, sy, yaw)
            vida_assets.add_oriented_box(
                bm, lx, ly, 0.055, 0.055, z0, z_plat_bot + 0.04, yaw=yaw, mat_idx=m_metal
            )

    for rz in (z_deck + 0.42, z_deck + 0.84):
        for sy in (-0.34, 0.34):
            rx, ry = vida_assets._rot_xy(cx, cy, 0.0, sy, yaw)
            vida_assets.add_oriented_box(
                bm, rx, ry, 0.66, 0.032, rz - 0.016, rz + 0.016, yaw=yaw, mat_idx=m_metal
            )
        for sx in (-0.34, 0.34):
            rx, ry = vida_assets._rot_xy(cx, cy, sx, 0.0, yaw)
            vida_assets.add_oriented_box(
                bm, rx, ry, 0.032, 0.66, rz - 0.016, rz + 0.016, yaw=yaw, mat_idx=m_metal
            )

    rx, ry = vida_assets._rot_xy(cx, cy, 0.0, 0.36, yaw)
    vida_assets.add_oriented_box(
        bm, rx, ry, 0.64, 0.06, z_deck + 0.62, z_deck + 0.66, yaw=yaw, mat_idx=m_white
    )

    vida_assets.add_oriented_box(
        bm, cx, cy, 0.86, 0.86, z_plat_bot, z_plat_top, yaw=yaw, mat_idx=m_white
    )

    # Seat cushion bottom kept >= 0.025 m below seated thigh bottom; legs penetrate deeper than shoes
    z_seat_top = z_plat_top + 0.44
    for sx in (-0.205, 0.205):
        for sy in (-0.22, 0.16):
            lx, ly = vida_assets._rot_xy(cx, cy, sx, sy, yaw)
            top_z = (z_plat_top + 0.86) if sy < 0 else (z_seat_top - 0.015)
            vida_assets.add_oriented_box(
                bm, lx, ly, 0.04, 0.04, z_plat_bot + 0.01, top_z, yaw=yaw, mat_idx=m_metal
            )
    vida_assets.add_oriented_box(
        bm, cx, cy, 0.48, 0.40, z_seat_top - 0.06, z_seat_top, yaw=yaw, mat_idx=m_red
    )
    bx, by = vida_assets._rot_xy(cx, cy, 0.0, -0.22, yaw)
    vida_assets.add_oriented_box(
        bm, bx, by, 0.48, 0.055, z_seat_top + 0.08, z_plat_top + 0.88, yaw=yaw, mat_idx=m_red
    )

    px, py = vida_assets._rot_xy(cx, cy, 0.0, -0.34, yaw)
    z_can_bot = z_plat_top + 1.44
    z_can_top = z_plat_top + 1.68
    vida_assets.add_oriented_box(
        bm, px, py, 0.045, 0.045, z_plat_top - 0.015, z_can_top - 0.04, yaw=yaw, mat_idx=m_metal
    )
    hr = 0.72
    hc = 0.09
    bot_pts = [vida_assets._rot_xy(px, py, sx, sy, yaw) + (z_can_bot,)
               for sx, sy in ((-hr, -hr), (hr, -hr), (hr, hr), (-hr, hr))]
    top_pts = [vida_assets._rot_xy(px, py, sx, sy, yaw) + (z_can_top,)
               for sx, sy in ((-hc, -hc), (hc, -hc), (hc, hc), (-hc, hc))]
    utils.add_quad_prism(bm, bot_pts, top_pts, mat_idx=m_red, uv_scale=2.0)


def _add_kickboard_rack(bm, cx: float, cy: float, z_deck: float, yaw: float, idx: dict):
    """Build a pool deck kickboard storage rack populated with colored foam boards."""
    m_frame = idx["M_Furniture_White"]
    m_metal = idx["M_Chrome_Metal"]
    board_mats = (idx["M_Play_Blue"], idx["M_Play_Yellow"], idx["M_Play_Red"])

    z0 = z_deck - 0.015
    length = 1.44
    for sx in (-0.66, 0.66):
        fx, fy = vida_assets._rot_xy(cx, cy, sx, 0.0, yaw)
        vida_assets.add_oriented_box(
            bm, fx, fy, 0.075, 0.52, z0, z_deck + 0.05, yaw=yaw, mat_idx=m_metal
        )
        for sy in (-0.20, 0.20):
            px, py = vida_assets._rot_xy(cx, cy, sx, sy, yaw)
            vida_assets.add_oriented_box(
                bm, px, py, 0.05, 0.05, z_deck + 0.03, z_deck + 1.18, yaw=yaw, mat_idx=m_frame
            )
        vida_assets.add_oriented_box(
            bm, fx, fy, 0.075, 0.48, z_deck + 1.14, z_deck + 1.20, yaw=yaw, mat_idx=m_frame
        )

    for ly_off, rz0, rz1 in ((0.0, 0.22, 0.27), (-0.11, 0.66, 0.70), (-0.14, 1.08, 1.12)):
        rx, ry = vida_assets._rot_xy(cx, cy, 0.0, ly_off, yaw)
        vida_assets.add_oriented_box(
            bm, rx, ry, length - 0.08, 0.032, z_deck + rz0, z_deck + rz1, yaw=yaw, mat_idx=m_metal
        )

    for bi in range(7):
        bx_local = -0.48 + bi * 0.16
        mat_b = board_mats[bi % len(board_mats)]
        bx, by = vida_assets._rot_xy(cx, cy, bx_local, 0.02, yaw)
        vida_assets.add_oriented_box(
            bm, bx, by, 0.045, 0.32, z_deck + 0.25, z_deck + 0.72, yaw=yaw, mat_idx=mat_b
        )
        if bi % 2 == 0:
            ux, uy = vida_assets._rot_xy(cx, cy, bx_local, -0.04, yaw)
            vida_assets.add_oriented_box(
                bm, ux, uy, 0.045, 0.30, z_deck + 0.68, z_deck + 1.14, yaw=yaw, mat_idx=board_mats[(bi + 1) % 3]
            )


def _add_bleachers_3tier(bm, x_back: float, y0: float, y1: float, z_floor: float,
                         facing_sign_x: int, idx: dict):
    """Build a 3-tier bleacher section anchored to z_floor, keeping spectators below Z=5.3 m."""
    m_base = idx["M_Concrete_Dark"]
    m_leg = idx["M_Dark_Metal"]
    m_plank = idx["M_Furniture_Wood"]

    tier_w = 0.44
    rise = 0.24
    length = y1 - y0

    def _tier_x_bounds(t_idx: int):
        if facing_sign_x > 0:
            xa = x_back + (2 - t_idx) * tier_w
            xb = xa + tier_w
        else:
            xb = x_back - (2 - t_idx) * tier_w
            xa = xb - tier_w
        return min(xa, xb), max(xa, xb)

    t1_x0, t1_x1 = _tier_x_bounds(1)
    t2_x0, t2_x1 = _tier_x_bounds(2)

    # Non-coplanar stepped substructure (offset Y by 0.02 m and Z0 by 0.012 m at joint)
    if facing_sign_x > 0:
        utils.add_box(bm, t2_x0, t2_x1 - 0.04, y0, y1, z_floor - 0.015, z_floor + 2.0 * rise, mat_idx=m_base)
        utils.add_box(bm, t2_x1 - 0.065, t1_x1, y0 + 0.02, y1 - 0.02, z_floor - 0.027, z_floor + rise, mat_idx=m_base)
    else:
        utils.add_box(bm, t2_x0 + 0.04, t2_x1, y0, y1, z_floor - 0.015, z_floor + 2.0 * rise, mat_idx=m_base)
        utils.add_box(bm, t1_x0, t2_x0 + 0.065, y0 + 0.02, y1 - 0.02, z_floor - 0.027, z_floor + rise, mat_idx=m_base)

    n_supports = 4
    sup_ys = [y0 + 0.35 + k * (length - 0.70) / (n_supports - 1) for k in range(n_supports)]
    tier_centers_x = []
    tier_foot_zs = []
    for t_idx in range(3):
        tx0, tx1 = _tier_x_bounds(t_idx)
        tcx = 0.5 * (tx0 + tx1)
        z_foot = z_floor + t_idx * rise
        z_seat_top = z_foot + 0.40
        tier_centers_x.append(tcx)
        tier_foot_zs.append(z_foot)

        for sy in sup_ys:
            utils.add_box(
                bm, tcx - 0.11, tcx + 0.11, sy - 0.03, sy + 0.03,
                z_foot - 0.025, z_seat_top - 0.02, mat_idx=m_leg
            )
        utils.add_box(
            bm, tcx - 0.15, tcx + 0.15, y0 + 0.04, y1 - 0.04,
            z_seat_top - 0.055, z_seat_top, mat_idx=m_plank
        )

    return tier_centers_x, tier_foot_zs


def _add_ball_cart(bm, cx: float, cy: float, z_floor: float, idx: dict):
    """Build a wheeled court ball cart filled with low-poly icosphere sports balls."""
    m_frame = idx["M_Chrome_Metal"]
    m_dark = idx["M_Dark_Metal"]
    m_tray = idx["M_Furniture_White"]
    ball_mats = (idx["M_Cloth_Orange"], idx["M_Play_Red"], idx["M_Play_Yellow"])

    z0 = z_floor - 0.015
    hx, hy = 0.27, 0.44
    for sx in (-hx, hx):
        for sy in (-hy, hy):
            utils.add_box(
                bm, cx + sx - 0.028, cx + sx + 0.028, cy + sy - 0.028, cy + sy + 0.028,
                z0, z_floor + 0.10, mat_idx=m_dark
            )
            utils.add_box(
                bm, cx + sx - 0.018, cx + sx + 0.018, cy + sy - 0.018, cy + sy + 0.018,
                z_floor + 0.08, z_floor + 0.84, mat_idx=m_frame
            )

    utils.add_box(bm, cx - hx, cx + hx, cy - hy, cy + hy, z_floor + 0.09, z_floor + 0.14, mat_idx=m_tray)

    for rz in (z_floor + 0.48, z_floor + 0.81):
        for sy in (-hy, hy):
            utils.add_box(bm, cx - hx + 0.015, cx + hx - 0.015, cy + sy - 0.011, cy + sy + 0.011,
                          rz - 0.015, rz + 0.015, mat_idx=m_frame)
        for sx in (-hx, hx):
            utils.add_box(bm, cx + sx - 0.011, cx + sx + 0.011, cy - hy + 0.015, cy + hy - 0.015,
                          rz - 0.015, rz + 0.015, mat_idx=m_frame)

    # 6 sports balls: bottom layer penetrates tray, top layer nests deeply into bottom balls
    r_ball = 0.115
    z_l1 = z_floor + 0.14 + r_ball - 0.02
    z_l2 = z_l1 + 1.22 * r_ball
    layer1 = [
        (cx - 0.10, cy - 0.23, z_l1),
        (cx + 0.10, cy - 0.06, z_l1),
        (cx - 0.10, cy + 0.12, z_l1),
        (cx + 0.10, cy + 0.25, z_l1),
    ]
    layer2 = [
        (cx, cy - 0.13, z_l2),
        (cx, cy + 0.10, z_l2),
    ]
    for bi, (bx, by, bz) in enumerate(layer1 + layer2):
        _add_ball(bm, bx, by, bz, r_ball, ball_mats[bi % len(ball_mats)])


def _add_scoreboard(bm, cx: float, y_front: float, z_bot: float, z_floor: float, idx: dict):
    """Build a court electronic scoreboard on twin steel stanchions clear of Station 3 center card."""
    m_dark = idx["M_Dark_Metal"]
    m_warm = idx["M_Lamp_Interior_Warm"]
    m_emit = idx["M_Lamp_Emissive"]
    m_orange = idx["M_Cloth_Orange"]
    m_blue = idx["M_Play_Blue"]

    hw = 1.25
    h = 1.15
    depth = 0.18
    z_top = z_bot + h
    z0 = z_floor - 0.015

    for sx in (-0.88, 0.88):
        utils.add_box(
            bm, cx + sx - 0.055, cx + sx + 0.055,
            y_front + depth - 0.04, y_front + depth + 0.07,
            z0, z_top - 0.10, mat_idx=m_dark
        )
        utils.add_box(
            bm, cx + sx - 0.035, cx + sx + 0.035,
            y_front + depth + 0.04, 36.94,
            z_bot + 0.45, z_bot + 0.53, mat_idx=m_dark
        )

    utils.add_box(bm, cx - hw, cx + hw, y_front, y_front + depth, z_bot, z_top, mat_idx=m_dark)

    fy0 = y_front - 0.025
    fy1 = y_front + 0.02
    utils.add_box(bm, cx - 1.05, cx - 0.25, fy0, fy1, z_top - 0.28, z_top - 0.12, mat_idx=m_orange)
    utils.add_box(bm, cx + 0.25, cx + 1.05, fy0, fy1, z_top - 0.28, z_top - 0.12, mat_idx=m_blue)
    utils.add_box(bm, cx - 0.22, cx + 0.22, fy0, fy1, z_top - 0.30, z_top - 0.10, mat_idx=m_emit)
    utils.add_box(bm, cx - 0.90, cx - 0.40, fy0, fy1, z_bot + 0.24, z_bot + 0.70, mat_idx=m_warm)
    utils.add_box(bm, cx + 0.40, cx + 0.90, fy0, fy1, z_bot + 0.24, z_bot + 0.70, mat_idx=m_warm)
    utils.add_box(bm, cx - 0.14, cx + 0.14, fy0, fy1, z_bot + 0.18, z_bot + 0.42, mat_idx=m_warm)


# ---------------------------------------------------------------------------
# Main Zone Builder
# ---------------------------------------------------------------------------

def build(collection, root_parent, mats: dict) -> list:
    """Populate interior life for Bloco Esportivo (Pool Hall + Covered Upper Court)."""
    mat_list, idx = vida_assets.ensure_life_materials(mats)

    zone_empty = utils.create_empty(
        "Zona_Vida_Esporte",
        collection,
        parent=root_parent,
        props={
            "ceu_zone": "vida_esporte",
            "ceu_label": "Vida Esportiva (Piscina & Quadra)",
        },
    )

    bm_equip = bmesh.new()
    bm_people = bmesh.new()

    m_skin = (idx["M_Skin_Light"], idx["M_Skin_Medium"], idx["M_Skin_Dark"])
    m_hair = idx["M_Hair_Dark"]
    m_orange = idx["M_Cloth_Orange"]
    m_blue = idx["M_Cloth_Blue"]
    m_teal = idx["M_Cloth_Teal"]
    m_yellow = idx["M_Cloth_Yellow"]
    m_coral = idx["M_Cloth_Coral"]
    m_navy = idx["M_Cloth_Navy"]
    m_white = idx["M_Cloth_White"]
    m_wood = idx["M_Wood_Warm"]
    m_dark = idx["M_Dark_Metal"]
    m_warm_lamp = idx["M_Lamp_Interior_Warm"]
    m_emit_lamp = idx["M_Lamp_Emissive"]

    # ==========================================================================
    # 1. PISCINA TERREA (Deck Z = 0.15, Water Z = 0.08)
    # ==========================================================================
    z_deck = 0.15
    z_water = 0.08

    _add_lifeguard_chair(bm_equip, 49.40, 22.80, z_deck, yaw=math.pi * 0.5, idx=idx)
    _add_person(
        bm_people, 49.40, 22.80, z_deck + 1.27, yaw=math.pi * 0.5, pose="sit", scale=0.98,
        skin_idx=m_skin[1], hair_idx=m_hair, shirt_idx=idx["M_Play_Red"],
        pants_idx=m_navy, shoes_idx=m_white,
    )

    _add_kickboard_rack(bm_equip, 32.80, 15.00, z_deck, yaw=-math.pi * 0.5, idx=idx)

    _add_bench_slatted(bm_equip, 50.80, 13.60, z_deck, yaw=math.pi * 0.5,
                       length=2.2, wood_idx=m_wood, metal_idx=m_dark)
    _add_bench_slatted(bm_equip, 50.80, 28.00, z_deck, yaw=math.pi * 0.5,
                       length=2.2, wood_idx=m_wood, metal_idx=m_dark)
    _add_bench_slatted(bm_equip, 50.10, 9.25, z_deck, yaw=0.0,
                       length=2.0, wood_idx=m_wood, metal_idx=m_dark)
    _add_bench_slatted(bm_equip, 32.60, 25.40, z_deck, yaw=-math.pi * 0.5,
                       length=2.2, wood_idx=m_wood, metal_idx=m_dark)

    swimmers = [
        (36.76, 16.50, 0.0, 0.98, m_skin[0], m_coral, m_navy),
        (39.28, 26.80, math.pi, 1.00, m_skin[2], m_blue, m_navy),
        (41.80, 20.40, 0.0, 0.96, m_skin[1], m_teal, m_blue),
        (44.32, 30.20, math.pi, 0.98, m_skin[0], m_yellow, m_navy),
        (46.84, 14.20, 0.0, 0.95, m_skin[2], m_orange, m_navy),
    ]
    for sx, sy, syaw, sscale, sk, sh, pt in swimmers:
        _add_person(
            bm_people, sx, sy, z_water, yaw=syaw, pose="swim", scale=sscale,
            skin_idx=sk, hair_idx=m_hair, shirt_idx=sh, pants_idx=pt, shoes_idx=sk,
        )

    _add_person(
        bm_people, 34.35, 10.75, z_deck, yaw=-0.85, pose="sport", scale=1.00,
        skin_idx=m_skin[1], hair_idx=m_hair, shirt_idx=m_teal, pants_idx=m_navy, shoes_idx=m_white,
    )
    _add_person(
        bm_people, 34.85, 9.65, z_deck, yaw=0.30, pose="stand", scale=0.92,
        skin_idx=m_skin[0], hair_idx=m_hair, shirt_idx=m_yellow, pants_idx=m_blue, shoes_idx=m_skin[0],
    )
    _add_person(
        bm_people, 33.70, 9.85, z_deck, yaw=-0.45, pose="walk", scale=0.94,
        skin_idx=m_skin[2], hair_idx=m_hair, shirt_idx=m_coral, pants_idx=m_navy, shoes_idx=m_skin[2],
    )

    for y0_s, y1_s in ((10.4, 14.6), (16.6, 21.8), (23.8, 29.0), (31.0, 35.4)):
        for x0_s, x1_s in ((33.25, 33.48), (39.18, 39.38), (44.22, 44.42), (50.12, 50.35)):
            vida_assets.add_emissive_fixture(
                bm_equip, x0_s, x1_s, y0_s, y1_s, z_ceiling=3.22, thick=0.05, mat_idx=m_warm_lamp
            )

    # ==========================================================================
    # 2. QUADRA COBERTA SUPERIOR (Court Z = 3.54, Perimeter Slab Z = 3.50)
    # ==========================================================================
    z_slab = 3.50
    z_court = 3.54

    spec_shirts = (m_yellow, m_coral, m_teal, m_white, m_blue, m_orange)
    spec_pants = (m_navy, m_blue, m_navy)
    spectator_idx = 0
    for y_b0, y_b1 in ((16.20, 22.10), (23.50, 29.40)):
        t_xs, t_zs = _add_bleachers_3tier(
            bm_equip, x_back=31.58, y0=y_b0, y1=y_b1, z_floor=z_slab, facing_sign_x=1, idx=idx
        )
        for t_i in range(3):
            x_seat = t_xs[t_i] - (0.02 if t_i == 2 else 0.0)
            for s_y in (y_b0 + 1.65, y_b1 - 1.65):
                y_pos = s_y + (0.45 if t_i == 1 else (-0.20 if t_i == 2 else 0.0))
                _add_person(
                    bm_people, x_seat, y_pos, t_zs[t_i], yaw=-math.pi * 0.5, pose="sit", scale=0.92,
                    skin_idx=m_skin[spectator_idx % 3],
                    hair_idx=m_hair,
                    shirt_idx=spec_shirts[spectator_idx % len(spec_shirts)],
                    pants_idx=spec_pants[spectator_idx % len(spec_pants)],
                    shoes_idx=m_dark,
                )
                spectator_idx += 1

    _add_bench_slatted(bm_equip, 51.20, 18.20, z_slab, yaw=math.pi * 0.5,
                       length=2.4, wood_idx=m_wood, metal_idx=m_dark)
    _add_bench_slatted(bm_equip, 51.20, 27.40, z_slab, yaw=math.pi * 0.5,
                       length=2.4, wood_idx=m_wood, metal_idx=m_dark)
    _add_ball_cart(bm_equip, 51.15, 22.80, z_slab, idx=idx)

    _add_person(
        bm_people, 51.22, 18.20, z_slab, yaw=math.pi * 0.5, pose="sit", scale=0.95,
        skin_idx=m_skin[0], hair_idx=m_hair, shirt_idx=m_orange, pants_idx=m_navy, shoes_idx=m_white,
    )
    _add_person(
        bm_people, 51.22, 27.40, z_slab, yaw=math.pi * 0.5, pose="sit", scale=0.95,
        skin_idx=m_skin[2], hair_idx=m_hair, shirt_idx=m_blue, pants_idx=m_white, shoes_idx=m_dark,
    )
    _add_person(
        bm_people, 50.85, 16.30, z_slab, yaw=1.45, pose="stand", scale=0.98,
        skin_idx=m_skin[1], hair_idx=m_hair, shirt_idx=m_teal, pants_idx=m_navy, shoes_idx=m_dark,
    )
    _add_person(
        bm_people, 50.85, 29.30, z_slab, yaw=1.70, pose="sport", scale=0.98,
        skin_idx=m_skin[0], hair_idx=m_hair, shirt_idx=m_navy, pants_idx=m_navy, shoes_idx=m_white,
    )

    _add_scoreboard(bm_equip, cx=34.80, y_front=36.38, z_bot=6.75, z_floor=z_slab, idx=idx)

    players_orange = [
        (36.50, 16.50, 0.40, 0.98, m_skin[0]),
        (40.80, 19.20, 0.10, 1.00, m_skin[2]),
        (46.20, 23.80, -0.50, 0.97, m_skin[1]),
        (39.20, 28.50, 0.20, 0.98, m_skin[0]),
    ]
    for px, py, pyaw, pscale, sk in players_orange:
        _add_person(
            bm_people, px, py, z_court, yaw=pyaw, pose="sport", scale=pscale,
            skin_idx=sk, hair_idx=m_hair, shirt_idx=m_orange, pants_idx=m_navy, shoes_idx=m_white,
        )

    players_blue = [
        (37.80, 17.80, 2.80, 0.97, m_skin[1]),
        (42.60, 21.80, -2.90, 0.99, m_skin[0]),
        (45.00, 26.20, -2.50, 0.98, m_skin[2]),
        (41.50, 31.20, 3.10, 0.96, m_skin[1]),
    ]
    for px, py, pyaw, pscale, sk in players_blue:
        _add_person(
            bm_people, px, py, z_court, yaw=pyaw, pose="sport", scale=pscale,
            skin_idx=sk, hair_idx=m_hair, shirt_idx=m_blue, pants_idx=m_white, shoes_idx=m_dark,
        )

    _add_ball(bm_equip, 41.40, 20.40, z_court + 0.12 - 0.015, 0.12, m_orange)

    _add_person(
        bm_people, 35.10, 22.80, z_court, yaw=-1.35, pose="walk", scale=0.98,
        skin_idx=m_skin[2], hair_idx=m_hair, shirt_idx=m_yellow, pants_idx=m_navy, shoes_idx=m_dark,
    )

    for ty in (15.60, 22.80, 30.00):
        for lx0, lx1 in ((34.20, 39.40), (44.20, 49.40)):
            utils.add_box(
                bm_equip, lx0, lx1, ty - 0.055, ty + 0.055, 9.73, 9.80, mat_idx=m_emit_lamp
            )

    # ==========================================================================
    # FINALIZE MERGED OBJECTS
    # ==========================================================================
    objs = []
    for bm, name in (
        (bm_equip, "SM_Vida_Esporte_Equipamentos"),
        (bm_people, "SM_Vida_Esporte_Pessoas"),
    ):
        ob = utils.finalize_bmesh(
            bm, name, collection, mat_list, parent=zone_empty, uv_scale=2.0
        )
        if ob is not None:
            objs.append(ob)

    return objs
