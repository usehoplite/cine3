import bpy


STAGES = ("Film Print", "Halation", "Output Curve", "Film Grain")


def node(tree, kind, name, **settings):
    item = tree.nodes.new(kind)
    item.name = item.label = name
    for key, value in settings.items():
        setattr(item, key, value)
    return item


def bind(tree, socket, value):
    if isinstance(value, bpy.types.NodeSocket):
        tree.links.new(value, socket)
    else:
        socket.default_value = value


def mix(tree, label, operation, first, second, factor=1.0):
    item = node(tree, "CompositorNodeMixRGB", label, blend_type=operation)
    for socket, value in zip(item.inputs, (factor, first, second)):
        bind(tree, socket, value)
    return item.outputs["Image"]


def scalar(tree, label, operation, first, second, clamp=False):
    item = node(tree, "ShaderNodeMath", label, operation=operation, use_clamp=clamp)
    bind(tree, item.inputs[0], first)
    bind(tree, item.inputs[1], second)
    return item.outputs[0]


def gamma(tree, label, image, exponent):
    item = node(tree, "CompositorNodeGamma", label)
    tree.links.new(image, item.inputs["Image"])
    item.inputs["Gamma"].default_value = exponent
    return item.outputs["Image"]


def convert(tree, label, image, source, target):
    item = node(tree, "CompositorNodeConvertColorSpace", label,
                from_color_space=source, to_color_space=target)
    tree.links.new(image, item.inputs["Image"])
    return item.outputs["Image"]


def print_stage(tree, image, controls):
    warm = mix(tree, "85 warmth", "MULTIPLY", image, (1.025, 1, 0.935, 1))
    negative = convert(tree, "Negative log", warm, "Linear Rec.709", "AgX Log")
    density = node(tree, "CompositorNodeHueSat", "Negative density")
    tree.links.new(negative, density.inputs["Image"])
    density.inputs["Saturation"].default_value = 1.08
    curve = node(tree, "CompositorNodeCurveRGB", "Film response")
    tree.links.new(density.outputs["Image"], curve.inputs["Image"])
    tree.links.new(controls["Print Mix"], curve.inputs["Fac"])
    curve.mapping.initialize()
    for channel, points in zip(curve.mapping.curves, (
        ((0.25, 0.250), (0.40, 0.402), (0.55, 0.555)),
        ((0.25, 0.250), (0.40, 0.400), (0.55, 0.550)),
        ((0.25, 0.246), (0.40, 0.397), (0.55, 0.545)),
        ((0.25, 0.244), (0.40, 0.400), (0.55, 0.556)),
    )):
        for x, y in points:
            channel.points.new(x, y)
    curve.mapping.update()
    return convert(tree, "Printed linear", curve.outputs["Image"], "AgX Log", "Linear Rec.709")


def halation_stage(tree, image, controls):
    onset = scalar(tree, "Bright edge", "SUBTRACT", image, 1.5)
    key = scalar(tree, "Highlight key", "DIVIDE", onset, 2.0, clamp=True)
    blur = node(tree, "CompositorNodeBlur", "Highlight spread", filter_type="GAUSS")
    tree.links.new(key, blur.inputs["Image"])
    tree.links.new(controls["Halation Radius"], blur.inputs["Size"])
    spill = scalar(tree, "Outside edge", "SUBTRACT", blur.outputs["Image"], key, clamp=True)
    warmth = mix(tree, "Emulsion tint", "MULTIPLY", spill, (0.20, 0.064, 0.020, 1))
    return mix(tree, "Warm light", "ADD", image, warmth, controls["Halation Mix"])


def output_stage(tree, image, _controls):
    positive = mix(tree, "Floor at black", "LIGHTEN", image, (0, 0, 0, 1))
    base = mix(tree, "Shoulder pivot", "ADD", positive, (0.94, 0.94, 0.94, 1))
    shoulder = mix(tree, "Shoulder roll-off", "DIVIDE", positive, base)
    contrast = gamma(tree, "Print contrast", shoulder, 1.20)
    light = mix(tree, "White headroom", "MULTIPLY", contrast, (0.94, 0.94, 0.94, 1))
    code = gamma(tree, "White key in display code", light, 1 / 2.4)
    onset = scalar(tree, "Upper print values", "SUBTRACT", code, 0.55)
    amount = scalar(tree, "Cream white key", "DIVIDE", onset, 0.30, clamp=True)
    return mix(tree, "Cream whites", "MULTIPLY", light, (1, 0.988 ** 2.4, 0.952 ** 2.4, 1), amount)


