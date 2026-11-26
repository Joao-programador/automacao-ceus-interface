"""PBR material library for the CEU Modelo-Padrao (Blender 5.2 + glTF 2.0 compliant).

All materials use Image Texture -> Principled BSDF chains (no procedural shader nodes
that fail glTF export) and Khronos-calibrated albedo/roughness/metallic values.
"""

import os
import bpy
import spec


def _srgb_to_lin(rgb):
    out = []
    for c in rgb:
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


def _get_gltf_output_group():
    name = "glTF Material Output"
    g = bpy.data.node_groups.get(name)
    if g is None:
        g = bpy.data.node_groups.new(name, "ShaderNodeTree")
        g.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
        g.nodes.new("NodeGroupOutput")
        gi = g.nodes.new("NodeGroupInput")
        gi.location = (-200, 0)
    return g


def _load_img(filename, colorspace="sRGB"):
    path = os.path.join(spec.TEXTURE_DIR, filename)
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = colorspace
    return img


def _new_clean_mat(name):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (450, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (100, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def _attach_tex_pbr(mat, nt, bsdf, bc_file=None, orm_file=None, n_file=None,
                    base_srgb=None, roughness=0.5, metallic=0.0, normal_strength=0.6):
    if base_srgb is not None:
        bsdf.inputs["Base Color"].default_value = (*_srgb_to_lin(base_srgb), 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic

    if bc_file:
        t_bc = nt.nodes.new("ShaderNodeTexImage")
        t_bc.image = _load_img(bc_file, "sRGB")
        t_bc.location = (-500, 320)
        nt.links.new(t_bc.outputs["Color"], bsdf.inputs["Base Color"])

    if orm_file:
        t_orm = nt.nodes.new("ShaderNodeTexImage")
        t_orm.image = _load_img(orm_file, "Non-Color")
        t_orm.location = (-580, 40)
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        sep.location = (-280, 40)
        nt.links.new(t_orm.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
        nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

        grp = nt.nodes.new("ShaderNodeGroup")
        grp.node_tree = _get_gltf_output_group()
        grp.location = (450, -240)
        nt.links.new(sep.outputs["Red"], grp.inputs["Occlusion"])

    if n_file:
        t_n = nt.nodes.new("ShaderNodeTexImage")
        t_n.image = _load_img(n_file, "Non-Color")
        t_n.location = (-550, -260)
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.location = (-240, -260)
        nm.inputs["Strength"].default_value = normal_strength
        nt.links.new(t_n.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])


def build_materials():
    """Create and return a dict of {mat_name: bpy.types.Material}."""
    mats = {}

    # 1. Architectural Exposed Concrete (light warm gray)
    mat, nt, bsdf, _ = _new_clean_mat("M_Concrete")
    _attach_tex_pbr(mat, nt, bsdf, "T_Concrete_BC.png", "T_Concrete_ORM.png", "T_Concrete_N.png", normal_strength=0.45)
    mats["M_Concrete"] = mat

    # 2. Dark Basalt / Plinth Concrete
    mat, nt, bsdf, _ = _new_clean_mat("M_Concrete_Dark")
    _attach_tex_pbr(mat, nt, bsdf, None, None, "T_Concrete_N.png",
                    base_srgb=(0.18, 0.19, 0.22), roughness=0.80, metallic=0.0, normal_strength=0.30)
    mats["M_Concrete_Dark"] = mat

    # 3. Plaza Paver
    mat, nt, bsdf, _ = _new_clean_mat("M_Plaza_Paver")
    _attach_tex_pbr(mat, nt, bsdf, "T_Plaza_BC.png", "T_Plaza_ORM.png", "T_Plaza_N.png", normal_strength=0.35)
    mats["M_Plaza_Paver"] = mat

    # 4. Institutional Colors (Cultura Terracotta, CEMEI Ochre, Uso Multiplo Slate-Lilac, Esporte Blue)
    mat, nt, bsdf, _ = _new_clean_mat("M_Terracotta")
    _attach_tex_pbr(mat, nt, bsdf, None, None, "T_Concrete_N.png",
                    base_srgb=(0.72, 0.29, 0.22), roughness=0.52, metallic=0.0, normal_strength=0.18)
    mats["M_Terracotta"] = mat

    mat, nt, bsdf, _ = _new_clean_mat("M_Ochre")
    _attach_tex_pbr(mat, nt, bsdf, None, None, "T_Concrete_N.png",
                    base_srgb=(0.85, 0.63, 0.23), roughness=0.50, metallic=0.0, normal_strength=0.15)
    mats["M_Ochre"] = mat

    mat, nt, bsdf, _ = _new_clean_mat("M_Slate_Lilac")
    _attach_tex_pbr(mat, nt, bsdf, None, None, "T_Concrete_N.png",
                    base_srgb=(0.43, 0.39, 0.54), roughness=0.52, metallic=0.0, normal_strength=0.15)
    mats["M_Slate_Lilac"] = mat

    mat, nt, bsdf, _ = _new_clean_mat("M_Sport_Blue")
    _attach_tex_pbr(mat, nt, bsdf, None, None, "T_Concrete_N.png",
                    base_srgb=(0.17, 0.42, 0.69), roughness=0.44, metallic=0.0, normal_strength=0.15)
    mats["M_Sport_Blue"] = mat

    # 5. Metals (Dark Structural Steel/Mullions, Light Brushed Aluminum Brises/Roof)
    mat, nt, bsdf, _ = _new_clean_mat("M_Dark_Metal")
    _attach_tex_pbr(mat, nt, bsdf, base_srgb=(0.18, 0.20, 0.23), roughness=0.34, metallic=0.88)
    mats["M_Dark_Metal"] = mat

    mat, nt, bsdf, _ = _new_clean_mat("M_Light_Metal")
    _attach_tex_pbr(mat, nt, bsdf, base_srgb=(0.76, 0.78, 0.81), roughness=0.28, metallic=0.92)
    mats["M_Light_Metal"] = mat

    # 6. Architectural Glazing (semi-transparent tinted glass)
    mat, nt, bsdf, _ = _new_clean_mat("M_Glass_Arch")
    _attach_tex_pbr(mat, nt, bsdf, base_srgb=(0.50, 0.66, 0.74), roughness=0.06, metallic=0.0)
    bsdf.inputs["IOR"].default_value = 1.50
    bsdf.inputs["Alpha"].default_value = 0.40
    bsdf.inputs["Transmission Weight"].default_value = 0.55
    mat.surface_render_method = "BLENDED"
    mats["M_Glass_Arch"] = mat

    # 7. Warm Timber (benches, pergolas, acoustic slats)
    mat, nt, bsdf, _ = _new_clean_mat("M_Wood_Warm")
    _attach_tex_pbr(mat, nt, bsdf, "T_Wood_BC.png", "T_Wood_ORM.png")
    mats["M_Wood_Warm"] = mat

    # 8. Landscape (Grass, Soil, Tree Foliage)
    mat, nt, bsdf, _ = _new_clean_mat("M_Grass")
    _attach_tex_pbr(mat, nt, bsdf, "T_Grass_BC.png", None, "T_Grass_N.png", roughness=0.88, normal_strength=0.40)
    mats["M_Grass"] = mat

    mat, nt, bsdf, _ = _new_clean_mat("M_Soil_Mulch")
    _attach_tex_pbr(mat, nt, bsdf, base_srgb=(0.24, 0.17, 0.12), roughness=0.92, metallic=0.0)
    mats["M_Soil_Mulch"] = mat

    mat, nt, bsdf, _ = _new_clean_mat("M_Tree_Foliage")
    _attach_tex_pbr(mat, nt, bsdf, None, None, "T_Grass_N.png",
                    base_srgb=(0.24, 0.46, 0.22), roughness=0.72, metallic=0.0, normal_strength=0.25)
    mats["M_Tree_Foliage"] = mat

    # 9. Pool & Water
    mat, nt, bsdf, _ = _new_clean_mat("M_Water_Pool")
    _attach_tex_pbr(mat, nt, bsdf, None, None, "T_Water_N.png",
                    base_srgb=(0.18, 0.66, 0.80), roughness=0.06, metallic=0.0, normal_strength=0.35)
    bsdf.inputs["IOR"].default_value = 1.33
    bsdf.inputs["Alpha"].default_value = 0.68
    bsdf.inputs["Transmission Weight"].default_value = 0.62
    mat.surface_render_method = "BLENDED"
    mats["M_Water_Pool"] = mat

    mat, nt, bsdf, _ = _new_clean_mat("M_Pool_Tiles")
    _attach_tex_pbr(mat, nt, bsdf, "T_Pool_Tiles_BC.png", roughness=0.22, metallic=0.0)
    mats["M_Pool_Tiles"] = mat

    # 10. Courts & Totem
    mat, nt, bsdf, _ = _new_clean_mat("M_Court_Indoor")
    _attach_tex_pbr(mat, nt, bsdf, "T_Court_Indoor_BC.png", roughness=0.42, metallic=0.0)
    mats["M_Court_Indoor"] = mat

    mat, nt, bsdf, _ = _new_clean_mat("M_Court_Outdoor")
    _attach_tex_pbr(mat, nt, bsdf, "T_Court_Outdoor_BC.png", roughness=0.64, metallic=0.0)
    mats["M_Court_Outdoor"] = mat

    mat, nt, bsdf, _ = _new_clean_mat("M_Totem_CEU")
    _attach_tex_pbr(mat, nt, bsdf, "T_Totem_CEU_BC.png", roughness=0.38, metallic=0.0)
    mats["M_Totem_CEU"] = mat

    # 11. Warm Emissive Lamps
    mat, nt, bsdf, _ = _new_clean_mat("M_Lamp_Emissive")
    _attach_tex_pbr(mat, nt, bsdf, base_srgb=(1.0, 0.94, 0.80), roughness=0.20, metallic=0.0)
    bsdf.inputs["Emission Color"].default_value = (*_srgb_to_lin((1.0, 0.88, 0.65)), 1.0)
    bsdf.inputs["Emission Strength"].default_value = 2.4
    mats["M_Lamp_Emissive"] = mat

    return mats
