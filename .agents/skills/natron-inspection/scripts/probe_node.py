import os

node = app.getNode(os.environ["CINE3_PROBE_NODE"])
tap_path = os.environ["CINE3_PROBE_TAP"]
tap = app.getNode(tap_path)
if node is None or tap is None:
    raise ValueError("Check the qualified node and tap paths in the saved project")
frame = int(os.environ["CINE3_PROBE_FRAME"])
disable = node.getParam("disableNode")
if disable is None or disable.get():
    raise ValueError("Select an enabled image-processing node")

parent_path = tap_path.rpartition(".")[0]
owner = app.getNode(parent_path) if parent_path else app
for bypass, name in ((False, "on"), (True, "off")):
    if bypass:
        disable.set(True)
        if not disable.get():
            raise RuntimeError("Could not bypass the selected node")
    filename = os.path.join(os.environ["CINE3_PROBE_DIR"], name + ".exr")
    writer = app.createWriter(filename, owner)
    if not writer.connectInput(0, tap):
        raise RuntimeError("Could not connect the probe writer to " + tap_path)
    writer.getParam("formatType").setValue(0)
    depth = writer.getParam("bitDepth")
    depth.set("32f")
    source = writer.getParam("ocioInputSpaceIndex")
    target = writer.getParam("ocioOutputSpaceIndex")
    space = source.getOption(source.get())
    target.set(space)
    if target.getOption(target.get()) != space or depth.getOption(depth.get()) != "32f":
        raise ValueError("Could not configure a float EXR with matching input and file spaces")
    app.render(writer, frame, frame)
    writer.destroy()
