"""Tier-1 Universal Blender 4.x Scene Compiler for Cutaway 3D Studio.

Compiles ANY data-driven `film.json` blueprint (zero hardcoding!) into a
fully animated `.blend` file and renders via EEVEE Next (Metal/Vulkan/CUDA)
or Cycles, with automatic MPFB 163-bone rig + procedural 7-head rig fallback.
"""

from __future__ import annotations
import json
import math
import os
import random
import sys
from typing import Any, Dict, List

import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from cutaway_carver import carve_cutaway_section, carve_top_surface_strips
from materials import build_default_palette, hex_rgba


def smoothstep(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def smootherstep(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def vlerp(a, b, t: float) -> Vector:
    return Vector((lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)))


def make_collection(name: str):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def get_mat(mats: Dict[str, Any], name: str):
    if not name:
        return mats["concrete"]
    return mats.get(name, mats["concrete"])


# ---------------------------------------------------------------------------
# GEOMETRY PRIMITIVES
# ---------------------------------------------------------------------------
def add_box(name, center, size, mat, col, bevel=0.0, rot_deg=(0, 0, 0), pivot="center"):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if pivot == "bottom":
        bmesh.ops.translate(bm, vec=Vector((0, 0, size[2] * 0.5)), verts=bm.verts)
    elif pivot == "top":
        bmesh.ops.translate(bm, vec=Vector((0, 0, -size[2] * 0.5)), verts=bm.verts)
    elif pivot == "left":
        bmesh.ops.translate(bm, vec=Vector((size[0] * 0.5, 0, 0)), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    obj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    if mat:
        obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def add_cylinder(name, center, radius, depth, mat, col, verts=20, rot_deg=(0, 0, 0), radius2=None, pivot="center"):
    bm = bmesh.new()
    r2 = radius if radius2 is None else radius2
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=verts, radius1=radius, radius2=r2, depth=depth)
    if pivot == "bottom":
        bmesh.ops.translate(bm, vec=Vector((0, 0, depth * 0.5)), verts=bm.verts)
    elif pivot == "top":
        bmesh.ops.translate(bm, vec=Vector((0, 0, -depth * 0.5)), verts=bm.verts)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    obj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    if mat:
        obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def add_sphere(name, center, radius, mat, col, segs=16, rings=10, scale=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=radius)
    bmesh.ops.scale(bm, vec=Vector(scale), verts=bm.verts)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    if mat:
        obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def add_spruce_tier(name, center, r_bot, h_cone, mat, col, seed=0):
    rng = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=14, radius1=r_bot, radius2=r_bot * 0.06, depth=h_cone)
    for v in bm.verts:
        if v.co.z < -h_cone * 0.3:
            ang = math.atan2(v.co.y, v.co.x)
            scallop = 1.0 + 0.14 * math.sin(ang * 7.0 + seed) + rng.uniform(-0.04, 0.04)
            v.co.x *= scallop
            v.co.y *= scallop
            v.co.z += rng.uniform(-0.06, 0.05)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def add_3d_arrow(name, pos, rot_deg, length, shaft_w, head_w, depth, mat, col):
    shaft_len = length * 0.56
    hw, sw = head_w * 0.5, shaft_w * 0.5
    pts = [
        (-sw, 0.0, 0.0), (sw, 0.0, 0.0), (sw, 0.0, -shaft_len),
        (hw, 0.0, -shaft_len), (0.0, 0.0, -length),
        (-hw, 0.0, -shaft_len), (-sw, 0.0, -shaft_len),
    ]
    bm = bmesh.new()
    vf = [bm.verts.new((x, -depth * 0.5, z)) for (x, _, z) in pts]
    vb = [bm.verts.new((x, depth * 0.5, z)) for (x, _, z) in pts]
    bm.faces.new(vf)
    bm.faces.new(list(reversed(vb)))
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([vf[i], vf[j], vb[j], vb[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(pos)
    obj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def add_3d_tube_outline(name, x0, x1, z0, z1, y_pos, tube_r, mat, col):
    curve = bpy.data.curves.new(name, type="CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = tube_r
    curve.bevel_resolution = 6
    curve.use_fill_caps = True
    spline = curve.splines.new("POLY")
    corners = [(x0, z1), (x1, z1), (x1, z0), (x0, z0), (x0, z1)]
    pts = []
    for ci in range(4):
        ax, az = corners[ci]
        bx, bz = corners[ci + 1]
        for s in range(8):
            u = s / 8.0
            pts.append((lerp(ax, bx, u), y_pos, lerp(az, bz, u), 1.0))
    pts.append((x0, y_pos, z1, 1.0))
    spline.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        spline.points[i].co = p
    obj = bpy.data.objects.new(name, curve)
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj, curve


# ---------------------------------------------------------------------------
# CALM SMOOTHSTEP ANIMATION TRACKS
# ---------------------------------------------------------------------------
def apply_anim(obj, spec: Dict[str, Any], total_frames: int, curve_data=None):
    if not spec:
        return
    kind = spec.get("kind")
    f_start = int(spec.get("start", 1))
    f_dur = max(2, int(spec.get("duration", 16)))

    if kind == "drop":
        tx, ty, tz = tuple(obj.location)
        drop_h = float(spec.get("drop_height", 2.6))
        sink = float(spec.get("sink_frac", 0.012))
        obj.scale = (0.0001, 0.0001, 0.0001)
        obj.location = (tx, ty, tz + drop_h)
        obj.keyframe_insert("scale", frame=max(1, f_start - 2))
        obj.keyframe_insert("location", frame=max(1, f_start - 2))
        obj.scale = (1, 1, 1)
        obj.keyframe_insert("scale", frame=f_start)
        for s in range(0, f_dur + 1, 2):
            u = smoothstep(s / f_dur)
            obj.location = (tx, ty, lerp(tz + drop_h, tz - drop_h * sink, u))
            obj.keyframe_insert("location", frame=f_start + s)
        obj.location = (tx, ty, tz)
        obj.keyframe_insert("location", frame=f_start + f_dur + 5)

    elif kind == "pop":
        peak = float(spec.get("peak", 1.14))
        f_up = max(3, int(spec.get("up_frames", 7)))
        f_set = max(3, int(spec.get("settle_frames", 5)))
        obj.scale = (0.0001, 0.0001, 0.0001)
        obj.keyframe_insert("scale", frame=max(1, f_start - 1))
        obj.scale = (peak, peak, peak)
        obj.keyframe_insert("scale", frame=f_start + f_up)
        obj.scale = (1.0, 1.0, 1.0)
        obj.keyframe_insert("scale", frame=f_start + f_up + f_set)
        if spec.get("hide_frame"):
            hf = int(spec["hide_frame"])
            obj.scale = (1.0, 1.0, 1.0)
            obj.keyframe_insert("scale", frame=hf - 1)
            obj.scale = (0.0001, 0.0001, 0.0001)
            obj.keyframe_insert("scale", frame=hf + 5)

    elif kind in ("extrude_z", "extrude_x"):
        axis = 2 if kind == "extrude_z" else 0
        sc0 = [1.0, 1.0, 1.0]
        sc0[axis] = 0.0001
        obj.scale = tuple(sc0)
        obj.keyframe_insert("scale", frame=max(1, f_start - 1))
        for s in range(0, f_dur + 1, 2):
            sc = [1.0, 1.0, 1.0]
            sc[axis] = max(0.0001, smoothstep(s / f_dur))
            obj.scale = tuple(sc)
            obj.keyframe_insert("scale", frame=f_start + s)
        obj.scale = (1.0, 1.0, 1.0)
        obj.keyframe_insert("scale", frame=f_start + f_dur)

    elif kind == "hide_toggle":
        show_f = int(spec.get("show_frame", 1))
        hide_f = spec.get("hide_frame")
        if show_f > 1:
            obj.scale = (0.0001, 0.0001, 0.0001)
            obj.keyframe_insert("scale", frame=show_f - 1)
        obj.scale = (1.0, 1.0, 1.0)
        obj.keyframe_insert("scale", frame=show_f)
        if hide_f is not None:
            hf = int(hide_f)
            obj.scale = (1.0, 1.0, 1.0)
            obj.keyframe_insert("scale", frame=hf - 1)
            obj.scale = (0.0001, 0.0001, 0.0001)
            obj.keyframe_insert("scale", frame=hf)

    elif kind == "shrink_down":
        obj.scale = (1.0, 1.0, 1.0)
        obj.keyframe_insert("scale", frame=f_start)
        obj.scale = (1.0, 1.0, 0.0001)
        obj.keyframe_insert("scale", frame=f_start + f_dur)

    elif kind == "hinge_rotate":
        if spec.get("show_frame"):
            sf = int(spec["show_frame"])
            obj.scale = (0.0001, 0.0001, 0.0001)
            obj.keyframe_insert("scale", frame=max(1, sf - 1))
            obj.scale = (1.0, 1.0, 1.0)
            obj.keyframe_insert("scale", frame=sf)
        rot_from = spec.get("from_deg", [0, 0, 0])
        rot_to = spec.get("to_deg", [0, -62, 0])
        obj.rotation_euler = Euler([math.radians(a) for a in rot_from], "XYZ")
        obj.keyframe_insert("rotation_euler", frame=max(1, f_start - 1))
        for s in range(0, f_dur + 1, 2):
            u = smoothstep(s / f_dur)
            ang = [math.radians(lerp(rot_from[i], rot_to[i], u)) for i in range(3)]
            obj.rotation_euler = Euler(ang, "XYZ")
            obj.keyframe_insert("rotation_euler", frame=f_start + s)

    elif kind == "draw_outline" and curve_data is not None:
        hold_end = int(spec.get("wipe_start", f_start + f_dur + 28))
        wipe_dur = int(spec.get("wipe_duration", 12))
        curve_data.bevel_factor_start = 0.0
        curve_data.bevel_factor_end = 0.0
        curve_data.keyframe_insert("bevel_factor_start", frame=1)
        curve_data.keyframe_insert("bevel_factor_end", frame=max(1, f_start - 1))
        for s in range(0, f_dur + 1, 2):
            curve_data.bevel_factor_end = smoothstep(s / f_dur)
            curve_data.keyframe_insert("bevel_factor_end", frame=f_start + s)
        curve_data.bevel_factor_start = 0.0
        curve_data.keyframe_insert("bevel_factor_start", frame=hold_end)
        for s in range(0, wipe_dur + 1, 2):
            curve_data.bevel_factor_start = smoothstep(s / wipe_dur)
            curve_data.keyframe_insert("bevel_factor_start", frame=hold_end + s)

    elif kind == "bob_wave":
        f_end = int(spec.get("end", total_frames))
        amp = float(spec.get("amp", 0.14))
        period = float(spec.get("period", 26.0))
        phase = float(spec.get("phase", 0.0))
        axis = int(spec.get("axis", 2))
        base_loc = list(obj.location)
        obj.scale = (0.0001, 0.0001, 0.0001)
        obj.keyframe_insert("scale", frame=max(1, f_start - 1))
        obj.scale = (1.10, 1.10, 1.10)
        obj.keyframe_insert("scale", frame=f_start + 6)
        obj.scale = (1.0, 1.0, 1.0)
        obj.keyframe_insert("scale", frame=f_start + 10)
        if f_end < total_frames:
            obj.scale = (1.0, 1.0, 1.0)
            obj.keyframe_insert("scale", frame=f_end - 6)
            obj.scale = (0.0001, 0.0001, 0.0001)
            obj.keyframe_insert("scale", frame=f_end)
        for f in range(f_start, min(f_end, total_frames) + 1, 2):
            loc = list(base_loc)
            loc[axis] += amp * math.sin((f - f_start) * 2.0 * math.pi / period + phase)
            obj.location = tuple(loc)
            obj.keyframe_insert("location", frame=f)

    elif kind == "spin":
        axis = int(spec.get("axis", 0))
        deg_per_sec = float(spec.get("deg_per_sec", 120.0))
        fps = bpy.context.scene.render.fps
        for f in range(f_start, total_frames + 1, 4):
            rot = list(obj.rotation_euler)
            rot[axis] = math.radians(((f - f_start) / fps) * deg_per_sec)
            obj.rotation_euler = Euler(rot, "XYZ")
            obj.keyframe_insert("rotation_euler", frame=f)

    elif kind == "wag_z":
        amp_deg = float(spec.get("amp_deg", 22.0))
        period = float(spec.get("period", 16.0))
        for f in range(f_start, total_frames + 1, 3):
            w = math.radians(amp_deg * math.sin((f - f_start) * 2.0 * math.pi / period))
            obj.rotation_euler = Euler((0, 0, w), "XYZ")
            obj.keyframe_insert("rotation_euler", frame=f)


# ---------------------------------------------------------------------------
# UNIVERSAL CHARACTER BUILDER (MPFB 163-BONE RIG + PROCEDURAL 7-HEAD FALLBACK)
# ---------------------------------------------------------------------------
POSE_BONES = [
    "spine03", "head",
    "upperarm01.L", "lowerarm01.L",
    "upperarm01.R", "lowerarm01.R",
    "upperleg01.L", "lowerleg01.L",
    "upperleg01.R", "lowerleg01.R",
]


def _try_build_mpfb_character(ch_spec: Dict[str, Any], col, mats):
    try:
        from bl_ext.blender_org.mpfb.services.humanservice import HumanService
    except Exception:
        return None

    human = HumanService.create_human()
    rig = HumanService.add_builtin_rig(human, "default", import_weights=True)
    cid = ch_spec.get("id", "hero")
    rig.name = f"Char_{cid}_Rig"
    human.name = f"Char_{cid}_Body"

    for o in (rig, human):
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)

    m_skin = get_mat(mats, ch_spec.get("skin_mat", "skin"))
    m_shirt = get_mat(mats, ch_spec.get("shirt_mat", "shirt_cream"))
    m_pants = get_mat(mats, ch_spec.get("pants_mat", "trousers_slate"))
    m_boots = get_mat(mats, ch_spec.get("boots_mat", "boots"))
    m_hair = get_mat(mats, ch_spec.get("hair_mat", "hair_brown"))
    m_eyes = get_mat(mats, "eyes")

    human.data.materials.clear()
    for m in (m_skin, m_shirt, m_pants, m_boots, m_hair, m_eyes):
        human.data.materials.append(m)

    body_idx = human.vertex_groups["body"].index
    body_verts = {v.index for v in human.data.vertices if any(g.group == body_idx and g.weight > 0.5 for g in v.groups)}

    for poly in human.data.polygons:
        c = poly.center
        if c.z < 0.145:
            poly.material_index = 3
        elif c.z < 0.920:
            poly.material_index = 2
        elif c.z < 1.375 and abs(c.x) < 0.260 and not (c.z > 1.340 and abs(c.x) < 0.088):
            poly.material_index = 1
        elif c.z > 1.565 or (c.z > 1.49 and c.y > -0.025):
            poly.material_index = 4
        elif 1.540 < c.z < 1.575 and c.y < -0.105 and 0.018 < abs(c.x) < 0.048:
            poly.material_index = 5
        else:
            poly.material_index = 0
        poly.use_smooth = True

    def make_shell(name, mat, keep_fn, thickness=0.017):
        gm = human.data.copy()
        gm.name = name + "_Mesh"
        go = bpy.data.objects.new(name, gm)
        col.objects.link(go)
        for vg in human.vertex_groups:
            go.vertex_groups.new(name=vg.name)
        for v in human.data.vertices:
            for g in v.groups:
                go.vertex_groups[g.group].add([v.index], g.weight, "REPLACE")
        bm = bmesh.new()
        bm.from_mesh(gm)
        dels = [f for f in bm.faces if not (all(v.index in body_verts for v in f.verts) and keep_fn(f.calc_center_median()))]
        bmesh.ops.delete(bm, geom=dels, context="FACES")
        bm.to_mesh(gm)
        bm.free()
        gm.materials.clear()
        gm.materials.append(mat)
        for p in gm.polygons:
            p.use_smooth = True
        go.parent = rig
        go.modifiers.new("Armature", "ARMATURE").object = rig
        sol = go.modifiers.new("Solidify", "SOLIDIFY")
        sol.thickness = thickness
        sol.offset = 1.0
        sol.use_even_offset = True
        return go

    make_shell(f"{cid}_Shirt", m_shirt, lambda c: 0.865 < c.z < 1.368 and abs(c.x) < 0.252 and not (c.z > 1.338 and abs(c.x) < 0.086), 0.018)
    make_shell(f"{cid}_Pants", m_pants, lambda c: 0.140 < c.z < 0.922, 0.017)
    make_shell(f"{cid}_Boots", m_boots, lambda c: c.z < 0.165, 0.013)

    def attach_bone(obj, bone_name):
        bpy.context.view_layer.update()
        pb = rig.pose.bones[bone_name]
        tail_mat = Matrix.Translation(rig.matrix_world @ pb.tail) @ (rig.matrix_world.to_3x3() @ pb.matrix.to_3x3()).to_4x4()
        obj.parent = rig
        obj.parent_type = "BONE"
        obj.parent_bone = bone_name
        obj.matrix_parent_inverse = tail_mat.inverted()

    belt = add_cylinder(f"{cid}_Belt", (0, 0.005, 0.905), 0.155, 0.048, get_mat(mats, "leather"), col, verts=24)
    belt.scale = (1.16, 0.88, 1.0)
    attach_bone(belt, "spine05")

    headgear = ch_spec.get("headgear", "hat")
    hat_mat = get_mat(mats, ch_spec.get("headgear_mat", "hat_ochre"))
    if headgear == "hat":
        for p in (
            add_sphere(f"{cid}_HatDome", (0, -0.040, 1.622), 0.104, hat_mat, col, 22, 12, (1.06, 1.18, 0.78)),
            add_cylinder(f"{cid}_HatBrim", (0, -0.044, 1.594), 0.158, 0.016, hat_mat, col, 24),
            add_cylinder(f"{cid}_HatBand", (0, -0.040, 1.608), 0.108, 0.022, get_mat(mats, "leather"), col, 24),
        ):
            if "Brim" in p.name:
                p.scale = (1.04, 1.18, 1.0)
            elif "Band" in p.name:
                p.scale = (1.06, 1.18, 1.0)
            attach_bone(p, "head")
    elif headgear == "helmet":
        hlm = add_sphere(f"{cid}_Helmet", (0, -0.036, 1.612), 0.125, hat_mat, col, 20, 12, (1.04, 1.14, 0.92))
        attach_bone(hlm, "head")
    elif headgear == "dome_helmet":
        hlm = add_sphere(f"{cid}_DomeHelmet", (0, -0.038, 1.565), 0.148, get_mat(mats, "glass"), col, 22, 14)
        ring = add_cylinder(f"{cid}_DomeCollar", (0, -0.030, 1.430), 0.135, 0.045, get_mat(mats, "steel"), col, 22)
        attach_bone(hlm, "head")
        attach_bone(ring, "head")

    # Build optional tools (shovel, mallet, wrench)
    tools = {}
    sh = bpy.data.objects.new(f"{cid}_Shovel", None)
    col.objects.link(sh)
    add_cylinder(f"{cid}_ShH", (0, 0, -0.24), 0.019, 0.94, get_mat(mats, "tool_wood"), col, 12).parent = sh
    add_box(f"{cid}_ShG", (0, 0, 0.23), (0.11, 0.028, 0.028), get_mat(mats, "tool_wood"), col, 0.005).parent = sh
    add_box(f"{cid}_ShB", (0, 0.015, -0.82), (0.20, 0.016, 0.28), get_mat(mats, "steel"), col, 0.004, (10, 0, 0)).parent = sh
    tools["shovel"] = sh

    ml = bpy.data.objects.new(f"{cid}_Mallet", None)
    col.objects.link(ml)
    add_cylinder(f"{cid}_MlH", (0, 0, 0.12), 0.016, 0.42, get_mat(mats, "tool_wood"), col, 12).parent = ml
    add_box(f"{cid}_MlB", (0, 0, 0.34), (0.18, 0.085, 0.095), get_mat(mats, "timber"), col, 0.008).parent = ml
    tools["mallet"] = ml

    wr = bpy.data.objects.new(f"{cid}_Wrench", None)
    col.objects.link(wr)
    add_box(f"{cid}_WrH", (0, 0, 0.18), (0.036, 0.018, 0.38), get_mat(mats, "steel"), col, 0.005).parent = wr
    add_cylinder(f"{cid}_WrHead", (0, 0, 0.37), 0.055, 0.022, get_mat(mats, "steel"), col, 12, (90, 0, 0)).parent = wr
    tools["wrench"] = wr

    return {"type": "mpfb", "rig": rig, "tools": tools}


def _aim_bone(rig, bname, target_dir):
    bpy.context.view_layer.update()
    pb = rig.pose.bones[bname]
    cur_y = (pb.matrix.to_3x3() @ Vector((0, 1, 0))).normalized()
    q_delta = cur_y.rotation_difference(target_dir.normalized())
    bmat = pb.matrix.to_3x3()
    q_local = bmat.inverted().to_quaternion() @ q_delta @ bmat.to_quaternion()
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = (pb.rotation_quaternion @ q_local).normalized()
    bpy.context.view_layer.update()


def animate_mpfb_character(char_obj, ch_spec: Dict[str, Any]):
    rig = char_obj["rig"]
    tools = char_obj["tools"]
    actions = ch_spec.get("actions", [])
    if not actions:
        return

    for act in actions:
        f0 = int(act.get("start", 1))
        f1 = int(act.get("end", f0 + 30))
        step = max(3, int(act.get("step", 6)))
        pose = act.get("pose", "idle")
        loc_from = act.get("loc", [0, 1.5, -3.0])
        loc_to = act.get("loc_end", loc_from)
        rot_z = float(act.get("rot_z", 0.0))
        tool_name = act.get("tool", "none")
        period = float(act.get("cycle_frames", 28.0))

        frames = list(range(f0, f1 + 1, step))
        if frames[-1] != f1:
            frames.append(f1)

        for f in frames:
            u = smoothstep((f - f0) / max(1, (f1 - f0)))
            loc = vlerp(loc_from, loc_to, u)
            phase = ((f - f0) / max(4.0, period)) * 2.0 * math.pi
            breath = math.sin(phase) * 0.022

            for pb in rig.pose.bones:
                pb.rotation_mode = "QUATERNION"
                pb.rotation_quaternion = (1, 0, 0, 0)
                pb.location = (0, 0, 0)
            rig.location = loc
            rig.rotation_euler = Euler((0, 0, math.radians(rot_z)), "XYZ")
            bpy.context.view_layer.update()

            if pose == "dig":
                s = math.sin(phase)
                lean = -0.18 - 0.14 * max(0.0, s)
                _aim_bone(rig, "spine03", Vector((0.0, lean, 0.96)))
                _aim_bone(rig, "head", Vector((0.04, lean - 0.16, 0.92)))
                az = -0.52 - 0.26 * s
                _aim_bone(rig, "upperarm01.R", Vector((-0.24, -0.64, az)))
                _aim_bone(rig, "lowerarm01.R", Vector((0.20, -0.82, az + 0.15)))
                _aim_bone(rig, "upperarm01.L", Vector((0.10, -0.75, az + 0.06)))
                _aim_bone(rig, "lowerarm01.L", Vector((-0.44, -0.78, az + 0.22)))
                _aim_bone(rig, "upperleg01.L", Vector((0.14, -0.16, -0.97)))
                _aim_bone(rig, "lowerleg01.L", Vector((0.05, 0.08, -0.99)))
                _aim_bone(rig, "upperleg01.R", Vector((-0.14, 0.14, -0.98)))
                _aim_bone(rig, "lowerleg01.R", Vector((-0.05, 0.18, -0.98)))
            elif pose == "shield":
                sh = math.sin(phase) * 0.035
                _aim_bone(rig, "spine03", Vector((0.06 + sh, -0.24, 0.96)))
                _aim_bone(rig, "head", Vector((0.08, -0.42 + sh, 0.90)))
                _aim_bone(rig, "upperarm01.R", Vector((-0.55, -0.68, 0.48 + sh)))
                _aim_bone(rig, "lowerarm01.R", Vector((0.78, -0.45, 0.44)))
                _aim_bone(rig, "upperarm01.L", Vector((0.52, -0.58, 0.62 - sh)))
                _aim_bone(rig, "lowerarm01.L", Vector((-0.62, -0.52, 0.58)))
                _aim_bone(rig, "upperleg01.L", Vector((0.14, -0.24, -0.95)))
                _aim_bone(rig, "lowerleg01.L", Vector((0.05, 0.18, -0.97)))
                _aim_bone(rig, "upperleg01.R", Vector((-0.14, -0.20, -0.96)))
                _aim_bone(rig, "lowerleg01.R", Vector((-0.04, 0.16, -0.98)))
            elif pose in ("hammer", "work"):
                sw = math.sin(phase) * 0.22
                _aim_bone(rig, "spine03", Vector((-0.04, 0.06 + breath, 0.99)))
                _aim_bone(rig, "head", Vector((-0.08, -0.06 + sw * 0.2, 0.98)))
                _aim_bone(rig, "upperarm01.R", Vector((-0.38, -0.42, -0.78 + sw)))
                _aim_bone(rig, "lowerarm01.R", Vector((-0.14, -0.82, 0.52 + sw)))
                _aim_bone(rig, "upperarm01.L", Vector((0.50, -0.52, 0.60 - sw * 0.3)))
                _aim_bone(rig, "lowerarm01.L", Vector((0.25, -0.56, 0.76)))
                _aim_bone(rig, "upperleg01.L", Vector((0.11, -0.06, -0.99)))
                _aim_bone(rig, "lowerleg01.L", Vector((0.04, 0.05, -0.99)))
                _aim_bone(rig, "upperleg01.R", Vector((-0.11, -0.05, -0.99)))
                _aim_bone(rig, "lowerleg01.R", Vector((-0.04, 0.05, -0.99)))
            elif pose in ("inspect", "point"):
                _aim_bone(rig, "spine03", Vector((0.04, -0.12 + breath, 0.99)))
                _aim_bone(rig, "head", Vector((0.12, -0.34 + breath, 0.93)))
                _aim_bone(rig, "upperarm01.R", Vector((-0.24, -0.20, -0.94)))
                _aim_bone(rig, "lowerarm01.R", Vector((-0.12, -0.30, -0.94)))
                _aim_bone(rig, "upperarm01.L", Vector((0.26, -0.58, -0.74 + breath * 1.8)))
                _aim_bone(rig, "lowerarm01.L", Vector((0.22, -0.72, -0.64)))
                _aim_bone(rig, "upperleg01.L", Vector((0.10, -0.05, -0.99)))
                _aim_bone(rig, "lowerleg01.L", Vector((0.03, 0.05, -0.99)))
                _aim_bone(rig, "upperleg01.R", Vector((-0.10, -0.04, -0.99)))
                _aim_bone(rig, "lowerleg01.R", Vector((-0.03, 0.05, -0.99)))
            elif pose == "triumph":
                lift = math.sin(phase) * 0.06
                _aim_bone(rig, "spine03", Vector((0.0, 0.05 + breath, 0.998)))
                _aim_bone(rig, "head", Vector((0.0, -0.08 + breath, 0.995)))
                _aim_bone(rig, "upperarm01.L", Vector((0.48, -0.22, 0.84 + lift)))
                _aim_bone(rig, "lowerarm01.L", Vector((0.20, -0.14, 0.97)))
                _aim_bone(rig, "upperarm01.R", Vector((-0.48, -0.22, 0.84 + lift)))
                _aim_bone(rig, "lowerarm01.R", Vector((-0.20, -0.14, 0.97)))
                _aim_bone(rig, "upperleg01.L", Vector((0.11, -0.05, -0.99)))
                _aim_bone(rig, "lowerleg01.L", Vector((0.03, 0.04, -0.99)))
                _aim_bone(rig, "upperleg01.R", Vector((-0.11, -0.05, -0.99)))
                _aim_bone(rig, "lowerleg01.R", Vector((-0.03, 0.04, -0.99)))
            else:  # calm alive idle
                _aim_bone(rig, "spine03", Vector((0.0, breath, 0.998)))
                _aim_bone(rig, "head", Vector((0.05 * math.sin(phase * 0.5), -0.08, 0.995)))
                _aim_bone(rig, "upperarm01.L", Vector((0.22, -0.12, -0.96)))
                _aim_bone(rig, "lowerarm01.L", Vector((0.12, -0.22, -0.96)))
                _aim_bone(rig, "upperarm01.R", Vector((-0.22, -0.12, -0.96)))
                _aim_bone(rig, "lowerarm01.R", Vector((-0.12, -0.22, -0.96)))
                _aim_bone(rig, "upperleg01.L", Vector((0.08, -0.04, -0.99)))
                _aim_bone(rig, "lowerleg01.L", Vector((0.02, 0.04, -0.99)))
                _aim_bone(rig, "upperleg01.R", Vector((-0.08, -0.04, -0.99)))
                _aim_bone(rig, "lowerleg01.R", Vector((-0.02, 0.04, -0.99)))

            # Ground-snap feet strictly so NEVER floating!
            bpy.context.view_layer.update()
            fl_z = (rig.matrix_world @ rig.pose.bones["foot.L"].tail).z
            fr_z = (rig.matrix_world @ rig.pose.bones["foot.R"].tail).z
            rig.location.z += loc.z - (min(fl_z, fr_z) - 0.038)
            bpy.context.view_layer.update()

            rig.keyframe_insert("location", frame=f)
            rig.keyframe_insert("rotation_euler", frame=f)
            for bn in POSE_BONES:
                rig.pose.bones[bn].keyframe_insert("rotation_quaternion", frame=f)

            # Tools positioning
            for tn, tobj in tools.items():
                active = (tn == tool_name)
                tobj.scale = (1, 1, 1) if active else (0.0001, 0.0001, 0.0001)
                if active:
                    wr_r = rig.matrix_world @ rig.pose.bones["wrist.R"].head
                    if tn == "shovel":
                        wr_l = rig.matrix_world @ rig.pose.bones["wrist.L"].head
                        mid = (wr_r + wr_l) * 0.5 + Vector((0.0, -0.03, 0.0))
                        ft = Vector((mid.x - 0.36, mid.y - 0.10, loc.z + 0.06 + 0.12 * max(0.0, -math.sin(phase))))
                        up = (mid - ft).normalized()
                        tobj.location = mid + up * 0.05
                        tobj.rotation_euler = up.to_track_quat("Z", "Y").to_euler()
                    else:
                        tobj.location = wr_r + Vector((0.0, -0.02, 0.02))
                        tobj.rotation_euler = Euler((math.radians(-20 + math.sin(phase) * 24), math.radians(15), math.radians(-16)), "XYZ")
                tobj.keyframe_insert("location", frame=f)
                tobj.keyframe_insert("rotation_euler", frame=f)
                tobj.keyframe_insert("scale", frame=f)


def _build_procedural_character(ch_spec: Dict[str, Any], col, mats):
    """Fallback articulated 7-head character (1.66m tall) when MPFB isn't installed (e.g., Android Blender)."""
    cid = ch_spec.get("id", "hero")
    root = bpy.data.objects.new(f"Char_{cid}_Proc", None)
    col.objects.link(root)
    m_skin = get_mat(mats, ch_spec.get("skin_mat", "skin"))
    m_shirt = get_mat(mats, ch_spec.get("shirt_mat", "shirt_cream"))
    m_pants = get_mat(mats, ch_spec.get("pants_mat", "trousers_slate"))
    m_boots = get_mat(mats, ch_spec.get("boots_mat", "boots"))
    hat_mat = get_mat(mats, ch_spec.get("headgear_mat", "hat_ochre"))

    add_box(f"{cid}_Torso", (0, 0, 1.12), (0.38, 0.22, 0.50), m_shirt, col, 0.05).parent = root
    add_sphere(f"{cid}_Head", (0, 0, 1.54), 0.115, m_skin, col, 16, 12, (0.92, 1.0, 1.15)).parent = root
    add_sphere(f"{cid}_HatD", (0, 0, 1.63), 0.105, hat_mat, col, 16, 10, (1.1, 1.15, 0.72)).parent = root
    add_cylinder(f"{cid}_HatB", (0, 0, 1.60), 0.16, 0.016, hat_mat, col, 20).parent = root
    for sx in (-0.11, 0.11):
        add_cylinder(f"{cid}_Leg_{sx}", (sx, 0, 0.48), 0.085, 0.72, m_pants, col, 12).parent = root
        add_box(f"{cid}_Boot_{sx}", (sx, -0.02, 0.07), (0.12, 0.22, 0.14), m_boots, col, 0.02).parent = root
    arm_l = bpy.data.objects.new(f"{cid}_ArmL", None)
    arm_l.location = (0.24, 0, 1.32)
    arm_l.parent = root
    col.objects.link(arm_l)
    add_cylinder(f"{cid}_ArmLM", (0, 0, -0.26), 0.055, 0.52, m_skin, col, 10).parent = arm_l
    arm_r = bpy.data.objects.new(f"{cid}_ArmR", None)
    arm_r.location = (-0.24, 0, 1.32)
    arm_r.parent = root
    col.objects.link(arm_r)
    add_cylinder(f"{cid}_ArmRM", (0, 0, -0.26), 0.055, 0.52, m_skin, col, 10).parent = arm_r

    for act in ch_spec.get("actions", []):
        f0, f1 = int(act.get("start", 1)), int(act.get("end", 30))
        l0, l1 = act.get("loc", [0, 1.5, -3.0]), act.get("loc_end", act.get("loc", [0, 1.5, -3.0]))
        pose = act.get("pose", "idle")
        rot_z = math.radians(float(act.get("rot_z", 0.0)))
        for f in (f0, (f0 + f1) // 2, f1):
            u = smoothstep((f - f0) / max(1, f1 - f0))
            root.location = vlerp(l0, l1, u)
            root.rotation_euler = Euler((0, 0, rot_z), "XYZ")
            root.keyframe_insert("location", frame=f)
            root.keyframe_insert("rotation_euler", frame=f)
            if pose == "triumph":
                arm_l.rotation_euler = Euler((0, math.radians(-150), 0), "XYZ")
                arm_r.rotation_euler = Euler((0, math.radians(150), 0), "XYZ")
            elif pose == "shield":
                arm_l.rotation_euler = Euler((math.radians(-110), math.radians(-40), 0), "XYZ")
                arm_r.rotation_euler = Euler((math.radians(-110), math.radians(40), 0), "XYZ")
            else:
                arm_l.rotation_euler = Euler((math.radians(-18), 0, 0), "XYZ")
                arm_r.rotation_euler = Euler((math.radians(-18), 0, 0), "XYZ")
            arm_l.keyframe_insert("rotation_euler", frame=f)
            arm_r.keyframe_insert("rotation_euler", frame=f)
    return {"type": "proc", "rig": root}


# ---------------------------------------------------------------------------
# WORLD, CUTAWAY SECTION, SCENERY & GENERIC OBJECT BUILDER
# ---------------------------------------------------------------------------
def build_world_and_lighting(scene, bp: Dict[str, Any]):
    wspec = bp.get("world", {})
    total_frames = int(bp["meta"]["total_frames"])

    world = bpy.data.worlds.new("CutawaySkyWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = float(wspec.get("sky_strength", 1.05))

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.02
    ramp.color_ramp.elements[0].color = hex_rgba(wspec.get("sky_horizon", "#a4bad2"))
    e_mid = ramp.color_ramp.elements.new(0.24)
    e_mid.color = hex_rgba(wspec.get("sky_mid", "#5e85bc"))
    ramp.color_ramp.elements[1].position = 0.65
    ramp.color_ramp.elements[1].color = hex_rgba(wspec.get("sky_top", "#355485"))
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])

    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.5, 1.5, 8.0)
    nt.links.new(tc.outputs["Generated"], mapping.inputs["Vector"])
    cloud_n = nt.nodes.new("ShaderNodeTexNoise")
    cloud_n.inputs["Scale"].default_value = 3.2
    cloud_n.inputs["Detail"].default_value = 5.0
    nt.links.new(mapping.outputs["Vector"], cloud_n.inputs["Vector"])

    cloud_r = nt.nodes.new("ShaderNodeMapRange")
    cloud_r.clamp = True
    cloud_r.inputs["From Min"].default_value = 0.52
    cloud_r.inputs["From Max"].default_value = 0.78
    cloud_r.inputs["To Min"].default_value = 0.0
    cloud_r.inputs["To Max"].default_value = float(wspec.get("cloud_amount", 0.42))
    nt.links.new(cloud_n.outputs["Fac"], cloud_r.inputs["Value"])

    z_mask = nt.nodes.new("ShaderNodeMapRange")
    z_mask.clamp = True
    z_mask.inputs["From Min"].default_value = 0.05
    z_mask.inputs["From Max"].default_value = 0.25
    nt.links.new(sep.outputs["Z"], z_mask.inputs["Value"])

    cfac = nt.nodes.new("ShaderNodeMath")
    cfac.operation = "MULTIPLY"
    nt.links.new(cloud_r.outputs["Result"], cfac.inputs[0])
    nt.links.new(z_mask.outputs["Result"], cfac.inputs[1])

    mix_sky = nt.nodes.new("ShaderNodeMix")
    mix_sky.data_type = "RGBA"
    mix_sky.inputs["B"].default_value = hex_rgba(wspec.get("cloud_color", "#eef2f6"))
    nt.links.new(cfac.outputs["Value"], mix_sky.inputs["Factor"])
    nt.links.new(ramp.outputs["Color"], mix_sky.inputs["A"])

    storm_mix = nt.nodes.new("ShaderNodeMix")
    storm_mix.data_type = "RGBA"
    storm_mix.inputs["Factor"].default_value = 0.0
    storm_mix.inputs["B"].default_value = hex_rgba(wspec.get("storm_color", "#3e4b59"))
    nt.links.new(mix_sky.outputs["Result"], storm_mix.inputs["A"])
    nt.links.new(storm_mix.outputs["Result"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Gentle cloud drift
    mapping.inputs["Location"].default_value = (0.0, 0.0, 0.0)
    mapping.inputs["Location"].keyframe_insert("default_value", frame=1)
    mapping.inputs["Location"].default_value = (0.45, 0.0, 0.0)
    mapping.inputs["Location"].keyframe_insert("default_value", frame=total_frames)

    # ONE SUN ONLY (§9): screen-left, fixed direction!
    sun_data = bpy.data.lights.new("MainSun", type="SUN")
    base_sun_e = float(wspec.get("sun_energy", 3.8))
    sun_data.energy = base_sun_e
    sun_data.color = hex_rgba(wspec.get("sun_color", "#fff5e6"))[:3]
    sun_data.angle = math.radians(float(wspec.get("sun_angle_deg", 1.5)))
    sun_obj = bpy.data.objects.new("MainSun", sun_data)
    az = math.radians(float(wspec.get("sun_azimuth_deg", 32.0)))
    el = math.radians(float(wspec.get("sun_elevation_deg", 33.0)))
    ray_dir = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), -math.sin(el))).normalized()
    sun_obj.rotation_euler = ray_dir.to_track_quat("-Z", "Y").to_euler()
    sun_obj.location = (-8, -8, 10)
    scene.collection.objects.link(sun_obj)

    # Optional animated weather light transitions (e.g., storm, dusk, deep ocean)
    w_events = bp.get("weather_events", [])
    if w_events:
        base_sky_s = float(wspec.get("sky_strength", 1.05))
        for f in range(1, total_frames + 1, 2):
            storm = 0.0
            flash = 0.0
            for ev in w_events:
                if ev.get("kind") == "storm":
                    fs, fe = int(ev["start"]), int(ev["end"])
                    ramp_f = max(8, int(ev.get("ramp", 18)))
                    if fs <= f <= fe:
                        if f < fs + ramp_f:
                            storm = max(storm, smoothstep((f - fs) / ramp_f))
                        elif f > fe - ramp_f:
                            storm = max(storm, smoothstep((fe - f) / ramp_f))
                        else:
                            storm = 1.0
                elif ev.get("kind") == "lightning":
                    lf = int(ev["frame"])
                    if lf <= f <= lf + 6:
                        flash = max(flash, max(0.0, 1.0 - abs(f - (lf + 1)) / 5.0))
            sun_data.energy = lerp(base_sun_e, base_sun_e * 0.28, storm) + flash * 3.8
            sun_data.keyframe_insert("energy", frame=f)
            bg.inputs["Strength"].default_value = lerp(base_sky_s, base_sky_s * 0.48, storm) + flash * 0.9
            bg.inputs["Strength"].keyframe_insert("default_value", frame=f)
            storm_mix.inputs["Factor"].default_value = max(0.0, storm * 0.65 - flash * 0.4)
            storm_mix.keyframe_insert("default_value", frame=f)


def build_section_and_scenery(bp: Dict[str, Any], mats):
    wspec = bp["world"]
    sec = wspec["section"]
    total_frames = int(bp["meta"]["total_frames"])
    col_env = make_collection("WorldSection")
    col_dyn = make_collection("SectionDynamic")

    x0, x1 = float(sec["x"][0]), float(sec["x"][1])
    z0, z1 = float(sec["z"][0]), float(sec["z"][1])
    depth = float(sec.get("cavity_depth", 3.2))
    back_depth = float(sec.get("back_depth", 9.8))
    sec_mat = get_mat(mats, sec.get("material", "red_clay"))
    surf_mat = get_mat(mats, sec.get("surface_material", "grass")) if sec.get("surface_material") else None
    top_mat = get_mat(mats, sec.get("topsoil_material", "topsoil")) if sec.get("topsoil_material") else None

    # Solid back mass behind all cavities (unless transparent ocean section!)
    if sec.get("has_back_wall", True):
        add_box("SectionBackMass", ((x0 + x1) * 0.5, depth + back_depth * 0.5, (z0 + z1) * 0.5),
                (x1 - x0, back_depth, z1 - z0), sec_mat, col_env)
        if surf_mat:
            add_box("SurfaceBack", ((x0 + x1) * 0.5, depth + back_depth * 0.5, z1 + 0.045),
                    (x1 - x0, back_depth, 0.09), surf_mat, col_env)

    # Pure-math 2D interval subdivision carving around ANY cavities!
    cavities = bp.get("cavities", [])
    slabs = carve_cutaway_section((x0, x1), (z0, z1), cavities)
    for idx, s in enumerate(slabs):
        if s["kind"] == "solid":
            add_box(f"SecSlab_{idx}", (s["cx"], depth * 0.5, s["cz"]), (s["w"], depth, s["h"]), sec_mat, col_env)
        elif s["kind"] == "plug":
            obj = add_box(f"SecPlug_{idx}", (s["cx"], depth * 0.5, s["cz"]), (s["w"], depth, s["h"]), sec_mat, col_dyn)
            apply_anim(obj, {"kind": "hide_toggle", "show_frame": 1, "hide_frame": s["meta"]}, total_frames)
        elif s["kind"] == "cap":
            obj = add_box(f"SecCap_{idx}", (s["cx"], depth * 0.5, s["cz"]), (s["w"], depth, s["h"]), sec_mat, col_dyn)
            apply_anim(obj, {"kind": "drop", "start": s["meta"], "duration": 14, "drop_height": 2.4}, total_frames)

    # Top surface strips (grass/snow/topsoil) cleanly honoring top-breaching cavities!
    if surf_mat or top_mat:
        strips = carve_top_surface_strips((x0, x1), z1, cavities)
        for idx, st in enumerate(strips):
            for tag, zoff, th, m in (("Topsoil", -0.08, 0.17, top_mat), ("Surface", 0.045, 0.09, surf_mat)):
                if not m:
                    continue
                if st["kind"] == "solid":
                    add_box(f"{tag}_{idx}", (st["cx"], depth * 0.5, z1 + zoff), (st["w"], depth + 0.04, th), m, col_env)
                elif st["kind"] == "plug":
                    o = add_box(f"{tag}Plug_{idx}", (st["cx"], depth * 0.5, z1 + zoff), (st["w"], depth + 0.04, th), m, col_dyn)
                    apply_anim(o, {"kind": "hide_toggle", "show_frame": 1, "hide_frame": st["meta"]}, total_frames)
                elif st["kind"] == "cap":
                    o = add_box(f"{tag}Cap_{idx}", (st["cx"], depth * 0.5, z1 + zoff), (st["w"], depth + 0.04, th), m, col_dyn)
                    apply_anim(o, {"kind": "drop", "start": st["meta"], "duration": 14, "drop_height": 2.4}, total_frames)

    # Far horizon ground & pale hills
    if wspec.get("far_ground", True):
        fg_mat = get_mat(mats, wspec.get("far_ground_material", "far_grass"))
        add_box("FarGround", (0.0, 36.0, z1 - 0.25), (96.0, 54.0, 0.5), fg_mat, col_env)
    if wspec.get("far_hills", True):
        fh_mat = get_mat(mats, wspec.get("far_hill_material", "far_hill"))
        h1 = add_cylinder("FarHill1", (-6.0, 48.0, z1 - 1.2), 19.0, 3.8, fh_mat, col_env, 32)
        h1.scale = (1.6, 0.45, 1.0)
        h2 = add_cylinder("FarHill2", (14.0, 56.0, z1 - 1.0), 22.0, 4.4, fh_mat, col_env, 32)
        h2.scale = (1.7, 0.45, 1.0)

    # Procedural Scenery items
    rng = random.Random(int(wspec.get("seed", 42)))
    for idx, sc in enumerate(wspec.get("scenery", [])):
        st = sc.get("type")
        if st == "spruce_forest":
            for ti, (tx, ty, scl) in enumerate(sc.get("positions", [])):
                th = 1.05 * scl
                add_cylinder(f"Trunk_{idx}_{ti}", (tx, ty, z1 + th * 0.5), 0.14 * scl, th, get_mat(mats, "trunk"), col_env, 10)
                tm = get_mat(mats, "spruce" if ti % 2 == 0 else "spruce_var")
                for tier, (zo, rb, hc) in enumerate([(1.32, 0.96, 1.38), (2.22, 0.77, 1.28), (3.02, 0.54, 1.12)]):
                    c = add_spruce_tier(f"Spruce_{idx}_{ti}_{tier}", (tx, ty, z1 + zo * scl), rb * scl, hc * scl, tm, col_env, ti * 13 + tier)
                    c.rotation_euler = Euler((rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03), rng.uniform(0, 3.14)), "XYZ")
        elif st == "bushes":
            for bi, (bx, by, br) in enumerate(sc.get("positions", [])):
                add_sphere(f"Bush_{idx}_{bi}", (bx, by, z1 + br * 0.55), br, get_mat(mats, "bush"), col_env, 10, 7, (1.22, 1.0, 0.76))
        elif st == "pebbles":
            pm = get_mat(mats, sc.get("material", "pebble"))
            for pi, (px, pz) in enumerate(sc.get("positions", [])):
                pr = rng.uniform(0.055, 0.11)
                add_sphere(f"Pebble_{idx}_{pi}", (px, 0.025, pz), pr, pm, col_env, 10, 7, (rng.uniform(1.0, 1.4), 0.48, rng.uniform(0.7, 1.0)))
        elif st == "roots":
            rm = get_mat(mats, "root")
            for ri, rx in enumerate(sc.get("xs", [])):
                add_cylinder(f"Root_{idx}_{ri}", (rx, 0.01, z1 - 0.25), 0.022, 0.34, rm, col_env, 6, (0, rng.uniform(-18, 18), 0), 0.005)
        elif st == "coral_reef":
            for ci, item in enumerate(sc.get("items", [])):
                cx, cy, cz, cr = item["pos"][0], item["pos"][1], item["pos"][2], item.get("radius", 0.35)
                cm = get_mat(mats, item.get("material", "coral_orange" if ci % 2 == 0 else "coral_teal"))
                for b in range(3):
                    add_cylinder(f"Coral_{idx}_{ci}_{b}", (cx + (b - 1) * cr * 0.5, cy, cz + cr * 0.6),
                                 cr * 0.22, cr * 1.4, cm, col_env, 8, (0, (b - 1) * 22, 0), cr * 0.08)
        elif st == "kelp":
            km = get_mat(mats, "kelp")
            for ki, (kx, ky, kz, kh) in enumerate(sc.get("positions", [])):
                add_cylinder(f"Kelp_{idx}_{ki}", (kx, ky, kz + kh * 0.5), 0.06, kh, km, col_env, 6, (0, rng.uniform(-8, 8), 0), 0.02)
        elif st == "ocean_surface":
            oz = float(sc.get("z", 0.0))
            oy0 = float(sc.get("y_start", 3.1))
            add_box("OceanWaterBlock", (0.0, oy0 + 5.5, (z0 + oz) * 0.5), (42.0, 11.0, oz - z0), get_mat(mats, "ocean_water_section"), col_env)
            add_box("OceanWaterLine", (0.0, oy0 + 5.5, oz), (42.0, 11.0, 0.08), get_mat(mats, "white_soft"), col_env)
            add_box("SeafloorSlab", (0.0, 5.5, z0 - 1.2), (42.0, 13.0, 2.4), get_mat(mats, "seafloor_sand"), col_env)


