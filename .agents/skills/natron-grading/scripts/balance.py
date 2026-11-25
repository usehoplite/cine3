import os


plate = app.createReader(os.path.abspath("plate.png"))
plate.setScriptName("Plate")

balance = app.createNode("net.sf.openfx.GradePlugin")
balance.setScriptName("Balance")
balance.getParam("multiply").set(1.12, 1.03, 0.94, 1.0)
balance.getParam("clampBlack").set(False)
if not balance.connectInput(0, plate):
    raise RuntimeError("Could not connect Plate to Balance")

delivery = app.createWriter(os.path.abspath("grade.####.png"))
delivery.setScriptName("Delivery")
delivery.getParam("formatType").setValue(0)
if not delivery.connectInput(0, balance):
    raise RuntimeError("Could not connect Balance to Delivery")

if not app.saveProjectAs(os.path.abspath("balance.ntp")):
    raise RuntimeError("Could not save balance.ntp")
