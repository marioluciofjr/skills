"""Projeto de fonte: endereços das pastas + configuração (sources/projeto.json).

Estrutura criada pelo comando `iniciar` (padrão de repositório do Google Fonts):

    <Familia>/
      sources/scans/           folhas preenchidas (entrada)
      sources/projeto.json     nome, autor, e-mail, GitHub, métricas medidas
      sources/cursivas.json    receitas das cursivas conectadas (escritas pelo agente)
      sources/ajustes.json     redesenhos e laços pedidos nas aprovações
      sources/skeletons/       esqueletos (raw/ = brutos; common/ e cursive/ = derivados)
      sources/masters/         UFOs + designspace (gerados)
      sources/config.yaml      receita do gftools builder
      fonts/                   fontes finais (variable, ttf, otf, webfonts)
      documentation/           imagens de espécime
      provas/                  provas visuais para aprovação
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path


class FamilyName:
    """Regras de nome do Google Fonts: ASCII, letras/números/espaços, começa com letra."""

    PATTERN = re.compile(r"^[A-Za-z][A-Za-z0-9 ]{0,24}$")

    @classmethod
    def validate(cls, name: str) -> str:
        name = " ".join(name.split())
        if not cls.PATTERN.match(name):
            raise ValueError("Nome inválido para o Google Fonts: use só letras sem acento, números e "
                             "espaços, começando com letra (ex.: 'Petricor', 'Chuva Fina').")
        if name.isupper() and len(name) > 1:
            raise ValueError("Evite nome todo em maiúsculas (regra do Google Fonts).")
        return name

    @staticmethod
    def file_stem(name: str) -> str:
        return name.replace(" ", "")

    @staticmethod
    def slug(name: str) -> str:
        return name.lower().replace(" ", "-")


@dataclass
class ProjectConfig:
    familia: str
    autor: str
    email: str
    github: str
    ano: int
    cursiva: bool = False          # minúsculas cursivas a conectar (decidido após a Prova 1)
    metricas: dict = field(default_factory=dict)

    @property
    def arquivo(self) -> str:
        return FamilyName.file_stem(self.familia)

    @property
    def repositorio(self) -> str:
        return f"https://github.com/{self.github}/{FamilyName.slug(self.familia)}"


class Project:
    def __init__(self, root: Path | str):
        self.root = Path(root).resolve()
        src = self.root / "sources"
        self.sources = src
        self.scans = src / "scans"
        self.config_file = src / "projeto.json"
        self.cursive_file = src / "cursivas.json"
        self.adjust_file = src / "ajustes.json"
        self.skeletons = src / "skeletons"
        self.raw = self.skeletons / "raw"
        self.common = self.skeletons / "common"
        self.cursive = self.skeletons / "cursive"
        self.masters = src / "masters"
        self.fonts = self.root / "fonts"
        self.docs = self.root / "documentation"
        self.proofs = self.root / "provas"
        self.work = self.root / "build"

    # --- configuração -------------------------------------------------
    def config(self) -> ProjectConfig:
        if not self.config_file.exists():
            raise FileNotFoundError(f"Projeto não iniciado em {self.root} (rode o comando 'iniciar').")
        return ProjectConfig(**json.loads(self.config_file.read_text(encoding="utf-8-sig")))

    def save_config(self, cfg: ProjectConfig) -> None:
        self.sources.mkdir(parents=True, exist_ok=True)
        self.config_file.write_text(json.dumps(asdict(cfg), ensure_ascii=False, indent=2) + "\n",
                                    encoding="utf-8", newline="\n")

    @staticmethod
    def json_or_empty(path: Path) -> dict:
        return json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else {}

    def cursive_recipes(self) -> dict:
        return self.json_or_empty(self.cursive_file)

    def adjustments(self) -> dict:
        return self.json_or_empty(self.adjust_file)

    def ensure_scans_dir(self) -> Path:
        self.scans.mkdir(parents=True, exist_ok=True)
        return self.scans

    def scan_files(self) -> list[Path]:
        files = sorted(p for p in self.scans.iterdir() if p.is_file()) if self.scans.exists() else []
        if not files:
            raise FileNotFoundError(f"Nenhuma folha em {self.scans}")
        return files
