"""
Branded PDF Report Generator for AgroTech Karnataka.
Uses Deep Olive Earth (#4a492b) and Warm Sand Beige (#bcaa94) palette.
Generates multi-page A4 reports via PyMuPDF (fitz.Story) with zero external system dependencies.
"""
from __future__ import annotations

import html
from datetime import datetime
from typing import Optional

import fitz  # PyMuPDF

from app.schemas import RecommendResponse, WeatherForecast

# Palette sampled directly from user brand swatch
PALETTE = {
    "olive": "#4a492b",
    "olive_dark": "#2d2c19",
    "olive_mid": "#63623b",
    "sand": "#bcaa94",
    "sand_light": "#efe7dc",
    "cream": "#faf7f2",
    "ink": "#232215",
    "muted": "#5d5a46",
    "border": "#cbbba6",
}

_BASE_CSS = f"""
* {{ box-sizing: border-box; }}
body {{
  font-family: Helvetica, Arial, sans-serif;
  color: {PALETTE['ink']};
  background-color: #ffffff;
  font-size: 9.5pt;
  line-height: 1.45;
  margin: 0;
  padding: 0;
}}
.banner {{
  background-color: {PALETTE['olive']};
  color: #faf7f2;
  padding: 14px 18px;
  border-bottom: 4px solid {PALETTE['sand']};
  margin-bottom: 12px;
}}
.banner-kicker {{
  font-size: 7.5pt;
  text-transform: uppercase;
  letter-spacing: 1.2px;
  color: {PALETTE['sand']};
  font-weight: bold;
  margin-bottom: 4px;
}}
.banner-title {{
  font-size: 16pt;
  font-weight: bold;
  color: #ffffff;
  margin: 0 0 4px 0;
}}
.banner-sub {{
  font-size: 9pt;
  color: {PALETTE['sand_light']};
  margin: 0;
}}
.meta-box {{
  background-color: {PALETTE['cream']};
  border: 1px solid {PALETTE['sand']};
  padding: 10px 12px;
  margin-bottom: 12px;
}}
.kpi-table {{
  width: 100%;
  border-collapse: collapse;
  margin-bottom: 12px;
}}
.kpi-cell {{
  width: 25%;
  background-color: {PALETTE['cream']};
  border: 1px solid {PALETTE['border']};
  padding: 8px 10px;
  vertical-align: top;
}}
.kpi-label {{
  font-size: 7.5pt;
  text-transform: uppercase;
  color: {PALETTE['muted']};
  font-weight: bold;
  margin-bottom: 3px;
}}
.kpi-val {{
  font-size: 13pt;
  font-weight: bold;
  color: {PALETTE['olive']};
  margin-bottom: 2px;
}}
.kpi-sub {{
  font-size: 7.5pt;
  color: {PALETTE['muted']};
}}
.advisory-box {{
  background-color: {PALETTE['sand_light']};
  border-left: 4px solid {PALETTE['olive']};
  padding: 9px 12px;
  margin-bottom: 14px;
}}
h2.sec-head {{
  font-size: 11.5pt;
  color: {PALETTE['olive']};
  border-bottom: 2px solid {PALETTE['sand']};
  padding-bottom: 4px;
  margin: 14px 0 8px 0;
}}
.data-table {{
  width: 100%;
  border-collapse: collapse;
  margin-bottom: 12px;
  font-size: 8.5pt;
}}
.data-table th {{
  background-color: {PALETTE['olive']};
  color: #faf7f2;
  text-align: left;
  padding: 6px 7px;
  font-weight: bold;
  border: 1px solid {PALETTE['olive_dark']};
}}
.data-table td {{
  padding: 5px 7px;
  border: 1px solid {PALETTE['border']};
  vertical-align: top;
}}
.row-alt {{
  background-color: {PALETTE['cream']};
}}
.badge-olive {{
  background-color: {PALETTE['olive']};
  color: #faf7f2;
  padding: 2px 6px;
  font-size: 7.5pt;
  font-weight: bold;
}}
.badge-sand {{
  background-color: {PALETTE['sand_light']};
  color: {PALETTE['olive_dark']};
  border: 1px solid {PALETTE['sand']};
  padding: 2px 6px;
  font-size: 7.5pt;
  font-weight: bold;
}}
.risk-high {{ color: #991b1b; font-weight: bold; }}
.risk-mod  {{ color: #92400e; font-weight: bold; }}
.risk-low  {{ color: {PALETTE['olive']}; font-weight: bold; }}
.card-box {{
  border: 1px solid {PALETTE['sand']};
  background-color: {PALETTE['cream']};
  padding: 10px 12px;
  margin-bottom: 12px;
}}
.small-note {{
  font-size: 7.8pt;
  color: {PALETTE['muted']};
}}
"""


