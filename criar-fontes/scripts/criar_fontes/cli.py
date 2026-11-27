"""Linha de comando da skill criar-fontes: `python -m criar_fontes <comando> --projeto PASTA`.

Cada etapa é um objeto Command (padrão Command); a CLI só os registra.
Ordem típica: iniciar → vetorizar (Prova 1) → harmonizar (Prova 2) → [folha-cursiva,
cursivas.json, prova-cursiva] → derivar → prova-familia (Prova 3) → masters → compilar
→ prova-pesos → especimes → verificar.
"""
from __future__ import annotations

import argparse
import datetime
import json
import sys
from abc import ABC, abstractmethod
from pathlib import Path

from .project import FamilyName, Project, ProjectConfig


class Context:
    """Projeto aberto + métricas e laços ativos carregados da configuração."""

    def __init__(self, folder: str):
        self.project = Project(folder)

    def activate(self) -> Project:
        from .design.metrics import ActiveMetrics, Metrics
        from .outline.weight_profile import LoopRegistry
        cfg = self.project.config()
        ActiveMetrics.set(Metrics.from_dict(cfg.metricas.get("alvo", {})))
        LoopRegistry.load(self.project.adjustments())
        return self.project

    def report(self) -> dict:
        return json.loads((self.project.work / "vetorizacao.json").read_text(encoding="utf-8"))

    def family(self):
        from .outline.family import ProjectFamily
        return ProjectFamily.build(self.project)


class Command(ABC):
    name, help = "", ""

    def add_args(self, p: argparse.ArgumentParser) -> None:
        """Argumentos extras do comando (opcional)."""

    @abstractmethod
    def run(self, ctx: Context, args) -> dict: ...


class Init(Command):
    name, help = "iniciar", "Cria o projeto (repositório no padrão Google Fonts) a partir das folhas"

    def add_args(self, p):
        p.add_argument("--nome", required=True)
        p.add_argument("--autor", required=True)
        p.add_argument("--email", required=True)
        p.add_argument("--github", required=True)
        p.add_argument("--entrada", nargs="+", required=True, help="PDF ou imagens das páginas do template")

    def run(self, ctx, args):
        from .build.project_tools import ProjectScaffold
        name = FamilyName.validate(args.nome)
        cfg = ProjectConfig(name, args.autor, args.email, args.github, datetime.date.today().year)
        ctx.project.save_config(cfg)
        scaffold = ProjectScaffold(ctx.project)
        return {"projeto": str(ctx.project.root), "folhas": scaffold.copy_scans(args.entrada),
                "arquivos": scaffold.write_all()}


