**ifcpatch SplitByBuildingStorey: split files lose aggregate parts and openings, and keep relationships to them**

The recipe keeps an element only if it is *directly* contained in the storey (`ContainedInStructure`).
Parts of aggregates (an `IfcCurtainWall`'s members and plates, an `IfcRamp`'s flights) and
`IfcOpeningElement`s aren't contained directly, so they are removed, but the `IfcRelVoidsElement` and
`IfcRelFillsElement` that refer to the openings stay, pointing at nothing. Walls in the split files lose
their openings, and geometry fails on them (*Requested type <instance> does not match actual type <null>*).

On a model of 1,110 elements in ten storeys, across the split files:

- 429 parts of aggregates missing (curtain wall members and panels, ramp flights, stair flights);
- 164 openings missing;
- 305 voids and fills relationships left with an empty side.

`ExtractElements` with `IfcElement, location="<storey>"` keeps all of them, with no dangling relationships,
so a fix could build on its approach. Issue #4721 noted the recipe's code is old and could be rewritten;
this may be a reason to.

Found while testing a separate fix (Windows temporary file). Prepared with the assistance of an AI coding tool.
