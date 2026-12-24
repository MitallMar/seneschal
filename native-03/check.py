from itertools import product
from pathlib import Path
import sys
MAX = 2**32 - 1

def cases():
    edges = [0, 1, 2, 99, 100, 101, 2**31 - 1, 2**31, MAX - 1, MAX]
    yield from product(edges, repeat=3)
    x = 42
    for _ in range(100000):
        tri = []
        for _ in range(3):
            x = (1664525 * x + 1013904223) % 2**32
            tri.append(x)
        yield tuple(tri)

def verify(filename):
    failures = accepted = count = 0
    lines = Path(filename).read_text(encoding="ascii").splitlines()
    for (a, b, n), row in zip(cases(), lines, strict=True):
        count += 1
        left, right, ok = row.split()
        allowed = (a - n >= 0 and b + n <= MAX)
        accepted += allowed
        target = (a - n, b + n, "true") if allowed else (a, b, "false")
        if (int(left), int(right), ok) != target or int(left) + int(right) != a + b:
            if failures == 0:
                print("first mismatch", (a,b,n), "expected", target, "got", row)
            failures += 1
    print(filename, count, "allowed", accepted, "rejected", count-accepted, "errors", failures)
    return failures

if __name__ == "__main__":
    sys.exit(int(any(verify(f) for f in sys.argv[1:])))
