# Contribuindo com o Playbook de IA

Este guia define o padrão para criar e manter **plugins** no repositório `playbook-ia`.

## Estrutura de um Plugin

Cada plugin reside em sua própria pasta dentro de `plugins/`, nomeada em `kebab-case`, contendo apenas os subdiretórios que efetivamente utiliza:

```text
plugins/
└── <nome-do-plugin>/
    ├── plugin.json               # Obrigatório: manifesto do plugin
    ├── README.md                 # Documentação voltada para humanos
    ├── skills/                   # Opcional: skills do plugin
    │   └── <nome-da-skill>/
    │       ├── SKILL.md          # Obrigatório para cada skill
    │       ├── scripts/          # Opcional: scripts determinísticos (com docstrings e tipagem)
    │       └── references/       # Opcional: modelos, listas de verificação e exemplos
    ├── rules/                    # Opcional: rules/AGENTS.md (sempre ativo com o plugin)
    ├── agents/                   # Opcional: subagentes em markdown (<agent>.md)
    ├── mcp_config.json           # Opcional: servidores MCP do plugin
    ├── hooks.json                # Opcional: hooks do plugin
    └── assets/                   # Opcional: assets/logo.svg (ou .png/.webp)
```

## Padrão do `plugin.json`

Use apenas os campos oficiais suportados pelo manifesto:

```json
{
  "name": "nome-do-plugin",
  "displayName": "Nome do Plugin",
  "version": "1.0.0",
  "description": "Resumo em uma ou duas frases sobre o que o plugin faz e para quem serve.",
  "suggestedPrompts": [
    "Primeiro prompt de exemplo",
    "Segundo prompt de exemplo",
    "Terceiro prompt de exemplo"
  ]
}
```

- `name`: identificador único global em `kebab-case` (evite colisões com outros plugins).
- `displayName`: nome legível exibido em cards e menus.
- `description`: objetivo claro do plugin (usado em buscas e catálogos).
- `suggestedPrompts`: até 3 prompts iniciais recomendados.

## Padrão do `SKILL.md`

Todo `SKILL.md` dentro de `skills/<nome-da-skill>/` deve iniciar com frontmatter YAML (`name` e `description`):

```markdown
---
name: nome-da-skill
description: >-
  Descrição objetiva do que a skill faz e quando o agente deve ativá-la.
---

# Título da Skill

Resumo curto do objetivo.

## Quando usar
...

## Passos
...

## Armadilhas comuns
...
```

## Boas práticas

- **Um propósito coeso por plugin**: agrupe skills, regras e MCPs que pertençam ao mesmo papel, domínio ou ferramenta.
- **README estruturado por plugin**: todo `plugins/<nome-do-plugin>/README.md` deve apresentar visão geral das skills, detalhamento de **funcionalidades**, **limitações / o que não faz**, pré-requisitos e instruções de instalação local.
- **Idioma 100% em português**: todas as skills, referências, comentários e mensagens devem ser escritas integralmente em português (mantendo em inglês apenas nomes próprios de ferramentas, comandos e identificadores técnicos).
- **Documentação e tipagem em scripts determinísticos**: todo script determinístico em `scripts/` deve possuir documentação a nível de código — **docstrings completas** (módulo, classes e funções) e **tipagem estática correta** em todas as assinaturas e constantes.
- **Passos verificáveis**: inclua critérios objetivos de aprovação e comandos de validação nas skills.
- **Separação de detalhes**: mantenha o `SKILL.md` conciso e coloque modelos longos em `references/`.
- **Segurança**: nunca inclua credenciais, tokens, URLs internas sensíveis ou dados reais de produção.

## Checklist antes de abrir PR

1. O plugin está em `plugins/<nome-do-plugin>/` em `kebab-case` com `plugin.json` válido.
2. Cada skill possui `SKILL.md` com frontmatter válido (`name` e `description`).
3. O plugin e suas skills foram listados no **Catálogo de Plugins** em [README.md](README.md).
4. Não há dados sensíveis ou dependências específicas de máquina local.