def build_object_node(spec: Dict[str, Any], col, mats, total_frames: int, parent=None):
    oid = spec.get("id", "obj")
    otype = spec["type"]
    pos = spec.get("pos", [0, 0, 0])
    rot = spec.get("rot_deg", [0, 0, 0])
    mat = get_mat(mats, spec.get("material", "concrete"))
    created = None
    curve_data = None

    if otype == "box":
        created = add_box(oid, pos, spec["size"], mat, col, spec.get("bevel", 0.0), rot, spec.get("pivot", "center"))
    elif otype == "cylinder":
        created = add_cylinder(oid, pos, spec["radius"], spec["depth"], mat, col, spec.get("verts", 20), rot, spec.get("radius2"), spec.get("pivot", "center"))
    elif otype == "sphere":
        created = add_sphere(oid, pos, spec["radius"], mat, col, spec.get("segs", 16), spec.get("rings", 10), spec.get("scale", (1, 1, 1)))
    elif otype == "arrow_3d":
        created = add_3d_arrow(oid, pos, rot, spec.get("length", 0.72), spec.get("shaft_w", 0.14), spec.get("head_w", 0.34), spec.get("depth", 0.10), mat, col)
    elif otype == "tube_outline":
        created, curve_data = add_3d_tube_outline(
            oid, spec["x"][0], spec["x"][1], spec["z"][0], spec["z"][1],
            spec.get("y", -0.02), spec.get("radius", 0.055), mat, col
        )
    elif otype == "plank_row":
        count = int(spec["count"])
        x0, dx = float(spec["x_start"]), float(spec["dx"])
        stagger = int(spec.get("stagger", 3))
        base_anim = dict(spec.get("anim") or {})
        f0 = int(base_anim.get("start", 1))
        for i in range(count):
            p = add_box(f"{oid}_{i}", (x0 + i * dx, pos[1], pos[2]), spec["size"], mat, col, spec.get("bevel", 0.008))
            if base_anim:
                a_i = dict(base_anim)
                a_i["start"] = f0 + i * stagger
                apply_anim(p, a_i, total_frames)
        return None
    elif otype == "beam_row":
        stagger = int(spec.get("stagger", 5))
        base_anim = dict(spec.get("anim") or {})
        f0 = int(base_anim.get("start", 1))
        for i, bx in enumerate(spec["xs"]):
            b = add_box(f"{oid}_{i}", (bx, pos[1], pos[2]), spec["size"], mat, col, spec.get("bevel", 0.012))
            if base_anim:
                a_i = dict(base_anim)
                a_i["start"] = f0 + i * stagger
                apply_anim(b, a_i, total_frames)
        return None
    elif otype == "ladder":
        created = bpy.data.objects.new(oid, None)
        created.location = Vector(pos)
        created.rotation_euler = Euler([math.radians(a) for a in rot], "XYZ")
        col.objects.link(created)
        h = float(spec.get("height", 3.2))
        w = float(spec.get("width", 0.62))
        rungs = int(spec.get("rungs", 9))
        for sx in (-w * 0.5, w * 0.5):
            add_box(f"{oid}_Rail_{sx}", (sx, 0, h * 0.5), (0.055, 0.055, h), mat, col).parent = created
        for ri in range(rungs):
            rz = 0.24 + ri * ((h - 0.42) / max(1, rungs - 1))
            add_box(f"{oid}_Rung_{ri}", (0, 0, rz), (w, 0.038, 0.038), mat, col).parent = created
    elif otype == "water_volume":
        wbox = add_box(f"{oid}_Box", pos, spec["size"], mat, col, pivot="bottom")
        wtop = add_box(f"{oid}_Top", pos, (spec["size"][0], spec["size"][1], 0.025), get_mat(mats, "water_top"), col)
        wa = spec.get("water_anim", {})
        rs, rd = int(wa.get("rise_start", 1)), max(4, int(wa.get("rise_duration", 32)))
        ds = wa.get("drain_start")
        dd = max(4, int(wa.get("drain_duration", 16)))
        max_h = float(spec["size"][2])
        for f in range(1, total_frames + 1, 2):
            if f < rs:
                hf = 0.0
            elif f <= rs + rd:
                hf = smoothstep((f - rs) / rd)
            elif ds is not None and f >= int(ds):
                hf = max(0.0, 1.0 - smoothstep((f - int(ds)) / dd))
            else:
                hf = 1.0
            if hf < 0.01:
                wbox.scale = (0.0001, 0.0001, 0.0001)
                wbox.location = (pos[0], pos[1], pos[2] - 0.5)
                wtop.scale = (0.0001, 0.0001, 0.0001)
                wtop.location = (pos[0], pos[1], pos[2] - 0.5)
            else:
                wbox.scale = (1, 1, hf)
                wbox.location = tuple(pos)
                wtop.scale = (1, 1, 1)
                wtop.location = (pos[0], pos[1], pos[2] + max_h * hf)
            wbox.keyframe_insert("scale", frame=f)
            wbox.keyframe_insert("location", frame=f)
            wtop.keyframe_insert("scale", frame=f)
            wtop.keyframe_insert("location", frame=f)
        return wbox
    elif otype == "point_light":
        ld = bpy.data.lights.new(oid, type="POINT")
        ld.color = hex_rgba(spec.get("color", "#ffd3a6"))[:3]
        ld.shadow_soft_size = float(spec.get("soft_size", 0.14))
        energy = float(spec.get("energy", 100.0))
        lo = bpy.data.objects.new(oid, ld)
        lo.location = Vector(pos)
        col.objects.link(lo)
        on_f = int(spec.get("on_frame", 1))
        if on_f > 1:
            ld.energy = 0.0
            ld.keyframe_insert("energy", frame=on_f - 1)
        ld.energy = energy
        ld.keyframe_insert("energy", frame=on_f + 6)
        if spec.get("flicker", False):
            for f in range(on_f + 8, total_frames + 1, 2):
                ld.energy = energy * (1.0 + 0.08 * math.sin(f * 1.25))
                ld.keyframe_insert("energy", frame=f)
        return lo
    elif otype == "composite":
        created = bpy.data.objects.new(oid, None)
        created.location = Vector(pos)
        created.rotation_euler = Euler([math.radians(a) for a in rot], "XYZ")
        col.objects.link(created)
        for ch in spec.get("children", []):
            build_object_node(ch, col, mats, total_frames, parent=created)
    elif otype == "particle_burst":
        rng = random.Random(hash(oid) & 0xFFFF)
        count = int(spec.get("count", 10))
        sz = float(spec.get("size", 0.075))
        cubes = [add_box(f"{oid}_p{i}", pos, (sz, sz, sz), mat, col, 0.015) for i in range(count)]
        for cb in cubes:
            cb.scale = (0.0001, 0.0001, 0.0001)
            cb.keyframe_insert("scale", frame=1)
        for sf in spec.get("frames", []):
            sf = int(sf)
            for cb in cubes:
                vx, vy, vz = rng.uniform(-0.85, 0.85), rng.uniform(-0.5, 0.3), rng.uniform(1.8, 3.2)
                cb.scale = (0.0001, 0.0001, 0.0001)
                cb.keyframe_insert("scale", frame=max(1, sf - 1))
                cb.scale = (1, 1, 1)
                cb.keyframe_insert("scale", frame=sf)
                for dt in range(0, 15, 2):
                    t = dt / 30.0
                    cb.location = (pos[0] + vx * t, pos[1] + vy * t, max(pos[2] - 0.08, pos[2] + vz * t - 4.9 * t * t))
                    cb.rotation_euler = Euler((dt * 0.25, dt * 0.2, 0), "XYZ")
                    cb.keyframe_insert("location", frame=sf + dt)
                    cb.keyframe_insert("rotation_euler", frame=sf + dt)
                cb.scale = (0.0001, 0.0001, 0.0001)
                cb.keyframe_insert("scale", frame=sf + 15)
        return None

    if created is not None:
        if parent is not None:
            created.parent = parent
        if spec.get("anim"):
            apply_anim(created, spec["anim"], total_frames, curve_data=curve_data)
    return created


