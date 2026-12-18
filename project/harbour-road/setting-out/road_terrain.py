"""Chapter 93: the road's design levels against the ground, from the state's terrain model, in QGIS.

    python-qgis road_terrain.py road-profile.csv RHQ-DGM1-2m.asc.gz out/ [survey.csv]

road-profile.csv is setting_out.py's table every 2 m. The terrain is LGL's DGM1, averaged to 2 m
(project/visual/context/data). The script samples the ground under each point with QGIS's Sample
Raster Values, writes the levels side by side to road-ground.csv, says where the road is above and
below the ground, and draws the terrain, shaded, with 0.5 m contours and the road on it, on a print layout.

Licence: GPL-3.0-or-later. Terrain: Datenquelle LGL, www.lgl-bw.de, dl-de/by-2-0.
"""
import csv
import os
import sys

from qgis.core import (Qgis, QgsApplication, QgsCoordinateReferenceSystem, QgsLineSymbol,
                       QgsMarkerSymbol, QgsPalLayerSettings, QgsRasterLayer, QgsRectangle,
                       QgsSingleSymbolRenderer, QgsTextFormat, QgsVectorLayer, QgsVectorLayerSimpleLabeling,
                       QgsGraduatedSymbolRenderer, QgsRendererRange)
from qgis.PyQt.QtGui import QColor

profile_csv, terrain_gz, out = sys.argv[1:4]
survey_csv = sys.argv[4] if len(sys.argv) > 4 else None
os.makedirs(out, exist_ok=True)
app = QgsApplication([], False)
app.initQgis()
sys.path.append(os.path.join(QgsApplication.prefixPath(), "python", "plugins"))
import processing  # noqa: E402
from processing.core.Processing import Processing  # noqa: E402
Processing.initialize()

terrain_path = "/vsigzip/" + os.path.abspath(terrain_gz).replace(os.sep, "/")
terrain = QgsRasterLayer(terrain_path, "DGM1, 2 m")
terrain.setCrs(QgsCoordinateReferenceSystem("EPSG:25832"))       # the ASCII grid carries no CRS of its own
assert terrain.isValid()
uri = (f"file:///{os.path.abspath(profile_csv).replace(os.sep, '/')}?delimiter=,&xField=easting&yField=northing"
       "&crs=EPSG:25832")
points = QgsVectorLayer(uri, "Road every 2 m", "delimitedtext")
assert points.isValid()

sampled = processing.run("native:rastersampling", {"INPUT": points, "RASTERCOPY": terrain, "COLUMN_PREFIX": "ground",
                                                   "OUTPUT": "memory:"})["OUTPUT"]
rows = []
for f in sampled.getFeatures():
    design, ground = float(f["nhn"]), f["ground1"]
    rows.append({"station": f["station"], "easting": f["easting"], "northing": f["northing"],
                 "design": f"{design:.3f}", "ground": "" if ground is None else f"{float(ground):.3f}",
                 "above": "" if ground is None else f"{design - float(ground):.3f}"})
with open(os.path.join(out, "road-ground.csv"), "w", newline="", encoding="utf-8") as stream:
    writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)

known = [r for r in rows if r["above"]]
above = [float(r["above"]) for r in known]
print(f"{len(rows)} points, {len(known)} on the terrain model")
print(f"road above the ground by {min(above):+.2f} to {max(above):+.2f} m")
# How good is the terrain model here? Compare it with the surveyor's ground points, if given.
if survey_csv:
    uri = (f"file:///{os.path.abspath(survey_csv).replace(os.sep, '/')}?delimiter=,&xField=Easting&yField=Northing"
           "&crs=EPSG:25832")
    survey = QgsVectorLayer(uri, "Survey", "delimitedtext")
    survey.setSubsetString("\"Code\" = 'GR'")
    checked = processing.run("native:rastersampling", {"INPUT": survey, "RASTERCOPY": terrain,
                                                       "COLUMN_PREFIX": "ground", "OUTPUT": "memory:"})["OUTPUT"]
    differences = sorted(float(f["ground1"]) - float(f["Height"]) for f in checked.getFeatures())
    middle = differences[len(differences) // 2]
    sizes = sorted(abs(d) for d in differences)
    print(f"terrain model against {len(differences)} surveyed ground points: median {middle:+.2f} m, "
          f"half within {sizes[len(sizes) // 2]:.2f} m, 90 % within {sizes[int(len(sizes) * 0.9)]:.2f} m")

def band(above):
    for low, high, label in BANDS:
        if low <= above < high:
            return label

BANDS = ((-99, -0.3, "more than 0.3 m below the ground"), (-0.3, 0.3, "within 0.3 m of the ground"),
         (0.3, 2.0, "0.3 to 2 m above"), (2.0, 99, "more than 2 m above"))
run = None
for r in known + [None]:                          # contiguous stretches, by station
    label = band(float(r["above"])) if r else None
    if run and label != run[0]:
        print(f"  {run[1]} to {run[2]}  {run[0]}")
        run = None
    if r:
        run = [label, run[1] if run else r["station"], r["station"]]

# The map: the terrain shaded, contours every 0.5 m, the road's points by how far above the ground.
shade = processing.run("gdal:hillshade", {"INPUT": terrain_path, "BAND": 1, "Z_FACTOR": 2, "AZIMUTH": 315,
                                          "ALTITUDE": 45, "OUTPUT": os.path.join(out, "hillshade.tif")})["OUTPUT"]
shade = QgsRasterLayer(shade, "Hillshade")
shade.setCrs(QgsCoordinateReferenceSystem("EPSG:25832"))
contours = processing.run("gdal:contour", {"INPUT": terrain_path, "BAND": 1, "INTERVAL": 0.5, "FIELD_NAME": "Level",
                                           "OUTPUT": os.path.join(out, "contours.gpkg")})["OUTPUT"]
contours = QgsVectorLayer(contours, "Contours", "ogr")
contours.setCrs(QgsCoordinateReferenceSystem("EPSG:25832"))
contours.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple({"color": "107,107,107", "width": "0.15"})))
label = QgsPalLayerSettings()
label.isExpression = True
label.fieldName = """if("Level" % 1 = 0, format_number("Level", 0), '')"""
label.placement = Qgis.LabelPlacement.Line
text = QgsTextFormat()
text.setSize(7)
text.setColor(QColor("#6b6b6b"))
label.setFormat(text)
contours.setLabeling(QgsVectorLayerSimpleLabeling(label))
contours.setLabelsEnabled(True)
ranges = [(-99, -0.3, "#257de0", "below the ground"), (-0.3, 0.3, "#9e9e9e", "within 0.3 m"),
          (0.3, 2.0, "#f2a35e", "0.3 to 2 m above"), (2.0, 99, "#ec4647", "more than 2 m above")]
