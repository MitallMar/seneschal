"""Поиск семян с разницей между манерами игры. Баланс не меняется."""
import argparse
import json
from pathlib import Path
import subprocess
import optuna

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("game", type=Path)
parser.add_argument("--trials", default=6, type=int, choices=range(1, 101), metavar="N")
args = parser.parse_args()


def measure(trial):
    seed = trial.suggest_int("seed", 0, 9999)
    rows = json.loads(subprocess.check_output(
        ["node", str(Path(__file__).with_name("game.mjs")), str(args.game.resolve()), "sample", str(seed)],
        timeout=120))
    trial.set_user_attr("month3", rows)
    return tuple(max(x[k] for x in rows) - min(x[k] for x in rows) for k in ("households", "silver"))


study = optuna.create_study(directions=["maximize", "maximize"],
                            sampler=optuna.samplers.NSGAIISampler(seed=1312, population_size=4))
study.optimize(measure, n_trials=args.trials, n_jobs=1)
print(json.dumps([{"world": "lab-" + str(t.params["seed"]), "spread": t.values,
                   "month3": t.user_attrs["month3"]} for t in study.best_trials]))
