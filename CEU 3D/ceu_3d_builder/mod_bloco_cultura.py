"""Builder for Bloco Cultura & Uso Multiplo (Bloco A, North block) of the CEU Modelo-Padrao.

Coordinate system (meters, Z-up):
- Footprint: X in [-56.0, 16.0] (10 bays of 7.20 m = 72.0 m), Y in [8.2, 25.8] (centered at Y = 17.0)
- Structural grid: 11 X-axes (-56.0 + i * 7.20), 3 Y-lines (8.46, 17.0, 25.54)
- Levels: Ground 0.15, Level 2 3.50, Level 3 7.00, Roof 10.50, Parapet 11.45
- End cores: Bay 0 [-56.0, -48.8] and Bay 9 [8.8, 16.0] (stairs + elevator towers to Z = 12.1)
- Cine-Teatro acoustic box: Bays 1-4 [-48.8, -20.0] on Levels 2 & 3 (fly-tower/AC up to 12.40)
- Glazed galleries & brises: Ground level + Bays 5-8 [-20.0, 8.8] Levels 1-3

Outputs clean merged meshes parented to `Zona_Bloco_Cultura`:
- SM_Cultura_Estrutura
- SM_Cultura_Fachada
- SM_Cultura_Esquadrias
- SM_Cultura_Vidros
- SM_Cultura_Miolo
"""

import bmesh
import spec
import utils


# ==============================================================================
# ARCHITECTURAL CONSTANTS
# ==============================================================================
X_AXES = [round(spec.MAIN_X0 + i * spec.BAY_W, 4) for i in range(spec.NUM_BAYS_MAIN + 1)]
Y_COL_LINES = (8.46, spec.CULTURA_YC, 25.54)

Y0 = spec.CULTURA_YC - spec.BLOCK_HALF_Y   # 8.20 (South outer edge)
Y1 = spec.CULTURA_YC + spec.BLOCK_HALF_Y   # 25.80 (North outer edge)
CORE_Y0 = spec.CULTURA_YC - spec.CORE_HALF_Y  # 10.60 (South curtain wall line)
CORE_Y1 = spec.CULTURA_YC + spec.CORE_HALF_Y  # 23.40 (North curtain wall line)

# Recessed slab / beam offsets to guarantee zero coplanar faces with 0.52m columns
SLAB_Y0 = Y0 + 0.03   # 8.23
SLAB_Y1 = Y1 - 0.03   # 25.77
SLAB_X0 = spec.MAIN_X0 + 0.03  # -55.97
SLAB_X1 = spec.MAIN_X1 - 0.03  # 15.97

# Skylight (Bays 3-8, clear of Cine-Teatro fly-tower at Bays 1-2)
SKY_X0, SKY_X1 = -35.5, 8.0
SKY_Y0, SKY_Y1 = 15.4, 18.6

# Internal Foyer stair void (Bay 6)
FOYER_STAIR_X0, FOYER_STAIR_X1 = -10.8, -6.4
FOYER_STAIR_Y0, FOYER_STAIR_Y1 = 17.2, 23.2


def _add_slab_with_holes(bm, x0, x1, y0, y1, z0, z1, holes, mat_idx):
    """Build a watertight horizontal slab around rectangular XY holes with zero internal/coplanar faces."""
    if not holes:
        utils.add_box(bm, x0, x1, y0, y1, z0, z1, mat_idx=mat_idx, uv_scale=4.0)
        return

    xs = sorted({x0, x1} | {h[0] for h in holes if x0 < h[0] < x1} | {h[1] for h in holes if x0 < h[1] < x1})
    ys = sorted({y0, y1} | {h[2] for h in holes if y0 < h[2] < y1} | {h[3] for h in holes if y0 < h[3] < y1})
    nx, ny = len(xs) - 1, len(ys) - 1

    active = [[True] * ny for _ in range(nx)]
    for i in range(nx):
        mx = 0.5 * (xs[i] + xs[i + 1])
        for j in range(ny):
            my = 0.5 * (ys[j] + ys[j + 1])
            if any(hx0 <= mx <= hx1 and hy0 <= my <= hy1 for hx0, hx1, hy0, hy1 in holes):
                active[i][j] = False

    uv_layer = utils._ensure_uv_layer(bm)
    vb = [[None] * (ny + 1) for _ in range(nx + 1)]
    vt = [[None] * (ny + 1) for _ in range(nx + 1)]
    for i in range(nx + 1):
        for j in range(ny + 1):
            needed = any(
                0 <= ci < nx and 0 <= cj < ny and active[ci][cj]
                for ci in (i - 1, i) for cj in (j - 1, j)
            )
            if needed:
                vb[i][j] = bm.verts.new((xs[i], ys[j], z0))
                vt[i][j] = bm.verts.new((xs[i], ys[j], z1))

    def _emit_quad(verts):
        f = bm.faces.new(verts)
        f.material_index = mat_idx
        f.normal_update()
        utils._box_uv_face(f, uv_layer, 4.0)

    for i in range(nx):
        for j in range(ny):
            if not active[i][j]:
                continue
            # Top & bottom faces
            _emit_quad((vt[i][j], vt[i + 1][j], vt[i + 1][j + 1], vt[i][j + 1]))
            _emit_quad((vb[i][j + 1], vb[i + 1][j + 1], vb[i + 1][j], vb[i][j]))
            # Boundary side faces where neighbor cell is outside or a hole
            if j == 0 or not active[i][j - 1]:
                _emit_quad((vb[i][j], vb[i + 1][j], vt[i + 1][j], vt[i][j]))
            if j == ny - 1 or not active[i][j + 1]:
                _emit_quad((vb[i + 1][j + 1], vb[i][j + 1], vt[i][j + 1], vt[i + 1][j + 1]))
            if i == 0 or not active[i - 1][j]:
                _emit_quad((vb[i][j + 1], vb[i][j], vt[i][j], vt[i][j + 1]))
            if i == nx - 1 or not active[i + 1][j]:
                _emit_quad((vb[i + 1][j], vb[i + 1][j + 1], vt[i + 1][j + 1], vt[i + 1][j]))


def _add_rect_ring(bm, x0, x1, y0, y1, wall_t, z0, z1, mat_idx, uv_scale=4.0):
    """Build a watertight hollow rectangular ring (parapet, curb, coping) with zero corner overlaps."""
    ix0, ix1 = x0 + wall_t, x1 - wall_t
    iy0, iy1 = y0 + wall_t, y1 - wall_t
    outer = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    inner = [(ix0, iy0), (ix1, iy0), (ix1, iy1), (ix0, iy1)]

    uv_layer = utils._ensure_uv_layer(bm)
    ob = [bm.verts.new((x, y, z0)) for x, y in outer]
    ot = [bm.verts.new((x, y, z1)) for x, y in outer]
    ib = [bm.verts.new((x, y, z0)) for x, y in inner]
    it = [bm.verts.new((x, y, z1)) for x, y in inner]

    def _q(vs):
        f = bm.faces.new(vs)
        f.material_index = mat_idx
        f.normal_update()
        utils._box_uv_face(f, uv_layer, uv_scale)

    for k in range(4):
        nk = (k + 1) % 4
        _q((ob[k], ob[nk], ot[nk], ot[k]))  # Outer vertical
        _q((ib[nk], ib[k], it[k], it[nk]))  # Inner vertical
        _q((ot[k], ot[nk], it[nk], it[k]))  # Top ring quad
        _q((ib[k], ib[nk], ob[nk], ob[k]))  # Bottom ring quad


