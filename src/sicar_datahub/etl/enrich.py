"""Motor de Ciência de Dados do CAR-ZeroLoad:
1. Detecção espacial REAL de sobreposições entre imóveis via STRtree (Shapely 2.x).
2. Passaporte GeoID anônimo determinístico (padrão ONU/FAO + AgStack, LGPD-safe).
3. Qualidade Cadastral ISO 19157 (0-100), alinhada ao plugin oficial geo-dataset-readiness do MGI.
4. Score de Prontidão ESG / Crédito Verde (A/B/C/D) com justificativa explicável.
5. Clusterização não-supervisionada (K-Means) em 5 perfis territoriais interpretáveis.
6. Vínculo com histórico real de retificações (sicar_imoveis_historico).
"""

from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from shapely import wkb
from shapely.strtree import STRtree
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

from sicar_datahub.config import ENRICHED_DIR, LAKEHOUSE_DIR

VALID_STATUS = {"AT", "PE", "SU", "CA"}
VALID_TIPOS = {"IRU", "AST", "PCT"}
NOW_UTC = datetime.now(timezone.utc)


def _compute_geoid(geom_bytes: bytes | None, uf: str, cod_imovel: str) -> str:
    """Gera Passaporte GeoID determinístico (256-bit truncado em formato legível).

    Inspirado no padrão ONU/FAO GeoID e Linux Foundation AgStack Asset Registry:
    identifica o polígono territorial sem expor dados pessoais do titular (LGPD).
    """
    h = hashlib.sha256()
    if geom_bytes:
        h.update(geom_bytes)
    else:
        h.update(f"{uf}:{cod_imovel}".encode("utf-8"))
    digest = h.hexdigest().upper()
    return f"GEOID-BR-{uf}-{digest[:16]}"


def _parse_iso_days_ago(val: Any) -> float | None:
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return None
    s = str(val).strip()
    if not s:
        return None
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return max(0.0, (NOW_UTC - dt).total_seconds() / 86400.0)
    except Exception:
        return None


def _compute_real_overlaps(geoms: list[Any], areas: np.ndarray, status: list[str]) -> tuple[np.ndarray, np.ndarray]:
    """Detecta sobreposições geométricas reais entre imóveis ativos/pendentes usando STRtree."""
    n = len(geoms)
    overlap_count = np.zeros(n, dtype=np.int32)
    overlap_pct = np.zeros(n, dtype=np.float32)

    valid_idx = [i for i, g in enumerate(geoms) if g is not None and not g.is_empty]
    if not valid_idx:
        return overlap_count, overlap_pct

    # Só comparamos contra imóveis não cancelados para evitar falsos conflitos com cadastros CA
    active_geoms = []
    active_orig_idx = []
    for i in valid_idx:
        if status[i] != "CA":
            active_geoms.append(geoms[i])
            active_orig_idx.append(i)

    if len(active_geoms) < 2:
        return overlap_count, overlap_pct

    tree = STRtree(active_geoms)
    # Consulta em lote de pares que se intersectam no índice espacial
    pairs = tree.query(active_geoms, predicate="intersects")
    # pairs tem shape (2, k): linha 0 = idx consulta, linha 1 = idx alvo
    q_arr, t_arr = pairs[0], pairs[1]

    # Acumula área de interseção por imóvel (em graus² proporcional à área geométrica)
    geom_areas = np.array([max(g.area, 1e-12) for g in active_geoms], dtype=np.float64)
    inter_area_sum = np.zeros(len(active_geoms), dtype=np.float64)
    counts = np.zeros(len(active_geoms), dtype=np.int32)

    for qi, ti in zip(q_arr.tolist(), t_arr.tolist()):
        if qi >= ti:
            continue
        g1 = active_geoms[qi]
        g2 = active_geoms[ti]
        try:
            inter = g1.intersection(g2)
            ia = inter.area
            if ia <= 1e-10:
                continue
            pct1 = (ia / geom_areas[qi]) * 100.0
            pct2 = (ia / geom_areas[ti]) * 100.0
            # Ignora micro-slivers topológicos de borda (< 1% de sobreposição)
            if pct1 >= 1.0:
                counts[qi] += 1
                inter_area_sum[qi] += ia
            if pct2 >= 1.0:
                counts[ti] += 1
                inter_area_sum[ti] += ia
        except Exception:
            continue

    for local_i, orig_i in enumerate(active_orig_idx):
        overlap_count[orig_i] = counts[local_i]
        pct = min(100.0, (inter_area_sum[local_i] / geom_areas[local_i]) * 100.0)
        overlap_pct[orig_i] = round(float(pct), 2)

    return overlap_count, overlap_pct


