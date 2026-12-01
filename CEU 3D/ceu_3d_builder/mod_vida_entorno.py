"""External plaza life, urban equipment, CEMEI playground, courtyard pergolas, and animated outdoor court."""

import math
import bmesh
from mathutils import Matrix, Vector

import spec
import utils
import vida_assets


# ---------------------------------------------------------------------------
# Private prop & architectural helpers
# ---------------------------------------------------------------------------

def _add_tilted_box_local(bm, cx: float, cy: float, cz: float,
                          dx: float, dy: float, dz: float,
                          yaw: float = 0.0, pitch: float = 0.0,
                          mat_idx: int = 0, uv_scale: float = 3.0):
    """Build an oriented box rotated by pitch (around local X) then yaw (around world Z)."""
    hx, hy, hz = 0.5 * abs(dx), 0.5 * abs(dy), 0.5 * abs(dz)
    cp, sp = math.cos(pitch), math.sin(pitch)
    cyw, syw = math.cos(yaw), math.sin(yaw)

    def xform(lx, ly, lz):
        # Pitch around local X (positive pitch tilts local +Y downward toward -Z)
        py = ly * cp + lz * sp
        pz = -ly * sp + lz * cp
        wx = cx + lx * cyw - py * syw
        wy = cy + lx * syw + py * cyw
        wz = cz + pz
        return (wx, wy, wz)

    bot = [xform(-hx, -hy, -hz), xform(hx, -hy, -hz), xform(hx, hy, -hz), xform(-hx, hy, -hz)]
    top = [xform(-hx, -hy, hz), xform(hx, -hy, hz), xform(hx, hy, hz), xform(-hx, hy, hz)]
    return utils.add_quad_prism(bm, bot, top, mat_idx=mat_idx, uv_scale=uv_scale)


def _add_wheel(bm, cx: float, cy: float, cz: float,
               radius: float, width: float, yaw: float,
               segs: int, mat_idx: int):
    """Build a closed octagonal/polygonal bicycle wheel standing vertically along local Y."""
    ca, sa = math.cos(yaw), math.sin(yaw)
    hw = 0.5 * width
    left_pts = []
    right_pts = []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        ly = radius * math.cos(ang)
        lz = radius * math.sin(ang)
        left_pts.append((cx - hw * ca - ly * sa, cy - hw * sa + ly * ca, cz + lz))
        right_pts.append((cx + hw * ca - ly * sa, cy + hw * sa + ly * ca, cz + lz))

    uv_layer = utils._ensure_uv_layer(bm)
    vl = [bm.verts.new(p) for p in left_pts]
    vr = [bm.verts.new(p) for p in right_pts]
    faces = []
    for i in range(segs):
        ni = (i + 1) % segs
        f = bm.faces.new((vl[i], vl[ni], vr[ni], vr[i]))
        f.material_index = mat_idx
        f.normal_update()
        utils._box_uv_face(f, uv_layer, 2.0)
        faces.append(f)

    fl = bm.faces.new(list(reversed(vl)))
    fr = bm.faces.new(vr)
    for fc in (fl, fr):
        fc.material_index = mat_idx
        fc.normal_update()
        utils._box_uv_face(fc, uv_layer, 2.0)
        faces.append(fc)

    if segs > 4:
        res = bmesh.ops.triangulate(bm, faces=[fl, fr])
        for tf in res.get("faces", []):
            tf.material_index = mat_idx
            tf.normal_update()
            utils._box_uv_face(tf, uv_layer, 2.0)
    bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if f in faces or f.is_valid and f.material_index == mat_idx])


def _add_flagpole(bm, cx: float, cy: float, scheme: str, idx: dict):
    """Build a tapered architectural flagpole (Z=0..8.5) with waving multi-color flag."""
    c_idx = idx["M_Concrete"]
    m_idx = idx["M_Chrome_Metal"]
    fin_idx = idx["M_Play_Yellow"]

    # Concrete footing + tapered steel mast
    utils.add_cylinder(bm, cx, cy, -0.02, 0.26, radius=0.18, segs=12, mat_idx=c_idx, uv_scale=2.0)
    utils.add_cylinder(bm, cx, cy, 0.22, 5.02, radius=0.062, segs=10, mat_idx=m_idx, uv_scale=2.0)
    utils.add_cylinder(bm, cx, cy, 4.95, 8.46, radius=0.044, segs=10, mat_idx=m_idx, uv_scale=2.0)
    utils.add_cylinder(bm, cx, cy, 8.42, 8.56, radius=0.068, segs=10, mat_idx=fin_idx, uv_scale=1.5)

    # 3-segment waving flag ribbon streaming toward +X/+Y (stays well clear of neighbor pole at +1.5 m)
    z_bot, z_top = 6.95, 7.82
    pts = [
        (cx - 0.01, cy),
        (cx + 0.38, cy + 0.14),
        (cx + 0.78, cy + 0.02),
        (cx + 1.14, cy + 0.16),
    ]

    if scheme == "brasil":
        base_mat = idx["M_Leaf_Shrub"]
        mid_mat = idx["M_Play_Yellow"]
        cen_mat = idx["M_Cloth_Blue"]
    elif scheme == "sp":
        base_mat = idx["M_Cloth_White"]
        mid_mat = idx["M_Dark_Metal"]
        cen_mat = idx["M_Play_Red"]
    else:
        base_mat = idx["M_Cloth_Orange"]
        mid_mat = idx["M_Cloth_Blue"]
        cen_mat = idx["M_Cloth_White"]

    for si in range(3):
        p0, p1 = pts[si], pts[si + 1]
        vida_assets.add_oriented_slab_tilt(
            bm, p0, p1, width=0.024, z0=z_bot, z1=z_bot + 0.02 * (si % 2),
            thick=(z_top - z_bot), mat_idx=base_mat, uv_scale=1.5
        )

    # Stepped thicker accent band/canton (>= 0.008 m proud on each face -> zero z-fighting)
    if scheme == "brasil":
        vida_assets.add_oriented_slab_tilt(
            bm, (cx + 0.22, cy + 0.08), (cx + 0.92, cy + 0.07),
            width=0.042, z0=z_bot + 0.16, z1=z_bot + 0.18,
            thick=0.54, mat_idx=mid_mat, uv_scale=1.5
        )
        vida_assets.add_oriented_slab_tilt(
            bm, (cx + 0.42, cy + 0.12), (cx + 0.72, cy + 0.05),
            width=0.058, z0=z_bot + 0.28, z1=z_bot + 0.29,
            thick=0.30, mat_idx=cen_mat, uv_scale=1.5
        )
    elif scheme == "sp":
        for bz in (z_bot + 0.14, z_bot + 0.56):
            vida_assets.add_oriented_slab_tilt(
                bm, (cx + 0.02, cy + 0.01), (cx + 1.12, cy + 0.15),
                width=0.040, z0=bz, z1=bz + 0.01,
                thick=0.14, mat_idx=mid_mat, uv_scale=1.5
            )
        vida_assets.add_oriented_slab_tilt(
            bm, (cx + 0.02, cy + 0.01), (cx + 0.40, cy + 0.14),
            width=0.056, z0=z_bot + 0.46, z1=z_bot + 0.48,
            thick=0.36, mat_idx=cen_mat, uv_scale=1.5
        )
    else:
        vida_assets.add_oriented_slab_tilt(
            bm, (cx + 0.48, cy + 0.10), (cx + 1.12, cy + 0.15),
            width=0.040, z0=z_bot + 0.02, z1=z_bot + 0.04,
            thick=0.82, mat_idx=mid_mat, uv_scale=1.5
        )
        vida_assets.add_oriented_slab_tilt(
            bm, (cx + 0.34, cy + 0.12), (cx + 0.60, cy + 0.07),
            width=0.056, z0=z_bot + 0.26, z1=z_bot + 0.27,
            thick=0.34, mat_idx=cen_mat, uv_scale=1.5
        )


