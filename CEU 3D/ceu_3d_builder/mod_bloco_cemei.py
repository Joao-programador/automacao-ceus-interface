"""Builder module for Bloco B (Educacao CEMEI & Uso Multiplo) and Passarelas de Integracao."""

import bmesh
import spec
import utils


def _mat_index_map(mats):
    """Return ordered material list and name->index lookup."""
    mat_list = [mats[name] for name in spec.MAT_NAMES if name in mats]
    idx = {m.name: i for i, m in enumerate(mat_list)}
    return mat_list, idx


def _add_slab_with_holes(bm, x0, x1, y0, y1, z0, z1, holes, mat_idx=0, uv_scale=4.0):
    """Extrude a watertight manifold rectangular slab with rectangular XY holes (zero internal seams)."""
    if z1 < z0:
        z0, z1 = z1, z0
    xs = {round(x0, 6), round(x1, 6)}
    ys = {round(y0, 6), round(y1, 6)}
    for hx0, hx1, hy0, hy1 in holes:
        cx0 = max(x0, min(x1, hx0))
        cx1 = max(x0, min(x1, hx1))
        cy0 = max(y0, min(y1, hy0))
        cy1 = max(y0, min(y1, hy1))
        if cx1 - cx0 > 1e-4 and cy1 - cy0 > 1e-4:
            xs.add(round(cx0, 6))
            xs.add(round(cx1, 6))
            ys.add(round(cy0, 6))
            ys.add(round(cy1, 6))

    xs = sorted(xs)
    ys = sorted(ys)
    nx = len(xs) - 1
    ny = len(ys) - 1

    solid = [[True] * ny for _ in range(nx)]
    for i in range(nx):
        mx = 0.5 * (xs[i] + xs[i + 1])
        for j in range(ny):
            my = 0.5 * (ys[j] + ys[j + 1])
            for hx0, hx1, hy0, hy1 in holes:
                if hx0 < mx < hx1 and hy0 < my < hy1:
                    solid[i][j] = False
                    break

    uv_layer = utils._ensure_uv_layer(bm)
    vb = [[None] * (ny + 1) for _ in range(nx + 1)]
    vt = [[None] * (ny + 1) for _ in range(nx + 1)]

    def get_v(grid, i, j, z):
        if grid[i][j] is None:
            grid[i][j] = bm.verts.new((xs[i], ys[j], z))
        return grid[i][j]

    def emit_face(verts):
        f = bm.faces.new(verts)
        f.material_index = mat_idx
        f.normal_update()
        utils._box_uv_face(f, uv_layer, uv_scale)
        return f

    for i in range(nx):
        for j in range(ny):
            if not solid[i][j]:
                continue
            b00 = get_v(vb, i, j, z0)
            b10 = get_v(vb, i + 1, j, z0)
            b11 = get_v(vb, i + 1, j + 1, z0)
            b01 = get_v(vb, i, j + 1, z0)
            t00 = get_v(vt, i, j, z1)
            t10 = get_v(vt, i + 1, j, z1)
            t11 = get_v(vt, i + 1, j + 1, z1)
            t01 = get_v(vt, i, j + 1, z1)

            emit_face((b01, b11, b10, b00))  # -Z bottom
            emit_face((t00, t10, t11, t01))  # +Z top

            if i == 0 or not solid[i - 1][j]:
                emit_face((b01, b00, t00, t01))  # -X
            if i == nx - 1 or not solid[i + 1][j]:
                emit_face((b10, b11, t11, t10))  # +X
            if j == 0 or not solid[i][j - 1]:
                emit_face((b00, b10, t10, t00))  # -Y
            if j == ny - 1 or not solid[i][j + 1]:
                emit_face((b11, b01, t01, t11))  # +Y


def _build_slab_with_core_openings(bm, z0, z1, mat_idx, uv_scale=4.0):
    """Build Level 2 or Level 3 slab as one clean manifold shell with core stairwell & elevator cutouts."""
    holes = [
        (-55.50, -51.00, -24.50, -19.10),
        (-55.50, -51.00, -14.90, -9.50),
        (-51.67, -49.33, -18.07, -15.93),
        (11.00, 15.50, -24.50, -19.10),
        (11.00, 15.50, -14.90, -9.50),
        (9.33, 11.67, -18.07, -15.93),
    ]
    # North edge -8.225 overlaps Passarela [-8.25, +8.25] while staying 0.025 m clear of column face -8.20
    _add_slab_with_holes(bm, -56.00, 16.00, -25.75, -8.225, z0, z1, holes, mat_idx=mat_idx, uv_scale=uv_scale)


