import os
import sys
import traceback


def configure_writer():
    node = app.getNode(os.environ["CINE3_PROBE_NODE"])
    tap_path = os.environ["CINE3_PROBE_TAP"]
    tap = app.getNode(tap_path)
    if node is None or tap is None:
        raise ValueError("Check the qualified node and tap paths in the saved project")
    disable = node.getParam("disableNode")
    if disable is None or disable.get():
        raise ValueError("Select an enabled image-processing node")

    parent_path = tap_path.rpartition(".")[0]
    owner = app.getNode(parent_path) if parent_path else app
    if os.environ["CINE3_PROBE_STATE"] == "off":
        disable.set(True)
        if not disable.get():
            raise RuntimeError("Could not bypass the selected node")

    writer = app.createWriter(os.environ["CINE3_PROBE_FILE"], owner)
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
    writer.setScriptName(os.environ["CINE3_PROBE_WRITER"])
    return writer


if os.name == "nt":
    import ctypes

    terminate = ctypes.windll.kernel32.TerminateProcess
    terminate.argtypes = (ctypes.c_void_p, ctypes.c_uint)
    exit_code = 0
    try:
        writer = configure_writer()
        frame = int(os.environ["CINE3_PROBE_FRAME"])
        app.render(writer, frame, frame)
        if not os.path.getsize(os.environ["CINE3_PROBE_FILE"]):
            raise RuntimeError("Natron did not finish writing the EXR")
    except Exception:
        traceback.print_exc()
        sys.stderr.flush()
        exit_code = 1
    if not terminate(ctypes.c_void_p(-1), exit_code):
        raise ctypes.WinError()
else:
    configure_writer()
