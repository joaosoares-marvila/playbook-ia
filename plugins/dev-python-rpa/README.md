# Dev Python RPA

Plugin com skills e padrões locais para criação e evolução de testes unitários, validação de qualidade e segurança em projetos de automação Python RPA em camadas — antecipando apontamentos de **SonarQube** e **Veracode (SAST/SCA)** — e estruturação lógica de commits em qualquer repositório Git.

## Visão geral das skills

| Skill | Identificador | Foco principal | Modos suportados |
| :--- | :--- | :--- | :--- |
| **Criar Testes Unitários** | `criar-testes-unitarios` | Criação, evolução e validação local da suíte de testes unitários e cobertura XML | Projeto do zero e projeto já existente (incremental) |
| **Validar Qualidade e Segurança** | `validar-qualidade-seguranca` | Auditoria local determinística e qualitativa de lint, SAST, complexidade, cobertura, SCA e empacotamento | Configuração inicial (do zero) e revalidação após ajustes |
| **Estruturar Commits** | `estruturar-commits` | Análise de `git diff`, agrupamento em commits lógicos e geração de comandos `git` revisáveis (agnóstica de stack) | Geração de plano + comandos para cópia manual e execução sob demanda após aprovação |

---

## Detalhamento das skills

### 1. Criar Testes Unitários (`criar-testes-unitarios`)
- **Arquivo principal:** [skills/criar-testes-unitarios/SKILL.md](skills/criar-testes-unitarios/SKILL.md)
- **Modelos de referência:** [skills/criar-testes-unitarios/references/templates.md](skills/criar-testes-unitarios/references/templates.md)

#### Funcionalidades
- Gerencia dependências de teste e lint (`pytest`, `pytest-cov`, `ruff`) no grupo `[dependency-groups] dev` do `pyproject.toml` e sincroniza o ambiente via `uv sync` antes de executar validações.
- **Modo do zero:** configura `pyproject.toml`, `sonar-project.properties`, `.gitignore`, higiene de empacotamento, `tests/conftest.py` e implementa a suíte em três ondas por camada (`schemas`/`utils`/`files` → `tasks`/`configs`/orquestrador → `apps`/SMTP/ponto de entrada).
- **Modo incremental (projeto já existente):** diagnostica a suíte e as fixtures atuais sem sobrescrever configurações válidas, mapeia lacunas em módulos novos ou alterados e complementa os testes preservando a estrutura consolidada.
- Isola dependências externas (Selenium, Playwright, SMTP, APIs e orquestradores como BotCity Maestro) e neutraliza esperas (`time.sleep`, `tenacity`) para manter a suíte rápida e determinística.
- Exige docstrings em português e tipagem estática correta em todo código Python criado ou alterado (tanto em `tests/` quanto em eventuais ajustes em `src/`).

#### Limitações e o que não faz
- Não executa testes de integração ponta a ponta, testes com navegador real ou envio real de e-mails/chamadas de rede.
- Não substitui auditorias completas de SAST/SCA ou análise de complexidade (para isso, utilize `validar-qualidade-seguranca`).
- Não opera fluxos de versionamento, controle de branches, commits ou abertura de Pull Requests (atuação estritamente local).
- Não garante aprovação automática no servidor do SonarQube sem que o projeto possua cobertura adequada em ramos críticos e sem execução posterior da validação completa.

---

### 2. Validar Qualidade e Segurança (`validar-qualidade-seguranca`)
- **Arquivo principal:** [skills/validar-qualidade-seguranca/SKILL.md](skills/validar-qualidade-seguranca/SKILL.md)
- **Script determinístico:** [skills/validar-qualidade-seguranca/scripts/validar_qualidade_seguranca.py](skills/validar-qualidade-seguranca/scripts/validar_qualidade_seguranca.py)
- **Modelos de referência:** [skills/validar-qualidade-seguranca/references/templates.md](skills/validar-qualidade-seguranca/references/templates.md)

#### Funcionalidades
- Verifica e garante no `pyproject.toml` as dependências dev (`ruff`, `pytest`, `pytest-cov`, `pip-audit`) e as regras explícitas do `ruff` (`S`, `C90`, `max-complexity` e `per-file-ignores` liberando `S101` em `tests/`), sincronizando com `uv sync`.
- **Camada determinística (script Python via `uv run`):**
  - Valida que as regras obrigatórias do `ruff` estão explicitadas no `pyproject.toml` e executa `uv run ruff check` (completo ou focado via `--paths`).
  - Executa `uv run pytest`, gera `coverage.xml` e verifica meta mínima configurável (`--min-coverage`).
  - Executa `uv run pip-audit` para detecção de CVEs (SCA) e checa sincronia de versões entre `requirements.txt` e `uv.lock` quando ambos existem.
  - Inspeciona scripts e configurações de empacotamento para evitar inclusão indevida de `tests/`, `.env` e artefatos de cobertura.
