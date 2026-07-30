import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]


def _run_with_hook(tmp_path, init_source=None, ddtrace_source=None):
    if ddtrace_source is None:
        ddtrace_source = (
            "import builtins\n"
            "assert builtins.oai_ddtrace_init_complete\n"
            "builtins.ddtrace_imported = True\n"
        )
    (tmp_path / "ddtrace.py").write_text(ddtrace_source)
    if init_source is not None:
        (tmp_path / "oai_ddtrace_init.py").write_text(init_source)

    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    return subprocess.run(
        [
            sys.executable,
            "-S",
            "-c",
            (
                "import builtins, site, sys; "
                "sys.path.insert(0, {!r}); "
                "site.addsitedir({!r}); "
                "import ddtrace; "
                "assert builtins.ddtrace_imported"
            ).format(str(tmp_path), str(ROOT)),
        ],
        cwd=str(tmp_path),
        env=env,
        capture_output=True,
        text=True,
    )


def test_imports_oai_ddtrace_init_before_ddtrace(tmp_path):
    result = _run_with_hook(
        tmp_path,
        "import builtins\nbuiltins.oai_ddtrace_init_complete = True\n",
    )

    assert result.returncode == 0, result.stderr
    assert result.stderr == ""


def test_reports_oai_ddtrace_init_failure_to_stderr(tmp_path):
    result = _run_with_hook(
        tmp_path,
        ddtrace_source="import builtins\nbuiltins.ddtrace_imported = True\n",
    )

    assert result.returncode == 0
    assert "Failed to import oai_ddtrace_init before ddtrace:" in result.stderr
    assert "ModuleNotFoundError" in result.stderr


def test_reports_recursive_ddtrace_import_to_stderr(tmp_path):
    result = _run_with_hook(
        tmp_path,
        init_source="import ddtrace\n",
        ddtrace_source="import builtins\nbuiltins.ddtrace_imported = True\n",
    )

    assert result.returncode == 0
    assert "Failed to import oai_ddtrace_init before ddtrace:" in result.stderr
    assert "oai_ddtrace_init imported ddtrace recursively" in result.stderr


def test_reports_partially_initialized_oai_ddtrace_init_to_stderr(tmp_path):
    (tmp_path / "ddtrace.py").write_text("")
    (tmp_path / "oai_ddtrace_init.py").write_text("import ddtrace\n")

    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    result = subprocess.run(
        [
            sys.executable,
            "-S",
            "-c",
            (
                "import site, sys; "
                "sys.path.insert(0, {!r}); "
                "site.addsitedir({!r}); "
                "import oai_ddtrace_init"
            ).format(str(tmp_path), str(ROOT)),
        ],
        cwd=str(tmp_path),
        env=env,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    assert "Failed to import oai_ddtrace_init before ddtrace:" in result.stderr
    assert "oai_ddtrace_init is only partially initialized" in result.stderr
