**ifcpatch: ExtractElements, keep fills and path connections between extracted elements**

`append_asset` copies an element with what it depends on, including its openings, but not its relationships
to other elements. So `ExtractElements` drops `IfcRelFillsElement` (a window or door no longer fills its
opening) and `IfcRelConnectsPathElements` (walls lose their joins) even when both ends are extracted. Fixes #<issue>.

After the spatial tree is created, the recipe now copies each fill and path connection whose two ends are both
in the new file, keeping the relationship's GlobalId, and the connection geometry if there is one.
Relationships with an end that wasn't extracted are left out, as before.

Tested on a model's storey (`IfcElement, location="Level 1"`):

| | Before | After |
| --- | --- | --- |
| `IfcRelFillsElement` | 0 of 17 | 17 of 17 |
| `IfcRelConnectsPathElements` | 0 of 7 | 7 of 7 |
| Schema errors | 0 | 0 |

Three tests in `test/test_ExtractElements.py`, run for IFC4 and IFC2X3: a fill kept when the wall and window
are both extracted, no fill when only the wall is, and a path connection kept between two extracted walls but
not to an element left out. They fail before the change and pass after; the other tests are unchanged.

Written with the assistance of an AI coding tool; the commit body says so too.
