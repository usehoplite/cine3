from Cine3Artificial35 import add_halation, build_group


def getPluginID():
    return "org.cine3.Halation"


def getLabel():
    return "35 mm Halation"


def getGrouping():
    return "Color/Cine3"


def getPluginDescription():
    return "Red-orange spread around bright edges. Scene-linear Rec.709 input and output."


def createInstance(app, group):
    build_group(app, group, (add_halation,))
