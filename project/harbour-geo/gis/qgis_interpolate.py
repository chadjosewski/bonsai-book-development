"""Chapter 94: a second opinion on the clay, from QGIS's interpolation, run without opening QGIS.

    python-qgis qgis_interpolate.py gravel-tops.csv raft.csv out/

Interpolates the gravel's top between the four boreholes two ways, with QGIS's Processing
algorithms: TIN (linear, over the triangles between the boreholes) and IDW (inverse distance, power
2). Then adds up, cell by cell under the raft, the clay between the raft's underside and each
surface, as replacement.py does with its plane, and draws the IDW surface, with 0.1 m contours, the raft and the boreholes.

Licence: GPL-3.0-or-later.
"""
import os
import sys

import numpy as np
from osgeo import gdal, ogr
from qgis.core import (QgsApplication, QgsProject, QgsRectangle, QgsVectorLayer)

points_csv, raft_csv, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
app = QgsApplication([], False)
app.initQgis()
sys.path.append(os.path.join(QgsApplication.prefixPath(), "python", "plugins"))
import processing  # noqa: E402
from processing.core.Processing import Processing  # noqa: E402
Processing.initialize()

CELL = 0.5


def csv_uri(path, **fields):
    extra = "&".join(f"{k}={v}" for k, v in fields.items())
    return f"file:///{os.path.abspath(path).replace(os.sep, '/')}?delimiter=,&crs=EPSG:25832&{extra}"


tops = QgsVectorLayer(csv_uri(points_csv, xField="Easting", yField="Northing"), "Gravel tops", "delimitedtext")
raft = QgsVectorLayer(csv_uri(raft_csv, wktField="WKT"), "Raft", "delimitedtext")
assert tops.isValid() and raft.isValid() and tops.featureCount() == 4
underside = float(next(raft.getFeatures())["Underside"])
# Write both as GeoPackages first: Processing and GDAL read them more reliably than CSV.
for layer, name in ((tops, "tops"), (raft, "raft")):
    processing.run("native:savefeatures", {"INPUT": layer, "OUTPUT": os.path.join(out, f"{name}.gpkg")})
tops = QgsVectorLayer(os.path.join(out, "tops.gpkg"), "Gravel tops", "ogr")
field = tops.fields().indexOf("Top")

r = raft.extent()
extent = QgsRectangle(np.floor(r.xMinimum()), np.floor(r.yMinimum()), np.ceil(r.xMaximum()), np.ceil(r.yMaximum()))
extent_text = f"{extent.xMinimum()},{extent.xMaximum()},{extent.yMinimum()},{extent.yMaximum()} [EPSG:25832]"
source = f"{tops.source()}::~::0::~::{field}::~::0"     # layer, not using Z, the attribute, as points
surfaces = {
    "TIN": processing.run("qgis:tininterpolation", {
        "INTERPOLATION_DATA": source, "METHOD": 0, "EXTENT": extent_text, "PIXEL_SIZE": CELL,
        "OUTPUT": os.path.join(out, "gravel-tin.tif")})["OUTPUT"],
    "IDW": processing.run("qgis:idwinterpolation", {
        "INTERPOLATION_DATA": source, "DISTANCE_COEFFICIENT": 2, "EXTENT": extent_text, "PIXEL_SIZE": CELL,
        "OUTPUT": os.path.join(out, "gravel-idw.tif")})["OUTPUT"],
}

# The raft as a mask on the same grid.
grid = gdal.Open(surfaces["IDW"])
mask = gdal.GetDriverByName("MEM").Create("", grid.RasterXSize, grid.RasterYSize, 1, gdal.GDT_Byte)
mask.SetGeoTransform(grid.GetGeoTransform())
mask.SetProjection(grid.GetProjection())
vector = ogr.Open(os.path.join(out, "raft.gpkg"))
gdal.RasterizeLayer(mask, [1], vector.GetLayer(0), burn_values=[1])
under = mask.ReadAsArray().astype(bool)
cell_area = abs(grid.GetGeoTransform()[1] * grid.GetGeoTransform()[5])
print(f"Raft {under.sum() * cell_area:.0f} m², underside {underside:+.2f}, {CELL} m cells")
for name, path in surfaces.items():
    dataset = gdal.Open(path)                 # keep it: a band outlives its dataset only by reference
    band = dataset.GetRasterBand(1)
    z = band.ReadAsArray().astype(float)
    nodata = band.GetNoDataValue()
    known = under & (z != nodata) if nodata is not None else under.copy()
    depth = np.where(known, np.clip(underside - z, 0, None), 0.0)
    print(f"  {name}: covers {known.sum() / under.sum():4.0%} of the raft; clay up to {depth.max():.2f} m deep,"
          f" {depth.sum() * cell_area:4.0f} m³ where it covers")

