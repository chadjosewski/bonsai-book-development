"""The Rheinhafen Quarter in QGIS, from a script (Chapter 97).

    python-qgis qgis_map.py RHQ-context.geojson RHQ-VMW-ZZ-ZZ-SU-SIT-0001.csv out/

Loads the project's GeoJSON hand-off and the surveyor's points into a QGIS project in EPSG:25832,
compares each building's area on the map grid with its area on the ground, finds each borehole's
nearest surveyed ground point, styles the layers, renders a map and writes a GeoPackage and a
QGIS project beside it.

Licence: GPL-3.0-or-later.
"""
import os
import sys

from qgis.core import (QgsApplication, QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsDistanceArea,
                       QgsMapSettings, QgsMapRendererParallelJob, QgsPalLayerSettings, QgsProject, QgsRectangle,
                       QgsSpatialIndex, QgsVectorFileWriter, QgsVectorLayer, QgsVectorLayerSimpleLabeling,
                       QgsTextFormat, QgsFillSymbol, QgsLineSymbol, QgsMarkerSymbol, QgsSingleSymbolRenderer,
                       QgsGraduatedSymbolRenderer, QgsClassificationEqualInterval, QgsGradientColorRamp,
                       QgsCoordinateTransformContext)
from qgis.PyQt.QtCore import QSize
from qgis.PyQt.QtGui import QColor

geojson, survey_csv, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
QgsApplication.setPrefixPath(os.environ.get("QGIS_PREFIX_PATH", ""), True)
app = QgsApplication([], False)
app.initQgis()
project = QgsProject.instance()
utm = QgsCoordinateReferenceSystem("EPSG:25832")
project.setCrs(utm)
project.setEllipsoid("EPSG:7019")                    # GRS 80, ETRS89's ellipsoid

layers = {}
for kind, name in (("building", "Buildings"), ("road centreline", "Road"), ("borehole", "Boreholes")):
    layer = QgsVectorLayer(f"{geojson}|subset=\"kind\" = '{kind}'", name, "ogr")
    assert layer.isValid() and layer.featureCount(), name
    layers[name] = layer
uri = (f"file:///{os.path.abspath(survey_csv).replace(os.sep, '/')}?delimiter=,&xField=Easting&yField=Northing"
       "&crs=EPSG:25832")
survey = QgsVectorLayer(uri, "Survey points", "delimitedtext")
assert survey.isValid() and survey.featureCount()
layers["Survey points"] = survey

# Areas: on the map grid, in EPSG:25832, and on the ellipsoid, the ground (at sea level).
to_utm = QgsCoordinateTransform(layers["Buildings"].crs(), utm, project)
ellipsoid = QgsDistanceArea()
ellipsoid.setSourceCrs(utm, QgsCoordinateTransformContext())
ellipsoid.setEllipsoid("EPSG:7019")
print("Areas: model, grid, ellipsoid")
for f in layers["Buildings"].getFeatures():
    g = f.geometry()
    g.transform(to_utm)
    print(f"  {f['name']:<11} {f['area_m2']:8.1f} {g.area():9.2f} {ellipsoid.measureArea(g):9.2f} m²")

# Each borehole's nearest surveyed ground point, and the difference in level.
ground = [f for f in survey.getFeatures() if f["Code"] == "GR"]
index = QgsSpatialIndex()
by_id = {}
for f in ground:
    index.addFeature(f)
    by_id[f.id()] = f
to_utm = QgsCoordinateTransform(layers["Boreholes"].crs(), utm, project)
print("Boreholes against the nearest ground point")
for f in layers["Boreholes"].getFeatures():
    g = f.geometry()
    g.transform(to_utm)
    nearest = by_id[index.nearestNeighbor(g.asPoint(), 1)[0]]
    d = g.distance(nearest.geometry())
    print(f"  {f['name']}  collar {f['ground_level_nhn']:.2f}  point {nearest['Point']} at {d:4.1f} m:"
          f" {float(nearest['Height']):.2f}  ({f['ground_level_nhn'] - float(nearest['Height']):+.2f})")

# Styles.
layers["Buildings"].setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple(
    {"color": "230,230,230", "outline_color": "31,31,31", "outline_width": "0.4"})))
layers["Road"].setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple(
    {"color": "37,125,224", "width": "0.8"})))
layers["Boreholes"].setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple(
    {"name": "circle", "color": "236,70,71", "outline_color": "255,255,255", "size": "3"})))
survey.setSubsetString("\"Code\" = 'GR'")
ramp = QgsGradientColorRamp(QColor("#9ec5f4"), QColor("#1f4f8f"))
renderer = QgsGraduatedSymbolRenderer("Height")
method = QgsClassificationEqualInterval()
method.setLabelFormat("%1 to %2 m")
method.setLabelPrecision(2)
renderer.setClassificationMethod(method)
renderer.updateClasses(survey, 5)
renderer.updateColorRamp(ramp)
for r in renderer.ranges():
    r.symbol().setSize(1.0)
survey.setRenderer(renderer)
for name, field in (("Boreholes", "name"), ("Buildings", "name")):
    settings = QgsPalLayerSettings()
    settings.fieldName = field
    text = QgsTextFormat()
    text.setSize(9)
    settings.setFormat(text)
    layers[name].setLabeling(QgsVectorLayerSimpleLabeling(settings))
    layers[name].setLabelsEnabled(True)