def _add_guardrail_segment(bm_metal, bm_glass, idx, a0, a1, fixed_coord, z_lvl, axis="X",
                           height=1.05, end_posts=False):
    """Build glass + dark-metal guardrail with >= 0.016 m depth clearance and column-embedded rails."""
    if a1 - a0 < 0.30:
        return
    m_dark = idx["M_Dark_Metal"]
    m_glass = idx["M_Glass_Arch"]
    z_top = z_lvl + height

    n_panels = max(1, round((a1 - a0) / 1.80))
    step = (a1 - a0) / n_panels
    i_start = 0 if end_posts else 1
    i_end = n_panels if end_posts else n_panels - 1
    rail_pad = 0.012 if end_posts else 0.060
    glass_pad = -0.012 if end_posts else 0.045

    if axis == "X":
        utils.add_box(bm_metal, a0 - rail_pad, a1 + rail_pad, fixed_coord - 0.024, fixed_coord + 0.024,
                      z_top - 0.050, z_top, mat_idx=m_dark)
        utils.add_box(bm_metal, a0 - rail_pad, a1 + rail_pad, fixed_coord - 0.024, fixed_coord + 0.024,
                      z_lvl + 0.060, z_lvl + 0.110, mat_idx=m_dark)
        for i in range(i_start, i_end + 1):
            px = a0 + i * step
            utils.add_box(bm_metal, px - 0.028, px + 0.028, fixed_coord - 0.042, fixed_coord + 0.042,
                          z_lvl - 0.035, z_top - 0.015, mat_idx=m_dark)
        for i in range(n_panels):
            px0 = (a0 - glass_pad) if i == 0 else (a0 + i * step + 0.012)
            px1 = (a1 + glass_pad) if i == n_panels - 1 else (a0 + (i + 1) * step - 0.012)
            utils.add_box(bm_glass, px0, px1, fixed_coord - 0.008, fixed_coord + 0.008,
                          z_lvl + 0.090, z_top - 0.030, mat_idx=m_glass)
    else:
        utils.add_box(bm_metal, fixed_coord - 0.024, fixed_coord + 0.024, a0 - rail_pad, a1 + rail_pad,
                      z_top - 0.050, z_top, mat_idx=m_dark)
        utils.add_box(bm_metal, fixed_coord - 0.024, fixed_coord + 0.024, a0 - rail_pad, a1 + rail_pad,
                      z_lvl + 0.060, z_lvl + 0.110, mat_idx=m_dark)
        for i in range(i_start, i_end + 1):
            py = a0 + i * step
            utils.add_box(bm_metal, fixed_coord - 0.042, fixed_coord + 0.042, py - 0.028, py + 0.028,
                          z_lvl - 0.035, z_top - 0.015, mat_idx=m_dark)
        for i in range(n_panels):
            py0 = (a0 - glass_pad) if i == 0 else (a0 + i * step + 0.012)
            py1 = (a1 + glass_pad) if i == n_panels - 1 else (a0 + (i + 1) * step - 0.012)
            utils.add_box(bm_glass, fixed_coord - 0.008, fixed_coord + 0.008, py0, py1,
                          z_lvl + 0.090, z_top - 0.030, mat_idx=m_glass)


