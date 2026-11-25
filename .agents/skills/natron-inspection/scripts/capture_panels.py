import json
import os
import time
import traceback
from pathlib import Path

import NatronGui
from qtpy import QtCore, QtGui, QtWidgets


def widget_class(widget):
    name = widget.metaObject().className()
    if isinstance(name, bytes):
        name = name.decode()
    return name.rsplit("::", 1)[-1]


def invoke(widget, method):
    if not QtCore.QMetaObject.invokeMethod(widget, method, QtCore.Qt.DirectConnection):
        raise RuntimeError("Natron widget does not expose " + method)


def graph_view(widget):
    if isinstance(widget, QtWidgets.QGraphicsView):
        return widget
    if not widget.inherits("QGraphicsView"):
        raise RuntimeError("The Node Graph pane is not a QGraphicsView")
    if QtCore.qVersion().startswith("4."):
        import shiboken as binding
    else:
        import shiboken2 as binding
    address = binding.getCppPointer(widget)[0]
    view = binding.wrapInstance(address, QtWidgets.QGraphicsView)
    if not isinstance(view, QtWidgets.QGraphicsView) or binding.getCppPointer(view)[0] != address:
        raise RuntimeError("Could not access the native Node Graph graphics view")
    return view


def image_of(widget, framebuffer=False):
    if not widget.isVisible() or min(widget.width(), widget.height()) < 2:
        raise RuntimeError(widget_class(widget) + " is hidden or collapsed")
    if framebuffer:
        for name in ("grabFramebuffer", "grabFrameBuffer"):
            grab = getattr(widget, name, None)
            if grab:
                image = grab()
                break
        else:
            origin = widget.mapToGlobal(QtCore.QPoint(0, 0))
            if hasattr(QtGui.QPixmap, "grabWindow"):
                desktop = QtWidgets.QApplication.desktop()
                image = QtGui.QPixmap.grabWindow(desktop.winId(), origin.x(), origin.y(), widget.width(), widget.height()).toImage()
            else:
                screen = widget.window().windowHandle().screen()
                point = origin - screen.geometry().topLeft()
                image = screen.grabWindow(0, point.x(), point.y(), widget.width(), widget.height()).toImage()
    elif hasattr(widget, "grab"):
        image = widget.grab().toImage()
    else:
        image = QtGui.QPixmap.grabWidget(widget).toImage()
    if image.isNull() or min(image.width(), image.height()) < 2:
        raise RuntimeError(widget_class(widget) + " returned an empty image")
    return image


def frame_graph(project, graph):
    nodes = {node.getScriptName(): node for node in project.getChildren()}
    if not nodes:
        raise RuntimeError("The project has no nodes to capture")
    positions = [node.getPosition() for node in nodes.values()]
    if len(nodes) > 1 and all(abs(x - positions[0][0]) < 2 and abs(y - positions[0][1]) < 2 for x, y in positions):
        pending = {}
        for name, node in nodes.items():
            inputs = (node.getInput(i) for i in range(node.getMaxInputCount()))
            pending[name] = {parent.getScriptName() for parent in inputs if parent} & nodes.keys()
        x = 0
        while pending:
            layer = sorted(name for name, parents in pending.items() if parents.isdisjoint(pending))
            if not layer:
                raise RuntimeError("Cannot arrange a cyclic node graph")
            y = 0
            for name in layer:
                node = nodes[name]
                node.setPosition(x, y)
                y += node.getSize()[1] + 60
                del pending[name]
            x += max(nodes[name].getSize()[0] for name in layer) + 80
    project.clearSelection(project)
    invoke(graph, "centerOnAllNodes")
    rectangles = {name: QtCore.QRectF(*node.getPosition(), *node.getSize()) for name, node in nodes.items()}
    left = min(rect.left() for rect in rectangles.values())
    top = min(rect.top() for rect in rectangles.values())
    extent = QtCore.QRectF()
    for rect in rectangles.values():
        rect.translate(-left, -top)
        extent = extent.united(rect)
    padded = extent.adjusted(-32, -32, 32, 32)
    graph.setSceneRect(padded)
    graph.setAlignment(QtCore.Qt.AlignCenter)
    graph.fitInView(padded, QtCore.Qt.KeepAspectRatio)
    zoom = graph.transform().m11()
    if zoom > 1.35:
        graph.scale(1.35 / zoom, 1.35 / zoom)
    graph.centerOn(extent.center())
    return rectangles