order = ["Boreholes", "Road", "Buildings", "Survey points"]
for name in reversed(order):
    project.addMapLayer(layers[name])

# Render.
extent = QgsRectangle()
for name in order:
    e = QgsCoordinateTransform(layers[name].crs(), utm, project).transformBoundingBox(layers[name].extent())
    extent.combineExtentWith(e)
extent.scale(1.08)
map_settings = QgsMapSettings()
map_settings.setLayers([layers[n] for n in order])
map_settings.setDestinationCrs(utm)
map_settings.setExtent(extent)
map_settings.setOutputSize(QSize(1600, 1000))
map_settings.setBackgroundColor(QColor("white"))
job = QgsMapRendererParallelJob(map_settings)
job.start()
job.waitForFinished()
job.renderedImage().save(os.path.join(out, "RHQ-map.png"))
print("rendered", os.path.join(out, "RHQ-map.png"))

# A print layout: the map at 1:1,500 on A4 landscape, with a title, a legend, a scale bar and north.
from qgis.core import (QgsPrintLayout, QgsLayoutItemMap, QgsLayoutItemLegend, QgsLayoutItemScaleBar,
                       QgsLayoutItemLabel, QgsLayoutItemPicture, QgsLayoutPoint, QgsLayoutSize, QgsUnitTypes,
                       QgsLayoutExporter, QgsLayoutItemPage)
layout = QgsPrintLayout(project)
layout.initializeDefaults()                      # one A4 page, portrait
layout.pageCollection().page(0).setPageSize("A4", QgsLayoutItemPage.Orientation.Landscape)
mm = QgsUnitTypes.LayoutUnit.LayoutMillimeters
frame = QgsLayoutItemMap(layout)
frame.attemptMove(QgsLayoutPoint(10, 20, mm))
frame.attemptResize(QgsLayoutSize(200, 180, mm))
frame.setLayers([layers[n] for n in order])
frame.setCrs(utm)
centre = extent.center()                         # the whole hand-off, as rendered above
frame.setExtent(QgsRectangle(centre.x() - 100, centre.y() - 90, centre.x() + 100, centre.y() + 90))
frame.setScale(1500)
frame.setFrameEnabled(True)
layout.addLayoutItem(frame)
title = QgsLayoutItemLabel(layout)
title.setText("Rheinhafen Quarter: buildings, road, boreholes and survey, EPSG:25832")
title.setFont(QgsTextFormat().font())
title.attemptMove(QgsLayoutPoint(10, 8, mm))
title.attemptResize(QgsLayoutSize(260, 10, mm))
layout.addLayoutItem(title)
legend = QgsLayoutItemLegend(layout)
legend.setLinkedMap(frame)
legend.setTitle("Legend")
legend.attemptMove(QgsLayoutPoint(220, 20, mm))
layout.addLayoutItem(legend)
bar = QgsLayoutItemScaleBar(layout)
bar.setStyle("Single Box")
bar.setLinkedMap(frame)
bar.applyDefaultSize()
bar.setUnitsPerSegment(25)
bar.setNumberOfSegments(3)
bar.setNumberOfSegmentsLeft(0)
bar.attemptMove(QgsLayoutPoint(220, 175, mm))
layout.addLayoutItem(bar)
north = QgsLayoutItemPicture(layout)
north.setPicturePath(os.path.join(QgsApplication.svgPaths()[0], "arrows", "NorthArrow_02.svg"))
north.setLinkedMap(frame)
north.setNorthMode(QgsLayoutItemPicture.NorthMode.GridNorth)
north.attemptMove(QgsLayoutPoint(255, 150, mm))
north.attemptResize(QgsLayoutSize(15, 20, mm))
layout.addLayoutItem(north)
image_settings = QgsLayoutExporter.ImageExportSettings()
image_settings.dpi = 150
image_settings.generateWorldFile = False
image_settings.exportMetadata = False
result = QgsLayoutExporter(layout).exportToImage(os.path.join(out, "RHQ-map-layout.png"), image_settings)
assert result == QgsLayoutExporter.ExportResult.Success, result
print("layout", os.path.join(out, "RHQ-map-layout.png"), f"at 1:{frame.scale():,.0f}")

# Hand-off: one GeoPackage with a layer per kind, in EPSG:25832, and the project itself.
gpkg = os.path.join(out, "RHQ-context.gpkg")
for i, name in enumerate(order):
    options = QgsVectorFileWriter.SaveVectorOptions()
    options.driverName = "GPKG"
    options.layerName = name.lower().replace(" ", "_")
    options.ct = QgsCoordinateTransform(layers[name].crs(), utm, project)
    if i:
        options.actionOnExistingFile = QgsVectorFileWriter.ActionOnExistingFile.CreateOrOverwriteLayer
    error = QgsVectorFileWriter.writeAsVectorFormatV3(layers[name], gpkg, project.transformContext(), options)
    assert error[0] == QgsVectorFileWriter.WriterError.NoError, (name, error)
print("written", gpkg)
project.write(os.path.join(out, "RHQ-context.qgz"))
app.exitQgis()
