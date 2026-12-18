"""Tests for airflow.py on small made-up networks: python test_airflow.py

Each builds a terminal, a duct and a riser, joined by ports, then breaks one thing.
Licence: GPL-3.0-or-later.
"""
import ifcopenshell
import ifcopenshell.api
import ifcopenshell.util.element
import ifcopenshell.util.system as S

import airflow


def network(q=250 / 3600, riser_name="Supply riser", duct_type="SD-RECT-500x300"):
    model = ifcopenshell.api.run("project.create_file", version="IFC4")
    ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcProject")
    kinds = {}

    def element(cls, name, kind):
        e = ifcopenshell.api.run("root.create_entity", model, ifc_class=cls, name=name)
        type_cls = cls + "Type"
        if kind not in kinds:
            kinds[kind] = ifcopenshell.api.run("root.create_entity", model, ifc_class=type_cls, name=kind)
        ifcopenshell.api.run("type.assign_type", model, related_objects=[e], relating_type=kinds[kind])
        return e

    terminal = element("IfcAirTerminal", "Diffuser 1", "AT-DIFF-600")
    duct = element("IfcDuctSegment", "Branch 1", duct_type)
    riser = element("IfcDuctSegment", riser_name, "SD-RECT-800x500")
    if q is not None:
        pset = ifcopenshell.api.run("pset.add_pset", model, product=terminal, name="Pset_AirTerminalOccurrence")
        ifcopenshell.api.run("pset.edit_pset", model, pset=pset, properties={"AirFlowRate": q})

    def join(downstream, upstream_):
        inlet = ifcopenshell.api.run("system.add_port", model, element=downstream)
        outlet = ifcopenshell.api.run("system.add_port", model, element=upstream_)
        ifcopenshell.api.run("system.connect_port", model, port1=inlet, port2=outlet)
        inlet.FlowDirection, outlet.FlowDirection = "SINK", "SOURCE"   # set after: connecting resets them

    join(terminal, duct)
    join(duct, riser)
    return model, terminal, duct, riser, join


def expect_error(model, words):
    try:
        airflow.walk(model)
    except airflow.CheckError as error:
        assert words in str(error), error
        return
    raise AssertionError(f"no error; expected {words!r}")


def test_whole():
    model, terminal, duct, riser, _ = network()
    flow, unknown, ends = airflow.walk(model)
    assert abs(flow[riser] * 3600 - 250) < 1e-9 and not unknown and ends[terminal] == riser


def test_missing_flow_is_unknown():
    model, terminal, duct, riser, _ = network(q=None)
    flow, unknown, _ = airflow.walk(model)
    assert unknown == ["Diffuser 1"] and not flow


def test_zero_flow_is_zero():
    model, terminal, duct, riser, _ = network(q=0.0)
    flow, unknown, _ = airflow.walk(model)
    assert not unknown and flow[riser] == 0.0


def test_negative_flow_stops():
    expect_error(network(q=-0.1)[0], "negative")


def test_loop_stops():
    model, terminal, duct, riser, join = network()
    join(riser, duct)                 # the riser's inlet fed from the duct it feeds: a loop
    expect_error(model, "")            # either a loop or two inlets: it must stop


def test_two_inlets_stop():
    model, terminal, duct, riser, join = network()
    other = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcDuctSegment", name="Other")
    join(duct, other)
    expect_error(model, "inlets")


def test_renamed_riser_keeps_its_limit():
    model, terminal, duct, riser, _ = network(riser_name="SUPPLY RISER 2")
    assert airflow.limit(riser) == airflow.LIMITS["riser"]


def test_unknown_size_stops():
    model, terminal, duct, riser, _ = network(duct_type="DUCT-A")
    try:
        airflow.section(duct)
    except airflow.CheckError:
        return
    raise AssertionError("no error for a duct with no size")


def test_beyond_the_catalogue_is_reported():
    model, terminal, duct, riser, _ = network()
    assert airflow.suggest(duct, 100.0) is None      # 360,000 m³/h: no standard width fits


def type_pset(model, element, **values):
    kind = ifcopenshell.util.element.get_type(element)
    pset = ifcopenshell.api.run("pset.add_pset", model, product=kind, name="Pset_DuctSegmentTypeCommon")
    ifcopenshell.api.run("pset.edit_pset", model, pset=pset, properties=values)


def test_generic_name_uses_properties_height():
    # 800 x 300 at 1.5 m³/s and 5 m/s needs 0.3 m²: at 300 deep, 1000 wide. Never a new depth.
    model, terminal, duct, riser, _ = network(duct_type="Main duct")
    type_pset(model, duct, NominalDiameterOrWidth=0.8, NominalHeight=0.3)
    assert airflow.label(airflow.dimensions(duct)) == "800x300"
    assert airflow.suggest(duct, 1.5) == ("rect", 1.0, 0.3)


def test_matching_name_and_properties():
    model, terminal, duct, riser, _ = network(duct_type="SD-RECT-800x300")
    type_pset(model, duct, NominalDiameterOrWidth=0.8, NominalHeight=0.3)
    assert airflow.suggest(duct, 1.5) == ("rect", 1.0, 0.3)


def test_stale_name_stops():
    model, terminal, duct, riser, _ = network(duct_type="SD-RECT-800x600")
    type_pset(model, duct, NominalDiameterOrWidth=0.8, NominalHeight=0.3)
    try:
        airflow.section(duct)
    except airflow.CheckError as error:
        assert "which is it" in str(error)
        return
    raise AssertionError("no error for a name that contradicts the properties")


def test_no_type_name_stops():
    model, terminal, duct, riser, _ = network(duct_type=None)
    try:
        airflow.section(duct)
    except airflow.CheckError:
        return
    raise AssertionError("no error for a duct with no size")


def test_round_duct_gets_a_diameter():
    model, terminal, duct, riser, _ = network(duct_type="SD-RD-160")
    assert airflow.label(airflow.dimensions(duct)) == "Ø160"
    # 0.2 m³/s at 5 m/s needs 0.04 m²: Ø250 (0.049 m²) is the smallest in the series
    assert airflow.suggest(duct, 0.2) == ("round", 0.25)


if __name__ == "__main__":
    tests = [f for name, f in sorted(globals().items()) if name.startswith("test_")]
    for test in tests:
        test()
        print(f"ok  {test.__name__}")
    print(f"{len(tests)} tests passed")