def _add_curtain_wall(bm_frame, bm_glass, x0, x1, y_line, z0, z1, axis="X",
                      mullion_step=1.80, door_spans=None, skip_ends=False, mat_frame=0, mat_glass=0):
    """Build a framed curtain wall with mullions, transoms, optional door cutouts, and glazing.

    Depth hierarchy (zero z-fighting, >= 0.018 m clearance between crossing bars):
    - Vertical mullions: half_t = 0.070, Z = z0 - 0.03 .. z1 + 0.03
    - Sill & head frames: half_t = 0.050, Z = [z0 - 0.01, z0 + 0.07] & [z1 - 0.07, z1 + 0.01]
    - Mid transoms: half_t = 0.048
    - Door stiles: half_t = 0.026
    - Glass panes: half_t = 0.010, inset cleanly inside frame depths and edges
    """
    door_spans = door_spans or []
    span = (x1 - x0) if axis == "X" else (y_line[1] - y_line[0])
    p0 = x0 if axis == "X" else y_line[0]
    p1 = x1 if axis == "X" else y_line[1]
    fixed_c = y_line if axis == "X" else x0

    n_panels = max(1, int(round(span / mullion_step)))
    dp = span / n_panels

    def _box_oriented(bm, a0, a1, half_t, zb, zt, mat):
        if axis == "X":
            utils.add_box(bm, a0, a1, fixed_c - half_t, fixed_c + half_t, zb, zt, mat_idx=mat, uv_scale=2.0)
        else:
            utils.add_box(bm, fixed_c - half_t, fixed_c + half_t, a0, a1, zb, zt, mat_idx=mat, uv_scale=2.0)

    # Continuous sill and head frames (0.020 m thinner than vertical mullions, Z offset by 0.020 m)
    _box_oriented(bm_frame, p0, p1, 0.050, z0 - 0.03, z0 + 0.07, mat_frame)
    _box_oriented(bm_frame, p0, p1, 0.050, z1 - 0.07, z1 + 0.03, mat_frame)

    # Transom heights (door head at z0 + 2.22, mid sill at z0 + 1.12)
    h_door = min(z1 - 0.16, z0 + 2.22)
    h_sill = z0 + 1.12
    if h_door - z0 > 1.8:
        _box_oriented(bm_frame, p0, p1, 0.048, h_door - 0.03, h_door + 0.03, mat_frame)

    for i in range(n_panels + 1):
        if skip_ends and (i == 0 or i == n_panels):
            continue
        mp = p0 + i * dp
        _box_oriented(bm_frame, mp - 0.045, mp + 0.045, 0.070, z0 - 0.05, z1 + 0.05, mat_frame)

    # Panels (glass + mid-transoms outside door zones)
    for i in range(n_panels):
        pa = p0 + i * dp + 0.025
        pb = p0 + (i + 1) * dp - 0.025
        pm = 0.5 * (pa + pb)
        is_door = any(ds0 <= pm <= ds1 for ds0, ds1 in door_spans)

        if not is_door and (h_door - z0) > 1.8:
            # Mid-transom embeds 0.015 m further into mullions than glass so end faces never match
            _box_oriented(bm_frame, pa - 0.015, pb + 0.015, 0.048, h_sill - 0.025, h_sill + 0.025, mat_frame)

        # Glass sheet embedded >= 0.02 m into mullions, sill, and head (never coplanar)
        _box_oriented(bm_glass, pa, pb, 0.010, z0 + 0.045, z1 - 0.045, mat_glass)

        if is_door:
            # Dark metal door leaf stiles (0.026 half_t, embedded into sill & door transom)
            _box_oriented(bm_frame, pa + 0.035, pa + 0.095, 0.026, z0 + 0.02, h_door + 0.01, mat_frame)
            _box_oriented(bm_frame, pb - 0.095, pb - 0.035, 0.026, z0 + 0.02, h_door + 0.01, mat_frame)


def _add_guardrail(bm_frame, bm_glass, x0, x1, y_line, z_slab, axis="X",
                   height=1.05, post_step=1.80, ext_left=0.12, ext_right=0.12,
                   mat_post=0, mat_rail=0, mat_glass=0):
    """Build a perimeter glass + metal guardrail anchored >= 0.03 m into the slab.

    Depth hierarchy (0.016 m separation between adjacent layers):
    - Top handrail: half_t = 0.058
    - Posts: half_t = 0.042
    - Bottom shoe rail: half_t = 0.026
    - Glass: half_t = 0.010
    """
    span = (x1 - x0) if axis == "X" else (y_line[1] - y_line[0])
    if span < 0.30:
        return
    p0 = x0 if axis == "X" else y_line[0]
    p1 = x1 if axis == "X" else y_line[1]
    fixed_c = y_line if axis == "X" else x0

    n_bays = max(1, int(round(span / post_step)))
    dp = span / n_bays

    def _box(bm, a0, a1, half_t, zb, zt, mat):
        if axis == "X":
            utils.add_box(bm, a0, a1, fixed_c - half_t, fixed_c + half_t, zb, zt, mat_idx=mat, uv_scale=2.0)
        else:
            utils.add_box(bm, fixed_c - half_t, fixed_c + half_t, a0, a1, zb, zt, mat_idx=mat, uv_scale=2.0)

    # Posts embedded 0.035 m into slab
    for i in range(n_bays + 1):
        mp = p0 + i * dp
        _box(bm_frame, mp - 0.032, mp + 0.032, 0.042, z_slab - 0.035, z_slab + height, mat_post)

    # Rails extend into adjacent columns when anchored
    _box(bm_frame, p0 - ext_left, p1 + ext_right, 0.058, z_slab + height - 0.04, z_slab + height + 0.02, mat_rail)
    _box(bm_frame, p0 - ext_left, p1 + ext_right, 0.026, z_slab + 0.045, z_slab + 0.095, mat_post)

    # Tempered glass panels embedded into bottom and top rails (clear of posts & columns)
    for i in range(n_bays):
        ga = p0 + i * dp + 0.014
        gb = p0 + (i + 1) * dp - 0.014
        _box(bm_glass, ga, gb, 0.010, z_slab + 0.070, z_slab + height - 0.020, mat_glass)


