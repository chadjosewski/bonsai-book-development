**ifcpatch ExtractElements: windows and doors lose their fills, walls their path connections**

`ExtractElements` copies each element a query finds with `append_asset`, which brings the element's openings
(`HasOpenings`) but not its relationships to other elements. When the query finds a wall and the window in it,
both come across, and the wall keeps its opening, but the `IfcRelFillsElement` between the opening and the
window doesn't: the window no longer fills anything. The same goes for `IfcRelConnectsPathElements` between
two extracted walls. The output validates, so nothing warns.

On a model's storey extracted with `IfcElement, location="Level 1"` (IfcOpenShell 0.9.0.post1, same code on
main today):

| | Source, between elements of the storey | Extracted |
| --- | --- | --- |
| `IfcRelFillsElement` | 17 | 0 |
| `IfcRelConnectsPathElements` | 7 | 0 |

Aggregate parts and openings are kept correctly (49 members and 44 plates of a curtain wall, 22 openings),
so this is a narrower gap than #10580.

A fix is to copy, after extraction, each fill and path connection whose two ends were both extracted, keeping
its GlobalId. A pull request with tests follows.

Prepared with the assistance of an AI coding tool.
