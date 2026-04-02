"""Executive report generator."""
from datetime import date
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from insights.engine import run_insights


def generate_report(insights: dict = None, db_path=None) -> str:
    if insights is None:
        insights = run_insights(db_path)

    today = date.today().strftime("%d/%m/%Y")
    anomalies = insights.get("anomalies", [])
    trends = insights.get("trends", [])
    benchmarks = insights.get("benchmarks", [])
    correlations = insights.get("correlations", [])
    opportunities = insights.get("opportunities", [])

    # Top critical findings
    critical = [a for a in anomalies if a.get("severity") == "critica"][:3]
    deteriorating = [t for t in trends if t.get("total_decline_pct", 0) and t["total_decline_pct"] < -10][:3]

    md = f"""# Reporte Ejecutivo de Operaciones Rappi
## Fecha: {today}

---

## Resumen Ejecutivo

"""
    if critical:
        md += f"- **{len(critical)} anomalías críticas** detectadas esta semana (cambio WoW >30%)\n"
    if deteriorating:
        md += f"- **{len(deteriorating)} zonas** con deterioro consistente en 3+ semanas\n"
    if benchmarks:
        md += f"- **{len(benchmarks)} zonas** underperforming vs sus pares del mismo país y tipo\n"
    if opportunities:
        md += f"- **{len(opportunities)} oportunidades** de crecimiento identificadas\n"

    md += f"""

---

## 1. Anomalías Detectadas ({len(anomalies)} total)

Zonas con cambio WoW >10%:

"""
    for a in anomalies[:15]:
        icon = "+" if a["direction"] == "mejora" else "-"
        md += f"- [{icon}] **{a['zone']}** ({a['city']}, {a['country']}): {a['metric']} cambió {a['change_pct']:+.1f}% *(severidad: {a['severity']})*\n"

    if not anomalies:
        md += "*No se detectaron anomalías esta semana.*\n"

    md += f"""

---

## 2. Tendencias Preocupantes ({len(trends)} zonas)

Zonas con deterioro consistente (>=3 semanas):

"""
    for t in trends[:10]:
        md += f"- **{t['zone']}** ({t['city']}, {t['country']}): {t['metric']} — {t['weeks_declining']} semanas declinando"
        if t.get("total_decline_pct"):
            md += f" ({t['total_decline_pct']:+.1f}% total)"
        md += "\n"

    if not trends:
        md += "*No se detectaron tendencias de deterioro sostenido.*\n"

    md += f"""

---

## 3. Benchmarking ({len(benchmarks)} zonas bajo su grupo)

Zonas por debajo de la media de su grupo (país + tipo de zona):

"""
    for b in benchmarks[:10]:
        md += f"- **{b['zone']}** ({b['country']}, {b['zone_type']}): {b['metric']} = {b['value']} vs media {b['peer_mean']} (gap: {b['gap']:+.4f})\n"

    if not benchmarks:
        md += "*Todas las zonas dentro del rango esperado de sus pares.*\n"

    md += f"""

---

## 4. Correlaciones Relevantes ({len(correlations)} encontradas)

"""
    for c in correlations[:8]:
        md += f"- **{c['metric_a']}** <-> **{c['metric_b']}**: r={c['correlation']} ({c['strength']} {c['direction']}, n={c['n_zones']} zonas)\n"

    if not correlations:
        md += "*No se encontraron correlaciones fuertes entre métricas.*\n"

    md += f"""

---

## 5. Oportunidades ({len(opportunities)} identificadas)

"""
    for o in opportunities[:10]:
        md += f"- **{o['zone']}** ({o['city']}, {o['country']}) — *{o['opportunity_type']}*\n"
        md += f"  - Evidencia: {o['evidence']}\n"
        md += f"  - Acción recomendada: {o['recommended_action']}\n\n"

    if not opportunities:
        md += "*No se identificaron oportunidades de alto impacto.*\n"

    md += """

---

## Recomendaciones

1. **Intervención inmediata**: Investigar zonas con anomalías críticas (cambio >30% WoW)
2. **Seguimiento de tendencias**: Activar planes de recuperación para zonas con deterioro 3+ semanas
3. **Benchmarking**: Compartir mejores prácticas de zonas top con underperformers del mismo grupo
4. **Aprovechar correlaciones**: Usar métricas correlacionadas como leading indicators
5. **Zonas de crecimiento**: Reforzar oferta en zonas con alto crecimiento de órdenes

---
*Reporte generado automáticamente por Rappi Ops Intelligence System*
"""
    return md
