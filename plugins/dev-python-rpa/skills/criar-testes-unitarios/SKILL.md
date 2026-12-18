---
name: criar-testes-unitarios
description: >-
  Cria, evolui e valida localmente testes unitários e cobertura XML em projetos
  de automação Python RPA em camadas. Use sempre que o usuário pedir para criar
  uma suíte de testes unitários do zero, complementar ou atualizar testes após
  ajustes/evoluções em um projeto existente, configurar pytest e pytest-cov com
  coverage.xml, estruturar conftest.py ou isolar dependências externas
  (Selenium, Playwright, SMTP, APIs e orquestradores como BotCity Maestro).
---

# Criar Testes Unitários

Padroniza a configuração, implementação, evolução e validação local de testes unitários e cobertura XML em projetos Python RPA em camadas, garantindo isolamento de dependências externas.

> Para modelos prontos de `pyproject.toml`, `sonar-project.properties`, `.gitignore` e `tests/conftest.py`, consulte [references/templates.md](references/templates.md).
> Para auditorias completas de qualidade e segurança antecipando apontamentos de **SonarQube** e **Veracode (SAST/SCA)**, utilize a skill `validar-qualidade-seguranca`.

## Escopo de atuação

Esta skill atua **estritamente em ambiente local**: diagnostica o projeto, propõe a estratégia de testes, implementa ou ajusta arquivos localmente quando solicitado e executa validações locais.

## Quando usar

- **Projeto do zero:** ao estruturar testes unitários, `conftest.py`, cobertura XML e `sonar-project.properties` em um projeto Python RPA que ainda não possui suíte de testes.
- **Projeto já existente (ajustes/evoluções):** ao adicionar ou atualizar testes após correções, refatorações ou novas funcionalidades em um projeto que já possui estrutura de testes configurada.
- Ao isolar dependências externas de automação (`schemas`, utilitários, manipulação de arquivos, tarefas em `tasks/`, encapsuladores de orquestrador, clientes web/desktop, SMTP e pontos de entrada).

## Pré-requisito obrigatório: ambiente e dependências (`pyproject.toml` + `uv sync`)

Antes de executar qualquer comando com `uv run`, garanta que as dependências de teste e lint estejam declaradas e sincronizadas:

1. Verifique o grupo `[dependency-groups] dev` no `pyproject.toml` do projeto alvo e confirme a presença de `pytest`, `pytest-cov` e `ruff`.
2. Se alguma dessas dependências não estiver declarada, inclua-a em `[dependency-groups] dev` sem sobrescrever dependências já existentes.
3. Verifique se o ambiente gerenciado pelo `uv` está sincronizado; caso não esteja (ou após adicionar dependências), execute:

```powershell
uv sync
```

## Fluxos de trabalho

Identifique o estágio do projeto antes de alterar arquivos:

### Modo A — Projeto do zero (nova implementação)

1. **Diagnosticar a estrutura do projeto**
   - Mapeie a árvore de arquivos e as camadas existentes (`schemas/`, `utils/`, `files/`, `tasks/`, `configs/`, `apps/`, encapsulador de orquestrador e pontos de entrada).
   - Identifique dependências externas a isolar: navegadores (Selenium/Playwright), servidores SMTP/APIs, orquestradores (ex.: BotCity Maestro) e estado global/atributos de classe.
2. **Preparar ambiente e configuração base**
   - Garanta `pytest`, `pytest-cov` e `ruff` em `[dependency-groups] dev` do `pyproject.toml` e execute `uv sync`.
   - Configure `[tool.pytest.ini_options]`, `[tool.coverage.run]` (com `branch = true` e exclusão de `__init__.py` e `tests/*`) e `[tool.coverage.report]` no `pyproject.toml`.
   - Configure `sonar-project.properties` apontando `sonar.sources`, `sonar.tests` e `sonar.python.coverage.reportPaths=coverage.xml`.
   - Atualize o `.gitignore` para ignorar `.coverage`, `.coverage.*`, `coverage.xml`, `htmlcov/` e `.pytest_cache/`.
   - Verifique scripts e configurações de empacotamento para garantir que `tests/` e artefatos de cobertura não sejam incluídos no pacote final.
3. **Estruturar `tests/` e `tests/conftest.py`**
   - Espelhe em `tests/` a hierarquia de `src/` e os arquivos de entrada.
   - Crie `tests/conftest.py` com:
     - Uma fixture `autouse=True` para resetar estado global ou atributos de classe de encapsuladores de orquestrador (conexão, cache de parâmetros, sinalizadores de finalização) antes e depois de cada teste.
     - Fábricas simples de schemas e arquivos temporários usando `tmp_path`.
4. **Implementar a suíte em ondas por camada** (seção abaixo) e validar localmente.

### Modo B — Projeto já existente (ajustes e evoluções)

1. **Diagnosticar o estado atual sem sobrescrever configurações válidas**
   - Inspecione `pyproject.toml`, `sonar-project.properties`, `tests/conftest.py` e a suíte de testes existente.
   - Preserve convenções, fixtures e configurações já corretas; adicione apenas o que estiver ausente (por exemplo, dependências faltantes em `[dependency-groups] dev` seguidas de `uv sync`).
2. **Mapear lacunas nos módulos novos ou alterados**
   - Rode a suíte atual com cobertura para identificar módulos novos, funções alteradas, ramos condicionais ou blocos `except` sem cobertura adequada.
   - Verifique se os módulos alterados introduziram novas dependências externas ou estado global que exijam novas fixtures ou limpeza no `conftest.py`.
