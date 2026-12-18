# Playbook de IA

Repositório central de **plugins** para agentes de IA, empacotando skills, regras, agentes, servidores MCP e hooks em bundles coesos que podem ser instalados, ativados e mantidos como uma única unidade.

## Estrutura do Repositório

```text
playbook-ia/
├── README.md
├── CONTRIBUTING.md
└── plugins/
    ├── analista-de-processos/
    │   ├── plugin.json
    │   ├── README.md
    │   └── skills/
    │       └── revisar-mapeamento-processo-negocio/
    │           └── SKILL.md
    └── dev-python-rpa/
        ├── plugin.json
        ├── README.md
        └── skills/
            ├── criar-testes-unitarios/
            │   ├── SKILL.md
            │   └── references/
            │       └── templates.md
            └── validar-qualidade-seguranca/
                ├── SKILL.md
                ├── references/
                │   └── templates.md
                └── scripts/
                    └── validar_qualidade_seguranca.py
```

## Catálogo de Plugins

| Plugin | Descrição | Skills incluídas | Pasta |
| :--- | :--- | :--- | :--- |
| **Analista de Processos** (`analista-de-processos`) | Análise, revisão e refinamento de mapeamentos de processos de negócio, avaliando completude e aderência para RPA. | [Refinamento de Processos de Negócio](plugins/analista-de-processos/skills/revisar-mapeamento-processo-negocio/SKILL.md) | [plugins/analista-de-processos](plugins/analista-de-processos/) |
| **Dev Python RPA** (`dev-python-rpa`) | Práticas e skills locais para testes unitários, qualidade (SonarQube) e segurança (Veracode SAST/SCA) em projetos Python RPA em camadas. | [Criar Testes Unitários](plugins/dev-python-rpa/skills/criar-testes-unitarios/SKILL.md), [Validar Qualidade e Segurança](plugins/dev-python-rpa/skills/validar-qualidade-seguranca/SKILL.md) | [plugins/dev-python-rpa](plugins/dev-python-rpa/) |

## Como usar

Cada pasta dentro de `plugins/` é um plugin autocontido com seu manifesto `plugin.json` e suas customizações (`skills/`, `rules/`, `agents/`, `mcp_config.json`, `hooks.json`):

- **Antigravity (por projeto)**: copie ou vincule `plugins/<nome-do-plugin>/` para `.agents/plugins/<nome-do-plugin>/` no repositório alvo.
- **Antigravity (global)**: copie ou vincule `plugins/<nome-do-plugin>/` para `~/.gemini/config/plugins/<nome-do-plugin>/` (`%USERPROFILE%\.gemini\config\plugins\<nome-do-plugin>\` no Windows).
- **Outros agentes (Cursor / Claude Code / Codex / Copilot)**: importe os arquivos `SKILL.md` e regras do plugin desejado no diretório de customizações do agente.

## Como contribuir

Quer adicionar um novo plugin ou expandir um plugin existente com novas skills, regras ou agentes? Consulte [CONTRIBUTING.md](CONTRIBUTING.md).
