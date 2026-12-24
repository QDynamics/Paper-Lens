"""Recompute all shared-budget experiments, without loading manuscripts or a detector."""
import argparse
import json
from shared_math import analyze, DRAWS
from shared_inputs import HERE, panels, sources, paired_codes, BUDGETS
from cutoff_inputs import read

REPORT = HERE / "shared-budget.json"
CRITERIA = {
    "introduction": (("idm-edit-introduction120","aig-edit-introduction120","aig-mixed-introduction120"),
                     ("idm-quant-introduction120",)),
    "abstract": (("idm-edit-abstract0","abstract/quantum/test/polish"), ("abstract/quantum/later/polish",)),
    "figure": (("figure/all","figure/cue"), ()),
}


def gate(row, negative_only=False):
    count = row["results"]["p05"]["counts"]
    shared = count.get("shared")
    if not shared:
        return {"assessed":False}
    outcome = {"assessed":True,"withinBudget":20*shared["reference"]["count"]<=row["originals"]}
    if not negative_only:
        for method in ("D","L"):
            change = shared["delta"]["finite"+method]["variant"]
            point = row["ranking"]["delta"]["raw"+method]["at05"][0]
            outcome["gainAtLeastThree"+method] = 100*(change["gain"]-change["loss"]) >= 3*row["variants"]
            outcome["pairedLowerPositive"+method] = change["recalibrated"][0] > 0
            outcome["matchedPointHigher"+method] = point > 0
    return outcome


def decide(records):
    verdicts = {}
    for cohort, (main, check) in CRITERIA.items():
        detail = {k:gate(records[k], k in check) for k in main+check}
        verdicts[cohort] = dict(necessaryConditions=all(all(row.values()) for row in detail.values()),
                                full=list(main),negativeOnly=list(check),criteria=detail)
    return verdicts


def recompute(record=False):
    old = None if record else read(REPORT)
    rows = {}
    for meta, cal, h, v, original in panels():
        name = meta["name"]
        obj = analyze(meta,cal,h,v,original)
        for i, b in enumerate(BUDGETS):
            data = obj["results"][b]
            for key, method in [("published","publishedEither"), ("shared","shared")]:
                if data["thresholds"][key] is None:
                    assert method not in data["counts"]
                    continue
                grid = paired_codes(h,v,data["thresholds"][key])
                data.setdefault("pairedGrids", {})[key] = grid.tolist()
                c = data["counts"][method]
                assert c["reference"]["count"] == int(grid[1:,:].sum())
                assert c["variant"]["count"] == int(grid[:,1:].sum())
                assert int(grid.sum()) == len(h)
        if old is not None:
            assert old["groups"][name] == obj, name
        rows[name] = obj
        print(name,meta["originals"],"paired",flush=True)
    out = dict(schema="paper-lens-shared-budget/1", bootstrap=DRAWS, methods=sources(),
               channels=["desklib","luca"], gridRows="reference",gridColumns="variant",
               categories=["belowBoth","lucaOnly","desklibOnly","both"],criteria=decide(rows),groups=rows)
    if not record:
        assert old == out
    else:
        payload = json.dumps(out,allow_nan=False,ensure_ascii=False,indent=1)+"\n"
        with REPORT.open("x",encoding="utf8",newline="\n") as f:
            f.write(payload)
    print("Verified",len(rows),"groups", {k:r["necessaryConditions"] for k,r in out["criteria"].items()})


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record",action="store_true",help="Create a new file. By default verify the archived results.")
    if not __debug__:
        p.error("Run with assertions.")
    recompute(p.parse_args().record)