def capture_panels(project):
    output = Path(os.environ.get("CINE3_CAPTURE_DIR", "inspection")).resolve()
    output.mkdir(parents=True, exist_ok=True)
    report = {"status": "running", "images": {}}
    quit_after = os.environ.get("CINE3_CAPTURE_QUIT") == "1"
    manifest = output / "capture.json"
    if any((output / name).exists() for name in ("capture.json", "node-graph.png", "viewer.png", "histogram.png")):
        if quit_after:
            QtCore.QTimer.singleShot(0, lambda: QtWidgets.QApplication.exit(1))
        raise RuntimeError("Choose a fresh capture directory: " + str(output))

    def publish():
        temporary = output / "capture.json.tmp"
        temporary.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        temporary.replace(manifest)

    def save(name, image):
        if not image.save(str(output / name), "PNG"):
            raise RuntimeError("Could not save " + name)
        report["images"][name] = [image.width(), image.height()]

    def steps():
        try:
            from qtpy import QtOpenGL
        except ImportError:
            pass
        qt = QtWidgets.QApplication.instance()
        panes = [(w, project.getTabWidget(w.objectName())) for w in qt.allWidgets()
                 if widget_class(w) == "TabWidget" and w.isVisible()]
        panes = [(w, p) for w, p in panes if p and p.currentWidget() and w.isAncestorOf(p.currentWidget())]
        if not panes:
            raise RuntimeError("No visible Natron panes")

        def show_tab(script_name, label, class_name):
            for native, pane in panes:
                for i in range(pane.count()):
                    if pane.getTabLabel(i) == label:
                        pane.setCurrentIndex(i)
                        if widget_class(pane.currentWidget()) == class_name:
                            return native, pane.currentWidget()
            native, pane = panes[0]
            project.moveTab(script_name, pane)
            widget = pane.currentWidget()
            if widget is None or widget_class(widget) != class_name:
                raise RuntimeError("Could not display " + script_name)
            return native, widget

        graph_pane, panel = show_tab("nodeGraph", "Node Graph", "NodeGraph")
        graph = graph_view(panel)
        rectangles = frame_graph(project, graph)
        yield 300
        graph_image = image_of(graph)
        save("node-graph.png", graph_image)
        scale = graph_image.width() / graph.width()
        offset = graph.viewport().mapTo(graph, QtCore.QPoint(0, 0))
        report["graph_bounds"] = {}
        for name, rect in rectangles.items():
            box = graph.mapFromScene(rect).boundingRect().translated(offset)
            report["graph_bounds"][name] = [round(value * scale) for value in box.getRect()]

        viewer_id = "fr.inria.built-in.Viewer"
        source_name = os.environ.get("CINE3_CAPTURE_NODE")
        if source_name:
            source = project.getNode(source_name)
            if source is None:
                raise RuntimeError("Unknown capture node: " + source_name)
            node = project.createNode(viewer_id)
            if not node:
                raise RuntimeError("Could not create a Natron Viewer")
            if node.getInput(0):
                node.disconnectInput(0)
            if not node.connectInput(0, source):
                raise RuntimeError("Cannot connect a project Viewer to " + source_name)
        else:
            viewers = [n for n in project.getChildren() if n.getPluginID() == viewer_id]
            connected = []
            for n in viewers:
                a_input = project.getViewer(n.getScriptName()).getAInput()
                if a_input >= 0 and n.getInput(a_input):
                    connected.append(n)
            if len(connected) != 1:
                raise RuntimeError("Set CINE3_CAPTURE_NODE to the project-level node to inspect")
            node = connected[0]

        name = node.getScriptName()
        viewer = project.getViewer(name)
        if source_name:
            viewer.setAInput(0)
        frame = int(os.environ.get("CINE3_CAPTURE_FRAME", project.timelineGetTime()))
        report.update(viewer=name, source=node.getInput(viewer.getAInput()).getScriptName(), frame=frame)
        viewer_pane, tab = show_tab(name, node.getLabel(), "ViewerTab")
        canvas = next(w for w in tab.findChildren(QtWidgets.QWidget) if widget_class(w) == "ViewerGL")
        histogram_pane = next((w for w, p in panes if w != viewer_pane and w == graph_pane), None)
        if histogram_pane is None:
            histogram_pane = next((w for w, p in panes if w != viewer_pane), None)
        if histogram_pane is None:
            split = project.getTabWidget(viewer_pane.objectName()).splitHorizontally()
            histogram_pane = next(w for w in qt.allWidgets() if w.objectName() == split.getScriptName())
        invoke(histogram_pane, "newHistogramHere")
        histogram = project.getTabWidget(histogram_pane.objectName()).currentWidget()
        if widget_class(histogram) != "Histogram":
            raise RuntimeError("Natron did not open a Histogram")
        actions = histogram.findChildren(QtWidgets.QAction)
        target = next((a for a in actions if a.text() == name and a.isCheckable()), None)
        if not target:
            raise RuntimeError("Histogram has no target named " + name)
        no_target = next(a for a in target.actionGroup().actions() if a.data() == 0)
        no_target.trigger()
        yield 300
        empty_histogram = image_of(histogram, True)
        image_ready = False

        def image_changed(texture, has_pixels):
            nonlocal image_ready
            if texture == 0 and has_pixels and viewer.getCurrentFrame() == frame:
                image_ready = True

        signal = getattr(canvas, "imageChanged", None)
        if signal is None:
            QtCore.QObject.connect(canvas, QtCore.SIGNAL("imageChanged(int,bool)"), image_changed)
        else:
            signal.connect(image_changed)
        invoke(tab, "centerViewer")
        viewer.seek(frame)
        image_ready = False
        viewer.renderCurrentFrame(False)

        deadline = time.monotonic() + float(os.environ.get("CINE3_CAPTURE_TIMEOUT", "60"))
        while not image_ready:
            if time.monotonic() >= deadline:
                raise RuntimeError("Timed out waiting for the Viewer to receive pixels on input A")
            yield 100
        target.trigger()
        while time.monotonic() < deadline:
            yield 250
            histogram_image = image_of(histogram, True)
            if viewer.getCurrentFrame() == frame and histogram_image != empty_histogram:
                save("viewer.png", image_of(canvas, True))
                save("histogram.png", histogram_image)
                return
        raise RuntimeError("Timed out waiting for the selected frame and a populated Histogram")

    sequence = steps()

    def advance():
        try:
            delay = next(sequence)
        except StopIteration:
            report["status"] = "ok"
        except Exception:
            report.update(status="error", error=traceback.format_exc())
        else:
            QtCore.QTimer.singleShot(delay, advance)
            return
        publish()
        if quit_after:
            QtWidgets.QApplication.exit(0 if report["status"] == "ok" else 1)

    publish()
    QtCore.QTimer.singleShot(500, advance)


active_project = NatronGui.natron.getActiveInstance()
capture_panels(NatronGui.natron.getGuiInstance(active_project.getAppID()))
