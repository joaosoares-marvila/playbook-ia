---
name: estruturar-commits
description: >-
  Analisa o diff e o estado atual do repositório Git, entende as alterações no
  código e propõe commits lógicos e atômicos, indicando arquivos por commit,
  mensagens padronizadas e uma sequência pronta de comandos git para revisão,
  cópia manual ou execução sob demanda. Use sempre que o usuário pedir ajuda
  para organizar, estruturar, dividir ou criar commits, revisar o diff antes de
  commitar ou gerar mensagens e comandos de git commit.
---

# Estruturar Commits

Analisa o estado atual do repositório Git, agrupa as alterações em **commits lógicos e atômicos**, sugere mensagens claras e gera uma sequência de comandos `git` pronta para o usuário revisar, copiar e executar manualmente ou solicitar que o agente execute.

## Quando usar

- Ao finalizar um bloco de trabalho com múltiplos arquivos alterados e precisar organizá-los em commits coerentes antes de abrir Pull Request.
- Quando o repositório tem mudanças misturadas (ex.: configuração, refatoração, nova funcionalidade, correção de bug e testes) que devem ser separadas em commits distintos.
- Quando o usuário pedir sugestões de mensagens de commit com base no `git diff` atual.
- Quando o usuário quiser um roteiro revisável de comandos `git add` e `git commit` antes de efetivar as alterações no histórico.

## Passos

### 1. Inspecionar o repositório (somente leitura)

Execute comandos de leitura para mapear todas as alterações sem modificar o estado do Git:

```bash
git status --short
git diff --stat
git diff --cached --stat
git log -n 10 --oneline
```

Em seguida, inspecione o conteúdo real das mudanças:
- Use `git diff` e `git diff --cached` para entender o propósito técnico de cada alteração.
- Para arquivos novos (*untracked*) relevantes ao código, leia o conteúdo necessário para classificá-los (evite ler arquivos binários, caches ou saídas muito grandes).
- Observe o `git log` recente para identificar a convenção de commits do projeto (idioma, uso de *Conventional Commits*, escopos, estilo).

**Verificações de segurança e higiene:**
- Identifique arquivos que **não devem ser commitados**: segredos/credenciais (`.env`, chaves, tokens), artefatos temporários ou de build (logs, caches, relatórios de cobertura, arquivos de saída gerados em execução ou dependências locais).
- Se encontrar arquivos assim, **exclua-os do plano de commits**, alerte o usuário explicitamente e sugira incluí-los no `.gitignore` quando aplicável.
- Se já houver arquivos na *staging area* (`git diff --cached`), informe ao usuário; se precisar reorganizá-los entre commits diferentes, inclua `git reset` (ou `git restore --staged .`) explicitamente no início da sequência de comandos.

### 2. Agrupar as alterações em commits lógicos

Divida as alterações por **intenção semântica** (um objetivo claro por commit), evitando commits gigantes ("atualizações gerais") ou fragmentação excessiva sem sentido.

Sugestão de ordem lógica de commits (adapte conforme a arquitetura e linguagem do projeto):
1. **Infraestrutura, dependências e configuração**: gerenciadores de pacotes, arquivos de build, CI/CD, `.gitignore`, linters e configurações de ambiente.
2. **Estruturas base e utilitários**: modelos, schemas, tipos, interfaces, helpers e exceções compartilhadas.
3. **Regras de negócio, serviços e integrações**: módulos de domínio, casos de uso, componentes, clientes de API/banco ou integrações externas.
4. **Pontos de entrada e orquestração**: rotas, controllers, CLI, entrypoints ou fluxo principal.
5. **Testes automatizados**: testes unitários, de integração, mocks e fixtures.
6. **Documentação**: `README.md`, guias, diagramas e changelogs.

**Boas práticas de agrupamento:**
- Separe **refatorações** de **novas funcionalidades** ou **correções de bug** sempre que estiverem em arquivos distintos.
- Se um único arquivo misturar mudanças independentes, sinalize ao usuário e sugira `git add -p <arquivo>` (ou justifique por que mantê-lo em um único commit se a separação parcial não compensar).
- Agrupe arquivos renomeados ou movidos junto com os ajustes de imports diretamente ligados à movimentação.

### 3. Redigir as mensagens de commit

