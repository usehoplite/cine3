import math

import NatronEngine


def getPluginID():
    return "org.cine3.Artificial35"


def getLabel():
    return "Artificial 35"


def getGrouping():
    return "Color/Cine3"


def getPluginDescription():
    return "35 mm print, warm halation, output tone curve and animated grain. Takes scene-linear Rec.709 at delivery resolution and returns gamma 2.4 Rec.709."


def connect(node, source, slot=0):
    if not node.connectInput(slot, source):
        raise RuntimeError("Could not connect {} to {} input {}".format(
            source.getScriptName(), node.getScriptName(), slot))


def select(node, name, value):
    choice = node.getParam(name)
    choice.set(value)
    if choice.getOption(choice.get()) != value:
        raise ValueError("Unsupported {} on {}: {}".format(name, node.getScriptName(), value))


def curve(parameter, dimension, points):
    interpolation = NatronEngine.Natron.KeyframeTypeEnum.eKeyframeTypeCatmullRom
    parameter.deleteAllControlPoints(dimension)
    for x, y in points:
        parameter.addControlPoint(dimension, x, y, interpolation)


class Graph:
    def __init__(self, app, group):
        self.app = app
        self.group = group
        self.row = 1
        self.controls = group.createPageParam("lookControls", "Look")

    def control(self, name, label, node, parameter, dimensions=1):
        if dimensions == 2:
            knob = self.group.createDouble2DParam(name, label)
        else:
            knob = self.group.createDoubleParam(name, label)
        native = node.getParam(parameter)
        for dimension in range(dimensions):
            knob.setMinimum(native.getMinimum(dimension), dimension)
            knob.setMaximum(native.getMaximum(dimension), dimension)
            knob.setDisplayMinimum(native.getDisplayMinimum(dimension), dimension)
            knob.setDisplayMaximum(native.getDisplayMaximum(dimension), dimension)
            knob.setDefaultValue(native.getValue(dimension), dimension)
            knob.restoreDefaultValue(dimension)
        self.controls.addParam(knob)
        if not knob.setAsAlias(native):
            raise RuntimeError("Could not expose " + name)

    def add(self, plugin, name, source, column=0):
        node = self.app.createNode(plugin, -1, self.group)
        if node is None:
            raise RuntimeError("Missing " + plugin)
        node.setScriptName(name)
        node.setPosition(230 * column, 85 * self.row)
        self.row += 1
        connect(node, source)
        return node

    def expression(self, name, source, expression):
        node = self.add("net.sf.cimg.CImgExpression", name, source)
        node.getParam("expression").set("c==3?i:(" + expression + ")")
        return node


def add_print(graph, source):
    warmth = graph.add("net.sf.openfx.GradePlugin", "Warmth85", source)
    warmth.getParam("multiply").set(1.025, 1.0, 0.935, 1.0)
    warmth.getParam("clampBlack").set(False)

    black = 10 ** ((95.0 - 685.0) / 300.0)
    encode = "(685+300*log10(max(1e-8,i*(1-{0})+{0})))/1023".format(black)
    decode = "(10^((1023*i-685)/300)-{0})/(1-{0})".format(black)
    film_log = graph.expression("ToCineon", warmth, encode)

    negative = graph.add("net.sf.openfx.ColorMatrixPlugin", "NegativeEmulation", film_log)
    for channel, row in (
        ("outputRed", (1.07, -0.05, -0.02)),
        ("outputGreen", (-0.03, 1.07, -0.04)),
        ("outputBlue", (-0.01, -0.06, 1.07)),
    ):
        negative.getParam(channel).set(row[0], row[1], row[2], 0.0)
    negative.getParam("clampBlack").set(False)
    negative.getParam("mix").set(0.65)

    contrast = graph.add("net.sf.openfx.ColorLookupPlugin", "NegativeContrast", negative)
    contrast.getParam("range").set(-0.125, 1.2)
    curve(contrast.getParam("lookupTable"), 0, (
        (-0.125, -0.125), (0.093, 0.093), (0.28, 0.272), (0.457, 0.457),
        (0.62, 0.628), (0.75, 0.75), (1.0, 1.0), (1.2, 1.2)))

    density = graph.add("net.sf.openfx.ColorCorrectPlugin", "ColorDensity", contrast)
    density.getParam("range").set(-0.125, 1.2)
    ranges = density.getParam("toneRanges")
    curve(ranges, 0, ((-0.125, 1.0), (0.25, 1.0), (0.40, 0.0), (1.2, 0.0)))
    curve(ranges, 1, ((-0.125, 0.0), (0.60, 0.0), (0.78, 1.0), (1.2, 1.0)))
    for name, gain in (("ShadowsSaturation", 1.02), ("MidtonesSaturation", 1.14), ("HighlightsSaturation", 0.90)):
        density.getParam(name).set(gain, gain, gain, 1.0)
    density.getParam("clampBlack").set(False)

    hue = graph.add("net.sf.openfx.HueCorrect", "HueDensity", density)
    curve(hue.getParam("hue"), 1, ((0, 0.97), (1, 0.96), (2, 1.06), (3, 1.28), (4, 1.06), (5, 1.0)))

    print_curve = graph.add("net.sf.openfx.ColorLookupPlugin", "PrintEmulation", hue)
    print_curve.getParam("range").set(-0.125, 1.2)
    lookup = print_curve.getParam("lookupTable")
    for dim, points in enumerate((
        ((0.25, 0.238), (0.457, 0.457), (0.65, 0.668), (0.85, 0.855)),
        ((0.25, 0.255), (0.457, 0.458), (0.7, 0.703)),
        ((0.457, 0.457),),
        ((0.25, 0.243), (0.457, 0.449), (0.7, 0.686)),
    )):
        curve(lookup, dim, ((-0.125, -0.125), (0.093, 0.093)) + points + ((1.2, 1.2),))
    print_curve.getParam("mix").set(0.45)
    graph.control("printMix", "Print curve mix", print_curve, "mix")
    return graph.expression("FromCineon", print_curve, decode)