def _add_stair_core_details(bm_struct, bm_metal, bm_glass, idx):
    """Build elevator shafts (to Z=12.10), concrete core end walls, scissor stairs, and guardrails."""
    m_conc = idx["M_Concrete"]
    m_dark = idx["M_Dark_Metal"]
    m_glass = idx["M_Glass_Arch"]

    # 1. Elevator shafts (West & East) rising from Z=-0.11 to Z=12.10
    elev_boxes = [
        (-51.70, -49.30, -18.10, -15.90, "W"),
        (9.30, 11.70, -18.10, -15.90, "E"),
    ]
    wt = 0.22
    for ex0, ex1, ey0, ey1, side in elev_boxes:
        if side == "W":
            holes = [
                (ex0 + wt, ex1 - wt, ey0 + wt, ey1 - wt),
                (ex1 - wt - 0.01, ex1 + 0.01, ey0 + 0.55, ey1 - 0.55),
            ]
            hx0, hx1 = ex1 - wt + 0.02, ex1 - 0.02
            dx0, dx1 = ex1 - 0.14, ex1 - 0.05
        else:
            holes = [
                (ex0 + wt, ex1 - wt, ey0 + wt, ey1 - wt),
                (ex0 - 0.01, ex0 + wt + 0.01, ey0 + 0.55, ey1 - 0.55),
            ]
            hx0, hx1 = ex0 + 0.02, ex0 + wt - 0.02
            dx0, dx1 = ex0 + 0.05, ex0 + 0.14

        _add_slab_with_holes(bm_struct, ex0, ex1, ey0, ey1, -0.11, 11.90, holes, mat_idx=m_conc)

        for z_lvl, z_hdr_top in ((0.15, 3.20), (3.50, 6.70), (7.00, 10.20)):
            utils.add_box(bm_struct, hx0, hx1, ey0 + 0.53, ey1 - 0.53, z_lvl + 2.25, z_hdr_top, mat_idx=m_conc)
            utils.add_box(bm_metal, dx0, dx1, ey0 + 0.52, ey1 - 0.52, z_lvl - 0.02, z_lvl + 2.27, mat_idx=m_dark)
        utils.add_box(bm_struct, hx0, hx1, ey0 + 0.53, ey1 - 0.53, 10.52, 11.86, mat_idx=m_conc)

        utils.add_box(bm_struct, ex0 - 0.03, ex1 + 0.03, ey0 - 0.03, ey1 + 0.03, 11.88, 12.10, mat_idx=m_conc)
        utils.add_box(bm_metal, ex0 - 0.06, ex1 + 0.06, ey0 - 0.06, ey1 + 0.06, 12.08, 12.16, mat_idx=m_dark)

    # 2. Core enclosure walls with glazed openings on West (X = -55.71) and East (X = 15.71)
    for cx0, cx1 in ((-55.82, -55.60), (15.60, 15.82)):
        for y_a, y_b in ((-23.60, -22.50), (-19.80, -14.20), (-11.50, -10.40)):
            utils.add_box(bm_struct, cx0, cx1, y_a, y_b, 0.12, 10.26, mat_idx=m_conc)
        for wy0, wy1 in ((-22.50, -19.80), (-14.20, -11.50)):
            for z_bot, z_top in ((0.15, 3.22), (3.50, 6.72), (7.00, 10.22)):
                ym = 0.5 * (wy0 + wy1)
                zm = 0.5 * (z_bot + z_top)
                # Center vertical mullion (embedded 0.04 m into slabs)
                utils.add_box(bm_metal, cx0 + 0.03, cx1 - 0.03, ym - 0.030, ym + 0.030,
                              z_bot - 0.04, z_top + 0.04, mat_idx=m_dark)
                # Horizontal sill, transom, header embedded 0.025 m into concrete jambs & slabs
                for hz0, hz1 in ((z_bot - 0.02, z_bot + 0.055), (zm - 0.028, zm + 0.028), (z_top - 0.055, z_top + 0.02)):
                    utils.add_box(bm_metal, cx0 + 0.05, cx1 - 0.05, wy0 - 0.025, wy1 + 0.025,
                                  hz0, hz1, mat_idx=m_dark)
                for gy0, gy1 in ((wy0 + 0.025, ym - 0.016), (ym + 0.016, wy1 - 0.025)):
                    utils.add_box(bm_glass, cx0 + 0.075, cx1 - 0.075, gy0, gy1,
                                  z_bot + 0.035, zm - 0.012, mat_idx=m_glass)
                    utils.add_box(bm_glass, cx0 + 0.075, cx1 - 0.075, gy0, gy1,
                                  zm + 0.012, z_top - 0.035, mat_idx=m_glass)

    # Interior concrete divider walls separating stair shafts from central lobby/galleries
    for y_div in (-18.90, -15.10):
        utils.add_box(bm_struct, -55.64, -51.04, y_div - 0.10, y_div + 0.10, 0.10, 10.28, mat_idx=m_conc)
        utils.add_box(bm_struct, 11.04, 15.64, y_div - 0.10, y_div + 0.10, 0.10, 10.28, mat_idx=m_conc)

    # 3. Scissor / U-return stairs (0.15 -> 3.50 -> 7.00) in West & East cores
    # Start first flight at z0=0.07 so add_stair_flight base_z = -0.08 (clear of plaza Z=0.00 / -0.04 / -0.05)
    stair_pairs = [
        ("W", -24.40, -22.25, -21.45, -19.25, -55.56, -54.20, -54.25, -50.96),
        ("W", -14.75, -12.55, -11.75, -9.60, -55.56, -54.20, -54.25, -50.96),
        ("E", -24.40, -22.25, -21.45, -19.25, 14.20, 15.56, 10.96, 14.25),
        ("E", -14.75, -12.55, -11.75, -9.60, 14.20, 15.56, 10.96, 14.25),
    ]
    for side, y_f1_0, y_f1_1, y_f2_0, y_f2_1, lx0, lx1, fx0, fx1 in stair_pairs:
        for z_bot, z_top in ((0.07, 3.48), (3.46, 6.98)):
            z_mid = 0.5 * (z_bot + z_top)
            if side == "W":
                utils.add_stair_flight(bm_struct, fx0, fx1, y_f1_0, y_f1_1, z_bot, z_mid,
                                       steps=9, axis="X", dir_sign=-1, mat_idx=m_conc)
                utils.add_box(bm_struct, lx0, lx1, y_f1_0 - 0.06, y_f2_1 + 0.06,
                              z_mid - 0.24, z_mid - 0.02, mat_idx=m_conc)
                utils.add_stair_flight(bm_struct, fx0, fx1, y_f2_0, y_f2_1, z_mid, z_top,
                                       steps=9, axis="X", dir_sign=1, mat_idx=m_conc)
            else:
                utils.add_stair_flight(bm_struct, fx0, fx1, y_f1_0, y_f1_1, z_bot, z_mid,
                                       steps=9, axis="X", dir_sign=1, mat_idx=m_conc)
                utils.add_box(bm_struct, lx0, lx1, y_f1_0 - 0.06, y_f2_1 + 0.06,
                              z_mid - 0.24, z_mid - 0.02, mat_idx=m_conc)
                utils.add_stair_flight(bm_struct, fx0, fx1, y_f2_0, y_f2_1, z_mid, z_top,
                                       steps=9, axis="X", dir_sign=-1, mat_idx=m_conc)

        y_rail_c = 0.5 * (y_f1_1 + y_f2_0)
        utils.add_box(bm_metal, fx0 + 0.08, fx1 - 0.08, y_rail_c - 0.024, y_rail_c + 0.024,
                      0.06, 7.95, mat_idx=m_dark)

        for z_lvl in (3.50, 7.00):
            y_edge = -24.58 if abs(y_f1_0 + 24.40) < 0.2 else -9.42
            gx0, gx1 = (fx0 - 1.20, fx1) if side == "W" else (fx0, fx1 + 1.20)
            _add_guardrail_segment(bm_metal, bm_glass, idx, gx0, gx1, y_edge, z_lvl,
                                   axis="X", end_posts=True)


