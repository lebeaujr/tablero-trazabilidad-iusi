from __future__ import annotations

import csv
import html
import json
import re
from collections import defaultdict
from pathlib import Path


BASE = Path(r"C:\IUSI")
SOURCE_CSV = BASE / r"Datos Kevin\data\raw\sat\iusi_minfin_municipal_2025.csv"
OUTPUT_JSON = BASE / r"outputs\iusi_traceability_2025.json"
OUTPUT_HTML = BASE / r"dashboard\tablero_trazabilidad_iusi.html"


def repair_mojibake(text: str) -> str:
    if any(token in text for token in ("Ã", "Â", "â")):
        try:
            text = text.encode("latin1").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            pass
    return text


def normalize_roman_region(text: str) -> str:
    def repl(match: re.Match[str]) -> str:
        return f"Región {match.group(1).upper()}"

    return re.sub(r"Región\s+([ivxlcdm]+)", repl, text, flags=re.IGNORECASE)


def normalize_text(text: str) -> str:
    text = repair_mojibake(text.strip())
    text = normalize_roman_region(text)
    replacements = {
        "Sacatepequez": "Sacatepéquez",
        "Suchitepequez": "Suchitepéquez",
        "Quiche": "Quiché",
        "Solola": "Sololá",
        "Peten": "Petén",
        "Coban": "Cobán",
        "Carcha": "Carchá",
        "Amatitlan": "Amatitlán",
        "Palin": "Palín",
        "San Jose ": "San José ",
        "San Jose,": "San José,",
        "Rio ": "Río ",
        "Concepcion": "Concepción",
        "Santa Lucia": "Santa Lucía",
        "Zapotitlan": "Zapotitlán",
        "Tacana": "Tacaná",
        "Santa Catarina Pinula": "Santa Catarina Pinula",
        "San Cristobal": "San Cristóbal",
        "San Andres": "San Andrés",
        "San Miguel Dueñas": "San Miguel Dueñas",
        "San Jose Chacaya": "San José Chacayá",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    return " ".join(text.split())


def q(value: float) -> str:
    return f"Q{value:,.0f}"


def n(value: int) -> str:
    return f"{value:,}".replace(",", ",")


def read_rows() -> list[dict]:
    rows = []
    with SOURCE_CSV.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        for raw in reader:
            row = {
                "cod_entidad": raw["cod_entidad"].strip(),
                "municipalidad": normalize_text(raw["municipalidad"]),
                "departamento": normalize_text(raw["departamento"]),
                "region": normalize_text(raw["region"]),
                "iusi_vigente_Q": float(raw["iusi_vigente_Q"] or 0),
                "iusi_devengado_Q": float(raw["iusi_devengado_Q"] or 0),
                "iusi_percibido_Q": float(raw["iusi_percibido_Q"] or 0),
                "meses_con_datos": int(float(raw["meses_con_datos"] or 0)),
            }
            row["obras_minimas_70_Q"] = row["iusi_percibido_Q"] * 0.70
            row["administracion_maxima_30_Q"] = row["iusi_percibido_Q"] * 0.30
            row["brecha_vigente_percibido_Q"] = row["iusi_vigente_Q"] - row["iusi_percibido_Q"]
            row["tasa_cobro_pct"] = (
                row["iusi_percibido_Q"] / row["iusi_vigente_Q"] * 100 if row["iusi_vigente_Q"] else 0
            )
            rows.append(row)
    return rows


def build_summary(rows: list[dict]) -> dict:
    return {
        "municipios": len(rows),
        "percibido_total_Q": sum(r["iusi_percibido_Q"] for r in rows),
        "vigente_total_Q": sum(r["iusi_vigente_Q"] for r in rows),
        "devengado_total_Q": sum(r["iusi_devengado_Q"] for r in rows),
        "obras_minimas_70_total_Q": sum(r["obras_minimas_70_Q"] for r in rows),
        "administracion_maxima_30_total_Q": sum(r["administracion_maxima_30_Q"] for r in rows),
    }


def build_region_agg(rows: list[dict]) -> list[dict]:
    agg: dict[str, dict] = defaultdict(lambda: {"perc": 0.0, "obras": 0.0, "municipios": 0})
    for row in rows:
        item = agg[row["region"]]
        item["perc"] += row["iusi_percibido_Q"]
        item["obras"] += row["obras_minimas_70_Q"]
        item["municipios"] += 1
    out = []
    for region, item in agg.items():
        out.append({"region": region, **item})
    out.sort(key=lambda x: x["perc"], reverse=True)
    return out


def municipality_panel(row: dict) -> str:
    cobro = min(max(row["tasa_cobro_pct"], 0), 100)
    brecha_pct = min(abs(row["brecha_vigente_percibido_Q"]) / max(row["iusi_vigente_Q"], 1) * 100, 100)
    return f"""
<h2>{html.escape(row["municipalidad"])}</h2>
<p class="muted">{html.escape(row["departamento"])} · {html.escape(row["region"])} · {row["meses_con_datos"]} meses con datos</p>
<div class="grid cards" style="margin-top:8px;">
  <div class="panel"><div class="muted small">IUSI vigente</div><div class="metric-value">{q(row["iusi_vigente_Q"])}</div></div>
  <div class="panel"><div class="muted small">IUSI percibido</div><div class="metric-value">{q(row["iusi_percibido_Q"])}</div></div>
  <div class="panel"><div class="muted small">Obras mínimas 70%</div><div class="metric-value">{q(row["obras_minimas_70_Q"])}</div></div>
  <div class="panel"><div class="muted small">Administración máxima 30%</div><div class="metric-value">{q(row["administracion_maxima_30_Q"])}</div></div>
</div>
<div class="bar-row">
  <div class="bar-label"><span>Eficacia de cobro observada</span><strong>{row["tasa_cobro_pct"]:.1f}%</strong></div>
  <div class="bar-track"><div class="bar-fill good" style="width:{cobro:.1f}%"></div></div>
  <div class="bar-label"><span>Brecha vigente vs. percibido</span><strong>{q(row["brecha_vigente_percibido_Q"])}</strong></div>
  <div class="bar-track"><div class="bar-fill warn" style="width:{brecha_pct:.1f}%"></div></div>
  <div class="bar-label"><span>Trazabilidad pública obra por obra</span><strong>No integrada</strong></div>
  <div class="bar-track"><div class="bar-fill bad" style="width:92%"></div></div>
</div>
<div class="callout small"><strong>Lectura:</strong> hoy ya podemos mostrar el IUSI efectivamente percibido y el monto mínimo que, por regla legal, debería reflejarse en obras y servicios básicos. Lo que todavía no aparece integrado en un tablero nacional es <em>qué obras específicas</em> fueron financiadas con ese flujo.</div>
""".strip()


def build_html(rows: list[dict], summary: dict, region_agg: list[dict]) -> str:
    top = sorted(rows, key=lambda r: r["iusi_percibido_Q"], reverse=True)[:15]
    top_max = top[0]["iusi_percibido_Q"] if top else 1
    default_row = sorted(rows, key=lambda r: r["municipalidad"])[0]
    data_json = json.dumps({"summary": summary, "rows": rows}, ensure_ascii=False).replace("</", "<\\/")

    summary_cards = [
        ("Municipios con datos", n(summary["municipios"]), "Base municipal 2025 consolidada"),
        ("IUSI percibido total", q(summary["percibido_total_Q"]), "Ingreso observado"),
        ("Mínimo legal estimado para obra", q(summary["obras_minimas_70_total_Q"]), "70% del IUSI percibido"),
        ("Máximo estimado para administración", q(summary["administracion_maxima_30_total_Q"]), "30% del IUSI percibido"),
    ]
    summary_cards_html = "".join(
        f'<div class="panel"><div class="muted small">{html.escape(label)}</div><div class="metric-value">{html.escape(value)}</div><div class="muted small">{html.escape(note)}</div></div>'
        for label, value, note in summary_cards
    )

    top_bars_html = "".join(
        f'<div class="bar-row"><div class="bar-label"><span>{html.escape(row["municipalidad"])}</span><strong>{q(row["iusi_percibido_Q"])}</strong></div><div class="bar-track"><div class="bar-fill blue" style="width:{(row["iusi_percibido_Q"] / top_max) * 100:.2f}%"></div></div></div>'
        for row in top
    )

    region_rows_html = "".join(
        f'<tr><td>{html.escape(row["region"])}</td><td>{row["municipios"]}</td><td>{q(row["perc"])}</td><td>{q(row["obras"])}</td></tr>'
        for row in region_agg
    )

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Tablero Nacional de Trazabilidad del IUSI</title>
<style>
:root {{--bg:#f4efe6;--panel:#fffdfa;--ink:#1f2c31;--muted:#68777f;--line:#ddd3c4;--brand:#1f5a4e;--brand2:#9a5a24;--brand3:#255f8b;--soft:#f5f0e7;--good:#1f8b5b;--warn:#c8811b;--bad:#c44f44;}}
*{{box-sizing:border-box}} body{{margin:0;font-family:"Segoe UI",system-ui,sans-serif;color:var(--ink);background:radial-gradient(circle at top right,#e5d2b7 0,transparent 24rem),linear-gradient(180deg,#faf7f1 0%,var(--bg) 100%)}}
.wrap{{max-width:1380px;margin:0 auto;padding:24px 18px 42px}} .hero{{background:linear-gradient(135deg,#173f49,#205d4b 56%,#8c5528);color:#fff;padding:28px;border-radius:26px;box-shadow:0 18px 42px rgba(19,33,36,.18)}}
.hero h1{{margin:0 0 10px;font-size:clamp(2rem,3vw,3.3rem);line-height:1.02}} .hero p{{margin:0;max-width:980px;line-height:1.5;color:rgba(255,255,255,.92)}} .note{{margin-top:14px;padding:14px 16px;background:rgba(255,255,255,.12);border-radius:16px;color:rgba(255,255,255,.92)}}
.grid{{display:grid;gap:16px;margin-top:18px}} .cards{{grid-template-columns:repeat(auto-fit,minmax(220px,1fr))}} .two{{grid-template-columns:1.2fr 1fr;align-items:start}} .three{{grid-template-columns:1fr 1fr 1fr}}
.panel{{background:var(--panel);border:1px solid var(--line);border-radius:20px;padding:18px;box-shadow:0 10px 24px rgba(34,35,36,.05)}} .panel h2,.panel h3{{margin:0 0 10px}} .muted{{color:var(--muted)}} .metric-value{{font-size:1.85rem;font-weight:700;margin-top:6px}}
.toolbar{{display:flex;gap:10px;flex-wrap:wrap;align-items:end;margin-top:18px}} .field{{display:grid;gap:6px;min-width:220px}} label{{font-size:.92rem;color:var(--muted);font-weight:600}} select,input{{width:100%;padding:11px 12px;border-radius:12px;border:1px solid var(--line);background:#fff;font:inherit}}
table{{width:100%;border-collapse:collapse;font-size:.94rem}} th,td{{padding:10px 8px;border-bottom:1px solid #ece4d8;text-align:left}} th{{color:var(--muted);font-weight:700;font-size:.85rem;text-transform:uppercase;letter-spacing:.03em}}
.bar-row{{display:grid;gap:8px;margin-top:12px}} .bar-label{{display:flex;justify-content:space-between;gap:10px;font-weight:600}} .bar-track{{height:12px;background:#eee5d9;border-radius:999px;overflow:hidden}} .bar-fill{{height:100%;border-radius:999px}}
.good{{background:linear-gradient(90deg,#5db383,var(--good))}} .warn{{background:linear-gradient(90deg,#ebc46d,var(--warn))}} .bad{{background:linear-gradient(90deg,#e98a84,var(--bad))}} .blue{{background:linear-gradient(90deg,#8fc4df,var(--brand3))}}
.legend{{display:flex;flex-wrap:wrap;gap:10px;margin-top:10px;font-size:.9rem;color:var(--muted)}} .pill{{display:inline-flex;align-items:center;gap:7px;padding:8px 10px;background:var(--soft);border-radius:999px}} .dot{{width:10px;height:10px;border-radius:50%}} .callout{{padding:14px 16px;border-radius:16px;background:#f8f3ea;border:1px solid #eadcc9;margin-top:12px}} .small{{font-size:.9rem}}
@media (max-width:980px){{.two,.three{{grid-template-columns:1fr}}}}
</style>
</head>
<body>
<div class="wrap">
<section class="hero">
<h1>Tablero Nacional de Trazabilidad del IUSI</h1>
<p>Prototipo funcional construido con la base municipal 2025 de recaudación del IUSI. El tablero muestra cuánto se recauda, cuál sería la destinación mínima legal a obras y servicios básicos, y dónde sigue faltando la capa de trazabilidad hacia proyectos concretos.</p>
<div class="note small">Este prototipo no afirma todavía cumplimiento real del uso del 70% en obra por municipio. Muestra la <strong>recaudación observada</strong>, la <strong>obligación legal estimada</strong> y la <strong>brecha de información</strong> que hoy sigue sin integrarse públicamente en una sola herramienta ciudadana.</div>
</section>
<section class="grid cards" id="summary-cards">{summary_cards_html}</section>
<section class="panel">
<h2>Consulta por municipio</h2>
<div class="toolbar">
<div class="field"><label for="regionSelect">Región</label><select id="regionSelect"></select></div>
<div class="field"><label for="municipioSelect">Municipio</label><select id="municipioSelect"></select></div>
<div class="field"><label for="searchInput">Buscar rápido</label><input id="searchInput" type="text" placeholder="Ej. Mixco, Cobán, Quetzaltenango"></div>
</div></section>
<section class="grid two">
<div class="panel" id="municipio-panel">{municipality_panel(default_row)}</div>
<div class="panel">
<h2>Cómo leer este tablero</h2>
<div class="callout small"><strong>1.</strong> <em>IUSI percibido</em> es el ingreso municipal observado en la base 2025.<br><strong>2.</strong> <em>Obras mínimas 70%</em> estima el monto que, según la ley, debería orientarse como mínimo a servicios básicos y obras de infraestructura.<br><strong>3.</strong> <em>Administración máxima 30%</em> muestra el techo legal aproximado para funcionamiento.<br><strong>4.</strong> Lo que hoy falta en un tablero público nacional es el vínculo directo entre ese monto y las <em>obras específicas</em> ejecutadas.</div>
<div class="callout small"><strong>Fuentes institucionales que podrían integrarse:</strong><br>Servicios GL para recaudo, SICOIN GL / SIAF para ejecución, Portal de Gobiernos Locales para publicación y SNIP / SEGEPLAN para proyectos.</div>
<div class="legend"><span class="pill"><span class="dot" style="background:#1f8b5b"></span> Recaudo efectivo</span><span class="pill"><span class="dot" style="background:#255f8b"></span> Obligación estimada de obra</span><span class="pill"><span class="dot" style="background:#c8811b"></span> Brecha de trazabilidad</span></div>
</div></section>
<section class="grid two">
<div class="panel"><h2>Top 15 municipios por IUSI percibido 2025</h2><div id="top-bars">{top_bars_html}</div></div>
<div class="panel"><h2>Qué sí podemos mostrar hoy</h2><table><thead><tr><th>Capa</th><th>Estado</th><th>Lectura</th></tr></thead><tbody><tr><td>Recaudación IUSI</td><td>Disponible</td><td>Se puede ver por municipio y año.</td></tr><tr><td>Meta legal 70/30</td><td>Estimable</td><td>Se puede calcular a partir del IUSI percibido.</td></tr><tr><td>Gasto municipal general</td><td>Disponible</td><td>Existe en Portales GL / SIAF, pero no trazado automáticamente al IUSI.</td></tr><tr><td>Obra específica financiada por IUSI</td><td>Parcial / no unificada</td><td>Hoy requiere reconstrucción adicional municipio por municipio.</td></tr><tr><td>Mapa IUSI + obra + catastro</td><td>No unificado</td><td>Es la capa que conviene construir en una siguiente fase.</td></tr></tbody></table></div>
</section>
<section class="grid three">
<div class="panel" id="region-panel"><h2>Resumen por región</h2><table><thead><tr><th>Región</th><th>Municipios</th><th>IUSI percibido</th><th>Obras mínimas 70%</th></tr></thead><tbody>{region_rows_html}</tbody></table><div class="callout small"><strong>Lectura regional:</strong> esta vista ya permite mostrar dónde se concentra el recaudo del IUSI y qué magnitud mínima de inversión debería ser rastreable por región. Es una buena base para una fase 2 con proyectos y mapas.</div></div>
<div class="panel"><h2>Propuesta de siguiente fase</h2><div class="small"><p><strong>Paso 1.</strong> Integrar el gasto municipal desde SIAF / SICOIN GL con una etiqueta específica de fuente o trazabilidad IUSI.</p><p><strong>Paso 2.</strong> Cruce con proyectos de inversión SNIP / SEGEPLAN para mostrar qué obras usaron recursos vinculados al IUSI.</p><p><strong>Paso 3.</strong> En municipios grandes, agregar mapa por zona o distrito con recaudación, licencias y obra ejecutada.</p></div></div>
<div class="panel"><h2>Uso posible inmediato</h2><div class="small"><p>Este prototipo ya sirve para tres cosas:</p><p>1. Mostrar cuánto recauda realmente cada municipalidad por IUSI.</p><p>2. Traducir la regla legal del 70% a un monto concreto visible.</p><p>3. Hacer visible la brecha de información que hoy alimenta desconfianza ciudadana.</p></div></div>
</section></div>
<script id="iusi-data" type="application/json">{data_json}</script>
<script>
(function() {{
  const raw = document.getElementById('iusi-data').textContent;
  const DATA = JSON.parse(raw);
  const rows = DATA.rows;
  const regionSelect = document.getElementById('regionSelect');
  const municipioSelect = document.getElementById('municipioSelect');
  const searchInput = document.getElementById('searchInput');
  const municipioPanel = document.getElementById('municipio-panel');

  function fmtQ(value) {{
    return new Intl.NumberFormat('es-GT', {{ style: 'currency', currency: 'GTQ', maximumFractionDigits: 0 }}).format(value || 0);
  }}

  function renderMunicipio(code) {{
    const row = rows.find(item => item.cod_entidad === code);
    if (!row) {{
      municipioPanel.innerHTML = '<h2>Municipio</h2><p class="muted">No hay resultados con ese filtro.</p>';
      return;
    }}
    const cobro = Math.min(Math.max(row.tasa_cobro_pct || 0, 0), 100);
    const brechaPct = Math.min(Math.abs(row.brecha_vigente_percibido_Q) / Math.max(row.iusi_vigente_Q, 1) * 100, 100);
    municipioPanel.innerHTML = `
      <h2>${{row.municipalidad}}</h2>
      <p class="muted">${{row.departamento}} · ${{row.region}} · ${{row.meses_con_datos}} meses con datos</p>
      <div class="grid cards" style="margin-top:8px;">
        <div class="panel"><div class="muted small">IUSI vigente</div><div class="metric-value">${{fmtQ(row.iusi_vigente_Q)}}</div></div>
        <div class="panel"><div class="muted small">IUSI percibido</div><div class="metric-value">${{fmtQ(row.iusi_percibido_Q)}}</div></div>
        <div class="panel"><div class="muted small">Obras mínimas 70%</div><div class="metric-value">${{fmtQ(row.obras_minimas_70_Q)}}</div></div>
        <div class="panel"><div class="muted small">Administración máxima 30%</div><div class="metric-value">${{fmtQ(row.administracion_maxima_30_Q)}}</div></div>
      </div>
      <div class="bar-row">
        <div class="bar-label"><span>Eficacia de cobro observada</span><strong>${{(row.tasa_cobro_pct || 0).toFixed(1)}}%</strong></div>
        <div class="bar-track"><div class="bar-fill good" style="width:${{cobro.toFixed(1)}}%"></div></div>
        <div class="bar-label"><span>Brecha vigente vs. percibido</span><strong>${{fmtQ(row.brecha_vigente_percibido_Q)}}</strong></div>
        <div class="bar-track"><div class="bar-fill warn" style="width:${{brechaPct.toFixed(1)}}%"></div></div>
        <div class="bar-label"><span>Trazabilidad pública obra por obra</span><strong>No integrada</strong></div>
        <div class="bar-track"><div class="bar-fill bad" style="width:92%"></div></div>
      </div>
      <div class="callout small"><strong>Lectura:</strong> hoy ya podemos mostrar el IUSI efectivamente percibido y el monto mínimo que, por regla legal, debería reflejarse en obras y servicios básicos. Lo que todavía no aparece integrado en un tablero nacional es <em>qué obras específicas</em> fueron financiadas con ese flujo.</div>
    `;
  }}

  function populateMunicipios() {{
    const region = regionSelect.value;
    const search = (searchInput.value || '').trim().toLowerCase();
    let filtered = rows.filter(row => region === 'Todas' || row.region === region);
    if (search) {{
      filtered = filtered.filter(row =>
        row.municipalidad.toLowerCase().includes(search) ||
        row.departamento.toLowerCase().includes(search)
      );
    }}
    filtered.sort((a, b) => a.municipalidad.localeCompare(b.municipalidad, 'es'));
    municipioSelect.innerHTML = filtered.map(row => `<option value="${{row.cod_entidad}}">${{row.municipalidad}} · ${{row.departamento}}</option>`).join('');
    if (filtered.length) {{
      renderMunicipio(filtered[0].cod_entidad);
    }} else {{
      renderMunicipio('');
    }}
  }}

  const regions = ['Todas'].concat(Array.from(new Set(rows.map(row => row.region))).sort((a, b) => a.localeCompare(b, 'es')));
  regionSelect.innerHTML = regions.map(region => `<option>${{region}}</option>`).join('');
  regionSelect.addEventListener('change', populateMunicipios);
  municipioSelect.addEventListener('change', event => renderMunicipio(event.target.value));
  searchInput.addEventListener('input', populateMunicipios);
  populateMunicipios();
}})();
</script>
</body>
</html>
"""


def main() -> None:
    rows = read_rows()
    summary = build_summary(rows)
    region_agg = build_region_agg(rows)
    OUTPUT_JSON.write_text(json.dumps({"summary": summary, "rows": rows}, ensure_ascii=False), encoding="utf-8")
    OUTPUT_HTML.write_text(build_html(rows, summary, region_agg), encoding="utf-8")


if __name__ == "__main__":
    main()
