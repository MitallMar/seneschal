from pathlib import Path
w=Path(__file__).parent
def adapt(name,*pairs):
    p=w/name
    s=p.read_text(encoding="utf-8-sig")
    for a,b in pairs:
        assert a in s,a
        s=s.replace(a,b)
    p.write_text(s,encoding="utf-8")
adapt('mcp.py',('Anna_Fit01','Anna_FitW'),('UE59_Chin01B','UE59_FigureW'),("('Wardrobe',['OutfitC'])","('Anna',['Figure/ABP_Anna_T']),('Wardrobe',['OutfitC'])"))
adapt('node.py',('/Game/MetaHumans/Common/Body/ABP_Body_PostProcess','/Game/Anna/Figure/ABP_Anna_T'))
adapt('cloth02/material.py',('UE59_Chin01B','UE59_FigureW'))
adapt('install.py',(",('Body',body.get_skinned_asset())",""))
adapt('motion2.py',('for mesh in (body, coat):','for mesh in (coat,):'),('name=name,','name=name, form=[body.get_post_process_instance().get_curve_value(n) for n in ("AnnaFormW","AnnaFormV")],'),('for key in corrections:', 'for key in list(map(str,coat.get_skinned_asset().get_all_morph_target_names())):\n            if key.startswith("CutW"):coat.set_morph_target(key,0)\n        for key in corrections:'))
