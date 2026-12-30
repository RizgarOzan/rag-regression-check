"""Render the regression check as a self-contained, offline HTML report."""
import argparse
import html
import json
from pathlib import Path

from check import compare, index, score

NAMES = {"ndcg": "nDCG", "recall": "Recall", "mrr": "MRR"}


def render_report(baseline, candidate, k=5, max_drop=0.0):
    """Return (HTML, regressed), using exactly the check's scoring and tolerance."""
    if not 0 <= max_drop <= 1:
        raise ValueError("max-drop must be between 0 and 1")
    metrics = compare(baseline, candidate, k)
    old_index, new_index = index(baseline, "baseline"), index(candidate, "candidate")
    failed = {name for name, (old, new) in metrics.items()
              if new - old < -max_drop - 1e-12}
    rows = []
    for q in old_index:
        old, new = score(*old_index[q], k), score(*new_index[q], k)
        rows.append((new[0] - old[0], q, old, new))
    rows.sort(key=lambda row: (row[0], row[1]))
    esc = html.escape
    metric_html = []
    for name, (old, new) in metrics.items():
        delta = new - old
        state = "over limit" if name in failed else "within limit"
        metric_html.append(
            f'<tr><th scope="row">{NAMES[name]}@{k}</th>'
            f'<td>{old:.6f}</td><td>{new:.6f}</td>'
            f'<td class="{"bad" if name in failed else "good"}">{delta:+.6f}</td>'
            f'<td><span class="track" aria-hidden="true"><span class="before" style="width:{old*100:.4f}%"></span>'
            f'<span class="after" style="width:{new*100:.4f}%"></span></span>'
            f'<span class="limit">{state}</span></td></tr>'
        )
    def rank(v):
        return str(round(1/v)) if v else "No hit"
    query_html = []
    for delta, q, old, new in rows:
        query_html.append(f'<tr><th scope="row"><bdi>{esc(q)}</bdi></th>'
                          f'<td>{old[0]:.6f}</td><td>{new[0]:.6f}</td>'
                          f'<td class="{"bad" if delta < 0 else "good"}">{delta:+.6f}</td>'
                          f'<td>{rank(old[2])} → {rank(new[2])}</td></tr>')
    status = "Regression detected" if failed else "Within tolerance"
    explanation = (f'{len(failed)} of {len(metrics)} aggregate metrics exceeded the allowed absolute drop.'
                   if failed else 'No aggregate metric exceeded the allowed absolute drop.')
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Retrieval comparison · RAG Regression Check</title>
<style>
:root{{color-scheme:light;--ink:#182b36;--paper:#f8f6f0;--line:#d4dbd8;--muted:#50616a;--accent:#126565;--bad:#9a3524}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--paper);color:var(--ink);font:16px/1.55 system-ui,sans-serif}}
main{{max-width:1060px;margin:auto;padding:38px 40px 60px}}header{{border-top:5px solid var(--ink);padding-top:18px}}
.brand{{font:600 14px/1.5 ui-monospace,monospace;color:var(--accent)}}
h1{{margin:18px 0 24px;font:500 clamp(34px,5vw,57px)/1.08 Georgia,serif;letter-spacing:-.035em}}
.lede{{margin:0 0 26px;color:var(--muted)}}.verdict{{display:flex;justify-content:space-between;gap:18px;align-items:flex-start;padding:18px 20px;background:#e8eeea;border-left:5px solid var(--accent)}}
.verdict.fail{{background:#f2e6db;border-color:var(--bad)}}.verdict strong{{font-size:22px;display:block}}.verdict p{{margin:3px 0 0}}
.facts{{display:flex;flex-wrap:wrap;gap:9px 24px;margin:17px 0 0;font:13px/1.5 ui-monospace,monospace;color:var(--muted)}}
section{{margin-top:36px}}h2{{font:500 27px/1.25 Georgia,serif;margin:0 0 9px}}section p{{margin:0 0 13px;color:var(--muted);font-size:14px}}
.table-wrap{{overflow-x:auto;border-top:2px solid var(--ink);border-bottom:1px solid var(--line)}}table{{width:100%;border-collapse:collapse;font-size:14px;font-variant-numeric:tabular-nums}}
th,td{{text-align:right;padding:13px 12px;border-bottom:1px solid var(--line);white-space:nowrap}}th:first-child,td:first-child{{text-align:left;padding-left:0}}thead th{{font:600 11px/1.5 ui-monospace,monospace;text-transform:uppercase;color:var(--muted)}}
tbody tr:last-child>*{{border-bottom:0}}tbody th{{font-weight:650}}.bad{{color:var(--bad);font-weight:700}}.good{{color:var(--accent);font-weight:650}}.track{{display:grid;gap:3px;width:120px;background:#e4e8e3;margin-left:auto;padding:3px 0}}.track span{{display:block;height:5px}}.before{{background:#778c92}}.after{{background:var(--accent)}}.limit{{font-size:11px;color:var(--muted)}}
.legend{{display:flex;gap:16px;margin-left:auto;justify-content:flex-end;font:12px ui-monospace,monospace;color:var(--muted)}}.legend i{{display:inline-block;width:13px;height:5px;margin-right:5px;vertical-align:middle}}
footer{{border-top:1px solid var(--line);margin-top:38px;padding-top:12px;font-size:12px;color:var(--muted)}}
@media(max-width:600px){{main{{padding:22px 17px 36px}}.verdict{{padding:13px 14px;display:block}}table{{font-size:12px}}thead th{{font-size:10px;white-space:normal}}th,td{{padding:10px 5px}}.track{{width:62px}}.limit{{font-size:10px}}}}
</style></head><body><main>
<header><div class="brand">RAG Regression Check / offline report</div>
<h1>Retrieval comparison</h1></header>
<div class="verdict{' fail' if failed else ''}"><div><strong>{status}</strong><p>{explanation}</p></div><div class="facts">{len(rows)} queries / top {k}</div></div>
<div class="facts"><span>Max absolute drop: {max_drop:g}</span><span>Binary relevance, macro average</span></div>
<section><h2>Aggregate metrics</h2><p>Candidate minus baseline. A negative change beyond the tolerance fails the check.</p>
<div class="legend"><span><i class="before"></i>Baseline</span><span><i class="after"></i>Candidate</span></div>
<div class="table-wrap" tabindex="0" role="region" aria-label="Aggregate metrics"><table><thead><tr><th scope="col">Metric</th><th scope="col">Baseline</th><th scope="col">Candidate</th><th scope="col">Change</th><th scope="col">Comparison</th></tr></thead><tbody>{''.join(metric_html)}</tbody></table></div></section>
<section><h2>Query-level evidence</h2><p>Sorted by nDCG change, worst first. First hit is the rank of the earliest relevant document within the cutoff.</p>
<div class="table-wrap" tabindex="0" role="region" aria-label="Query details"><table><thead><tr><th scope="col">Query ID</th><th scope="col">nDCG before</th><th scope="col">nDCG after</th><th scope="col">Change</th><th scope="col">First hit</th></tr></thead><tbody>{''.join(query_html)}</tbody></table></div></section>
<footer>Scores from check.py. Generated locally from two ranking files; no network, model or third-party script required.</footer></main></body></html>
""", bool(failed)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--k", type=int, default=5)
    parser.add_argument("--max-drop", type=float, default=0.0)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        read = lambda p: json.loads(p.read_text(encoding="utf-8-sig"))
        document, failed = render_report(read(args.baseline), read(args.candidate), args.k, args.max_drop)
        args.output.write_text(document, encoding="utf-8")
    except (ValueError, OSError) as error:
        parser.exit(2, f"Invalid comparison: {error}\n")
    print(f"Report written: {args.output}")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
