#!/usr/bin/env python3
"""
Optional lightweight sandbox for code-bearing sources.

Provides a safe wrapper around analysis commands.
When Docker is available, can run in a container; otherwise falls back to a
restricted local subprocess with timeout and no network assumption.
"""

from typing import Dict, Any, Optional
import subprocess
import shutil
import os
from pathlib import Path


def is_docker_available() -> bool:
    return shutil.which("docker") is not None


def run_analysis(command: list, cwd: Optional[Path] = None, timeout: int = 30) -> Dict[str, Any]:
    """
    Run a short analysis command with a timeout.
    Prefer Docker when available and K2E_USE_DOCKER=1.
    """
    if os.environ.get("K2E_USE_DOCKER", "").lower() in ("1", "true") and is_docker_available():
        return _docker_run(command, cwd, timeout)
    return _local_run(command, cwd, timeout)


def _local_run(command: list, cwd: Optional[Path], timeout: int) -> Dict[str, Any]:
    try:
        proc = subprocess.run(
            command,
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return {
            "ok": proc.returncode == 0,
            "mode": "local",
            "returncode": proc.returncode,
            "stdout": proc.stdout[-2000:],
            "stderr": proc.stderr[-1000:],
        }
    except subprocess.TimeoutExpired:
        return {"ok": False, "mode": "local", "error": "timeout"}
    except Exception as e:
        return {"ok": False, "mode": "local", "error": str(e)}


def _docker_run(command: list, cwd: Optional[Path], timeout: int) -> Dict[str, Any]:
    image = os.environ.get("K2E_SANDBOX_IMAGE", "python:3.12-slim")
    docker_cmd = [
        "docker", "run", "--rm",
        "--network=none",
        "--memory=512m",
        "--cpus=1",
    ]
    if cwd:
        docker_cmd += ["-v", f"{cwd}:/work", "-w", "/work"]
    docker_cmd += [image] + command
    return _local_run(docker_cmd, None, timeout + 10)
