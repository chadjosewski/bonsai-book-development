A correction to the issue text: `ExtractElements` with `IfcElement, location="<storey>"` keeps the parts of
aggregates and the openings, but not the `IfcRelFillsElement` and `IfcRelConnectsPathElements` between the
elements it copies, so it isn't free of losses either. Reported as #<issue>, with a fix in #<pr>. A rewrite of
`SplitByBuildingStorey` on top of `ExtractElements` would want that fix first.