def _score_iso_19157(row: dict[str, Any]) -> tuple[float, list[str]]:
    """Calcula Score de Qualidade Cadastral ISO 19157 (0-100) e lista de alertas."""
    score = 100.0
    issues: list[str] = []

    # 1. Consistência topológica
    if not row["geom_valid"]:
        score -= 30.0
        issues.append("Geometria inválida ou nula (ISO 19157 Topologia)")
    if row["area"] is None or row["area"] <= 0:
        score -= 20.0
        issues.append("Área zerada ou ausente")

    # 2. Consistência de domínio
    if row["status_imovel"] not in VALID_STATUS:
        score -= 10.0
        issues.append("Status fora do domínio SICAR")
    if row["tipo_imovel"] not in VALID_TIPOS:
        score -= 10.0
        issues.append("Tipo de imóvel fora do domínio SICAR")

    # 3. Completude de atributos essenciais
    missing = sum(
        1
        for k in ("cod_imovel", "municipio", "cod_municipio_ibge", "dat_criacao", "m_fiscal")
        if row.get(k) in (None, "")
    )
    if missing:
        score -= missing * 5.0
        issues.append(f"{missing} atributo(s) essencial(is) ausente(s)")

    # 4. Conflito espacial / sobreposição
    ov = float(row["overlap_pct"])
    if ov >= 25.0:
        score -= 25.0
        issues.append(f"Sobreposição espacial crítica ({ov:.1f}%)")
    elif ov >= 5.0:
        score -= 12.0
        issues.append(f"Sobreposição espacial moderada ({ov:.1f}%)")
    elif ov >= 1.0:
        score -= 4.0
        issues.append(f"Sobreposição limítrofe ({ov:.1f}%)")

    # 5. Atualidade temporal
    upd_days = row["days_since_update"]
    if upd_days is not None and upd_days > 1825:  # > 5 anos
        score -= 8.0
        issues.append("Cadastro sem atualização há mais de 5 anos")

    return round(max(0.0, min(100.0, score)), 1), issues


def _score_esg(row: dict[str, Any]) -> tuple[str, int, str]:
    """Classifica Prontidão ESG / Crédito Sustentável (A/B/C/D) + pontos (0-100) + parecer."""
    status = row["status_imovel"]
    cond = (row["condicao"] or "").lower()
    ov = float(row["overlap_pct"])
    iso_q = float(row["iso19157_score"])
    upd_days = row["days_since_update"]

    if status == "CA":
        return "D", 10, "Imóvel cancelado (decisão administrativa/judicial) — inelegível para crédito verde."
    if status == "SU":
        return "D", 20, "Cadastro suspenso — requer regularização antes de operação de crédito sustentável."

    pts = 65
    reasons: list[str] = []

    if status == "AT":
        pts += 15
    elif status == "PE":
        pts -= 25
        reasons.append("cadastro com pendência ativa")

    if "em conformidade" in cond:
        pts += 20
        reasons.append("analisado em conformidade com o Código Florestal")
    elif "aguardando atendimento" in cond or "aguardando regulariza" in cond:
        pts -= 15
        reasons.append("aguardando retificação/regularização pelo declarante")
    elif "em analise" in cond or "em análise" in cond:
        pts += 5
        reasons.append("em análise pelo órgão estadual")
    else:
        reasons.append("aguardando análise do órgão estadual")

    if ov >= 25.0:
        pts -= 30
        reasons.append(f"sobreposição crítica ({ov:.1f}%)")
    elif ov >= 5.0:
        pts -= 15
        reasons.append(f"sobreposição moderada ({ov:.1f}%)")
    else:
        pts += 5

    if iso_q >= 90:
        pts += 5
    elif iso_q < 70:
        pts -= 10
        reasons.append("qualidade geométrica/cadastral baixa")

    if upd_days is not None and upd_days <= 730:
        pts += 5
    elif upd_days is not None and upd_days > 1825:
        pts -= 5
        reasons.append("desatualizado (>5 anos)")

    pts = int(max(0, min(100, pts)))
    if pts >= 85 and status == "AT" and ov < 5.0:
        grade = "A"
    elif pts >= 65 and status in ("AT", "PE") and ov < 25.0:
        grade = "B"
    elif pts >= 40:
        grade = "C"
    else:
        grade = "D"

    summary = "; ".join(reasons) if reasons else "Conformidade cadastral padrão."
    return grade, pts, summary.capitalize()


