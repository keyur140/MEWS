# MEWS: open Migration Early-Warning and Scenario System
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; (2) KP26 Research Lab, London, UK
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: AGPL-3.0-only
"""Plain-language summaries: one for the whole run and one per route.

The local AI drafts them when it is available; the number checker then compares every number, date and
name with the computed facts. One retry is allowed; after a second failure the text is replaced by a
template built only from the facts. Without the AI, the template is used directly. Every summary is saved
with its facts, its source (AI model or template) and the checker's result, and verify.py re-checks them.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from . import audit, numcheck

SYSTEM = ("You write short, plain summaries of statistical results for policy readers. You use only the facts you "
          "are given, copy every number exactly as written, and never add advice, causes or numbers of your own. "
          "Reply with JSON only.")
ASK = """Write {n} short, plain sentences about the result described by these facts.
Copy every number exactly as it appears in the facts. Do not add any other number, name, date, cause or advice.

Facts (JSON):
{facts}

Reply with JSON only, in this form: {{"text": "..."}}"""
RETRY = ("Your text could not be used because it contained {why}. Write it again using only the facts, copying the "
         'numbers exactly. Reply with JSON only: {{"text": "..."}}')


def _r(x, d=0):
    if x is None or not np.isfinite(x):
        return None
    v = round(float(x), d)
    return int(v) if d == 0 else v


def route_facts(corridor: str, cfg, summ: pd.DataFrame, latest: pd.DataFrame, fh: pd.DataFrame) -> dict:
    h0 = cfg["evaluation"]["primary_horizon"]
    c = cfg["corridors"][corridor]
    f = {"route": c["label"], "horizon_months": h0, "interval_level_pct": 80}
    if latest is not None and not latest.empty:
        lr = latest[(latest["corridor"] == corridor) & (latest["h"] == h0)]
        if not lr.empty:
            r = lr.iloc[0]
            f.update({"target_month": f"{pd.Timestamp(r['target_month']):%Y-%m}", "median_forecast": _r(r["q0.5"]),
                      "low_80": _r(r["q0.1"]), "high_80": _r(r["q0.9"])})
    if summ is not None and not summ.empty:
        s = summ[(summ["corridor"] == corridor) & (summ["h"] == h0) & (summ["model"] == cfg["models"]["primary_model"])]
        if not s.empty:
            s = s.iloc[0]
            f.update({"error_change_vs_seasonal_pct": _r(-100 * s["skill_vs_naive"], 1),
                      "coverage80_pct": _r(100 * s["cov80"]), "n_forecasts": int(s["n"])})
    if fh is not None and not fh.empty and corridor in set(fh["corridor"]):
        f["forecastable_horizon_months"] = int(fh.loc[fh["corridor"] == corridor, "forecastable_horizon"].iloc[0])
    return {k: v for k, v in f.items() if v is not None}


def overall_facts(cfg, stage: str, synthetic: bool, summ: pd.DataFrame, hres: dict, n_flags: int) -> dict:
    h0 = cfg["evaluation"]["primary_horizon"]
    v = hres.get("verdicts", {})
    f = {"stage": stage, "horizon_months": h0, "hypotheses_total": len(v),
         "hypotheses_supported": int(sum(1 for x in v.values() if x.get("supported"))),
         "tests_in_family": int(hres.get("family", {}).get("m", 0)), "early_warning_flags": int(n_flags)}
    if summ is not None and not summ.empty:
        s = summ[(summ["h"] == h0) & (summ["model"] == cfg["models"]["primary_model"])]
        f["routes"] = int(s["corridor"].nunique())
        f["routes_better_than_seasonal"] = int((s["skill_vs_naive"] > 0).sum())
    if synthetic:
        f["data"] = "SYNTHETIC test data"
    return f


def template_route(f: dict) -> str:
    out = [f"{f['route']}:"]
    if "median_forecast" in f:
        out.append(f"the central forecast for {f['target_month']} is {f['median_forecast']:,} crossings, with an "
                   f"{f['interval_level_pct']}% range of {f['low_80']:,} to {f['high_80']:,}.")
    if "error_change_vs_seasonal_pct" in f:
        e = f["error_change_vs_seasonal_pct"]
        word = "lower" if e < 0 else "higher" if e > 0 else "no different"
        size = f"{abs(e)}% " if e else ""
        out.append(f"Over the test period, the error at the {f['horizon_months']}-month horizon was {size}{word} than the "
                   f"seasonal benchmark, and the {f['interval_level_pct']}% range held the true value "
                   f"{f['coverage80_pct']}% of the time.")
    if "forecastable_horizon_months" in f:
        fh = f["forecastable_horizon_months"]
        out.append(f"Proven skill reaches {fh} months ahead." if fh else "No horizon has proven skill yet, so these are outlooks.")
    return " ".join(out)


def template_overall(f: dict) -> str:
    out = []
    if f.get("data"):
        out.append(f"This run uses {f['data']}, so nothing here is a research result.")
    out.append(f"This {f['stage']} run covers {f.get('routes', 0)} routes.")
    if "routes_better_than_seasonal" in f:
        out.append(f"At the {f['horizon_months']}-month horizon, the primary model beat the seasonal benchmark on "
                   f"{f['routes_better_than_seasonal']} of {f['routes']} routes.")
    out.append(f"{f['hypotheses_supported']} of the {f['hypotheses_total']} confirmatory hypotheses "
               f"{'was' if f['hypotheses_supported'] == 1 else 'were'} supported, "
               f"with one Holm correction across {f['tests_in_family']} tests.")
    n = f["early_warning_flags"]
    out.append(f"{n} origin-destination {'pair carries' if n == 1 else 'pairs carry'} an early-warning flag.")
    return " ".join(out)


def write(facts: dict, kind: str, client=None, allowed_names=()) -> dict:
    """Return {'text', 'source', 'check', 'attempts', 'facts'}."""
    tmpl = template_route(facts) if kind == "route" else template_overall(facts)
    names = list(allowed_names) + [v for v in facts.values() if isinstance(v, str)]
    if client is not None:
        msgs = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": ASK.format(n="2 or 3" if kind == "route" else "3 or 4",
                                                       facts=json.dumps(facts, ensure_ascii=False))}]
        for attempt in (1, 2):
            try:
                res = client.chat(msgs, purpose=f"narrative_{kind}", meta={"attempt": attempt})
            except Exception as exc:  # noqa: BLE001
                audit.record("llm_unavailable", client.label, f"narrative: {exc}")
                break
            try:
                text = str(json.loads(res["content"]).get("text", "")).strip()
            except Exception:  # noqa: BLE001
                text = ""
            chk = numcheck.check(text, facts, names) if text else {"ok": False, "unmatched_numbers": [],
                                                                     "unknown_dates": [], "unknown_months": [],
                                                                     "unknown_names": [], "numbers_checked": 0}
            if text and chk["ok"]:
                return {"text": text, "source": f"ai:{client.label}", "check": chk, "attempts": attempt, "facts": facts}
            why = numcheck.explain(chk) or "no usable text"
            audit.record("numcheck_rejected", client.label, why, summary=kind, attempt=attempt)
            msgs = msgs + [{"role": "assistant", "content": res["content"]},
                           {"role": "user", "content": RETRY.format(why=why)}]
        audit.record("numcheck_template", kind, "AI text rejected twice (or AI stopped); template used",
                     route=facts.get("route", "overall"))
    chk = numcheck.check(tmpl, facts, names)
    if not chk["ok"]:  # a template must always pass; if not, that is a bug worth surfacing
        audit.record("numcheck_rejected", "template", numcheck.explain(chk), summary=kind)
    return {"text": tmpl, "source": "template", "check": chk, "attempts": 0, "facts": facts}


def all_narratives(cfg, stage, synthetic, summ, latest, hres, n_flags, fh, client=None) -> list[dict]:
    out = [{"id": "overall", **write(overall_facts(cfg, stage, synthetic, summ, hres, n_flags), "overall", client)}]
    for c in cfg["corridors"]:
        f = route_facts(c, cfg, summ, latest, fh)
        if len(f) > 3:
            out.append({"id": c, **write(f, "route", client, allowed_names=[cfg["corridors"][c]["label"]])})
    return out
