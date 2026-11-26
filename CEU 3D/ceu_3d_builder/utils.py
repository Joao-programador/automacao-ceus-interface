"""BMesh and Blender 5.2 scene helpers enforcing QA hygiene (outward normals, clean UVs, scale=1)."""

import math
import bmesh
import bpy
from mathutils import Matrix, Vector


def ensure_collection(name, parent=None):
    col = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    parent = parent or bpy.context.scene.collection
    if col.name not in parent.children:
        parent.children.link(col)
    return col


def create_empty(name, collection, parent=None, location=(0.0, 0.0, 0.0), props=None):
    ob = bpy.data.objects.new(name, None)
    ob.empty_display_type = "PLAIN_AXES"
    ob.empty_display_size = 1.0
    ob.location = location
    collection.objects.link(ob)
    if parent is not None:
        ob.parent = parent
    if props:
        for k, v in props.items():
            ob[k] = v
    return ob


def _ensure_uv_layer(bm):
    return bm.loops.layers.uv.active or bm.loops.layers.uv.new("UVMap")


def _box_uv_face(face, uv_layer, uv_scale):
    n = face.normal
    ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
    inv = 1.0 / max(uv_scale, 1e-4)
    for loop in face.loops:
        co = loop.vert.co
        if az >= ax and az >= ay:
            u, v = co.x * inv, co.y * inv
        elif ax >= ay:
            u, v = co.y * inv, co.z * inv
        else:
            u, v = co.x * inv, co.z * inv
        loop[uv_layer].uv = (u, v)


def _uv_area_face(face, uv_layer):
    pts = [l[uv_layer].uv for l in face.loops]
    a2 = sum(
        pts[i].x * pts[(i + 1) % len(pts)].y - pts[(i + 1) % len(pts)].x * pts[i].y
        for i in range(len(pts))
    )
    return abs(a2) * 0.5