def _add_brise_assembly(bm_facade, x0, x1, y_center, y_wall, z_bot, z_top,
                        blade_step=0.62, mat_terra=0, mat_metal=0):
    """Build vertical sun-shading brise blades anchored to horizontal metal rails,
    vertical stanchions embedded into floor/ceiling slabs, and wall tie-backs.
    """
    if (x1 - x0) < 0.80:
        return

    stanchions = [x0 + 0.04, x1 - 0.04]
    if (x1 - x0) > 4.0:
        stanchions.append(0.5 * (x0 + x1))

    # Sign toward curtain wall so tie-back struts anchor into sill/transom without reaching glass
    is_south = y_center < y_wall
    tie_y0 = y_center - 0.015 if is_south else y_wall + 0.025
    tie_y1 = y_wall - 0.025 if is_south else y_center + 0.015

    for si, sx in enumerate(stanchions):
        utils.add_box(bm_facade, sx - 0.028, sx + 0.028,
                      y_center - 0.036, y_center + 0.036,
                      z_bot - 0.03, z_top + 0.03,
                      mat_idx=mat_metal, uv_scale=2.0)
        # Tie-back struts at end stanchions (offset in Z from carrier rails, 0.016 m thinner in X)
        if si < 2:
            for tz in (z_bot + 0.19, z_top - 0.19):
                utils.add_box(bm_facade, sx - 0.012, sx + 0.012,
                              tie_y0, tie_y1, tz - 0.018, tz + 0.018,
                              mat_idx=mat_metal, uv_scale=2.0)

    # Horizontal carrier rails extend past stanchions (half_d = 0.018 vs stanchion 0.036 -> 0.018 m clearance)
    for rz in (z_bot + 0.28, z_top - 0.28):
        utils.add_box(bm_facade, x0 - 0.01, x1 + 0.01,
                      y_center - 0.018, y_center + 0.018,
                      rz - 0.026, rz + 0.026,
                      mat_idx=mat_metal, uv_scale=2.0)

    # Vertical terracotta + light metal blades passing through both horizontal carrier rails
    bx_start = x0 + 0.30
    bx_end = x1 - 0.30
    n_blades = max(2, int((bx_end - bx_start) / blade_step) + 1)
    dx = (bx_end - bx_start) / max(1, n_blades - 1)
    for bi in range(n_blades):
        bx = bx_start + bi * dx
        if any(abs(bx - sx) < 0.12 for sx in stanchions):
            continue
        is_terra = (bi % 3 != 1)
        mat_b = mat_terra if is_terra else mat_metal
        half_w = 0.035 if is_terra else 0.025
        half_d = 0.14 if is_terra else 0.11
        utils.add_box(bm_facade, bx - half_w, bx + half_w,
                      y_center - half_d, y_center + half_d,
                      z_bot + 0.14, z_top - 0.14,
                      mat_idx=mat_b, uv_scale=2.0)