def _add_bike_rack_unit(bm, cx: float, cy: float, z_ground: float, metal_idx: int):
    """Build an inverted-U bicycle rack hoop anchored into the plaza (tall enough to clear handlebars)."""
    z0 = z_ground - 0.015
    for sy in (-0.32, 0.32):
        utils.add_cylinder(bm, cx, cy + sy, z0, z_ground + 0.84, radius=0.024, segs=8,
                           mat_idx=metal_idx, uv_scale=1.5)
    vida_assets.add_oriented_box(
        bm, cx, cy, 0.042, 0.68, z_ground + 0.80, z_ground + 0.85,
        yaw=0.0, mat_idx=metal_idx, uv_scale=1.5
    )


def _add_bicycle(bm, cx: float, cy: float, z_ground: float, yaw: float,
                 frame_idx: int, tire_idx: int, chrome_idx: int):
    """Build a crisp low-poly bicycle parked vertically (~120 tris, zero z-fighting)."""
    wheel_r = 0.30
    wz = z_ground + wheel_r - 0.015  # Bottom penetrates ground by 0.015 m
    ca, sa = math.cos(yaw), math.sin(yaw)

    def loc(lx, ly):
        return (cx + lx * ca - ly * sa, cy + lx * sa + ly * ca)

    rx, ry = loc(0.0, -0.50)
    fx, fy = loc(0.0, 0.50)
    _add_wheel(bm, rx, ry, wz, wheel_r, 0.056, yaw, segs=8, mat_idx=tire_idx)
    _add_wheel(bm, fx, fy, wz, wheel_r, 0.056, yaw, segs=8, mat_idx=tire_idx)

    # Hubs & bottom bracket (distinct widths >= 0.012 m step from wheels & tubes)
    vida_assets.add_oriented_box(bm, rx, ry, 0.096, 0.034, wz - 0.017, wz + 0.017, yaw=yaw, mat_idx=chrome_idx)
    vida_assets.add_oriented_box(bm, fx, fy, 0.096, 0.034, wz - 0.017, wz + 0.017, yaw=yaw, mat_idx=chrome_idx)

    sx, sy = loc(0.0, -0.14)
    hx, hy = loc(0.0, 0.34)
    vida_assets.add_oriented_box(bm, sx, sy, 0.072, 0.056, wz - 0.016, wz + 0.040, yaw=yaw, mat_idx=chrome_idx)

    # Frame tubes (0.022 m thick, >= 0.010 m step from 0.044 seat tube / 0.056 crank)
    vida_assets.add_oriented_slab_tilt(bm, (rx, ry), (sx, sy), width=0.022, z0=wz - 0.004, z1=wz + 0.016, thick=0.022, mat_idx=frame_idx)
    vida_assets.add_oriented_slab_tilt(bm, (sx, sy), (hx, hy), width=0.022, z0=wz + 0.028, z1=wz + 0.36, thick=0.022, mat_idx=frame_idx)
    vida_assets.add_oriented_box(bm, sx, sy, 0.044, 0.044, wz - 0.006, wz + 0.44, yaw=yaw, mat_idx=frame_idx)
    vida_assets.add_oriented_slab_tilt(bm, (sx, sy), (hx, hy), width=0.022, z0=wz + 0.39, z1=wz + 0.415, thick=0.022, mat_idx=frame_idx)
    # Fork straddles wheel (0.082 > 0.056 by 0.013 m per side) + head tube (0.048)
    vida_assets.add_oriented_slab_tilt(bm, (fx, fy), (hx, hy), width=0.082, z0=wz - 0.005, z1=wz + 0.36, thick=0.036, mat_idx=frame_idx)
    vida_assets.add_oriented_box(bm, hx, hy, 0.048, 0.048, wz + 0.33, wz + 0.47, yaw=yaw, mat_idx=frame_idx)

    # Handlebar + saddle (handlebar at Z=0.735..0.770 stays clear of 0.80..0.85 rack bar)
    vida_assets.add_oriented_box(bm, hx, hy, 0.42, 0.030, wz + 0.45, wz + 0.485, yaw=yaw, mat_idx=chrome_idx)
    sdx, sdy = loc(0.0, -0.16)
    vida_assets.add_oriented_box(bm, sdx, sdy, 0.13, 0.24, wz + 0.43, wz + 0.49, yaw=yaw, mat_idx=tire_idx)


def _add_bench_slatted_clean(bm, x: float, y: float, z_ground: float, yaw: float = 0.0,
                             length: float = 2.1, wood_idx: int = 0, metal_idx: int = 0):
    """Build a slatted bench with >= 0.015 m member offsets (zero coplanar overlaps)."""
    z0 = z_ground - 0.015
    for lx in (-0.38 * length, 0.38 * length):
        px, py = vida_assets._rot_xy(x, y, lx, 0.0, yaw)
        vida_assets.add_oriented_box(bm, px, py, 0.09, 0.48, z0, z_ground + 0.44, yaw=yaw, mat_idx=metal_idx)
    vida_assets.add_oriented_box(bm, x, y, length, 0.54, z_ground + 0.415, z_ground + 0.49, yaw=yaw, mat_idx=wood_idx)
    bx, by = vida_assets._rot_xy(x, y, 0.0, -0.22, yaw)
    vida_assets.add_oriented_box(bm, bx, by, length, 0.055, z_ground + 0.53, z_ground + 0.82, yaw=yaw, mat_idx=wood_idx)
    for lx in (-0.38 * length, 0.38 * length):
        px, py = vida_assets._rot_xy(x, y, lx, -0.22, yaw)
        vida_assets.add_oriented_box(bm, px, py, 0.09, 0.09, z_ground + 0.46, z_ground + 0.84, yaw=yaw, mat_idx=metal_idx)


