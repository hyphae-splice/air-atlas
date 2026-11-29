"""Turn the raw output of the site checks into a short Markdown summary.

python3 tools/checks_report.py {psi|observatory|pa11y|lychee} OUTDIR
"""
import json
import os
import sys


def load(path):
    try:
        with open(path) as f:
            return json.load(f)
    except Exception as e:  # missing or not JSON
        return {"_error": str(e)}


def psi(d):
    print("### PageSpeed Insights\n")
    print("| | Performance | Accessibility | Best practices | SEO | LCP | TBT | CLS | Speed index |")
    print("|---|---|---|---|---|---|---|---|---|")
    for s in ("mobile", "desktop"):
        j = load(os.path.join(d, f"psi_{s}.json"))
        lr = j.get("lighthouseResult")
        if not lr:
            msg = j.get("error", {}).get("message", j.get("_error", "no result"))
            print(f"| {s} | failed: {str(msg)[:80]} |||||||")
            continue
        c = lr["categories"]
        a = lr["audits"]
        sc = lambda k: round(100 * (c.get(k, {}).get("score") or 0))
        dv = lambda k: a.get(k, {}).get("displayValue", "")
        print(f"| {s} | {sc('performance')} | {sc('accessibility')} | {sc('best-practices')} | {sc('seo')} | "
              f"{dv('largest-contentful-paint')} | {dv('total-blocking-time')} | {dv('cumulative-layout-shift')} | {dv('speed-index')} |")
        fails = [f"{v['title']}" + (f" ({v['displayValue']})" if v.get("displayValue") else "")
                 for k, v in a.items()
                 if v.get("score") is not None and v["score"] < 0.9
                 and v.get("scoreDisplayMode") in ("binary", "numeric", "metricSavings")]
        if fails:
            print(f"\n<details><summary>{s}: {len(fails)} audits below 90</summary>\n")
            for f_ in fails[:40]:
                print(f"- {f_}")
            print("\n</details>\n")
        fd = j.get("loadingExperience", {}).get("overall_category")
        if fd:
            print(f"\n{s} field data (Chrome users): {fd}\n")
    print()


def observatory(d):
    s = load(os.path.join(d, "observatory_scan.json"))
    a = load(os.path.join(d, "observatory.json"))
    print(f"### Mozilla HTTP Observatory: grade {s.get('grade')}, score {s.get('score')}\n")
    for k, v in (a.get("tests") or {}).items():
        print(f"- {'pass' if v.get('pass') else '**fail**'} {k}: {v.get('result')}")
    print()


def pa11y(d):
    j = load(os.path.join(d, "pa11y.json"))
    print("### Accessibility (pa11y: HTML_CodeSniffer and axe, WCAG 2.1 AA)\n")
    if isinstance(j, dict):
        print(f"no result: {j.get('_error')}\n")
        return
    by = {}
    for i in j:
        # axe "incomplete" results (it could not work out the background, e.g. text over the map canvas
        # or a chart) come through pa11y as errors; list them apart from definite failures
        review = (i.get("runnerExtras") or {}).get("needsFurtherReview")
        by.setdefault("to check by eye" if review else i.get("type"), []).append(i)
    print(", ".join(f"{len(v)} {k}" + ("" if k == "to check by eye" else "s") for k, v in by.items()) or "no issues")
    print(f"\n**Definite failures: {len(by.get('error', []))}**\n")
    for i in by.get("error", [])[:30]:
        print(f"- `{i.get('code')}` {i.get('message')} ({i.get('selector')})")
    print()


def lychee(d):
    j = load(os.path.join(d, "lychee.json"))
    print("### Links (lychee)\n")
    if "_error" in j:
        print(f"no result: {j['_error']}\n")
        return
    print(f"{j.get('total')} links, {j.get('successful')} fine, {j.get('errors')} broken, "
          f"{j.get('timeouts')} timed out, {j.get('redirects')} redirected, {j.get('excludes')} skipped\n")
    for src, lst in (j.get("error_map") or j.get("fail_map") or {}).items():
        for e in lst:
            st = e.get("status", {})
            st = st.get("text") if isinstance(st, dict) else st
            print(f"- {e.get('url')}: {st}")
    print()


if __name__ == "__main__":
    {"psi": psi, "observatory": observatory, "pa11y": pa11y, "lychee": lychee}[sys.argv[1]](sys.argv[2])