- **Camada qualitativa:** orienta a revisão manual de exceções genéricas (`python:S112`), complexidade/acoplamento, riscos de credenciais fixas no código (incluindo falsos positivos em testes), práticas seguras de entrada/saída e lacunas em fluxos críticos (`except`, retentativas, contingências).
- Suporta tanto a **configuração inicial (do zero)** quanto a **revalidação após ajustes** (completa ou focada nos módulos alterados), seguindo o ciclo local: preparar ambiente → executar → diagnosticar → propor soluções → aplicar correções localmente quando solicitado → revalidar.

#### Limitações e o que não faz
- Antecipa os principais apontamentos de **SonarQube** e **Veracode**, mas não substitui as varreduras oficiais desses servidores (regras proprietárias de fluxo de dados profundo ou políticas corporativas específicas podem exigir conferência nas plataformas oficiais).
- A etapa de SCA (`pip-audit`) depende de acesso à base de vulnerabilidades para consultar CVEs atualizadas; em ambientes sem rede, a consulta externa pode falhar ou exigir base offline.
- A checagem de empacotamento analisa padrões estáticos em scripts e manifestos comuns, podendo emitir avisos que exigem confirmação manual em scripts altamente customizados.
- Não cria suítes de testes do zero em ondas (para isso, utilize `criar-testes-unitarios`).
- Atuação estritamente local: não executa comandos de versionamento, branches ou esteiras externas.

---

### 3. Estruturar Commits (`estruturar-commits`)
- **Arquivo principal:** [skills/estruturar-commits/SKILL.md](skills/estruturar-commits/SKILL.md)

#### Funcionalidades
- Agnóstica de linguagem e stack: pode ser utilizada tanto em projetos Python RPA quanto em qualquer outro repositório Git.
- Inspeciona o repositório em modo somente leitura (`git status`, `git diff`, `git diff --cached`, `git log` e arquivos novos relevantes) para compreender todas as alterações e respeitar a convenção de commits do projeto (ou aplicar *Conventional Commits* como padrão).
- Alerta sobre arquivos sensíveis ou temporários (`.env`, credenciais, logs, caches, artefatos de build/cobertura) e os exclui do plano de commits.
- Agrupa as alterações em commits lógicos e atômicos, indicando exatamente quais arquivos pertencem a cada commit, a mensagem sugerida e a justificativa do agrupamento.
- Gera um bloco pronto com a sequência de comandos `git add -- ...` e `git commit -m "..."` para o usuário revisar, copiar e executar manualmente, solicitar ajustes ou pedir para o agente executar sob demanda.

#### Limitações e o que não faz
- Nunca executa `git add`, `git commit`, `git reset` ou `git push` antes da revisão e aprovação explícita do usuário.
- Não faz `git push`, criação/troca de branches ou abertura de Pull Requests automaticamente.
- Não contorna hooks `pre-commit` com `--no-verify` sem autorização explícita; em caso de falha durante execução aprovada, interrompe imediatamente e reporta o estado atual.

---

## Quando usar cada skill

- Use **`criar-testes-unitarios`** para estruturar, criar em ondas ou complementar a suíte de testes unitários, `conftest.py` e geração de `coverage.xml`.
- Use **`validar-qualidade-seguranca`** para configurar regras locais de qualidade/segurança ou executar rodadas completas/focadas de auditoria (lint, SAST, complexidade, cobertura mínima, SCA e empacotamento).
- Use **`estruturar-commits`** em qualquer repositório Git para analisar o diff atual, dividir alterações em commits lógicos e gerar (ou executar após revisão) os comandos de commit.

## Pré-requisitos do projeto alvo

- Para `criar-testes-unitarios` e `validar-qualidade-seguranca`: projeto Python gerenciado com `pyproject.toml` e `uv` instalado no ambiente local (Windows/PowerShell ou Linux/macOS).
- Para `estruturar-commits`: repositório Git inicializado com `git` disponível no terminal (independente da linguagem do projeto).
- Permissões locais de leitura/escrita no diretório do projeto alvo.

## Instalação local

Copie a pasta `dev-python-rpa/` para:
- **Projeto (workspace):** `<seu-projeto>/.agents/plugins/dev-python-rpa/`
- **Global (usuário):** `~/.gemini/config/plugins/dev-python-rpa/` (ou `%USERPROFILE%\.gemini\config\plugins\dev-python-rpa\` no Windows)