def _add_person_clean(bm, x: float, y: float, z_ground: float, yaw: float = 0.0,
                      pose: str = "stand", scale: float = 1.0,
                      skin_idx: int = 0, hair_idx: int = 0, shirt_idx: int = 0,
                      pants_idx: int = 0, shoes_idx: int = 0):
    """Add a stylized low-poly human with >= 0.015 m member clearances (zero z-fighting/back-to-back)."""
    s = scale
    zf = z_ground - 0.015 * s
    z_ankle = z_ground + 0.04 * s

    if pose == "sit":
        seat_z = z_ground + 0.45 * s
        for side in (-1.0, 1.0):
            kx, ky = vida_assets._rot_xy(x, y, side * 0.075 * s, 0.185 * s, yaw)
            vida_assets.add_oriented_box(bm, kx, ky, 0.085 * s, 0.115 * s, z_ankle, seat_z + 0.025 * s,
                                         yaw=yaw, mat_idx=pants_idx)
            vida_assets.add_oriented_box(bm, kx, ky, 0.110 * s, 0.185 * s, zf, z_ground + 0.075 * s,
                                         yaw=yaw, mat_idx=shoes_idx)
        tx, ty = vida_assets._rot_xy(x, y, 0.0, 0.015 * s, yaw)
        vida_assets.add_oriented_box(bm, tx, ty, 0.33 * s, 0.36 * s, seat_z - 0.070 * s, seat_z + 0.14 * s,
                                     yaw=yaw, mat_idx=pants_idx)
        bx, by = vida_assets._rot_xy(x, y, 0.0, -0.070 * s, yaw)
        vida_assets.add_oriented_box(bm, bx, by, 0.40 * s, 0.23 * s, seat_z + 0.10 * s, seat_z + 0.60 * s,
                                     yaw=yaw, mat_idx=shirt_idx)
        for side in (-1.0, 1.0):
            ax, ay = vida_assets._rot_xy(x, y, side * 0.225 * s, 0.01 * s, yaw)
            vida_assets.add_oriented_box(bm, ax, ay, 0.090 * s, 0.24 * s, seat_z + 0.22 * s, seat_z + 0.46 * s,
                                         yaw=yaw, mat_idx=shirt_idx)
        vida_assets.add_oriented_box(bm, bx, by, 0.18 * s, 0.19 * s, seat_z + 0.57 * s, seat_z + 0.81 * s,
                                     yaw=yaw, mat_idx=skin_idx)
        vida_assets.add_oriented_box(bm, bx, by, 0.21 * s, 0.22 * s, seat_z + 0.74 * s, seat_z + 0.85 * s,
                                     yaw=yaw, mat_idx=hair_idx)
        return

    stride = 0.14 * s if pose == "walk" else (0.18 * s if pose == "sport" else 0.0)
    hip_z = z_ground + 0.84 * s
    sh_z = z_ground + 1.41 * s
    head_top = z_ground + 1.70 * s

    for side in (-1.0, 1.0):
        fy = side * stride
        lx, ly = vida_assets._rot_xy(x, y, side * 0.100 * s, fy, yaw)
        vida_assets.add_oriented_box(bm, lx, ly, 0.110 * s, 0.130 * s, z_ankle, hip_z + 0.03 * s,
                                     yaw=yaw, mat_idx=pants_idx)
        vida_assets.add_oriented_box(bm, lx, ly, 0.150 * s, 0.220 * s, zf, z_ground + 0.085 * s,
                                     yaw=yaw, mat_idx=shoes_idx)

    vida_assets.add_oriented_box(bm, x, y, 0.40 * s, 0.22 * s, hip_z - 0.025 * s, sh_z + 0.02 * s,
                                 yaw=yaw, mat_idx=shirt_idx)

    for side in (-1.0, 1.0):
        arm_z0 = z_ground + (1.10 if (pose == "sport" and side > 0) else 0.78) * s
        arm_z1 = z_ground + (1.56 if (pose == "sport" and side > 0) else 1.38) * s
        arm_y = (-side * 0.12 * s) if stride > 0 else (0.08 * s if pose == "sport" else 0.0)
        ax, ay = vida_assets._rot_xy(x, y, side * 0.225 * s, arm_y, yaw)
        vida_assets.add_oriented_box(bm, ax, ay, 0.090 * s, 0.105 * s, arm_z0, arm_z1, yaw=yaw, mat_idx=shirt_idx)
        vida_assets.add_oriented_box(bm, ax, ay, 0.065 * s, 0.075 * s, arm_z0 - 0.10 * s, arm_z0 + 0.025 * s,
                                     yaw=yaw, mat_idx=skin_idx)

    vida_assets.add_oriented_box(bm, x, y, 0.18 * s, 0.19 * s, sh_z - 0.025 * s, head_top - 0.03 * s,
                                 yaw=yaw, mat_idx=skin_idx)
    vida_assets.add_oriented_box(bm, x, y, 0.21 * s, 0.22 * s, head_top - 0.095 * s, head_top + 0.025 * s,
                                 yaw=yaw, mat_idx=hair_idx)


def _add_bins_pair(bm, cx: float, cy: float, z_ground: float, yaw: float,
                   bin_a_idx: int, bin_b_idx: int, metal_idx: int):
    """Build a pair of color-coded selective recycling bins on a steel mount."""
    ca, sa = math.cos(yaw), math.sin(yaw)
    z0 = z_ground - 0.015
    vida_assets.add_oriented_box(bm, cx, cy, 0.96, 0.14, z0, z_ground + 0.06, yaw=yaw, mat_idx=metal_idx)
    for ox, b_idx in ((-0.26, bin_a_idx), (0.26, bin_b_idx)):
        bx = cx + ox * ca
        by = cy + ox * sa
        vida_assets.add_oriented_box(bm, bx, by, 0.06, 0.06, z_ground + 0.04, z_ground + 0.84, yaw=yaw, mat_idx=metal_idx)
        vida_assets.add_oriented_box(bm, bx, by, 0.32, 0.32, z_ground + 0.22, z_ground + 0.76, yaw=yaw, mat_idx=b_idx)
        vida_assets.add_oriented_box(bm, bx, by, 0.36, 0.36, z_ground + 0.75, z_ground + 0.83, yaw=yaw, mat_idx=metal_idx)


def _add_drinking_fountain(bm, cx: float, cy: float, z_ground: float, yaw: float,
                           chrome_idx: int, dark_idx: int):
    """Build a dual-height accessible drinking fountain."""
    ca, sa = math.cos(yaw), math.sin(yaw)
    z0 = z_ground - 0.015
    vida_assets.add_oriented_box(bm, cx, cy, 0.28, 0.28, z0, z_ground + 0.92, yaw=yaw, mat_idx=dark_idx)
    utils.add_cylinder(bm, cx, cy, z_ground + 0.90, z_ground + 0.99, radius=0.17, segs=10, mat_idx=chrome_idx)
    ax, ay = cx + 0.24 * ca, cy + 0.24 * sa
    vida_assets.add_oriented_box(bm, ax, ay, 0.36, 0.16, z_ground + 0.62, z_ground + 0.70, yaw=yaw, mat_idx=dark_idx)
    bx, by = cx + 0.35 * ca, cy + 0.35 * sa
    utils.add_cylinder(bm, bx, by, z_ground + 0.68, z_ground + 0.77, radius=0.15, segs=10, mat_idx=chrome_idx)