def _add_curtain_bay(bm_metal, bm_glass, idx, x0, x1, y_wall, z_bot, z_top, n_mullions=4,
                     transom_z=None, is_door_bay=False):
    """Add curtain wall with >= 0.016 m separation in all axes between mullions, rails, and glass."""
    m_dark = idx["M_Dark_Metal"]
    m_glass = idx["M_Glass_Arch"]

    # Horizontal bars (half_d = 0.028), end at x0..x1 (0.032 m clear of outer mullion edges, 0.016 m from glass)
    utils.add_box(bm_metal, x0, x1, y_wall - 0.028, y_wall + 0.028,
                  z_bot, z_bot + 0.055, mat_idx=m_dark)
    utils.add_box(bm_metal, x0, x1, y_wall - 0.028, y_wall + 0.028,
                  z_top - 0.055, z_top, mat_idx=m_dark)
    if transom_z is not None:
        utils.add_box(bm_metal, x0, x1, y_wall - 0.028, y_wall + 0.028,
                      transom_z - 0.028, transom_z + 0.028, mat_idx=m_dark)

    # Vertical mullions (half_d = 0.050), extending 0.025 m beyond horizontal bars in Z
    step = (x1 - x0) / n_mullions
    for i in range(n_mullions + 1):
        mx = x0 + i * step
        utils.add_box(bm_metal, mx - 0.032, mx + 0.032, y_wall - 0.050, y_wall + 0.050,
                      z_bot - 0.025, z_top + 0.025, mat_idx=m_dark)

    # Glass panes (half_d = 0.010), embedded 0.016 m inside mullions & horizontal bars
    for i in range(n_mullions):
        gx0 = x0 + i * step + 0.016
        gx1 = x0 + (i + 1) * step - 0.016
        if transom_z is not None:
            utils.add_box(bm_glass, gx0, gx1, y_wall - 0.010, y_wall + 0.010,
                          z_bot + 0.035, transom_z - 0.012, mat_idx=m_glass)
            utils.add_box(bm_glass, gx0, gx1, y_wall - 0.010, y_wall + 0.010,
                          transom_z + 0.012, z_top - 0.035, mat_idx=m_glass)
        else:
            utils.add_box(bm_glass, gx0, gx1, y_wall - 0.010, y_wall + 0.010,
                          z_bot + 0.035, z_top - 0.035, mat_idx=m_glass)
        if is_door_bay and i in (1, 2):
            hx = gx1 - 0.14 if i == 1 else gx0 + 0.14
            utils.add_box(bm_metal, hx - 0.015, hx + 0.015, y_wall - 0.072, y_wall + 0.072,
                          z_bot + 0.85, z_bot + 1.35, mat_idx=m_dark)


def _add_brise_bay(bm_blades, bm_rails, idx, x0, x1, y_brise, y_anchor, z_lvl, mat_blade,
                   n_blades=12, blade_depth=0.22):
    """Build even-count vertical brise blades on horizontal steel rails + brackets placed in blade gaps."""
    m_dark = idx["M_Dark_Metal"]
    z_rail_bot = z_lvl + 0.10
    z_rail_top = z_lvl + 3.12

    y_r0 = y_brise - 0.022
    y_r1 = y_brise + 0.022
    utils.add_box(bm_rails, x0, x1, y_r0, y_r1, z_rail_bot - 0.022, z_rail_bot + 0.022, mat_idx=m_dark)
    utils.add_box(bm_rails, x0, x1, y_r0, y_r1, z_rail_top - 0.022, z_rail_top + 0.022, mat_idx=m_dark)

    # Even blade count leaves center 0.5*(x0+x1) clear of blades; outer brackets sit outside blade range
    ya0, ya1 = min(y_brise, y_anchor), max(y_brise, y_anchor)
    for bx in (x0 + 0.14, 0.5 * (x0 + x1), x1 - 0.14):
        utils.add_box(bm_rails, bx - 0.032, bx + 0.032, ya0, ya1,
                      z_rail_bot - 0.040, z_rail_bot + 0.040, mat_idx=m_dark)
        utils.add_box(bm_rails, bx - 0.032, bx + 0.032, ya0, ya1,
                      z_rail_top - 0.040, z_rail_top + 0.040, mat_idx=m_dark)

    span = (x1 - 0.48) - (x0 + 0.48)
    step = span / max(1, n_blades - 1)
    by0 = y_brise - blade_depth * 0.5
    by1 = y_brise + blade_depth * 0.5
    for i in range(n_blades):
        cx = (x0 + 0.48) + i * step
        utils.add_box(bm_blades, cx - 0.024, cx + 0.024, by0, by1,
                      z_rail_bot - 0.048, z_rail_top + 0.048, mat_idx=mat_blade)


