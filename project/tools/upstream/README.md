# Upstream drafts

Fixes and reports prepared for IfcOpenShell, tested here. Chapter 92 walks through them. Nothing in this folder
is posted without the author's say-so. Sent on 17 December 2026: the review comment on #9141, and the E-41 issue,
#10580. The pull request waits for #9141.

| File | What |
| --- | --- |
| `E-40.diff` | The fix for SplitByBuildingStorey's temporary file on Windows (errata E-40) |
| `check_e40.py` | Applies the diff in memory and tests the recipe, fixed or as installed, on any platform |
| `E-40-review-comment.md` | A comment for pull request #9141, whose new tests will meet E-40 on Windows |
| `E-40-pull-request.md` | The pull request's description, for after #9141 is settled |
| `E-41-issue.md` | An issue: the split files lose aggregate parts and openings (errata E-41) |

Licence: GPL-3.0-or-later, except `E-40.diff`, which is offered to IfcOpenShell under its LGPL-3.0-or-later.