def _esc(val: object) -> str:
    if val is None:
        return "—"
    return html.escape(str(val))


def _render_html_to_pdf(body_html: str, footer_label: str) -> bytes:
    """Render an HTML document to multi-page A4 PDF bytes with page numbers."""
    full_html = f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>{_BASE_CSS}</style></head><body>{body_html}</body></html>"
    writer = fitz.DocumentWriter if hasattr(fitz, "DocumentWriter") else None
    story = fitz.Story(html=full_html)
    mediabox = fitz.paper_rect("a4")
    where = mediabox + (34, 34, -34, -42)  # left, top, right, bottom margins

    buf_doc = fitz.open()
    # Use temp memory stream via DocumentWriter? In PyMuPDF, Story.write needs a DocumentWriter
    import io
    stream = io.BytesIO()
    if writer is not None:
        dw = fitz.DocumentWriter(stream)
        more = True
        while more:
            dev = dw.begin_page(mediabox)
            more, _ = story.place(where)
            story.draw(dev, None)
            dw.end_page()
        dw.close()
        stream.seek(0)
        buf_doc = fitz.open(stream=stream.read(), filetype="pdf")

    # Add uniform olive/sand footer bar + page numbers
    total_pages = len(buf_doc)
    for idx, page in enumerate(buf_doc, start=1):
        y_line = mediabox.height - 28
        page.draw_line(
            fitz.Point(34, y_line),
            fitz.Point(mediabox.width - 34, y_line),
            color=(188 / 255.0, 170 / 255.0, 148 / 255.0),
            width=0.9,
        )
        page.insert_text(
            fitz.Point(34, y_line + 12),
            footer_label,
            fontsize=7.5,
            color=(74 / 255.0, 73 / 255.0, 43 / 255.0),
        )
        page.insert_text(
            fitz.Point(mediabox.width - 90, y_line + 12),
            f"Page {idx} of {total_pages}",
            fontsize=7.5,
            color=(93 / 255.0, 90 / 255.0, 70 / 255.0),
        )

    out_bytes = buf_doc.tobytes(deflate=True)
    buf_doc.close()
    return out_bytes


