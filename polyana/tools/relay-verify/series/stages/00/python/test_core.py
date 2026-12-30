import verify as v
def test_cost_first_start():
    assert v.step(v.ROOT, "S1","fixed").a==1
def test_proof_binding():
    state=v.State(v=2,a=2,t=1,e=1)
    assert v.submit(state, 2,1,"fixed")=="unverified_proof"
    assert state.a==2
def test_pending_review():
    assert v.State(t=1,e=1).reviewable()==1
def test_core_exhaustive():
    assert v.report().endswith("PASS\n")
def test_core_guards():
    assert v.probes()[-1].endswith("OK")

def test_all_reachable_policies():
    from driver import graph
    assert graph()[1].startswith('GRAPH ')
