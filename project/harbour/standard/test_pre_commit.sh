#!/bin/sh
# Two layouts: the project at the top (Chapter 57), and the example files' layout with hooksPath (Chapter 90).
# Run: sh project/harbour/standard/test_pre_commit.sh   (needs git, IfcOpenShell, IfcTester; works in /tmp/hookrepo)
H=$(cd "$(dirname "$0")/.." && pwd); T=$(cd "$H/../tools/hooks" && pwd)
GOOD=$H/ARC-17-issue.ifc; BAD=$H/ARC-09-warehouse-phases.ifc
t(){ if git commit -qm "$1" >/tmp/out.txt 2>&1; then r=pass; else r=fail; fi; [ "$r" = "$2" ] && ok=OK || ok=WRONG; echo "$ok $1: $r (expected $2)  $(tail -1 /tmp/out.txt)"; }
setup(){ # $1 = prefix ("" or project/harbour/)
  R=/tmp/hookrepo; rm -rf $R; mkdir -p $R; cd $R; git init -q; git config user.email t@t; git config user.name t
  git config core.ignorecase false
  mkdir -p "$1issue" "$1standard" "$1ids"
  cp $H/standard/check_issue.py "$1standard/"; cp $H/standard/pre-commit "$1standard/"; cp $H/issue-checks.json "./$1"; cp $H/ids/RHQ-EIR-design.ids "$1ids/"
  git add -A; git commit -qm base --no-verify; }
echo "== Chapter 57 layout, .git/hooks"
setup ""; cp standard/pre-commit .git/hooks/pre-commit; chmod +x .git/hooks/pre-commit
N="issue/RHQ-KMU-ZZ-ZZ-M3-ARC-0001.ifc"
cp $GOOD "$N"; git add "$N"; cp $BAD "$N"; t "valid staged, bad on disk" pass
cp $BAD "$N"; git add "$N"; cp $GOOD "$N"; t "bad staged, valid on disk" fail
cp $GOOD "$N"; git add "$N"; git commit -qm fix --no-verify
mkdir -p "issue/north wing"; cp $BAD "issue/north wing/RHQ-KMU-ZZ-ZZ-M3-ARC-0002.ifc"; git add issue; t "nested, space, bad" fail
git rm -q --cached -r "issue/north wing"; rm -rf "issue/north wing"
cp $BAD issue/other.IFC; git add issue/other.IFC; t "upper-case .IFC staged" fail
git rm -q --cached issue/other.IFC; rm issue/other.IFC
git mv "$N" issue/RHQ-KMU-ZZ-ZZ-M3-ARC-0001.ifx; t "renamed to another suffix" fail
git reset -q --hard
git mv "$N" issue/RHQ-KMU-ZZ-ZZ-M3-ARC-0003.ifc; t "rename of a valid model" pass
git rm -q issue/RHQ-KMU-ZZ-ZZ-M3-ARC-0003.ifc; t "deletion" fail
git reset -q --hard
echo '{oops' > issue-checks.json; git add issue-checks.json; t "malformed policy" fail
git reset -q --hard
echo "== Example files' layout, core.hooksPath with both hooks"
setup "project/harbour/"; mkdir -p project/tools/hooks; cp $T/pre-commit $T/pre-push project/tools/hooks/; chmod +x project/tools/hooks/*; git add -A; git commit -qm hooks --no-verify
git config core.hooksPath project/tools/hooks
N="project/harbour/issue/RHQ-KMU-ZZ-ZZ-M3-ARC-0001.ifc"
cp $BAD "$N"; git add "$N"; t "bad model, hooksPath set" fail
cp $GOOD "$N"; git add "$N"; t "valid model, hooksPath set" pass
cp $BAD project/harbour/issue/x.IFC; git add project/harbour/issue; t "upper-case .IFC, hooksPath set" fail
git rm -q --cached project/harbour/issue/x.IFC; rm project/harbour/issue/x.IFC
echo '{oops' > project/harbour/issue-checks.json; git add project/harbour/issue-checks.json; t "rules-only change, broken policy" fail
git reset -q --hard
git commit -q --allow-empty -m "empty, hooks run" && echo "OK empty commit passes"
test -x project/tools/hooks/pre-push && echo "OK pre-push present beside pre-commit"
