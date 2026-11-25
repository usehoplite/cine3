import os


def select_space(node, parameter, name):
    choice = node.getParam(parameter)
    selected, = (option for option in choice.getOptions() if option.rsplit("/", 1)[-1] == name)
    choice.set(selected)
    if choice.getOption(choice.get()) != selected:
        raise ValueError("Could not select " + selected)


plate = app.createReader(os.path.abspath("camera-samples.mkv"))
select_space(plate, "ocioInputSpaceIndex", "Input - Sony - S-Log3 - S-Gamut3.Cine")
select_space(plate, "ocioOutputSpaceIndex", "ACES - ACEScg")
output = app.createWriter(os.path.abspath("camera-linear.####.exr"))
select_space(output, "ocioInputSpaceIndex", "ACES - ACEScg")
select_space(output, "ocioOutputSpaceIndex", "ACES - ACEScg")
output.getParam("formatType").setValue(0)
if not output.connectInput(0, plate):
    raise RuntimeError("Could not connect the camera plate to its EXR writer")

if os.name == "nt":
    import ctypes

    app.render(output, 1, 1)
    if os.path.getsize("camera-linear.0001.exr") == 0:
        raise RuntimeError("Natron produced an empty camera sample")
    terminate = ctypes.windll.kernel32.TerminateProcess
    terminate.argtypes = (ctypes.c_void_p, ctypes.c_uint)
    if not terminate(ctypes.c_void_p(-1), 0):
        raise ctypes.WinError()