def add_box(bm, x0, x1, y0, y1, z0, z1, mat_idx=0, uv_scale=4.0, top_uv_01=False):
    """Create an axis-aligned closed cuboid with outward normals and clean box UVs."""
    if x1 < x0:
        x0, x1 = x1, x0
    if y1 < y0:
        y0, y1 = y1, y0
    if z1 < z0:
        z0, z1 = z1, z0
    if (x1 - x0) < 1e-5 or (y1 - y0) < 1e-5 or (z1 - z0) < 1e-5:
        return []

    uv_layer = _ensure_uv_layer(bm)
    coords = [
        (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
    ]
    vs = [bm.verts.new(c) for c in coords]
    # Outward-wound quads
    quads = [
        (vs[3], vs[2], vs[1], vs[0]),  # -Z bottom
        (vs[4], vs[5], vs[6], vs[7]),  # +Z top
        (vs[0], vs[1], vs[5], vs[4]),  # -Y south
        (vs[2], vs[3], vs[7], vs[6]),  # +Y north
        (vs[3], vs[0], vs[4], vs[7]),  # -X west
        (vs[1], vs[2], vs[6], vs[5]),  # +X east
    ]
    faces = []
    for fi, q in enumerate(quads):
        f = bm.faces.new(q)
        f.material_index = mat_idx
        f.normal_update()
        if top_uv_01 and fi == 1:
            dx = max(1e-5, x1 - x0)
            dy = max(1e-5, y1 - y0)
            for l in f.loops:
                co = l.vert.co
                l[uv_layer].uv = ((co.x - x0) / dx, (co.y - y0) / dy)
        else:
            _box_uv_face(f, uv_layer, uv_scale)
        faces.append(f)
    return faces


def add_quad_prism(bm, bot_pts, top_pts, mat_idx=0, uv_scale=4.0):
    """Create a closed 8-vertex hexahedron given 4 CCW bottom XYZ points and 4 matching top XYZ points."""
    uv_layer = _ensure_uv_layer(bm)
    vb = [bm.verts.new(p) for p in bot_pts]
    vt = [bm.verts.new(p) for p in top_pts]
    quads = [
        (vb[3], vb[2], vb[1], vb[0]),
        (vt[0], vt[1], vt[2], vt[3]),
        (vb[0], vb[1], vt[1], vt[0]),
        (vb[1], vb[2], vt[2], vt[1]),
        (vb[2], vb[3], vt[3], vt[2]),
        (vb[3], vb[0], vt[0], vt[3]),
    ]
    faces = []
    for q in quads:
        f = bm.faces.new(q)
        f.material_index = mat_idx
        f.normal_update()
        _box_uv_face(f, uv_layer, uv_scale)
        faces.append(f)
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return faces


def add_cylinder(bm, cx, cy, z0, z1, radius, segs=24, mat_idx=0, uv_scale=4.0):
    """Create a closed watertight cylinder along Z with outward normals."""
    if z1 < z0:
        z0, z1 = z1, z0
    uv_layer = _ensure_uv_layer(bm)
    bot = []
    top = []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        x = cx + radius * math.cos(ang)
        y = cy + radius * math.sin(ang)
        bot.append(bm.verts.new((x, y, z0)))
        top.append(bm.verts.new((x, y, z1)))

    faces = []
    for i in range(segs):
        ni = (i + 1) % segs
        f = bm.faces.new((bot[i], bot[ni], top[ni], top[i]))
        f.material_index = mat_idx
        f.normal_update()
        u0 = (i / segs) * (2.0 * math.pi * radius) / uv_scale
        u1 = ((i + 1) / segs) * (2.0 * math.pi * radius) / uv_scale
        v0, v1 = z0 / uv_scale, z1 / uv_scale
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        for l, uv_val in zip(f.loops, uvs):
            l[uv_layer].uv = uv_val
        faces.append(f)

    f_bot = bm.faces.new(list(reversed(bot)))
    f_bot.material_index = mat_idx
    f_bot.normal_update()
    _box_uv_face(f_bot, uv_layer, uv_scale)
    faces.append(f_bot)

    f_top = bm.faces.new(top)
    f_top.material_index = mat_idx
    f_top.normal_update()
    _box_uv_face(f_top, uv_layer, uv_scale)
    faces.append(f_top)
    return faces


def add_prism_xy(bm, pts_xy, z0, z1, mat_idx=0, uv_scale=4.0):
    """Extrude a closed 2D CCW polygon in XY from z0 to z1 with clean triangulated caps if needed."""
    if z1 < z0:
        z0, z1 = z1, z0
    # Ensure CCW winding
    area2 = sum(
        pts_xy[i][0] * pts_xy[(i + 1) % len(pts_xy)][1]
        - pts_xy[(i + 1) % len(pts_xy)][0] * pts_xy[i][1]
        for i in range(len(pts_xy))
    )
    if area2 < 0:
        pts_xy = list(reversed(pts_xy))

    uv_layer = _ensure_uv_layer(bm)
    bot = [bm.verts.new((x, y, z0)) for x, y in pts_xy]
    top = [bm.verts.new((x, y, z1)) for x, y in pts_xy]
    n = len(pts_xy)
    faces = []
    for i in range(n):
        ni = (i + 1) % n
        f = bm.faces.new((bot[i], bot[ni], top[ni], top[i]))
        f.material_index = mat_idx
        f.normal_update()
        _box_uv_face(f, uv_layer, uv_scale)
        faces.append(f)

    fb = bm.faces.new(list(reversed(bot)))
    ft = bm.faces.new(top)
    for fc in (fb, ft):
        fc.material_index = mat_idx
        fc.normal_update()
        _box_uv_face(fc, uv_layer, uv_scale)
        faces.append(fc)

    # Triangulate n-gon caps (>4 verts) so zero ngons warning in qa_check
    if n > 4:
        res = bmesh.ops.triangulate(bm, faces=[fb, ft])
        for tf in res.get("faces", []):
            tf.material_index = mat_idx
            tf.normal_update()
            _box_uv_face(tf, uv_layer, uv_scale)
    return faces


def add_stair_flight(bm, x0, x1, y0, y1, z0, z1, steps=10, axis="Y", dir_sign=1, mat_idx=0, uv_scale=4.0):
    """Build a single monolithic watertight stair flight (zero coplanar side seams between steps)."""
    if x1 < x0:
        x0, x1 = x1, x0
    if y1 < y0:
        y0, y1 = y1, y0
    if steps < 1 or abs(z1 - z0) < 1e-4:
        return []

    uv_layer = _ensure_uv_layer(bm)
    dz = (z1 - z0) / steps
    soffit_drop = max(0.22, dz * 1.35)
    z_base = z0 - 0.14

    # Build 2D longitudinal profile (pos, z) in CCW order along stair direction
    if axis == "Y":
        span = y1 - y0
        p_start, p_end = (y0, y1) if dir_sign >= 0 else (y1, y0)
    else:
        span = x1 - x0
        p_start, p_end = (x0, x1) if dir_sign >= 0 else (x1, x0)

    dp = (p_end - p_start) / steps
    top_pts = []
    for i in range(steps):
        pa = p_start + i * dp
        pb = p_start + (i + 1) * dp
        za = z0 + i * dz
        zb = z0 + (i + 1) * dz
        if i == 0:
            top_pts.append((pa, z_base))
        top_pts.append((pa, zb))
        top_pts.append((pb, zb))
    # Bottom sloped soffit returning from top landing back to bottom start
    bot_pts = [(p_end, max(z_base, z1 - soffit_drop))]
    if steps > 1:
        bot_pts.append((p_start + dp, z_base))
    profile = top_pts + bot_pts

    # Check 2D signed area to enforce CCW winding for outward normals
    area2 = sum(
        profile[i][0] * profile[(i + 1) % len(profile)][1]
        - profile[(i + 1) % len(profile)][0] * profile[i][1]
        for i in range(len(profile))
    )
    if area2 < 0:
        profile = list(reversed(profile))

    if axis == "Y":
        v_a = [bm.verts.new((x0, p, z)) for p, z in profile]  # -X side
        v_b = [bm.verts.new((x1, p, z)) for p, z in profile]  # +X side
        f_a = bm.faces.new(list(reversed(v_a)))
        f_b = bm.faces.new(v_b)
    else:
        v_a = [bm.verts.new((p, y0, z)) for p, z in profile]  # -Y side
        v_b = [bm.verts.new((p, y1, z)) for p, z in profile]  # +Y side
        f_a = bm.faces.new(v_a)
        f_b = bm.faces.new(list(reversed(v_b)))

    n = len(profile)
    faces = [f_a, f_b]
    for i in range(n):
        ni = (i + 1) % n
        if axis == "Y":
            f = bm.faces.new((v_a[i], v_a[ni], v_b[ni], v_b[i]))
        else:
            f = bm.faces.new((v_a[ni], v_a[i], v_b[i], v_b[ni]))
        faces.append(f)

    for fc in faces:
        fc.material_index = mat_idx
        fc.normal_update()
        _box_uv_face(fc, uv_layer, uv_scale)

    # Triangulate the two multi-vertex side polygons so zero n-gons remain
    res = bmesh.ops.triangulate(bm, faces=[f_a, f_b])
    for tf in res.get("faces", []):
        tf.material_index = mat_idx
        tf.normal_update()
        _box_uv_face(tf, uv_layer, uv_scale)

    bmesh.ops.recalc_face_normals(bm, faces=list({f for f in bm.faces if f.is_valid and f.material_index == mat_idx}))
    return faces


def add_tree_stylized(bm, cx, cy, z_base, height=6.5, crown_r=2.1, trunk_idx=0, foliage_idx=1, seed=0):
    """Build a clean architectural low-poly tree sitting firmly in soil/ground (penetrates z_base - 0.05)."""
    trunk_h = height * 0.42
    add_cylinder(bm, cx, cy, z_base - 0.05, z_base + trunk_h + 0.35, radius=0.18, segs=8, mat_idx=trunk_idx, uv_scale=2.0)

    # 3 overlapping crisp faceted architectural canopy spheres (icospheres)
    uv_layer = _ensure_uv_layer(bm)
    offsets = [
        (0.0, 0.0, trunk_h + crown_r * 0.65, crown_r),
        (0.45 * crown_r, 0.28 * crown_r, trunk_h + crown_r * 0.45, crown_r * 0.72),
        (-0.42 * crown_r, -0.25 * crown_r, trunk_h + crown_r * 0.52, crown_r * 0.68),
    ]
    for idx_s, (ox, oy, oz, rad) in enumerate(offsets):
        ang = seed * 0.87 + idx_s * 1.1
        rx = ox * math.cos(ang) - oy * math.sin(ang)
        ry = ox * math.sin(ang) + oy * math.cos(ang)
        mat_xform = Matrix.Translation((cx + rx, cy + ry, z_base + oz))
        res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rad, matrix=mat_xform)
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index = foliage_idx
                f.normal_update()
                _box_uv_face(f, uv_layer, 3.0)