def _build_estrutura(bm, idx):
    """Build columns, slabs, perimeter beams, entry steps, parapets, skylight curb,
    stair/elevator cores, and solid scissor stairs."""
    m_conc = idx["M_Concrete"]
    m_dark = idx["M_Concrete_Dark"]

    # 1. Ground deck (Z = -0.04 .. 0.15) inset 3 cm in Y to avoid coplanar faces with columns
    utils.add_box(bm, spec.MAIN_X0, spec.MAIN_X1, SLAB_Y0, SLAB_Y1, -0.04, spec.Z_GROUND_TOP,
                  mat_idx=m_conc, uv_scale=4.0)

    # Sleek South & North entry steps (0.00 -> 0.05 -> 0.10 -> 0.15 deck) at courtyard center (Bays 4 & 5)
    for sx0, sx1 in ((-26.6, -20.6), (-19.4, -13.4)):
        utils.add_box(bm, sx0, sx1, 7.35, 8.27, -0.06, 0.05, mat_idx=m_dark, uv_scale=2.0)
        utils.add_box(bm, sx0 + 0.02, sx1 - 0.02, 7.78, 8.29, 0.025, 0.10, mat_idx=m_conc, uv_scale=2.0)
        utils.add_box(bm, sx0, sx1, 25.73, 26.65, -0.06, 0.05, mat_idx=m_dark, uv_scale=2.0)
        utils.add_box(bm, sx0 + 0.02, sx1 - 0.02, 25.71, 26.22, 0.025, 0.10, mat_idx=m_conc, uv_scale=2.0)

    # 2. Structural columns: 11 X-axes x 3 Y-lines (0.52 x 0.52 m, Z = -0.06 .. 10.52)
    half_c = spec.COL_SIZE * 0.5
    for ax in X_AXES:
        for ay in Y_COL_LINES:
            utils.add_box(bm, ax - half_c, ax + half_c, ay - half_c, ay + half_c,
                          -0.06, spec.Z_ROOF + 0.02, mat_idx=m_conc, uv_scale=4.0)

    # 3. Stairwell & Elevator Shaft openings in Bay 0 and Bay 9
    elev_w = (-51.75, -49.25, 15.95, 18.05)
    elev_e = (9.25, 11.75, 15.95, 18.05)
    stair_w_s = (-53.76, -50.52, 11.0, 14.3)
    stair_w_n = (-53.76, -50.52, 19.7, 23.0)
    stair_e_s = (10.52, 13.76, 11.0, 14.3)
    stair_e_n = (10.52, 13.76, 19.7, 23.0)

    foyer_hole = (FOYER_STAIR_X0, FOYER_STAIR_X1, FOYER_STAIR_Y0, FOYER_STAIR_Y1)
    cine_void = (-45.6, -24.4, 11.0, 23.0)
    sky_hole = (SKY_X0 + 0.22, SKY_X1 - 0.22, SKY_Y0 + 0.22, SKY_Y1 - 0.22)

    lvl2_holes = [elev_w, elev_e, stair_w_s, stair_w_n, stair_e_s, stair_e_n, foyer_hole]
    lvl3_holes = [elev_w, elev_e, stair_w_s, stair_w_n, stair_e_s, stair_e_n, cine_void]
    roof_holes = [elev_w, elev_e, sky_hole]

    _add_slab_with_holes(bm, SLAB_X0, SLAB_X1, SLAB_Y0, SLAB_Y1,
                         spec.Z_LVL2 - spec.SLAB_THICK, spec.Z_LVL2, lvl2_holes, m_conc)
    _add_slab_with_holes(bm, SLAB_X0, SLAB_X1, SLAB_Y0, SLAB_Y1,
                         spec.Z_LVL3 - spec.SLAB_THICK, spec.Z_LVL3, lvl3_holes, m_conc)
    _add_slab_with_holes(bm, SLAB_X0, SLAB_X1, SLAB_Y0, SLAB_Y1,
                         spec.Z_ROOF - spec.SLAB_THICK, spec.Z_ROOF, roof_holes, m_conc)

    # 4. Perimeter beams (0.55 m total depth with slab; inset 6 cm from slab edges, W/E offset 2 cm in Z)
    for z_top in (spec.Z_LVL2, spec.Z_LVL3, spec.Z_ROOF):
        zb0 = z_top - spec.BEAM_H
        zb1 = z_top - spec.SLAB_THICK + 0.02
        utils.add_box(bm, SLAB_X0 + 0.06, SLAB_X1 - 0.06, SLAB_Y0 + 0.06, SLAB_Y0 + 0.42, zb0, zb1, mat_idx=m_conc)
        utils.add_box(bm, SLAB_X0 + 0.06, SLAB_X1 - 0.06, SLAB_Y1 - 0.42, SLAB_Y1 - 0.06, zb0, zb1, mat_idx=m_conc)
        utils.add_box(bm, SLAB_X0 + 0.09, SLAB_X0 + 0.34, SLAB_Y0 + 0.36, SLAB_Y1 - 0.36,
                      zb0 + 0.02, zb1 + 0.02, mat_idx=m_conc)
        utils.add_box(bm, SLAB_X1 - 0.34, SLAB_X1 - 0.09, SLAB_Y0 + 0.36, SLAB_Y1 - 0.36,
                      zb0 + 0.02, zb1 + 0.02, mat_idx=m_conc)

    # 5. Roof parapet & central skylight curb (inset 2 cm from slab edges -> zero coplanar faces)
    _add_rect_ring(bm, SLAB_X0 + 0.02, SLAB_X1 - 0.02, SLAB_Y0 + 0.02, SLAB_Y1 - 0.02, 0.28,
                   spec.Z_ROOF - 0.03, spec.Z_PARAPET, m_conc, uv_scale=4.0)
    _add_rect_ring(bm, SKY_X0, SKY_X1, SKY_Y0, SKY_Y1, 0.25,
                   spec.Z_ROOF - 0.03, 10.85, m_conc, uv_scale=3.0)

    # 6. End Stair / Elevator Cores (Bay 0 and Bay 9)
    for is_west in (True, False):
        ex0, ex1 = (-51.80, -49.20) if is_west else (9.20, 11.80)
        ey0, ey1 = 15.90, 18.10
        # N/S walls inset 0.02 m in X; Inner/Front walls inset 0.02 m in Y and offset 0.02 m in Z
        utils.add_box(bm, ex0 + 0.02, ex1 - 0.02, ey0, ey0 + 0.24, -0.06, 11.90, mat_idx=m_conc)
        utils.add_box(bm, ex0 + 0.02, ex1 - 0.02, ey1 - 0.24, ey1, -0.06, 11.90, mat_idx=m_conc)
        ix0, ix1 = (ex1 - 0.24, ex1) if is_west else (ex0, ex0 + 0.24)
        utils.add_box(bm, ix0, ix1, ey0 + 0.02, ey1 - 0.02, -0.08, 11.92, mat_idx=m_conc)

        fx0, fx1 = (ex0, ex0 + 0.24) if is_west else (ex1 - 0.24, ex1)
        utils.add_box(bm, fx0, fx1, ey0 + 0.02, 16.40, -0.08, 11.92, mat_idx=m_conc)
        utils.add_box(bm, fx0, fx1, 17.60, ey1 - 0.02, -0.08, 11.92, mat_idx=m_conc)
        for z_fl in (spec.Z_GROUND_TOP, spec.Z_LVL2, spec.Z_LVL3):
            z_head = z_fl + 2.25
            z_next = spec.Z_LVL2 - 0.02 if z_fl < 1.0 else (spec.Z_LVL3 - 0.02 if z_fl < 5.0 else 11.88)
            utils.add_box(bm, fx0 + 0.02, fx1 - 0.02, 16.36, 17.64, z_head, z_next, mat_idx=m_conc)

        # Tower roof cap (extends 4 cm past shaft and overlaps Z = 11.86..12.10 cleanly)
        utils.add_box(bm, ex0 - 0.04, ex1 + 0.04, ey0 - 0.04, ey1 + 0.04, 11.86, 12.10, mat_idx=m_conc)

        # Core divider spine walls flanking elevator tower (clear of curtain wall mullions 10.67 / 23.33)
        wx0, wx1 = (-50.55, -50.33) if is_west else (10.33, 10.55)
        utils.add_box(bm, wx0, wx1, CORE_Y0 + 0.10, 15.88, -0.06, spec.Z_ROOF - 0.05, mat_idx=m_conc)
        utils.add_box(bm, wx0, wx1, 18.12, CORE_Y1 - 0.10, -0.06, spec.Z_ROOF - 0.05, mat_idx=m_conc)

    # Scissor stairs (0.15 -> 3.50 -> 7.00) in Bay 0 and Bay 9
    for is_west in (True, False):
        if is_west:
            fx0, fx1 = -53.84, -50.46
            mid_x0, mid_x1 = -55.43, -53.78
            d_up, d_back = -1, 1
        else:
            fx0, fx1 = 10.46, 13.84
            mid_x0, mid_x1 = 13.78, 15.43
            d_up, d_back = 1, -1

        for sy_a0, sy_a1, sy_b0, sy_b1 in ((11.15, 12.55, 12.75, 14.15), (19.85, 21.25, 21.45, 22.85)):
            ly0, ly1 = sy_a0 - 0.10, sy_b1 + 0.10
            utils.add_stair_flight(bm, fx0, fx1, sy_a0, sy_a1, spec.Z_GROUND_TOP, 1.805,
                                   steps=10, axis="X", dir_sign=d_up, mat_idx=m_conc)
            utils.add_box(bm, mid_x0, mid_x1, ly0, ly1, 1.60, 1.825, mat_idx=m_conc)
            utils.add_stair_flight(bm, fx0, fx1, sy_b0, sy_b1, 1.825, spec.Z_LVL2 - 0.02,
                                   steps=10, axis="X", dir_sign=d_back, mat_idx=m_conc)

            utils.add_stair_flight(bm, fx0, fx1, sy_a0, sy_a1, spec.Z_LVL2, 5.23,
                                   steps=10, axis="X", dir_sign=d_up, mat_idx=m_conc)
            utils.add_box(bm, mid_x0, mid_x1, ly0, ly1, 5.025, 5.25, mat_idx=m_conc)
            utils.add_stair_flight(bm, fx0, fx1, sy_b0, sy_b1, 5.25, spec.Z_LVL3 - 0.02,
                                   steps=10, axis="X", dir_sign=d_back, mat_idx=m_conc)

            col_x = mid_x0 + 0.18 if is_west else mid_x1 - 0.18
            for cy in (ly0 + 0.18, ly1 - 0.18):
                utils.add_box(bm, col_x - 0.14, col_x + 0.14, cy - 0.14, cy + 0.14,
                              -0.06, 5.05, mat_idx=m_conc)


