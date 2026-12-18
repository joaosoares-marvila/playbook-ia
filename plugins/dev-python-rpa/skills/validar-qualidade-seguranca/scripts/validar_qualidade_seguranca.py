#!/usr/bin/env python3
"""Validação determinística local de qualidade e segurança para projetos Python RPA.

Executa via ``uv run`` (com opção de fallback para o interpretador atual) e consolida
um resumo objetivo (PASSOU / FALHOU / AVISO / PULADO) cobrindo:
  1. Qualidade e SAST local (``ruff`` com regras explicitadas no ``pyproject.toml``).
  2. Testes unitários e cobertura XML (``pytest`` + ``pytest-cov`` + meta mínima).
  3. Auditoria de dependências / SCA (``pip-audit`` + sincronia ``uv.lock``/``requirements.txt``).
  4. Higiene de empacotamento e artefatos (exclusão de ``tests/``, ``.env`` e cobertura).

Uso típico no Windows/PowerShell:
    uv run python <caminho>/validar_qualidade_seguranca.py --project-root . --min-coverage 80
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Final, Sequence

try:
    import tomllib  # Python 3.11+
except ModuleNotFoundError:  # pragma: no cover
    tomllib = None  # type: ignore[assignment]

STATUS_PASS: Final[str] = "PASSOU"
STATUS_FAIL: Final[str] = "FALHOU"
STATUS_WARN: Final[str] = "AVISO"
STATUS_SKIP: Final[str] = "PULADO"

SENSITIVE_PATTERNS: Final[tuple[str, ...]] = (
    "tests/",
    "tests\\",
    ".env",
    "coverage.xml",
    ".coverage",
    "htmlcov",
    ".pytest_cache",
)

PACKAGING_FILES: Final[tuple[str, ...]] = (
    "build.ps1",
    "build.sh",
    "build.bat",
    "package.ps1",
    "package.sh",
    "deploy.ps1",
    "deploy.sh",
    "Makefile",
    "Dockerfile",
    "MANIFEST.in",
    "setup.py",
    "setup.cfg",
)

ARCHIVE_COMMAND_RE: Final[re.Pattern[str]] = re.compile(
    r"(Compress-Archive|zip\s+-r|tar\s+-c|make_archive|ZipFile)",
    re.IGNORECASE,
)


@dataclass
class CheckResult:
    """Representa o resultado consolidado de uma etapa de validação.

    Atributos:
        name: Nome legível da etapa executada.
        status: Situação final (``PASSOU``, ``FALHOU``, ``AVISO`` ou ``PULADO``).
        summary: Resumo objetivo do resultado obtido.
        details: Lista opcional de linhas com detalhes ou apontamentos encontrados.
        command: Comando externo executado, quando aplicável.
    """

    name: str
    status: str
    summary: str
    details: list[str] = field(default_factory=list)
    command: str | None = None


def _normalize_pkg_name(name: str) -> str:
    """Normaliza o nome de um pacote Python conforme a convenção PEP 503.

    Parâmetros:
        name: Nome original do pacote.

    Retorno:
        Nome normalizado em minúsculas com separadores convertidos para hífen.
    """
    return re.sub(r"[-_.]+", "-", name.strip()).lower()


def _build_tool_cmd(tool: str, args: Sequence[str], use_uv: bool) -> list[str]:
    """Monta a linha de comando para executar uma ferramenta do projeto.

    Parâmetros:
        tool: Nome do executável/módulo (ex.: ``ruff``, ``pytest``, ``pip-audit``).
        args: Argumentos adicionais repassados à ferramenta.
        use_uv: Indica se deve preferir a execução via ``uv run``.

    Retorno:
        Lista de tokens pronta para ser enviada ao ``subprocess.run``.
    """
    if use_uv and shutil.which("uv"):
        return ["uv", "run", tool, *args]
    return [sys.executable, "-m", tool, *args]


def _run_cmd(cmd: Sequence[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    """Executa um comando externo capturando saída padrão e saída de erro em UTF-8.

    Parâmetros:
        cmd: Sequência de argumentos do comando.
        cwd: Diretório de trabalho onde o comando será executado.

    Retorno:
        Objeto ``CompletedProcess[str]`` com código de retorno e saídas capturadas.
    """
    return subprocess.run(
        list(cmd),
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def _trim_lines(text: str, max_lines: int = 30) -> list[str]:
    """Filtra linhas vazias e limita a saída a uma quantidade máxima de linhas.

    Parâmetros:
        text: Texto bruto retornado por uma ferramenta.
        max_lines: Quantidade máxima de linhas mantidas no resumo.

    Retorno:
        Lista de linhas enxutas, com indicador final caso haja truncamento.
    """
    lines = [line.rstrip() for line in text.splitlines() if line.strip()]
    if len(lines) > max_lines:
        extra = len(lines) - max_lines
        return [*lines[:max_lines], f"... (+{extra} linhas omitidas)"]
    return lines


def _load_pyproject(pyproject_path: Path) -> dict[str, Any] | None:
    """Carrega e interpreta o arquivo ``pyproject.toml`` usando ``tomllib``.

    Parâmetros:
        pyproject_path: Caminho para o arquivo ``pyproject.toml``.

    Retorno:
        Dicionário com o conteúdo TOML interpretado ou ``None`` em caso de
        indisponibilidade do ``tomllib`` ou erro de leitura/sintaxe.
    """
    if tomllib is None:
        return None
    try:
        return tomllib.loads(pyproject_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _validate_ruff_pyproject_config(project_root: Path) -> list[str]:
    """Verifica se as regras obrigatórias do ``ruff`` estão explicitadas no ``pyproject.toml``.

    Confere a declaração explícita de:
      - regra de segurança ``S`` (``flake8-bandit``) em ``[tool.ruff.lint]``;
      - regra de complexidade ciclomática ``C90`` em ``[tool.ruff.lint]``;
      - limite ``max-complexity`` em ``[tool.ruff.lint.mccabe]``;
      - exceção de ``S101`` para testes em ``[tool.ruff.lint.per-file-ignores]``.

    Parâmetros:
        project_root: Diretório raiz do projeto alvo.

    Retorno:
        Lista de mensagens descrevendo configurações ausentes (vazia se tudo estiver presente).
    """
    pyproject_path = project_root / "pyproject.toml"
    if not pyproject_path.is_file():
        return ["Arquivo pyproject.toml não encontrado na raiz do projeto."]

    data = _load_pyproject(pyproject_path)
    missing: list[str] = []

    if data is not None:
        ruff_cfg: dict[str, Any] = data.get("tool", {}).get("ruff", {})
        lint_cfg: dict[str, Any] = ruff_cfg.get("lint", {})
        select_rules: set[str] = set(lint_cfg.get("select", [])) | set(
            lint_cfg.get("extend-select", [])
        )
        mccabe_cfg: dict[str, Any] = lint_cfg.get("mccabe", {})
        per_file_ignores: dict[str, Any] = {}
        per_file_ignores.update(lint_cfg.get("per-file-ignores", {}))
        per_file_ignores.update(lint_cfg.get("extend-per-file-ignores", {}))

        has_security = "S" in select_rules or "ALL" in select_rules
        has_complexity = "C90" in select_rules or "C901" in select_rules or "ALL" in select_rules
        has_max_complexity = "max-complexity" in mccabe_cfg
        has_tests_s101_ignore = any(
            "test" in pattern.lower()
            and isinstance(codes, list)
            and any(code in ("S101", "S", "ALL") for code in codes)
            for pattern, codes in per_file_ignores.items()
        )
    else:
        text = pyproject_path.read_text(encoding="utf-8", errors="replace")
        has_security = bool(re.search(r'(?m)["\'](?:S|ALL)["\']', text)) and "[tool.ruff.lint]" in text
        has_complexity = (
            bool(re.search(r'(?m)["\'](?:C90|C901|ALL)["\']', text)) and "[tool.ruff.lint]" in text
        )
        has_max_complexity = bool(re.search(r"(?m)^\s*max-complexity\s*=", text))
        has_tests_s101_ignore = bool(
            re.search(r'(?m)test[^\n=]*=\s*\[[^\]]*["\'](?:S101|S|ALL)["\']', text)
        )

    if not has_security:
        missing.append(
            "Regra de segurança 'S' (flake8-bandit) não está explicitada em [tool.ruff.lint] select/extend-select."
        )
    if not has_complexity:
        missing.append(
            "Regra de complexidade ciclomática 'C90' não está explicitada em [tool.ruff.lint] select/extend-select."
        )
    if not has_max_complexity:
        missing.append(
            "Limite 'max-complexity' não está explicitado em [tool.ruff.lint.mccabe]."
        )
    if not has_tests_s101_ignore:
        missing.append(
            "Exceção de 'S101' para testes não está explicitada em [tool.ruff.lint.per-file-ignores]."
        )

    return missing


def check_ruff(
    project_root: Path,
    paths: Sequence[str],
    use_uv: bool,
) -> CheckResult:
    """Valida a configuração do ``ruff`` no ``pyproject.toml`` e executa ``ruff check``.

    Parâmetros:
        project_root: Diretório raiz do projeto alvo.
        paths: Caminhos específicos a analisar; quando vazio, analisa todo o projeto (``.``).
        use_uv: Indica se a execução deve usar ``uv run``.

    Retorno:
        Resultado estruturado da etapa de qualidade e SAST local.
    """
    missing_config = _validate_ruff_pyproject_config(project_root)
    if missing_config:
        return CheckResult(
            name="Qualidade e SAST local (ruff)",
            status=STATUS_FAIL,
            summary=(
                "Configuração obrigatória do ruff ausente no pyproject.toml. "
                "Explicite as regras no pyproject.toml antes de rodar a validação."
            ),
            details=missing_config,
        )

    targets = list(paths) if paths else ["."]
    args = ["check", *targets]

    cmd = _build_tool_cmd("ruff", args, use_uv=use_uv)
    proc = _run_cmd(cmd, cwd=project_root)
    cmd_str = " ".join(cmd)

    if proc.returncode == 0:
        return CheckResult(
            name="Qualidade e SAST local (ruff)",
            status=STATUS_PASS,
            summary="Sem apontamentos de lint, segurança (S) ou complexidade (C90) conforme pyproject.toml.",
            command=cmd_str,
        )

    output = (proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else "")
    return CheckResult(
        name="Qualidade e SAST local (ruff)",
        status=STATUS_FAIL,
        summary="Foram encontrados apontamentos no ruff (lint, S ou C90).",
        details=_trim_lines(output),
        command=cmd_str,
    )


def _parse_coverage_xml(coverage_file: Path) -> tuple[float | None, float | None]:
    """Extrai percentuais de cobertura de linhas e ramos de um arquivo ``coverage.xml``.

    Parâmetros:
        coverage_file: Caminho para o relatório XML gerado pelo ``pytest-cov``.

    Retorno:
        Tupla ``(percentual_linhas, percentual_ramos)`` ou ``(None, None)`` se inválido.
    """
    if not coverage_file.is_file():
        return None, None
    try:
        tree = ET.parse(coverage_file)
        root = tree.getroot()
        line_rate = root.attrib.get("line-rate")
        branch_rate = root.attrib.get("branch-rate")
        line_pct = round(float(line_rate) * 100.0, 2) if line_rate is not None else None
        branch_pct = round(float(branch_rate) * 100.0, 2) if branch_rate is not None else None
        return line_pct, branch_pct
    except (ET.ParseError, ValueError):
        return None, None


def check_pytest_coverage(
    project_root: Path,
    src_dir: str,
    coverage_xml: str,
    min_coverage: float,
    test_paths: Sequence[str],
    use_uv: bool,
) -> CheckResult:
    """Executa a suíte de testes com ``pytest``, gera ``coverage.xml`` e valida a meta mínima.

    Parâmetros:
        project_root: Diretório raiz do projeto alvo.
        src_dir: Diretório de código-fonte medido na cobertura.
        coverage_xml: Caminho relativo de saída do relatório XML.
        min_coverage: Percentual mínimo aceitável de cobertura de linhas.
        test_paths: Caminhos específicos de testes; quando vazio, executa toda a suíte.
        use_uv: Indica se a execução deve usar ``uv run``.

    Retorno:
        Resultado estruturado da etapa de testes e cobertura.
    """
    args = [
        f"--cov={src_dir}",
        "--cov-report=term-missing",
        f"--cov-report=xml:{coverage_xml}",
    ]
    if test_paths:
        args.extend(test_paths)

    cmd = _build_tool_cmd("pytest", args, use_uv=use_uv)
    proc = _run_cmd(cmd, cwd=project_root)
    cmd_str = " ".join(cmd)

    output = (proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else "")
    details = _trim_lines(output)

    if proc.returncode != 0:
        return CheckResult(
            name="Testes e cobertura (pytest)",
            status=STATUS_FAIL,
            summary=f"Falha na execução do pytest (código {proc.returncode}).",
            details=details,
            command=cmd_str,
        )

    cov_path = project_root / coverage_xml
    line_pct, branch_pct = _parse_coverage_xml(cov_path)
    if line_pct is None:
        return CheckResult(
            name="Testes e cobertura (pytest)",
            status=STATUS_FAIL,
            summary=f"Testes passaram, mas não foi possível ler a cobertura em '{coverage_xml}'.",
            details=details,
            command=cmd_str,
        )

    branch_info = f" | ramos: {branch_pct:.2f}%" if branch_pct is not None else ""
    if line_pct < min_coverage:
        return CheckResult(
            name="Testes e cobertura (pytest)",
            status=STATUS_FAIL,
            summary=(
                f"Cobertura de linhas em {line_pct:.2f}%{branch_info}, "
                f"abaixo da meta mínima de {min_coverage:.2f}%."
            ),
            details=details,
            command=cmd_str,
        )

    return CheckResult(
        name="Testes e cobertura (pytest)",
        status=STATUS_PASS,
        summary=(
            f"Testes passaram com cobertura de linhas em {line_pct:.2f}%{branch_info} "
            f"(meta >= {min_coverage:.2f}%)."
        ),
        command=cmd_str,
    )


def _parse_requirements_pins(req_path: Path) -> dict[str, str]:
    """Extrai dependências fixadas com ``==`` de um arquivo ``requirements.txt``.

    Parâmetros:
        req_path: Caminho para o arquivo ``requirements.txt``.

    Retorno:
        Mapeamento ``{pacote_normalizado: versao}``.
    """
    pins: dict[str, str] = {}
    for raw_line in req_path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if not line or line.startswith(("-", "--")):
            continue
        match = re.match(r"^([A-Za-z0-9_.-]+)(?:\[[^\]]+\])?\s*==\s*([^\s;]+)", line)
        if match:
            pins[_normalize_pkg_name(match.group(1))] = match.group(2).strip()
    return pins


def _parse_uv_lock_versions(lock_path: Path) -> dict[str, set[str]]:
    """Extrai nomes e versões de pacotes declarados em um arquivo ``uv.lock``.

    Parâmetros:
        lock_path: Caminho para o arquivo ``uv.lock``.

    Retorno:
        Mapeamento ``{pacote_normalizado: conjunto_de_versoes}``.
    """
    versions: dict[str, set[str]] = {}
    content = lock_path.read_text(encoding="utf-8", errors="replace")
    blocks = re.split(r"(?m)^\[\[package\]\]\s*$", content)[1:]
    for block in blocks:
        name_m = re.search(r'(?m)^name\s*=\s*"([^"]+)"', block)
        ver_m = re.search(r'(?m)^version\s*=\s*"([^"]+)"', block)
        if name_m and ver_m:
            norm = _normalize_pkg_name(name_m.group(1))
            versions.setdefault(norm, set()).add(ver_m.group(1).strip())
    return versions


def _check_lock_requirements_sync(project_root: Path) -> list[str]:
    """Compara versões fixadas em ``requirements.txt`` com as registradas em ``uv.lock``.

    Parâmetros:
        project_root: Diretório raiz do projeto alvo.

    Retorno:
        Lista de divergências encontradas (vazia se sincronizado ou se apenas um arquivo existir).
    """
    req_path = project_root / "requirements.txt"
    lock_path = project_root / "uv.lock"
    if not (req_path.is_file() and lock_path.is_file()):
        return []

    req_pins = _parse_requirements_pins(req_path)
    lock_versions = _parse_uv_lock_versions(lock_path)
    mismatches: list[str] = []

    for pkg, req_ver in sorted(req_pins.items()):
        lock_vers = lock_versions.get(pkg)
        if not lock_vers:
            mismatches.append(f"'{pkg}=={req_ver}' está em requirements.txt, mas não consta no uv.lock.")
        elif req_ver not in lock_vers:
            lock_str = ", ".join(sorted(lock_vers))
            mismatches.append(
                f"Divergência em '{pkg}': requirements.txt={req_ver} vs. uv.lock={lock_str}."
            )
    return mismatches


def check_pip_audit(project_root: Path, use_uv: bool) -> CheckResult:
    """Executa auditoria de vulnerabilidades (SCA) com ``pip-audit`` e checa sincronia de versões.

    Parâmetros:
        project_root: Diretório raiz do projeto alvo.
        use_uv: Indica se a execução deve usar ``uv run``.

    Retorno:
        Resultado estruturado da etapa de auditoria de dependências.
    """
    req_path = project_root / "requirements.txt"
    args = ["-r", "requirements.txt"] if req_path.is_file() else []
    cmd = _build_tool_cmd("pip-audit", args, use_uv=use_uv)
    proc = _run_cmd(cmd, cwd=project_root)
    cmd_str = " ".join(cmd)

    sync_issues = _check_lock_requirements_sync(project_root)
    output = (proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else "")
    details = _trim_lines(output)

    if proc.returncode != 0:
        if sync_issues:
            details.append("--- Divergências uv.lock vs. requirements.txt ---")
            details.extend(sync_issues)
        return CheckResult(
            name="Auditoria de dependências / SCA (pip-audit)",
            status=STATUS_FAIL,
            summary="Vulnerabilidades detectadas ou falha ao executar pip-audit.",
            details=details,
            command=cmd_str,
        )

    if sync_issues:
        return CheckResult(
            name="Auditoria de dependências / SCA (pip-audit)",
            status=STATUS_FAIL,
            summary=(
                "pip-audit não encontrou CVEs, mas há divergência de sincronia entre "
                "requirements.txt e uv.lock."
            ),
            details=sync_issues,
            command=cmd_str,
        )

    scope = (
        "requirements.txt (sincronizado com uv.lock)"
        if (req_path.is_file() and (project_root / "uv.lock").is_file())
        else ("requirements.txt" if req_path.is_file() else "ambiente local")
    )

    return CheckResult(
        name="Auditoria de dependências / SCA (pip-audit)",
        status=STATUS_PASS,
        summary=f"Nenhuma CVE conhecida encontrada em {scope}.",
        command=cmd_str,
    )


def check_packaging_hygiene(project_root: Path) -> CheckResult:
    """Inspeciona scripts e configurações de empacotamento para evitar artefatos indevidos.

    Verifica indícios de inclusão de ``tests/``, ``.env`` ou artefatos de cobertura
    (``coverage.xml``, ``.coverage``, ``htmlcov/``) em scripts de empacotamento,
    ``MANIFEST.in``, ``pyproject.toml`` e ``.gitignore``.

    Parâmetros:
        project_root: Diretório raiz do projeto alvo.

    Retorno:
        Resultado estruturado da etapa de higiene de empacotamento e artefatos.
    """
    failures: list[str] = []
    warnings: list[str] = []
    inspected: list[str] = []

    for rel_name in PACKAGING_FILES:
        file_path = project_root / rel_name
        if not file_path.is_file():
            continue
        inspected.append(rel_name)
        content = file_path.read_text(encoding="utf-8", errors="replace")
        lines = content.splitlines()

        if rel_name == "MANIFEST.in":
            for idx, line in enumerate(lines, start=1):
                stripped = line.strip()
                if stripped.startswith(("include ", "recursive-include ", "graft ")):
                    for pat in SENSITIVE_PATTERNS:
                        if pat.rstrip("/\\") in stripped:
                            failures.append(
                                f"{rel_name}:{idx} inclui artefato proibido ('{pat}'): {stripped}"
                            )
            continue

        has_archive_cmd = bool(ARCHIVE_COMMAND_RE.search(content))
        if has_archive_cmd:
            lowered = content.lower()
            missing_exclusions = [
                item
                for item in ("tests", ".env", "coverage.xml", ".coverage")
                if item not in lowered
            ]
            if missing_exclusions:
                warnings.append(
                    f"{rel_name} executa empacotamento/compactação sem menção explícita "
                    f"de exclusão para: {', '.join(missing_exclusions)}."
                )

        for idx, line in enumerate(lines, start=1):
            stripped = line.strip()
            if not stripped or stripped.startswith(("#", "//", "REM ", "::")):
                continue
            lowered_line = stripped.lower()
            if any(k in lowered_line for k in ("exclude", "ignore", "-x ", "--exclude", "prune")):
                continue
            if any(k in lowered_line for k in ("copy", "cp ", "add ", "include", "compress-archive", "zip ")):
                for pat in SENSITIVE_PATTERNS:
                    if pat in lowered_line:
                        failures.append(
                            f"{rel_name}:{idx} aparenta copiar/empacotar '{pat}': {stripped}"
                        )

    pyproject_path = project_root / "pyproject.toml"
    if pyproject_path.is_file():
        inspected.append("pyproject.toml")
        pyproject_text = pyproject_path.read_text(encoding="utf-8", errors="replace")
        if re.search(
            r'(?m)^\s*include\s*=\s*\[.*("tests"|\'.env\'|"\.env"|coverage\.xml)', pyproject_text
        ):
            failures.append(
                "pyproject.toml parece incluir explicitamente tests/, .env ou coverage.xml no pacote."
            )

    gitignore_path = project_root / ".gitignore"
    if gitignore_path.is_file():
        gitignore_text = gitignore_path.read_text(encoding="utf-8", errors="replace")
        missing_ignores = [
            item
            for item in (".env", "coverage.xml", ".coverage", "htmlcov")
            if item not in gitignore_text
        ]
        if missing_ignores:
            warnings.append(f".gitignore não lista explicitamente: {', '.join(missing_ignores)}.")

    if failures:
        return CheckResult(
            name="Higiene de empacotamento e artefatos",
            status=STATUS_FAIL,
            summary="Detectado risco de inclusão de tests/, .env ou artefatos de cobertura no pacote.",
            details=[*failures, *warnings],
        )

    if warnings:
        return CheckResult(
            name="Higiene de empacotamento e artefatos",
            status=STATUS_WARN,
            summary="Nenhum empacotamento explícito proibido detectado, mas há pontos de atenção.",
            details=warnings,
        )

    if not inspected:
        return CheckResult(
            name="Higiene de empacotamento e artefatos",
            status=STATUS_PASS,
            summary="Nenhum script de empacotamento encontrado com inclusão indevida.",
        )

    return CheckResult(
        name="Higiene de empacotamento e artefatos",
        status=STATUS_PASS,
        summary=f"Arquivos verificados ({', '.join(inspected)}) sem indícios de inclusão indevida.",
    )


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Interpreta os argumentos de linha de comando do script.

    Parâmetros:
        argv: Sequência opcional de argumentos; se omitida, utiliza ``sys.argv[1:]``.

    Retorno:
        Objeto ``argparse.Namespace`` contendo as opções configuradas.
    """
    parser = argparse.ArgumentParser(
        description="Validação local de qualidade e segurança para projetos Python RPA."
    )
    parser.add_argument(
        "--project-root",
        default=".",
        help="Diretório raiz do projeto Python RPA alvo (padrão: diretório atual).",
    )
    parser.add_argument(
        "--src",
        default="src",
        help="Diretório de código-fonte para cálculo de cobertura no pytest (padrão: src).",
    )
    parser.add_argument(
        "--coverage-xml",
        default="coverage.xml",
        help="Caminho relativo para geração do relatório XML de cobertura (padrão: coverage.xml).",
    )
    parser.add_argument(
        "--min-coverage",
        type=float,
        default=80.0,
        help="Percentual mínimo de cobertura de linhas exigido (padrão: 80.0).",
    )
    parser.add_argument(
        "--paths",
        nargs="*",
        default=[],
        help="Caminhos específicos para focar a análise do ruff (ex.: módulos alterados).",
    )
    parser.add_argument(
        "--test-paths",
        nargs="*",
        default=[],
        help="Caminhos específicos de testes para o pytest (se omitido, executa toda a suíte).",
    )
    parser.add_argument(
        "--skip-ruff",
        action="store_true",
        help="Pula a checagem de lint/SAST/complexidade com ruff.",
    )
    parser.add_argument(
        "--skip-pytest",
        action="store_true",
        help="Pula a execução de testes e cobertura com pytest.",
    )
    parser.add_argument(
        "--skip-audit",
        action="store_true",
        help="Pula a auditoria de dependências com pip-audit.",
    )
    parser.add_argument(
        "--skip-packaging",
        action="store_true",
        help="Pula a checagem de higiene de empacotamento/artefatos.",
    )
    parser.add_argument(
        "--no-uv",
        action="store_true",
        help="Executa ferramentas via interpretador Python atual em vez de 'uv run'.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Imprime o relatório consolidado em formato JSON.",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    """Ponto de entrada principal da validação local de qualidade e segurança.

    Parâmetros:
        argv: Sequência opcional de argumentos de linha de comando.

    Retorno:
        Código de saída do processo: ``0`` quando todas as etapas passam, ``1`` quando
        alguma etapa falha ou ``2`` quando o diretório do projeto é inválido.
    """
    args = parse_args(argv)
    project_root = Path(args.project_root).resolve()

    if not project_root.is_dir():
        print(f"Erro: diretório do projeto não encontrado: {project_root}", file=sys.stderr)
        return 2

    use_uv = not args.no_uv
    results: list[CheckResult] = []

    if args.skip_ruff:
        results.append(CheckResult("Qualidade e SAST local (ruff)", STATUS_SKIP, "Etapa pulada por flag."))
    else:
        results.append(check_ruff(project_root, args.paths, use_uv=use_uv))

    if args.skip_pytest:
        results.append(CheckResult("Testes e cobertura (pytest)", STATUS_SKIP, "Etapa pulada por flag."))
    else:
        results.append(
            check_pytest_coverage(
                project_root=project_root,
                src_dir=args.src,
                coverage_xml=args.coverage_xml,
                min_coverage=args.min_coverage,
                test_paths=args.test_paths,
                use_uv=use_uv,
            )
        )

    if args.skip_audit:
        results.append(
            CheckResult("Auditoria de dependências / SCA (pip-audit)", STATUS_SKIP, "Etapa pulada por flag.")
        )
    else:
        results.append(check_pip_audit(project_root, use_uv=use_uv))

    if args.skip_packaging:
        results.append(
            CheckResult("Higiene de empacotamento e artefatos", STATUS_SKIP, "Etapa pulada por flag.")
        )
    else:
        results.append(check_packaging_hygiene(project_root))

    overall_failed = any(r.status == STATUS_FAIL for r in results)
    overall_status = STATUS_FAIL if overall_failed else STATUS_PASS

    if args.json:
        payload: dict[str, Any] = {
            "project_root": str(project_root),
            "overall_status": overall_status,
            "checks": [asdict(r) for r in results],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print("=" * 72)
        print(f"RESUMO DA VALIDAÇÃO LOCAL DE QUALIDADE E SEGURANÇA ({overall_status})")
        print(f"Projeto: {project_root}")
        print("=" * 72)
        for res in results:
            print(f"[{res.status:^6}] {res.name}")
            print(f"         {res.summary}")
            if res.command:
                print(f"         Comando: {res.command}")
            if res.details:
                for line in res.details:
                    print(f"           | {line}")
        print("=" * 72)

    return 1 if overall_failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