def setup_camera_timeline(scene, bp: Dict[str, Any]):
    cam_spec = bp["camera"]
    total_frames = int(bp["meta"]["total_frames"])

    cd = bpy.data.cameras.new("MainCamera")
    cd.sensor_fit = "VERTICAL"
    cd.sensor_height = 24.0
    fov_v = float(cam_spec.get("fov_vertical_deg", 50.0))
    cd.lens = 24.0 / (2.0 * math.tan(math.radians(fov_v / 2.0)))
    cd.clip_start = 0.1
    cd.clip_end = 250.0
    cd.dof.use_dof = bool(cam_spec.get("use_dof", False))
    cam_obj = bpy.data.objects.new("MainCamera", cd)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    stations = list(cam_spec["stations"])
    if cam_spec.get("loop_to_frame0", True) and int(stations[-1]["frame"]) < total_frames:
        stations.append({
            "frame": total_frames,
            "loc": stations[0]["loc"],
            "target": stations[0]["target"],
            "ease": "smootherstep",
        })

    for i in range(len(stations) - 1):
        a, b = stations[i], stations[i + 1]
        fs, fe = int(a["frame"]), int(b["frame"])
        ease_kind = b.get("ease", "smootherstep")
        for f in range(fs, fe + 1):
            u = (f - fs) / max(1, (fe - fs))
            if ease_kind == "smootherstep":
                e = smootherstep(u)
            elif ease_kind == "smoothstep":
                e = smoothstep(u)
            else:
                e = u
            loc = vlerp(a["loc"], b["loc"], e)
            tgt = vlerp(a["target"], b["target"], e)
            cam_obj.location = loc
            cam_obj.rotation_euler = (tgt - loc).normalized().to_track_quat("-Z", "Y").to_euler()
            cam_obj.keyframe_insert("location", frame=f)
            cam_obj.keyframe_insert("rotation_euler", frame=f)


