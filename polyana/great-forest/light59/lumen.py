from batch import ready, paired, time
import sys

for tag in sys.argv[1:]:
    ready()
    m = tag[-1]
    assert tag.startswith("l500") and m in "QRST"
    order = ",".join(m + str(v) for v in (0, 1, 2, 2, 1, 0)) + ",A0"
    paired(tag, order, True)
    time.sleep(3)
ready()
