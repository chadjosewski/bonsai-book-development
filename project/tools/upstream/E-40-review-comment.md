Thanks for adding the recipe's first tests. One thing they will meet on Windows, unrelated to this change:
`patch()` writes the model to a `NamedTemporaryFile` while its handle is still open, and on Windows
`file.write()` then fails with *could not replace the existing file*:

```text
win32, IfcOpenShell 0.9.0.post1, unfixed: FAIL: raised RuntimeError: Failed to write to path:
'C:\Users\…\AppData\Local\Temp\tmpxw_8fi7g.ifc', could not replace the existing file.; left 1 temporary file(s) behind
```

So `test_run_with_default_output_dir` and its sibling should fail on a Windows runner. The fix is small
(`mkstemp`, close the handle, write, and unlink in a `finally`). I'd rather not compete with this PR: happy
to send it as a follow-up once this is merged, or you're welcome to fold it in here.

This comment, and the test behind it, were prepared with the assistance of an AI coding tool.
