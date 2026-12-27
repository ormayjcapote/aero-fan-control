#!/usr/bin/env python3
"""Developer dashboard: inspect live Aero downloads, git clones, views, and referrers."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

REPO = "ormayjcapote/aero-fan-control"
PLUGIN_GH = Path("/home/ormayjcapote/.gemini/config/plugins/github/skills/github/scripts/gh")


def _find_gh() -> str:
    if PLUGIN_GH.exists() and os.access(PLUGIN_GH, os.X_OK):
        return str(PLUGIN_GH)
    found = shutil.which("gh")
    if found:
        return found
    raise RuntimeError("GitHub CLI (gh) no encontrado. Instala github-cli o usa el plugin GitHub.")


def _gh_json(endpoint: str) -> Any:
    gh = _find_gh()
    proc = subprocess.run([gh, "api", endpoint], capture_output=True, text=True, check=True)
    return json.loads(proc.stdout)


def main() -> int:
    try:
        repo_info: Dict[str, Any] = _gh_json(f"repos/{REPO}")
        releases: List[Dict[str, Any]] = _gh_json(f"repos/{REPO}/releases")
        clones: Dict[str, Any] = _gh_json(f"repos/{REPO}/traffic/clones")
        views: Dict[str, Any] = _gh_json(f"repos/{REPO}/traffic/views")
        referrers: List[Dict[str, Any]] = _gh_json(f"repos/{REPO}/traffic/popular/referrers")
    except Exception as exc:
        print(f"Error consultando métricas de GitHub: {exc}", file=sys.stderr)
        return 1

    total_downloads = 0
    release_rows = []
    for rel in releases:
        tag = rel.get("tag_name", "?")
        rel_dl = sum(int(a.get("download_count", 0)) for a in rel.get("assets", []))
        total_downloads += rel_dl
        release_rows.append((tag, rel_dl, len(rel.get("assets", []))))

    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print(f"  Aero — Estadísticas de Uso y Descargas ({REPO})")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print(f"  ★ Estrellas (Stars):       {repo_info.get('stargazers_count', 0)}")
    print(f"  ⑂ Forks:                   {repo_info.get('forks_count', 0)}")
    print(f"  👁 Observadores:            {repo_info.get('subscribers_count', 0)}")
    print("──────────────────────────────────────────────────")
    print(f"  ⬇ Descargas de Releases:   {total_downloads}")
    for tag, dl, n_assets in release_rows:
        print(f"      · {tag:<10} {dl:>4} descargas ({n_assets} archivos)")
    print("──────────────────────────────────────────────────")
    print(
        f"  📦 Clones (últimos 14d):   {clones.get('count', 0)} totales "
        f"({clones.get('uniques', 0)} usuarios únicos)"
    )
    print(
        f"  🌐 Visitas (últimos 14d):  {views.get('count', 0)} vistas "
        f"({views.get('uniques', 0)} visitantes únicos)"
    )
    if referrers:
        print("──────────────────────────────────────────────────")
        print("  🔗 Principales fuentes de tráfico:")
        for ref in referrers[:8]:
            print(
                f"      · {ref.get('referrer', '?'):<22} "
                f"{ref.get('count', 0):>4} vistas ({ref.get('uniques', 0)} únicos)"
            )
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    return 0


if __name__ == "__main__":
    sys.exit(main())
