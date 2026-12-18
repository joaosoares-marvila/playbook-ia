# Modelos de Referência — Validar Qualidade e Segurança (Dev Python RPA)

Modelos base para configurar validações locais de qualidade (SonarQube) e segurança (Veracode SAST/SCA) em projetos Python RPA em camadas. Adapte caminhos, versão do Python e limites conforme o projeto alvo.

## 1. `pyproject.toml` (dependências dev, `ruff` SAST/C90 e cobertura)

```toml
[dependency-groups]
dev = [
    "pytest>=8.0",
    "pytest-cov>=5.0",
    "ruff>=0.6",
    "pip-audit>=2.7",
]

[tool.ruff]
target-version = "py311"
line-length = 100

[tool.ruff.lint]
select = [
    "E",    # erros de estilo (pycodestyle)
    "F",    # análise estática (pyflakes)
    "I",    # ordenação de importações (isort)
    "B",    # detecção de potenciais defeitos (flake8-bugbear)
    "S",    # segurança / SAST local (flake8-bandit)
    "C90",  # complexidade ciclomática (mccabe)
]

[tool.ruff.lint.mccabe]
max-complexity = 10

[tool.ruff.lint.per-file-ignores]
"tests/**/*.py" = ["S101"]
"tests/*.py" = ["S101"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["."]
addopts = "-ra -q"

[tool.coverage.run]
source = ["src"]
branch = true
omit = [
    "*/__init__.py",
    "tests/*",
]

[tool.coverage.report]
show_missing = true
skip_covered = false
exclude_lines = [
    "pragma: no cover",
    "if __name__ == .__main__.:",
    "if TYPE_CHECKING:",
]
```

## 2. `sonar-project.properties`

```properties
sonar.projectKey=seu-projeto-rpa
sonar.projectName=Seu Projeto RPA
sonar.sources=src
sonar.tests=tests
sonar.python.version=3.11
sonar.python.coverage.reportPaths=coverage.xml
sonar.exclusions=**/__init__.py,tests/**
```

## 3. Lista de verificação rápida da análise qualitativa

- **Exceções (`python:S112`):** há `raise Exception(...)` genéricos que devem ser trocados por exceções específicas?
- **Complexidade:** funções longas ou com aninhamento profundo podem ser divididas em funções auxiliares coesas?
- **Credenciais e segredos:** há literais com aparência de senha/token/chave em `src/` ou `tests/`?
- **Segurança de execução:** `yaml.safe_load` utilizado? SSL não desabilitado (`verify=False`)? `subprocess` sem `shell=True`?
- **Cobertura crítica:** blocos `except`, retentativas, contingências e decisões de regra de negócio estão cobertos?
- **Empacotamento:** scripts de empacotamento/compactação excluem explicitamente `tests/`, `.env`, `coverage.xml`, `.coverage` e `htmlcov/`?
