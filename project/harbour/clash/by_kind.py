import json
import re
import sys
from collections import Counter

def kind(name):
    """'04.13 underfloor heating loop' and 'Apartment soil stack 05' -> the kind of element."""
    return " ".join(w for w in (name or "?").split() if not re.fullmatch(r"[\d./\-]+[a-z]?|[A-Z]?-?\d+[\d.]*", w))

for path in sys.argv[1:]:
    counts = Counter()
    for clash_set in json.load(open(path)):
        for c in clash_set["clashes"].values():
            counts[(clash_set["name"], *sorted((kind(c["a_name"]), kind(c["b_name"]))))] += 1
    print(f"{path}: {sum(counts.values())} clashes in {len(counts)} kinds")
    for (name, a, b), n in counts.most_common():
        print(f"  {n:>4}  {name:<10} {a} / {b}")
