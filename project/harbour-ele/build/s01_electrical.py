"""ELE, step 1: Elektroplan KA's electrical model, design stage, as exported (BRIEF.md § 6, § 7, § 11).

The main switchboard in B1, a distribution board per floor in each core, cable trays along the
corridor bay, LED panels in the offices and downlights in the apartments. Exported carelessly, as
the planted problem asks: the boards are IfcBuildingElementProxy with an ObjectType instead of
IfcElectricDistributionBoard; the light fittings' types are duplicated, one identical copy per
storey; and every fitting of a storey shares one property set instead of having its own.
Chapter 67 patches it.

Licence: GPL-3.0-or-later.
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "harbour" / "build"))

import ifcopenshell
import ifcopenshell.api.pset
import ifcopenshell.api.root

import consult as C
import definitions as D

CHECKPOINT = "ELE-01-electrical"


def build(model=None):
    model = C.new_model("Rheinhafen Quarter, Karlsruhe: electrical (Elektroplan KA)")
    tray = C.element_type(model, "IfcCableCarrierSegmentType", "CT-300x60", "CABLETRAYSEGMENT")
    storeys = {s.name: s for s in D.STOREYS_A}

    def proxy(container, centre, size, name):
        element = C.box(model, "IfcBuildingElementProxy", None, container, centre, size, name)
        element.ObjectType = "Distribution board"
        return element

    proxy(C.storey(model, "B1"), (12.0, 28.0, storeys["B1"].elevation), (2.4, 0.6, 2.0), "MSB main switchboard")
    for spec in D.STOREYS_A[1:7]:                                   # ground floor to level 5
        container = C.storey(model, spec.name)
        for core, x in (("west", 10.0), ("east", 34.0)):
            proxy(container, (x, 11.2, spec.elevation), (0.8, 0.25, 1.2), f"{spec.name} DB {core}")
        above = D.STOREYS_A[D.STOREYS_A.index(spec) + 1].elevation
        z = above - 0.25 - 0.15
        C.segment(model, "IfcCableCarrierSegment", tray, container, (8.0, 9.4, z), (46.0, 9.4, z), (0.3, 0.06),
                  f"{spec.name} cable tray")

        # A light fitting type per storey, identical each time: the careless export.
        if spec.use.startswith(("Offices", "Apartments")):
            fitting = ifcopenshell.api.root.create_entity(model, ifc_class="IfcLightFixtureType",
                                                          name="LED panel 600", predefined_type="DIRECTIONSOURCE")
            fittings = []
            spots = [(x, y) for x in range(18, 46, 4) for y in (3.0, 13.5)] if spec.use.startswith("Offices") else \
                    [(x, y) for x in range(2, 46, 4) for y in (3.0, 13.5)]
            for i, (x, y) in enumerate(spots, start=1):
                fittings.append(C.box(model, "IfcLightFixture", fitting, container, (x, y, z - 0.3), (0.6, 0.6, 0.05),
                                      f"{spec.name} luminaire {i}"))
            # One property set shared by all the storey's fittings.
            pset = ifcopenshell.api.pset.add_pset(model, product=fittings[0], name="Pset_LightFixtureTypeCommon")
            ifcopenshell.api.pset.edit_pset(model, pset=pset, properties={"NumberOfSources": 1, "TotalWattage": 32.0})
            rel = next(r for r in pset.DefinesOccurrence)
            rel.RelatedObjects = fittings
    return model