def _add_pergola(bm, cx: float, cy: float, z_ground: float, length: float, depth: float,
                 wood_idx: int, metal_idx: int):
    """Build a light steel-and-timber courtyard pergola with non-coplanar joints."""
    z0 = z_ground - 0.015
    hx = 0.5 * length - 0.35
    hy = 0.5 * depth - 0.12
    for sx in (-hx, hx):
        for sy in (-hy, hy):
            utils.add_box(bm, cx + sx - 0.08, cx + sx + 0.08, cy + sy - 0.08, cy + sy + 0.08,
                          z0, z_ground + 2.86, mat_idx=metal_idx, uv_scale=2.0)
    # 2 longitudinal steel edge beams (narrower in Y than 0.16 posts -> 0.02 m reveal)
    for sy in (-hy, hy):
        utils.add_box(bm, cx - 0.5 * length, cx + 0.5 * length, cy + sy - 0.06, cy + sy + 0.06,
                      z_ground + 2.68, z_ground + 2.88, mat_idx=metal_idx, uv_scale=2.0)
    # 7 warm timber rafters resting atop beams (Z = 2.82 .. 2.98 overlaps beams cleanly)
    n_rafters = 7
    for ri in range(n_rafters):
        rx = cx - 0.5 * length + 0.22 + ri * ((length - 0.44) / (n_rafters - 1))
        utils.add_box(bm, rx - 0.04, rx + 0.04, cy - 0.5 * depth - 0.08, cy + 0.5 * depth + 0.08,
                      z_ground + 2.82, z_ground + 2.98, mat_idx=wood_idx, uv_scale=2.0)


def _add_playground(bm, z_mat: float, idx: dict):
    """Build CEMEI children's playground (rubber mat, tower+slide, swing, seesaw, spring riders)."""
    rub_i = idx["M_Play_Rubber"]
    red_i = idx["M_Play_Red"]
    yel_i = idx["M_Play_Yellow"]
    blu_i = idx["M_Play_Blue"]
    wood_i = idx["M_Wood_Warm"]
    met_i = idx["M_Dark_Metal"]
    chr_i = idx["M_Chrome_Metal"]

    # 1. Monolithic L-shaped safety rubber mat (X in [-38.8,-24.6], Y in [-33.85,-26.8])
    # Clear of SW Forecourt Lawn (Y<=-34.0), SW CEMEI Lawn (X<=-28.0, Y>=-31.5),
    # Terracotta cross-walk (X>=-24.0), bike rack (X>=-24.15), and CEMEI steps (X>=-20.5).
    mat_poly = [
        (-38.80, -33.85),
        (-24.60, -33.85),
        (-24.60, -26.80),
        (-27.80, -26.80),
        (-27.80, -31.65),
        (-38.80, -31.65),
    ]
    utils.add_prism_xy(bm, mat_poly, -0.015, z_mat, mat_idx=rub_i, uv_scale=3.0)

    z0 = z_mat - 0.015

    # 2. Play Tower (Casinha/Torre) + Slide at (-26.20, -28.25)
    tcx, tcy = -26.20, -28.25
    for sx in (-0.56, 0.56):
        for sy in (-0.56, 0.56):
            utils.add_box(bm, tcx + sx - 0.055, tcx + sx + 0.055,
                          tcy + sy - 0.055, tcy + sy + 0.055,
                          z0, z_mat + 2.38, mat_idx=wood_i, uv_scale=2.0)
    # Platform deck (inset 0.02 m inside outer post faces -> zero flush seams)
    utils.add_box(bm, tcx - 0.595, tcx + 0.595, tcy - 0.595, tcy + 0.595,
                  z_mat + 1.12, z_mat + 1.22, mat_idx=yel_i, uv_scale=2.0)
    # Side guardrails (West & East)
    for sx in (-0.56, 0.56):
        utils.add_box(bm, tcx + sx - 0.025, tcx + sx + 0.025, tcy - 0.53, tcy + 0.53,
                      z_mat + 1.52, z_mat + 1.58, mat_idx=blu_i, uv_scale=2.0)
        utils.add_box(bm, tcx + sx - 0.025, tcx + sx + 0.025, tcy - 0.53, tcy + 0.53,
                      z_mat + 1.84, z_mat + 1.90, mat_idx=blu_i, uv_scale=2.0)
    # Pitched gable roof (2 tilted slabs overlapping at ridge)
    vida_assets.add_oriented_slab_tilt(
        bm, (tcx - 0.76, tcy), (tcx + 0.04, tcy), width=1.44,
        z0=z_mat + 2.24, z1=z_mat + 2.66, thick=0.07, mat_idx=red_i, uv_scale=2.0
    )
    vida_assets.add_oriented_slab_tilt(
        bm, (tcx + 0.76, tcy), (tcx - 0.04, tcy), width=1.44,
        z0=z_mat + 2.24, z1=z_mat + 2.66, thick=0.07, mat_idx=red_i, uv_scale=2.0
    )
    # Access ladder on +Y side
    for sx in (-0.26, 0.26):
        vida_assets.add_oriented_slab_tilt(
            bm, (tcx + sx, tcy + 0.88), (tcx + sx, tcy + 0.54), width=0.05,
            z0=z0, z1=z_mat + 1.16, thick=0.05, mat_idx=met_i, uv_scale=2.0
        )
    for ri in range(4):
        frac = (ri + 1) / 5.0
        ry = tcy + 0.88 - frac * 0.34
        rz = z_mat + frac * 1.15
        utils.add_box(bm, tcx - 0.25, tcx + 0.25, ry - 0.02, ry + 0.02,
                      rz - 0.02, rz + 0.02, mat_idx=yel_i, uv_scale=1.5)
    # Inclined slide descending along -Y (Y = -28.80 -> -30.75)
    vida_assets.add_oriented_slab_tilt(
        bm, (tcx, tcy - 0.54), (tcx, tcy - 2.48), width=0.52,
        z0=z_mat + 1.15, z1=z_mat + 0.05, thick=0.07, mat_idx=red_i, uv_scale=2.0
    )
    for sx in (-0.275, 0.275):
        vida_assets.add_oriented_slab_tilt(
            bm, (tcx + sx, tcy - 0.52), (tcx + sx, tcy - 2.48), width=0.06,
            z0=z_mat + 1.22, z1=z_mat + 0.12, thick=0.14, mat_idx=yel_i, uv_scale=2.0
        )
    # Slide run-out foot anchored into mat
    utils.add_box(bm, tcx - 0.30, tcx + 0.30, tcy - 2.52, tcy - 2.38,
                  z0, z_mat + 0.09, mat_idx=red_i, uv_scale=1.5)

    # 3. Double A-frame Swing at (-26.20, -32.45)
    scx, scy = -26.20, -32.45
    for ax in (scx - 1.18, scx + 1.18):
        for sy in (-0.68, 0.68):
            vida_assets.add_oriented_slab_tilt(
                bm, (ax, scy + sy), (ax, scy + sy * 0.04), width=0.07,
                z0=z0, z1=z_mat + 2.16, thick=0.07, mat_idx=blu_i, uv_scale=2.0
            )
        utils.add_box(bm, ax - 0.03, ax + 0.03, scy - 0.42, scy + 0.42,
                      z_mat + 1.02, z_mat + 1.08, mat_idx=met_i, uv_scale=2.0)
    # Top crossbar + 2 swing seats
    utils.add_box(bm, scx - 1.28, scx + 1.28, scy - 0.05, scy + 0.05,
                  z_mat + 2.12, z_mat + 2.22, mat_idx=yel_i, uv_scale=2.0)
    for sx in (scx - 0.50, scx + 0.50):
        for cx_off in (-0.19, 0.19):
            utils.add_box(bm, sx + cx_off - 0.014, sx + cx_off + 0.014,
                          scy - 0.014, scy + 0.014,
                          z_mat + 0.46, z_mat + 2.16, mat_idx=chr_i, uv_scale=1.5)
        utils.add_box(bm, sx - 0.23, sx + 0.23, scy - 0.11, scy + 0.11,
                      z_mat + 0.44, z_mat + 0.50, mat_idx=red_i, uv_scale=1.5)

    # 4. Seesaw (Gangorra) along West wing at (-30.60, -32.75)
    gx, gy = -30.60, -32.75
    utils.add_box(bm, gx - 0.12, gx + 0.12, gy - 0.22, gy + 0.22,
                  z0, z_mat + 0.48, mat_idx=met_i, uv_scale=1.5)
    utils.add_box(bm, gx - 0.04, gx + 0.04, gy - 0.27, gy + 0.27,
                  z_mat + 0.42, z_mat + 0.50, mat_idx=chr_i, uv_scale=1.5)
    vida_assets.add_oriented_slab_tilt(
        bm, (gx - 1.22, gy), (gx + 1.22, gy), width=0.28,
        z0=z_mat + 0.24, z1=z_mat + 0.68, thick=0.06, mat_idx=yel_i, uv_scale=2.0
    )
    for hx, hz in ((gx - 0.92, z_mat + 0.34), (gx + 0.92, z_mat + 0.66)):
        utils.add_box(bm, hx - 0.025, hx + 0.025, gy - 0.13, gy + 0.13,
                      hz, hz + 0.18, mat_idx=red_i, uv_scale=1.5)

    # 5. Two Spring Riders (Molas) along West wing at (-33.80, -32.75) & (-36.20, -32.75)
    for mx, seat_mat in ((-33.80, red_i), (-36.20, blu_i)):
        my = -32.75
        utils.add_cylinder(bm, mx, my, z0, z_mat + 0.06, radius=0.18, segs=10, mat_idx=met_i)
        # Coiled spring stack (3 offset cylinders)
        for ci, ox in enumerate((-0.025, 0.025, -0.025)):
            cz0 = z_mat + 0.04 + ci * 0.12
            utils.add_cylinder(bm, mx + ox, my, cz0, cz0 + 0.14, radius=0.075, segs=10, mat_idx=chr_i)
        utils.add_box(bm, mx - 0.24, mx + 0.24, my - 0.16, my + 0.16,
                      z_mat + 0.40, z_mat + 0.50, mat_idx=seat_mat, uv_scale=1.5)
        utils.add_box(bm, mx + 0.12, mx + 0.20, my - 0.14, my + 0.14,
                      z_mat + 0.48, z_mat + 0.72, mat_idx=yel_i, uv_scale=1.5)


