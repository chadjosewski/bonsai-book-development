"""Chapter 45: the survey in QGIS: the ground as a surface, its contours, and the protected trees' roots
against the dig.

    python-qgis qgis_survey.py RHQ-VMW-ZZ-ZZ-SU-SIT-0001.csv dig.csv out/

The points file is the surveyor's; dig.csv is dig_to_gis.py's footprints of the basement and the ramp
cut. The script makes a TIN of the ground from the GR, KB, QW and BLD points on a 0.25 m grid, draws
0.1 m contours, reads the table of levels off the surface, buffers each tree's trunk by its crown's
radius plus 1.5 m (the root protection area), and measures how far each area reaches into the dig.

Licence: GPL-3.0-or-later.
"""
import math
import os
import re
import sys

from qgis.core import (Qgis, QgsApplication, QgsCoordinateReferenceSystem, QgsFeature, QgsField, QgsFillSymbol,
                       QgsGeometry, QgsLayoutExporter, QgsLayoutItemLegend, QgsLayoutItemMap, QgsLayoutItemPicture,
                       QgsLayoutItemScaleBar, QgsLayoutPoint, QgsLayoutSize, QgsLineSymbol, QgsMarkerSymbol,
                       QgsPalLayerSettings, QgsPointXY, QgsPrintLayout, QgsProject, QgsRasterLayer, QgsRectangle,
                       QgsSingleSymbolRenderer, QgsTextFormat, QgsUnitTypes, QgsVectorLayer,
                       QgsVectorLayerSimpleLabeling)
from qgis.PyQt.QtCore import QMetaType
from qgis.PyQt.QtGui import QColor

survey_csv, dig_csv, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
app = QgsApplication([], False)
app.initQgis()
sys.path.append(os.path.join(QgsApplication.prefixPath(), "python", "plugins"))
import processing  # noqa: E402
from processing.core.Processing import Processing  # noqa: E402
Processing.initialize()
utm = QgsCoordinateReferenceSystem("EPSG:25832")


def url(path):
    return "file:///" + os.path.abspath(path).replace(os.sep, "/")


points = QgsVectorLayer(url(survey_csv) + "?delimiter=,&xField=Easting&yField=Northing&crs=EPSG:25832",
                        "Survey points", "delimitedtext")
dig = QgsVectorLayer(url(dig_csv) + "?delimiter=,&wktField=wkt&crs=EPSG:25832", "Basement and ramp cut",
                     "delimitedtext")
assert points.isValid() and dig.isValid()
print(f"{points.featureCount()} points; dig: {', '.join(f['name'] for f in dig.getFeatures())}")

# The ground: a TIN through every point on the ground, not the trees' trunks.
ground = processing.run("native:extractbyexpression", {"INPUT": points,
                        "EXPRESSION": "\"Code\" IN ('GR', 'KB', 'QW', 'BLD')", "OUTPUT": "memory:"})["OUTPUT"]
processing.run("native:savefeatures", {"INPUT": ground, "OUTPUT": os.path.join(out, "ground.gpkg")})
ground = QgsVectorLayer(os.path.join(out, "ground.gpkg"), "Ground points", "ogr")   # the interpolators read files
field = ground.fields().indexOf("Height")
extent = ground.extent()
tin_path = os.path.join(out, "ground-tin.tif")
processing.run("qgis:tininterpolation", {
    "INTERPOLATION_DATA": f"{ground.source()}::~::0::~::{field}::~::0", "METHOD": 0,
    "EXTENT": f"{extent.xMinimum()},{extent.xMaximum()},{extent.yMinimum()},{extent.yMaximum()} [EPSG:25832]",
    "PIXEL_SIZE": 0.25, "OUTPUT": tin_path})
tin = QgsRasterLayer(tin_path, "Ground, TIN")
tin.setCrs(utm)
provider = tin.dataProvider()
print(f"ground from {ground.featureCount()} points: {provider.bandStatistics(1).minimumValue:.2f} to "
      f"{provider.bandStatistics(1).maximumValue:.2f} m NHN")

# Read the surface where the trees stand, and compare with the surveyor's trunk heights.
trees = [f for f in points.getFeatures() if f["Code"] == "TR"]
for f in trees:
    value, ok = provider.sample(f.geometry().asPoint(), 1)
    print(f"  tree at point {f['Point']}: surveyed {float(f['Height']):.3f}, surface {value:.3f}, "
          f"{float(f['Height']) - value:+.3f} m")

contours = processing.run("gdal:contour", {"INPUT": tin_path, "BAND": 1, "INTERVAL": 0.1, "FIELD_NAME": "Level",
                                           "OUTPUT": os.path.join(out, "contours.gpkg")})["OUTPUT"]
contours = QgsVectorLayer(contours, "Contours, 0.1 m", "ogr")

# Root protection areas: the crown's radius plus 1.5 m, from the remark.
areas = QgsVectorLayer("Polygon?crs=EPSG:25832", "Root protection areas", "memory")
areas.dataProvider().addAttributes([QgsField("tree", QMetaType.Type.Int), QgsField("crown", QMetaType.Type.Double),
                                    QgsField("radius", QMetaType.Type.Double)])