def _build_fachada(bm, idx):
    """Build Cine-Teatro sculpted acoustic box (Bays 1-4, Levels 2 & 3 + fly-tower),
    terracotta spandrel accents, framing, acoustic fins, and anchored vertical brises."""
    m_conc = idx["M_Concrete"]
    m_terra = idx["M_Terracotta"]
    m_lmet = idx["M_Light_Metal"]

    # --------------------------------------------------------------------------
    # 1. CINE-TEATRO ACOUSTIC BOX (Bays 1-4: X in [-48.8, -20.0], Z = 3.50 .. 10.50)
    # --------------------------------------------------------------------------
    # North acoustic wall (continuous across Bays 1-4, Levels 2 & 3; 25.40..25.67 embeds panels cleanly)
    utils.add_box(bm, -48.75, -20.05, 25.40, 25.67, spec.Z_LVL2 - 0.03, spec.Z_ROOF - 0.04, mat_idx=m_conc)

    # South acoustic wall: Bays 2-4 + east Bay 1 continuous; Bay 1 Level 3 above Passarela (inset 2 cm in Z & X)
    utils.add_box(bm, -43.95, -20.05, 8.33, 8.60, spec.Z_LVL2 - 0.03, spec.Z_ROOF - 0.04, mat_idx=m_conc)
    utils.add_box(bm, -48.75, -43.93, 8.35, 8.58, spec.Z_LVL3 - 0.05, spec.Z_ROOF - 0.06, mat_idx=m_conc)
    # Passarela vestibule return wall closing Bay 1 Level 2 acoustic volume (clear of curtain wall 10.67)
    utils.add_box(bm, -43.93, -43.65, 8.58, CORE_Y0 + 0.10, spec.Z_LVL2 - 0.07, spec.Z_LVL3 - 0.02, mat_idx=m_conc)

    # West & East transverse acoustic walls (inset in X, Y & Z so zero coplanar faces with slabs, N/S walls & curtain wall)
    utils.add_box(bm, -48.73, -48.43, CORE_Y0 + 0.10, 25.42, spec.Z_LVL2 - 0.06, spec.Z_ROOF - 0.08, mat_idx=m_conc)
    utils.add_box(bm, -48.71, -48.45, 8.56, CORE_Y0 + 0.12, spec.Z_LVL3 - 0.08, spec.Z_ROOF - 0.10, mat_idx=m_conc)

    # East wall separating Cine-Teatro from Foyer (with acoustic door gap centered at Y = 17.0 on Lvl 2)
    utils.add_box(bm, -20.34, -20.07, 8.58, 15.80, spec.Z_LVL2 - 0.06, spec.Z_ROOF - 0.08, mat_idx=m_conc)
    utils.add_box(bm, -20.34, -20.07, 18.20, 25.42, spec.Z_LVL2 - 0.06, spec.Z_ROOF - 0.08, mat_idx=m_conc)
    utils.add_box(bm, -20.32, -20.09, 15.76, 18.24, spec.Z_LVL2 + 2.35, spec.Z_ROOF - 0.10, mat_idx=m_conc)

    # Sculpted recessed architectural facade panel bands (M_Concrete) + terracotta framing & vertical acoustic fins
    for bay_i in range(1, 5):
        bx0 = X_AXES[bay_i] + 0.34
        bx1 = X_AXES[bay_i + 1] - 0.34

        for is_south in (True, False):
            for lvl_idx, (zb, zt) in enumerate(((3.66, 6.56), (7.16, 10.06))):
                if is_south and bay_i == 1 and lvl_idx == 0:
                    # Terracotta portal surround framing the West Passarela entrance (clear of [-48.6, -44.2] & beams)
                    utils.add_box(bm, -44.15, -43.91, 8.22, 8.62, 3.52, 6.70, mat_idx=m_terra)
                    utils.add_box(bm, -48.50, -43.88, 8.28, 8.55, 6.68, 6.91, mat_idx=m_terra)
                    continue

                if is_south:
                    py0, py1 = 8.24, 8.37
                    fy0, fy1 = 8.17, 8.27
                    fin_y0, fin_y1 = 8.10, 8.29
                else:
                    py0, py1 = 25.63, 25.76
                    fy0, fy1 = 25.73, 25.83
                    fin_y0, fin_y1 = 25.71, 25.90

                utils.add_box(bm, bx0, bx1, py0, py1, zb, zt, mat_idx=m_conc, uv_scale=3.0)

                # Terracotta horizontal framing ledges (bottom & top of each panel band)
                utils.add_box(bm, bx0 - 0.04, bx1 + 0.04, fy0, fy1, zb - 0.04, zb + 0.12, mat_idx=m_terra)
                utils.add_box(bm, bx0 - 0.04, bx1 + 0.04, fy0, fy1, zt - 0.12, zt + 0.04, mat_idx=m_terra)

                # Vertical terracotta acoustic fins on Bays 2 & 4 (clear of beams & ledges)
                if bay_i in (2, 4):
                    n_fins = 9
                    step_f = (bx1 - bx0 - 0.40) / (n_fins - 1)
                    for fi in range(n_fins):
                        fx = bx0 + 0.20 + fi * step_f
                        utils.add_box(bm, fx - 0.035, fx + 0.035, fin_y0, fin_y1,
                                      zb + 0.14, zt - 0.14, mat_idx=m_terra, uv_scale=2.0)

    # --------------------------------------------------------------------------
    # 2. CINE-TEATRO FLY-TOWER / AC MECHANICAL VOLUME (Z = 10.47 .. 12.40)
    # --------------------------------------------------------------------------
    ft_x0, ft_x1 = -48.50, -36.50
    ft_y0, ft_y1 = 10.40, 23.60
    utils.add_box(bm, ft_x0, ft_x1, ft_y0, ft_y1, spec.Z_ROOF - 0.03, 12.40, mat_idx=m_conc, uv_scale=4.0)
    _add_rect_ring(bm, ft_x0 - 0.04, ft_x1 + 0.04, ft_y0 - 0.04, ft_y1 + 0.04, 0.08,
                   11.75, 12.20, m_terra, uv_scale=2.0)

    # --------------------------------------------------------------------------
    # 3. TERRACOTTA SPANDREL ACCENTS ON GLAZED BAYS
    # --------------------------------------------------------------------------
    for z_fl in (spec.Z_LVL2, spec.Z_LVL3, spec.Z_ROOF):
        bay_range = range(1, 9) if z_fl == spec.Z_LVL2 else range(5, 9)
        in_d = 0.045 if abs(z_fl - spec.Z_ROOF) < 0.05 else 0.02
        for bi in bay_range:
            sx0 = X_AXES[bi] + 0.28
            sx1 = X_AXES[bi + 1] - 0.28
            south_x0 = -44.10 if (z_fl == spec.Z_LVL2 and bi == 1) else sx0
            utils.add_box(bm, south_x0, sx1, SLAB_Y0 - 0.05, SLAB_Y0 + in_d, z_fl - 0.24, z_fl - 0.02, mat_idx=m_terra)
            utils.add_box(bm, sx0, sx1, SLAB_Y1 - in_d, SLAB_Y1 + 0.05, z_fl - 0.24, z_fl - 0.02, mat_idx=m_terra)

    # --------------------------------------------------------------------------
    # 4. VERTICAL SUN-SHADING BRISES (M_Terracotta + M_Light_Metal on metal rails)
    # --------------------------------------------------------------------------
    for bi in (1, 2, 3, 4, 6, 7, 8):
        bx0 = X_AXES[bi] + 0.35
        bx1 = X_AXES[bi + 1] - 0.35
        _add_brise_assembly(bm, bx0, bx1, CORE_Y0 - 0.32, CORE_Y0,
                            spec.Z_GROUND_TOP, spec.Z_LVL2 - spec.SLAB_THICK,
                            blade_step=0.62, mat_terra=m_terra, mat_metal=m_lmet)
        _add_brise_assembly(bm, bx0, bx1, CORE_Y1 + 0.32, CORE_Y1,
                            spec.Z_GROUND_TOP, spec.Z_LVL2 - spec.SLAB_THICK,
                            blade_step=0.62, mat_terra=m_terra, mat_metal=m_lmet)

    for z_bot, z_top in ((spec.Z_LVL2, spec.Z_LVL3 - spec.SLAB_THICK),
                         (spec.Z_LVL3, spec.Z_ROOF - spec.SLAB_THICK)):
        for bi in (5, 6, 7, 8):
            bx0 = X_AXES[bi] + 0.35
            bx1 = X_AXES[bi + 1] - 0.35
            _add_brise_assembly(bm, bx0, bx1, CORE_Y1 + 0.32, CORE_Y1,
                                z_bot, z_top, blade_step=0.62, mat_terra=m_terra, mat_metal=m_lmet)
            if bi == 8 and abs(z_bot - spec.Z_LVL2) < 0.05:
                _add_brise_assembly(bm, bx0, 3.95, CORE_Y0 - 0.32, CORE_Y0,
                                    z_bot, z_top, blade_step=0.62, mat_terra=m_terra, mat_metal=m_lmet)
            else:
                _add_brise_assembly(bm, bx0, bx1, CORE_Y0 - 0.32, CORE_Y0,
                                    z_bot, z_top, blade_step=0.62, mat_terra=m_terra, mat_metal=m_lmet)


