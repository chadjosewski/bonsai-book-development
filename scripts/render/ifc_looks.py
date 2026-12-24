"""Map IFC styles to Blender materials for the hall study and C01 renders.

Licence: GPL-3.0-or-later.
"""
import re

import bpy


def make_materials(look):
    """Create one material per appearance named in the recipe."""
    looks = {}
    for name, s in look["materials"].items():
        m = bpy.data.materials.new(f"Look {name}")
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (*s["base_color"], 1)
        bsdf.inputs["Roughness"].default_value = s.get("roughness", 0.8)
        bsdf.inputs["Metallic"].default_value = s.get("metallic", 0)
        bsdf.inputs["Transmission Weight"].default_value = s.get("transmission", 0)
        if s.get("emission"):
            bsdf.inputs["Emission Color"].default_value = (*s["base_color"], 1)
            bsdf.inputs["Emission Strength"].default_value = s["emission"]
        if s.get("underside"):
            # One slab, two finishes: a roof whose deck shows from below. World normals, so any pitch works.
            nodes, links = m.node_tree.nodes, m.node_tree.links
            separate = nodes.new("ShaderNodeSeparateXYZ")
            links.new(nodes.new("ShaderNodeNewGeometry").outputs["Normal"], separate.inputs[0])
            below = nodes.new("ShaderNodeMath")
            below.operation = "LESS_THAN"
            below.inputs[1].default_value = -0.5
            links.new(separate.outputs["Z"], below.inputs[0])
            for socket, top, under in (("Base Color", (*s["base_color"], 1), (*s["underside"]["base_color"], 1)),
                                       ("Metallic", s.get("metallic", 0), s["underside"].get("metallic", 0)),
                                       ("Roughness", s.get("roughness", 0.8), s["underside"].get("roughness", 0.8))):
                mix = nodes.new("ShaderNodeMix")
                mix.data_type = "RGBA" if socket == "Base Color" else "FLOAT"
                a, b, out = (6, 7, 2) if socket == "Base Color" else (2, 3, 0)
                links.new(below.outputs[0], mix.inputs[0])
                mix.inputs[a].default_value, mix.inputs[b].default_value = top, under
                links.new(mix.outputs[out], bsdf.inputs[socket])
        if s.get("brick"):
            # The wall's local X runs along its length and local Z is up.
            # Project the same coursing on both faces, independent of wall orientation.
            nodes, links = m.node_tree.nodes, m.node_tree.links
            coord = nodes.new("ShaderNodeTexCoord")
            separate = nodes.new("ShaderNodeSeparateXYZ")
            combine = nodes.new("ShaderNodeCombineXYZ")
            links.new(coord.outputs["Object"], separate.inputs[0])
            links.new(separate.outputs["X"], combine.inputs["X"])
            links.new(separate.outputs["Z"], combine.inputs["Y"])
            brick = nodes.new("ShaderNodeTexBrick")
            links.new(combine.outputs[0], brick.inputs["Vector"])
            for key, value in s["brick"].items():
                brick.inputs[key].default_value = value
            bump = nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = .35
            bump.inputs["Distance"].default_value = .003
            bump.invert = True
            links.new(brick.outputs["Fac"], bump.inputs["Height"])
            links.new(bump.outputs[0], bsdf.inputs["Normal"])
            links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
        looks[name] = m
    return looks


def apply_slots(obj, look, looks):
    # A part made of several materials whose items are styled by material name, such as a glazed door
    # (Chapter 18), keeps one slot per style: give each slot its own look, frame and glass.
    names = [re.sub(r"\.\d{3}$", "", s.material.name) for s in obj.material_slots if s.material]
    slots = [look.get("styles", {}).get(n, n) for n in names]
    if len(slots) > 1 and len(slots) == len(obj.material_slots) and all(n in looks for n in slots):
        obj.data = obj.data.copy()
        for slot, name in zip(obj.material_slots, slots):
            slot.link = "DATA"
            slot.material = looks[name]
        if any(look["materials"][n].get("transmission") for n in slots):
            obj.visible_shadow = False
        return True
    if len(names) == 1 and names[0] in look.get("styles", {}):
        # One style on the whole part, such as a railing's coating: it says more than the material.
        obj.data = obj.data.copy()
        obj.material_slots[0].link = "DATA"
        obj.material_slots[0].material = looks[slots[0]]
        if look["materials"][slots[0]].get("transmission"):
            obj.visible_shadow = False
        return True
    return False
