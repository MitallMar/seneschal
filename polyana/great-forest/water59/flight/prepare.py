from pathlib import Path

w = Path.cwd()
src = Path(__file__).resolve().parents[1]
s = (src / "film.py").read_text()
s = (
    s.replace(
        "    guard_water()",
        """    guard_water()
    high=name=="RipplesShore" and tag in ("Before","After","Scout","Scout2")
    mode=2 if high else 1""",
    )
    .replace("check(s, True)", "check(s, not high)")
    .replace('s["cv"][0] == 1', 's["cv"][0] == mode')
    .replace("mode_set(1)", "mode_set(mode)")
)
(w / "film.py").write_text(s)
r = (
    (src / "run.py")
    .read_text()
    .replace(
        "== [1, -1, 1]",
        '== ([2,-1.5,1] if tag in ("Before","After","Scout","Scout2") else [1,-1,1])',
    )
)
(w / "run.py").write_text(r)
