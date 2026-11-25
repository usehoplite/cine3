import json


stats = app.createNode("net.sf.openfx.ImageStatistics")
assert stats.connectInput(0, app.getNode("Balance"))
assert app.timelineGetTime() == 1
stats.getParam("restrictToRectangle").set(False)
stats.getParam("analyzeFrame").trigger()
values = {}
for name in ("statMin", "statMean", "statMax"):
    values[name] = [stats.getParam(name).getValue(channel) for channel in range(4)]
with open("image-statistics.json", "w") as output:
    json.dump(values, output)
