"""Bloco Esportivo builder for CEU Modelo-Padrao (Zona_Bloco_Esportivo).

Builds the East Sports Block (X in [31.0, 52.6], Y in [-6.0, 37.2], 6 bays of 7.20 m):
- Bay 0 (Y in [-6.0, 1.2]): South stair & elevator core, West glazed lobby + steps
- Bay 1 (Y in [1.2, 8.4]): Locker rooms (Z=0.15..7.00) & mezzanine physical activity studios (Z=7.00..10.50) with glazed overlook
- Bays 2-5 Ground (Y in [8.4, 37.2], Z=0.00..3.50): Semi-Olympic Pool Hall (25.0 x 12.6 m) with glazed curtain walls & Sport-Blue brises
- Bays 2-5 Upper (Y in [8.4, 37.2], Z=3.50..12.10): Covered Multi-Sport Court with clerestory, steel trusses, pitched metallic roof & central ridge skylight
"""

import bmesh
import spec
import utils


def _add_hollow_rect_prism(bm, ox0, ox1, oy0, oy1, ix0, ix1, iy0, iy1, z0, z1, mat_idx=0, uv_scale=4.0):
    """Create a watertight hollow rectangular prism (e.g. pool deck surrounding a cutout) with zero overlapping faces."""
    uv_layer = utils._ensure_uv_layer(bm)
    ob = [
        bm.verts.new((ox0, oy0, z0)),
        bm.verts.new((ox1, oy0, z0)),
        bm.verts.new((ox1, oy1, z0)),
        bm.verts.new((ox0, oy1, z0)),
    ]
    ib = [
        bm.verts.new((ix0, iy0, z0)),
        bm.verts.new((ix1, iy0, z0)),
        bm.verts.new((ix1, iy1, z0)),
        bm.verts.new((ix0, iy1, z0)),
    ]
    ot = [
        bm.verts.new((ox0, oy0, z1)),
        bm.verts.new((ox1, oy0, z1)),
        bm.verts.new((ox1, oy1, z1)),
        bm.verts.new((ox0, oy1, z1)),
    ]
    it = [
        bm.verts.new((ix0, iy0, z1)),
        bm.verts.new((ix1, iy0, z1)),
        bm.verts.new((ix1, iy1, z1)),
        bm.verts.new((ix0, iy1, z1)),
    ]

    quads = []
    for i in range(4):
        ni = (i + 1) % 4
        # Top ring (+Z)
        quads.append((ot[i], ot[ni], it[ni], it[i]))
        # Bottom ring (-Z)
        quads.append((ib[i], ib[ni], ob[ni], ob[i]))
        # Outer wall
        quads.append((ob[i], ob[ni], ot[ni], ot[i]))
        # Inner cutout wall (faces inward toward cutout center)
        quads.append((it[i], it[ni], ib[ni], ib[i]))

    faces = []
    for q in quads:
        f = bm.faces.new(q)
        f.material_index = mat_idx
        f.normal_update()
        utils._box_uv_face(f, uv_layer, uv_scale)
        faces.append(f)
    return faces


