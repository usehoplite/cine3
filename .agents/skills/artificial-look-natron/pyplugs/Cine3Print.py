from Cine3Artificial35 import add_print, build_group


def getPluginID():
    return "org.cine3.Print"


def getLabel():
    return "35 mm Print"


def getGrouping():
    return "Color/Cine3"


def getPluginDescription():
    return "Warm negative and print curves in Cineon. Scene-linear Rec.709 input and output."


def createInstance(app, group):
    build_group(app, group, (add_print,))