def add_halation(graph, source):
    luma = graph.add("net.sf.openfx.SaturationPlugin", "HalationLuma", source, 1)
    luma.getParam("saturation").set(0.0)
    key = graph.add("net.sf.openfx.GradePlugin", "HalationKey", luma, 1)
    key.getParam("blackPoint").set(1.5, 1.5, 1.5, 0.0)
    key.getParam("whitePoint").set(3.5, 3.5, 3.5, 1.0)
    key.getParam("clampBlack").set(True)

    blur = graph.add("net.sf.cimg.CImgBlur", "HalationBlur", key, 1)
    blur.getParam("size").set(36.0, 36.0)
    blur.getParam("expandRoD").set(False)
    select(blur, "boundary", "nearest")
    graph.control("halationSize", "Halation blur size", blur, "size", 2)

    spread = graph.add("net.sf.openfx.MergePlugin", "HalationSpread", blur, 1)
    connect(spread, key, 1)
    select(spread, "operation", "from")
    spread.getParam("OutputChannelsA").set(False)

    tint = graph.add("net.sf.openfx.GradePlugin", "HalationTint", spread, 1)
    tint.getParam("multiply").set(0.20, 0.064, 0.020, 1.0)
    tint.getParam("clampBlack").set(True)
    merge = graph.add("net.sf.openfx.MergePlugin", "Halation", source)
    connect(merge, tint, 1)
    select(merge, "operation", "plus")
    merge.getParam("OutputChannelsA").set(False)
    graph.control("halationMix", "Halation mix", merge, "mix")
    return merge


def add_output_curve(graph, source):
    peak = 0.975 ** 2.4
    toe = 0.01
    grey = 0.105
    scale = (peak + math.sqrt(peak * peak + 4 * peak * toe)) / 2
    middle = (grey + math.sqrt(grey * grey + 4 * grey * toe)) / 2
    pivot = 0.18 * ((scale / middle) ** (1 / 1.20) - 1)
    tone = "v=max(0,i);f={0}*(v/(v+{1}))^1.20;(f*f/(f+{2}))^(1/2.4)".format(scale, pivot, toe)
    output = graph.expression("OutputToneCurve", source, tone)

    whites = graph.add("net.sf.openfx.ColorCorrectPlugin", "PrintWhites", output)
    curve(whites.getParam("toneRanges"), 0, ((0, 1), (0.05, 0)))
    curve(whites.getParam("toneRanges"), 1, ((0, 0), (0.55, 0), (0.85, 1), (1, 1)))
    whites.getParam("HighlightsGain").set(1.0, 0.988, 0.952, 1.0)
    whites.getParam("clampBlack").set(False)
    return whites


def add_grain(graph, source):
    luma = graph.add("net.sf.openfx.SaturationPlugin", "GrainLuma", source, 1)
    luma.getParam("saturation").set(0.0)
    mask = graph.add("net.sf.openfx.GradePlugin", "ShadowGrainMask", luma, 1)
    mask.getParam("multiply").set(-0.5, -0.5, -0.5, 1.0)
    mask.getParam("offset").set(1.0, 1.0, 1.0, 0.0)

    grain = graph.add("net.sf.openfx.SeGrain", "Grain", source)
    select(grain, "grainPresets", "Kodak 5213")
    grain.getParam("grainSizeAll").set(2.0)
    for channel, value in (("Red", 0.02), ("Green", 0.02), ("Blue", 0.03)):
        grain.getParam("grainIntensity" + channel).set(value)
    for dimension, value in enumerate((0.072, 0.070, 0.085)):
        grain.getParam("grainBlack").setValue(value, dimension)
    grain.getParam("colorCorr").set(0.6)
    grain.getParam("staticSeed").set(False)
    connect(grain, mask, 1)
    grain.getParam("enableMask_Mask").set(True)
    channels = grain.getParam("maskChannel_Mask").getOptions()
    red = next(option for option in channels if option.lower().endswith(".r"))
    select(grain, "maskChannel_Mask", red)
    graph.control("grainMix", "Grain mix", grain, "mix")
    graph.control("grainSize", "Grain size", grain, "grainSizeAll")
    return grain


def build_group(app, group, stages):
    graph = Graph(app, group)
    source = group.getNode("Input1")
    if source is None:
        source = app.createNode("fr.inria.built-in.Input", -1, group)
    source.setPosition(0, 0)
    source = graph.add("net.sf.openfx.Unpremult", "StraightRGB", source)
    for stage in stages:
        source = stage(graph, source)
    source = graph.add("net.sf.openfx.Premult", "AssociatedRGB", source)
    output = group.getNode("Output1")
    if output is None:
        output = app.createNode("fr.inria.built-in.Output", -1, group)
    if output.getInput(0) is not None:
        output.disconnectInput(0)
    connect(output, source)
    output.setPosition(0, 85 * graph.row)
    group.refreshUserParamsGUI()


def createInstance(app, group):
    build_group(app, group, (add_print, add_halation, add_output_curve, add_grain))
