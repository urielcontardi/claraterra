"""Gerador de Dossiê Auditável 1-Clique (JSON + HTML self-contained + TRACES NT).

Combina atributos cadastrais do CAR, avaliação espacial (`assessment` / `assessment_v2`),
motor declarativo Rule-as-Code (`rules_engine.py`) e exportador EUDR TRACES NT
(`traces_nt.py`), produzindo evidência criptograficamente verificável (SHA-256).
"""

from __future__ import annotations

import hashlib
import html
import json
from datetime import date, datetime, timezone
from typing import Any

from urllib.parse import urlparse

from shapely.geometry import Point

from sicar_datahub.engine.assessment import (
    METHODOLOGY_SUMMARY,
    build_federal_sources_catalog,
    build_property_audit_links,
    compute_unified_verdict,
    extract_property_bbox,
    load_federal_sources_from_manifest,
)
from sicar_datahub.engine.rules_engine import RuleEngine
from sicar_datahub.engine.traces_nt import (
    TRACES_MAX_DDS_BYTES,
    TRACES_POLYGON_THRESHOLD_HA,
    build_traces_nt_feature,
    chunk_traces_nt_features,
    validate_traces_nt_feature,
)


def canonical_json_bytes(obj: dict[str, Any]) -> bytes:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def compute_dossier_sha256(dossier_json: dict[str, Any]) -> str:
    payload = {k: v for k, v in dossier_json.items() if k != "dossier_sha256"}
    return hashlib.sha256(canonical_json_bytes(payload)).hexdigest()


def verify_dossier_sha256(dossier_json: dict[str, Any]) -> bool:
    expected = dossier_json.get("dossier_sha256")
    if not isinstance(expected, str) or len(expected) != 64:
        return False
    return compute_dossier_sha256(dossier_json) == expected


