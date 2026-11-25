import bpy

from camera import CAMERAS


def node(tree, kind, name, x, y):
    item = tree.nodes.new(kind)
    item.name = name
    item.label = name
    item.location = x, y
    return item


def math_value(tree, operation, name, location, *values):
    item = node(tree, "CompositorNodeMath", name, *location)
    item.operation = operation
    for socket, value in zip(item.inputs, values):
        if isinstance(value, (int, float)):
            socket.default_value = value
        else:
            tree.links.new(value, socket)
    return item.outputs[0]


def group(name, socket_type, socket_name):
    tree = bpy.data.node_groups.new(name, "CompositorNodeTree")
    for side in ("INPUT", "OUTPUT"):
        tree.interface.new_socket(name=socket_name, in_out=side, socket_type=socket_type)
    return tree


def transfer_group(t):
    tree = group(t.name + " to linear", "NodeSocketFloat", "Value")
    source = node(tree, "NodeGroupInput", "Camera code", 0, 0).outputs[0]
    toe = math_value(tree, "MULTIPLY_ADD", "Linear toe", (200, 230), source, t.toe_scale, t.toe_offset)
    exponent = math_value(tree, "MULTIPLY_ADD", "Log exponent", (200, 0), source, t.log_scale, t.log_offset)
    power = math_value(tree, "POWER", "Undo log", (385, 0), t.base, exponent)
    high = math_value(tree, "MULTIPLY_ADD", "Scene exposure", (570, 0), power, t.linear_scale, t.linear_offset)
    below = math_value(tree, "LESS_THAN", "Below cut", (200, -240), source, t.cut)
    difference = math_value(tree, "SUBTRACT", "Toe difference", (755, 210), toe, high)
    decoded = math_value(tree, "MULTIPLY_ADD", "Select segment", (940, 0), below, difference, high)
    output = node(tree, "NodeGroupOutput", "Linear channel", 1140, 0)
    tree.links.new(decoded, output.inputs[0])
    return tree


def add_camera_input(tree, rgb, preset):
    camera = CAMERAS[preset]
    camera_tree = group(preset, "NodeSocketColor", "Image")
    channels = ("Red", "Green", "Blue")
    source = node(camera_tree, "NodeGroupInput", "Encoded plate", 0, 0)
    straight = node(camera_tree, "CompositorNodePremulKey", "Unpremultiply", 190, 0)
    straight.mapping = "PREMUL_TO_STRAIGHT"
    split = node(camera_tree, "CompositorNodeSeparateColor", "Camera channels", 385, 0)
    camera_tree.links.new(source.outputs[0], straight.inputs[0])
    camera_tree.links.new(straight.outputs[0], split.inputs[0])
    decode = transfer_group(camera.transfer)
    linear = []
    for index, channel in enumerate(channels):
        curve = node(camera_tree, "CompositorNodeGroup", channel + " transfer", 590, -220 * index)
        curve.node_tree = decode
        camera_tree.links.new(split.outputs[channel], curve.inputs[0])
        linear.append(curve.outputs[0])
    combine = node(camera_tree, "CompositorNodeCombineColor", "Linear AP0", 1400, 0)
    camera_tree.links.new(split.outputs["Alpha"], combine.inputs["Alpha"])
    for index, (channel, coefficients) in enumerate(zip(channels, camera.to_ap0)):
        y = -230 * index
        total = math_value(camera_tree, "MULTIPLY", channel + " from R", (800, y), linear[0], coefficients[0])
        for col in (1, 2):
            total = math_value(camera_tree, "MULTIPLY_ADD", channel + " plus " + channels[col],
                               (800 + 190 * col, y), linear[col], coefficients[col], total)
        camera_tree.links.new(total, combine.inputs[channel])
    convert = node(camera_tree, "CompositorNodeConvertColorSpace", "AP0 to working RGB", 1590, 0)
    convert.from_color_space = "ACES2065-1"
    convert.to_color_space = "Linear Rec.709"
    camera_tree.links.new(combine.outputs[0], convert.inputs[0])
    premul = node(camera_tree, "CompositorNodePremulKey", "Premultiply", 1820, 0)
    premul.mapping = "STRAIGHT_TO_PREMUL"
    camera_tree.links.new(convert.outputs[0], premul.inputs[0])
    output = node(camera_tree, "NodeGroupOutput", "Working RGB", 2010, 0)
    camera_tree.links.new(premul.outputs[0], output.inputs[0])
    transform = tree.nodes.new("CompositorNodeGroup")
    transform.node_tree = camera_tree
    transform.name = "Camera Input"
    transform.label = "Camera Input · " + preset
    transform.location = (235, 0)
    tree.links.new(rgb, transform.inputs["Image"])
    return transform.outputs["Image"]