- Siga o padrão já utilizado no histórico do repositório (`git log`).
- Caso o repositório não tenha padrão definido, adote **Conventional Commits** no idioma predominante do projeto (padrão: português):
  - Formato: `<tipo>(<escopo>): <descrição curta no imperativo>` (omita `<escopo>` se a mudança for transversal).
  - Tipos principais: `feat`, `fix`, `refactor`, `test`, `chore`, `docs`, `build`, `ci`, `perf`, `style`.
- Mantenha o título objetivo (até ~72 caracteres), no modo imperativo (ex.: `feat(auth): adiciona validação de token expirado`).
- Inclua um segundo `-m` com corpo curto apenas quando houver contexto importante (motivação, regra de negócio ou impacto relevante).

### 4. Apresentar o plano e a sequência de comandos Git (sem executar)

> **Regra obrigatória:** **NUNCA** execute `git add`, `git commit`, `git reset` ou `git push` antes da revisão e autorização explícita do usuário.

Entregue a resposta estruturada em quatro blocos claros:

1. **Resumo da análise**
   - Visão geral do que foi alterado no repositório.
   - Alertas (arquivos ignorados/sensíveis deixados de fora, arquivos já em staging ou alterações misturadas no mesmo arquivo).

2. **Plano de commits**
   - Para cada commit numerado (`Commit 1`, `Commit 2`, ...):
     - **Mensagem**: título (e corpo, se houver).
     - **Arquivos**: lista exata dos caminhos incluídos.
     - **Motivo**: uma frase curta explicando a lógica do agrupamento.

3. **Comandos Git para revisão e cópia**
   - Um bloco de código pronto para copiar e colar, com comentários identificando cada commit, `git add -- <arquivos>` com aspas nos caminhos quando necessário e `git commit -m "..."`.
   - Não inclua `git push` para ser executado automaticamente (se quiser mencionar, deixe apenas como nota opcional separada).
   - Exemplo de formato esperado:

```bash
# Commit 1: ajustes de configuração e arquivos ignorados
git add -- ".gitignore" "config/settings.yaml"
git commit -m "chore(config): atualiza configurações padrão e regras de ignore"

# Commit 2: nova validação no serviço principal
git add -- "src/services/validator.ext" "src/models/payload.ext"
git commit -m "feat(validator): adiciona validação de campos obrigatórios no payload"

# Commit 3: cobertura de testes para a nova validação
git add -- "tests/services/test_validator.ext"
git commit -m "test(validator): adiciona testes unitários para validação de payload"
```

4. **Confirmação de próximo passo**
   - Informe explicitamente ao usuário que ele pode:
     - **Copiar e executar** os comandos manualmente no terminal;
     - **Solicitar ajustes** no plano (unir/dividir commits, mudar mensagens ou remover arquivos); ou
     - **Pedir para executar agora**, caso queira que o agente rode a sequência de commits aprovada.

### 5. Executar os commits (somente após aprovação explícita)

Quando o usuário pedir para executar os comandos propostos (ou uma versão ajustada por ele):

1. Se houver staging prévio que precise ser reorganizado e isso constar no plano aprovado, limpe a staging area primeiro (`git reset`).
2. Execute a sequência **commit por commit**, exatamente conforme aprovado.
3. Em caso de erro (ex.: falha em hook `pre-commit`, erro de caminho ou working tree modificada):
   - **Pare imediatamente** a execução dos commits restantes.
   - Nunca contorne hooks com `--no-verify` sem autorização explícita do usuário.
   - Mostre o erro, o estado atual (`git status --short`) e os commits já concluídos.
4. Ao concluir todos os commits com sucesso, valide e apresente o resultado final com:

```bash
git log -n <quantidade_de_commits> --oneline
git status --short
```

## Armadilhas comuns

- **Commitar antes de o usuário revisar**: sempre pare no passo 4 e aguarde aprovação antes de rodar qualquer comando que altere a staging area ou o histórico Git.
- **Subir arquivos sensíveis ou temporários**: nunca inclua `.env`, credenciais, logs, artefatos de build/cobertura ou diretórios de cache sem confirmação expressa.
- **Usar `git add .` ou `git add -A` em planos multi-commit**: sempre liste explicitamente os arquivos de cada commit com `git add -- <arquivo1> <arquivo2>` para garantir precisão e evitar vazamento de arquivos não desejados.
- **Ignorar o staging atual**: esquecer que já existiam arquivos em `git diff --cached` pode incluir arquivos extras no primeiro commit sem o usuário perceber.
- **Executar `git push` sem pedido**: esta skill organiza e cria commits locais; só faça `push` se o usuário pedir explicitamente.