def build_weather_report_pdf(forecast: WeatherForecast) -> bytes:
    """Create a branded Olive & Warm Sand multi-page PDF report for a WeatherForecast."""
    summary = forecast.summary or {}
    days = forecast.days or []
    start_date = forecast.forecast_from
    end_date = days[-1].date if days else start_date
    generated = datetime.now().strftime("%Y-%m-%d %H:%M IST")

    rows_html = []
    for i, d in enumerate(days):
        alt = " class='row-alt'" if i % 2 == 1 else ""
        try:
            weekday = datetime.strptime(d.date, "%Y-%m-%d").strftime("%a")
        except Exception:
            weekday = "—"
        t_range = (
            f"{d.temp_min_c:.1f} - {d.temp_max_c:.1f} C"
            if d.temp_min_c is not None and d.temp_max_c is not None
            else (f"{d.temp_max_c:.1f} C" if d.temp_max_c is not None else "—")
        )
        hum = f"{d.humidity_pct:.1f}%" if d.humidity_pct is not None else "—"
        risk_cls = "risk-high" if d.rain_risk == "High" else ("risk-mod" if d.rain_risk == "Moderate" else "risk-low")
        rows_html.append(
            f"<tr{alt}>"
            f"<td><b>{_esc(d.date)}</b></td>"
            f"<td>{_esc(weekday)}</td>"
            f"<td><b>{d.rain_probability_pct:.1f}%</b></td>"
            f"<td>{d.expected_rain_mm:.1f} mm</td>"
            f"<td>{_esc(t_range)}</td>"
            f"<td>{_esc(hum)}</td>"
            f"<td class='{risk_cls}'>{_esc(d.rain_risk)}</td>"
            f"<td class='small-note'>{_esc(d.source)}</td>"
            f"</tr>"
        )

    avg_t = f"{summary.get('avg_temp_max_c')} C" if summary.get("avg_temp_max_c") is not None else "—"
    body = f"""
    <div class="banner">
      <div class="banner-kicker">AgroTech Karnataka · Time-Series Agro-Meteorology</div>
      <div class="banner-title">{_esc(forecast.district)} District · {len(days)}-Day Weather Outlook</div>
      <div class="banner-sub">Forecast Period: {_esc(start_date)} to {_esc(end_date)} · Generated {generated}</div>
    </div>

    <div class="advisory-box">
      <b>Field Irrigation Advisory:</b> {_esc(summary.get('irrigation_advisory', 'Monitor crop moisture regularly.'))}
    </div>

    <table class="kpi-table">
      <tr>
        <td class="kpi-cell">
          <div class="kpi-label">Mean Rain Prob.</div>
          <div class="kpi-val">{_esc(summary.get('avg_rain_probability_pct', 0))}%</div>
          <div class="kpi-sub">Over {len(days)} days</div>
        </td>
        <td class="kpi-cell">
          <div class="kpi-label">Total Rainfall</div>
          <div class="kpi-val">{_esc(summary.get('total_expected_rain_mm', 0))} mm</div>
          <div class="kpi-sub">{_esc(summary.get('rainy_days_forecast', 0))} rainy days (&ge;35%)</div>
        </td>
        <td class="kpi-cell">
          <div class="kpi-label">Peak Daily Rain</div>
          <div class="kpi-val">{_esc(summary.get('max_rain_mm', 0))} mm</div>
          <div class="kpi-sub">Max expected 24h</div>
        </td>
        <td class="kpi-cell">
          <div class="kpi-label">Avg Max Temp</div>
          <div class="kpi-val">{_esc(avg_t)}</div>
          <div class="kpi-sub">Daily daytime high</div>
        </td>
      </tr>
    </table>

    <h2 class="sec-head">Daily Forecast Schedule ({_esc(start_date)} onward)</h2>
    <p class="small-note" style="margin: 0 0 8px 0;">
      Days 1-7 use XGBoost multi-horizon weather models calibrated to current seasonal conditions;
      Days 8+ use 34-year IMD district climatology aligned to exact calendar dates.
    </p>
    <table class="data-table">
      <thead>
        <tr>
          <th>Date</th>
          <th>Day</th>
          <th>Rain Prob</th>
          <th>Rain (mm)</th>
          <th>Temp Range</th>
          <th>Humidity</th>
          <th>Risk</th>
          <th>Source</th>
        </tr>
      </thead>
      <tbody>
        {''.join(rows_html)}
      </tbody>
    </table>
    """
    return _render_html_to_pdf(
        body,
        footer_label=f"AgroTech Karnataka · {forecast.district} {len(days)}-Day Weather Report · Starts {start_date}",
    )


