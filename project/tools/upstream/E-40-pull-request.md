**ifcpatch: SplitByBuildingStorey, write the temporary copy after closing it (Windows)**

`patch()` creates a `tempfile.NamedTemporaryFile(delete=False)` and writes the model to its path while the
handle is still open. On Windows that fails (*could not replace the existing file*), and since there's no
`finally`, the temporary file is left behind. On Linux and macOS it works.

This change creates the file with `mkstemp()`, closes the handle, writes, splits, and removes the
temporary file in a `finally`. The splitting loop moves unchanged into a `split()` method, so the diff
doesn't re-indent it. Nothing else changes: the files written, their names and their contents are the same.

Tested with the recipe as installed and with the change, on a model of 1,110 elements in ten storeys:

| | Linux | Windows |
| --- | --- | --- |
| Before | passes | `RuntimeError`, one temporary file left |
| After | passes | passes, no temporary file left |

It adds one test beside #9141's in `test/test_SplitByBuildingStorey.py`: after a split, no new `.ifc` is
left in the temporary folder. Before this change it fails on Windows only.

Written with the assistance of an AI coding tool; the commit body says so too.
