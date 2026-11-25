import argparse
import sys
from pathlib import Path

import bpy


def locate(tree, path):
    parents = []
    parts = path.split("/")
    for name in parts[:-1]:
        parent = tree.nodes[name]
        if parent.type != "GROUP":
            raise ValueError(f"{name} is not a compositor group in {path}")
        if parent.node_tree.users > 1:
            parent.node_tree = parent.node_tree.copy()
        parents.append(parent)
        tree = parent.node_tree
    return parents, tree.nodes[parts[-1]]


def tap_socket(node, name):
    if node.type == "COMPOSITE" and name is None:
        return node.inputs["Image"].links[0].from_socket
    outputs = [s for s in node.outputs if s.enabled]
    if name:
        return node.outputs[name]
    color = next((s for s in outputs if s.type == "RGBA"), None)
    if color is not None:
        return color
    if len(outputs) == 1:
        return outputs[0]
    raise ValueError(f"Select an output socket of {node.name} with --socket")


def expose(parents, socket):
    for parent in reversed(parents):
        tree = parent.node_tree
        output = next(n for n in tree.nodes if n.type == "GROUP_OUTPUT" and n.is_active_output)
        interface = tree.interface.new_socket(name="Cine3 Probe", in_out="OUTPUT", socket_type="NodeSocketColor")
        target = next(s for s in output.inputs if s.identifier == interface.identifier)
        tree.links.new(socket, target)
        socket = next(s for s in parent.outputs if s.identifier == interface.identifier)
    return socket


def remove_file_outputs(tree, visited):
    if tree in visited:
        return
    visited.add(tree)
    for node in list(tree.nodes):
        if node.type == "OUTPUT_FILE":
            tree.nodes.remove(node)
        elif node.type == "GROUP" and node.node_tree is not None:
            remove_file_outputs(node.node_tree, visited)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("node")
    parser.add_argument("tap")
    parser.add_argument("frame", type=int)
    parser.add_argument("output", type=Path)
    parser.add_argument("--socket")
    parser.add_argument("--single", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    scene = bpy.context.scene
    if not scene.use_nodes or not scene.node_tree:
        raise ValueError("The active scene needs a compositor node tree")
    if not scene.frame_start <= args.frame <= scene.frame_end:
        raise ValueError("The probe frame is outside the checkpoint range")
    scene.render.use_stamp = False
    scene.render.use_sequencer = False
    scene.render.use_compositing = True
    scene.frame_set(args.frame)
    tree = scene.node_tree
    remove_file_outputs(tree, set())
    if not args.single:
        _, node = locate(tree, args.node)
        if not node.outputs:
            raise ValueError(f"{node.name} has no output to bypass")
    parents, tap = locate(tree, args.tap)
    socket = expose(parents, tap_socket(tap, args.socket))
    for previous in [n for n in tree.nodes if n.type == "COMPOSITE"]:
        tree.nodes.remove(previous)
    composite = tree.nodes.new("CompositorNodeComposite")
    tree.links.new(socket, composite.inputs["Image"])
    scene.render.image_settings.file_format = "OPEN_EXR"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "32"
    scene.render.image_settings.exr_codec = "ZIP"
    scene.render.image_settings.color_management = "FOLLOW_SCENE"
    scene.render.use_file_extension = True
    for state in ("tap",) if args.single else ("on", "off"):
        if not args.single:
            node.mute = state == "off"
            if node.mute and not node.internal_links:
                raise ValueError(f"{node.name} has no native bypass input; compare its incoming branch instead")
        filename = args.output / (state + ".exr")
        scene.render.filepath = str(filename)
        bpy.ops.render.render(write_still=True)
        if not filename.is_file():
            raise RuntimeError(f"Blender did not write {filename}")


if __name__ == "__main__":
    main()
