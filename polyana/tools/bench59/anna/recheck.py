from measure import *
import stats

assert stage == "stride"
assert "WalkStable" in (r / "stable.dsl").read_text()
measure("recheck")
stats.r = r
stats.metrics("recheck")
