"""Ferramentas de projeto: criar o repositório, compilar, verificar e gerar espécimes."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

from .vf_proof import LineSpec, VariableFontProof

ASSETS = Path(__file__).resolve().parents[3] / "assets" / "repositorio"


class ProjectScaffold:
    """Cria a estrutura de repositório do Google Fonts a partir dos modelos em assets/repositorio."""

    # modelo → destino no projeto
    FILES = {"README.md.tpl": "README.md", "OFL.txt.tpl": "OFL.txt", "AUTHORS.txt.tpl": "AUTHORS.txt",
             "CONTRIBUTORS.txt.tpl": "CONTRIBUTORS.txt", "gitignore.tpl": ".gitignore",
             "gitattributes.tpl": ".gitattributes", "requirements.txt.tpl": "requirements.txt",
             "requirements-qa.txt.tpl": "requirements-qa.txt", "config.yaml.tpl": "sources/config.yaml",
             "build.yaml.tpl": ".github/workflows/build.yaml"}

    def __init__(self, project, assets: Path = ASSETS):
        self.project, self.assets = project, Path(assets)

    def values(self) -> dict:
        cfg = self.project.config()
        return {"FAMILIA": cfg.familia, "ARQUIVO": cfg.arquivo, "AUTOR": cfg.autor, "EMAIL": cfg.email,
                "GITHUB": cfg.github, "REPOSITORIO": cfg.repositorio, "ANO": str(cfg.ano)}

    def render(self, text: str) -> str:
        vals = self.values()
        return re.sub(r"\{\{(\w+)\}\}", lambda m: vals.get(m.group(1), m.group(0)), text)

    def write_all(self, overwrite: bool = False) -> list[str]:
        written = []
        for tpl, dest in self.FILES.items():
            target = self.project.root / dest
            if target.exists() and not overwrite:
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            text = self.render((self.assets / tpl).read_text(encoding="utf-8"))
            target.write_text(text, encoding="utf-8", newline="\n")
            written.append(dest)
        return written

    def copy_scans(self, inputs: list[Path]) -> list[str]:
        scans = self.project.ensure_scans_dir()
        out = []
        for i, src in enumerate(map(Path, inputs), 1):
            dest = scans / f"folha-{i}{src.suffix.lower()}"
            shutil.copyfile(src, dest)
            out.append(dest.name)
        return out


class ToolEnv:
    """Ambiente para rodar ferramentas do venv (gftools, fontmake) como subprocesso."""

    @staticmethod
    def bin_dir() -> Path:
        return Path(sys.executable).parent

    @classmethod
    def env(cls) -> dict:
        return {**os.environ, "PYTHONUTF8": "1", "PATH": f"{cls.bin_dir()}{os.pathsep}{os.environ.get('PATH', '')}"}

    @classmethod
    def exe(cls, name: str) -> str:
        p = cls.bin_dir() / (f"{name}.exe" if sys.platform == "win32" else name)
        return str(p) if p.exists() else name


class GfBuilder:
    """Roda o build oficial do Google Fonts (gftools builder) na raiz do projeto."""

    def __init__(self, project):
        self.project = project

    def run(self) -> subprocess.CompletedProcess:
        cmd = [ToolEnv.exe("gftools"), "builder", "sources/config.yaml"]
        return subprocess.run(cmd, cwd=self.project.root, env=ToolEnv.env(), capture_output=True, text=True,
                              encoding="utf-8", errors="replace")


class QaRunner:
    """Verificação do Google Fonts (fontbakery, perfil googlefonts) em ambiente separado."""

    PATTERN = re.compile(r"^\* (🔥 \*\*FAIL\*\*|☠ \*\*FATAL\*\*|💥 \*\*ERROR\*\*)", re.M)

    def __init__(self, project, fontbakery: str):
        self.project, self.fontbakery = project, fontbakery

    def run(self) -> dict:
        cfg = self.project.config()
        font = self.project.fonts / "variable" / f"{cfg.arquivo}[wght].ttf"
        report = self.project.fonts / "report" / f"fontbakery-{cfg.arquivo}.md"
        report.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([self.fontbakery, "check-googlefonts", str(font), "--ghmarkdown", str(report), "-l", "WARN"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env={**os.environ, "PYTHONUTF8": "1"})
        text = report.read_text(encoding="utf-8") if report.exists() else ""
        warns = re.findall(r"<summary>⚠️ <b>WARN</b> (.*?) <a", text)
        return {"relatorio": str(report), "fails": len(self.PATTERN.findall(text)), "warns": warns}


class CoverageCheck:
    """O que falta para o GF Latin Core (100% é exigido pelo Google Fonts)."""

    @staticmethod
    def missing(glyphs: dict) -> list[str]:
        import glyphsets
        have = {u for g in glyphs.values() for u in g.unicodes}
        core = set(glyphsets.unicodes_per_glyphset("GF_Latin_Core"))
        return [f"U+{u:04X} {chr(u)}" for u in sorted(core - have)]


class SpecimenImages:
    """Cartaz de espécime (README/documentation) a partir da fonte variável final."""

    def __init__(self, project):
        self.project = project

    def render(self, sentence: str) -> Path:
        cfg = self.project.config()
        proof = VariableFontProof(self.project.fonts / "variable" / f"{cfg.arquivo}[wght].ttf")
        rows = [proof.line(LineSpec(cfg.familia, 500, 200), width=2000)]
        rows += [proof.line(LineSpec(f"{w}  {sentence}", w, 64), width=2000) for w in range(100, 1000, 100)]
        rows.append(proof.line(LineSpec("ABCDEFGHIJKLMNOPQRSTUVWXYZ", 400, 80), width=2000))
        rows.append(proof.line(LineSpec("abcdefghijklmnopqrstuvwxyz 0123456789", 400, 80), width=2000))
        out = self.project.docs / f"{cfg.arquivo}-specimen.png"
        out.parent.mkdir(parents=True, exist_ok=True)
        cv2.imencode(".png", np.vstack(rows))[1].tofile(str(out))
        return out
