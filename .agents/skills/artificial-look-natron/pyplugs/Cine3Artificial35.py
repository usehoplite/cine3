import os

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

    def merge_rgb(self, name, operation, background, foreground, column=0):
        node = self.add("net.sf.openfx.MergePlugin", name, background, column)
        connect(node, foreground, 1)
        select(node, "operation", operation)
        node.getParam("OutputChannelsA").set(False)
        return node

    def lut(self, name, source, filename, direction="forward"):
        node = self.add("fr.inria.openfx.OCIOFileTransform", name, source)
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "luts", filename)
        node.getParam("file").set(path)
        select(node, "direction", direction)
        return node


def add_print(graph, source):
    warmth = graph.add("net.sf.openfx.GradePlugin", "Warmth85", source)
    warmth.getParam("multiply").set(1.025, 1.0, 0.935, 1.0)
    warmth.getParam("clampBlack").set(False)

    film_log = graph.lut("ToCineon", warmth, "cineon-to-linear.spi1d", "inverse")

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
    return graph.lut("FromCineon", print_curve, "cineon-to-linear.spi1d")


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

    spread = graph.merge_rgb("HalationSpread", "from", blur, key, 1)

    tint = graph.add("net.sf.openfx.GradePlugin", "HalationTint", spread, 1)
    tint.getParam("multiply").set(0.20, 0.064, 0.020, 1.0)
    tint.getParam("clampBlack").set(True)
    merge = graph.merge_rgb("Halation", "plus", source, tint)
    graph.control("halationMix", "Halation mix", merge, "mix")
    return merge


def add_output_curve(graph, source):
    film_log = graph.lut("OutputCineon", source, "cineon-to-linear.spi1d", "inverse")
    output = graph.lut("OutputToneCurve", film_log, "cineon-to-display.spi1d")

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
    grain.getParam("grainSizeAll").set(2.0)
    for channel, size, irregularity, intensity in (
        ("Red", 0.6, 0.7, 0.02), ("Green", 0.8, 1.0, 0.02), ("Blue", 1.0, 0.3, 0.03),
    ):
        grain.getParam("grainSize" + channel).set(size)
        grain.getParam("grainIrregularity" + channel).set(irregularity)
        grain.getParam("grainIntensity" + channel).set(intensity)
    for dimension, value in enumerate((0.072, 0.070, 0.085)):
        grain.getParam("grainBlack").setValue(value, dimension)
    grain.getParam("colorCorr").set(0.6)
    grain.getParam("staticSeed").set(False)
    residual = graph.merge_rgb("GrainResidual", "from", grain, source, 1)
    weighted = graph.merge_rgb("WeightedGrain", "multiply", residual, mask, 1)
    result = graph.merge_rgb("ShadowWeightedGrain", "plus", source, weighted)
    graph.control("grainMix", "Grain mix", result, "mix")
    graph.control("grainSize", "Grain size", grain, "grainSizeAll")
    return result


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