def _build_property_traces_feature(
    item: dict[str, Any],
    *,
    producer_country: str = "BR",
    source_crs: str = "EPSG:4674",
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    area_raw = item.get("area") if item.get("area") is not None else item.get("area_ha")
    try:
        area_ha = float(area_raw) if area_raw is not None else 0.0
    except (TypeError, ValueError):
        area_ha = 0.0

    geom = item.get("geometry") or item.get("geometry_wkb")
    if geom is None and area_ha > 0 and area_ha <= TRACES_POLYGON_THRESHOLD_HA:
        lon = item.get("centroid_lon")
        lat = item.get("centroid_lat")
        if lon is not None and lat is not None:
            geom = Point(float(lon), float(lat))

    if geom is None or area_ha <= 0:
        return None, {
            "ready": False,
            "errors": ["Geometria ou área válida ausente para exportação TRACES NT"],
        }

    try:
        feature = build_traces_nt_feature(
            geom,
            area_ha=area_ha,
            cod_imovel=item.get("cod_imovel"),
            geoid=item.get("geoid"),
            producer_country=producer_country,
            source_crs=source_crs,
        )
        vres = validate_traces_nt_feature(feature)
        return (feature if vres.valid else None), {
            "ready": vres.valid,
            "geometry_type": feature["geometry"]["type"],
            "area_ha": feature["properties"]["Area"],
            "producer_country": feature["properties"]["ProducerCountry"],
            "errors": vres.errors,
        }
    except Exception as exc:
        return None, {
            "ready": False,
            "errors": [str(exc)],
        }


def build_dossier(
    items: dict[str, Any] | list[dict[str, Any]],
    *,
    assessments_by_code: dict[str, dict[str, Any]] | None = None,
    mte_status_by_code: dict[str, str] | None = None,
    rule_engine: RuleEngine | None = None,
    snapshot_sha256: str | None = None,
    execution_mode: str = "api_publica",
    producer_country: str = "BR",
    source_crs: str = "EPSG:4674",
    max_traces_bytes: int = TRACES_MAX_DDS_BYTES,
    reference_date: str | date | datetime | None = None,
    federal_sources: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Gera o pacote completo de Dossiê Auditável: dossier_json, dossier_html e traces_nt_chunks."""
    engine = rule_engine or RuleEngine()
    prop_list = [items] if isinstance(items, dict) else list(items)
    assessments_map = assessments_by_code or {}
    mte_map = mte_status_by_code or {}
    generated_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

    evaluated_items: list[dict[str, Any]] = []
    traces_features: list[dict[str, Any]] = []
    assessment_provenance = None

    summary_counters: dict[str, dict[str, int]] = {
        "cmn_5193_2024": {},
        "cmn_5267_2025_hooks": {},
        "cmn_5303_2026": {},
        "eudr_2025_2650": {},
        "bonus_verde_af": {},
    }
    total_area_ha = 0.0

    for raw_item in prop_list:
        code = str(raw_item.get("cod_imovel") or raw_item.get("geoid") or "DESCONHECIDO")
        assessment = (
            assessments_map.get(code)
            or raw_item.get("assessment_v2")
            or raw_item.get("assessment")
        )
        if assessment_provenance is None and isinstance(assessment, dict) and assessment.get("provenance"):
            assessment_provenance = assessment["provenance"]

        mte_status = mte_map.get(code) or raw_item.get("mte_lista_suja_status")
        feat, traces_status = _build_property_traces_feature(
            raw_item,
            producer_country=producer_country,
            source_crs=source_crs,
        )
        if feat is not None:
            traces_features.append(feat)

        evaluation = engine.evaluate_property(
            raw_item,
            assessment=assessment,
            mte_status=mte_status,
            reference_date=reference_date,
            traces_geometry_valid=traces_status["ready"],
        )

        area_val = raw_item.get("area") if raw_item.get("area") is not None else raw_item.get("area_ha")
        try:
            area_num = float(area_val) if area_val is not None else 0.0
        except (TypeError, ValueError):
            area_num = 0.0
        total_area_ha += max(0.0, area_num)

        sem = evaluation["semaphore_4_normas"]
        for norm_key in summary_counters:
            st = sem[norm_key]["status"]
            summary_counters[norm_key][st] = summary_counters[norm_key].get(st, 0) + 1

        # Metadados cadastrais sem campos pessoais (CPF/CNPJ jamais entra no dossiê!)
        verdict = compute_unified_verdict(raw_item, assessment)
        bbox = extract_property_bbox(raw_item)
        catalog_urls = (
            {
                s["key"]: s["catalog_url"]
                for s in federal_sources
                if isinstance(s, dict) and s.get("key") and s.get("catalog_url")
            }
            if federal_sources
            else None
        )
        audit_links = (
            build_property_audit_links(
                str(raw_item.get("cod_imovel") or ""),
                str(raw_item.get("uf") or ""),
                bbox,
                catalog_urls=catalog_urls,
            )
            if bbox is not None
            else {}
        )
        prop_summary = {
            "cod_imovel": raw_item.get("cod_imovel"),
            "geoid": raw_item.get("geoid"),
            "uf": raw_item.get("uf"),
            "municipio": raw_item.get("municipio"),
            "status_imovel": raw_item.get("status_imovel"),
            "condicao": raw_item.get("condicao"),
            "tipo_imovel": raw_item.get("tipo_imovel"),
            "area_ha": round(area_num, 4) if area_val is not None else None,
            "m_fiscal": raw_item.get("m_fiscal"),
            "overlap_pct": raw_item.get("overlap_pct"),
            "overlap_count": raw_item.get("overlap_count"),
            "data_atualizacao": raw_item.get("data_atualizacao"),
            "bbox": bbox,
        }

        evaluated_items.append({
            "property": prop_summary,
            "verdict_level": verdict["verdict_level"],
            "verdict_label": verdict["verdict_label"],
            "audit_links": audit_links,
            "semaphore_4_normas": sem,
            "asv_reconciliation_status": (
                assessment.get("asv_reconciliation_status")
                if isinstance(assessment, dict) and assessment.get("asv_reconciliation_status")
                else sem["cmn_5303_2026"]["openasv_status"]
            ),
            "layer_breakdown": evaluation["layer_breakdown"],
            "findings": evaluation["findings"],
            "unlocking_routes": evaluation["unlocking_routes"],
            "continuous_monitoring_manifest": evaluation["continuous_monitoring_manifest"],
            "traces_nt_status": traces_status,
        })

    traces_chunks = chunk_traces_nt_features(
        traces_features,
        max_bytes=max_traces_bytes,
        validate_each=True,
    )

    if federal_sources is not None:
        resolved_federal_sources = list(federal_sources)
    elif isinstance(assessment_provenance, dict) and isinstance(assessment_provenance.get("sources"), dict):
        # Usa as fontes reais embutidas no assessment_v2 quando presentes
        prov_sources = assessment_provenance["sources"]
        if any(k in prov_sources for k in ("ibama_embargo", "inpe_prodes", "openasv_sinaflor")):
            resolved_federal_sources = build_federal_sources_catalog(prov_sources)
        else:
            resolved_federal_sources = load_federal_sources_from_manifest()
    else:
        resolved_federal_sources = load_federal_sources_from_manifest()

    dossier_json: dict[str, Any] = {
        "schema_version": "2.0.0",
        "generator": "Claraterra",
        "generated_at_utc": generated_at,
        "execution_mode": execution_mode,
        "summary": {
            "total_properties": len(evaluated_items),
            "total_area_ha": round(total_area_ha, 4),
            "traces_nt_features_exported": len(traces_features),
            "traces_nt_chunks_count": len(traces_chunks),
            "semaphore_counts": summary_counters,
        },
        "provenance": {
            "ruleset_sha256": engine.ruleset_sha256,
            "rules": engine.rules_metadata(),
            "snapshot_sha256": snapshot_sha256,
            "assessment_provenance": assessment_provenance,
            "federal_sources": resolved_federal_sources,
            "methodology_summary": METHODOLOGY_SUMMARY,
            "traces_nt_chunks": [
                {
                    "filename": c["filename"],
                    "part_number": c["part_number"],
                    "total_parts": c["total_parts"],
                    "feature_count": c["feature_count"],
                    "byte_size": c["byte_size"],
                    "sha256": c["sha256"],
                }
                for c in traces_chunks
            ],
        },
        "disclaimers": [
            {"rule_id": pack.rule_id, "version": pack.version, "text": pack.disclaimer}
            for _, pack in sorted(engine.packs.items())
        ],
        "items": evaluated_items,
    }
    dossier_json["dossier_sha256"] = compute_dossier_sha256(dossier_json)
    dossier_html = render_dossier_html(dossier_json)

    return {
        "dossier_json": dossier_json,
        "dossier_html": dossier_html,
        "traces_nt_chunks": traces_chunks,
    }


def _badge_css_class(semaphore: str) -> str:
    return {
        "verde": "badge-green",
        "vermelho": "badge-red",
        "amarelo": "badge-amber",
    }.get(semaphore, "badge-neutral")


def _esc(val: Any) -> str:
    return html.escape("" if val is None else str(val), quote=True)


def _fmt_int_pt(val: int | None) -> str:
    if val is None:
        return "—"
    return f"{int(val):,}".replace(",", ".")


def format_dossier_overlap_area(area_ha: float | None, *, status: str | None = None) -> str:
    """Formata área de sobreposição evitando arredondamento enganoso 0,0 ha para lascas < 0,05 ha."""
    if area_ha is None:
        return "—"
    try:
        a = float(area_ha)
    except (TypeError, ValueError):
        return "—"
    if a <= 0:
        if status == "intersecao":
            return "< 1 m² (< 0,05 ha)"
        return "0,00 ha"
    if a < 0.05:
        m2 = round(a * 10_000)
        if m2 >= 1:
            return f"{_fmt_int_pt(m2)} m² (< 0,05 ha)"
        return "< 1 m² (< 0,05 ha)"
    return f"{a:,.2f} ha".replace(",", "_").replace(".", ",").replace("_", ".")


def format_dossier_overlap_pct(pct: float | None, *, status: str | None = None) -> str:
    """Formata percentual de sobreposição evitando 0,00% para lascas positivas minúsculas."""
    if pct is None:
        return "—"
    try:
        p = float(pct)
    except (TypeError, ValueError):
        return "—"
    if p <= 0:
        if status == "intersecao":
            return "< 0,01%"
        return "0,00%"
    if p < 0.01:
        return "< 0,01%"
    if p < 0.1:
        return f"{p:.2f}% (< 0,1%)".replace(".", ",")
    return f"{p:.2f}%".replace(".", ",")


def _fmt_snapshot_date(iso_str: str | None) -> str:
    if not iso_str:
        return "Não carregado"
    raw = str(iso_str).strip()
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        return f"{dt.strftime('%d/%m/%Y')}<br><small class=\"mono\">{dt.strftime('%Y-%m-%d %H:%M UTC')}</small>"
    except ValueError:
        return _esc(raw)


def _display_url_host(url: str | None) -> str:
    if not url:
        return "—"
    parsed = urlparse(url)
    host = parsed.netloc or url
    return host.removeprefix("www.")


def render_dossier_html(dossier_json: dict[str, Any]) -> str:
    """Renderiza dossiê HTML5 self-contained (offline-first, pronto para impressão em PDF)."""
    summary = dossier_json["summary"]
    prov = dossier_json["provenance"]
    items = dossier_json["items"]

    norm_titles = [
        ("cmn_5193_2024", "CMN 5.193/2024"),
        ("cmn_5267_2025_hooks", "CMN 5.267/2025"),
        ("cmn_5303_2026", "CMN 5.303/2026"),
        ("eudr_2025_2650", "EUDR 2025/2650"),
        ("bonus_verde_af", "Bônus Verde ≤ 4 MF"),
    ]

    item_sections: list[str] = []
    for idx, entry in enumerate(items, start=1):
        prop = entry["property"]
        sem = entry["semaphore_4_normas"]

        badges_html = []
        for nkey, nlabel in norm_titles:
            ndata = sem[nkey]
            bcls = _badge_css_class(ndata["semaphore"])
            badges_html.append(
                f'<div class="sem-pill {bcls}">'
                f'<span class="sem-title">{_esc(nlabel)}</span>'
                f'<span class="sem-status">{_esc(ndata["status"])}</span>'
                f"</div>"
            )

        layer_rows = []
        for lyr in entry["layer_breakdown"]:
            cls = lyr["classification"]
            c_class = (
                "cls-red" if cls == "impedimento_material"
                else "cls-amber" if cls in {"alerta_borda_revisao", "nao_coberto", "asv_nao_localizada_revisao_documental", "asv_camada_nao_coberta"}
                else "cls-green"
            )
            area_str = format_dossier_overlap_area(lyr["area_ha"], status=lyr["status"])
            pct_str = format_dossier_overlap_pct(lyr["pct"], status=lyr["status"])
            layer_rows.append(
                f"<tr>"
                f"<td><strong>{_esc(lyr['label'])}</strong><br><small class=\"mono\">{_esc(lyr['layer'])}</small></td>"
                f"<td>{_esc(lyr['coverage'])}</td>"
                f"<td>{_esc(lyr['status'])}</td>"
                f"<td class=\"num\">{_esc(area_str)}</td>"
                f"<td class=\"num\">{_esc(pct_str)}</td>"
                f"<td><span class=\"tag {c_class}\">{_esc(cls)}</span></td>"
                f"</tr>"
            )

        routes = entry["unlocking_routes"]
        if routes:
            route_rows = "\n".join(
                f"<tr>"
                f"<td class=\"mono\">{_esc(r['rule_id'])}</td>"
                f"<td><span class=\"tag\">{_esc(r['severity'])}</span></td>"
                f"<td>{_esc(r['action'])}</td>"
                f"</tr>"
                for r in routes
            )
            routes_block = (
                "<h4>Rotas de Destravamento e Encaminhamento</h4>"
                "<table><thead><tr><th>Norma</th><th>Severidade</th><th>Ação Recomendada</th></tr></thead>"
                f"<tbody>{route_rows}</tbody></table>"
            )
        else:
            routes_block = "<p class=\"muted\">Nenhum achado impeditivo ou ação de destravamento pendente neste recorte.</p>"

        manifest = entry.get("continuous_monitoring_manifest")
        manifest_block = ""
        if manifest:
            manifest_block = (
                '<div class="callout-amber">'
                "<h4>Manifesto de Monitoramento Contínuo de Safra (CMN 5.267/2025 · &gt; 300 ha)</h4>"
                f'<pre class="manifest-pre">{_esc(json.dumps(manifest, indent=2, ensure_ascii=False))}</pre>'
                "</div>"
            )

        cmn5193 = sem["cmn_5193_2024"]
        embargo_note = ""
        if cmn5193["embargo_transition"]["applicable"]:
            embargo_note = (
                f'<div class="callout-amber"><strong>Transição de Embargos (até {_esc(cmn5193["embargo_transition"]["transition_until"])}):</strong> '
                f'{_esc(cmn5193["embargo_transition"]["note"])}</div>'
            )

        mte_box = (
            f'<div class="callout-neutral"><strong>Lista Suja MTE:</strong> '
            f'<span class="mono">{_esc(cmn5193["mte_lista_suja_status"])}</span> — '
            f'{_esc(cmn5193["mte_lista_suja_disclaimer"])}</div>'
        )

        cmn5303 = sem["cmn_5303_2026"]
        cmn5303_box = (
            f'<div class="callout-neutral">'
            f'<strong>CMN 5.303/2026 (PRODES pós-31/07/2019):</strong> '
            f'Faixa {_esc(cmn5303["enforcement_label"])} · Vigência: <span class="mono">{_esc(cmn5303["enforcement_date"] or "N/D")}</span> · '
            f'Camada 7 OpenASV-SINAFLOR (neutra): <strong>{_esc(cmn5303["openasv_label"])}</strong>.<br>'
            f'<small>Instrumentos aceitos para desbloqueio: {_esc(" | ".join(cmn5303["accepted_unlock_instruments"]))}</small>'
            f"</div>"
        )

        bonus = sem["bonus_verde_af"]
        bonus_box = (
            f'<div class="callout-green">'
            f'<strong>Modo Bônus Verde (≤ 4 MF · {_esc(bonus["classification_tier"])}):</strong> '
            f'{"Elegível na Triagem Nível 1" if bonus["eligible"] else "Não elegível neste recorte"} — '
            f'{_esc(bonus["explicit_non_substitution_notice"])}'
            f"</div>"
        )

        item_sections.append(
            f'<section class="card property-card">'
            f'<div class="prop-header">'
            f'<div><span class="eyebrow">Imóvel #{idx}</span>'
            f'<h2>{_esc(prop.get("cod_imovel") or "Sem código CAR")}</h2>'
            f'<div class="prop-meta">'
            f'<span>GeoID: <strong class="mono">{_esc(prop.get("geoid") or "N/D")}</strong></span>'
            f'<span>UF/Município: <strong>{_esc(prop.get("uf"))} · {_esc(prop.get("municipio"))}</strong></span>'
            f'<span>Status: <strong>{_esc(prop.get("status_imovel"))}</strong></span>'
            f'<span>Tipo: <strong>{_esc(prop.get("tipo_imovel"))}</strong></span>'
            f'<span>Área: <strong>{_esc(prop.get("area_ha"))} ha</strong></span>'
            f'<span>Módulos Fiscais: <strong>{_esc(prop.get("m_fiscal"))} MF</strong></span>'
            f"</div></div>"
            f"</div>"
            f'<div class="semaphore-grid">{"".join(badges_html)}</div>'
            f"{mte_box}{embargo_note}{cmn5303_box}{bonus_box}{manifest_block}"
            f"<h4>Detalhamento por Camada Territorial e Ambiental</h4>"
            f"<table><thead><tr><th>Camada</th><th>Cobertura</th><th>Status</th><th class=\"num\">Área (ha)</th><th class=\"num\">% Imóvel</th><th>Classificação</th></tr></thead>"
            f'<tbody>{"".join(layer_rows)}</tbody></table>'
            f"{routes_block}"
            f"</section>"
        )

    rule_rows = "\n".join(
        f"<tr>"
        f"<td class=\"mono\">{_esc(rm['rule_id'])}</td>"
        f"<td class=\"mono\">{_esc(rm['version'])}</td>"
        f"<td>{_esc(rm['effective_date'])}</td>"
        f"<td>{_esc(rm['cutoff_date'])}</td>"
        f"<td class=\"mono hash-cell\">{_esc(rm['sha256'])}</td>"
        f"</tr>"
        for rm in prov["rules"].values()
    )

    federal_sources = prov.get("federal_sources") or load_federal_sources_from_manifest()
    single_audit_links = (
        items[0].get("audit_links")
        if len(items) == 1 and isinstance(items[0].get("audit_links"), dict)
        else {}
    )
    single_cod = items[0]["property"].get("cod_imovel") if len(items) == 1 else None

    source_row_parts: list[str] = []
    sicar_link = single_audit_links.get("sicar_official") if single_audit_links else None
    if isinstance(sicar_link, dict) and sicar_link.get("url"):
        sicar_url = sicar_link["url"]
        sicar_cat = sicar_link.get("catalog_url") or "https://consultapublica.car.gov.br/publico/imoveis/index"
        sicar_label = sicar_link.get("dossier_action_label") or "Ficha WFS oficial no SICAR GeoServer"
        source_row_parts.append(
            f'<tr class="sicar-audit-row">'
            f'<td><strong>Ficha oficial no SICAR GeoServer</strong>'
            f'<br><small class="muted">Consulta WFS JSON direta dos atributos oficiais deste imóvel (<span class="mono">{_esc(single_cod or "CAR")}</span>).</small></td>'
            f'<td class="nowrap"><strong>SICAR / MGI</strong></td>'
            f'<td><a class="src-link" href="{_esc(sicar_url)}" target="_blank" rel="noopener noreferrer">{_esc(sicar_label)} &#8599;</a>'
            f'<br><a class="src-catalog-link" href="{_esc(sicar_cat)}" target="_blank" rel="noopener noreferrer">Portal: {_esc(_display_url_host(sicar_cat))}</a></td>'
            f'<td class="nowrap">Ao vivo (WFS)</td>'
            f'<td class="num mono">1 imóvel</td>'
            f'<td class="mono muted nowrap">Ao vivo (JSON)</td>'
            f'</tr>'
        )

    mapbiomas_link = single_audit_links.get("mapbiomas_alerta") if single_audit_links else None
    single_has_prodes_hit = (
        len(items) == 1
        and any(
            lyr.get("layer") in {"prodes_2019", "prodes_2021"} and lyr.get("status") == "intersecao"
            for lyr in (items[0].get("layer_breakdown") or [])
        )
    )

    for src in federal_sources:
        key = src.get("key") or ""
        deep = single_audit_links.get(key) if single_audit_links else None
        catalog_url = src.get("catalog_url") or (deep.get("catalog_url") if isinstance(deep, dict) else None) or "#"
        if isinstance(deep, dict) and deep.get("url"):
            primary_url = deep["url"]
            primary_label = deep.get("dossier_action_label") or deep.get("action_label") or _display_url_host(primary_url)
            extra_mapbiomas = ""
            if key == "inpe_prodes" and single_has_prodes_hit and isinstance(mapbiomas_link, dict) and mapbiomas_link.get("url"):
                mb_label = mapbiomas_link.get("dossier_action_label") or "MapBiomas Alerta (satélite)"
                extra_mapbiomas = (
                    f'<br><a class="src-catalog-link" href="{_esc(mapbiomas_link["url"])}" target="_blank" rel="noopener noreferrer">'
                    f'{_esc(mb_label)} &#8599;</a>'
                )
            url_cell_html = (
                f'<a class="src-link" href="{_esc(primary_url)}" target="_blank" rel="noopener noreferrer">{_esc(primary_label)} &#8599;</a>'
                f'{extra_mapbiomas}'
                f'<br><a class="src-catalog-link" href="{_esc(catalog_url)}" target="_blank" rel="noopener noreferrer">Catálogo: {_esc(_display_url_host(catalog_url))}</a>'
            )
        else:
            url_cell_html = (
                f'<a class="src-link" href="{_esc(catalog_url)}" target="_blank" rel="noopener noreferrer">{_esc(_display_url_host(catalog_url))} &#8599;</a>'
            )

        source_row_parts.append(
            f"<tr>"
            f"<td><strong>{_esc(src.get('label') or key)}</strong>"
            f"<br><small class=\"muted\">{_esc(src.get('methodology_note') or '')}</small></td>"
            f"<td class=\"nowrap\"><strong>{_esc(src.get('agency') or '—')}</strong></td>"
            f"<td>{url_cell_html}</td>"
            f"<td class=\"nowrap\">{_fmt_snapshot_date(src.get('retrieved_at_utc'))}</td>"
            f"<td class=\"num mono\">{_esc(_fmt_int_pt(src.get('valid_polygons')))}</td>"
            f"<td class=\"mono hash-cell\">{_esc(src.get('sha256') or '—')}</td>"
            f"</tr>"
        )

    source_rows = "\n".join(source_row_parts)
    methodology_note = prov.get("methodology_summary") or METHODOLOGY_SUMMARY

    disclaimer_items = "\n".join(
        f'<li><strong>{_esc(d["rule_id"])} (v{_esc(d["version"])}):</strong> {_esc(d["text"])}</li>'
        for d in dossier_json["disclaimers"]
    )

    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Dossiê Auditável Claraterra</title>
<link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='8' fill='%23111D18'/%3E%3Cpath d='M16 5.5L26 11.2V20.8L16 26.5L6 20.8V11.2L16 5.5Z' fill='none' stroke='%23A7D7B8' stroke-width='2' stroke-linejoin='round'/%3E%3Cpath d='M9.5 19.5C12.2 15.6 19.8 15.6 22.5 19.5' fill='none' stroke='%23A7D7B8' stroke-width='2' stroke-linecap='round'/%3E%3Ccircle cx='16' cy='12.2' r='2.4' fill='%23A7D7B8'/%3E%3C/svg%3E">
<style>
  :root {{
    --bg: #F6F8F5;
    --surface: #FFFFFF;
    --ink: #0D1B16;
    --muted: #4A5D55;
    --border: #D5DFD9;
    --green: #166534;
    --green-bg: #ECFDF3;
    --red: #B91C1C;
    --red-bg: #FEF2F2;
    --amber: #B45309;
    --amber-bg: #FFFBEB;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    padding: 32px 24px;
    background: var(--bg);
    color: var(--ink);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    line-height: 1.5;
  }}
  .container {{ max-width: 1120px; margin: 0 auto; }}
  header.doc-header {{
    background: var(--ink);
    color: #F6F8F5;
    padding: 28px 32px;
    border-radius: 12px;
    margin-bottom: 24px;
  }}
  header.doc-header h1 {{ margin: 4px 0 8px; font-size: 1.65rem; letter-spacing: -0.02em; }}
  .eyebrow {{
    text-transform: uppercase;
    font-size: 0.72rem;
    letter-spacing: 0.08em;
    font-weight: 700;
    color: #166534;
  }}
  header.doc-header .eyebrow {{ color: #86EFAC; }}
  .header-meta {{
    display: flex;
    flex-wrap: wrap;
    gap: 16px;
    font-size: 0.84rem;
    color: #D5DFD9;
    margin-top: 12px;
  }}
  .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; font-size: 0.85em; }}
  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
    gap: 14px;
    margin-bottom: 24px;
  }}
  .kpi {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 16px 18px;
  }}
  .kpi-label {{ font-size: 0.78rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.05em; }}
  .kpi-value {{ font-size: 1.45rem; font-weight: 700; margin-top: 4px; color: var(--ink); }}
  .card {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 24px;
    margin-bottom: 22px;
  }}
  .prop-header h2 {{ margin: 4px 0 10px; font-size: 1.25rem; word-break: break-all; }}
  .prop-meta {{ display: flex; flex-wrap: wrap; gap: 14px; font-size: 0.88rem; color: var(--muted); }}
  .semaphore-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(185px, 1fr));
    gap: 10px;
    margin: 18px 0;
  }}
  .sem-pill {{
    border-radius: 8px;
    padding: 10px 12px;
    border: 1px solid var(--border);
    display: flex;
    flex-direction: column;
    gap: 4px;
  }}
  .sem-title {{ font-size: 0.75rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.04em; }}
  .sem-status {{ font-size: 0.82rem; font-weight: 600; word-break: break-word; }}
  .badge-green {{ background: var(--green-bg); border-color: #86EFAC; color: var(--green); }}
  .badge-red {{ background: var(--red-bg); border-color: #FCA5A5; color: var(--red); }}
  .badge-amber {{ background: var(--amber-bg); border-color: #FCD34D; color: var(--amber); }}
  .badge-neutral {{ background: #F1F5F3; border-color: var(--border); color: var(--muted); }}
  table {{ width: 100%; border-collapse: collapse; margin: 12px 0 18px; font-size: 0.86rem; }}
  th, td {{ text-align: left; padding: 9px 10px; border-bottom: 1px solid var(--border); vertical-align: top; }}
  th {{ background: #F0F4F1; font-weight: 700; color: var(--ink); }}
  td.num, th.num {{ text-align: right; white-space: nowrap; }}
  .hash-cell {{ word-break: break-all; font-size: 0.76rem; }}
  .tag {{
    display: inline-block;
    padding: 2px 8px;
    border-radius: 999px;
    font-size: 0.76rem;
    font-weight: 600;
    background: #EDF2EF;
    color: var(--ink);
  }}
  .cls-green {{ background: var(--green-bg); color: var(--green); }}
  .cls-red {{ background: var(--red-bg); color: var(--red); }}
  .cls-amber {{ background: var(--amber-bg); color: var(--amber); }}
  .callout-neutral, .callout-amber, .callout-green {{
    border-radius: 8px;
    padding: 12px 14px;
    margin: 10px 0;
    font-size: 0.86rem;
    border-left: 4px solid var(--border);
    background: #F4F7F5;
  }}
  .callout-amber {{ border-left-color: var(--amber); background: var(--amber-bg); }}
  .callout-green {{ border-left-color: var(--green); background: var(--green-bg); }}
  .manifest-pre {{
    margin: 8px 0 0;
    padding: 10px;
    background: #FFFFFF;
    border: 1px solid var(--border);
    border-radius: 6px;
    overflow-x: auto;
    font-size: 0.78rem;
  }}
  .muted {{ color: var(--muted); font-size: 0.88rem; }}
  .nowrap {{ white-space: nowrap; }}
  .table-wrap {{ overflow-x: auto; }}
  .src-link {{ color: var(--green); font-weight: 600; text-decoration: none; white-space: nowrap; font-size: 0.82rem; }}
  .src-link:hover {{ text-decoration: underline; }}
  .src-catalog-link {{ color: var(--muted); font-weight: 500; text-decoration: none; white-space: nowrap; font-size: 0.74rem; }}
  .src-catalog-link:hover {{ color: var(--ink); text-decoration: underline; }}
  tr.sicar-audit-row td {{ background: #F4F9F5; }}
  h3, h4 {{ margin: 16px 0 8px; color: var(--ink); }}
  ul.disclaimers {{ padding-left: 20px; font-size: 0.84rem; color: var(--muted); }}
  ul.disclaimers li {{ margin-bottom: 8px; }}
  @media print {{
    body {{ background: #FFFFFF; padding: 0; }}
    .card {{ break-inside: avoid; border: 1px solid #CCCCCC; }}
  }}
</style>
</head>
<body>
<div class="container">
  <header class="doc-header">
    <div class="eyebrow">Claraterra · Dossiê Normativo Auditável</div>
    <h1>Relatório Executivo 4-Normas + Bônus Verde &amp; EUDR TRACES NT</h1>
    <div class="header-meta">
      <span>Gerado em (UTC): <strong class="mono">{_esc(dossier_json["generated_at_utc"])}</strong></span>
      <span>Modo de Execução: <strong class="mono">{_esc(dossier_json["execution_mode"])}</strong></span>
      <span>SHA-256 Dossiê: <strong class="mono">{_esc(dossier_json["dossier_sha256"])}</strong></span>
    </div>
  </header>

  <section class="kpi-grid">
    <div class="kpi"><div class="kpi-label">Imóveis Avaliados</div><div class="kpi-value">{summary["total_properties"]}</div></div>
    <div class="kpi"><div class="kpi-label">Área Total</div><div class="kpi-value">{summary["total_area_ha"]:,.2f} ha</div></div>
    <div class="kpi"><div class="kpi-label">Feições TRACES NT</div><div class="kpi-value">{summary["traces_nt_features_exported"]} ({summary["traces_nt_chunks_count"]} parte(s))</div></div>
    <div class="kpi"><div class="kpi-label">SHA-256 Regras YAML</div><div class="kpi-value mono" style="font-size:0.85rem;word-break:break-all;">{_esc(prov["ruleset_sha256"][:24])}…</div></div>
  </section>

  {"".join(item_sections)}

  <section class="card">
    <span class="eyebrow">Trilha Criptográfica de Auditoria</span>
    <h3>Pacotes Normativos YAML Executados (Rule-as-Code)</h3>
    <p class="muted">
      Hash combinado do conjunto de regras: <strong class="mono">{_esc(prov["ruleset_sha256"])}</strong><br>
      Hash do snapshot de dados: <strong class="mono">{_esc(prov.get("snapshot_sha256") or "nao_informado")}</strong><br>
      Hash canônico deste dossiê: <strong class="mono">{_esc(dossier_json["dossier_sha256"])}</strong>
    </p>
    <table>
      <thead><tr><th>Regra</th><th>Versão</th><th>Vigência</th><th>Data de Corte</th><th>SHA-256 (YAML)</th></tr></thead>
      <tbody>{rule_rows}</tbody>
    </table>
  </section>

  <section class="card">
    <span class="eyebrow">Proveniência Territorial · EPSG:6933</span>
    <h3>Proveniência e Auditoria das 7 Bases Federais</h3>
    <p class="muted">{_esc(methodology_note)}</p>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Base Federal</th>
            <th>Órgão</th>
            <th>Auditoria Oficial da Área</th>
            <th>Snapshot</th>
            <th class="num">Polígonos Oficiais</th>
            <th>SHA-256 (Base)</th>
          </tr>
        </thead>
        <tbody>{source_rows}</tbody>
      </table>
    </div>
  </section>

  <section class="card">
    <span class="eyebrow">Limites Técnicos &amp; Responsabilidade Normativa</span>
    <h3>Avisos Legais e Calibração Técnica</h3>
    <ul class="disclaimers">{disclaimer_items}</ul>
  </section>
</div>
</body>
</html>
"""
