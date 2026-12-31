"""Blender > Scripting > Open > Run Script. Export the active Rust group and its socket defaults."""

from pathlib import Path
import bpy


def export():
    ctx = bpy.context
    if not bpy.data.filepath:
        raise RuntimeError("Save the project first / Сначала сохраните проект")
    obj = ctx.active_object
    mat = getattr(obj, "active_material", None)
    if mat is None or not mat.node_tree:
        raise RuntimeError(
            "Select the object and its material / Выберите объект и материал"
        )
    matches = [
        n
        for n in mat.node_tree.nodes
        if n.type == "GROUP"
        and n.node_tree
        and n.inputs.get("Albedo Map") is not None
        and n.outputs.get("Metal") is not None
    ]
    if not matches:
        raise RuntimeError(
            "No compatible Rust group in active material / В активном материале нет группы Rust с Albedo Map и Metal"
        )
    active = mat.node_tree.nodes.active
    if len(matches) > 1 and active not in matches:
        raise RuntimeError(
            "Select the Rust node in the Shader Editor / Выберите ноду Rust в редакторе шейдеров"
        )
    source = active if active in matches else matches[0]
    dest = Path(bpy.data.filepath).with_name("Rust.blend")
    i = 1
    while dest.exists():
        dest = dest.with_name(f"Rust_{i}.blend")
        i += 1
    # Export an isolated material with the real node group and per-instance settings.
    # Do not include scene objects or the original material's external image nodes.
    tmp = bpy.data.materials.new("RES Rust Template")
    try:
        tmp.use_nodes = True
        tmp["resRustTemplate"] = 1
        tree = tmp.node_tree
        tree.nodes.clear()
        group = tree.nodes.new("ShaderNodeGroup")
        group.node_tree = source.node_tree
        group.label = "Rust"
        for a, b in zip(source.inputs, group.inputs):
            if hasattr(a, "default_value"):
                b.default_value = a.default_value
        out = tree.nodes.new("ShaderNodeOutputMaterial")
        out.location = (340, 0)
        tree.links.new(group.outputs["Metal"], out.inputs["Surface"])
        albedo = source.inputs["Albedo Map"]
        if albedo.is_linked:
            mix = albedo.links[0].from_node
            if (
                mix.type == "MIX"
                and mix.data_type == "RGBA"
                and mix.blend_type == "MULTIPLY"
            ):
                b = next(s for s in mix.inputs if s.name == "B" and s.type == "RGBA")
                tmp["resExampleTint"] = list(b.default_value)
        bpy.data.libraries.write(str(dest), {tmp}, fake_user=True, compress=True)
    finally:
        bpy.data.materials.remove(tmp)
    print("Rust Exporter Studio", dest)
    if not bpy.app.background:
        ctx.window_manager.popup_menu(
            lambda self, context: self.layout.label(text=str(dest)),
            title="Rust Exporter Studio",
            icon="CHECKMARK",
        )
    return dest


if __name__ == "__main__":
    export()
