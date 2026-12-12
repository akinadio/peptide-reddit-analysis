"""Step 8 — model agreement -> <run>/validation.json (<run> = config.RUN_DIR).

    python 08_validation.py agreement   # model agreement, omissions and adjudication (no API calls)

agreement: for every compared field, agreement between GPT-4o-mini and Gemini 2.5 Flash-Lite over all records
  extracted by both models (both empty counts as agreement) and over records where at least one model returned a
  value; the share of disagreements that are omissions (one model returned a value, the other none); and, from the
  consensus, how many disputed fields were resolved by majority and how many had no majority.
"""
import json, sys
import config as C
from definitions import norm

OUT = C.VALIDATION
update = lambda k, v: OUT.write_text(json.dumps((json.loads(OUT.read_text()) if OUT.exists() else {}) | {k: v}, indent=1))


def agreement():
    prim = {}
    for p in C.PRIMARY_DIR.glob("*.json"):
        try: prim[p.stem] = json.loads(p.read_text())
        except Exception: pass
    gem = {r["key"]: r["data"] for f in sorted(C.GEMINI_DIR.glob("*.jsonl")) for r in map(json.loads, open(f)) if r.get("data")}
    both = prim.keys() & gem.keys()
    per, dis, omit = {}, 0, 0
    for f in C.COMPARE_FIELDS:
        n = agree = n_any = agree_any = 0
        for rid in both:
            a, b = norm(f, prim[rid].get(f)), norm(f, gem[rid].get(f))
            n += 1; agree += a == b
            if a or b:
                n_any += 1; agree_any += a == b
            if a != b:
                dis += 1; omit += (a == "") != (b == "")
        per[f] = {"records": n, "agreement_pct": round(agree / n * 100, 1) if n else None,
                  "records_with_a_value": n_any, "agreement_when_a_value_pct": round(agree_any / n_any * 100, 1) if n_any else None}
    cons = [json.loads(l) for l in open(C.CONSENSUS)]
    res = {"records_extracted_by_both": len(both), "fields": per,
           "agreement_range_pct": [min(v["agreement_pct"] for v in per.values() if v["agreement_pct"] is not None),
                                   max(v["agreement_pct"] for v in per.values() if v["agreement_pct"] is not None)],
           "disagreements": dis, "omission_share_pct": round(omit / dis * 100, 1) if dis else None,
           "fields_without_majority": sum(len(r.get("no_majority", [])) for r in cons)}
    update("model_agreement", res); print(json.dumps({k: v for k, v in res.items() if k != "fields"}, indent=1))


if __name__ == "__main__":
    {"agreement": agreement}[sys.argv[1]]()