expression = '"nhn" - "ground1"'
renderer = QgsGraduatedSymbolRenderer(expression)
for low, high, colour, name in ranges:
    symbol = QgsMarkerSymbol.createSimple({"name": "circle", "color": colour, "outline_style": "no", "size": "2.2"})
    renderer.addClassRange(QgsRendererRange(low, high, symbol, name))
sampled.setRenderer(renderer)
# On a print layout: the map at 1:2,000, with a legend for the road's classes, a scale bar and north.
from qgis.core import (QgsLayoutExporter, QgsLayoutItemLegend, QgsLayoutItemMap, QgsLayoutItemPage,  # noqa: E402
                       QgsLayoutItemPicture, QgsLayoutItemScaleBar, QgsLayoutPoint, QgsLayoutSize, QgsPrintLayout,
                       QgsProject, QgsUnitTypes)
sampled.setName("Road above ground")
project = QgsProject.instance()
project.setCrs(QgsCoordinateReferenceSystem("EPSG:25832"))
for layer in (shade, contours, sampled):
    project.addMapLayer(layer)
layout = QgsPrintLayout(project)
layout.initializeDefaults()
layout.pageCollection().page(0).setPageSize(QgsLayoutSize(200, 150, QgsUnitTypes.LayoutUnit.LayoutMillimeters))
mm = QgsUnitTypes.LayoutUnit.LayoutMillimeters
frame = QgsLayoutItemMap(layout)
frame.attemptMove(QgsLayoutPoint(5, 5, mm))
frame.attemptResize(QgsLayoutSize(135, 140, mm))
frame.setLayers([sampled, contours, shade])
frame.setCrs(QgsCoordinateReferenceSystem("EPSG:25832"))
centre = sampled.extent().center()
frame.setExtent(QgsRectangle(centre.x() - 135, centre.y() - 140, centre.x() + 135, centre.y() + 140))
frame.setScale(2000)
frame.setFrameEnabled(True)
layout.addLayoutItem(frame)
legend = QgsLayoutItemLegend(layout)
legend.setLinkedMap(frame)
legend.setSyncMode(Qgis.LegendSyncMode.Manual)            # keep the items we choose
for layer in (shade, contours):                  # the legend explains the road only
    legend.model().rootGroup().removeLayer(layer)
legend.setTitle("")
legend.attemptMove(QgsLayoutPoint(145, 5, mm))
layout.addLayoutItem(legend)
bar = QgsLayoutItemScaleBar(layout)
bar.setStyle("Single Box")
bar.setLinkedMap(frame)
bar.applyDefaultSize()
bar.setUnitsPerSegment(25)
bar.setNumberOfSegments(2)
bar.setNumberOfSegmentsLeft(0)
bar.attemptMove(QgsLayoutPoint(145, 125, mm))
layout.addLayoutItem(bar)
north = QgsLayoutItemPicture(layout)
north.setPicturePath(os.path.join(QgsApplication.svgPaths()[0], "arrows", "NorthArrow_02.svg"))
north.setLinkedMap(frame)
north.setNorthMode(QgsLayoutItemPicture.NorthMode.GridNorth)
north.attemptMove(QgsLayoutPoint(180, 100, mm))
north.attemptResize(QgsLayoutSize(12, 16, mm))
layout.addLayoutItem(north)
image = QgsLayoutExporter.ImageExportSettings()
image.dpi = 150
image.generateWorldFile = False
image.exportMetadata = False
target = os.path.join(out, "road-on-terrain.png")
if os.path.exists(target):                       # GDAL won't write over a PNG
    os.remove(target)
result = QgsLayoutExporter(layout).exportToImage(target, image)
assert result == QgsLayoutExporter.ExportResult.Success, result
print("drew", os.path.join(out, "road-on-terrain.png"), f"at 1:{frame.scale():,.0f}")
app.exitQgis()
