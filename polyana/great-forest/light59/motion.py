"""Два совпадающих маршрута, временные параметры только в Play."""

from batch import ready, paired, time
import sys

if __name__ == "__main__":
    for tag in sys.argv[1:]:
        assert tag.startswith("m") and tag[-1] in "OABQRST"
        ready()
        paired(tag, ",".join(tag[-1] + str(v) for v in range(3)), True)
        time.sleep(3)
    ready()