def _assign_clusters(df: pd.DataFrame) -> tuple[np.ndarray, list[str], dict[str, Any]]:
    """Clusterização automática K-Means (5 perfis territoriais interpretáveis)."""
    features = pd.DataFrame(
        {
            "log_area": np.log1p(df["area"].fillna(0).clip(lower=0)),
            "m_fiscal": df["m_fiscal"].fillna(0).clip(0, 100),
            "overlap_pct": df["overlap_pct"].fillna(0).clip(0, 100),
            "iso19157": df["iso19157_score"].fillna(50),
            "esg_pts": df["esg_score"].fillna(50),
            "age_days": df["days_since_creation"].fillna(1500).clip(0, 5000),
            "is_small": (df["m_fiscal"].fillna(0) <= 4.0).astype(float),
            "is_canceled": (df["status_imovel"] == "CA").astype(float),
        }
    )

    k = min(5, max(2, len(df) // 20))
    scaler = StandardScaler()
    X = scaler.fit_transform(features.values)
    km = KMeans(n_clusters=k, random_state=42, n_init=10)
    raw_labels = km.fit_predict(X)

    # Nomeia semanticamente cada cluster a partir dos centroides reais
    df_tmp = features.copy()
    df_tmp["cluster"] = raw_labels
    df_tmp["tipo"] = df["tipo_imovel"].values
    cluster_names: dict[int, str] = {}
    used_names: set[str] = set()

    stats_by_c = []
    for cid in range(k):
        sub = df_tmp[df_tmp["cluster"] == cid]
        stats_by_c.append(
            (
                cid,
                float(sub["is_canceled"].mean()),
                float(sub["overlap_pct"].mean()),
                float(sub["m_fiscal"].mean()),
                float(sub["age_days"].mean()),
                float(sub["esg_pts"].mean()),
            )
        )

    for cid, canc, ov, mf, age, esg in stats_by_c:
        if canc > 0.5 and "Cancelados / Inativos" not in used_names:
            name = "Cancelados / Inativos"
        elif ov > 15.0 and "Risco de Sobreposição Fundiária" not in used_names:
            name = "Risco de Sobreposição Fundiária"
        elif mf > 6.0 and "Médias e Grandes Propriedades" not in used_names:
            name = "Médias e Grandes Propriedades"
        elif age > 2200 and "Agricultura Familiar — Fila Histórica" not in used_names:
            name = "Agricultura Familiar — Fila Histórica"
        elif esg >= 75 and "Agricultura Familiar — Alta Prontidão ESG" not in used_names:
            name = "Agricultura Familiar — Alta Prontidão ESG"
        else:
            fallback_pool = [
                "Agricultura Familiar — Alta Prontidão ESG",
                "Agricultura Familiar — Fila Histórica",
                "Médias e Grandes Propriedades",
                "Risco de Sobreposição Fundiária",
                "Cancelados / Inativos",
            ]
            name = next((n for n in fallback_pool if n not in used_names), f"Perfil Territorial {cid + 1}")
        used_names.add(name)
        cluster_names[cid] = name

    labels_str = [cluster_names[int(c)] for c in raw_labels]
    summary = {
        "k": k,
        "clusters": [
            {
                "id": cid,
                "name": cluster_names[cid],
                "count": int((raw_labels == cid).sum()),
                "pct": round(float((raw_labels == cid).mean() * 100.0), 2),
                "avg_area_ha": round(float(df.loc[raw_labels == cid, "area"].mean()), 2),
                "avg_m_fiscal": round(float(df.loc[raw_labels == cid, "m_fiscal"].mean()), 2),
                "avg_overlap_pct": round(float(df.loc[raw_labels == cid, "overlap_pct"].mean()), 2),
                "avg_iso19157": round(float(df.loc[raw_labels == cid, "iso19157_score"].mean()), 1),
                "avg_esg_score": round(float(df.loc[raw_labels == cid, "esg_score"].mean()), 1),
            }
            for cid in range(k)
        ],
    }
    return raw_labels, labels_str, summary


def enrich_lakehouse() -> dict[str, Any]:
    """Enriquece todas as partições UF do lakehouse com inteligência geoespacial e ESG."""
    ENRICHED_DIR.mkdir(parents=True, exist_ok=True)
    imoveis_root = LAKEHOUSE_DIR / "imoveis"
    uf_dirs = sorted(imoveis_root.glob("uf=*"))
    if not uf_dirs:
        raise FileNotFoundError(f"Nenhuma partição GeoParquet encontrada em {imoveis_root}")

    all_dfs: list[pd.DataFrame] = []
    hist_counts: dict[str, int] = {}

    # Carrega contagem real de retificações da camada histórica por cod_imovel
    for h_file in sorted((LAKEHOUSE_DIR / "historico").glob("uf=*/data.parquet")):
        ht = pq.read_table(h_file, columns=["cod_imovel"])
        vc = ht.to_pandas()["cod_imovel"].value_counts()
        for cod, cnt in vc.items():
            hist_counts[str(cod)] = hist_counts.get(str(cod), 0) + int(cnt)

    t0 = time.perf_counter()
    for uf_dir in uf_dirs:
        uf = uf_dir.name.split("=", 1)[1]
        pq_path = uf_dir / "data.parquet"
        print(f"\n=== Enriquecendo UF={uf} ({pq_path}) ===")
        table = pq.read_table(pq_path)
        df = table.to_pandas()

        # Carrega geometrias Shapely para análise real de sobreposição
        geoms = []
        for gbytes in df["geometry"]:
            if gbytes is not None:
                try:
                    geoms.append(wkb.loads(gbytes))
                except Exception:
                    geoms.append(None)
            else:
                geoms.append(None)

        t_ov = time.perf_counter()
        ov_count, ov_pct = _compute_real_overlaps(
            geoms,
            df["area"].fillna(0).to_numpy(dtype=np.float64),
            df["status_imovel"].fillna("").tolist(),
        )
        print(
            f"  -> Sobreposições reais (STRtree) em {time.perf_counter() - t_ov:.2f}s: "
            f"{int((ov_count > 0).sum())} imóveis com sobreposição >=1%"
        )

        df["overlap_count"] = ov_count
        df["overlap_pct"] = ov_pct
        df["rectification_count"] = [hist_counts.get(str(c), 0) for c in df["cod_imovel"]]
        df["days_since_creation"] = [_parse_iso_days_ago(v) for v in df["dat_criacao"]]
        df["days_since_update"] = [_parse_iso_days_ago(v) for v in df["data_atualizacao"]]
        df["is_small_property"] = df["m_fiscal"].fillna(0) <= 4.0
        df["geoid"] = [
            _compute_geoid(g, uf, c) for g, c in zip(df["geometry"], df["cod_imovel"])
        ]

        iso_scores = []
        iso_issues = []
        esg_grades = []
        esg_scores = []
        esg_reasons = []

        for rec in df.to_dict(orient="records"):
            q_score, q_issues = _score_iso_19157(rec)
            rec["iso19157_score"] = q_score
            grade, e_pts, e_reason = _score_esg(rec)
            iso_scores.append(q_score)
            iso_issues.append("; ".join(q_issues) if q_issues else "Conforme ISO 19157")
            esg_grades.append(grade)
            esg_scores.append(e_pts)
            esg_reasons.append(e_reason)

        df["iso19157_score"] = iso_scores
        df["iso19157_notes"] = iso_issues
        df["esg_grade"] = esg_grades
        df["esg_score"] = esg_scores
        df["esg_reason"] = esg_reasons

        all_dfs.append(df)

    full_df = pd.concat(all_dfs, ignore_index=True)
    cluster_ids, cluster_names, cluster_summary = _assign_clusters(full_df)
    full_df["cluster_id"] = cluster_ids
    full_df["cluster_name"] = cluster_names

    # Grava particionado por UF mantendo GeoParquet otimizado (com bbox + ZSTD)
    for uf, sub in full_df.groupby("uf"):
        sub_sorted = sub.sort_values("morton")
        out_path = ENRICHED_DIR / f"uf={uf}" / "data.parquet"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_table = pa.Table.from_pandas(sub_sorted, preserve_index=False)
        # Reaplica metadado GeoParquet 1.1
        geo_meta = {
            "version": "1.1.0",
            "primary_column": "geometry",
            "columns": {
                "geometry": {
                    "encoding": "WKB",
                    "geometry_types": ["MultiPolygon", "Polygon"],
                    "crs": {
                        "type": "GeographicCRS",
                        "name": "SIRGAS 2000",
                        "id": {"authority": "EPSG", "code": 4674},
                    },
                    "covering": {
                        "bbox": {
                            "xmin": ["xmin"],
                            "ymin": ["ymin"],
                            "xmax": ["xmax"],
                            "ymax": ["ymax"],
                        }
                    },
                }
            },
        }
        existing_meta = out_table.schema.metadata or {}
        out_table = out_table.replace_schema_metadata(
            {**existing_meta, b"geo": json.dumps(geo_meta).encode("utf-8")}
        )
        pq.write_table(
            out_table,
            out_path,
            compression="zstd",
            compression_level=9,
            row_group_size=4096,
            use_dictionary=True,
            write_statistics=True,
        )
        print(f"  -> Gravado enriquecido {uf}: {len(sub_sorted)} linhas ({out_path.stat().st_size / (1024*1024):.2f} MB)")

    summary = {
        "total_imoveis": int(len(full_df)),
        "ufs": sorted(full_df["uf"].unique().tolist()),
        "overlap_any_count": int((full_df["overlap_count"] > 0).sum()),
        "overlap_critical_count": int((full_df["overlap_pct"] >= 25.0).sum()),
        "avg_iso19157_score": round(float(full_df["iso19157_score"].mean()), 2),
        "esg_distribution": full_df["esg_grade"].value_counts().to_dict(),
        "clusters": cluster_summary,
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
    }
    (ENRICHED_DIR / "enrichment_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"\nEnriquecimento concluído em {summary['elapsed_seconds']}s — {summary['total_imoveis']} imóveis.")
    return summary


if __name__ == "__main__":
    enrich_lakehouse()