def add_sign_panel(bm, x0, x1, y0, y1, z0, z1, front_axis="-Y", mat_idx=0, frame_mat_idx=0):
    """Create a vertical sign panel whose front/back faces map cleanly to [0..1] UVs without distortion."""
    uv_layer = _ensure_uv_layer(bm)
    faces = add_box(bm, x0, x1, y0, y1, z0, z1, mat_idx=frame_mat_idx, uv_scale=2.0)
    for f in faces:
        n = f.normal
        is_target = (
            (front_axis in ("-Y", "+Y", "Y") and abs(n.y) > 0.9)
            or (front_axis in ("-X", "+X", "X") and abs(n.x) > 0.9)
        )
        if not is_target:
            continue
        f.material_index = mat_idx
        xs = [l.vert.co.x for l in f.loops]
        ys = [l.vert.co.y for l in f.loops]
        zs = [l.vert.co.z for l in f.loops]
        dz = max(1e-5, max(zs) - min(zs))
        zmin = min(zs)
        if abs(n.y) > 0.9:
            dx = max(1e-5, max(xs) - min(xs))
            xmin, xmax = min(xs), max(xs)
            for l in f.loops:
                u = (l.vert.co.x - xmin) / dx if n.y < 0 else (xmax - l.vert.co.x) / dx
                v = (l.vert.co.z - zmin) / dz
                l[uv_layer].uv = (u, v)
        else:
            dy = max(1e-5, max(ys) - min(ys))
            ymin, ymax = min(ys), max(ys)
            for l in f.loops:
                u = (l.vert.co.y - ymin) / dy if n.x > 0 else (ymax - l.vert.co.y) / dy
                v = (l.vert.co.z - zmin) / dz
                l[uv_layer].uv = (u, v)
    return faces


