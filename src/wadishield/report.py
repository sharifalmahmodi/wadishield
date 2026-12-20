"""English + Arabic RTL crossing sheets. Deterministic, offline, no external assets."""
from __future__ import annotations
import hashlib, html, json

def audit_hash(payload: dict) -> str:
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:16]

def render_sheet(result: dict, decision: dict, place: str = "Wadi crossing") -> str:
    tier = decision.get("tier", "CLOSE" if decision["close"] else "OPEN")
    verdicts = {"CLOSE": ("CLOSE THE CROSSING", "أغلقوا المعبر", "#b3261e"),
                "WATCH": ("WATCH — PREPARE TO CLOSE", "حذر — استعدوا للإغلاق", "#b26a00"),
                "OPEN": ("CROSSING OPEN", "المعبر مفتوح", "#137333")}
    verdict_en, verdict_ar, color = verdicts[tier]
    p, b = result["probability"], result["safety_bound"]
    f = result["features"]
    rows = "".join(f"<tr><td>{html.escape(k)}</td><td>{v:.3f}</td></tr>" for k, v in f.items())
    h = audit_hash({"p": round(p, 6), "place": place, "tier": tier})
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
<h2>Inputs that drove this decision</h2><table>{rows}</table>
<p class="muted">Model {html.escape(str(result['model_version']))}, trained on
{result['trained_basins']} real arid-basin gauges (leave-one-basin-out evaluated).</p>
</body></html>"""
