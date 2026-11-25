import os

import NatronEngine


def connect(node, source):
    if node is None or not node.connectInput(0, source):
        raise RuntimeError("Could not connect " + source.getScriptName())
    return node


def same_spaces(node):
    source = node.getParam("ocioInputSpaceIndex")
    target = node.getParam("ocioOutputSpaceIndex")
    name = source.getOption(source.get())
    target.set(name)
    if target.getOption(target.get()) != name:
        raise ValueError("Could not select matching OCIO spaces")


def probe(name, source):
    writer = connect(app.createWriter(os.path.abspath(name + ".####.png")), source)
    writer.setScriptName("Probe" + name.partition("-")[2].capitalize())
    writer.getParam("formatType").setValue(0)
    same_spaces(writer)


def plug(name, source):
    identifier = "org.cine3." + name
    if identifier not in NatronEngine.natron.getPluginIDs("org.cine3."):
        raise RuntimeError("Undiscovered PyPlug " + identifier)
    return connect(app.createNode(identifier), source)


plate = app.createReader(os.path.abspath("look-plate.png"))
same_spaces(plate)
light = connect(app.createNode("net.sf.openfx.GradePlugin"), plate)
light.getParam("multiply").set(8.0, 8.0, 8.0, 1.0)
probe("look-source", plate)
probe("look-scene", light)
probe("look-print", plug("Print", light))
probe("look-halation", plug("Halation", light))
bypass = plug("Halation", light)
bypass.getParam("halationMix").set(0.0)
probe("look-bypass", bypass)
probe("look-curve", plug("OutputCurve", light))
probe("look-grain", plug("Grain", plate))
look = plug("Artificial35", light)
look.setScriptName("ArtificialStock")
look.getParam("grainMix").set(0.0)
probe("look-complete", look)
if not app.saveProjectAs(os.path.abspath("look-preset.ntp")):
    raise RuntimeError("Could not save look-preset.ntp")
