# Modelos de Referência — Criar Testes Unitários (Dev Python RPA)

Modelos base para acelerar a configuração de projetos Python RPA em camadas. Adapte caminhos, nomes de pacote e chave do projeto conforme o projeto alvo.

## 1. `pyproject.toml`

```toml
[dependency-groups]
dev = [
    "pytest>=8.0",
    "pytest-cov>=5.0",
    "ruff>=0.6",
]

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

## 3. `.gitignore` (trecho para testes e cobertura)

```gitignore
# Testes e cobertura
.coverage
.coverage.*
coverage.xml
htmlcov/
.pytest_cache/
```

## 4. `tests/conftest.py` (exemplo base)

```python
"""Fixtures compartilhadas da suíte de testes unitários."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def resetar_estado_orquestrador() -> Iterator[None]:
    """Reseta estado global e atributos de classe de encapsuladores antes e depois de cada teste.

    Retorno:
        Iterador sem valor utilizado pelo ciclo de vida da fixture do pytest.
    """
    # Exemplo:
    # MaestroWrapper._instance = None
    # MaestroWrapper._params_cache = {}
    # MaestroWrapper._finished = False
    yield
    # Repita a limpeza na finalização para evitar vazamento entre testes.


@pytest.fixture
def arquivo_yaml_temporario(tmp_path: Path) -> Callable[[str, str], Path]:
    """Fornece fábrica para criar arquivos YAML temporários em ``tmp_path``.

    Parâmetros:
        tmp_path: Diretório temporário isolado fornecido pelo pytest.

    Retorno:
        Função auxiliar que grava o conteúdo YAML e retorna o caminho do arquivo criado.
    """
    def _criar(conteudo: str, nome_arquivo: str = "config.yaml") -> Path:
        """Grava um arquivo YAML temporário com o conteúdo informado."""
        caminho_arquivo = tmp_path / nome_arquivo
        caminho_arquivo.write_text(conteudo, encoding="utf-8")
        return caminho_arquivo

    return _criar
```
