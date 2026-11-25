from Cine3Artificial35 import add_grain, build_group


def getPluginID():
    return "org.cine3.Grain"


def getLabel():
    return "35 mm Grain"


def getGrouping():
    return "Color/Cine3"


def getPluginDescription():
    return "Animated 5213-style grain weighted toward shadows. Display Rec.709 input and output at delivery resolution."


def createInstance(app, group):
    build_group(app, group, (add_grain,))