def _add_bleachers(bm, idx: dict):
    """Build 3-tier East court bleachers (X=59.55..62.30, Y=-35.5..-25.0) outside East fence."""
    conc_i = idx["M_Concrete"]
    wood_i = idx["M_Wood_Warm"]
    met_i = idx["M_Dark_Metal"]

    y0, y1 = -35.50, -25.00
    # Monolithic watertight stepped profile in XZ (extruded along Y, zero internal seams)
    # Tier 1 seat: X=59.55..60.55 @ Z=0.44; Tier 2 seat: X=60.55..61.55 @ Z=0.88; Tier 3: X=61.55..62.30 @ Z=1.32
    prof_xz = [
        (59.55, -0.02),
        (62.30, -0.02),
        (62.30, 1.32),
        (61.55, 1.32),
        (61.55, 0.88),
        (60.55, 0.88),
        (60.55, 0.44),
        (59.55, 0.44),
    ]
    uv_layer = utils._ensure_uv_layer(bm)
    va = [bm.verts.new((x, y0, z)) for x, z in prof_xz]
    vb = [bm.verts.new((x, y1, z)) for x, z in prof_xz]
    fa = bm.faces.new(va)
    fb = bm.faces.new(list(reversed(vb)))
    faces = [fa, fb]
    n = len(prof_xz)
    for i in range(n):
        ni = (i + 1) % n
        faces.append(bm.faces.new((va[ni], va[i], vb[i], vb[ni])))
    for fc in faces:
        fc.material_index = conc_i
        fc.normal_update()
        utils._box_uv_face(fc, uv_layer, 3.0)
    res = bmesh.ops.triangulate(bm, faces=[fa, fb])
    for tf in res.get("faces", []):
        tf.material_index = conc_i
        tf.normal_update()
        utils._box_uv_face(tf, uv_layer, 3.0)
    bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if f.is_valid and f.material_index == conc_i])

    # Warm wood seat slats (Z overlaps concrete top by 0.02 m, inset from edges)
    for sx0, sx1, sz in ((59.59, 60.16, 0.44), (60.59, 61.16, 0.88), (61.59, 62.18, 1.32)):
        utils.add_box(bm, sx0, sx1, y0 + 0.04, y1 - 0.04, sz - 0.02, sz + 0.04,
                      mat_idx=wood_i, uv_scale=2.0)

    # Rear safety guardrail along East back edge (X = 62.22, clear of wood plank 62.18)
    n_posts = 6
    px = 62.22
    for i in range(n_posts):
        py = y0 + 0.12 + i * ((y1 - y0 - 0.24) / (n_posts - 1))
        utils.add_box(bm, px - 0.030, px + 0.030, py - 0.030, py + 0.030,
                      1.20, 2.18, mat_idx=met_i, uv_scale=1.5)
    for rz0, rz1 in ((1.72, 1.77), (2.11, 2.16)):
        utils.add_box(bm, px - 0.018, px + 0.018, y0 + 0.14, y1 - 0.14,
                      rz0, rz1, mat_idx=met_i, uv_scale=1.5)


