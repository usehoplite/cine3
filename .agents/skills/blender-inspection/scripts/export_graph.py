import json
import sys
from pathlib import Path

import bpy


def describe(tree, prefix):
    for node in tree.nodes:
        name = prefix + node.name
        label = f"{name}\n{node.bl_idname}"
        yield f"{json.dumps(name, ensure_ascii=False)} [label={json.dumps(label, ensure_ascii=False)}]"
        if node.type == "GROUP" and node.node_tree is not None:
            yield from describe(node.node_tree, name + "/")
    for link in tree.links:
        origin = json.dumps(prefix + link.from_node.name, ensure_ascii=False)
        target = json.dumps(prefix + link.to_node.name, ensure_ascii=False)
        label = json.dumps(f"{link.from_socket.name} → {link.to_socket.name}", ensure_ascii=False)
        yield f"{origin} -> {target} [label={label}]"


if __name__ == "__main__":
    destination, = sys.argv[sys.argv.index("--") + 1:]
    tree = bpy.context.scene.node_tree
    if tree is None:
        raise ValueError("The active scene has no compositor")
    lines = ["digraph Compositor {", "rankdir=LR", "node [shape=box]", *describe(tree, ""), "}"]
    Path(destination).write_text("\n".join(lines) + "\n", encoding="utf-8")
