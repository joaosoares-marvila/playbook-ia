# Analista de Processos

Plugin com skills e padrões para análise, revisão e refinamento de mapeamentos de processos de negócio, apoiando a avaliação de completude útil e a verificação de aderência para automação RPA.

## Visão geral das skills

| Skill | Identificador | Foco principal | Entradas aceitas |
| :--- | :--- | :--- | :--- |
| **Refinamento de Processos de Negócio** | `Revisar-mapeamento-processo-negocio` | Revisão estruturada de mapeamentos de processos, cálculo de completude e avaliação da pertinência de RPA | Markdown, texto, PDF, DOCX, tabelas, imagens e fluxogramas legíveis |

---

## Detalhamento das skills

### 1. Refinamento de Processos de Negócio (`Revisar-mapeamento-processo-negocio`)
- **Arquivo principal:** [skills/revisar-mapeamento-processo-negocio/SKILL.md](skills/revisar-mapeamento-processo-negocio/SKILL.md)

#### Funcionalidades
- Conduz uma revisão estruturada em 11 etapas obrigatórias, reconstruindo o processo ponta a ponta antes de apontar falhas isoladas.
- Classifica a aplicabilidade de cada dimensão de negócio (`aplicável`, `não aplicável` ou `indeterminada por falta de informações`) e verifica presença, clareza, suficiência, consistência e verificabilidade.
- Registra evidências observáveis e **Pontos de Atenção** tipificados (`INFORMACAO_AUSENTE`, `INFORMACAO_INSUFICIENTE`, `AMBIGUIDADE`, `INCONSISTENCIA`, `INFORMACAO_NAO_CONFIRMADA`), separando itens bloqueantes e não bloqueantes.
- Formula perguntas objetivas apenas quando a resolução depende de validação externa, indicando o papel ou área responsável por responder.
- Executa segunda passagem transversal para detectar contradições entre dimensões, dependências implícitas e exceções sem tratamento.
- Calcula o percentual global de completude e avalia criticamente se **RPA faz sentido**, se vale **avaliar alternativa ao RPA** (atuando na causa raiz) ou se o cenário é **inconclusivo**.
- Gera ou atualiza o relatório estruturado `ANALISE_REFINAMENTO_NEGOCIO.md` e audita o resultado antes da entrega.

#### Limitações e o que não faz
- Não realiza refinamento técnico, desenho arquitetural ou especificação de tecnologias, bibliotecas, APIs e estratégias de implementação.
- Não consulta autonomamente sistemas ou fontes corporativas externas; baseia-se exclusivamente nos materiais e no contexto fornecidos pelo Desenvolvedor RPA.
- Não atua como barreira formal de aprovação ou bloqueio para avançar para Refinamento Técnico ou Implementação (a completude é apenas um indicador de suficiência).
- Conteúdo corrompido, ilegível ou em formato não suportado é registrado como limitação de leitura e não pode ser inferido como ausência de regra de negócio.
- Depende dos arquivos de referência previstos no fluxo (`references/01-dimensoes-refinamento-negocio.md` a `references/04-checklist-fechamento-documental.md`) para execução integral das etapas.

---

## Pré-requisitos

- Fornecer o documento de mapeamento do processo (e eventuais anexos, tabelas ou fluxogramas) em formato legível.

## Instalação local

Copie a pasta `analista-de-processos/` para:
- **Projeto (workspace):** `<seu-projeto>/.agents/plugins/analista-de-processos/`
- **Global (usuário):** `~/.gemini/config/plugins/analista-de-processos/` (ou `%USERPROFILE%\.gemini\config\plugins\analista-de-processos\` no Windows)
