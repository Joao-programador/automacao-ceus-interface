"""Main orchestrator to assemble, verify, render, and export the CEU Modelo-Padrao (Arranjo Paralelo).

Can be executed live inside Blender via MCP (localhost:9876) or headless.
"""

import math
import os
import sys
import bpy
from mathutils import Vector

BUILDER_DIR = os.path.dirname(os.path.abspath(__file__))
if BUILDER_DIR not in sys.path:
    sys.path.insert(0, BUILDER_DIR)

SKILLS_DIR = r"C:\Users\joao.barbosa\.gemini\config\skills"
for sub in (
    "blender-scene-setup/scripts",
    "blender-asset-qa/scripts",
    "blender-game-optimization/scripts",
    "blender-export-pipelines/scripts",
):
    p = os.path.join(SKILLS_DIR, sub)
    if p not in sys.path:
        sys.path.insert(0, p)

import importlib
import spec
import materials
import utils
import mod_entorno
import mod_bloco_cultura
import mod_bloco_cemei
import mod_bloco_esportivo
import vida_assets
import mod_vida_entorno
import mod_vida_esporte
import mod_vida_interiores


def _remove_collection_recursive(col):
    for child in list(col.children):
        _remove_collection_recursive(child)
    for ob in list(col.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.collections.remove(col)


def _clean_previous_ceu():
    """Remove only objects/collections created by previous runs of this builder + untouched startup Cube."""
    for col_name in ("CEU_Modelo_Padrao", "CEU_Apresentacao"):
        col = bpy.data.collections.get(col_name)
        if col is not None:
            _remove_collection_recursive(col)

    # Remove default startup Cube if untouched (8 verts, default name)
    for def_name in ("Cube", "Light", "Camera"):
        ob = bpy.data.objects.get(def_name)
        if ob is not None:
            if def_name == "Cube" and ob.type == "MESH" and len(ob.data.vertices) == 8:
                bpy.data.objects.remove(ob, do_unlink=True)
            elif def_name in ("Light", "Camera") and ob.name in bpy.context.scene.collection.objects:
                bpy.data.objects.remove(ob, do_unlink=True)

    bpy.data.orphans_purge(do_recursive=True)


def _setup_scene():
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0
    sc.unit_settings.length_unit = "METERS"

    # Set Khronos PBR Neutral for glTF parity (fallback safely)
    for vt in ("Khronos PBR Neutral", "AgX", "Standard"):
        try:
            sc.view_settings.view_transform = vt
            break
        except TypeError:
            continue
    sc.view_settings.exposure = -0.35

    # Prefer EEVEE (fast crisp architectural preview) with raytracing if available
    sc.render.engine = "BLENDER_EEVEE"
    if hasattr(sc, "eevee"):
        if hasattr(sc.eevee, "use_raytracing"):
            sc.eevee.use_raytracing = True
        if hasattr(sc.eevee, "taa_render_samples"):
            sc.eevee.taa_render_samples = 48


def _setup_lighting(pres_col):
    sc = bpy.context.scene

    # World Sky
    world = bpy.data.worlds.get("CEU_Sky_World") or bpy.data.worlds.new("CEU_Sky_World")
    sc.world = world
    nt = world.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    for st in ("MULTIPLE_SCATTERING", "NISHITA", "PREETHAM"):
        try:
            sky.sky_type = st
            break
        except TypeError:
            continue
    if hasattr(sky, "sun_elevation"):
        sky.sun_elevation = math.radians(36.0)
    if hasattr(sky, "sun_rotation"):
        sky.sun_rotation = math.radians(38.0)
    if hasattr(sky, "air_density"):
        sky.air_density = 1.1
    if hasattr(sky, "dust_density"):
        sky.dust_density = 1.0
    bg.inputs["Strength"].default_value = 0.28
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Primary Sun Light (SW afternoon angle casting clean courtyard shadows)
    sun_data = bpy.data.lights.new("Light_Sun_Main", type="SUN")
    sun_data.energy = 2.1
    sun_data.color = (1.0, 0.96, 0.90)
    sun_data.angle = math.radians(1.6)
    sun_ob = bpy.data.objects.new("Light_Sun_Main", sun_data)
    sun_ob.location = (-40.0, -45.0, 60.0)
    sun_dir = Vector((0.0, 0.0, 0.0)) - sun_ob.location
    sun_ob.rotation_euler = sun_dir.to_track_quat("-Z", "Y").to_euler()
    pres_col.objects.link(sun_ob)

    # Soft cool sky fill from NE so shadow facades remain legible
    fill_data = bpy.data.lights.new("Light_Sky_Fill", type="AREA")
    fill_data.energy = 85000.0
    fill_data.color = (0.78, 0.88, 1.0)
    fill_data.size = 90.0
    fill_ob = bpy.data.objects.new("Light_Sky_Fill", fill_data)
    fill_ob.location = (65.0, 65.0, 85.0)
    fill_dir = Vector((0.0, 0.0, 4.0)) - fill_ob.location
    fill_ob.rotation_euler = fill_dir.to_track_quat("-Z", "Y").to_euler()
    pres_col.objects.link(fill_ob)


def _create_camera(pres_col, name, loc, target, lens=34.0):
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens
    cam_data.clip_start = 0.5
    cam_data.clip_end = 600.0
    cam_ob = bpy.data.objects.new(name, cam_data)
    cam_ob.location = loc
    cam_ob.scale = (1.0, 1.0, 1.0)
    direction = Vector(target) - Vector(loc)
    cam_ob.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    pres_col.objects.link(cam_ob)
    return cam_ob


def _setup_cameras(pres_col):
    cams = {}
    cams["Cam_Hero_SW"] = _create_camera(
        pres_col, "Cam_Hero_SW", loc=(-88.0, -78.0, 38.0), target=(-4.0, 4.0, 5.0), lens=35.0
    )
    cams["Cam_Aerial_SE"] = _create_camera(
        pres_col, "Cam_Aerial_SE", loc=(92.0, -74.0, 42.0), target=(0.0, 4.0, 5.0), lens=35.0
    )
    cams["Cam_Aerial_NW"] = _create_camera(
        pres_col, "Cam_Aerial_NW", loc=(-88.0, 80.0, 40.0), target=(-2.0, 2.0, 5.0), lens=35.0
    )
    cams["Cam_Courtyard_Eye"] = _create_camera(
        pres_col, "Cam_Courtyard_Eye", loc=(28.0, -2.0, 2.2), target=(-24.0, 2.0, 5.5), lens=26.0
    )
    cams["Cam_Plaza_Totem"] = _create_camera(
        pres_col, "Cam_Plaza_Totem", loc=(-16.0, -56.0, 2.8), target=(-4.0, -14.0, 4.5), lens=28.0
    )
    cams["Cam_Esportivo_Pool"] = _create_camera(
        pres_col, "Cam_Esportivo_Pool", loc=(18.0, 24.0, 3.2), target=(42.0, 20.0, 3.5), lens=28.0
    )
    bpy.context.scene.camera = cams["Cam_Hero_SW"]
    return cams


def build_all(regen_textures=False):
    """Build the entire CEU Modelo-Padrao Paralelo scene in Blender."""
    if regen_textures or not os.path.isdir(spec.TEXTURE_DIR) or not os.listdir(spec.TEXTURE_DIR):
        import textures
        textures.generate_all()

    _clean_previous_ceu()
    _setup_scene()

    col_master = utils.ensure_collection("CEU_Modelo_Padrao")
    col_entorno = utils.ensure_collection("CEU_Entorno", col_master)
    col_cultura = utils.ensure_collection("CEU_Bloco_Cultura", col_master)
    col_cemei = utils.ensure_collection("CEU_Bloco_CEMEI", col_master)
    col_esporte = utils.ensure_collection("CEU_Bloco_Esportivo", col_master)
    col_pres = utils.ensure_collection("CEU_Apresentacao")

    root_empty = utils.create_empty(
        "CEU_Root",
        col_master,
        parent=None,
        location=(0.0, 0.0, 0.0),
        props={
            "ceu_project": "CEU Modelo-Padrao (Arranjo Paralelo)",
            "ceu_arrangement": "Paralelo",
            "ceu_units": "meters",
            "ceu_version": "1.0",
        },
    )

    mats = materials.build_materials()

    for mod in (
        materials,
        utils,
        vida_assets,
        mod_entorno,
        mod_bloco_cultura,
        mod_bloco_cemei,
        mod_bloco_esportivo,
        mod_vida_entorno,
        mod_vida_esporte,
        mod_vida_interiores,
    ):
        importlib.reload(mod)

    created = []
    created.extend(mod_entorno.build(col_entorno, root_empty, mats) or [])
    created.extend(mod_bloco_cultura.build(col_cultura, root_empty, mats) or [])
    created.extend(mod_bloco_cemei.build(col_cemei, root_empty, mats) or [])
    created.extend(mod_bloco_esportivo.build(col_esporte, root_empty, mats) or [])
    created.extend(mod_vida_entorno.build(col_entorno, root_empty, mats) or [])
    created.extend(mod_vida_esporte.build(col_esporte, root_empty, mats) or [])
    created.extend(mod_vida_interiores.build(col_cultura, root_empty, mats) or [])

    _setup_lighting(col_pres)
    cams = _setup_cameras(col_pres)
    bpy.context.view_layer.update()

    all_meshes = [o.name for o in col_master.all_objects if o.type == "MESH"]
    return {
        "ok": True,
        "root": root_empty.name,
        "mesh_count": len(all_meshes),
        "meshes": all_meshes,
        "cameras": list(cams.keys()),
    }


def run_qa():
    """Run scene_audit, qa_check (game profile), and mesh_stats (web budget)."""
    import scene_audit
    import qa_check
    import mesh_stats

    importlib.reload(scene_audit)
    importlib.reload(qa_check)
    importlib.reload(mesh_stats)

    col_master = bpy.data.collections.get("CEU_Modelo_Padrao")
    mesh_names = [o.name for o in col_master.all_objects if o.type == "MESH"]

    audit = scene_audit.run(objects=[o.name for o in col_master.all_objects])
    qa = qa_check.run(objects=mesh_names, profile="game", eps=0.005, tol=0.005, max_tris=350000)
    stats = mesh_stats.run(objects=mesh_names, budget="web")
    return {"scene_audit": audit, "qa_check": qa, "mesh_stats": stats}


def render_views(cam_names=None, width=1280, height=720):
    """Render inspection PNGs to output/renders/."""
    os.makedirs(spec.RENDER_DIR, exist_ok=True)
    sc = bpy.context.scene
    sc.render.image_settings.media_type = "IMAGE"
    sc.render.image_settings.file_format = "PNG"
    sc.render.resolution_x = width
    sc.render.resolution_y = height
    sc.render.resolution_percentage = 100

    col_pres = bpy.data.collections.get("CEU_Apresentacao")
    cams = [o for o in col_pres.objects if o.type == "CAMERA"]
    if cam_names:
        cams = [c for c in cams if c.name in cam_names]

    rendered = []
    for cam in cams:
        sc.camera = cam
        out_path = os.path.join(spec.RENDER_DIR, f"{cam.name}.png")
        sc.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        rendered.append(out_path)
    return rendered


def export_all():
    """Save .blend and export both standard .glb and web-compressed .glb with extras."""
    import export_asset

    importlib.reload(export_asset)
    os.makedirs(spec.OUTPUT_DIR, exist_ok=True)

    # Pack textures into .blend for portability
    bpy.ops.file.pack_all()
    blend_path = os.path.join(spec.OUTPUT_DIR, "CEU_Modelo_Padrao_Paralelo.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    col_master = bpy.data.collections.get("CEU_Modelo_Padrao")
    export_obs = [o.name for o in col_master.all_objects if o.type in ("MESH", "EMPTY")]

    glb_std_path = os.path.join(spec.OUTPUT_DIR, "CEU_Modelo_Padrao_Paralelo.glb")
    res_std = export_asset.run(
        preset="gltf",
        objects=export_obs,
        out=glb_std_path,
        no_anim=True,
        set=["export_extras=true"],
    )

    glb_web_path = os.path.join(spec.OUTPUT_DIR, "CEU_Modelo_Padrao_Paralelo_web.glb")
    res_web = export_asset.run(
        preset="web",
        objects=export_obs,
        out=glb_web_path,
        no_anim=True,
        set=["export_extras=true"],
    )

    return {
        "blend": blend_path,
        "blend_kb": round(os.path.getsize(blend_path) / 1024, 1) if os.path.exists(blend_path) else 0,
        "glb_standard": res_std,
        "glb_web": res_web,
    }