def finalize_bmesh(bm, name, collection, mat_list, parent=None, uv_scale=4.0,
                   shade_smooth=False, smooth_angle_deg=35.0, remove_doubles=0.0):
    """Clean, validate, strip unused material slots, assign UVs, and create object in collection."""
    if not bm.faces:
        bm.free()
        return None

    if remove_doubles > 0:
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=remove_doubles)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges[:])
    bm.normal_update()
    if not any(len(e.link_faces) > 2 for e in bm.edges):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

    if shade_smooth:
        thresh = math.radians(smooth_angle_deg)
        for f in bm.faces:
            f.smooth = True
        for e in bm.edges:
            if len(e.link_faces) == 2:
                e.smooth = e.calc_face_angle(0.0) <= thresh
            else:
                e.smooth = False

    uv_layer = _ensure_uv_layer(bm)
    for f in bm.faces:
        if _uv_area_face(f, uv_layer) < 1e-9:
            _box_uv_face(f, uv_layer, uv_scale)

    # Remap used material indices so zero unused slots remain on the object
    used_indices = sorted({f.material_index for f in bm.faces if 0 <= f.material_index < len(mat_list)})
    if not used_indices:
        used_indices = [0]
    remap = {old_i: new_i for new_i, old_i in enumerate(used_indices)}
    for f in bm.faces:
        f.material_index = remap.get(f.material_index, 0)

    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()

    for old_i in used_indices:
        me.materials.append(mat_list[old_i])
    me.validate()
    me.update()

    ob = bpy.data.objects.new(name, me)
    ob.location = (0.0, 0.0, 0.0)
    ob.rotation_euler = (0.0, 0.0, 0.0)
    ob.scale = (1.0, 1.0, 1.0)
    collection.objects.link(ob)
    if parent is not None:
        ob.parent = parent

    return ob