def _build_esquadrias_e_vidros(bm_frame, bm_glass, idx):
    """Build curtain wall mullions & glazing, perimeter guardrails, skylight glazing/cap,
    parapet coping, and elevator doors."""
    m_dmet = idx["M_Dark_Metal"]
    m_lmet = idx["M_Light_Metal"]
    m_glass = idx["M_Glass_Arch"]

    # 1. Ground Level Curtain Walls (Z = 0.15 .. 3.22) across Bays 1-8 (overlap 4 cm into end columns)
    _add_curtain_wall(bm_frame, bm_glass, -48.58, 8.58, CORE_Y0, spec.Z_GROUND_TOP, spec.Z_LVL2 - spec.SLAB_THICK,
                      axis="X", mullion_step=1.80, door_spans=[(-19.2, -13.6), (-3.8, -1.8)],
                      mat_frame=m_dmet, mat_glass=m_glass)
    _add_curtain_wall(bm_frame, bm_glass, -48.58, 8.58, CORE_Y1, spec.Z_GROUND_TOP, spec.Z_LVL2 - spec.SLAB_THICK,
                      axis="X", mullion_step=1.80, door_spans=[(-19.2, -13.6), (-3.8, -1.8)],
                      mat_frame=m_dmet, mat_glass=m_glass)

    # 2. Levels 2 & 3 Curtain Walls on Bays 5-8 (X in [-20.0, 8.8])
    for z_bot, z_top in ((spec.Z_LVL2, spec.Z_LVL3 - spec.SLAB_THICK),
                         (spec.Z_LVL3, spec.Z_ROOF - spec.SLAB_THICK)):
        s_doors = [(4.4, 8.4), (-14.6, -12.8)] if abs(z_bot - spec.Z_LVL2) < 0.05 else [(-14.6, -12.8)]
        _add_curtain_wall(bm_frame, bm_glass, -19.70, 8.58, CORE_Y0, z_bot, z_top,
                          axis="X", mullion_step=1.80, door_spans=s_doors,
                          mat_frame=m_dmet, mat_glass=m_glass)
        _add_curtain_wall(bm_frame, bm_glass, -19.70, 8.58, CORE_Y1, z_bot, z_top,
                          axis="X", mullion_step=1.80, door_spans=[(-14.6, -12.8)],
                          mat_frame=m_dmet, mat_glass=m_glass)

    # West Passarela glazed vestibule entrance wall (Bay 1 Level 2, Y = 10.60, X in [-48.50, -43.82])
    _add_curtain_wall(bm_frame, bm_glass, -48.50, -43.82, CORE_Y0, spec.Z_LVL2, spec.Z_LVL3 - spec.SLAB_THICK,
                      axis="X", mullion_step=1.56, door_spans=[(-47.4, -45.2)],
                      mat_frame=m_dmet, mat_glass=m_glass)

    # 3. End Stair/Elevator Core Curtain Openings (Bay 0 & Bay 9, Levels 1-3)
    for z_bot, z_top in ((spec.Z_GROUND_TOP, spec.Z_LVL2 - spec.SLAB_THICK),
                         (spec.Z_LVL2, spec.Z_LVL3 - spec.SLAB_THICK),
                         (spec.Z_LVL3, spec.Z_ROOF - spec.SLAB_THICK)):
        _add_curtain_wall(bm_frame, bm_glass, -55.53, None, (10.80, 15.70), z_bot, z_top,
                          axis="Y", mullion_step=1.63, door_spans=[(11.8, 13.8)] if z_bot < 1.0 else [],
                          mat_frame=m_dmet, mat_glass=m_glass)
        _add_curtain_wall(bm_frame, bm_glass, -55.53, None, (18.30, 23.20), z_bot, z_top,
                          axis="Y", mullion_step=1.63, door_spans=[(20.2, 22.2)] if z_bot < 1.0 else [],
                          mat_frame=m_dmet, mat_glass=m_glass)
        _add_curtain_wall(bm_frame, bm_glass, 15.53, None, (10.80, 15.70), z_bot, z_top,
                          axis="Y", mullion_step=1.63, door_spans=[(11.8, 13.8)] if z_bot < 1.0 else [],
                          mat_frame=m_dmet, mat_glass=m_glass)
        _add_curtain_wall(bm_frame, bm_glass, 15.53, None, (18.30, 23.20), z_bot, z_top,
                          axis="Y", mullion_step=1.63, door_spans=[(20.2, 22.2)] if z_bot < 1.0 else [],
                          mat_frame=m_dmet, mat_glass=m_glass)

        # Core gallery side walls (clear of end curtain wall at -55.53 / 15.53, embedded into spine walls)
        _add_curtain_wall(bm_frame, bm_glass, -55.44, -50.50, CORE_Y0, z_bot, z_top,
                          axis="X", mullion_step=1.65, door_spans=[(-54.0, -52.2)] if z_bot < 1.0 else [],
                          mat_frame=m_dmet, mat_glass=m_glass)
        _add_curtain_wall(bm_frame, bm_glass, -55.44, -50.50, CORE_Y1, z_bot, z_top,
                          axis="X", mullion_step=1.65, door_spans=[(-54.0, -52.2)] if z_bot < 1.0 else [],
                          mat_frame=m_dmet, mat_glass=m_glass)
        _add_curtain_wall(bm_frame, bm_glass, 10.50, 15.44, CORE_Y0, z_bot, z_top,
                          axis="X", mullion_step=1.65, door_spans=[(12.2, 14.0)] if z_bot < 1.0 else [],
                          mat_frame=m_dmet, mat_glass=m_glass)
        _add_curtain_wall(bm_frame, bm_glass, 10.50, 15.44, CORE_Y1, z_bot, z_top,
                          axis="X", mullion_step=1.65, door_spans=[(12.2, 14.0)] if z_bot < 1.0 else [],
                          mat_frame=m_dmet, mat_glass=m_glass)

    # 4. Perimeter Glass + Metal Guardrails (H = 1.05 m) on Levels 2 & 3 (posts clear of columns)
    gr_y_s = SLAB_Y0 + 0.09  # 8.32
    gr_y_n = SLAB_Y1 - 0.09  # 25.68

    for bi in (0, 5, 6, 7, 8, 9):
        gx0 = X_AXES[bi] + 0.34
        gx1 = X_AXES[bi + 1] - 0.34
        if bi == 8:
            # Leave [4.2, 8.6] open for East Passarela
            _add_guardrail(bm_frame, bm_glass, gx0, 4.10, gr_y_s, spec.Z_LVL2, axis="X",
                           ext_left=0.12, ext_right=0.02, mat_post=m_dmet, mat_rail=m_lmet, mat_glass=m_glass)
        else:
            _add_guardrail(bm_frame, bm_glass, gx0, gx1, gr_y_s, spec.Z_LVL2, axis="X",
                           mat_post=m_dmet, mat_rail=m_lmet, mat_glass=m_glass)
        _add_guardrail(bm_frame, bm_glass, gx0, gx1, gr_y_n, spec.Z_LVL2, axis="X",
                       mat_post=m_dmet, mat_rail=m_lmet, mat_glass=m_glass)

    for bi in (0, 5, 6, 7, 8, 9):
        gx0 = X_AXES[bi] + 0.34
        gx1 = X_AXES[bi + 1] - 0.34
        for gy in (gr_y_s, gr_y_n):
            _add_guardrail(bm_frame, bm_glass, gx0, gx1, gy, spec.Z_LVL3, axis="X",
                           mat_post=m_dmet, mat_rail=m_lmet, mat_glass=m_glass)

    # End gallery returns (clear of corner columns & curtain walls)
    for z_fl in (spec.Z_LVL2, spec.Z_LVL3):
        for gx in (-55.66, 15.66):
            _add_guardrail(bm_frame, bm_glass, gx, None, (8.80, CORE_Y0 - 0.14), z_fl,
                           axis="Y", mat_post=m_dmet, mat_rail=m_lmet, mat_glass=m_glass)
            _add_guardrail(bm_frame, bm_glass, gx, None, (CORE_Y1 + 0.14, 25.20), z_fl,
                           axis="Y", mat_post=m_dmet, mat_rail=m_lmet, mat_glass=m_glass)

    # 5. Skylight / Lanternim Glazed Sides & Metal Cap (Z = 10.85 .. 11.85)
    _add_curtain_wall(bm_frame, bm_glass, SKY_X0 + 0.19, SKY_X1 - 0.19, SKY_Y0 + 0.125,
                      10.82, 11.72, axis="X", mullion_step=2.40, skip_ends=True, mat_frame=m_dmet, mat_glass=m_glass)
    _add_curtain_wall(bm_frame, bm_glass, SKY_X0 + 0.19, SKY_X1 - 0.19, SKY_Y1 - 0.125,
                      10.82, 11.72, axis="X", mullion_step=2.40, skip_ends=True, mat_frame=m_dmet, mat_glass=m_glass)
    _add_curtain_wall(bm_frame, bm_glass, SKY_X0 + 0.125, None, (SKY_Y0 + 0.19, SKY_Y1 - 0.19),
                      10.82, 11.72, axis="Y", mullion_step=1.35, skip_ends=True, mat_frame=m_dmet, mat_glass=m_glass)
    _add_curtain_wall(bm_frame, bm_glass, SKY_X1 - 0.125, None, (SKY_Y0 + 0.19, SKY_Y1 - 0.19),
                      10.82, 11.72, axis="Y", mullion_step=1.35, skip_ends=True, mat_frame=m_dmet, mat_glass=m_glass)
    # 4 corner metal posts joining skylight curtain sides cleanly (2 cm clear of curb edges)
    for cx in (SKY_X0 + 0.125, SKY_X1 - 0.125):
        for cy in (SKY_Y0 + 0.125, SKY_Y1 - 0.125):
            utils.add_box(bm_frame, cx - 0.105, cx + 0.105, cy - 0.105, cy + 0.105, 10.75, 11.79, mat_idx=m_dmet)
    # Overhanging dark metal cap (Z = 11.70 .. 11.85)
    utils.add_box(bm_frame, SKY_X0 - 0.18, SKY_X1 + 0.18, SKY_Y0 - 0.18, SKY_Y1 + 0.18,
                  11.70, 11.85, mat_idx=m_dmet, uv_scale=3.0)

    # 6. Roof parapet coping ring (overhangs parapet by 2 cm) + caps & elevator doors
    _add_rect_ring(bm_frame, SLAB_X0, SLAB_X1, SLAB_Y0, SLAB_Y1, 0.32,
                   spec.Z_PARAPET - 0.02, spec.Z_PARAPET + 0.05, m_dmet, uv_scale=3.0)
    utils.add_box(bm_frame, -48.56, -36.44, 10.34, 23.66, 12.38, 12.46, mat_idx=m_dmet)
    for ex0, ex1, door_x in ((-51.80, -49.20, -51.68), (9.20, 11.80, 11.68)):
        utils.add_box(bm_frame, ex0 - 0.07, ex1 + 0.07, 15.83, 18.17, 12.08, 12.16, mat_idx=m_dmet)
        for z_fl in (spec.Z_GROUND_TOP, spec.Z_LVL2, spec.Z_LVL3):
            utils.add_box(bm_frame, door_x - 0.03, door_x + 0.03, 16.33, 17.67,
                          z_fl - 0.04, z_fl + 2.29, mat_idx=m_lmet, uv_scale=2.0)