def _build_bloco_cemei(collection, z_cemei, mats, mat_list, idx):
    """Build Bloco B (Educacao CEMEI & Uso Multiplo) and return created mesh objects."""
    bm_struct = bmesh.new()
    bm_ochre = bmesh.new()
    bm_lilac = bmesh.new()
    bm_metal = bmesh.new()
    bm_glass = bmesh.new()
    bm_wood = bmesh.new()

    m_conc = idx["M_Concrete"]
    m_dark_conc = idx["M_Concrete_Dark"]
    m_ochre = idx["M_Ochre"]
    m_lilac = idx["M_Slate_Lilac"]
    m_dark = idx["M_Dark_Metal"]
    m_light = idx["M_Light_Metal"]
    m_glass = idx["M_Glass_Arch"]
    m_wood = idx["M_Wood_Warm"]

    x_axes = [spec.MAIN_X0 + i * spec.BAY_W for i in range(spec.NUM_BAYS_MAIN + 1)]
    y_col_lines = [-25.54, -17.00, -8.46]
    half_c = spec.COL_SIZE * 0.5  # 0.26

    # ------------------------------------------------------------------
    # 1. STRUCTURAL GRID: 33 Columns, Perimeter Beams, Slabs, Parapet
    # ------------------------------------------------------------------
    for cx in x_axes:
        for cy in y_col_lines:
            utils.add_box(bm_struct, cx - half_c, cx + half_c, cy - half_c, cy + half_c,
                          -0.08, 10.52, mat_idx=m_conc)

    # Ground slab (-0.09 .. 0.15) cleanly clear of SM_Praca_Plinto (-1.60, -0.05, -0.04, 0.00)
    utils.add_box(bm_struct, -56.00, 16.00, -25.75, -8.225, -0.09, 0.15, mat_idx=m_conc)

    # Welcoming South & North entry steps (Z_bot=-0.11 / -0.07, top=0.07 -> 0.135 -> 0.15 slab)
    for sx0, sx1 in ((-20.50, -5.10),):
        utils.add_box(bm_struct, sx0, sx1, -26.55, -26.12, -0.11, 0.07, mat_idx=m_dark_conc)
        utils.add_box(bm_struct, sx0 + 0.15, sx1 - 0.15, -26.14, -25.71, -0.07, 0.135, mat_idx=m_dark_conc)
        utils.add_box(bm_struct, sx0, sx1, -7.88, -7.45, -0.11, 0.07, mat_idx=m_dark_conc)
        utils.add_box(bm_struct, sx0 + 0.15, sx1 - 0.15, -8.26, -7.86, -0.07, 0.135, mat_idx=m_dark_conc)

    _build_slab_with_core_openings(bm_struct, 3.22, 3.50, m_conc)
    _build_slab_with_core_openings(bm_struct, 6.72, 7.00, m_conc)

    _add_slab_with_holes(bm_struct, -56.00, 16.00, -25.75, -8.225, 10.22, 10.50,
                         [(-47.30, 7.30, -18.40, -15.60)], mat_idx=m_conc)

    # Perimeter beams between columns (inset from core walls at -55.82 and 15.82)
    for z_slab_bot in (3.22, 6.72, 10.22):
        bz0 = z_slab_bot - 0.48
        bz1 = z_slab_bot + 0.03
        for i in range(spec.NUM_BAYS_MAIN):
            bx0 = x_axes[i] + 0.24
            bx1 = x_axes[i + 1] - 0.24
            utils.add_box(bm_struct, bx0, bx1, -25.72, -25.34, bz0, bz1, mat_idx=m_conc)
            utils.add_box(bm_struct, bx0, bx1, -8.66, -8.28, bz0, bz1, mat_idx=m_conc)
        for by0, by1 in ((-25.32, -17.24), (-16.76, -8.68)):
            utils.add_box(bm_struct, -56.16, -55.84, by0, by1, bz0, bz1, mat_idx=m_conc)
            utils.add_box(bm_struct, 15.84, 16.16, by0, by1, bz0, bz1, mat_idx=m_conc)

    # Roof perimeter parapet & metal coping
    _add_slab_with_holes(bm_struct, -55.98, 15.98, -25.72, -8.26, 10.48, 11.45,
                         [(-55.70, 15.70, -25.44, -8.54)], mat_idx=m_conc)
    _add_slab_with_holes(bm_metal, -56.04, 16.04, -25.78, -8.22, 11.43, 11.50,
                         [(-55.66, 15.66, -25.40, -8.58)], mat_idx=m_dark)

    # ------------------------------------------------------------------
    # 2. LONGITUDINAL ROOF SKYLIGHT / LANTERNIM (Z = 10.50 .. 11.85)
    # ------------------------------------------------------------------
    lx0, lx1 = -47.50, 7.50
    ly0, ly1 = -18.60, -15.40
    _add_slab_with_holes(bm_struct, lx0, lx1, ly0, ly1, 10.46, 10.95,
                         [(lx0 + 0.22, lx1 - 0.22, ly0 + 0.22, ly1 - 0.22)], mat_idx=m_conc)
    for rx in (-41.6, -34.4, -27.2, -20.0, -12.8, -5.6, 1.6):
        utils.add_box(bm_struct, rx - 0.14, rx + 0.14, ly0 + 0.18, ly1 - 0.18, 10.48, 10.91, mat_idx=m_conc)

    n_lan_ribs = 30
    lan_step = (lx1 - lx0 - 0.24) / n_lan_ribs
    for i in range(n_lan_ribs + 1):
        mx = lx0 + 0.12 + i * lan_step
        utils.add_box(bm_metal, mx - 0.032, mx + 0.032, ly0 + 0.05, ly0 + 0.17, 10.91, 11.72, mat_idx=m_dark)
        utils.add_box(bm_metal, mx - 0.032, mx + 0.032, ly1 - 0.17, ly1 - 0.05, 10.91, 11.72, mat_idx=m_dark)
    for i in range(n_lan_ribs):
        gx0 = lx0 + 0.12 + i * lan_step + 0.016
        gx1 = lx0 + 0.12 + (i + 1) * lan_step - 0.016
        utils.add_box(bm_glass, gx0, gx1, ly0 + 0.098, ly0 + 0.122, 10.94, 11.69, mat_idx=m_glass)
        utils.add_box(bm_glass, gx0, gx1, ly1 - 0.122, ly1 - 0.098, 10.94, 11.69, mat_idx=m_glass)
    for ex_g in (lx0 + 0.11, lx1 - 0.11):
        utils.add_box(bm_glass, ex_g - 0.012, ex_g + 0.012, ly0 + 0.19, ly1 - 0.19, 10.94, 11.69, mat_idx=m_glass)
    utils.add_box(bm_metal, lx0 - 0.25, lx1 + 0.25, ly0 - 0.25, ly1 + 0.25, 11.65, 11.85, mat_idx=m_dark)

    # ------------------------------------------------------------------
    # 3. STAIR & ELEVATOR CORES (BAY 0 & BAY 9)
    # ------------------------------------------------------------------
    _add_stair_core_details(bm_struct, bm_metal, bm_glass, idx)

    # ------------------------------------------------------------------
    # 4. GALLERY GUARDRAILS (Levels 2 & 3, Bays 0-9; rails embed cleanly into columns)
    # ------------------------------------------------------------------
    for z_lvl in (3.50, 7.00):
        for i in range(spec.NUM_BAYS_MAIN):
            _add_guardrail_segment(bm_metal, bm_glass, idx,
                                   x_axes[i] + 0.26, x_axes[i + 1] - 0.26, -25.60, z_lvl,
                                   axis="X", end_posts=False)
        for gx in (-55.70, 15.70):
            _add_guardrail_segment(bm_metal, bm_glass, idx, -25.28, -23.60, gx, z_lvl,
                                   axis="Y", end_posts=False)
            _add_guardrail_segment(bm_metal, bm_glass, idx, -10.40, -8.72, gx, z_lvl,
                                   axis="Y", end_posts=False)

    for i in range(spec.NUM_BAYS_MAIN):
        bx0 = x_axes[i] + 0.26
        bx1 = x_axes[i + 1] - 0.26
        _add_guardrail_segment(bm_metal, bm_glass, idx, bx0, bx1, -8.40, 7.00,
                               axis="X", end_posts=False)
        if i == 1:
            _add_guardrail_segment(bm_metal, bm_glass, idx, -44.16, bx1, -8.40, 3.50,
                                   axis="X", end_posts=False)
        elif i == 8:
            _add_guardrail_segment(bm_metal, bm_glass, idx, bx0, 4.16, -8.40, 3.50,
                                   axis="X", end_posts=False)
        else:
            _add_guardrail_segment(bm_metal, bm_glass, idx, bx0, bx1, -8.40, 3.50,
                                   axis="X", end_posts=False)

    # ------------------------------------------------------------------
    # 5. CORE FACADES, PROGRAM COLORS, ENTRANCE WOOD TRIM & PARTITIONS
    # ------------------------------------------------------------------
    for ex0, ex1 in ((-48.92, -48.68), (8.68, 8.92)):
        utils.add_box(bm_struct, ex0, ex1, -23.45, -18.20, 0.07, 10.28, mat_idx=m_conc)
        utils.add_box(bm_struct, ex0, ex1, -15.80, -10.55, 0.07, 10.28, mat_idx=m_conc)
        for z_lvl in (0.15, 3.50, 7.00):
            utils.add_box(bm_struct, ex0 + 0.02, ex1 - 0.02, -18.22, -15.78,
                          z_lvl + 2.40, z_lvl + 3.24, mat_idx=m_conc)
            ex_c = 0.5 * (ex0 + ex1)
            utils.add_box(bm_metal, ex_c - 0.032, ex_c + 0.032, -18.15, -15.85,
                          z_lvl + 2.35, z_lvl + 2.42, mat_idx=m_dark)
            utils.add_box(bm_metal, ex_c - 0.048, ex_c + 0.048, -18.18, -18.12,
                          z_lvl - 0.02, z_lvl + 2.44, mat_idx=m_dark)
            utils.add_box(bm_metal, ex_c - 0.048, ex_c + 0.048, -15.88, -15.82,
                          z_lvl - 0.02, z_lvl + 2.44, mat_idx=m_dark)
            utils.add_box(bm_glass, ex_c - 0.012, ex_c + 0.012, -18.14, -15.86,
                          z_lvl + 0.03, z_lvl + 2.37, mat_idx=m_glass)

    # Facade bay separator pilasters (px ± 0.10, Z = 0.08 .. 10.29)
    for px in x_axes[2:9]:
        for y_wall in (-23.40, -10.60):
            utils.add_box(bm_struct, px - 0.10, px + 0.10, y_wall - 0.16, y_wall + 0.16,
                          0.08, 10.29, mat_idx=m_conc)

    # Interior wall partitions (Z offset >= 0.02 m from slabs, spine walls, spandrels & piers)
    for z_bot, z_top, tz0, tz1 in ((0.09, 3.25, 0.12, 3.28), (3.47, 6.75, 3.44, 6.78), (6.97, 10.25, 6.94, 10.27)):
        for x_seg0, x_seg1 in ((-48.72, -19.98), (-5.62, 8.72)):
            utils.add_box(bm_struct, x_seg0, x_seg1, -17.68, -17.54, z_bot, z_top, mat_idx=m_conc)
            utils.add_box(bm_struct, x_seg0, x_seg1, -16.46, -16.32, z_bot, z_top, mat_idx=m_conc)
        for px in (-41.6, -34.4, -27.2, -20.0, -5.6, 1.6):
            utils.add_box(bm_struct, px - 0.07, px + 0.07, -23.36, -17.65,
                          tz0, tz1, mat_idx=m_conc)
            utils.add_box(bm_struct, px - 0.07, px + 0.07, -16.35, -10.64,
                          tz0, tz1, mat_idx=m_conc)

    # Facade walls along South core (Y = -23.40) and North core (Y = -10.60), Bays 1-8
    level_specs = [
        (0.15, 3.22, 1.05, 2.86, bm_ochre, m_ochre, "L1"),
        (3.50, 6.72, 4.40, 6.32, bm_ochre, m_ochre, "L2"),
        (7.00, 10.22, 7.92, 9.80, bm_lilac, m_lilac, "L3"),
    ]
    for y_wall in (-23.40, -10.60):
        for z_bot, z_top, z_sill, z_head, bm_prog, m_prog, lvl_tag in level_specs:
            for b_idx in range(1, 9):
                bx0 = x_axes[b_idx] + (0.04 if b_idx == 1 else 0.08)
                bx1 = x_axes[b_idx + 1] - (0.04 if b_idx == 8 else 0.08)
                is_portal_bay = b_idx in (5, 6) and lvl_tag in ("L1", "L2")

                if is_portal_bay:
                    utils.add_box(bm_prog, bx0, bx1, y_wall - 0.10, y_wall + 0.10,
                                  z_head, z_top + 0.02, mat_idx=m_prog)
                    _add_curtain_bay(bm_metal, bm_glass, idx, bx0 + 0.07, bx1 - 0.07, y_wall,
                                     z_bot - 0.02, z_head + 0.02, n_mullions=4,
                                     transom_z=z_bot + 2.35, is_door_bay=(lvl_tag == "L1"))
                else:
                    pier_w = 1.44
                    if b_idx % 2 == 1:
                        px0, px1 = bx0, bx0 + pier_w
                        gx0, gx1 = px1 - 0.04, bx1
                        cx0, cx1 = px1 + 0.01, bx1 - 0.07
                    else:
                        px0, px1 = bx1 - pier_w, bx1
                        gx0, gx1 = bx0, px0 + 0.04
                        cx0, cx1 = bx0 + 0.07, px0 - 0.01

                    utils.add_box(bm_prog, px0, px1, y_wall - 0.13, y_wall + 0.13,
                                  z_bot - 0.04, z_top + 0.04, mat_idx=m_prog)
                    utils.add_box(bm_prog, gx0, gx1, y_wall - 0.10, y_wall + 0.10,
                                  z_bot - 0.02, z_sill, mat_idx=m_prog)
                    utils.add_box(bm_prog, gx0, gx1, y_wall - 0.10, y_wall + 0.10,
                                  z_head, z_top + 0.02, mat_idx=m_prog)
                    _add_curtain_bay(bm_metal, bm_glass, idx, cx0, cx1, y_wall,
                                     z_sill - 0.02, z_head + 0.02, n_mullions=3,
                                     transom_z=None, is_door_bay=False)

    # Warm wood soffit trim & portal framing at South Entrance Bay (Bays 5-6)
    for sx in range(36):
        tx = -19.85 + sx * 0.40
        utils.add_box(bm_wood, tx - 0.04, tx + 0.04, -25.68, -23.46, 3.12, 3.29, mat_idx=m_wood)
    utils.add_box(bm_wood, -16.65, -16.45, -23.62, -23.36, 0.11, 3.18, mat_idx=m_wood)
    utils.add_box(bm_wood, -9.15, -8.95, -23.62, -23.36, 0.11, 3.18, mat_idx=m_wood)
    utils.add_box(bm_wood, -16.67, -8.93, -23.66, -23.32, 2.81, 3.16, mat_idx=m_wood)

    # ------------------------------------------------------------------
    # 6. RHYTHMIC VERTICAL BRISES ON CONTINUOUS HORIZONTAL STEEL RAILS
    # ------------------------------------------------------------------
    for b_idx in (1, 2, 3, 4, 7, 8):
        bx0 = x_axes[b_idx] + 0.20
        bx1 = x_axes[b_idx + 1] - 0.20
        if b_idx in (1, 2, 7, 8):
            _add_brise_bay(bm_ochre, bm_metal, idx, bx0, bx1, -25.88, -25.68, 0.15, m_ochre, n_blades=12)
            _add_brise_bay(bm_ochre, bm_metal, idx, bx0, bx1, -25.88, -25.68, 3.50, m_ochre, n_blades=12)
        else:
            _add_brise_bay(bm_metal, bm_metal, idx, bx0, bx1, -25.88, -25.68, 0.15, m_light, n_blades=12)
            _add_brise_bay(bm_metal, bm_metal, idx, bx0, bx1, -25.88, -25.68, 3.50, m_light, n_blades=12)

        _add_brise_bay(bm_metal, bm_metal, idx, bx0, bx1, -25.88, -25.68, 7.00, m_light, n_blades=14)
        utils.add_box(bm_lilac, x_axes[b_idx] + 0.22, x_axes[b_idx] + 0.34, -25.96, -25.65,
                      6.92, 10.29, mat_idx=m_lilac)

    for b_idx in (2, 3, 4, 7):
        bx0 = x_axes[b_idx] + 0.20
        bx1 = x_axes[b_idx + 1] - 0.20
        _add_brise_bay(bm_ochre, bm_metal, idx, bx0, bx1, -8.07, -8.32, 0.15, m_ochre, n_blades=12)
        _add_brise_bay(bm_ochre, bm_metal, idx, bx0, bx1, -8.07, -8.32, 3.50, m_ochre, n_blades=12)
        _add_brise_bay(bm_metal, bm_metal, idx, bx0, bx1, -8.07, -8.32, 7.00, m_light, n_blades=14)
        utils.add_box(bm_lilac, x_axes[b_idx] + 0.22, x_axes[b_idx] + 0.34, -8.35, -8.04,
                      6.92, 10.29, mat_idx=m_lilac)

    objs = [
        utils.finalize_bmesh(bm_struct, "SM_CEMEI_Estrutura", collection, mat_list, parent=z_cemei),
        utils.finalize_bmesh(bm_ochre, "SM_CEMEI_Fachada_Ocre", collection, mat_list, parent=z_cemei),
        utils.finalize_bmesh(bm_lilac, "SM_CEMEI_Fachada_Lilas", collection, mat_list, parent=z_cemei),
        utils.finalize_bmesh(bm_metal, "SM_CEMEI_Esquadrias", collection, mat_list, parent=z_cemei),
        utils.finalize_bmesh(bm_glass, "SM_CEMEI_Vidros", collection, mat_list, parent=z_cemei),
        utils.finalize_bmesh(bm_wood, "SM_CEMEI_Madeira", collection, mat_list, parent=z_cemei),
    ]
    return [o for o in objs if o is not None]