def _add_roof_truss(bm, y_center, x_left, x_right, z_bot, z_eave, z_ridge, x_sky0, x_sky1, mat_idx):
    """Build an exposed pitched steel truss spanning X at y_center."""
    half_w = 0.08
    y0, y1 = y_center - half_w, y_center + half_w
    xc = (x_left + x_right) * 0.5

    def _roof_z(x):
        if x <= xc:
            t = (x - x_left) / max(1e-4, xc - x_left)
        else:
            t = (x_right - x) / max(1e-4, x_right - xc)
        return z_eave + t * (z_ridge - z_eave)

    # Bottom chord
    utils.add_box(bm, x_left, x_right, y0, y1, z_bot, z_bot + 0.14, mat_idx=mat_idx)

    # Left & right pitched top chords (meeting at ridge)
    ch_h = 0.14
    utils.add_quad_prism(
        bm,
        [(x_left, y0, z_eave - ch_h), (xc, y0, z_ridge - ch_h), (xc, y1, z_ridge - ch_h), (x_left, y1, z_eave - ch_h)],
        [(x_left, y0, z_eave), (xc, y0, z_ridge), (xc, y1, z_ridge), (x_left, y1, z_eave)],
        mat_idx=mat_idx,
    )
    utils.add_quad_prism(
        bm,
        [(xc, y0, z_ridge - ch_h), (x_right, y0, z_eave - ch_h), (x_right, y1, z_eave - ch_h), (xc, y1, z_ridge - ch_h)],
        [(xc, y0, z_ridge), (x_right, y0, z_eave), (x_right, y1, z_eave), (xc, y1, z_ridge)],
        mat_idx=mat_idx,
    )

    # Web verticals and diagonals across 8 panels
    n_panels = 8
    dx = (x_right - x_left) / n_panels
    w_web = 0.05
    for i in range(n_panels + 1):
        xi = x_left + i * dx
        zt = _roof_z(xi) - ch_h * 0.5
        utils.add_box(bm, xi - w_web, xi + w_web, y0 + 0.015, y1 - 0.015, z_bot + 0.12, zt, mat_idx=mat_idx)

    # Diagonals (symmetric Warren-Pratt pattern converging toward ridge)
    for i in range(n_panels):
        xa = x_left + i * dx
        xb = x_left + (i + 1) * dx
        za_b = z_bot + 0.10
        zb_b = z_bot + 0.10
        za_t = _roof_z(xa) - ch_h * 0.6
        zb_t = _roof_z(xb) - ch_h * 0.6
        if i < n_panels // 2:
            # Rise toward center: (xa, za_b) -> (xb, zb_t)
            x_end = xb - (0.06 if i + 1 == n_panels // 2 else 0.0)
            p0, p1 = (xa, za_b), (x_end, zb_t - (0.02 if i + 1 == n_panels // 2 else 0.0))
        else:
            # Rise toward center: (xb, zb_b) -> (xa, za_t)
            x_end = xa + (0.06 if i == n_panels // 2 else 0.0)
            p0, p1 = (xb, zb_b), (x_end, za_t)
        dw = 0.045
        utils.add_quad_prism(
            bm,
            [(p0[0] - dw, y0 + 0.032, p0[1]), (p0[0] + dw, y0 + 0.032, p0[1]),
             (p0[0] + dw, y1 - 0.032, p0[1]), (p0[0] - dw, y1 - 0.032, p0[1])],
            [(p1[0] - dw, y0 + 0.032, p1[1]), (p1[0] + dw, y0 + 0.032, p1[1]),
             (p1[0] + dw, y1 - 0.032, p1[1]), (p1[0] - dw, y1 - 0.032, p1[1])],
            mat_idx=mat_idx,
        )

    # Ridge collar tie under skylight opening (0.016 m proud in Y of chords)
    utils.add_box(bm, x_sky0 - 0.15, x_sky1 + 0.15, y0 - 0.016, y1 + 0.016, z_ridge - 0.20, z_ridge + 0.04, mat_idx=mat_idx)


def _add_curtain_wall_segment(bm_frame, bm_glass, axis, coord, s0, s1, z0, z1, sub_panels,
                              m_frame_idx, m_glass_idx, transoms=()):
    """Build a dark-metal mullioned glazed curtain wall along X ('Y' fixed) or Y ('X' fixed).

    Horizontal sills/headers/transoms are 0.020 m shallower per side than vertical mullions,
    and glass panes embed 0.015 m inside frames to prevent coplanar z-fighting.
    """
    mull_half_t = 0.04
    mull_half_d = 0.050
    trans_half_d = 0.030
    glass_half_d = 0.012
    embed = 0.015

    if axis == "Y":
        # Runs along Y at fixed X=coord
        utils.add_box(bm_frame, coord - trans_half_d, coord + trans_half_d, s0, s1, z0, z0 + 0.07, mat_idx=m_frame_idx)
        utils.add_box(bm_frame, coord - trans_half_d, coord + trans_half_d, s0, s1, z1 - 0.07, z1, mat_idx=m_frame_idx)
        for tz in transoms:
            utils.add_box(bm_frame, coord - trans_half_d, coord + trans_half_d, s0, s1, tz - 0.035, tz + 0.035, mat_idx=m_frame_idx)
        step = (s1 - s0) / sub_panels
        for i in range(sub_panels + 1):
            sy = s0 + i * step
            utils.add_box(bm_frame, coord - mull_half_d, coord + mull_half_d,
                          sy - mull_half_t, sy + mull_half_t, z0 + 0.02, z1 - 0.02, mat_idx=m_frame_idx)
        z_levels = [z0 + 0.07] + list(transoms) + [z1 - 0.07]
        for i in range(sub_panels):
            ga = s0 + i * step + mull_half_t - embed
            gb = s0 + (i + 1) * step - mull_half_t + embed
            for k in range(len(z_levels) - 1):
                za = z_levels[k] + (0.035 if k > 0 else 0.0) - embed
                zb = z_levels[k + 1] - (0.035 if k + 1 < len(z_levels) - 1 else 0.0) + embed
                if gb > ga + 0.05 and zb > za + 0.05:
                    utils.add_box(bm_glass, coord - glass_half_d, coord + glass_half_d,
                                  ga, gb, za, zb, mat_idx=m_glass_idx)
    else:
        # Runs along X at fixed Y=coord
        utils.add_box(bm_frame, s0, s1, coord - trans_half_d, coord + trans_half_d, z0, z0 + 0.07, mat_idx=m_frame_idx)
        utils.add_box(bm_frame, s0, s1, coord - trans_half_d, coord + trans_half_d, z1 - 0.07, z1, mat_idx=m_frame_idx)
        for tz in transoms:
            utils.add_box(bm_frame, s0, s1, coord - trans_half_d, coord + trans_half_d, tz - 0.035, tz + 0.035, mat_idx=m_frame_idx)
        step = (s1 - s0) / sub_panels
        for i in range(sub_panels + 1):
            sx = s0 + i * step
            utils.add_box(bm_frame, sx - mull_half_t, sx + mull_half_t,
                          coord - mull_half_d, coord + mull_half_d, z0 + 0.02, z1 - 0.02, mat_idx=m_frame_idx)
        z_levels = [z0 + 0.07] + list(transoms) + [z1 - 0.07]
        for i in range(sub_panels):
            ga = s0 + i * step + mull_half_t - embed
            gb = s0 + (i + 1) * step - mull_half_t + embed
            for k in range(len(z_levels) - 1):
                za = z_levels[k] + (0.035 if k > 0 else 0.0) - embed
                zb = z_levels[k + 1] - (0.035 if k + 1 < len(z_levels) - 1 else 0.0) + embed
                if gb > ga + 0.05 and zb > za + 0.05:
                    utils.add_box(bm_glass, ga, gb, coord - glass_half_d, coord + glass_half_d,
                                  za, zb, mat_idx=m_glass_idx)


def build(collection, root_parent, mats: dict) -> list:
    """Build Zona_Bloco_Esportivo and all merged Sport Block objects."""
    zone_empty = utils.create_empty(
        "Zona_Bloco_Esportivo",
        collection,
        parent=root_parent,
        props=spec.ZONES["Zona_Bloco_Esportivo"],
    )

    x0, x1, xc = spec.SPORT_X0, spec.SPORT_X1, spec.SPORT_XC  # 31.0, 52.6, 41.8
    y0, y1 = spec.SPORT_Y0, spec.SPORT_Y1                        # -6.0, 37.2
    y_axes = [y0 + j * spec.BAY_W for j in range(spec.SPORT_BAYS_Y + 1)]
    # Inset outer wall/slab boundary by 0.04 m so 0.56 m columns at x=31.26/52.34 & y=-5.74/36.94 stand proud (no z-fighting)
    wx0, wx1 = x0 + 0.04, x1 - 0.04   # 31.04 .. 52.56
    wy0, wy1 = y0 + 0.04, y1 - 0.04   # -5.96 .. 37.16

    # Column center positions
    col_xs = (31.26, 52.34)
    col_ys = [y0 + 0.26] + y_axes[1:-1] + [y1 - 0.26]
    col_half = 0.28  # 0.56 x 0.56 m piers

    # Separate BMesh buffers per merged output object
    bm_struct = bmesh.new()
    bm_blue = bmesh.new()
    bm_frames = bmesh.new()
    bm_glass = bmesh.new()
    bm_tiles = bmesh.new()
    bm_water = bmesh.new()
    bm_court = bmesh.new()
    bm_roof = bmesh.new()

    # Material index tables per mesh object
    m_struct = [mats["M_Concrete"], mats["M_Concrete_Dark"]]        # 0: concrete, 1: dark concrete
    m_blue = [mats["M_Sport_Blue"]]                                # 0: sport blue
    m_frames = [mats["M_Dark_Metal"], mats["M_Light_Metal"]]       # 0: dark metal, 1: light metal
    m_glass = [mats["M_Glass_Arch"]]                               # 0: architectural glass
    m_tiles = [mats["M_Pool_Tiles"]]                               # 0: pool tiles
    m_water = [mats["M_Water_Pool"]]                               # 0: pool water
    m_court = [mats["M_Court_Indoor"]]                             # 0: indoor court
    m_roof = [mats["M_Light_Metal"], mats["M_Dark_Metal"]]         # 0: light metal, 1: dark metal

    # ==========================================================================
    # 1. STRUCTURAL GRID (Columns, Spine Piers, West Steps)
    # ==========================================================================
    for cy in col_ys:
        for cx in col_xs:
            utils.add_box(bm_struct, cx - col_half, cx + col_half,
                          cy - col_half, cy + col_half, -0.06, 10.65, mat_idx=0)

    # Intermediate spine piers (x = 41.80) in Bays 0-1 (axes 1, 2, 3) + North gable spine pier (axis 7)
    for cy in (col_ys[0], col_ys[1], col_ys[2], col_ys[-1]):
        utils.add_box(bm_struct, xc - col_half, xc + col_half,
                      cy - col_half, cy + col_half, -0.06, 10.65, mat_idx=0)

    # West entrance steps (X = 30.26 .. 31.04, Z = -0.08 -> 0.115 stepping cleanly to 0.15 slab)
    utils.add_box(bm_struct, 30.26, 30.65, -5.20, 0.50, -0.08, 0.055, mat_idx=1)
    utils.add_box(bm_struct, 30.65, 31.06, -5.20, 0.50, -0.08, 0.115, mat_idx=1)

    # ==========================================================================
    # 2. BAY 0 (Y in [-6.0, 1.2]): SOUTH STAIR & ELEVATOR CORE
    # ==========================================================================
    bay0_y1 = y_axes[1]  # 1.20
    # Ground floor slab (Bays 0 & 1 continuous; bottom Z=-0.07 clear of plaza & column bottoms)
    utils.add_box(bm_struct, wx0, wx1, wy0, y_axes[2], -0.07, 0.15, mat_idx=0)

    # Bay 0 & Bay 1 Level 2 (continuous across Bay 0 North + Bay 1 + Bays 2-5) & Level 3 slabs
    # Stairwell landings are 0.015 m recessed vertically (zb-0.015 .. z_top-0.015) and overlap 0.02 m into rim/main slab & elevator walls
    for z_top, n_y1 in ((spec.Z_LVL2, wy1), (spec.Z_LVL3, y_axes[2])):
        zb = z_top - spec.SLAB_THICK
        # Main continuous slab from Y = -1.90 northwards
        utils.add_box(bm_struct, wx0, wx1, -1.90, n_y1, zb, z_top, mat_idx=0)
        # South rim strip inside South wall (Y in [-5.72, -5.30])
        utils.add_box(bm_struct, wx0, wx1, -5.72, -5.30, zb - 0.015, z_top - 0.015, mat_idx=0)
        # West landing strip (X in [31.04, 33.20], Y in [-5.32, -1.88])
        utils.add_box(bm_struct, wx0, 33.20, -5.32, -1.88, zb - 0.030, z_top - 0.030, mat_idx=0)
        # Center spine strip around elevator (open shaft [40.40..43.20] x [-5.30..-2.50]), embedded 0.02 m into elevator walls & slabs
        utils.add_box(bm_struct, 39.80, 43.80, -2.52, -1.88, zb - 0.030, z_top - 0.030, mat_idx=0)
        utils.add_box(bm_struct, 39.80, 40.42, -5.32, -2.50, zb - 0.045, z_top - 0.045, mat_idx=0)
        utils.add_box(bm_struct, 43.18, 43.80, -5.32, -2.50, zb - 0.045, z_top - 0.045, mat_idx=0)
        # East landing strip (X in [50.40, wx1], Y in [-5.32, -1.88])
        utils.add_box(bm_struct, 50.40, wx1, -5.32, -1.88, zb - 0.030, z_top - 0.030, mat_idx=0)

    # Scissor / U-turn stairs in West & East stairwells (0.15 -> 3.50 -> 7.00)
    for sx0, sx1, land_x0, land_x1, f_dir in (
        (33.18, 38.00, 37.98, 39.82, 1),   # West stairwell
        (45.60, 50.42, 43.78, 45.62, -1),  # East stairwell
    ):
        for za, zb in ((0.15, spec.Z_LVL2), (spec.Z_LVL2, spec.Z_LVL3)):
            zm = (za + zb) * 0.5
            # Lower flight to mid-landing
            utils.add_stair_flight(bm_struct, sx0, sx1, -5.15, -3.70, za, zm,
                                   steps=10, axis="X", dir_sign=f_dir, mat_idx=0)
            # Mid-landing
            utils.add_box(bm_struct, land_x0, land_x1, -5.25, -1.95, zm - 0.22, zm, mat_idx=0)
            # Upper flight from mid-landing
            utils.add_stair_flight(bm_struct, sx0, sx1, -3.50, -2.05, zm, zb,
                                   steps=10, axis="X", dir_sign=-f_dir, mat_idx=0)

    # Elevator Core (X in [40.40, 43.20], Y in [-5.30, -2.50], Z = 0.13 .. 10.65)
    # West, East, South walls full height (embedded 2 cm into ground slab); North wall with door openings on each floor
    utils.add_box(bm_struct, 40.40, 40.62, -5.30, -2.50, 0.13, 10.65, mat_idx=0)
    utils.add_box(bm_struct, 42.98, 43.20, -5.30, -2.50, 0.13, 10.65, mat_idx=0)
    utils.add_box(bm_struct, 40.60, 43.00, -5.30, -5.08, 0.13, 10.65, mat_idx=0)
    for z_flr, z_ceil in ((0.15, 3.22), (3.50, 6.72), (7.00, 10.22)):
        # Door jambs & lintel on North face (doorway X in [41.15, 42.45], height 2.30 m)
        utils.add_box(bm_struct, 40.60, 41.15, -2.72, -2.50, z_flr - 0.02, z_ceil + 0.02, mat_idx=0)
        utils.add_box(bm_struct, 42.45, 43.00, -2.72, -2.50, z_flr - 0.02, z_ceil + 0.02, mat_idx=0)
        utils.add_box(bm_struct, 41.13, 42.47, -2.72, -2.50, z_flr + 2.30, z_ceil + 0.02, mat_idx=0)
        # Elevator doors in dark metal (embedded 2 cm into jambs and slab)
        utils.add_box(bm_frames, 41.13, 42.47, -2.65, -2.59, z_flr - 0.02, z_flr + 2.28, mat_idx=0)

    # Bay 0 exterior concrete South & East enclosure walls (proud of slabs so zero coplanar faces)
    utils.add_box(bm_struct, 31.54, 52.06, -5.98, -5.70, 0.13, 10.50, mat_idx=0)
    # South architectural accent relief on Bay 0 South concrete wall (Y = -6.0):
    # Twin dark-metal pilasters + horizontal shelves + Sport-Blue vertical louver bay + SW entrance canopy
    utils.add_box(bm_frames, 34.20, 34.48, -6.26, -5.94, 0.16, 10.46, mat_idx=0)
    utils.add_box(bm_frames, 49.12, 49.40, -6.26, -5.94, 0.16, 10.46, mat_idx=0)
    for sz in (1.20, 3.45, 6.95, 9.80):
        utils.add_box(bm_frames, 34.44, 49.16, -6.22, -5.92, sz - 0.05, sz + 0.05, mat_idx=0)
    for bi in range(21):
        bx = 34.80 + bi * (14.00 / 20.0)
        utils.add_box(bm_blue, bx - 0.03, bx + 0.03, -6.19, -5.97, 1.22, 9.82, mat_idx=0)
    # SW architectural steel entrance canopy wrapping South bay & West lobby (embedded into columns)
    utils.add_box(bm_frames, 30.08, 31.06, -6.78, 0.86, 3.28, 3.44, mat_idx=0)
    utils.add_box(bm_frames, 31.02, 34.24, -6.76, -5.98, 3.31, 3.41, mat_idx=0)
    for ty_rod in (-5.40, -1.80, 0.40):
        utils.add_quad_prism(
            bm_frames,
            [(30.35, ty_rod - 0.02, 3.42), (30.41, ty_rod - 0.02, 3.42),
             (30.41, ty_rod + 0.02, 3.42), (30.35, ty_rod + 0.02, 3.42)],
            [(31.00, ty_rod - 0.02, 4.55), (31.06, ty_rod - 0.02, 4.55),
             (31.06, ty_rod + 0.02, 4.55), (31.00, ty_rod + 0.02, 4.55)],
            mat_idx=1,
        )

    # East wall with horizontal stairwell window slots per floor (X = 52.34 .. 52.60 proud of wx1=52.56)
    for z_flr, z_ceil in ((0.15, 3.22), (3.50, 6.72), (7.00, 10.22)):
        utils.add_box(bm_struct, 52.34, 52.60, -5.45, 0.90, z_flr - 0.02, z_flr + 1.15, mat_idx=0)
        utils.add_box(bm_struct, 52.34, 52.60, -5.45, 0.90, z_flr + 2.35, z_ceil + 0.02, mat_idx=0)
        utils.add_box(bm_struct, 52.34, 52.60, -5.45, -3.70, z_flr + 1.13, z_flr + 2.37, mat_idx=0)
        utils.add_box(bm_struct, 52.34, 52.60, -1.60, 0.90, z_flr + 1.13, z_flr + 2.37, mat_idx=0)
        _add_curtain_wall_segment(bm_frames, bm_glass, "Y", 52.47, -3.72, -1.58,
                                  z_flr + 1.13, z_flr + 2.37, 2, 0, 0)

    # Bay 0 West Glazed Lobby Facade (X = 31.16, Y in [-5.44, 0.90])
    for z_flr, z_ceil in ((0.15, 3.22), (3.50, 6.72), (7.00, 10.22)):
        _add_curtain_wall_segment(bm_frames, bm_glass, "Y", 31.16, -5.44, 0.90,
                                  z_flr - 0.02, z_ceil + 0.02, 4, 0, 0, transoms=(z_flr + 2.35,))

    # ==========================================================================
    # 3. BAY 1 (Y in [1.2, 8.4]): LOCKER ROOMS & MEZZANINE PHYSICAL ACTIVITY STUDIOS
    # ==========================================================================
    bay1_y0, bay1_y1 = y_axes[1], y_axes[2]  # 1.20 .. 8.40

    # Level 3 slab already spans [-1.90, 8.40] above; Level 2 spans [-1.90, wy1] above

    # Locker rooms Ground (0.15..3.22) & Level 2 (3.50..6.72) interior partitions + Bay 1 exterior facades
    for z_flr, z_ceil, is_mezz_overlook in ((0.15, 3.22, False), (spec.Z_LVL2, 6.72, True)):
        # Central divider wall between Male & Female locker rooms (embed 2 cm in slabs)
        utils.add_box(bm_struct, xc - 0.10, xc + 0.10, 2.60, 7.60, z_flr - 0.02, z_ceil + 0.02, mat_idx=0)
        # Partition dividing Bay 0 corridor from locker block (with side doors)
        utils.add_box(bm_struct, 33.40, 50.20, 1.50, 1.70, z_flr - 0.02, z_ceil + 0.02, mat_idx=0)
        # North wall separating locker rooms from Pool Hall / Court (with West & East entry portals)
        utils.add_box(bm_struct, 34.20, 49.40, 8.18, 8.38, z_flr - 0.02,
                      (z_ceil + 0.02) if not is_mezz_overlook else (z_flr + 1.15), mat_idx=0)
        if is_mezz_overlook:
            # Glazed overlook band on Level 2 (Z = 4.65 .. 6.70)
            _add_curtain_wall_segment(bm_frames, bm_glass, "X", 8.28, 34.22, 49.38,
                                      z_flr + 1.13, z_ceil + 0.02, 6, 0, 0)
            # Door frames to court on West & East sides (offset Y & inset X from curtain wall)
            utils.add_box(bm_frames, 31.60, 34.18, 8.21, 8.35, z_flr + 2.35, z_ceil + 0.02, mat_idx=0)
            utils.add_box(bm_frames, 49.42, 52.00, 8.21, 8.35, z_flr + 2.35, z_ceil + 0.02, mat_idx=0)

        # West & East exterior walls of Bay 1: Sport-Blue lower panel + high clerestory glazing
        sill_z = z_flr + 2.05
        for side_x in (31.18, 52.42):
            utils.add_box(bm_blue, side_x - 0.10, side_x + 0.10, 1.50, 8.10, z_flr - 0.015, sill_z, mat_idx=0)
            _add_curtain_wall_segment(bm_frames, bm_glass, "Y", side_x, 1.54, 8.06,
                                      sill_z - 0.015, z_ceil + 0.02, 4, 0, 0)

    # Level 3 (Z = 7.00 .. 10.50): Mezzanine Physical Activity Studios (01 & 02) with panoramic glazed overlook
    z_m0, z_m1 = spec.Z_LVL3, 10.22
    # Central spine partition between Studio 01 (East) & Studio 02 (West)
    utils.add_box(bm_struct, xc - 0.11, xc + 0.11, 1.52, 8.18, z_m0 - 0.02, z_m1 + 0.02, mat_idx=0)
    # South access wall with double doors from Bay 0 corridor
    utils.add_box(bm_struct, 34.00, 41.68, 1.48, 1.68, z_m0 - 0.02, z_m1 + 0.02, mat_idx=0)
    utils.add_box(bm_struct, 41.92, 49.60, 1.48, 1.68, z_m0 - 0.02, z_m1 + 0.02, mat_idx=0)
    # Glazed overlook into the Multi-Sport Court at Y = 8.28 (knee wall Z = 7.00 .. 7.90, glass Z = 7.90 .. 10.22)
    utils.add_box(bm_struct, 31.56, 41.50, 8.16, 8.38, z_m0 - 0.02, z_m0 + 0.90, mat_idx=0)
    utils.add_box(bm_struct, 42.10, 52.04, 8.16, 8.38, z_m0 - 0.02, z_m0 + 0.90, mat_idx=0)
    _add_curtain_wall_segment(bm_frames, bm_glass, "X", 8.28, 31.60, 41.46,
                              z_m0 + 0.88, z_m1 + 0.02, 5, 0, 0, transoms=(z_m0 + 2.30,))
    _add_curtain_wall_segment(bm_frames, bm_glass, "X", 8.28, 42.14, 52.00,
                              z_m0 + 0.88, z_m1 + 0.02, 5, 0, 0, transoms=(z_m0 + 2.30,))
    # Exterior West & East Studio facades (Sport-Blue lower/upper bands + panoramic window)
    for side_x in (31.18, 52.42):
        utils.add_box(bm_blue, side_x - 0.10, side_x + 0.10, 1.50, 8.10, z_m0 - 0.015, z_m0 + 0.85, mat_idx=0)
        _add_curtain_wall_segment(bm_frames, bm_glass, "Y", side_x, 1.54, 8.06,
                                  z_m0 + 0.83, 9.77, 4, 0, 0)
        utils.add_box(bm_blue, side_x - 0.10, side_x + 0.10, 1.50, 8.10, 9.75, 10.55, mat_idx=0)

    # Bays 0-1 Flat Concrete Roof Slab (inset inside parapets) & Perimeter Parapet (no overlapping faces)
    utils.add_box(bm_struct, 31.30, 52.30, -5.73, bay1_y1, spec.Z_ROOF - spec.SLAB_THICK, spec.Z_ROOF, mat_idx=0)
    utils.add_box(bm_struct, wx0, wx1, wy0, -5.74, 10.48, 11.15, mat_idx=0)
    utils.add_box(bm_struct, wx0, 31.26, -5.69, bay1_y1, spec.Z_ROOF - spec.SLAB_THICK - 0.015, 11.15, mat_idx=0)
    utils.add_box(bm_struct, 52.34, wx1, -5.69, bay1_y1, spec.Z_ROOF - spec.SLAB_THICK - 0.015, 11.15, mat_idx=0)

    # ==========================================================================
    # 4. BAYS 2-5 GROUND FLOOR (Y in [8.4, 37.2]): SEMI-OLYMPIC POOL HALL
    # ==========================================================================
    pool_x0, pool_x1 = 35.50, 48.10   # 12.6 m wide
    pool_y0, pool_y1 = 10.30, 35.30   # 25.0 m long
    wall_t = 0.20

    # Surrounding pool deck (Z = -0.04 .. +0.15, starts at Y=8.42 clear of Bay 0-1 ground slab at 8.40)
    _add_hollow_rect_prism(
        bm_struct,
        wx0, wx1, bay1_y1 + 0.02, wy1,
        pool_x0 - wall_t, pool_x1 + wall_t, pool_y0 - wall_t, pool_y1 + wall_t,
        -0.04, 0.15, mat_idx=0,
    )

    # Ceramic pool basin (bottom Z = -0.95..-0.80, 4 inner walls Z = -0.80..+0.15)
    utils.add_box(bm_tiles, pool_x0 - wall_t, pool_x1 + wall_t, pool_y0 - wall_t, pool_y1 + wall_t,
                  -0.95, -0.80, mat_idx=0, uv_scale=2.0)
    _add_hollow_rect_prism(
        bm_tiles,
        pool_x0 - wall_t, pool_x1 + wall_t, pool_y0 - wall_t, pool_y1 + wall_t,
        pool_x0, pool_x1, pool_y0, pool_y1,
        -0.80, 0.15, mat_idx=0, uv_scale=2.0,
    )

    # Translucent turquoise water volume (0.02 m inset from walls/floor to prevent z-fighting)
    utils.add_box(bm_water, pool_x0 + 0.02, pool_x1 - 0.02, pool_y0 + 0.02, pool_y1 - 0.02,
                  -0.78, 0.08, mat_idx=0, uv_scale=3.0)

    # 4 Pool lane dividers (5 lanes of 2.52 m) anchored to South & North tile walls
    lane_w = (pool_x1 - pool_x0) / 5.0
    for i in range(1, 5):
        lx = pool_x0 + i * lane_w
        # Continuous stainless steel tension cable
        utils.add_box(bm_frames, lx - 0.015, lx + 0.015, pool_y0 - 0.02, pool_y1 + 0.02,
                      0.065, 0.095, mat_idx=1)
        # Anchors embedded in South & North tile walls
        utils.add_box(bm_frames, lx - 0.05, lx + 0.05, pool_y0 - 0.06, pool_y0 + 0.05,
                      0.03, 0.14, mat_idx=1)
        utils.add_box(bm_frames, lx - 0.05, lx + 0.05, pool_y1 - 0.05, pool_y1 + 0.06,
                      0.03, 0.14, mat_idx=1)
        # Alternating Sport-Blue & Light-Metal floating buoys along cable
        y_cur = pool_y0 + 0.25
        idx_seg = 0
        while y_cur + 0.36 < pool_y1 - 0.20:
            if idx_seg % 3 == 0:
                utils.add_box(bm_frames, lx - 0.05, lx + 0.05, y_cur, y_cur + 0.36,
                              0.035, 0.125, mat_idx=1)
            else:
                utils.add_box(bm_blue, lx - 0.05, lx + 0.05, y_cur, y_cur + 0.36,
                              0.035, 0.125, mat_idx=0)
            y_cur += 0.56
            idx_seg += 1

    # 5 Starting blocks at South pool deck + 2 Stainless Pool Ladders
    for i in range(5):
        bx = pool_x0 + (i + 0.5) * lane_w
        utils.add_box(bm_struct, bx - 0.22, bx + 0.22, pool_y0 - 0.65, pool_y0 - 0.15,
                      0.12, 0.52, mat_idx=0)
        utils.add_box(bm_frames, bx - 0.24, bx + 0.24, pool_y0 - 0.67, pool_y0 - 0.13,
                      0.50, 0.56, mat_idx=1)

    for lad_x, lad_y, dir_x in ((pool_x0, 12.20, 1), (pool_x1, 33.40, -1)):
        for dy in (-0.22, 0.22):
            # Vertical rails down into pool (0.06 m X x 0.056 m Y)
            rx0 = min(lad_x + dir_x * 0.03, lad_x + dir_x * 0.09)
            rx1 = max(lad_x + dir_x * 0.03, lad_x + dir_x * 0.09)
            utils.add_box(bm_frames, rx0, rx1, lad_y + dy - 0.028, lad_y + dy + 0.028, -0.60, 0.72, mat_idx=1)
            # Top curved bar (0.016 m thinner in Y than vertical rails)
            bx0 = min(lad_x - dir_x * 0.34, lad_x + dir_x * 0.06)
            bx1 = max(lad_x - dir_x * 0.34, lad_x + dir_x * 0.06)
            utils.add_box(bm_frames, bx0, bx1, lad_y + dy - 0.012, lad_y + dy + 0.012, 0.66, 0.70, mat_idx=1)
            # Deck anchor leg (embedded 3 cm into 0.15 deck)
            dx0 = min(lad_x - dir_x * 0.36, lad_x - dir_x * 0.30)
            dx1 = max(lad_x - dir_x * 0.36, lad_x - dir_x * 0.30)
            utils.add_box(bm_frames, dx0, dx1, lad_y + dy - 0.028, lad_y + dy + 0.028, 0.12, 0.72, mat_idx=1)
        for rz in (-0.40, -0.15, 0.10):
            sx0 = min(lad_x + dir_x * 0.046, lad_x + dir_x * 0.074)
            sx1 = max(lad_x + dir_x * 0.046, lad_x + dir_x * 0.074)
            utils.add_box(bm_frames, sx0, sx1, lad_y - 0.21, lad_y + 0.21, rz - 0.015, rz + 0.015, mat_idx=1)

    # Pool Hall Floor-to-Ceiling Glazed Curtain Walls & Sport-Blue Vertical Brises (Bays 2-5)
    # West & East facades
    for j in range(2, 6):
        by0 = col_ys[j] + col_half + 0.04
        by1 = col_ys[j + 1] - col_half - 0.04
        for side_x, br_x0, br_x1, rail_x0, rail_x1 in (
            (31.26, 30.80, 31.08, 30.86, 31.23),   # West (rail embeds into mullions & brises)
            (52.34, 52.52, 52.80, 52.37, 52.74),   # East
        ):
            _add_curtain_wall_segment(bm_frames, bm_glass, "Y", side_x, by0, by1,
                                      0.13, 3.23, 4, 0, 0, transoms=(2.35,))
            # Continuous top & bottom steel rails anchoring brises to columns/curtain wall
            utils.add_box(bm_frames, rail_x0, rail_x1, col_ys[j] + col_half - 0.02,
                          col_ys[j + 1] - col_half + 0.02, 0.22, 0.27, mat_idx=0)
            utils.add_box(bm_frames, rail_x0, rail_x1, col_ys[j] + col_half - 0.02,
                          col_ys[j + 1] - col_half + 0.02, 3.09, 3.14, mat_idx=0)
            # Sport-Blue vertical brise fins (7 per bay)
            n_fins = 7
            for fi in range(n_fins):
                fy = by0 + (fi + 0.5) * (by1 - by0) / n_fins
                utils.add_box(bm_blue, br_x0, br_x1, fy - 0.03, fy + 0.03, 0.20, 3.16, mat_idx=0)

    # North facade of Pool Hall (between West/Center/East piers)
    for nx0, nx1 in ((31.58, xc - col_half - 0.04), (xc + col_half + 0.04, 52.02)):
        _add_curtain_wall_segment(bm_frames, bm_glass, "X", 36.94, nx0, nx1,
                                  0.13, 3.23, 5, 0, 0, transoms=(2.35,))
        utils.add_box(bm_frames, nx0 - 0.04, nx1 + 0.04, 36.97, 37.34, 0.22, 0.27, mat_idx=0)
        utils.add_box(bm_frames, nx0 - 0.04, nx1 + 0.04, 36.97, 37.34, 3.09, 3.14, mat_idx=0)
        n_fins = 9
        for fi in range(n_fins):
            fx = nx0 + (fi + 0.5) * (nx1 - nx0) / n_fins
            utils.add_box(bm_blue, fx - 0.03, fx + 0.03, 37.12, 37.40, 0.20, 3.16, mat_idx=0)

    # ==========================================================================
    # 5. BAYS 2-5 UPPER FLOOR (Z = 3.50 .. 12.10): COVERED MULTI-SPORT COURT
    # ==========================================================================
    # Perimeter tie beams between columns under the continuous Level 2 floor slab (Z = 2.95 .. 3.24)
    for j in range(2, 6):
        by0 = col_ys[j] + col_half + 0.02
        by1 = col_ys[j + 1] - col_half - 0.02
        utils.add_box(bm_struct, 31.08, 31.48, by0, by1, 2.95, 3.24, mat_idx=0)
        utils.add_box(bm_struct, 52.12, 52.52, by0, by1, 2.95, 3.24, mat_idx=0)
    for nx0, nx1 in ((31.56, xc - col_half - 0.02), (xc + col_half + 0.02, 52.04)):
        utils.add_box(bm_struct, nx0, nx1, 36.74, 37.12, 2.95, 3.24, mat_idx=0)

    # Raised Multi-Sport Court Playing Surface (X in [33.0, 50.6], Y in [9.8, 35.8], Z = 3.50 .. 3.54)
    # Rotate top face UVs so the 1024x512 T_Court_Indoor_BC.png long axis aligns with Y (South -> North)
    cx0, cx1 = 33.00, 50.60
    cy0, cy1 = 9.80, 35.80
    court_faces = utils.add_box(bm_court, cx0, cx1, cy0, cy1, 3.50, 3.54, mat_idx=0, top_uv_01=True)
    uv_court = utils._ensure_uv_layer(bm_court)
    cdx = cx1 - cx0
    cdy = cy1 - cy0
    for f in court_faces:
        if f.normal.z > 0.9:
            for l in f.loops:
                co = l.vert.co
                l[uv_court].uv = ((co.y - cy0) / cdy, (co.x - cx0) / cdx)

    # Indoor Futsal Goals & Basketball Backboards at South (Y=9.8) & North (Y=35.8) ends
    for end_y, dir_y in ((cy0, 1), (cy1, -1)):
        # Futsal goal (3.0 m wide x 2.0 m high x 0.80 m deep) seated into court slab; rails >= 0.016 m thinner than posts
        gy_front = end_y + dir_y * 0.12
        gy_back = end_y - dir_y * 0.68
        fy_f0, fy_f1 = min(gy_front, gy_front + dir_y * 0.084), max(gy_front, gy_front + dir_y * 0.084)
        fy_b0, fy_b1 = min(gy_back, gy_back + dir_y * 0.064), max(gy_back, gy_back + dir_y * 0.064)
        fy_m0, fy_m1 = min(gy_front + dir_y * 0.018, gy_front + dir_y * 0.066), max(gy_front + dir_y * 0.018, gy_front + dir_y * 0.066)
        for gx in (xc - 1.50, xc + 1.50):
            # Front post (0.084 x 0.084, embedded below 3.50 slab top)
            utils.add_box(bm_frames, gx - 0.042, gx + 0.042, fy_f0, fy_f1, 3.46, 5.54, mat_idx=1)
            # Back post (0.064 x 0.064, embedded below 3.50 slab top)
            utils.add_box(bm_frames, gx - 0.032, gx + 0.032, fy_b0, fy_b1, 3.46, 5.20, mat_idx=1)
            # Side bottom & top support bars (0.032 m wide, trimmed clear of front/back horizontal bars)
            utils.add_box(bm_frames, gx - 0.016, gx + 0.016, min(fy_f0, fy_b0) + 0.04,
                          max(fy_f1, fy_b1) - 0.04, 3.53, 3.59, mat_idx=1)
            utils.add_box(bm_frames, gx - 0.016, gx + 0.016, min(fy_f0, fy_b0) + 0.04,
                          max(fy_f1, fy_b1) - 0.04, 5.14, 5.49, mat_idx=1)
        # Front crossbar (thinner in Y and lower than post top)
        utils.add_box(bm_frames, xc - 1.50, xc + 1.50, fy_m0, fy_m1, 5.45, 5.52, mat_idx=1)
        # Back ground bar (thinner in Y & lower Z)
        utils.add_box(bm_frames, xc - 1.50, xc + 1.50,
                      min(gy_back + dir_y * 0.018, gy_back + dir_y * 0.046),
                      max(gy_back + dir_y * 0.018, gy_back + dir_y * 0.046), 3.51, 3.56, mat_idx=1)

        # Basketball stanchion behind goal + cantilevered backboard (anchored into Z = 3.50 slab)
        post_y = end_y - dir_y * 0.90
        board_y = end_y + dir_y * 0.85
        utils.add_box(bm_frames, xc - 0.09, xc + 0.09, post_y - 0.09, post_y + 0.09, 3.46, 6.96, mat_idx=0)
        utils.add_box(bm_frames, xc - 0.065, xc + 0.065,
                      min(post_y, board_y - dir_y * 0.025), max(post_y, board_y - dir_y * 0.025),
                      6.78, 6.93, mat_idx=0)
        # Backboard frame (vertical stiles 0.064 m deep, horizontal rails 0.032 m deep inset in X) & glass
        utils.add_box(bm_frames, xc - 0.92, xc - 0.86, board_y - 0.032, board_y + 0.032, 6.45, 7.50, mat_idx=1)
        utils.add_box(bm_frames, xc + 0.86, xc + 0.92, board_y - 0.032, board_y + 0.032, 6.45, 7.50, mat_idx=1)
        utils.add_box(bm_frames, xc - 0.86, xc + 0.86, board_y - 0.016, board_y + 0.016, 6.45, 6.51, mat_idx=1)
        utils.add_box(bm_frames, xc - 0.86, xc + 0.86, board_y - 0.016, board_y + 0.016, 7.44, 7.50, mat_idx=1)
        utils.add_box(bm_glass, xc - 0.88, xc + 0.88, board_y - 0.008, board_y + 0.008, 6.49, 7.46, mat_idx=0)
        # Hoop rim
        rim_y = board_y + dir_y * 0.30
        utils.add_box(bm_frames, xc - 0.23, xc + 0.23,
                      min(board_y + dir_y * 0.012, rim_y + dir_y * 0.15),
                      max(board_y + dir_y * 0.012, rim_y + dir_y * 0.15), 6.54, 6.58, mat_idx=0)

    # Upper Court Enclosure: Sport-Blue Bands (3.48..5.42 & 9.58..10.58) + Tall Clerestory Glazing (5.40..9.60)
    for j in range(2, 6):
        by0 = col_ys[j] + col_half + 0.02
        by1 = col_ys[j + 1] - col_half - 0.02
        for wall_x, cw_x in ((31.20, 31.24), (52.40, 52.36)):
            utils.add_box(bm_blue, wall_x - 0.12, wall_x + 0.12, by0, by1, 3.48, 5.42, mat_idx=0)
            _add_curtain_wall_segment(bm_frames, bm_glass, "Y", cw_x, by0 + 0.04, by1 - 0.04,
                                      5.40, 9.60, 4, 0, 0, transoms=(6.80, 8.20))
            utils.add_box(bm_blue, wall_x - 0.12, wall_x + 0.12, by0, by1, 9.58, 10.58, mat_idx=0)

    # North facade of Upper Court
    for nx0, nx1 in ((31.56, xc - col_half - 0.02), (xc + col_half + 0.02, 52.04)):
        utils.add_box(bm_blue, nx0, nx1, 36.86, 37.10, 3.48, 5.42, mat_idx=0)
        _add_curtain_wall_segment(bm_frames, bm_glass, "X", 36.98, nx0 + 0.04, nx1 - 0.04,
                                  5.40, 9.60, 5, 0, 0, transoms=(6.80, 8.20))
        utils.add_box(bm_blue, nx0, nx1, 36.86, 37.10, 9.58, 10.58, mat_idx=0)

    # ==========================================================================
    # 6. EXPOSED STEEL TRUSSES, PITCHED METALLIC ROOF & RIDGE SKYLIGHT LANTERNIM
    # ==========================================================================
    sky_x0, sky_x1 = 40.30, 43.30
    roof_y0, roof_y1 = 8.32, 37.28
    eave_x0, eave_x1 = 30.88, 52.72
    z_eave_bot, z_eave_top = 10.50, 10.64
    z_sky_bot, z_sky_top = 11.28, 11.42
    z_ridge_truss = 11.34

    # 5 Main Steel Roof Trusses at structural axes (Bays 2-5, clear of end gables)
    for ty in (8.82, 15.60, 22.80, 30.00, 36.66):
        _add_roof_truss(bm_roof, ty, 31.30, 52.30, 9.78, 10.50, z_ridge_truss, sky_x0, sky_x1, mat_idx=1)

    # Longitudinal steel roof purlins supporting roof deck
    for px in (33.50, 36.00, 38.50, 40.28, 43.32, 45.10, 47.60, 50.10):
        t_slope = (px - eave_x0) / (xc - eave_x0) if px < xc else (eave_x1 - px) / (eave_x1 - xc)
        pz = z_eave_bot + t_slope * (z_ridge_truss - z_eave_bot) - 0.08
        utils.add_box(bm_roof, px - 0.05, px + 0.05, 8.42, 37.04, pz - 0.12, pz, mat_idx=1)

    # Gable trapezoid infills at South (Y=8.38..8.62) and North (Y=36.82..37.14) under roof slopes
    for gy0, gy1 in ((8.38, 8.62), (36.82, 37.14)):
        # West half gable (31.30 -> 40.30)
        utils.add_quad_prism(
            bm_blue,
            [(31.30, gy0, 10.50), (sky_x0, gy0, 10.50), (sky_x0, gy1, 10.50), (31.30, gy1, 10.50)],
            [(31.30, gy0, 10.58), (sky_x0, gy0, 11.30), (sky_x0, gy1, 11.30), (31.30, gy1, 10.58)],
            mat_idx=0,
        )
        # East half gable (43.30 -> 52.30)
        utils.add_quad_prism(
            bm_blue,
            [(sky_x1, gy0, 10.50), (52.30, gy0, 10.50), (52.30, gy1, 10.50), (sky_x1, gy1, 10.50)],
            [(sky_x1, gy0, 11.30), (52.30, gy0, 10.58), (52.30, gy1, 10.58), (sky_x1, gy1, 11.30)],
            mat_idx=0,
        )
        # Center end wall under skylight (40.31 -> 43.29, inset in Y to prevent coplanar side overlap)
        utils.add_box(bm_blue, sky_x0 + 0.01, sky_x1 - 0.01, gy0 + 0.02, gy1 - 0.02, 10.50, 11.35, mat_idx=0)

    # Slightly crowned/pitched metallic roof deck (M_Light_Metal, leaving [40.30, 43.30] open for skylight)
    utils.add_quad_prism(
        bm_roof,
        [(eave_x0, roof_y0, z_eave_bot), (sky_x0, roof_y0, z_sky_bot),
         (sky_x0, roof_y1, z_sky_bot), (eave_x0, roof_y1, z_eave_bot)],
        [(eave_x0, roof_y0, z_eave_top), (sky_x0, roof_y0, z_sky_top),
         (sky_x0, roof_y1, z_sky_top), (eave_x0, roof_y1, z_eave_top)],
        mat_idx=0,
    )
    utils.add_quad_prism(
        bm_roof,
        [(sky_x1, roof_y0, z_sky_bot), (eave_x1, roof_y0, z_eave_bot),
         (eave_x1, roof_y1, z_eave_bot), (sky_x1, roof_y1, z_sky_bot)],
        [(sky_x1, roof_y0, z_sky_top), (eave_x1, roof_y0, z_eave_top),
         (eave_x1, roof_y1, z_eave_top), (sky_x1, roof_y1, z_sky_top)],
        mat_idx=0,
    )

    # Continuous Central Ridge Skylight Lanternim (Z = 11.35 .. 12.10, M_Dark_Metal + M_Glass_Arch)
    sky_y0, sky_y1 = 8.60, 36.96
    # Side curb upstands (11.20 .. 11.68, embedded cleanly past roof slope bottom)
    utils.add_box(bm_roof, sky_x0 - 0.08, sky_x0 + 0.08, sky_y0 + 0.04, sky_y1 - 0.04, 11.20, 11.68, mat_idx=1)
    utils.add_box(bm_roof, sky_x1 - 0.08, sky_x1 + 0.08, sky_y0 + 0.04, sky_y1 - 0.04, 11.20, 11.68, mat_idx=1)
    # South & North skylight end frames (clear Z of side curbs & roof slopes)
    utils.add_box(bm_roof, sky_x0 - 0.10, sky_x1 + 0.10, sky_y0 - 0.06, sky_y0 + 0.04, 11.16, 11.72, mat_idx=1)
    utils.add_box(bm_roof, sky_x0 - 0.10, sky_x1 + 0.10, sky_y1 - 0.04, sky_y1 + 0.06, 11.16, 11.72, mat_idx=1)
    # Central ridge spine beam (Z = 11.98 .. 12.10)
    utils.add_box(bm_roof, xc - 0.08, xc + 0.08, sky_y0 - 0.06, sky_y1 + 0.06, 11.98, 12.10, mat_idx=1)

    # Lanternim glazing ribs & vertical louver mullions every 2.36 m along Y (skip ends inside end frames)
    n_sky_bays = 12
    sky_step = (sky_y1 - sky_y0) / n_sky_bays
    for k in range(1, n_sky_bays):
        ry = sky_y0 + k * sky_step
        rw = 0.035
        # West & East pitched glazing bars
        utils.add_quad_prism(
            bm_roof,
            [(sky_x0, ry - rw, 11.64), (xc, ry - rw, 12.00), (xc, ry + rw, 12.00), (sky_x0, ry + rw, 11.64)],
            [(sky_x0, ry - rw, 11.72), (xc, ry - rw, 12.08), (xc, ry + rw, 12.08), (sky_x0, ry + rw, 11.72)],
            mat_idx=1,
        )
        utils.add_quad_prism(
            bm_roof,
            [(xc, ry - rw, 12.00), (sky_x1, ry - rw, 11.64), (sky_x1, ry + rw, 11.64), (xc, ry + rw, 12.00)],
            [(xc, ry - rw, 12.08), (sky_x1, ry - rw, 11.72), (sky_x1, ry + rw, 11.72), (xc, ry + rw, 12.08)],
            mat_idx=1,
        )

    # Skylight pitched glass panes (inset slightly between ribs so zero z-fighting)
    for k in range(n_sky_bays):
        ga = sky_y0 + k * sky_step + 0.04
        gb = sky_y0 + (k + 1) * sky_step - 0.04
        # West glass slope
        utils.add_quad_prism(
            bm_glass,
            [(sky_x0 + 0.04, ga, 11.66), (xc - 0.06, ga, 12.01),
             (xc - 0.06, gb, 12.01), (sky_x0 + 0.04, gb, 11.66)],
            [(sky_x0 + 0.04, ga, 11.69), (xc - 0.06, ga, 12.04),
             (xc - 0.06, gb, 12.04), (sky_x0 + 0.04, gb, 11.69)],
            mat_idx=0,
        )
        # East glass slope
        utils.add_quad_prism(
            bm_glass,
            [(xc + 0.06, ga, 12.01), (sky_x1 - 0.04, ga, 11.66),
             (sky_x1 - 0.04, gb, 11.66), (xc + 0.06, gb, 12.01)],
            [(xc + 0.06, ga, 12.04), (sky_x1 - 0.04, ga, 11.69),
             (sky_x1 - 0.04, gb, 11.69), (xc + 0.06, gb, 12.04)],
            mat_idx=0,
        )

    # Skylight gable end glass triangles (sit cleanly above the Z=11.70 steel end frame)
    utils.add_quad_prism(
        bm_glass,
        [(sky_x0 + 0.08, sky_y0 - 0.015, 11.70), (xc - 0.08, sky_y0 - 0.015, 11.70),
         (xc - 0.08, sky_y0 + 0.015, 11.70), (sky_x0 + 0.08, sky_y0 + 0.015, 11.70)],
        [(sky_x0 + 0.08, sky_y0 - 0.015, 11.74), (xc - 0.08, sky_y0 - 0.015, 11.98),
         (xc - 0.08, sky_y0 + 0.015, 11.98), (sky_x0 + 0.08, sky_y0 + 0.015, 11.74)],
        mat_idx=0,
    )
    utils.add_quad_prism(
        bm_glass,
        [(xc + 0.08, sky_y0 - 0.015, 11.70), (sky_x1 - 0.08, sky_y0 - 0.015, 11.70),
         (sky_x1 - 0.08, sky_y0 + 0.015, 11.70), (xc + 0.08, sky_y0 + 0.015, 11.70)],
        [(xc + 0.08, sky_y0 - 0.015, 11.98), (sky_x1 - 0.08, sky_y0 - 0.015, 11.74),
         (sky_x1 - 0.08, sky_y0 + 0.015, 11.74), (xc + 0.08, sky_y0 + 0.015, 11.98)],
        mat_idx=0,
    )
    utils.add_quad_prism(
        bm_glass,
        [(sky_x0 + 0.08, sky_y1 - 0.015, 11.70), (xc - 0.08, sky_y1 - 0.015, 11.70),
         (xc - 0.08, sky_y1 + 0.015, 11.70), (sky_x0 + 0.08, sky_y1 + 0.015, 11.70)],
        [(sky_x0 + 0.08, sky_y1 - 0.015, 11.74), (xc - 0.08, sky_y1 - 0.015, 11.98),
         (xc - 0.08, sky_y1 + 0.015, 11.98), (sky_x0 + 0.08, sky_y1 + 0.015, 11.74)],
        mat_idx=0,
    )
    utils.add_quad_prism(
        bm_glass,
        [(xc + 0.08, sky_y1 - 0.015, 11.70), (sky_x1 - 0.08, sky_y1 - 0.015, 11.70),
         (sky_x1 - 0.08, sky_y1 + 0.015, 11.70), (xc + 0.08, sky_y1 + 0.015, 11.70)],
        [(xc + 0.08, sky_y1 - 0.015, 11.98), (sky_x1 - 0.08, sky_y1 - 0.015, 11.74),
         (sky_x1 - 0.08, sky_y1 + 0.015, 11.74), (xc + 0.08, sky_y1 + 0.015, 11.98)],
        mat_idx=0,
    )

    # ==========================================================================
    # FINALIZE MERGED OBJECTS
    # ==========================================================================
    specs = [
        (bm_struct, "SM_Esporte_Estrutura", m_struct, 4.0),
        (bm_blue, "SM_Esporte_Fachada_Azul", m_blue, 4.0),
        (bm_frames, "SM_Esporte_Esquadrias", m_frames, 2.0),
        (bm_glass, "SM_Esporte_Vidros", m_glass, 4.0),
        (bm_tiles, "SM_Esporte_Piscina_Azulejo", m_tiles, 2.0),
        (bm_water, "SM_Esporte_Piscina_Agua", m_water, 3.0),
        (bm_court, "SM_Esporte_Quadra_Piso", m_court, 4.0),
        (bm_roof, "SM_Esporte_Cobertura", m_roof, 4.0),
    ]
    objs = []
    for bm, name, mlist, uvs in specs:
        ob = utils.finalize_bmesh(bm, name, collection, mlist, parent=zone_empty, uv_scale=uvs)
        if ob is not None:
            objs.append(ob)

    return objs
