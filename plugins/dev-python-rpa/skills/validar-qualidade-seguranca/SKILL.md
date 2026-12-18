---
name: validar-qualidade-seguranca
description: >-
  Executa validações locais de qualidade, cobertura e segurança em projetos de
  automação Python RPA, antecipando apontamentos de SonarQube e Veracode
  (SAST/SCA). Use sempre que o usuário pedir para auditar qualidade ou segurança
  localmente, configurar ruff com regras S (flake8-bandit) e complexidade C90,
  rodar pip-audit para CVEs, verificar higiene de empacotamento, estruturar
  validações do zero ou revalidar o projeto após ajustes e evoluções.
---

# Validar Qualidade e Segurança

Orquestra validações locais determinísticas e análise qualitativa em projetos Python RPA em camadas, antecipando apontamentos de **SonarQube** (qualidade, complexidade, cobertura) e **Veracode** (SAST e SCA).

> Para modelos de configuração (`pyproject.toml` com regras `S` e `C90`, `per-file-ignores`, `sonar-project.properties`) e lista de verificação qualitativa, consulte [references/templates.md](references/templates.md).
> Quando o projeto precisar criar ou expandir a suíte de testes unitários em ondas, utilize a skill `criar-testes-unitarios`.

## Escopo e fluxo local

Esta skill atua **estritamente em ambiente local**, seguindo sempre o ciclo:

**preparar ambiente (`pyproject.toml` + `uv sync`) → executar → diagnosticar → propor soluções → aplicar correções localmente quando solicitado → revalidar**

## Quando usar

- **Modo inicial (do zero):** ao estruturar pela primeira vez o ambiente local de validação de qualidade e segurança em um projeto Python RPA.
- **Modo revalidação (após ajustes):** ao rodar uma nova rodada de validação completa ou focada em módulos alterados após correções, refatorações ou novas funcionalidades, garantindo ausência de regressões, novas vulnerabilidades ou queda de cobertura.
- Ao investigar previamente alertas esperados de SonarQube (ex.: `python:S112`, complexidade ciclomática, cobertura) ou Veracode (SAST, SCA/CVEs, credenciais fixas no código, empacotamento indevido).

## Pré-requisito obrigatório: `pyproject.toml` (dependências + regras do `ruff`) e `uv sync`

Antes de rodar o script determinístico ou qualquer ferramenta via `uv run` (tanto no modo inicial quanto na revalidação):

1. **Dependências de desenvolvimento:** inspecione o grupo `[dependency-groups] dev` no `pyproject.toml` do projeto alvo e verifique se constam:
   - `ruff`
   - `pytest`
   - `pytest-cov`
   - `pip-audit`
   - Caso alguma dependência não esteja declarada, adicione-a ao grupo `[dependency-groups] dev` preservando as demais configurações já presentes.
2. **Regras explícitas do `ruff` no `pyproject.toml`:** verifique se o `pyproject.toml` declara explicitamente:
   - `[tool.ruff.lint]` com as regras de segurança `S` (`flake8-bandit`) e complexidade ciclomática `C90` em `select` (ou `extend-select`);
   - `[tool.ruff.lint.mccabe]` com `max-complexity` definido (ex.: `10`);
   - `[tool.ruff.lint.per-file-ignores]` (ou `extend-per-file-ignores`) ignorando `S101` para `tests/` (`"tests/**/*.py" = ["S101"]` e `"tests/*.py" = ["S101"]`).
   - **Caso alguma dessas configurações não esteja explicitada no `pyproject.toml`, altere o `pyproject.toml` para incluí-las** (preservando regras e opções já existentes no projeto). Não passe regras do `ruff` apenas por flags de linha de comando.
3. **Sincronização do ambiente:** verifique se o ambiente gerenciado pelo `uv` está sincronizado; caso não esteja (ou após alterar o `pyproject.toml`), execute:

```powershell
uv sync
```

## Modos de operação

### Modo A — Configuração inicial (do zero)

Use quando o projeto ainda não possui configuração de qualidade/segurança:

1. Garanta as dependências dev e as regras explícitas do `ruff` (`S`, `C90`, `max-complexity` e `per-file-ignores` para `tests/`) no `pyproject.toml` (veja [references/templates.md](references/templates.md)) e execute `uv sync`.
2. Configure `[tool.pytest.ini_options]`, `[tool.coverage.run]` e `[tool.coverage.report]` no `pyproject.toml` (caso ainda não existam).
3. Configure `sonar-project.properties` apontando `sonar.sources`, `sonar.tests` e `sonar.python.coverage.reportPaths=coverage.xml`.
4. Verifique se scripts de empacotamento excluem `tests/`, `.env` e artefatos de cobertura (`coverage.xml`, `.coverage`, `htmlcov/`).
5. Execute a primeira rodada completa com o script determinístico para estabelecer a linha de base.

### Modo B — Revalidação após ajustes e evoluções

Use quando o projeto já possui estrutura configurada e passou por alterações:

1. Confirme que `[dependency-groups] dev` contém todas as ferramentas e que as regras do `ruff` (`S`, `C90`, `max-complexity` e `per-file-ignores` para `tests/`) estão explicitadas no `pyproject.toml`; se alguma regra ou dependência estiver faltando, complemente o `pyproject.toml` **sem sobrescrever configurações já válidas** e execute `uv sync`.
2. Execute o script determinístico:
   - **Rodada completa:** recomendada para garantir que não houve regressão global de cobertura, lint ou dependências.
   - **Rodada focada nos módulos alterados:** use `--paths` (para `ruff`) e/ou `--test-paths` (para `pytest`) durante o diagnóstico iterativo, finalizando com uma rodada completa.