def _add_floodlight_pole(bm, cx: float, cy: float, target_xy: tuple, idx: dict):
    """Build an 11.2 m sports floodlight mast aimed toward the outdoor court center."""
    dark_i = idx["M_Dark_Metal"]
    conc_i = idx["M_Concrete_Dark"]
    lamp_i = idx["M_Lamp_Emissive"]

    utils.add_cylinder(bm, cx, cy, -0.02, 0.35, radius=0.24, segs=10, mat_idx=conc_i, uv_scale=2.0)
    utils.add_cylinder(bm, cx, cy, 0.32, 6.20, radius=0.11, segs=10, mat_idx=dark_i, uv_scale=2.0)
    utils.add_cylinder(bm, cx, cy, 6.15, 11.12, radius=0.075, segs=10, mat_idx=dark_i, uv_scale=2.0)

    dx, dy = target_xy[0] - cx, target_xy[1] - cy
    yaw = math.atan2(dy, dx) - 0.5 * math.pi  # Local +Y aims toward target_xy
    ca, sa = math.cos(yaw), math.sin(yaw)

    # Cross-arm (1.20 m wide)
    vida_assets.add_oriented_box(bm, cx, cy, 1.20, 0.12, 10.85, 11.02, yaw=yaw, mat_idx=dark_i)

    # 2 tilted floodlight fixtures + emissive front panels (offset along tilted local +Y axis)
    pitch = 0.52
    off_d = 0.095
    dy_p = off_d * math.cos(pitch)
    dz_p = -off_d * math.sin(pitch)
    for lx in (-0.36, 0.36):
        fx = cx + lx * ca - 0.12 * sa
        fy = cy + lx * sa + 0.12 * ca
        _add_tilted_box_local(bm, fx, fy, 11.08, 0.38, 0.16, 0.28, yaw=yaw, pitch=pitch, mat_idx=dark_i)
        ex = fx - dy_p * sa
        ey = fy + dy_p * ca
        _add_tilted_box_local(bm, ex, ey, 11.08 + dz_p, 0.32, 0.05, 0.22, yaw=yaw, pitch=pitch, mat_idx=lamp_i)


# ---------------------------------------------------------------------------
# Public entrypoint
# ---------------------------------------------------------------------------

