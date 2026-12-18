"""Is the model's georeferencing right? Check it against the projection itself (Chapter 97).

    python check_georef.py ARC-28-sustainability.ifc

Licence: GPL-3.0-or-later.
"""
import sys

import pyproj

import ifcopenshell
import ifcopenshell.util.geolocation as G

model = ifcopenshell.open(sys.argv[1])
conversion = model.by_type("IfcMapConversion")[0]
crs = conversion.TargetCRS.Name
e, n, h = G.auto_xyz2enh(model, 0.0, 0.0, 0.0)
lon, lat = pyproj.Transformer.from_crs(crs, "EPSG:4326", always_xy=True).transform(e, n)
factors = pyproj.Proj(crs).get_factors(lon, lat)
grid, true = G.get_grid_north(model), G.get_true_north(model)
print(f"Project origin: {e:.2f} E, {n:.2f} N, {h:.2f} m in {crs}; {lat:.6f}° N, {lon:.6f}° E")
print(f"Grid north {grid:.2f}° and true north {true:.2f}° from the project's +y: they differ by {grid - true:.2f}°")
print(f"The projection's meridian convergence there: {factors.meridian_convergence:.2f}°")
print(f"Scale factor there: {factors.meridional_scale:.6f}; the model's map conversion: {conversion.Scale or 1.0}")
print(f"Over 100 m, the two differ by {abs(1 - factors.meridional_scale / (conversion.Scale or 1.0)) * 100_000:.0f} mm")
