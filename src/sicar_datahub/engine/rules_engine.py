"""Motor declarativo Rule-as-Code (YAML + SHA-256) do CAR-ZeroLoad C1 v2.

Avalia imóveis rurais contra cinco pacotes normativos versionados:
- CMN 5.193/2024 (MCR 2-9 — substitui a revogada CMN 5.081/2023)
- CMN 5.267/2025 (MCR 2-7 — gatilho > 300 ha + Manifesto de Monitoramento Contínuo)
- CMN 5.303/2026 (MCR 2-9 — escalonamento PRODES pós-31/07/2019 + Camada 7 OpenASV-SINAFLOR neutra)
- EUDR 2025/2650 (corte 31/12/2020 + TRACES NT + calendário 2026/2027)
- Bônus Verde · Agricultura Familiar <= 4 MF (triagem nível 1 — nunca substitui APP/RL 5 m)
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

import yaml


DEFAULT_RULES_DIR = Path(__file__).resolve().parents[3] / "rules"

REQUIRED_RULE_FILES = (
    "cmn_5193_2024.yaml",
    "cmn_5267_2025_hooks.yaml",
    "cmn_5303_2026.yaml",
    "eudr_2025_2650.yaml",
    "bonus_verde_af.yaml",
)

REQUIRED_RULE_METADATA = (
    "rule_id",
    "version",
    "jurisdiction",
    "effective_date",
    "legal_basis",
    "cutoff_date",
    "disclaimer",
)

VALID_MTE_STATUSES = frozenset({
    "nao_verificado_sem_cpf",
    "verificado_local_limpo",
    "impedimento_mte_local",
})

LAYER_ALIASES: dict[str, tuple[str, ...]] = {
    "funai_ti": ("funai_ti", "ti_funai"),
    "icmbio_uc": ("icmbio_uc", "uc_icmbio"),
    "quilombola": ("quilombola", "incra_quilombola", "territorio_quilombola"),
    "cnfp_b": ("cnfp_b", "sfb_cnfp_b", "floresta_publica_b"),
    "ibama_embargo": ("ibama_embargo", "embargo_ibama", "ibama"),
    "prodes_2019": ("prodes_2019", "prodes_pos_2019", "prodes_post_2019"),
    "prodes_2021": ("prodes_2021", "prodes_pos_2020", "prodes_post_2020", "prodes_eudr"),
    "openasv_sinaflor": ("openasv_sinaflor", "asv_sinaflor", "sinaflor_asv", "openasv"),
}


@dataclass(frozen=True)
class RulePack:
    rule_id: str
    version: str
    jurisdiction: str
    effective_date: str
    legal_basis: str
    cutoff_date: str
    disclaimer: str
    filename: str
    sha256: str
    raw_data: dict[str, Any]

    def metadata_dict(self) -> dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "version": self.version,
            "jurisdiction": self.jurisdiction,
            "effective_date": self.effective_date,
            "legal_basis": self.legal_basis,
            "cutoff_date": self.cutoff_date,
            "filename": self.filename,
            "sha256": self.sha256,
        }


def _finite_float(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) else None


def _parse_reference_date(ref: str | date | datetime | None) -> date:
    if ref is None:
        return datetime.now(timezone.utc).date()
    if isinstance(ref, datetime):
        return ref.date()
    if isinstance(ref, date):
        return ref
    return date.fromisoformat(str(ref).strip()[:10])


def _extract_bbox(item: dict[str, Any]) -> list[float] | None:
    coords = [_finite_float(item.get(k)) for k in ("xmin", "ymin", "xmax", "ymax")]
    if all(v is not None for v in coords):
        return [round(float(v), 6) for v in coords]  # type: ignore[arg-type]
    bbox = item.get("bbox")
    if isinstance(bbox, (list, tuple)) and len(bbox) == 4:
        parsed = [_finite_float(v) for v in bbox]
        if all(v is not None for v in parsed):
            return [round(float(v), 6) for v in parsed]  # type: ignore[arg-type]
    geom = item.get("geometry")
    if isinstance(geom, dict) and geom.get("coordinates"):
        xs: list[float] = []
        ys: list[float] = []

        def _walk(node: Any) -> None:
            if isinstance(node, (list, tuple)) and node:
                if isinstance(node[0], (int, float)) and len(node) >= 2:
                    x, y = _finite_float(node[0]), _finite_float(node[1])
                    if x is not None and y is not None:
                        xs.append(x)
                        ys.append(y)
                else:
                    for child in node:
                        _walk(child)

        _walk(geom.get("coordinates"))
        if xs and ys:
            return [round(min(xs), 6), round(min(ys), 6), round(max(xs), 6), round(max(ys), 6)]
    return None


def _normalize_themes(
    item: dict[str, Any],
    assessment: dict[str, Any] | None = None,
) -> dict[str, dict[str, Any]]:
    """Extrai métricas por camada a partir de assessment v1/v2, dict plano ou colunas Parquet."""
    source = assessment
    if source is None:
        source = item.get("assessment_v2") or item.get("assessment")

    raw_themes: dict[str, Any] = {}
    if isinstance(source, dict):
        if isinstance(source.get("themes"), dict):
            raw_themes.update(source["themes"])
        else:
            # Permite passar dicionário de temas diretamente ou registro Parquet plano.
            for canonical, aliases in LAYER_ALIASES.items():
                for alias in aliases:
                    if isinstance(source.get(alias), dict):
                        raw_themes[alias] = source[alias]
                    elif f"{alias}_coverage" in source or f"{alias}_status" in source:
                        raw_themes[alias] = {
                            "coverage": source.get(f"{alias}_coverage"),
                            "status": source.get(f"{alias}_status"),
                            "count": source.get(f"{alias}_count"),
                            "area_ha": source.get(f"{alias}_area_ha"),
                            "pct": source.get(f"{alias}_pct"),
                            "reason": source.get(f"{alias}_reason"),
                        }

    normalized: dict[str, dict[str, Any]] = {}
    for canonical, aliases in LAYER_ALIASES.items():
        found = None
        for alias in aliases:
            if alias in raw_themes and isinstance(raw_themes[alias], dict):
                found = raw_themes[alias]
                break
        if found is None:
            normalized[canonical] = {
                "coverage": "nao_coberto",
                "status": "nao_avaliado",
                "count": None,
                "area_ha": None,
                "pct": None,
                "reason": "camada_nao_disponivel_no_recorte",
            }
        else:
            coverage = str(found.get("coverage") or "nao_coberto").strip().lower()
            status = str(found.get("status") or "nao_avaliado").strip().lower()
            normalized[canonical] = {
                "coverage": coverage,
                "status": status,
                "count": found.get("count"),
                "area_ha": _finite_float(found.get("area_ha")),
                "pct": _finite_float(found.get("pct")),
                "reason": found.get("reason"),
            }
    return normalized


class RuleEngine:
    """Motor determinístico que carrega e executa regras declarativas YAML."""

    def __init__(self, rules_dir: Path | str | None = None) -> None:
        self.rules_dir = Path(rules_dir) if rules_dir is not None else DEFAULT_RULES_DIR
        self.packs: dict[str, RulePack] = {}
        self._load_rules()

    def _load_rules(self) -> None:
        if not self.rules_dir.is_dir():
            raise FileNotFoundError(f"Diretório de regras não encontrado: {self.rules_dir}")
        for filename in REQUIRED_RULE_FILES:
            path = self.rules_dir / filename
            if not path.is_file():
                raise FileNotFoundError(f"Arquivo de regra obrigatório ausente: {path}")
            raw_bytes = path.read_bytes()
            digest = hashlib.sha256(raw_bytes).hexdigest()
            data = yaml.safe_load(raw_bytes.decode("utf-8"))
            if not isinstance(data, dict):
                raise ValueError(f"YAML inválido em {path}: raiz deve ser um mapeamento")
            missing = [k for k in REQUIRED_RULE_METADATA if not data.get(k)]
            if missing:
                raise ValueError(f"Metadados obrigatórios ausentes em {path}: {missing}")
            pack = RulePack(
                rule_id=str(data["rule_id"]),
                version=str(data["version"]),
                jurisdiction=str(data["jurisdiction"]),
                effective_date=str(data["effective_date"]),
                legal_basis=str(data["legal_basis"]),
                cutoff_date=str(data["cutoff_date"]),
                disclaimer=str(data["disclaimer"]),
                filename=filename,
                sha256=digest,
                raw_data=data,
            )
            self.packs[pack.rule_id] = pack

        canonical_hashes = json.dumps(
            {rid: pack.sha256 for rid, pack in sorted(self.packs.items())},
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        self.ruleset_sha256 = hashlib.sha256(canonical_hashes).hexdigest()

    def rules_metadata(self) -> dict[str, dict[str, Any]]:
        return {rid: pack.metadata_dict() for rid, pack in sorted(self.packs.items())}

    @staticmethod
    def classify_layer(
        metrics: dict[str, Any],
        *,
        max_sliver_area_ha: float = 0.5,
        max_sliver_pct: float = 1.0,
    ) -> dict[str, Any]:
        coverage = metrics.get("coverage", "nao_coberto")
        status = metrics.get("status", "nao_avaliado")
        area_ha = _finite_float(metrics.get("area_ha"))
        pct = _finite_float(metrics.get("pct"))

        if coverage != "coberto" or status == "nao_avaliado":
            classification = "nao_coberto"
        elif status == "sem_intersecao":
            classification = "sem_intersecao"
        elif status == "intersecao":
            if (
                area_ha is not None
                and pct is not None
                and area_ha < max_sliver_area_ha
                and pct < max_sliver_pct
            ):
                classification = "alerta_borda_revisao"
            else:
                classification = "impedimento_material"
        else:
            classification = "nao_coberto"

        return {
            "coverage": coverage,
            "status": status,
            "count": metrics.get("count"),
            "area_ha": round(area_ha, 4) if area_ha is not None else None,
            "pct": round(pct, 4) if pct is not None else None,
            "reason": metrics.get("reason"),
            "classification": classification,
        }

    def evaluate_property(
        self,
        item: dict[str, Any],
        assessment: dict[str, Any] | None = None,
        *,
        mte_status: str | None = None,
        reference_date: str | date | datetime | None = None,
        traces_geometry_valid: bool | None = None,
    ) -> dict[str, Any]:
        resolved_mte = mte_status or "nao_verificado_sem_cpf"
        if resolved_mte not in VALID_MTE_STATUSES:
            raise ValueError(
                f"mte_status inválido '{resolved_mte}'. Valores permitidos: {sorted(VALID_MTE_STATUSES)}"
            )

        ref_date = _parse_reference_date(reference_date)
        themes = _normalize_themes(item, assessment)
        area_ha = _finite_float(item.get("area") if item.get("area") is not None else item.get("area_ha"))
        m_fiscal = _finite_float(item.get("m_fiscal"))
        status_imovel = str(item.get("status_imovel") or "").strip().upper()
        tipo_imovel = str(item.get("tipo_imovel") or "").strip().upper()

        cmn5193 = self._eval_cmn_5193(
            status_imovel=status_imovel,
            themes=themes,
            mte_status=resolved_mte,
        )
        cmn5267 = self._eval_cmn_5267(item=item, area_ha=area_ha)
        cmn5303 = self._eval_cmn_5303(m_fiscal=m_fiscal, themes=themes, ref_date=ref_date)
        eudr = self._eval_eudr(
            area_ha=area_ha,
            m_fiscal=m_fiscal,
            themes=themes,
            ref_date=ref_date,
            traces_geometry_valid=traces_geometry_valid,
        )
        bonus_verde = self._eval_bonus_verde(
            tipo_imovel=tipo_imovel,
            status_imovel=status_imovel,
            m_fiscal=m_fiscal,
            themes=themes,
            cmn5193_result=cmn5193,
            mte_status=resolved_mte,
        )

        # Tabela unificada de camadas avaliadas
        layer_labels = self.packs["CMN_5193_2024"].raw_data.get("layer_labels", {})
        sliver_cfg = self.packs["CMN_5193_2024"].raw_data["border_sliver_threshold"]
        max_sliver_ha = float(sliver_cfg["max_area_ha"])
        max_sliver_pct = float(sliver_cfg["max_pct"])

        layer_breakdown = []
        extra_labels = {
            "prodes_2021": "Desmatamento PRODES pós-31/12/2020 (EUDR / INPE)",
            "openasv_sinaflor": "Camada 7 · OpenASV-SINAFLOR (informativa neutra)",
        }
        for layer_key in (
            "funai_ti",
            "icmbio_uc",
            "quilombola",
            "cnfp_b",
            "ibama_embargo",
            "prodes_2019",
            "prodes_2021",
            "openasv_sinaflor",
        ):
            classified = self.classify_layer(
                themes[layer_key],
                max_sliver_area_ha=max_sliver_ha,
                max_sliver_pct=max_sliver_pct,
            )
            if layer_key == "openasv_sinaflor":
                classified["classification"] = cmn5303["openasv_status"]
            layer_breakdown.append({
                "layer": layer_key,
                "label": layer_labels.get(layer_key) or extra_labels.get(layer_key, layer_key),
                **classified,
            })

        findings = (
            cmn5193["findings"]
            + cmn5267["findings"]
            + cmn5303["findings"]
            + eudr["findings"]
            + bonus_verde["findings"]
        )

        # Rotas de destravamento deduplicadas mantendo ordem determinística
        unlocking_routes: list[dict[str, Any]] = []
        seen_routes: set[tuple[str, str]] = set()
        for f in findings:
            route = f.get("unlocking_route")
            if route:
                key = (f["rule_id"], f["code"])
                if key not in seen_routes:
                    seen_routes.add(key)
                    unlocking_routes.append({
                        "rule_id": f["rule_id"],
                        "finding_code": f["code"],
                        "severity": f["severity"],
                        "action": route,
                    })

        disclaimers = [
            {"rule_id": pack.rule_id, "version": pack.version, "text": pack.disclaimer}
            for _, pack in sorted(self.packs.items())
        ]

        return {
            "reference_date": ref_date.isoformat(),
            "ruleset_sha256": self.ruleset_sha256,
            "rules_provenance": self.rules_metadata(),
            "semaphore_4_normas": {
                "cmn_5193_2024": cmn5193,
                "cmn_5267_2025_hooks": cmn5267,
                "cmn_5303_2026": cmn5303,
                "eudr_2025_2650": eudr,
                "bonus_verde_af": bonus_verde,
            },
            "layer_breakdown": layer_breakdown,
            "findings": findings,
            "unlocking_routes": unlocking_routes,
            "continuous_monitoring_manifest": cmn5267["monitoring_manifest"],
            "disclaimers": disclaimers,
        }

    def _eval_cmn_5193(
        self,
        *,
        status_imovel: str,
        themes: dict[str, dict[str, Any]],
        mte_status: str,
    ) -> dict[str, Any]:
        pack = self.packs["CMN_5193_2024"]
        cfg = pack.raw_data
        sliver = cfg["border_sliver_threshold"]
        max_area_ha = float(sliver["max_area_ha"])
        max_pct = float(sliver["max_pct"])
        routes = cfg["unlocking_routes"]
        status_routes = cfg["cadastral_requirements"]["status_unlock_routes"]
        required_status = cfg["cadastral_requirements"]["required_status_imovel"]

        findings: list[dict[str, Any]] = []
        material_impediments: list[str] = []
        border_alerts: list[str] = []
        uncovered_layers: list[str] = []
        layer_results: dict[str, dict[str, Any]] = {}

        if status_imovel != required_status:
            material_impediments.append("status_cadastral_nao_ativo")
            findings.append({
                "rule_id": pack.rule_id,
                "code": "status_cadastral_nao_ativo",
                "layer": "status_imovel",
                "severity": "impedimento_material",
                "message": f"Status cadastral '{status_imovel or 'AUSENTE'}' diverge do exigido ('{required_status}').",
                "unlocking_route": status_routes.get(status_imovel, status_routes["DEFAULT"]),
            })

        embargo_transition_info: dict[str, Any] = {
            "applicable": False,
            "transition_until": cfg["embargo_transition"]["transition_until"],
            "note": None,
        }

        for layer in cfg["impediment_layers"]:
            result = self.classify_layer(
                themes[layer],
                max_sliver_area_ha=max_area_ha,
                max_sliver_pct=max_pct,
            )
            layer_results[layer] = result
            cls = result["classification"]
            label = cfg["layer_labels"].get(layer, layer)

            if cls == "impedimento_material":
                material_impediments.append(layer)
                findings.append({
                    "rule_id": pack.rule_id,
                    "code": f"impedimento_{layer}",
                    "layer": layer,
                    "severity": "impedimento_material",
                    "area_ha": result["area_ha"],
                    "pct": result["pct"],
                    "message": (
                        f"Sobreposição material em {label}: "
                        f"{result['area_ha']} ha ({result['pct']}% do imóvel)."
                    ),
                    "unlocking_route": routes[layer],
                })
            elif cls == "alerta_borda_revisao":
                border_alerts.append(layer)
                findings.append({
                    "rule_id": pack.rule_id,
                    "code": f"alerta_borda_{layer}",
                    "layer": layer,
                    "severity": "alerta_borda_revisao",
                    "area_ha": result["area_ha"],
                    "pct": result["pct"],
                    "message": (
                        f"Alerta de borda (sliver cartográfico) em {label}: "
                        f"{result['area_ha']} ha ({result['pct']}%, abaixo de {max_area_ha} ha e {max_pct}%)."
                    ),
                    "unlocking_route": routes["alerta_borda_revisao"],
                })
            elif cls == "nao_coberto":
                uncovered_layers.append(layer)

            if layer == "ibama_embargo" and cls in {"impedimento_material", "alerta_borda_revisao"}:
                embargo_transition_info = {
                    "applicable": True,
                    "transition_until": cfg["embargo_transition"]["transition_until"],
                    "exception_code": cfg["embargo_transition"]["exception_code"],
                    "note": cfg["embargo_transition"]["note"],
                }

        if mte_status == "impedimento_mte_local":
            material_impediments.append("mte_lista_suja")
            findings.append({
                "rule_id": pack.rule_id,
                "code": "impedimento_mte_local",
                "layer": "mte_lista_suja",
                "severity": "impedimento_material",
                "message": "Correspondência localizada em memória local na Lista Suja do Trabalho Escravo (MTE).",
                "unlocking_route": routes["impedimento_mte_local"],
            })

        if material_impediments:
            semaphore = "vermelho"
            overall_status = "impedimento_material"
        elif border_alerts:
            semaphore = "amarelo"
            overall_status = "alerta_borda_revisao"
        elif uncovered_layers:
            semaphore = "amarelo"
            overall_status = "dados_insuficientes"
        else:
            semaphore = "verde"
            overall_status = "sem_impedimento_material_triagem"

        return {
            "rule_id": pack.rule_id,
            "version": pack.version,
            "sha256": pack.sha256,
            "semaphore": semaphore,
            "status": overall_status,
            "cadastral_status_ok": status_imovel == required_status,
            "material_impediments": material_impediments,
            "border_alerts": border_alerts,
            "uncovered_layers": uncovered_layers,
            "border_sliver_threshold": {
                "max_area_ha": max_area_ha,
                "max_pct": max_pct,
            },
            "embargo_transition": embargo_transition_info,
            "mte_lista_suja_status": mte_status,
            "mte_lista_suja_disclaimer": cfg["mte_lista_suja"]["mandatory_disclaimer"],
            "layers": layer_results,
            "findings": findings,
        }

    def _eval_cmn_5267(
        self,
        *,
        item: dict[str, Any],
        area_ha: float | None,
    ) -> dict[str, Any]:
        pack = self.packs["CMN_5267_2025_HOOKS"]
        cfg = pack.raw_data
        threshold = float(cfg["trigger"]["threshold_ha"])
        triggered = area_ha is not None and area_ha > threshold
        contract = cfg["manifest_contract"]

        manifest = None
        findings: list[dict[str, Any]] = []
        if triggered:
            manifest = {
                "cod_imovel": item.get("cod_imovel"),
                "geoid": item.get("geoid"),
                "uf": item.get("uf"),
                "area_ha": round(float(area_ha), 4),
                "bbox": _extract_bbox(item),
                "crs": contract["crs"],
                "stac_collection": contract["stac_collection"],
                "stac_endpoint": contract["stac_endpoint"],
                "deter_endpoint": contract["deter_endpoint"],
                "deter_cerrado_endpoint": contract["deter_cerrado_endpoint"],
                "monitoring_cadence_days": int(contract["monitoring_cadence_days"]),
                "webhook_contract_version": str(contract["webhook_contract_version"]),
                "effective_date": pack.effective_date,
                "rule_id": pack.rule_id,
                "rule_sha256": pack.sha256,
            }
            findings.append({
                "rule_id": pack.rule_id,
                "code": "monitoramento_continuo_obrigatorio",
                "layer": "area_ha",
                "severity": "gatilho_operacional",
                "area_ha": round(float(area_ha), 4),
                "message": (
                    f"Imóvel com {round(float(area_ha), 2)} ha (> {threshold:.0f} ha): "
                    "obrigatório monitoramento contínuo de safra (MCR 2-7, vigente desde 01/03/2026)."
                ),
                "unlocking_route": cfg["unlocking_routes"]["monitoramento_continuo_obrigatorio"],
            })

        return {
            "rule_id": pack.rule_id,
            "version": pack.version,
            "sha256": pack.sha256,
            "semaphore": "amarelo" if triggered else "verde",
            "status": (
                cfg["trigger"]["status_when_triggered"]
                if triggered
                else cfg["trigger"]["status_when_not_triggered"]
            ),
            "threshold_ha": threshold,
            "area_ha": round(area_ha, 4) if area_ha is not None else None,
            "continuous_monitoring_required": triggered,
            "monitoring_manifest": manifest,
            "findings": findings,
        }

    def _eval_cmn_5303(
        self,
        *,
        m_fiscal: float | None,
        themes: dict[str, dict[str, Any]],
        ref_date: date,
    ) -> dict[str, Any]:
        pack = self.packs["CMN_5303_2026"]
        cfg = pack.raw_data
        sliver = cfg["border_sliver_threshold"]
        prodes = self.classify_layer(
            themes["prodes_2019"],
            max_sliver_area_ha=float(sliver["max_area_ha"]),
            max_sliver_pct=float(sliver["max_pct"]),
        )

        # Classificação da janela de entrada em vigor por módulos fiscais
        schedule_match: dict[str, Any] | None = None
        if m_fiscal is not None and m_fiscal >= 0:
            for band in cfg["enforcement_schedule"]:
                lo = band.get("min_mf_exclusive")
                hi = band.get("max_mf_inclusive")
                lo_ok = True if lo is None else m_fiscal > float(lo)
                hi_ok = True if hi is None else m_fiscal <= float(hi)
                if lo_ok and hi_ok:
                    schedule_match = band
                    break

        enforcement_date = schedule_match["effective_date"] if schedule_match else None
        enforcement_tier = schedule_match["tier"] if schedule_match else "indefinido"
        enforcement_label = schedule_match["label"] if schedule_match else "Módulos fiscais não informados"
        days_until_enforcement = (
            (date.fromisoformat(enforcement_date) - ref_date).days
            if enforcement_date
            else None
        )
        in_force = days_until_enforcement is not None and days_until_enforcement <= 0

        # Camada 7 OpenASV-SINAFLOR — classificação ESTRITAMENTE NEUTRA (Do No Harm)
        asv_raw = themes["openasv_sinaflor"]
        if asv_raw["coverage"] != "coberto" or asv_raw["status"] == "nao_avaliado":
            openasv_status = "asv_camada_nao_coberta"
        elif asv_raw["status"] == "intersecao":
            openasv_status = "asv_localizada"
        else:
            openasv_status = "asv_nao_localizada_revisao_documental"

        openasv_meta = cfg["openasv_sinaflor_states"][openasv_status]
        accepted_instruments = list(cfg["accepted_unlock_instruments"])
        routes = cfg["unlocking_routes"]

        findings: list[dict[str, Any]] = []
        p_cls = prodes["classification"]
        if p_cls == "impedimento_material":
            if openasv_status == "asv_localizada":
                semaphore = "amarelo"
                overall_status = "revisao_documental_asv_localizada"
                findings.append({
                    "rule_id": pack.rule_id,
                    "code": "prodes_2019_asv_localizada",
                    "layer": "openasv_sinaflor",
                    "severity": "revisao_documental",
                    "area_ha": prodes["area_ha"],
                    "pct": prodes["pct"],
                    "message": (
                        f"Alerta PRODES pós-31/07/2019 ({prodes['area_ha']} ha) com ASV pública localizada "
                        f"na Camada 7 OpenASV-SINAFLOR (vigência faixa {enforcement_label}: {enforcement_date})."
                    ),
                    "unlocking_route": routes["asv_localizada"],
                })
            else:
                semaphore = "vermelho"
                overall_status = "impedimento_escalonado_prodes"
                findings.append({
                    "rule_id": pack.rule_id,
                    "code": f"prodes_2019_{openasv_status}",
                    "layer": "prodes_2019",
                    "severity": "impedimento_material",
                    "area_ha": prodes["area_ha"],
                    "pct": prodes["pct"],
                    "message": (
                        f"Alerta PRODES pós-31/07/2019 ({prodes['area_ha']} ha / {prodes['pct']}%) "
                        f"na janela {enforcement_label} (vigência {enforcement_date}). "
                        f"Camada 7 OpenASV-SINAFLOR: {openasv_meta['label']}."
                    ),
                    "unlocking_route": routes[openasv_status],
                })
        elif p_cls == "alerta_borda_revisao":
            semaphore = "amarelo"
            overall_status = "alerta_borda_revisao"
            findings.append({
                "rule_id": pack.rule_id,
                "code": "prodes_2019_alerta_borda",
                "layer": "prodes_2019",
                "severity": "alerta_borda_revisao",
                "area_ha": prodes["area_ha"],
                "pct": prodes["pct"],
                "message": (
                    f"Alerta de borda PRODES pós-31/07/2019 ({prodes['area_ha']} ha / {prodes['pct']}%): "
                    "verificar via conferência cartográfica ou Laudo de Sensoriamento Remoto."
                ),
                "unlocking_route": routes["alerta_borda_revisao"],
            })
        elif p_cls == "nao_coberto":
            semaphore = "amarelo"
            overall_status = "dados_insuficientes"
        else:
            semaphore = "verde"
            overall_status = "conforme_triagem_prodes"

        return {
            "rule_id": pack.rule_id,
            "version": pack.version,
            "sha256": pack.sha256,
            "semaphore": semaphore,
            "status": overall_status,
            "m_fiscal": m_fiscal,
            "enforcement_tier": enforcement_tier,
            "enforcement_label": enforcement_label,
            "enforcement_date": enforcement_date,
            "days_until_enforcement": days_until_enforcement,
            "in_force_at_reference_date": in_force,
            "prodes_2019": prodes,
            "openasv_status": openasv_status,
            "openasv_label": openasv_meta["label"],
            "openasv_description": openasv_meta["description"],
            "accepted_unlock_instruments": accepted_instruments,
            "findings": findings,
        }

    def _eval_eudr(
        self,
        *,
        area_ha: float | None,
        m_fiscal: float | None,
        themes: dict[str, dict[str, Any]],
        ref_date: date,
        traces_geometry_valid: bool | None,
    ) -> dict[str, Any]:
        pack = self.packs["EUDR_2025_2650"]
        cfg = pack.raw_data
        sliver = cfg["border_sliver_threshold"]
        geo_rules = cfg["traces_nt_geometry_rules"]
        cal = cfg["application_calendar"]

        prodes_2021 = self.classify_layer(
            themes["prodes_2021"],
            max_sliver_area_ha=float(sliver["max_area_ha"]),
            max_sliver_pct=float(sliver["max_pct"]),
        )
        poly_threshold = float(geo_rules["polygon_required_above_ha"])
        requires_polygon = area_ha is not None and area_ha > poly_threshold
        required_geometry_type = "Polygon" if requires_polygon else "Point_or_Polygon"

        # Calendário oficial EUDR (UE 2025/2650)
        med_large_date = cal["medium_large_operators"]["effective_date"]
        micro_small_date = cal["micro_small_operators"]["effective_date"]
        indicative_micro_small = m_fiscal is not None and 0 < m_fiscal <= 4.0

        findings: list[dict[str, Any]] = []
        p_cls = prodes_2021["classification"]
        routes = cfg["unlocking_routes"]

        if p_cls == "impedimento_material":
            semaphore = "vermelho"
            overall_status = "impedimento_desmatamento_pos_2020"
            findings.append({
                "rule_id": pack.rule_id,
                "code": "eudr_prodes_pos_2020",
                "layer": "prodes_2021",
                "severity": "impedimento_material",
                "area_ha": prodes_2021["area_ha"],
                "pct": prodes_2021["pct"],
                "message": (
                    f"Sobreposição material com PRODES pós-31/12/2020: "
                    f"{prodes_2021['area_ha']} ha ({prodes_2021['pct']}%)."
                ),
                "unlocking_route": routes["impedimento_desmatamento_pos_2020"],
            })
        elif p_cls == "alerta_borda_revisao":
            semaphore = "amarelo"
            overall_status = "alerta_borda_revisao"
            findings.append({
                "rule_id": pack.rule_id,
                "code": "eudr_prodes_alerta_borda",
                "layer": "prodes_2021",
                "severity": "alerta_borda_revisao",
                "area_ha": prodes_2021["area_ha"],
                "pct": prodes_2021["pct"],
                "message": (
                    f"Alerta de borda PRODES pós-31/12/2020 ({prodes_2021['area_ha']} ha / "
                    f"{prodes_2021['pct']}%): conferir alinhamento antes da DDS."
                ),
                "unlocking_route": routes["alerta_borda_revisao"],
            })
        elif p_cls == "nao_coberto":
            semaphore = "amarelo"
            overall_status = "dados_insuficientes"
        else:
            semaphore = "verde"
            overall_status = "apto_triagem_eudr"

        if traces_geometry_valid is False:
            if semaphore == "verde":
                semaphore = "amarelo"
                overall_status = "revisao_geometria_traces_nt"
            findings.append({
                "rule_id": pack.rule_id,
                "code": "geometria_invalida_traces_nt",
                "layer": "geometry",
                "severity": "revisao_tecnica",
                "message": "Geometria do imóvel não atende aos requisitos estritos do TRACES NT.",
                "unlocking_route": routes["geometria_invalida_traces_nt"],
            })

        return {
            "rule_id": pack.rule_id,
            "version": pack.version,
            "sha256": pack.sha256,
            "semaphore": semaphore,
            "status": overall_status,
            "cutoff_date": pack.cutoff_date,
            "prodes_2021": prodes_2021,
            "traces_nt_geometry_requirement": {
                "area_ha": round(area_ha, 4) if area_ha is not None else None,
                "polygon_required_above_ha": poly_threshold,
                "requires_polygon": requires_polygon,
                "required_geometry_type": required_geometry_type,
                "required_crs": geo_rules["required_crs"],
                "min_coordinate_decimals": int(geo_rules["min_coordinate_decimals"]),
                "max_dds_bytes": int(geo_rules["max_dds_bytes"]),
                "geometry_validated": traces_geometry_valid,
            },
            "calendar": {
                "medium_large_operators_date": med_large_date,
                "days_until_medium_large": (date.fromisoformat(med_large_date) - ref_date).days,
                "micro_small_operators_date": micro_small_date,
                "days_until_micro_small": (date.fromisoformat(micro_small_date) - ref_date).days,
                "indicative_operator_profile": (
                    "micro_small_indicativo" if indicative_micro_small else "medium_large_indicativo"
                ),
            },
            "findings": findings,
        }

    def _eval_bonus_verde(
        self,
        *,
        tipo_imovel: str,
        status_imovel: str,
        m_fiscal: float | None,
        themes: dict[str, dict[str, Any]],
        cmn5193_result: dict[str, Any],
        mte_status: str,
    ) -> dict[str, Any]:
        pack = self.packs["BONUS_VERDE_AF"]
        cfg = pack.raw_data
        crit = cfg["eligibility_criteria"]
        required_layers = list(crit["required_clean_layers"])

        is_iru = tipo_imovel == crit["tipo_imovel"]
        in_mf_range = (
            m_fiscal is not None
            and float(crit["min_m_fiscal_exclusive"]) < m_fiscal <= float(crit["max_m_fiscal_inclusive"])
        )
        is_active = status_imovel == crit["status_imovel"]
        all_covered = all(
            themes[layer]["coverage"] == crit["required_coverage"]
            and themes[layer]["status"] != "nao_avaliado"
            for layer in required_layers
        )
        no_material_impediment = len(cmn5193_result["material_impediments"]) == 0
        no_mte_hit = mte_status != "impedimento_mte_local"
        has_border_alert = len(cmn5193_result["border_alerts"]) > 0

        eligible = bool(
            is_iru
            and in_mf_range
            and is_active
            and all_covered
            and no_material_impediment
            and no_mte_hit
        )

        reasons: list[str] = []
        if not is_iru:
            reasons.append(f"tipo_imovel='{tipo_imovel or 'AUSENTE'}' (exige 'IRU')")
        if not in_mf_range:
            reasons.append(f"m_fiscal={m_fiscal} fora de (0, 4.0]")
        if not is_active:
            reasons.append(f"status_imovel='{status_imovel or 'AUSENTE'}' (exige 'AT')")
        if not all_covered:
            reasons.append("nem todas as camadas territoriais obrigatórias estão com coverage='coberto'")
        if not no_material_impediment:
            reasons.append(
                "há impedimento material nas camadas avaliadas: "
                + ", ".join(cmn5193_result["material_impediments"])
            )
        if not no_mte_hit:
            reasons.append("impedimento local na Lista Suja MTE")

        findings: list[dict[str, Any]] = []
        routes = cfg["unlocking_routes"]
        if eligible:
            semaphore = "verde" if not has_border_alert else "amarelo"
            overall_status = (
                "elegivel_triagem_nivel_1_com_alerta_borda"
                if has_border_alert
                else "elegivel_triagem_nivel_1"
            )
            findings.append({
                "rule_id": pack.rule_id,
                "code": "bonus_verde_triagem_nivel_1",
                "layer": "bonus_verde_af",
                "severity": "oportunidade_fast_track",
                "message": (
                    "Imóvel elegível na Triagem Nível 1 (Bônus Verde · Agricultura Familiar ≤ 4 MF): "
                    "fast-track para Agro Brasil + Sustentável (Serpro, 0,5 p.p.), PRONAF Floresta/Sustentável, "
                    "EUDR e PSA. Não substitui análise estadual integral de APP/RL 5 m."
                ),
                "unlocking_route": routes["elegivel_triagem_nivel_1"],
            })
        else:
            semaphore = "cinza" if not (is_iru and in_mf_range) else "amarelo"
            overall_status = (
                "fora_recorte_agricultura_familiar"
                if not (is_iru and in_mf_range)
                else "nao_elegivel_triagem_nivel_1"
            )

        return {
            "rule_id": pack.rule_id,
            "version": pack.version,
            "sha256": pack.sha256,
            "semaphore": semaphore,
            "status": overall_status,
            "eligible": eligible,
            "has_border_alert": has_border_alert,
            "classification_tier": cfg["classification_tier"],
            "replaces_state_app_rl_analysis": bool(cfg["replaces_state_app_rl_analysis"]),
            "explicit_non_substitution_notice": cfg["explicit_non_substitution_notice"],
            "criteria_checked": {
                "tipo_imovel_iru": is_iru,
                "m_fiscal_0_to_4": in_mf_range,
                "status_imovel_at": is_active,
                "all_layers_covered": all_covered,
                "no_material_impediment": no_material_impediment,
                "no_mte_local_hit": no_mte_hit,
            },
            "ineligibility_reasons": reasons,
            "programs_signposted": list(cfg["programs_signposted"]) if eligible else [],
            "findings": findings,
        }
