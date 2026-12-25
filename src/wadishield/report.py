"""English + Arabic RTL crossing sheets. Deterministic, offline, no external assets."""
from __future__ import annotations
import datetime, hashlib, html, json, math

def audit_hash(payload: dict) -> str:
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:16]

def render_sheet(result: dict, decision: dict, place: str = "Wadi crossing",
                 issued_at: str | None = None) -> str:
    tier = decision.get("tier", "CLOSE" if decision["close"] else "OPEN")
    verdicts = {"CLOSE": ("CLOSE THE CROSSING", "أغلقوا المعبر", "#b3261e"),
                "WATCH": ("WATCH — PREPARE TO CLOSE", "حذر — استعدوا للإغلاق", "#b26a00"),
                "OPEN": ("CROSSING OPEN", "المعبر مفتوح", "#137333")}
    if tier not in verdicts:
        raise ValueError(f"tier={tier!r} must be CLOSE, WATCH or OPEN")
    verdict_en, verdict_ar, color = verdicts[tier]
    p, b = result["probability"], result["safety_bound"]
    for _n, _v in (("probability", p), ("safety_bound", b),
                   ("threshold", decision["threshold"]),
                   ("cost_ratio", decision["cost_ratio"])):
        if isinstance(_v, bool) or not isinstance(_v, (int, float)) \
                or not math.isfinite(_v):
            raise ValueError(f"{_n}={_v!r} is not finite")
    if not 0.0 <= p <= 1.0 or not 0.0 <= b <= 1.0:
        raise ValueError("probability/safety_bound outside [0, 1]")
    _notes = []
    if result.get("assumed_dry_days"):
        _notes.append(f"{result['assumed_dry_days']} antecedent day(s) were "
                      "ASSUMED DRY, not observed — treat this sheet as "
                      "weaker evidence. / أيام سابقة افتُرضت جافة ولم تُرصد.")
    if result.get("et0_assumed"):
        _notes.append("ET0 was assumed (4 mm/day), not supplied.")
    if result.get("days_ignored"):
        _notes.append(f"{result['days_ignored']} supplied day(s) older "
                      "than the 21-day model window were ignored.")
    _notes_html = "".join(
        f'<p class="muted"><b>Assumption:</b> {html.escape(n)}</p>'
        for n in _notes)
    f = result["features"]
    rows = "".join(f"<tr><td>{html.escape(k)}</td><td>{v:.3f}</td></tr>" for k, v in f.items())
    if issued_at is None:
        issued_at = datetime.datetime.now(datetime.timezone.utc).strftime(
            "%Y-%m-%d %H:%M UTC")
    # 0.4.0: the audit hash binds the full decision record (inputs,
    # assumptions, model), not only {p, place, tier}; the sheet is dated so
    # a stale sheet cannot pass as today's.
    h = audit_hash({"p": round(p, 6), "safety_bound": round(b, 6),
                    "threshold": decision["threshold"],
                    "cost_ratio": decision["cost_ratio"], "place": place,
                    "tier": tier, "issued_at": issued_at,
                    "model_version": result.get("model_version"),
                    "assumed_dry_days": result.get("assumed_dry_days"),
                    "et0_assumed": result.get("et0_assumed"),
                    "days_ignored": result.get("days_ignored"),
                    "features": {k: round(v, 6) for k, v in f.items()}})
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>WadiShield — {html.escape(place)}</title>
<style>body{{font-family:system-ui,sans-serif;margin:2rem;color:#1a1a1a;max-width:760px}}
.verdict{{background:{color};color:#fff;padding:1.2rem;border-radius:12px;font-size:1.6rem;font-weight:700}}
.ar{{direction:rtl;text-align:right;font-size:1.4rem}}table{{border-collapse:collapse;width:100%}}
td{{border-bottom:1px solid #ddd;padding:.35rem}} .muted{{color:#555;font-size:.9rem}}</style></head>
<body><h1>WadiShield — {html.escape(place)}</h1>
<div class="verdict">{verdict_en}<div class="ar" lang="ar">{verdict_ar}</div></div>
<p>Danger probability (next 24 h): <b>{p:.1%}</b> &nbsp;|&nbsp; safety bound: <b>{b:.1%}</b>
&nbsp;|&nbsp; closure threshold at {decision['cost_ratio']:.0f}:1 missed-flood:false-closure cost:
<b>{decision['threshold']:.1%}</b></p>
<p class="muted">Screening aid only — not an official warning. Local observation and official
warnings override this sheet. Never cross flowing water. Audit hash {h}.</p>
<p class="muted">Issued {html.escape(issued_at)} — valid only for the assessed
day; re-assess before reuse. / صدرت هذه الورقة في التاريخ أعلاه وتصلح ليوم
التقييم فقط.</p>
{_notes_html}<h2>Inputs that drove this decision</h2><table>{rows}</table>
<p class="muted">Model {html.escape(str(result['model_version']))}, trained on
{result['trained_basins']} real arid-basin gauges (leave-one-basin-out evaluated).</p>
</body></html>"""