def _build_passarelas(collection, z_pass, mats, mat_list, idx):
    """Build the two elevated covered skybridges connecting Bloco B and Bloco A."""
    bm_struct = bmesh.new()
    bm_metal = bmesh.new()
    bm_glass = bmesh.new()

    m_conc = idx["M_Concrete"]
    m_dark = idx["M_Dark_Metal"]
    m_glass = idx["M_Glass_Arch"]

    y0, y1 = -8.27, 8.27  # 0.07 m overlap into Bloco B (<= -8.2) and Bloco A (>= +8.2)

    for px0, px1 in (spec.PASSARELA_WEST_X, spec.PASSARELA_EAST_X):
        # 1. Floor slab (Z = 3.24 .. 3.52, >= 0.02 m offset from Bloco L2 slab 3.22..3.50)
        utils.add_box(bm_struct, px0 + 0.18, px1 - 0.18, y0, y1, 3.24, 3.52, mat_idx=m_conc)

        # Twin steel edge girders & courtyard steelwork stop at Y=±8.18 (clean 2 cm reveal to columns ±8.20)
        utils.add_box(bm_metal, px0, px0 + 0.22, y0 + 0.070, y1 - 0.070, 2.86, 3.56, mat_idx=m_dark)
        utils.add_box(bm_metal, px1 - 0.22, px1, y0 + 0.070, y1 - 0.070, 2.86, 3.56, mat_idx=m_dark)
        n_cross = 6
        for i in range(n_cross + 1):
            cy = y0 + 0.30 + i * ((y1 - y0 - 0.60) / n_cross)
            utils.add_box(bm_metal, px0 + 0.20, px1 - 0.20, cy - 0.07, cy + 0.07,
                          2.94, 3.26, mat_idx=m_dark)

        # 2. Glazed side curtain walls: sx clear of column face (-48.54 / +8.54) by >= 0.025 m
        n_seg = 8
        dy = (y1 - y0 - 0.16) / n_seg
        y_m_start = y0 + 0.08
        for sx in (px0 + 0.14, px1 - 0.14):
            utils.add_box(bm_metal, sx - 0.035, sx + 0.035, y0 + 0.085, y1 - 0.085,
                          3.54, 3.60, mat_idx=m_dark)
            utils.add_box(bm_metal, sx - 0.035, sx + 0.035, y0 + 0.085, y1 - 0.085,
                          4.55, 4.61, mat_idx=m_dark)
            utils.add_box(bm_metal, sx - 0.035, sx + 0.035, y0 + 0.085, y1 - 0.085,
                          6.67, 6.73, mat_idx=m_dark)
            for i in range(n_seg + 1):
                my = y_m_start + i * dy
                utils.add_box(bm_metal, sx - 0.055, sx + 0.055, my - 0.035, my + 0.035,
                              3.46, 6.80, mat_idx=m_dark)
            for i in range(n_seg):
                gy0 = y_m_start + i * dy + 0.016
                gy1 = y_m_start + (i + 1) * dy - 0.016
                utils.add_box(bm_glass, sx - 0.012, sx + 0.012, gy0, gy1, 3.58, 4.57, mat_idx=m_glass)
                utils.add_box(bm_glass, sx - 0.012, sx + 0.012, gy0, gy1, 4.59, 6.71, mat_idx=m_glass)

        # 3. Roof slab (Z = 6.75 .. 7.05) + slim parapets (inset X & Y by >= 0.02 m) + coping
        utils.add_box(bm_struct, px0, px1, y0, y1, 6.75, 7.05, mat_idx=m_conc)
        utils.add_box(bm_struct, px0 + 0.02, px0 + 0.18, y0 + 0.070, y1 - 0.070, 7.03, 7.28, mat_idx=m_conc)
        utils.add_box(bm_struct, px1 - 0.18, px1 - 0.02, y0 + 0.070, y1 - 0.070, 7.03, 7.28, mat_idx=m_conc)
        utils.add_box(bm_metal, px0, px0 + 0.20, y0 + 0.090, y1 - 0.090, 7.26, 7.31, mat_idx=m_dark)
        utils.add_box(bm_metal, px1 - 0.20, px1, y0 + 0.090, y1 - 0.090, 7.26, 7.31, mat_idx=m_dark)

    objs = [
        utils.finalize_bmesh(bm_struct, "SM_Passarela_Estrutura", collection, mat_list, parent=z_pass),
        utils.finalize_bmesh(bm_metal, "SM_Passarela_Esquadrias", collection, mat_list, parent=z_pass),
        utils.finalize_bmesh(bm_glass, "SM_Passarela_Vidros", collection, mat_list, parent=z_pass),
    ]
    return [o for o in objs if o is not None]


def build(collection, root_parent, mats: dict) -> list:
    """Create Zona_Bloco_CEMEI and Zona_Passarelas and build all architectural geometry."""
    mat_list, idx = _mat_index_map(mats)

    z_cemei = utils.create_empty(
        "Zona_Bloco_CEMEI",
        collection,
        parent=root_parent,
        props=spec.ZONES["Zona_Bloco_CEMEI"],
    )
    z_pass = utils.create_empty(
        "Zona_Passarelas",
        collection,
        parent=root_parent,
        props=spec.ZONES["Zona_Passarelas"],
    )

    objs = [z_cemei, z_pass]
    objs.extend(_build_bloco_cemei(collection, z_cemei, mats, mat_list, idx))
    objs.extend(_build_passarelas(collection, z_pass, mats, mat_list, idx))
    return objs