3. **Complementar e atualizar os testes**
   - Atualize testes impactados por mudanças legítimas de regra de negócio e adicione cenários cobrindo novos comportamentos, validações e desvios.
   - Em código legado que ainda será refatorado, escreva primeiro testes que capturem o comportamento atual antes de alterar a implementação.
4. **Revalidar cobertura e lint** para confirmar ausência de regressões.

## Estratégia de implementação em ondas por camada

Siga a ordem de maior retorno de cobertura e menor acoplamento:

### Onda 1 — Lógica pura e arquivos (`schemas/`, `utils/`, `files/`)
- Teste `schemas/` sem mocks: formatos aceitos, campos obrigatórios vazios, conversão de strings vazias para `None` e regras de consistência.
- Teste `utils/` e `files/` usando `tmp_path` para gerar arquivos reais temporários (YAML, Excel, CSV, pastas) sem depender de caminhos fixos da máquina.
- Substitua `time.sleep` e esperas de retentativa (`tenacity`) por funções sem efeito via `monkeypatch` para manter a suíte instantânea.

### Onda 2 — Regras de negócio e configuração (`tasks/`, `configs/`, encapsulador de orquestrador)
- Use o padrão **Preparar-Executar-Verificar (AAA)** injetando objetos simulados (`MagicMock`) nas dependências das tarefas em `tasks/`.
- Valide tanto o caminho feliz quanto os desvios: exceções de regra de negócio (gerando alerta e seguindo o lote), erros inesperados, falhas de gravação e finalização parcial.
- Em `configs/` e encapsuladores de orquestrador, use `monkeypatch.setenv` e simulação do SDK para validar o comportamento conectado e a alternativa local.

### Onda 3 — Fronteiras externas e orquestração (`apps/`, envio de e-mail, orquestrador e ponto de entrada)
- Em automações de interface (`apps/`), simule o navegador e as esperas (`WebDriverWait`) para validar apenas decisões do código (URL de produção vs. homologação, retorno de sucesso vs. exceção de negócio, tempo limite de download). **Nunca abra navegador real em testes unitários.**
- Em envio de e-mail, simule `smtplib.SMTP` para validar anexos, opção de habilitação e tratamento de arquivo ausente.
- No orquestrador principal e no ponto de entrada, valide fluxo feliz, reporte de erro crítico e limpeza garantida no bloco `finally`.

## Padrão obrigatório em código Python (docstrings e tipagem)

Sempre que criar ou alterar qualquer arquivo Python (em `tests/`, como `conftest.py`, fixtures, auxiliares e casos de teste, ou em `src/`, quando houver ajustes de código):

- **Docstrings completas em português:** inclua ou atualize docstrings no módulo, classes, fixtures e funções criadas ou modificadas, descrevendo de forma objetiva o propósito, parâmetros e retorno quando aplicável.
- **Tipagem estática correta:** anote explicitamente todos os parâmetros e retornos (ex.: `-> None` em funções de teste, `-> Iterator[None]` em fixtures com `yield`, `tmp_path: Path`, `monkeypatch: pytest.MonkeyPatch`, `Callable[..., ...]`).
- **Atualização consistente:** ao modificar assinatura, comportamento ou cenários de uma função/teste existente, atualize sua docstring e suas anotações de tipo para que permaneçam fiéis ao código.

## Boas práticas de segurança nos testes

- Nunca utilize senhas, tokens, segredos ou chaves com aparência real em fixtures ou casos de teste (evita falsos positivos de credenciais fixas no código em análises SAST). Prefira valores claramente fictícios ou injeção via `monkeypatch.setenv`.
- Para auditoria completa de qualidade, SAST, SCA, complexidade ciclomática e conformidade SonarQube/Veracode, acione a skill **`validar-qualidade-seguranca`** após concluir a suíte.

## Validação local da suíte

Execute localmente após criar ou atualizar os testes (com o ambiente sincronizado via `uv sync`):

```powershell
uv run ruff check .
uv run pytest --cov=src --cov-report=term-missing --cov-report=xml:coverage.xml
```

**Critérios de aprovação:**
- 100% dos testes passando em poucos segundos, sem acesso a rede, navegador real ou arquivos fora de `tmp_path`.
- Relatório `coverage.xml` gerado e linhas/ramos críticos dos módulos alvo cobertos conforme `term-missing`.
- Todo código Python criado ou alterado possui docstrings em português e tipagem estática correta e atualizada.
- Lint (`ruff`) sem erros nos arquivos de código e teste.
- Scripts de empacotamento não incluem `tests/` nem artefatos de cobertura.

## Armadilhas comuns

- **Abrir navegador ou enviar e-mail real em teste unitário:** torna os testes lentos, frágeis e dependentes de ambiente. Isole sempre as bordas externas com simulações.
- **Vazamento de estado global entre testes:** classes com atributos estáticos/de classe (como encapsuladores de orquestrador) contaminam outros testes se não forem resetadas em `conftest.py`.
- **Testes lentos por causa de retentativas ou esperas:** neutralize `sleep` em laços de espera e decoradores `tenacity` nos testes de falha.
- **Construtores com efeito colateral:** se uma classe executa autenticação ou leitura/escrita no `__init__`, simule a dependência antes de instanciar em código legado e prefira extrair para um método explícito em novos projetos.
- **Falsos positivos de credenciais em testes:** evite literais de senha/token com formato realista em fixtures ou arquivos de teste.
- **Sobrescrever configurações existentes em projetos maduros:** ao atuar em projetos já estruturados, faça alterações incrementais preservando `conftest.py`, marcadores e regras já consolidadas.