def build_crop_recommendation_pdf(
    data: RecommendResponse,
    focus_crop: Optional[str] = None,
) -> bytes:
    """
    Create a branded Olive & Warm Sand multi-page PDF advisory report
    for Crop Recommendations, spotlighting `focus_crop` (or #1 ranked crop).
    """
    recs = data.recommendations or []
    selected = None
    if focus_crop:
        for r in recs:
            if r.crop.lower() == focus_crop.lower():
                selected = r
                break
    if selected is None and recs:
        selected = recs[0]

    generated = datetime.now().strftime("%Y-%m-%d %H:%M IST")
    title_crop = selected.crop.title() if selected else "Crop Advisory"

    # Build Reasons table for selected crop
    reasons_rows = []
    if selected:
        for i, rs in enumerate(selected.reasons or []):
            alt = " class='row-alt'" if i % 2 == 1 else ""
            st_cls = "risk-low" if rs.status == "OK" else "risk-mod"
            reasons_rows.append(
                f"<tr{alt}>"
                f"<td><b>{_esc(rs.feature)}</b></td>"
                f"<td>{_esc(rs.value)}</td>"
                f"<td>{_esc(rs.typical_range)}</td>"
                f"<td class='{st_cls}'>{_esc(rs.status)}</td>"
                f"</tr>"
            )

    # All ranked recommendations comparison table
    comp_rows = []
    for i, r in enumerate(recs):
        alt = " class='row-alt'" if i % 2 == 1 else ""
        is_focus = selected and r.crop.lower() == selected.crop.lower()
        mark = " <span class='badge-olive'>Selected</span>" if is_focus else ""
        yld = f"{r.yield_prediction.predicted_t_ha} t/ha" if r.yield_prediction else "—"
        dur = f"{r.duration_days} d" if r.duration_days else "—"
        comp_rows.append(
            f"<tr{alt}>"
            f"<td><b>#{r.rank}</b></td>"
            f"<td><b>{_esc(r.crop.title())}</b>{mark}</td>"
            f"<td><b>{round(r.suitability_score * 100)}%</b></td>"
            f"<td>{_esc(dur)}</td>"
            f"<td>{_esc(yld)}</td>"
            f"<td>{_esc(r.water_requirement)}</td>"
            f"<td class='small-note'>{_esc(r.profit_estimate)}</td>"
            f"</tr>"
        )

    # Growth stages table (when growth_plan exists and matches selected crop)
    growth_section = ""
    gp = data.growth_plan
    if gp and gp.stages and (not selected or gp.crop.lower() == selected.crop.lower()):
        gp_rows = []
        for i, st in enumerate(gp.stages):
            alt = " class='row-alt'" if i % 2 == 1 else ""
            gp_rows.append(
                f"<tr{alt}>"
                f"<td><b>{_esc(st.stage)}</b></td>"
                f"<td>{_esc(st.start_date)} to {_esc(st.end_date or 'TBD')}</td>"
                f"<td>{_esc(st.days_after_sowing)}</td>"
                f"<td>{_esc(st.kc)}</td>"
                f"<td>{_esc(st.water_need)}</td>"
                f"<td>{_esc(st.critical_irrigation)}</td>"
                f"</tr>"
            )
        growth_section = f"""
        <h2 class="sec-head">Phenological Growth Timeline — {_esc(gp.crop.title())}</h2>
        <p class="small-note" style="margin:0 0 6px 0;">
          Sowing Date: <b>{_esc(gp.sow_date)}</b> · Model: {_esc(gp.prediction_type)}
          {f" · Total Duration: ~{gp.total_duration_days} days" if gp.total_duration_days else ""}
        </p>
        <table class="data-table">
          <thead>
            <tr>
              <th>Growth Stage</th>
              <th>Calendar Window</th>
              <th>DAS</th>
              <th>Kc</th>
              <th>Water Need</th>
              <th>Critical Irrigation</th>
            </tr>
          </thead>
          <tbody>{''.join(gp_rows)}</tbody>
        </table>
        """

    # 15-day weather forecast snapshot
    wx_section = ""
    wf = data.weather_forecast
    if wf and wf.days:
        wx_sum = wf.summary or {}
        wx_rows = []
        for i, wd in enumerate(wf.days[:10]):
            alt = " class='row-alt'" if i % 2 == 1 else ""
            trng = f"{wd.temp_min_c} - {wd.temp_max_c} C" if wd.temp_max_c is not None else "—"
            wx_rows.append(
                f"<tr{alt}>"
                f"<td>{_esc(wd.date)}</td>"
                f"<td>{wd.rain_probability_pct:.1f}%</td>"
                f"<td>{wd.expected_rain_mm:.1f} mm</td>"
                f"<td>{_esc(trng)}</td>"
                f"<td>{_esc(wd.rain_risk)}</td>"
                f"</tr>"
            )
        wx_section = f"""
        <h2 class="sec-head">District Weather Outlook ({_esc(wf.district)} · from {_esc(wf.forecast_from)})</h2>
        <div class="advisory-box">
          <b>Irrigation Advisory:</b> {_esc(wx_sum.get('irrigation_advisory'))}
          &nbsp;|&nbsp; <b>15d Expected Rain:</b> {_esc(wx_sum.get('total_expected_rain_mm', 0))} mm
          &nbsp;|&nbsp; <b>Mean Rain Prob:</b> {_esc(wx_sum.get('avg_rain_probability_pct', 0))}%
        </div>
        <table class="data-table">
          <thead><tr><th>Date</th><th>Rain Prob</th><th>Expected Rain</th><th>Temp Range</th><th>Risk</th></tr></thead>
          <tbody>{''.join(wx_rows)}</tbody>
        </table>
        """

    # Selected crop detail card
    selected_block = ""
    if selected:
        pct = round(selected.suitability_score * 100)
        yld_txt = (
            f"{selected.yield_prediction.predicted_t_ha} t/ha"
            + (f" (District 3-yr avg: {selected.yield_prediction.district_avg_3yr_t_ha} t/ha)" if selected.yield_prediction.district_avg_3yr_t_ha else "")
            if selected.yield_prediction
            else "Not available"
        )
        selected_block = f"""
        <h2 class="sec-head">Respective Crop Spotlight — #{selected.rank} {_esc(selected.crop.title())}</h2>
        <div class="card-box">
          <table class="kpi-table" style="margin-bottom: 8px;">
            <tr>
              <td class="kpi-cell">
                <div class="kpi-label">Suitability</div>
                <div class="kpi-val">{pct}%</div>
                <div class="kpi-sub">Rank #{selected.rank} · {_esc(selected.season)}</div>
              </td>
              <td class="kpi-cell">
                <div class="kpi-label">Predicted Yield</div>
                <div class="kpi-val" style="font-size:11pt;">{_esc(selected.yield_prediction.predicted_t_ha if selected.yield_prediction else '—')} t/ha</div>
                <div class="kpi-sub">{_esc(f"Avg {selected.yield_prediction.district_avg_3yr_t_ha} t/ha" if selected.yield_prediction and selected.yield_prediction.district_avg_3yr_t_ha else 'District estimate')}</div>
              </td>
              <td class="kpi-cell">
                <div class="kpi-label">Cycle & Water</div>
                <div class="kpi-val" style="font-size:11pt;">{_esc(f"~{selected.duration_days} d" if selected.duration_days else '—')}</div>
                <div class="kpi-sub">{_esc(selected.water_requirement)}</div>
              </td>
              <td class="kpi-cell">
                <div class="kpi-label">Optimal Range</div>
                <div class="kpi-val" style="font-size:10pt;">{_esc(f"{selected.min_temp_c}-{selected.max_temp_c} C" if selected.min_temp_c else '—')}</div>
                <div class="kpi-sub">{_esc(f"{selected.min_rainfall_mm}-{selected.max_rainfall_mm} mm/yr" if selected.min_rainfall_mm else '')}</div>
              </td>
            </tr>
          </table>
          <p style="margin: 4px 0;"><b>Soil Match:</b> {_esc(selected.soil_suitability)}</p>
          <p style="margin: 4px 0;"><b>Cultivation Ease:</b> {_esc(selected.ease_of_growth)}</p>
          <p style="margin: 4px 0;"><b>Mandi & Returns:</b> {_esc(selected.market_demand)} {f"({selected.profit_estimate})" if selected.profit_estimate else ""}</p>
          <p style="margin: 4px 0 0 0;"><b>Yield Summary:</b> {_esc(yld_txt)}</p>
        </div>

        <table class="data-table">
          <thead>
            <tr>
              <th>Agronomic Parameter</th>
              <th>Observed Field Value</th>
              <th>Typical ICAR Range</th>
              <th>Assessment</th>
            </tr>
          </thead>
          <tbody>{''.join(reasons_rows)}</tbody>
        </table>
        """

    body = f"""
    <div class="banner">
      <div class="banner-kicker">AgroTech Karnataka · Crop & Yield Intelligence Report</div>
      <div class="banner-title">{_esc(title_crop)} Advisory — {_esc(data.location.taluk)}, {_esc(data.location.district)}</div>
      <div class="banner-sub">Season: {_esc(data.season)} · Agro Zone: {_esc(data.location.agro_zone)} · Generated {generated}</div>
    </div>

    <div class="meta-box">
      <b>Location & Agro-Zone:</b> {_esc(data.location.taluk)}, {_esc(data.location.district)} ({_esc(data.location.agro_zone)}, Zone #{data.location.agro_zone_no}, Rainfall {_esc(data.location.rainfall_range_mm)})<br/>
      <b>Soil Profile:</b> {_esc(data.location.dominant_soil)} · N: {data.soil.N} kg/ha · P: {data.soil.P} kg/ha · K: {data.soil.K} kg/ha · pH: {data.soil.ph} <span class="small-note">({_esc(data.soil.source)})</span><br/>
      <b>Seasonal Climate:</b> Temp {data.weather.temperature} C · Humidity {data.weather.humidity}% · Rainfall {data.weather.rainfall} mm/mo <span class="small-note">({_esc(data.weather.source)})</span>
    </div>

    {selected_block}

    <h2 class="sec-head">Ranked Crop Comparison ({len(recs)} Crops)</h2>
    <table class="data-table">
      <thead>
        <tr>
          <th>Rank</th>
          <th>Crop</th>
          <th>Score</th>
          <th>Duration</th>
          <th>Yield</th>
          <th>Water Req.</th>
          <th>Est. Returns</th>
        </tr>
      </thead>
      <tbody>{''.join(comp_rows)}</tbody>
    </table>

    {growth_section}
    {wx_section}
    """
    return _render_html_to_pdf(
        body,
        footer_label=f"AgroTech Karnataka · {title_crop} Advisory ({data.location.taluk}, {data.location.district})",
    )