3. Compare a cobertura atual, novos apontamentos do `ruff` (`S`/`C90`), CVEs e higiene de empacotamento com o estado anterior esperado, garantindo que os ajustes não introduziram regressões nem queda de qualidade.

## Camada 1 — Execução determinística (`scripts/validar_qualidade_seguranca.py`)

Execute o script incluído nesta skill a partir da raiz do projeto alvo via `uv run`:

```powershell
# Rodada completa (padrão: src/, meta de cobertura 80%)
uv run python <caminho-da-skill>/scripts/validar_qualidade_seguranca.py --project-root . --min-coverage 80

# Rodada focada em módulos alterados (exemplo)
uv run python <caminho-da-skill>/scripts/validar_qualidade_seguranca.py --project-root . --paths src/tasks/processar.py tests/tasks/test_processar.py --test-paths tests/tasks/test_processar.py

# Saída estruturada em JSON (opcional)
uv run python <caminho-da-skill>/scripts/validar_qualidade_seguranca.py --project-root . --json
```

O script retorna um resumo objetivo (`PASSOU` / `FALHOU` / `AVISO` / `PULADO`) cobrindo:
1. **Qualidade e SAST local (`uv run ruff check`):** primeiro valida que o `pyproject.toml` explicita as regras `S`, `C90`, `max-complexity` e `per-file-ignores` de `S101` em `tests/`; em seguida executa `uv run ruff check` usando exclusivamente as regras configuradas no `pyproject.toml`.
2. **Testes e cobertura (`uv run pytest`):** execução da suíte, geração de `coverage.xml` e verificação contra `--min-coverage`.
3. **Auditoria de dependências / SCA (`uv run pip-audit`):** verificação de CVEs conhecidas (`requirements.txt` ou ambiente local) e validação de sincronia entre `requirements.txt` e `uv.lock` quando ambos existirem.
4. **Higiene de empacotamento e artefatos:** inspeção de scripts/configurações de empacotamento para detectar inclusão indevida de `tests/`, `.env` ou artefatos de cobertura.

## Camada 2 — Análise qualitativa (não-determinística)

Após rodar o script determinístico, complemente o diagnóstico inspecionando manualmente o código (ou os arquivos alterados) para pontos que ferramentas automatizadas não capturam por completo:

1. **Exceções genéricas (`python:S112` no SonarQube):** identifique `raise Exception(...)` ou `except Exception:` excessivamente amplos sem tratamento ou relançamento adequado e proponha exceções específicas de domínio ou da biblioteca padrão.
2. **Complexidade e legibilidade:** além das funções sinalizadas por `C90`, identifique funções longas com múltiplos níveis de aninhamento ou responsabilidades misturadas que dificultam manutenção e testes.
3. **Riscos de credenciais fixas no código (falsos positivos e reais no Veracode):** revise tanto `src/` quanto `tests/` em busca de literais de senha, token, chave de API ou strings de conexão com aparência real; substitua por variáveis de ambiente/cofre em produção e valores claramente fictícios ou `monkeypatch.setenv` nos testes.
4. **Práticas seguras de entrada/saída e rede:** verifique uso de `yaml.safe_load`, validação SSL padrão (`verify=True`), ausência de `shell=True` desnecessário em `subprocess` e sanitização de caminhos de arquivo.
5. **Lacunas de cobertura em fluxos críticos:** analise as linhas ausentes no relatório `term-missing` para garantir que blocos `except`, retentativas, contingências e validações de regra de negócio não fiquem descobertos.

## Diagnóstico, correção e revalidação

1. Apresente ao usuário um diagnóstico consolidado separando:
   - **Achados determinísticos** (por etapa: `ruff`, `pytest`/cobertura, `pip-audit`/sincronia, empacotamento).
   - **Achados qualitativos** (com arquivo, impacto esperado em SonarQube/Veracode e prioridade).
2. Proponha soluções objetivas para cada apontamento.
3. Quando solicitado pelo usuário, aplique as correções localmente.
4. Execute novamente o script determinístico para confirmar que todos os critérios passaram e que nenhuma regressão foi introduzida.

## Ferramentas locais de apoio (opcionais)

Quando disponíveis no ambiente local do desenvolvedor, podem complementar a análise:
- **SonarQube for IDE (SonarLint):** retorno imediato no editor para regras específicas de Python (incluindo `python:S112` e problemas de manutenibilidade).
- **`gitleaks` em modo local de diretório:** útil para varredura adicional de segredos em arquivos locais (ex.: `gitleaks dir .`), sem necessidade de integração com histórico ou esteiras externas.

## Armadilhas comuns

- **Rodar ferramentas sem `uv sync`:** executar `uv run` após editar o `pyproject.toml` sem sincronizar pode usar versões defasadas ou falhar por pacote ausente.
- **Bloquear `assert` nos testes com regra `S101`:** sempre garanta `per-file-ignores` liberando `S101` em `tests/**`.
- **Desincronia entre `uv.lock` e `requirements.txt`:** atualizar apenas um dos arquivos faz o SCA local divergir das dependências efetivamente empacotadas.
- **Confiar apenas no percentual total de cobertura:** cobertura alta em `schemas/` pode mascarar blocos `except` e fluxos críticos descobertos em `tasks/` e `apps/`.
- **Sobrescrever configurações de um projeto já maduro:** no modo revalidação, preserve regras existentes no `pyproject.toml` e no `sonar-project.properties`, ajustando apenas lacunas pontuais.
