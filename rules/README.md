# CAR-ZeroLoad C1 v2 — Motor `Rule-as-Code` (Regras Normativas Declarativas)

Este diretório contém as regras normativas declarativas em YAML executadas pelo
motor `sicar_datahub.engine.rules_engine`. Cada arquivo é versionado em SemVer e
tem seu hash **SHA-256 calculado em tempo de execução** e gravado em todos os
dossiês (`dossier.json`, `dossier.html`) e recibos de privacidade
(`privacy_receipt.json`) para trilha criptográfica auditável.

## Pacotes Normativos Versionados

| Arquivo | `rule_id` | Vigência / Corte | Escopo Principal |
| --- | --- | --- | --- |
| `cmn_5193_2024.yaml` | `CMN_5193_2024` | Vigente (`2024-12-01`) / Corte `2019-07-31` | MCR 2-9 (substitui a revogada CMN 5.081/2023): status `AT`, TI, UC, Quilombola, CNFP-B, Embargo IBAMA, PRODES pós-31/07/2019, separação **Impedimento Material vs. Alerta de Borda (Sliver)**, exceção transitória de embargos até meados/2027 e aviso obrigatório da **Lista Suja MTE**. |
| `cmn_5267_2025_hooks.yaml` | `CMN_5267_2025_HOOKS` | Vigente (`2026-03-01`) | MCR 2-7: gatilho determinístico para imóveis `> 300 ha`, emitindo o **Manifesto de Monitoramento Contínuo de Safra** (`geoid`, `bbox`, `sentinel-2-l2a`, `deter_endpoint`, `webhook_contract_version: "1.0"`). |
| `cmn_5303_2026.yaml` | `CMN_5303_2026` | Escalonado `2027-01-04` / `2027-07-01` / `2028-01-03` | MCR 2-9: escalonamento PRODES pós-31/07/2019 por módulos fiscais (`> 15 MF`, `> 4 e <= 15 MF`, `<= 4 MF`), integração estritamente neutra (*Do No Harm*) com a Camada 7 `OpenASV-SINAFLOR` e instrumentos aceitos de desbloqueio (ASV, TCA, PRA, PRAD, Laudo de Sensoriamento Remoto). |
| `eudr_2025_2650.yaml` | `EUDR_2025_2650` | `2026-12-30` (médios/grandes) · `2027-06-30` (micro/pequenos) | Regulamento (UE) 2025/2650: corte `2020-12-31` (`prodes_2021`), conformidade geométrica TRACES NT (`EPSG:4326`, ≥ 6 casas decimais, `Polygon` para `> 4 ha`, teto `25 MB` por DDS). |
| `bonus_verde_af.yaml` | `BONUS_VERDE_AF` | Vigente (`2026-07-01`) | **Triagem Nível 1 (`triagem_nivel_1_elegibilidade_verde`)** para `IRU`, `0 < m_fiscal <= 4`, `status == AT`, `coverage == coberto` sem impedimento material. Encaminha para Agro Brasil + Sustentável (Serpro, 0,5 p.p.), PRONAF Floresta/Sustentável, EUDR e PSA — **nunca** substitui análise estadual integral de APP/RL 5 m. |

## Princípios de Blindagem Normativa e Privacidade

1. **Separação Impedimento Material vs. Sliver Cartográfico:** interseções `< 0,5 ha` **e** `< 1,0%` da área do imóvel geram `alerta_borda_revisao` para conferência técnica em vez de bloqueio cego.
2. **Princípio *Do No Harm* (`OpenASV-SINAFLOR`):** somente três estados neutros (`asv_localizada`, `asv_nao_localizada_revisao_documental`, `asv_camada_nao_coberta`), sem rótulos acusatórios e sempre listando TCA, PRA, PRAD e Laudo de Sensoriamento Remoto como vias válidas de desbloqueio.
3. **Privacidade LGPD / Lista Suja MTE:** na API pública, CPFs nunca são recebidos (`mte_lista_suja_status = "nao_verificado_sem_cpf"` com aviso explícito). No CLI `Zero-Data-Egress` (`python -m sicar_datahub.cli.zeroload_local --mte-csv ...`), a verificação ocorre 100% em memória local com zero egresso de dados pessoais.
4. **Honestidade Técnica na Agricultura Familiar (`≤ 4 MF`):** o Modo Bônus Verde é explicitamente calibrado como *Triagem Nível 1* e declara que não substitui a validação estadual de APP/Reserva Legal em escala de 5 m.
