"""Universal procedural PBR material library for Blender 4.x (world-space seamless shaders)."""

from __future__ import annotations
import bpy


def srgb_to_linear(c: float) -> float:
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def hex_rgba(h: str, a: float = 1.0):
    h = h.lstrip("#")
    return (
        srgb_to_linear(int(h[0:2], 16) / 255.0),
        srgb_to_linear(int(h[2:4], 16) / 255.0),
        srgb_to_linear(int(h[4:6], 16) / 255.0),
        a,
    )


def make_matte(name, hex_col, roughness=0.92, spec=0.07, noise_scale=0.0, bump_strength=0.0, bump_dist=0.02, col_var=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = hex_rgba(hex_col)
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if noise_scale > 0.0:
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = noise_scale
        noise.inputs["Detail"].default_value = 6.0
        noise.inputs["Roughness"].default_value = 0.65
        nt.links.new(geom.outputs["Position"], noise.inputs["Vector"])

        if col_var > 0.0:
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            c1 = hex_rgba(hex_col)
            c2 = (c1[0] * 0.72, c1[1] * 0.70, c1[2] * 0.68, 1.0)
            mix.inputs["A"].default_value = c1
            mix.inputs["B"].default_value = c2
            mr = nt.nodes.new("ShaderNodeMapRange")
            mr.clamp = True
            mr.inputs["From Min"].default_value = 0.28
            mr.inputs["From Max"].default_value = 0.72
            mr.inputs["To Min"].default_value = 0.0
            mr.inputs["To Max"].default_value = col_var
            nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
            nt.links.new(mr.outputs["Result"], mix.inputs["Factor"])
            nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

        if bump_strength > 0.0:
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = bump_strength
            bump.inputs["Distance"].default_value = bump_dist
            nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_section_strata(name, color_hi="#9c4f2c", color_lo="#6f351d", lower_color="#463831", strata_z=-5.0, bump_strength=0.45):
    """Seamless world-space cutaway earth/rock/sand/ice material with erosion grooves + deep strata transition."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.95
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.04
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])

    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.inputs["Scale"].default_value = 11.0
    n_fine.inputs["Detail"].default_value = 9.0
    n_fine.inputs["Roughness"].default_value = 0.72
    nt.links.new(geom.outputs["Position"], n_fine.inputs["Vector"])

    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.45, 1.45, 0.22)
    nt.links.new(geom.outputs["Position"], mapping.inputs["Vector"])
    n_groove = nt.nodes.new("ShaderNodeTexNoise")
    n_groove.inputs["Scale"].default_value = 2.1
    n_groove.inputs["Detail"].default_value = 6.0
    n_groove.inputs["Roughness"].default_value = 0.58
    nt.links.new(mapping.outputs["Vector"], n_groove.inputs["Vector"])

    n_strata = nt.nodes.new("ShaderNodeTexWave")
    n_strata.wave_type = "BANDS"
    n_strata.bands_direction = "Z"
    n_strata.inputs["Scale"].default_value = 0.45
    n_strata.inputs["Distortion"].default_value = 4.2
    n_strata.inputs["Detail"].default_value = 4.0
    nt.links.new(geom.outputs["Position"], n_strata.inputs["Vector"])

    mix_top = nt.nodes.new("ShaderNodeMix")
    mix_top.data_type = "RGBA"
    mix_top.inputs["A"].default_value = hex_rgba(color_hi)
    mix_top.inputs["B"].default_value = hex_rgba(color_lo)
    mr_c = nt.nodes.new("ShaderNodeMapRange")
    mr_c.clamp = True
    mr_c.inputs["From Min"].default_value = 0.28
    mr_c.inputs["From Max"].default_value = 0.72
    mr_c.inputs["To Min"].default_value = 0.0
    mr_c.inputs["To Max"].default_value = 0.90
    nt.links.new(n_groove.outputs["Fac"], mr_c.inputs["Value"])
    nt.links.new(mr_c.outputs["Result"], mix_top.inputs["Factor"])

    mr_depth = nt.nodes.new("ShaderNodeMapRange")
    mr_depth.clamp = True
    mr_depth.inputs["From Min"].default_value = strata_z - 0.55
    mr_depth.inputs["From Max"].default_value = strata_z + 0.45
    mr_depth.inputs["To Min"].default_value = 0.0
    mr_depth.inputs["To Max"].default_value = 1.0
    math_z = nt.nodes.new("ShaderNodeMath")
    math_z.operation = "ADD"
    nt.links.new(sep.outputs["Z"], math_z.inputs[0])
    math_mul = nt.nodes.new("ShaderNodeMath")
    math_mul.operation = "MULTIPLY"
    math_mul.inputs[1].default_value = 0.48
    nt.links.new(n_strata.outputs["Fac"], math_mul.inputs[0])
    nt.links.new(math_mul.outputs["Value"], math_z.inputs[1])
    nt.links.new(math_z.outputs["Value"], mr_depth.inputs["Value"])

    mix_lo = nt.nodes.new("ShaderNodeMix")
    mix_lo.data_type = "RGBA"
    mix_lo.inputs["A"].default_value = hex_rgba(lower_color)
    nt.links.new(mix_top.outputs["Result"], mix_lo.inputs["B"])
    nt.links.new(mr_depth.outputs["Result"], mix_lo.inputs["Factor"])
    nt.links.new(mix_lo.outputs["Result"], bsdf.inputs["Base Color"])

    math_b = nt.nodes.new("ShaderNodeMath")
    math_b.operation = "MULTIPLY_ADD"
    math_b.inputs[1].default_value = 0.40
    nt.links.new(n_fine.outputs["Fac"], math_b.inputs[0])
    nt.links.new(n_groove.outputs["Fac"], math_b.inputs[2])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.048
    nt.links.new(math_b.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_brick(name="BrickWall", c1="#b54826", c2="#873720", mortar="#8c8578", scale=1.95):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.92
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.05
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])
    add_xy = nt.nodes.new("ShaderNodeMath")
    add_xy.operation = "ADD"
    nt.links.new(sep.outputs["X"], add_xy.inputs[0])
    nt.links.new(sep.outputs["Y"], add_xy.inputs[1])
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(add_xy.outputs["Value"], comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])

    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.5
    brick.inputs["Color1"].default_value = hex_rgba(c1)
    brick.inputs["Color2"].default_value = hex_rgba(c2)
    brick.inputs["Mortar"].default_value = hex_rgba(mortar)
    brick.inputs["Scale"].default_value = scale
    brick.inputs["Mortar Size"].default_value = 0.020
    brick.inputs["Mortar Smooth"].default_value = 0.14
    brick.inputs["Bias"].default_value = 0.12
    brick.inputs["Brick Width"].default_value = 0.52
    brick.inputs["Row Height"].default_value = 0.22
    nt.links.new(comb.outputs["Vector"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.34
    bump.inputs["Distance"].default_value = 0.018
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_translucent(name, hex_col="#4c869f", alpha=0.67, roughness=0.12, spec=0.65):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = hex_rgba(hex_col)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Alpha"].default_value = alpha
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_metal(name, hex_col="#a8b0b8", roughness=0.30, metallic=0.88):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_rgba(hex_col)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


def make_emissive(name, hex_col="#fff6e5", strength=14.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = hex_rgba(hex_col)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def make_naming_outline(name="NamingCream", hex_col="#fcc99c"):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_rgba(hex_col)
    bsdf.inputs["Roughness"].default_value = 0.50
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = hex_rgba(hex_col)
        bsdf.inputs["Emission Strength"].default_value = 0.65
    return mat


def build_default_palette(custom_defs=None):
    """Build universal material library + merge any custom materials declared in film.json."""
    mats = {
        # Earth / cutaway section faces
        "red_clay": make_section_strata("red_clay", "#9c4f2c", "#6f351d", "#463831", -5.0, 0.45),
        "ochre_soil": make_section_strata("ochre_soil", "#a67546", "#774416", "#4b3b2f", -5.0, 0.42),
        "desert_sand": make_section_strata("desert_sand", "#b69564", "#927348", "#6d583e", -4.8, 0.32),
        "arctic_ice": make_section_strata("arctic_ice", "#c7dce8", "#91b6cc", "#4b718c", -4.6, 0.25),
        "ocean_water_section": make_translucent("ocean_water_section", "#2c6b94", alpha=0.52, roughness=0.08, spec=0.70),
        "seafloor_sand": make_section_strata("seafloor_sand", "#8c7a5b", "#6b5d44", "#3c362e", -6.0, 0.38),
        "rock": make_section_strata("rock", "#64615e", "#484441", "#2f2c2a", -5.5, 0.50),
        "mars_regolith": make_section_strata("mars_regolith", "#b15334", "#813520", "#4f261b", -5.0, 0.45),
        "topsoil": make_matte("topsoil", "#472714", 0.96, 0.04, 14.0, 0.38, 0.02, 0.25),
        # Surface & greenery
        "grass": make_matte("grass", "#6f802c", 0.92, 0.05, 8.0, 0.20, 0.02, 0.24),
        "far_grass": make_matte("far_grass", "#7c8b3f", 0.95, 0.03),
        "far_hill": make_matte("far_hill", "#b4bec2", 0.98, 0.02),
        "spruce": make_matte("spruce", "#123f23", 0.90, 0.05, 12.0, 0.22, 0.02, 0.22),
        "spruce_var": make_matte("spruce_var", "#1b4d2b", 0.90, 0.05, 10.0, 0.20, 0.02, 0.22),
        "bush": make_matte("bush", "#2b5e30", 0.92, 0.04, 10.0, 0.18, 0.02, 0.20),
        "trunk": make_matte("trunk", "#5c402c", 0.94, 0.04, 10.0, 0.30, 0.02, 0.22),
        "pebble": make_matte("pebble", "#6d5e52", 0.93, 0.05, 18.0, 0.30, 0.02, 0.25),
        "root": make_matte("root", "#5b3b24", 0.94, 0.04),
        "coral_orange": make_matte("coral_orange", "#d66842", 0.85, 0.08, 12.0, 0.25, 0.02, 0.18),
        "coral_teal": make_matte("coral_teal", "#3b9288", 0.85, 0.08, 12.0, 0.25, 0.02, 0.18),
        "kelp": make_matte("kelp", "#2c6840", 0.88, 0.05),
        "snow": make_matte("snow", "#dee2e8", 0.82, 0.12, 8.0, 0.14, 0.02, 0.10),
        # Architecture & engineering
        "brick": make_brick("brick"),
        "stone_brick": make_brick("stone_brick", "#8a8277", "#6f685f", "#534e47", 1.6),
        "concrete": make_matte("concrete", "#989893", 0.90, 0.06, 7.5, 0.20, 0.015, 0.22),
        "plank": make_matte("plank", "#d69e62", 0.84, 0.08, 8.0, 0.16, 0.015, 0.20),
        "timber": make_matte("timber", "#8d6844", 0.88, 0.06, 7.0, 0.24, 0.02, 0.22),
        "gravel": make_matte("gravel", "#78746d", 0.95, 0.05, 30.0, 0.48, 0.02, 0.35),
        "steel": make_metal("steel", "#a8b0b8", 0.30, 0.88),
        "hull_yellow": make_matte("hull_yellow", "#d9a22b", 0.42, 0.30, 6.0, 0.06, 0.01, 0.10),
        "hull_navy": make_matte("hull_navy", "#2d3c4e", 0.46, 0.26, 6.0, 0.08, 0.01, 0.12),
        "hull_interior": make_matte("hull_interior", "#c9cdd1", 0.78, 0.12, 6.0, 0.08, 0.01, 0.10),
        "brass": make_metal("brass", "#c99a44", 0.28, 0.90),
        "copper": make_metal("copper", "#b86843", 0.30, 0.88),
        "charcoal": make_matte("charcoal", "#2f3134", 0.72, 0.18),
        "glass": make_translucent("glass", "#b7d8ea", alpha=0.35, roughness=0.05, spec=0.80),
        "water": make_translucent("water", "#4c869f", alpha=0.68, roughness=0.12, spec=0.65),
        "water_top": make_matte("water_top", "#87b5c9", 0.16, 0.65),
        # Lights & teaching graphics
        "bulb_emit": make_emissive("bulb_emit", "#fff6e5", 14.0),
        "console_cyan": make_emissive("console_cyan", "#6ee7f5", 5.5),
        "console_amber": make_emissive("console_amber", "#ffbe55", 5.5),
        "fire_core": make_emissive("fire_core", "#fff4e2", 20.0),
        "fire_halo": make_emissive("fire_halo", "#ffba6e", 8.0),
        "naming_cream": make_naming_outline("naming_cream", "#fcc99c"),
        "naming_gold": make_naming_outline("naming_gold", "#f8d257"),
        "arrow_water": make_matte("arrow_water", "#77abd2", 0.62, 0.12),
        "arrow_air": make_matte("arrow_air", "#cde1f2", 0.62, 0.12),
        "arrow_heat": make_matte("arrow_heat", "#f9d2ab", 0.62, 0.12),
        "arrow_lift": make_matte("arrow_lift", "#ecd4a4", 0.62, 0.12),
        # Character & accents
        "skin": make_matte("skin", "#cfa07e", 0.76, 0.12),
        "skin_dark": make_matte("skin_dark", "#8c5640", 0.76, 0.12),
        "shirt_cream": make_matte("shirt_cream", "#dcd8d0", 0.86, 0.05),
        "shirt_navy": make_matte("shirt_navy", "#253e68", 0.86, 0.05),
        "shirt_orange": make_matte("shirt_orange", "#cc5d2a", 0.82, 0.06),
        "trousers_slate": make_matte("trousers_slate", "#5d6773", 0.88, 0.05),
        "boots": make_matte("boots", "#473324", 0.42, 0.28),
        "hair_brown": make_matte("hair_brown", "#2e2018", 0.85, 0.08),
        "eyes": make_matte("eyes", "#1e1712", 0.25, 0.50),
        "leather": make_matte("leather", "#553622", 0.55, 0.20),
        "hat_ochre": make_matte("hat_ochre", "#d9a238", 0.45, 0.28),
        "tool_wood": make_matte("tool_wood", "#b58958", 0.78, 0.08),
        "olive": make_matte("olive", "#556844", 0.92, 0.04),
        "red_accent": make_matte("red_accent", "#b83b2b", 0.48, 0.22),
        "yellow_accent": make_matte("yellow_accent", "#d8ab38", 0.48, 0.22),
        "blue_accent": make_matte("blue_accent", "#386e9c", 0.48, 0.22),
        "fox_orange": make_matte("fox_orange", "#c95b26", 0.86, 0.06),
        "white_soft": make_matte("white_soft", "#e4e2dc", 0.85, 0.06),
    }

    for cname, spec in (custom_defs or {}).items():
        kind = spec.get("kind", "matte")
        if kind == "matte":
            mats[cname] = make_matte(
                cname, spec.get("color", "#888888"),
                spec.get("roughness", 0.9), spec.get("spec", 0.08),
                spec.get("noise_scale", 0.0), spec.get("bump", 0.0),
                0.02, spec.get("col_var", 0.0),
            )
        elif kind == "metal":
            mats[cname] = make_metal(cname, spec.get("color", "#aaaaaa"), spec.get("roughness", 0.3), spec.get("metallic", 0.88))
        elif kind == "emissive":
            mats[cname] = make_emissive(cname, spec.get("color", "#ffffff"), spec.get("strength", 10.0))
        elif kind == "translucent":
            mats[cname] = make_translucent(cname, spec.get("color", "#5588aa"), spec.get("alpha", 0.65), spec.get("roughness", 0.12))
        elif kind == "strata":
            mats[cname] = make_section_strata(
                cname, spec.get("color_hi", "#9c4f2c"), spec.get("color_lo", "#6f351d"),
                spec.get("lower_color", "#463831"), spec.get("strata_z", -5.0), spec.get("bump", 0.42),
            )
        elif kind == "brick":
            mats[cname] = make_brick(cname, spec.get("c1", "#b54826"), spec.get("c2", "#873720"), spec.get("mortar", "#8c8578"), spec.get("scale", 1.95))
    return mats
