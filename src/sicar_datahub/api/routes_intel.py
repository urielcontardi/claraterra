"""Rotas de Inteligência: Dashboard Linha do Tempo (MGI/SFB), Clusters ESG,
Busca em Linguagem Natural (NL-to-Spatial-SQL) e Central/Hub de Conhecimento.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from sicar_datahub.engine.analytics import get_clusters_and_quality, get_timeline_dashboard
from sicar_datahub.engine.knowledge import get_knowledge_hub
from sicar_datahub.engine.nlp import answer_natural_language

router = APIRouter(prefix="/api/v1", tags=["Inteligência, Timeline & Conhecimento"])


class NlQueryRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=500)


@router.get("/timeline", summary="Dashboard Gerencial em Linha do Tempo (Gargalos do Ciclo de Vida do CAR)")
def timeline(uf: str | None = Query(None, description="Filtrar por UF (ex: DF ou AP)")) -> dict[str, Any]:
    return get_timeline_dashboard(uf=uf)


@router.get("/intelligence", summary="Clusters K-Means, Qualidade ISO 19157, Distribuição ESG e Top Sobreposições")
def intelligence(uf: str | None = Query(None)) -> dict[str, Any]:
    return get_clusters_and_quality(uf=uf)


@router.post("/nl-query", summary="Busca em Linguagem Natural -> SQL Espacial Auditável")
def nl_query(req: NlQueryRequest) -> dict[str, Any]:
    return answer_natural_language(req.question)


@router.get("/knowledge", summary="Central / Hub de Conhecimento Vivo do SICAR")
def knowledge() -> dict[str, Any]:
    return get_knowledge_hub()
