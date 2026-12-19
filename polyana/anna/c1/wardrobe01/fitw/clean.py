"""Adapt the captured camera track only. No corrective lab node, no manual attachment."""
from pathlib import Path
w=Path(__file__).parent
s=(w/'motion2.py').read_text()
s=s[:s.index('        for mesh in (coat,):')]+s[s.index('        yield from wait(85)'):]
s=s[:s.index('        if name.endswith("front")')]+s[s.index('        rows.append(data)'):]
s=s.replace('coat.set_leader_pose_component(body, True, False)','yield from wait(6)')
s=s.replace('active=list(u.AnnaLabLibrary.sample_face(face)),','').replace('actual=[list(u.AnnaLabLibrary.sample_face(c)) for c in (body, coat)],','')
s=s.replace('            drape()','            assert coat.leader_pose_component==body')
s=s.replace('        console("anna.Shape " + str(mode))','').replace('    console("anna.Shape 0")','')
s=s.replace('            (0, "front", 427, 591),','''            (0, "front", 427, 591),
            (0, "fit", 280, 626),
            (-38, "cut", 267, 626),
            (-90, "profile", 240, 623),
            (144, "backfit", 260, 621),''')
s=s.replace('    if probe:', '    assert coat.get_material(0).get_name()=="M_TravelWeave" and body.get_material(0).get_name()=="M_Sleeves"\n    if probe:')
(w/'final/review.py').write_text('''probe=None
configs=[(0,"T",1,0)]
corrections=["Fitv10"]
run="review01"
pilot=False
assert not hasattr(u,'AnnaLabLibrary')
'''+s,encoding='utf-8')
