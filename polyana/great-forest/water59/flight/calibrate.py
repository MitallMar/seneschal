"""One stepped calibration in PIE, fixed tests use probes.py directly."""

from pathlib import Path
import cv2, numpy as np, sys, json

if len(sys.argv) == 1:
    f = Path("film.py")
    s = f.read_text()
    assert 'tag=="Meter"' not in s
    ix = s.index('            if tag.startswith("Lock")')
    end = s.index('            current["values"]', ix)
    fragment = s[s.index("                cam_actor,=", ix) : end]
    pos = s.index('        assert current["id"]')
    s = (
        s[:pos]
        + """        if tag=="Meter":
            ev=-2-min(7,max(0,int((g.get_time_seconds(world)-2.7)*30/16)))
            if current.get("ev")!=ev:
"""
        + fragment
        + s[pos:]
    )
    f.write_text(s)
else:

    def reference(tag):
        return np.array(
            [
                cv2.cvtColor(cv2.imread(str(f)), cv2.COLOR_BGR2GRAY)[
                    40:280, 370:504
                ].mean()
                for f in sorted(Path(tag).glob("Water.*.png"))
            ]
        )

    y = reference("Meter")
    med = np.median(y.reshape(8, 16)[:, 9:14], 1)
    target = np.median(reference("Low")[-30:])
    print("fixed -2 to -9", med, "target", target)
    assert np.all(np.diff(med) > 0) and med[0] < target < med[-1]
    print("Lockm" + str(round(np.interp(target, med, np.arange(2, 10)) * 100)))