def grain_stage(tree, image, controls):
    code = gamma(tree, "Print density", image, 1 / 2.4)
    coords = node(tree, "CompositorNodeImageCoordinates", "Delivery pixels")
    tree.links.new(image, coords.inputs["Image"])
    time = node(tree, "CompositorNodeSceneTime", "Film frame")
    seed = scalar(tree, "Frame seed", "ADD", time.outputs["Frame"], 0.371)
    noise = node(tree, "ShaderNodeTexNoise", "Emulsion", noise_dimensions="4D")
    tree.links.new(coords.outputs["Pixel"], noise.inputs["Vector"])
    tree.links.new(seed, noise.inputs["W"])
    tree.links.new(controls["Grain Frequency"], noise.inputs["Scale"])
    noise.inputs["Detail"].default_value = 0
    texture = mix(tree, "Correlated grain", "MIX", noise.outputs["Fac"], noise.outputs["Color"], 0.22)
    residual = mix(tree, "Zero-centred grain", "SUBTRACT", texture, (0.5, 0.5, 0.5, 1))
    amplitude = mix(tree, "Grain amplitude", "MULTIPLY", residual, (0.11, 0.11, 0.13, 1))
    highlight = scalar(tree, "Highlight protection", "MULTIPLY", code, 0.65)
    weight = scalar(tree, "Shadow weight", "SUBTRACT", 1.0, highlight, clamp=True)
    amount = scalar(tree, "Grain strength", "MULTIPLY", weight, controls["Grain Mix"])
    exposed = mix(tree, "Print grain", "ADD", code, amplitude, amount)
    return gamma(tree, "Print back to linear", exposed, 2.4)


def controls_for(stage, width):
    controls = {
        "Film Print": (("Print Mix", 0.45, 0, 1),),
        "Halation": (("Halation Mix", 1, 0, 1), ("Halation Radius", 18 * width / 1920, 0, 2048)),
        "Output Curve": (),
        "Film Grain": (("Grain Mix", 1, 0, 1), ("Grain Frequency", 1920 / width, 0.01, 16)),
    }
    return [control for part in (STAGES if stage == "Artificial 35" else (stage,))
            for control in controls[part]]


def arrange(tree):
    depths = {}
    rows = {}
    for item in tree.nodes:
        depth = max((depths[link.from_node] + 1 for socket in item.inputs for link in socket.links), default=0)
        row = rows.get(depth, 0)
        item.location = (depth * 245, -row * 340)
        item.width = 190
        depths[item] = depth
        rows[depth] = row + 1


def add_stage(tree, image, stage="Artificial 35", *, width):
    if stage not in (*STAGES, "Artificial 35"):
        raise ValueError(f"Unknown film stage {stage!r}")
    if width <= 0:
        raise ValueError("Delivery width must be positive")
    group = bpy.data.node_groups.new(stage, "CompositorNodeTree")
    group.interface.new_socket(name="Image", in_out="INPUT", socket_type="NodeSocketColor")
    group.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    for label, default, low, high in controls_for(stage, width):
        param = group.interface.new_socket(name=label, in_out="INPUT", socket_type="NodeSocketFloat")
        param.min_value, param.max_value, param.default_value = low, high, default
    inputs = node(group, "NodeGroupInput", "Input").outputs
    result = inputs["Image"]
    if stage == "Artificial 35":
        for part in STAGES:
            child = add_stage(group, result, part, width=width)
            for label, *_ in controls_for(part, width):
                group.links.new(inputs[label], child.inputs[label])
            result = child.outputs["Image"]
    else:
        channels = node(group, "CompositorNodeSeparateColor", "Source alpha", mode="RGB")
        group.links.new(result, channels.inputs[0])
        straight = node(group, "CompositorNodePremulKey", "Straight RGB", mapping="PREMUL_TO_STRAIGHT")
        group.links.new(result, straight.inputs["Image"])
        opaque = node(group, "CompositorNodeSetAlpha", "RGB working plate", mode="REPLACE_ALPHA")
        group.links.new(straight.outputs["Image"], opaque.inputs["Image"])
        opaque.inputs["Alpha"].default_value = 1
        builders = {
            "Film Print": print_stage,
            "Halation": halation_stage,
            "Output Curve": output_stage,
            "Film Grain": grain_stage,
        }
        rgb = builders[stage](group, opaque.outputs["Image"], inputs)
        alpha = node(group, "CompositorNodeSetAlpha", "Restore alpha", mode="REPLACE_ALPHA")
        group.links.new(rgb, alpha.inputs["Image"])
        group.links.new(channels.outputs["Alpha"], alpha.inputs["Alpha"])
        premul = node(group, "CompositorNodePremulKey", "Associated RGB", mapping="STRAIGHT_TO_PREMUL")
        group.links.new(alpha.outputs["Image"], premul.inputs["Image"])
        result = premul.outputs["Image"]
    output = node(group, "NodeGroupOutput", "Output")
    group.links.new(result, output.inputs["Image"])
    arrange(group)
    effect = node(tree, "CompositorNodeGroup", stage, node_tree=group)
    effect.location = (image.node.location.x + 260, image.node.location.y)
    tree.links.new(image, effect.inputs["Image"])
    return effect
