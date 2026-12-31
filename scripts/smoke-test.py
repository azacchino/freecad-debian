import os
from pathlib import Path

import FreeCAD as App
import Part
import Sketcher
import Mesh

expected = os.environ.get("EXPECTED_TAG")
if expected:
    assert App.Version()[:len(expected.split("."))] == expected.split("."), App.Version()
doc = App.newDocument("DebianPackageTest")
obj = doc.addObject("Part::Feature", "Box")
obj.Shape = Part.makeBox(10, 20, 30)
doc.recompute()
assert obj.Shape.isValid()
assert abs(obj.Shape.Volume - 6000) < 1e-8
path = Path.home() / "roundtrip.FCStd"
doc.saveAs(str(path))
App.closeDocument(doc.Name)
doc = App.openDocument(str(path))
assert abs(doc.getObject("Box").Shape.Volume - 6000) < 1e-8
App.closeDocument(doc.Name)
(Path.home() / "cmd.ok").write_text(str(App.Version()))