areas.updateFields()
digs = {f["name"]: f.geometry() for f in dig.getFeatures()}
whole_dig = QgsGeometry.unaryUnion(list(digs.values()))
print("tree  crown  radius  inside the dig  reaches in  nearest")
for number, f in enumerate(trees, 1):
    crown = float(re.search(r"crown (\d+(?:\.\d+)?) m", f["Remark"]).group(1))
    radius = crown / 2 + 1.5
    trunk = f.geometry()
    area = trunk.buffer(radius, 64)
    feature = QgsFeature(areas.fields())
    feature.setGeometry(area)
    feature.setAttributes([number, crown, radius])
    areas.dataProvider().addFeature(feature)
    inside = area.intersection(whole_dig).area()
    reach = radius - trunk.distance(whole_dig)
    nearest = min(digs, key=lambda name: trunk.distance(digs[name]))
    print(f"{number:>4}  {crown:5.1f}  {radius:6.2f}  {inside:11.1f} m²  "
          f"{max(reach, 0):7.2f} m   {nearest if reach > 0 else 'clear'}")
areas.updateExtents()

# The map, on a print layout.
for layer, style in ((dig, {"color": "236,70,71,60", "outline_color": "#ec4647", "outline_width": "0.4"}),
                     (areas, {"color": "37,125,224,40", "outline_color": "#257de0", "outline_width": "0.4"})):
    layer.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple(style)))
contours.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple({"color": "107,107,107", "width": "0.15"})))
label = QgsPalLayerSettings()
label.isExpression = True
label.fieldName = """if(round("Level" * 10) % 2 = 0, format_number("Level", 1), '')"""
label.placement = Qgis.LabelPlacement.Line
text = QgsTextFormat()
text.setSize(6)
text.setColor(QColor("#6b6b6b"))
label.setFormat(text)
contours.setLabeling(QgsVectorLayerSimpleLabeling(label))
contours.setLabelsEnabled(True)
trunks = processing.run("native:extractbyexpression", {"INPUT": points, "EXPRESSION": "\"Code\" = 'TR'",
                                                       "OUTPUT": "memory:"})["OUTPUT"]
trunks.setName("Tree trunks")
trunks.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple(
    {"name": "circle", "color": "#257de0", "outline_style": "no", "size": "2"})))
ground.setName("Ground points")
ground.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple(
    {"name": "circle", "color": "#1f1f1f", "outline_style": "no", "size": "0.6"})))
tin.setName("Ground surface")
tin.setOpacity(0.35)                             # dark at the quay, light at the street; kept faint
project = QgsProject.instance()
project.setCrs(utm)
for layer in (tin, contours, ground, dig, areas, trunks):
    project.addMapLayer(layer)
mm = QgsUnitTypes.LayoutUnit.LayoutMillimeters
layout = QgsPrintLayout(project)
layout.initializeDefaults()
layout.pageCollection().page(0).setPageSize(QgsLayoutSize(250, 115, mm))
frame = QgsLayoutItemMap(layout)
frame.attemptMove(QgsLayoutPoint(5, 5, mm))
frame.attemptResize(QgsLayoutSize(180, 105, mm))
frame.setLayers([trunks, areas, dig, ground, contours, tin])
frame.setCrs(utm)
centre = extent.center()
frame.setExtent(QgsRectangle(centre.x() - 55, centre.y() - 26, centre.x() + 55, centre.y() + 38))
frame.setScale(600)
frame.setBackgroundColor(QColor("white"))
frame.setFrameEnabled(True)
layout.addLayoutItem(frame)
legend = QgsLayoutItemLegend(layout)
legend.setLinkedMap(frame)
legend.setSyncMode(Qgis.LegendSyncMode.Manual)
legend.model().rootGroup().removeLayer(tin)      # the grey ramp needs no key; the contours carry the levels
legend.setTitle("")
legend.attemptMove(QgsLayoutPoint(190, 5, mm))
layout.addLayoutItem(legend)
bar = QgsLayoutItemScaleBar(layout)
bar.setStyle("Single Box")
bar.setLinkedMap(frame)
bar.applyDefaultSize()
bar.setUnitsPerSegment(10)
bar.setNumberOfSegments(2)
bar.setNumberOfSegmentsLeft(0)
bar.attemptMove(QgsLayoutPoint(190, 95, mm))
layout.addLayoutItem(bar)
north = QgsLayoutItemPicture(layout)
north.setPicturePath(os.path.join(QgsApplication.svgPaths()[0], "arrows", "NorthArrow_02.svg"))
north.setLinkedMap(frame)
north.setNorthMode(QgsLayoutItemPicture.NorthMode.GridNorth)
north.attemptMove(QgsLayoutPoint(230, 70, mm))
north.attemptResize(QgsLayoutSize(10, 14, mm))
layout.addLayoutItem(north)
image = QgsLayoutExporter.ImageExportSettings()
image.dpi = 150
image.generateWorldFile = False
image.exportMetadata = False
target = os.path.join(out, "survey-roots.png")
if os.path.exists(target):
    os.remove(target)
assert QgsLayoutExporter(layout).exportToImage(target, image) == QgsLayoutExporter.ExportResult.Success
print("drew", target, f"at 1:{frame.scale():,.0f}")
app.exitQgis()