def _build_miolo(bm, idx):
    """Build subtle interior room partitions, Foyer stair, library furniture, and Cine-Teatro tiers."""
    m_conc = idx["M_Concrete"]
    m_wood = idx["M_Wood_Warm"]
    m_terra = idx["M_Terracotta"]

    # 2 cm clear of curtain wall vertical mullions (10.60 + 0.07 = 10.67)
    iy0, iy1 = CORE_Y0 + 0.09, CORE_Y1 - 0.09

    # 1. Ground Level Interior Partitions (Z = 0.13 .. 3.24; spine Z offset by 0.02 m)
    zg0, zg1 = spec.Z_GROUND_TOP - 0.02, spec.Z_LVL2 - spec.SLAB_THICK + 0.02
    utils.add_box(bm, -45.20, -45.05, iy0, iy1, zg0, zg1, mat_idx=m_conc)
    utils.add_box(bm, -41.68, -41.52, iy0, iy1, zg0, zg1, mat_idx=m_conc)
    utils.add_box(bm, -34.48, -34.32, iy0, iy1, zg0, zg1, mat_idx=m_conc)
    utils.add_box(bm, -45.10, -34.40, 16.92, 17.08, zg0 - 0.02, zg1 + 0.02, mat_idx=m_conc)

    for tx in (-31.5, -26.5, -22.0, -16.5):
        utils.add_box(bm, tx - 1.4, tx + 1.4, 13.0, 14.0, zg0, 0.90, mat_idx=m_wood)
        utils.add_box(bm, tx - 1.4, tx + 1.4, 19.5, 20.5, zg0, 1.55, mat_idx=m_wood)

    # Foyer internal stair connecting 0.15 -> 3.50 (Bay 6)
    utils.add_stair_flight(bm, -10.6, -6.58, 17.6, 19.2, spec.Z_GROUND_TOP, 1.805,
                           steps=10, axis="X", dir_sign=1, mat_idx=m_conc)
    utils.add_box(bm, -6.64, -5.60, 17.5, 22.8, 1.62, 1.825, mat_idx=m_conc)
    for py in (17.65, 22.65):
        utils.add_box(bm, -5.85, -5.63, py - 0.11, py + 0.11, spec.Z_GROUND_TOP - 0.05, 1.65, mat_idx=m_conc)
    utils.add_stair_flight(bm, -10.82, -6.58, 20.8, 22.4, 1.825, spec.Z_LVL2 - 0.02,
                           steps=10, axis="X", dir_sign=-1, mat_idx=m_conc)

    utils.add_box(bm, -5.68, -5.52, iy0, iy1, zg0, zg1, mat_idx=m_conc)
    utils.add_box(bm, -5.60, 8.50, 16.92, 17.08, zg0 - 0.02, zg1 + 0.02, mat_idx=m_conc)
    utils.add_box(bm, 5.42, 5.58, iy0, iy1, zg0, zg1, mat_idx=m_conc)

    # 2. Level 2 Interior Partitions + Cine-Teatro Stage & Seating (Z = 3.48 .. 6.74)
    z2_0, z2_1 = spec.Z_LVL2 - 0.02, spec.Z_LVL3 - spec.SLAB_THICK + 0.02
    utils.add_box(bm, -45.6, -39.2, 11.4, 22.6, spec.Z_LVL2 - 0.02, 4.30, mat_idx=m_wood)
    for ti in range(8):
        tx0 = -36.5 + ti * 1.45
        tz1 = spec.Z_LVL2 + 0.32 * (ti + 1)
        utils.add_box(bm, tx0, tx0 + 1.42, 11.6, 22.4, spec.Z_LVL2 - 0.02, tz1, mat_idx=m_terra)

    utils.add_box(bm, -17.5, -14.5, 13.8, 14.5, z2_0, spec.Z_LVL2 + 1.05, mat_idx=m_wood)
    utils.add_box(bm, -5.68, -5.52, iy0, iy1, z2_0, z2_1, mat_idx=m_conc)
    utils.add_box(bm, 5.42, 5.58, iy0, iy1, z2_0, z2_1, mat_idx=m_conc)
    utils.add_box(bm, 1.52, 5.50, 16.92, 17.08, z2_0 - 0.02, z2_1 + 0.02, mat_idx=m_conc)

    # 3. Level 3 Interior Partitions (Bays 5-8: Salas Multiuso / CRAS / Sanitarios)
    z3_0, z3_1 = spec.Z_LVL3 - 0.02, spec.Z_ROOF - spec.SLAB_THICK + 0.02
    for px in (-12.88, -5.68, 1.52, 5.42):
        utils.add_box(bm, px, px + 0.16, iy0, 16.00, z3_0, z3_1, mat_idx=m_conc)
        utils.add_box(bm, px, px + 0.16, 18.00, iy1, z3_0, z3_1, mat_idx=m_conc)
    utils.add_box(bm, -19.65, 5.50, 15.92, 16.08, z3_0 - 0.02, z3_1 + 0.02, mat_idx=m_conc)
    utils.add_box(bm, -19.65, 5.50, 17.92, 18.08, z3_0 - 0.02, z3_1 + 0.02, mat_idx=m_conc)


