"""Resolve inheritance explicitly. The saved plan expands every bilateral chain and slot."""
from copy import deepcopy
import math
import re
from .io_core import read, require


def merge(parent, delta):
    out = deepcopy(parent)
    for k,v in delta.items():
        out[k] = merge(out[k],v) if isinstance(v,dict) and isinstance(out.get(k),dict) else deepcopy(v)
    return out


def resolve(card, variant):
    require(card["schema"]==1 and variant in card["variants"], "family or variant")
    require(re.fullmatch("[a-z][a-z0-9_]{0,40}",variant), "variant name")
    config = merge(card["common"], card["variants"][variant])
    config.update(key=variant, family=card["family"], adapter=card["adapter"])
    require(config["axes"]=={"up":"+Z","forward":"-Y","right":"-X","length":"m","angle":"deg",
                            "path":"parent_once"}, "axes or route ownership")
    rate = config["rate"]
    require(type(rate["bake"]) is int and 24<=rate["bake"]<=120 and
            type(rate["measure"]) is int and rate["measure"]%rate["bake"]==0 and
            2<=rate["measure"]//rate["bake"]<=10, "sample rates")
    require(all(math.isfinite(x) and x>0 for x in config["size"].values()), "invalid measure")
    require(all(math.isfinite(x) and x>0 for x in config["limits"].values()), "invalid tolerance")
    config["protect"] += config.pop("protected")
    require(config["adapter"]=="forearm","unsupported body adapter")
    tool=config["tool"]
    expected={"wedge":("Strike",{"single_wedge","blunt_edge"}),"bowl":("Lift",{"two_tusks","deep_scoop"})}
    require(tool["type"] in expected and config["action"]["clip"]==expected[tool["type"]][0],
            "unsupported anatomy or action")
    require(expected[tool["type"]][1].issubset(config["protect"]),"missing tool protection")
    require(sorted(config["contacts"].values())==[0,0,1,1] and set(config["contacts"])=={"L1","L2","R1","R2"},
            "forearm requires four independent contacts")
    require(all(config["contacts"]["R"+i]!=config["contacts"]["L"+i] for i in ("1","2"))
            and config["contacts"]["R1"]!=config["contacts"]["R2"],"diagonal support")
    require(config["look"]["side"] in (1024,2048,4096),"atlas dimensions")
    require(len(config["tool"]["edge"])==3 and tool["bone"]=="wedge","tool anchor")
    act = config["action"]
    require(act["clip"] not in config["clips"] and
            all(0<k<act["frames"] for k in act["events"].values()), "unique action")
    config["clips"][act["clip"]] = [act["frames"],"ready","rest"]
    for clip, (n,from_state,to_state) in config["clips"].items():
        require(re.fullmatch("[A-Za-z][A-Za-z0-9_]{1,39}",clip) and type(n) is int and 2<=n<=1200, "clip")
        require(any(f==to_state for _,f,t in config["clips"].values()) and
                any(t==from_state for _,f,t in config["clips"].values()), "unreachable state")
    return config


def joins(clips):
    return [[a,b] for a,x in clips.items() for b,y in clips.items() if x["to"]==y["from"]]