# A picture: the IDW surface under the raft, the raft's outline and the boreholes.
from qgis.core import (QgsRasterLayer, QgsSingleBandPseudoColorRenderer, QgsColorRampShader, QgsRasterShader,
                       QgsMapSettings, QgsMapRendererParallelJob, QgsFillSymbol, QgsMarkerSymbol,
                       QgsSingleSymbolRenderer, QgsPalLayerSettings, QgsTextFormat,
                       QgsVectorLayerSimpleLabeling, QgsCoordinateReferenceSystem, QgsLineSymbol, Qgis)
from qgis.PyQt.QtCore import QSize
from qgis.PyQt.QtGui import QColor

surface = QgsRasterLayer(surfaces["IDW"], "IDW")
z = gdal.Open(surfaces["IDW"]).ReadAsArray()
low, high = float(z.min()), float(z.max())
ramp = QgsColorRampShader(low, high)
ramp.setColorRampType(QgsColorRampShader.Type.Interpolated)
ramp.setColorRampItemList([QgsColorRampShader.ColorRampItem(low, QColor("#1f4f8f"), f"{low:.2f}"),
                           QgsColorRampShader.ColorRampItem(high, QColor("#e6eef8"), f"{high:.2f}")])
shader = QgsRasterShader()
shader.setRasterShaderFunction(ramp)
surface.setRenderer(QgsSingleBandPseudoColorRenderer(surface.dataProvider(), 1, shader))
contours = processing.run("gdal:contour", {"INPUT": surfaces["IDW"], "BAND": 1, "INTERVAL": 0.1,
                                            "FIELD_NAME": "Level", "OUTPUT": os.path.join(out, "contours.gpkg")})
contours = QgsVectorLayer(contours["OUTPUT"], "Contours", "ogr")
contours.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple({"color": "255,255,255", "width": "0.3"})))
level = QgsPalLayerSettings()
level.isExpression = True
level.fieldName = 'format_number("Level", 1)'
level.placement = Qgis.LabelPlacement.Line
small = QgsTextFormat()
small.setSize(8)
small.setColor(QColor("white"))
level.setFormat(small)
contours.setLabeling(QgsVectorLayerSimpleLabeling(level))
contours.setLabelsEnabled(True)
raft = QgsVectorLayer(os.path.join(out, "raft.gpkg"), "Raft", "ogr")
raft.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple(
    {"color": "0,0,0,0", "outline_color": "31,31,31", "outline_width": "0.6"})))
tops.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple(
    {"name": "circle", "color": "236,70,71", "outline_color": "255,255,255", "size": "4"})))
labels = QgsPalLayerSettings()
labels.isExpression = True
labels.fieldName = """"Name" || '  ' || format_number("Top", 2)"""
text = QgsTextFormat()
text.setSize(10)
labels.setFormat(text)
tops.setLabeling(QgsVectorLayerSimpleLabeling(labels))
tops.setLabelsEnabled(True)
view = tops.extent()
view.combineExtentWith(raft.extent())
view.grow(8)
settings = QgsMapSettings()
settings.setLayers([tops, raft, contours, surface])
settings.setDestinationCrs(QgsCoordinateReferenceSystem("EPSG:25832"))
settings.setExtent(view)
settings.setOutputSize(QSize(1600, 700))
settings.setBackgroundColor(QColor("white"))
job = QgsMapRendererParallelJob(settings)
job.start()
job.waitForFinished()
job.renderedImage().save(os.path.join(out, "gravel-idw.png"))
print("drew", os.path.join(out, "gravel-idw.png"), f"surface {low:+.2f} to {high:+.2f}")
app.exitQgis()
