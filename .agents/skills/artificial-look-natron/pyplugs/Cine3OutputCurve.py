from Cine3Artificial35 import add_output_curve, build_group


def getPluginID():
    return "org.cine3.OutputCurve"


def getLabel():
    return "35 mm Output Curve"


def getGrouping():
    return "Color/Cine3"


def getPluginDescription():
    return "Film shoulder, gamma 2.4 and cream print whites. Scene-linear Rec.709 in, display Rec.709 out."


def createInstance(app, group):
    build_group(app, group, (add_output_curve,))