def build(collection, root_parent, mats: dict) -> list:
    """Build Bloco Cultura & Uso Multiplo and return all created Blender objects."""
    zone_empty = utils.create_empty(
        "Zona_Bloco_Cultura",
        collection,
        parent=root_parent,
        location=(0.0, 0.0, 0.0),
        props=spec.ZONES["Zona_Bloco_Cultura"],
    )

    mat_list = [mats[n] for n in spec.MAT_NAMES]
    idx = {n: i for i, n in enumerate(spec.MAT_NAMES)}

    bm_estrutura = bmesh.new()
    bm_fachada = bmesh.new()
    bm_esquadrias = bmesh.new()
    bm_vidros = bmesh.new()
    bm_miolo = bmesh.new()

    _build_estrutura(bm_estrutura, idx)
    _build_fachada(bm_fachada, idx)
    _build_esquadrias_e_vidros(bm_esquadrias, bm_vidros, idx)
    _build_miolo(bm_miolo, idx)

    created = [zone_empty]
    parts = [
        (bm_estrutura, "SM_Cultura_Estrutura"),
        (bm_fachada, "SM_Cultura_Fachada"),
        (bm_esquadrias, "SM_Cultura_Esquadrias"),
        (bm_vidros, "SM_Cultura_Vidros"),
        (bm_miolo, "SM_Cultura_Miolo"),
    ]
    for bm, name in parts:
        ob = utils.finalize_bmesh(bm, name, collection, mat_list, parent=zone_empty, uv_scale=4.0)
        if ob is not None:
            created.append(ob)

    return created
