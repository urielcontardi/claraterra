"""Presentation contract for legacy aliases and the IRU size cut."""
IRU_ATE_4_MF_SQL = "COALESCE(tipo_imovel = 'IRU' AND m_fiscal > 0 AND m_fiscal <= 4, false)"
LEGACY_SCORE_SQL = "esg_grade IN ('A', 'B', 'C', 'D') AND esg_score IS NOT NULL"
SCORE_SCOPES = (
    f"CASE WHEN {LEGACY_SCORE_SQL} THEN 'heuristica_legada' ELSE 'sem_score' END"
)
NEUTRAL_REASON = (
    f"CASE WHEN {LEGACY_SCORE_SQL} THEN "
    "'Nota cadastral histórica; não avalia regularidade ambiental nem elegibilidade a crédito.' "
    "ELSE 'Sem nota cadastral; consulte a cobertura e os resultados da pré-triagem quando disponíveis.' END"
)
REVIEW_LABELS = {
    "A": "Triagem inicial",
    "B": "Acompanhamento sugerido",
    "C": "Revisão recomendada",
    "D": "Prioridade de revisão",
}