def build(collection, root_parent, mats: dict) -> list:
    """Build Zona_Vida_Entorno (SM_Vida_Praca_Equipamentos & SM_Vida_Praca_Pessoas)."""
    mat_list, idx = vida_assets.ensure_life_materials(mats)

    z_vida = utils.create_empty(
        "Zona_Vida_Entorno",
        collection,
        parent=root_parent,
        props={
            "ceu_zone": "vida_entorno",
            "ceu_label": "Vida Urbana, Parquinho & Esporte Externo",
            "ceu_programs": "Mastros civicos, paraciclo, parquinho CEMEI, pergolados, mobiliario e quadra animada",
            "ceu_description": "Equipamentos urbanos, arborizacao arbustiva, parquinho infantil e ocupacao humana da praca externa.",
        },
    )

    bm_equip = bmesh.new()
    bm_people = bmesh.new()

    wood_i = idx["M_Furniture_Wood"]
    w_warm_i = idx["M_Wood_Warm"]
    dmet_i = idx["M_Dark_Metal"]
    chr_i = idx["M_Chrome_Metal"]
    white_i = idx["M_Furniture_White"]
    leaf_i = idx["M_Leaf_Shrub"]

    skin_cycle = [idx["M_Skin_Light"], idx["M_Skin_Medium"], idx["M_Skin_Dark"]]
    hair_i = idx["M_Hair_Dark"]
    shirt_cycle = [
        idx["M_Cloth_Orange"], idx["M_Cloth_Blue"], idx["M_Cloth_Teal"],
        idx["M_Cloth_Yellow"], idx["M_Cloth_Coral"], idx["M_Cloth_White"],
    ]
    pants_cycle = [idx["M_Cloth_Navy"], idx["M_Dark_Metal"], idx["M_Furniture_Fabric"]]
    shoes_i = idx["M_Dark_Metal"]

    def place_person(x, y, z, yaw=0.0, pose="stand", scale=1.0, seed=0,
                     shirt_mat=None, pants_mat=None):
        _add_person_clean(
            bm_people, x, y, z, yaw=yaw, pose=pose, scale=scale,
            skin_idx=skin_cycle[seed % len(skin_cycle)],
            hair_idx=hair_i,
            shirt_idx=shirt_mat if shirt_mat is not None else shirt_cycle[seed % len(shirt_cycle)],
            pants_idx=pants_mat if pants_mat is not None else pants_cycle[seed % len(pants_cycle)],
            shoes_idx=shoes_i,
        )

    # =======================================================================
    # 1. TOTEM & CHEGADA SUL
    # =======================================================================
    for fx, scheme in ((-16.8, "brasil"), (-15.3, "sp"), (-13.8, "ceu")):
        _add_flagpole(bm_equip, fx, -39.8, scheme, idx)

    # Inverted-U bike rack + 6 colorful bicycles (X in [-24.5, -20.0], Y = -33.2)
    bike_colors = [
        idx["M_Play_Red"], idx["M_Play_Blue"], idx["M_Play_Yellow"],
        idx["M_Cloth_Orange"], idx["M_Cloth_Teal"], idx["M_Cloth_Coral"],
    ]
    for bi in range(6):
        rx = -24.1 + bi * 0.78
        _add_bike_rack_unit(bm_equip, rx, -33.2, z_ground=0.0, metal_idx=chr_i)
        _add_bicycle(bm_equip, rx + 0.16, -33.2, z_ground=0.0,
                     yaw=(0.0 if bi % 2 == 0 else math.pi),
                     frame_idx=bike_colors[bi], tire_idx=dmet_i, chrome_idx=chr_i)

    # South arrival visitors & walkers (staying < 2.0 m below Station 1 card X in [-8.9,-2.1])
    place_person(-10.6, -42.3, 0.025, yaw=0.9, pose="stand", seed=0)
    place_person(-11.4, -41.7, 0.025, yaw=-2.2, pose="stand", seed=1)
    place_person(-16.2, -35.12, 0.0, yaw=math.pi, pose="sit", seed=2)  # Seated on mod_entorno bench (-16,-35)
    place_person(-6.8, -37.8, 0.025, yaw=-0.1, pose="walk", seed=3)
    place_person(-5.4, -34.2, 0.025, yaw=3.0, pose="walk", seed=4)
    place_person(-19.2, -30.2, 0.025, yaw=-1.4, pose="walk", seed=5)
    place_person(-19.9, -29.9, 0.025, yaw=-1.5, pose="walk", scale=0.68, seed=2)
    place_person(18.2, -23.5, 0.025, yaw=0.05, pose="walk", seed=4)

    # =======================================================================
    # 2. PARQUINHO INFANTIL CEMEI
    # =======================================================================
    z_play = 0.06
    _add_playground(bm_equip, z_mat=z_play, idx=idx)

    # 6 children (scale=0.68) + 2 educators watching
    place_person(-26.2, -31.15, z_play, yaw=0.0, pose="walk", scale=0.68, seed=0)
    place_person(-25.4, -29.6, z_play, yaw=-2.4, pose="stand", scale=0.68, seed=1)
    place_person(-26.7, -32.2, z_play, yaw=0.2, pose="stand", scale=0.68, seed=3)
    place_person(-31.5, -32.2, z_play, yaw=-1.5, pose="stand", scale=0.68, seed=4)
    place_person(-29.7, -33.2, z_play, yaw=1.4, pose="walk", scale=0.68, seed=5)
    place_person(-34.6, -32.3, z_play, yaw=1.2, pose="stand", scale=0.68, seed=2)
    # Educators
    place_person(-27.2, -30.2, z_play, yaw=-1.1, pose="stand", scale=1.0, seed=1, shirt_mat=idx["M_Cloth_Teal"])
    place_person(-32.6, -32.1, z_play, yaw=2.2, pose="stand", scale=1.0, seed=0, shirt_mat=idx["M_Cloth_White"])

    # =======================================================================
    # 3. PATIO CENTRAL, PERGOLADOS, PASSARELAS & ARBUSTOS
    # =======================================================================
    # 2 light wood/steel pergolas clear of planter islands and entry steps
    _add_pergola(bm_equip, -34.0, -7.0, z_ground=0.0, length=5.0, depth=1.72,
                 wood_idx=w_warm_i, metal_idx=dmet_i)
    _add_pergola(bm_equip, -8.0, 7.0, z_ground=0.0, length=5.0, depth=1.72,
                 wood_idx=w_warm_i, metal_idx=dmet_i)

    # Tables + chairs under Pergola 1 (-34.0, -7.0)
    for tx in (-35.2, -32.8):
        vida_assets.add_table(bm_equip, tx, -7.0, 0.0, w=1.05, d=0.72, h=0.74,
                              top_idx=wood_i, frame_idx=dmet_i, round_top=True)
        vida_assets.add_chair(bm_equip, tx - 0.64, -7.0, 0.0, yaw=-0.5 * math.pi,
                              seat_idx=idx["M_Furniture_Fabric"], frame_idx=dmet_i)
        vida_assets.add_chair(bm_equip, tx + 0.64, -7.0, 0.0, yaw=0.5 * math.pi,
                              seat_idx=idx["M_Furniture_Fabric"], frame_idx=dmet_i)
    place_person(-35.75, -7.0, 0.0, yaw=-0.5 * math.pi, pose="sit", seed=0)
    place_person(-32.25, -7.0, 0.0, yaw=0.5 * math.pi, pose="sit", seed=3)

    # Tables + chairs under Pergola 2 (-8.0, 7.0)
    for tx in (-9.2, -6.8):
        vida_assets.add_table(bm_equip, tx, 7.0, 0.0, w=1.10, d=0.72, h=0.74,
                              top_idx=white_i, frame_idx=dmet_i, round_top=False)
        vida_assets.add_chair(bm_equip, tx - 0.70, 7.0, 0.0, yaw=-0.5 * math.pi,
                              seat_idx=idx["M_Cloth_Teal"], frame_idx=dmet_i)
        vida_assets.add_chair(bm_equip, tx + 0.70, 7.0, 0.0, yaw=0.5 * math.pi,
                              seat_idx=idx["M_Cloth_Orange"], frame_idx=dmet_i)
    place_person(-9.81, 7.0, 0.0, yaw=-0.5 * math.pi, pose="sit", seed=2)
    place_person(-6.19, 7.0, 0.0, yaw=0.5 * math.pi, pose="sit", seed=5)

    # Additional slatted courtyard benches + seated visitors
    extra_benches = [
        (-33.5, 6.8, math.pi),
        (-3.0, -6.8, 0.0),
        (2.8, -3.5, -0.5 * math.pi),
        (2.8, 3.5, 0.5 * math.pi),
    ]
    for bx, by, byaw in extra_benches:
        _add_bench_slatted_clean(bm_equip, bx, by, 0.0, yaw=byaw, length=2.1,
                                 wood_idx=w_warm_i, metal_idx=dmet_i)
    place_person(-33.8, 6.8, 0.0, yaw=math.pi, pose="sit", seed=1)
    place_person(-2.6, -6.8, 0.0, yaw=0.0, pose="sit", seed=4)
    # People seated on existing mod_entorno courtyard benches
    place_person(-24.0, -4.4, 0.0, yaw=-0.5 * math.pi, pose="sit", seed=0)
    place_person(-16.0, 4.4, 0.0, yaw=0.5 * math.pi, pose="sit", seed=2)

    # Selective recycling bin pairs (blue/yellow, red/green)
    _add_bins_pair(bm_equip, -30.4, -6.7, 0.0, yaw=0.0,
                   bin_a_idx=idx["M_Play_Blue"], bin_b_idx=idx["M_Play_Yellow"], metal_idx=dmet_i)
    _add_bins_pair(bm_equip, -16.8, 6.5, 0.0, yaw=0.0,
                   bin_a_idx=idx["M_Play_Red"], bin_b_idx=leaf_i, metal_idx=dmet_i)
    _add_bins_pair(bm_equip, -4.4, 6.7, 0.0, yaw=0.0,
                   bin_a_idx=idx["M_Play_Blue"], bin_b_idx=idx["M_Play_Red"], metal_idx=dmet_i)
    _add_bins_pair(bm_equip, -19.2, -32.3, 0.0, yaw=0.5 * math.pi,
                   bin_a_idx=idx["M_Play_Blue"], bin_b_idx=idx["M_Play_Yellow"], metal_idx=dmet_i)
    _add_bins_pair(bm_equip, 29.1, -26.2, 0.025, yaw=0.5 * math.pi,
                   bin_a_idx=idx["M_Play_Red"], bin_b_idx=leaf_i, metal_idx=dmet_i)

    # Drinking fountains
    _add_drinking_fountain(bm_equip, -37.3, -6.9, 0.0, yaw=0.0, chrome_idx=chr_i, dark_idx=dmet_i)
    _add_drinking_fountain(bm_equip, -11.4, 6.9, 0.0, yaw=math.pi, chrome_idx=chr_i, dark_idx=dmet_i)
    _add_drinking_fountain(bm_equip, 29.4, -24.8, 0.025, yaw=-0.5 * math.pi, chrome_idx=chr_i, dark_idx=dmet_i)

    # Pedestrians in central courtyard spine (Z = 0.025 terracotta)
    place_person(-20.2, 0.6, 0.025, yaw=0.4, pose="walk", seed=0)
    place_person(-19.2, -1.2, 0.025, yaw=-2.6, pose="stand", seed=1)
    place_person(-18.4, -1.4, 0.025, yaw=1.0, pose="stand", seed=3)
    place_person(-31.5, 0.4, 0.025, yaw=-1.5, pose="walk", seed=4)
    place_person(-6.2, -0.5, 0.025, yaw=1.6, pose="walk", seed=5)

    # 4 people crossing the upper skybridges (Passarelas Z = 3.52)
    place_person(-46.8, -2.5, 3.52, yaw=0.0, pose="walk", seed=0)
    place_person(-45.7, 3.0, 3.52, yaw=math.pi, pose="walk", seed=2)
    place_person(5.8, -1.5, 3.52, yaw=0.1, pose="walk", seed=3)
    place_person(7.0, 2.2, 3.52, yaw=-2.4, pose="stand", seed=4)

    # Shrub clusters along existing planter borders (z_ground = 0.12 grass height)
    shrubs = [
        # Courtyard Island 1 (W-S)
        (-40.4, -4.2, 0.46), (-39.7, -5.0, 0.40), (-31.8, -4.0, 0.48),
        (-30.9, -5.0, 0.42), (-26.8, -4.4, 0.48),
        # Courtyard Island 2 (W-N)
        (-40.3, 4.5, 0.48), (-39.4, 5.1, 0.40), (-34.8, 4.1, 0.46),
        (-33.9, 5.1, 0.42), (-26.6, 4.4, 0.45),
        # Courtyard Island 3 (E-S)
        (-13.6, -4.4, 0.44), (-6.5, -4.1, 0.48), (-5.6, -5.0, 0.40),
        (-0.2, -4.5, 0.48), (0.6, -3.9, 0.38),
        # Courtyard Island 4 (E-N)
        (-13.5, 4.5, 0.48), (-12.6, 5.1, 0.40), (-8.0, 4.2, 0.46),
        (-7.1, 5.0, 0.40), (0.5, 4.5, 0.44),
        # Totem West Flank Lawn
        (-19.5, -35.0, 0.50), (-19.5, -36.0, 0.42),
        (-25.4, -35.0, 0.48), (-25.3, -42.4, 0.50),
        # SE Civic Forecourt Lawn
        (2.1, -34.6, 0.50), (2.9, -35.2, 0.42), (10.2, -34.6, 0.48),
        (19.0, -34.7, 0.50), (25.4, -34.7, 0.46),
        # SW CEMEI Flank Lawn
        (-29.2, -28.4, 0.48), (-29.1, -30.2, 0.44), (-35.0, -28.4, 0.50),
        # East Courtyard Island 5 (S)
        (22.6, -5.0, 0.48), (22.6, -11.4, 0.46),
    ]
    for sx, sy, sr in shrubs:
        vida_assets.add_shrub(bm_equip, sx, sy, z_ground=0.12, radius=sr, leaf_idx=leaf_i)

    # =======================================================================
    # 4. QUADRA EXTERNA ANIMADA, ARQUIBANCADA & REFLETORES
    # =======================================================================
    _add_bleachers(bm_equip, idx)

    # 10 seated spectators on East bleachers facing West (-X, yaw = +pi/2)
    spectator_slots = [
        (59.64, -34.2, 0.00),
        (59.64, -32.4, 0.00),
        (59.64, -29.6, 0.00),
        (59.64, -26.8, 0.00),
        (60.64, -33.5, 0.44),
        (60.64, -31.0, 0.44),
        (60.64, -28.0, 0.44),
        (61.64, -32.8, 0.88),
        (61.64, -29.8, 0.88),
        (61.64, -26.5, 0.88),
    ]
    for si, (spx, spy, spz) in enumerate(spectator_slots):
        place_person(spx, spy, spz, yaw=0.5 * math.pi, pose="sit", seed=si + 1)

    # 6 active players (orange vs blue) on court playing slab (Z = 0.06)
    z_court = 0.06
    orange_j = idx["M_Cloth_Orange"]
    blue_j = idx["M_Cloth_Blue"]
    navy_s = idx["M_Cloth_Navy"]
    white_s = idx["M_Cloth_White"]

    players = [
        (35.2, -30.5, -0.5 * math.pi, orange_j, navy_s, 0),
        (42.5, -28.0, -1.25, orange_j, navy_s, 1),
        (46.8, -32.6, -1.90, orange_j, navy_s, 2),
        (53.8, -30.5, 0.5 * math.pi, blue_j, white_s, 3),
        (44.1, -31.1, 1.35, blue_j, white_s, 4),
        (48.6, -27.7, 1.85, blue_j, white_s, 5),
    ]
    for px, py, pyaw, j_mat, s_mat, pseed in players:
        place_person(px, py, z_court, yaw=pyaw, pose="sport", scale=1.0,
                     seed=pseed, shirt_mat=j_mat, pants_mat=s_mat)

    # Futsal ball on court (round 1-subdiv icosphere, bottom Z = 0.045 penetrates court Z = 0.06)
    uv_layer = utils._ensure_uv_layer(bm_equip)
    ball_mat = Matrix.Translation((44.8, -30.3, 0.165))
    ball_res = bmesh.ops.create_icosphere(bm_equip, subdivisions=1, radius=0.12, matrix=ball_mat)
    for v in ball_res["verts"]:
        for f in v.link_faces:
            f.material_index = white_i
            f.normal_update()
            utils._box_uv_face(f, uv_layer, 1.0)

    # 4 corner sports floodlight poles outside court fence (clear of Station 4 CSS3D card)
    court_center = (44.5, -30.5)
    for fx, fy in ((29.8, -39.2), (59.2, -39.2), (59.2, -21.8), (29.8, -21.8)):
        _add_floodlight_pole(bm_equip, fx, fy, court_center, idx)

    # Triangulate any cylinder/polygon caps (>4 verts) so zero n-gons remain
    ngon_faces = [f for f in bm_equip.faces if len(f.verts) > 4]
    if ngon_faces:
        tri_res = bmesh.ops.triangulate(bm_equip, faces=ngon_faces)
        for tf in tri_res.get("faces", []):
            tf.normal_update()
            utils._box_uv_face(tf, uv_layer, 2.5)

    # Finalize consolidated meshes
    ob_equip = utils.finalize_bmesh(
        bm_equip, "SM_Vida_Praca_Equipamentos", collection, mat_list, parent=z_vida,
        uv_scale=2.5, shade_smooth=True, smooth_angle_deg=35.0
    )
    ob_people = utils.finalize_bmesh(
        bm_people, "SM_Vida_Praca_Pessoas", collection, mat_list, parent=z_vida,
        uv_scale=2.0, shade_smooth=False
    )

    return [o for o in (z_vida, ob_equip, ob_people) if o is not None]