class Trace(Command):
    name, help = "vetorizar", "Vetoriza as folhas → esqueletos brutos + Prova 1"

    def run(self, ctx, args):
        from .build.proofs import TraceProof
        from .skeleton.sheet_tracer import SheetTracer
        p = ctx.project
        report = SheetTracer(p.scan_files(), p.raw).run()
        p.work.mkdir(parents=True, exist_ok=True)
        (p.work / "vetorizacao.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
        proof = TraceProof(p.scan_files(), p.raw, report["scale"]).render(p.proofs / "prova1-vetorizacao.png")
        return {"paginas": report["paginas"], "glifos": len(report["glyphs"]), "celulas_vazias": report["vazias"],
                "prova": str(proof)}


class Harmonize(Command):
    name, help = "harmonizar", "Mede a letra, harmoniza (leve) + Prova 2"

    def run(self, ctx, args):
        from .build.proofs import HarmonizeProof
        from .design.harmonize_run import HarmonizeRun
        res = HarmonizeRun(ctx.project).run()
        name = ctx.project.config().familia
        out = HarmonizeProof(ctx.project.raw, ctx.project.skeletons,
                             [name, "Harmonia da letra", "Cheiro de chuva 2026"]).render(
            ctx.project.proofs / "prova2-harmonizacao.png")
        return {**res, "prova": str(out)}


class CursiveSheet(Command):
    name, help = "folha-cursiva", "Folha com régua das minúsculas (para escrever sources/cursivas.json)"

    def run(self, ctx, args):
        from .build.proofs import CursiveSheet as Sheet
        from .design.metrics import active_metrics
        from .design.recipes import CursiveRecipes
        p = ctx.activate()
        r = CursiveRecipes(p.cursive_recipes())
        out = Sheet(p.skeletons, active_metrics(), (r.join_low, r.join_high)).render(p.proofs / "folha-cursiva.png")
        return {"folha": str(out), "juncao_baixa": r.join_low, "juncao_alta": r.join_high,
                "altura_x": active_metrics().x_height}


class Derive(Command):
    name, help = "derivar", "Acentos (da mão da pessoa), extras, compostos, cursivas e ajustes"

    def run(self, ctx, args):
        from .design.letter_builder import DeriveRun
        from .design.metrics import active_metrics
        p = ctx.activate()
        res = DeriveRun(p, p.config().metricas["medidas"], active_metrics()).run()
        return {"derivados": len(res["salvos"]), "acentos_da_pessoa": res.get("acentos_da_pessoa"),
                "pulados": res["pulados"]}


class CursiveProof(Command):
    name, help = "prova-cursiva", "Palavras de teste das conexões (Light, Regular, Bold)"

    def add_args(self, p):
        p.add_argument("--texto", nargs="+", default=["o a o a  oa ao", "bolo, coco, vovó, nova", "chuva no chão"])

    def run(self, ctx, args):
        from .build.letter_proof import LetterProof
        ctx.activate()
        out = LetterProof(ctx.family()).render(args.texto, ctx.project.proofs / "prova-cursiva.png")
        return {"prova": str(out)}


class FamilyProofCmd(Command):
    name, help = "prova-familia", "Prova 3: alfabeto, texto e acentos com os glifos finais"

    def run(self, ctx, args):
        from .build.proofs import FamilyProof
        from .build.project_tools import CoverageCheck
        ctx.activate()
        fam = ctx.family()
        out = FamilyProof(fam).render(ctx.project.proofs / "prova3-familia.png")
        return {"prova": str(out), "faltam_no_gf_latin_core": CoverageCheck.missing(fam.glyphs())}


class Masters(Command):
    name, help = "masters", "Gera os masters UFO (Thin, Regular, Black) + designspace"

    def run(self, ctx, args):
        from .outline.master_builder import MasterBuilder
        ctx.activate()
        return {"designspace": str(MasterBuilder(ctx.project.masters).build(ctx.family()))}


class Compile(Command):
    name, help = "compilar", "Build oficial (gftools builder): fonts/variable, ttf, otf, webfonts"

    def run(self, ctx, args):
        from .build.project_tools import GfBuilder
        res = GfBuilder(ctx.project).run()
        cfg = ctx.project.config()
        vf = ctx.project.fonts / "variable" / f"{cfg.arquivo}[wght].ttf"
        return {"ok": res.returncode == 0 and vf.exists(), "fonte_variavel": str(vf),
                "saida": (res.stdout or "")[-800:] + (res.stderr or "")[-800:]}


class WeightsProof(Command):
    name, help = "prova-pesos", "Prova dos 9 pesos a partir da fonte compilada (HarfBuzz)"

    def run(self, ctx, args):
        from .build.vf_proof import WeightsCascade
        cfg = ctx.project.config()
        vf = ctx.project.fonts / "variable" / f"{cfg.arquivo}[wght].ttf"
        out = WeightsCascade([(cfg.familia, vf, 900)], "Eu vi a chuva no chão: vovó, nova, Época 2026").render(
            ctx.project.proofs / "prova3-pesos.png")
        return {"prova": str(out)}


class Specimens(Command):
    name, help = "especimes", "Imagem de espécime em documentation/ (para o README)"

    def run(self, ctx, args):
        from .build.project_tools import SpecimenImages
        return {"imagem": str(SpecimenImages(ctx.project).render("O cheiro da terra molhada depois da chuva."))}


class Verify(Command):
    name, help = "verificar", "Verificação do Google Fonts (fontbakery) — use o venv de QA"

    def add_args(self, p):
        p.add_argument("--fontbakery", default="fontbakery", help="caminho do executável do fontbakery")

    def run(self, ctx, args):
        from .build.project_tools import QaRunner
        return QaRunner(ctx.project, args.fontbakery).run()


class Cli:
    COMMANDS = [Init, Trace, Harmonize, CursiveSheet, Derive, CursiveProof, FamilyProofCmd, Masters, Compile,
                WeightsProof, Specimens, Verify]

    def main(self, argv=None) -> None:
        parser = argparse.ArgumentParser(prog="criar_fontes", description="Cria uma fonte a partir da caligrafia")
        sub = parser.add_subparsers(dest="cmd", required=True)
        commands = {}
        for cls in self.COMMANDS:
            cmd = cls()
            sp = sub.add_parser(cmd.name, help=cmd.help)
            sp.add_argument("--projeto", default=".", help="pasta do projeto da fonte")
            cmd.add_args(sp)
            commands[cmd.name] = cmd
        args = parser.parse_args(argv)
        result = commands[args.cmd].run(Context(args.projeto), args)
        sys.stdout.reconfigure(encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=1, default=str))