def compile_blueprint(bp_path: str, out_dir: str, mode: str = "build", renderer: str = "eevee", mobile: bool = False):
    with open(bp_path, "r", encoding="utf-8") as f:
        bp = json.load(f)

    os.makedirs(out_dir, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    meta = bp["meta"]
    total_frames = int(meta["total_frames"])
    fps = int(meta.get("fps", 30))
    res_x = int(meta.get("width", 1080))
    res_y = int(meta.get("height", 1920))
    if mobile:
        res_x, res_y = min(res_x, 720), min(res_y, 1280)

    if renderer == "cycles":
        scene.render.engine = "CYCLES"
        scene.cycles.samples = 24 if mobile else 48
        scene.cycles.use_denoising = True
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
        try:
            prefs = bpy.context.preferences.addons["cycles"].preferences
            prefs.refresh_devices()
            gpu_types = [d.type for d in prefs.devices if d.type in ("METAL", "CUDA", "OPTIX", "HIP")]
            if gpu_types and not mobile:
                prefs.compute_device_type = gpu_types[0]
                for d in prefs.devices:
                    d.use = (d.type == gpu_types[0])
                scene.cycles.device = "GPU"
            else:
                scene.cycles.device = "CPU"
        except Exception:
            scene.cycles.device = "CPU"
    else:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
        scene.eevee.taa_render_samples = 16 if mobile else 32
        scene.eevee.use_raytracing = not mobile
        if not mobile:
            scene.eevee.ray_tracing_options.resolution_scale = "2"
        scene.eevee.use_shadows = True
        scene.eevee.shadow_ray_count = 2 if mobile else 3
        scene.eevee.shadow_step_count = 6 if mobile else 8
        scene.eevee.motion_blur_steps = 2 if mobile else 4

    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.frame_start = 1
    scene.frame_end = total_frames
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.use_motion_blur = bool(meta.get("motion_blur", True))
    scene.render.motion_blur_shutter = float(meta.get("shutter", 0.50))

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = float(meta.get("exposure", -0.05))

    mats = build_default_palette(bp.get("materials"))
    build_world_and_lighting(scene, bp)
    build_section_and_scenery(bp, mats)

    col_objs = make_collection("Objects")
    for ospec in bp.get("objects", []):
        build_object_node(ospec, col_objs, mats, total_frames)

    col_chars = make_collection("Characters")
    for cspec in bp.get("characters", []):
        ch = _try_build_mpfb_character(cspec, col_chars, mats)
        if ch is not None:
            animate_mpfb_character(ch, cspec)
        else:
            _build_procedural_character(cspec, col_chars, mats)

    setup_camera_timeline(scene, bp)

    blend_path = os.path.join(out_dir, "scene.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"[blender_compiler] Saved {blend_path} ({total_frames}f @ {fps}fps, {res_x}x{res_y})")

    if mode == "stills":
        stills_dir = os.path.join(out_dir, "stills")
        os.makedirs(stills_dir, exist_ok=True)
        check_frames = sorted({1, total_frames // 5, (total_frames * 2) // 5, (total_frames * 3) // 5, (total_frames * 4) // 5})
        for cf in check_frames:
            scene.frame_set(cf)
            scene.render.filepath = os.path.join(stills_dir, f"still_f{cf:04d}.png")
            bpy.ops.render.render(write_still=True)
        print(f"[blender_compiler] Rendered {len(check_frames)} QA stills to {stills_dir}")
    elif mode == "render":
        frames_dir = os.path.join(out_dir, "frames_raw")
        os.makedirs(frames_dir, exist_ok=True)
        scene.render.filepath = os.path.join(frames_dir, "frame_")
        bpy.ops.render.render(animation=True)
        print(f"[blender_compiler] Rendered all {total_frames} frames to {frames_dir}")


if __name__ == "__main__":
    # Invoked as: blender --background --python blender_compiler.py -- <bp.json> <out_dir> <mode> <renderer> <mobile01>
    if "--" in sys.argv:
        args = sys.argv[sys.argv.index("--") + 1:]
    else:
        args = sys.argv[1:]
    bp_file = args[0]
    out_d = args[1]
    run_mode = args[2] if len(args) > 2 else "build"
    rend = args[3] if len(args) > 3 else "eevee"
    mob = (args[4] == "1") if len(args) > 4 else False
    compile_blueprint(bp_file, out_d, run_mode, rend, mob)
