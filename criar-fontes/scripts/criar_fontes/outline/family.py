"""A família do projeto: pilha de camadas de esqueleto (a primeira vence).

    cursive/ (se houver receitas) → common/ (acentos, extras, ajustes) → base (escrita harmonizada)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from ..model import GlyphSkeleton
from ..skeleton.store import SkeletonStore
from .font_info import FontInfo
from .weight_profile import INSTANCES, WeightProfile


@dataclass(frozen=True)
class FamilySpec:
    name: str
    file_stem: str
    layers: tuple
    font_info: FontInfo
    high_exit: frozenset = field(default_factory=frozenset)
    cursive: bool = False

    def glyphs(self) -> dict[str, GlyphSkeleton]:
        merged: dict[str, GlyphSkeleton] = {}
        for folder in reversed(self.layers):  # base primeiro; camadas de cima sobrescrevem
            if Path(folder).exists():
                for g in SkeletonStore(folder).all():
                    merged[g.name] = g
        return merged

    @staticmethod
    def instances() -> list[WeightProfile]:
        return list(INSTANCES)  # sempre os 9 pesos (Thin 100 → Black 900)

    def masters(self) -> list[WeightProfile]:
        inst = self.instances()
        return [inst[0], next(p for p in inst if p.wght == 400), inst[-1]]

    @property
    def max_wght(self) -> int:
        return self.instances()[-1].wght

    def high_exit_names(self, glyphs: dict[str, GlyphSkeleton]) -> set[str]:
        """Glifos que terminam pela junção alta (e seus acentuados): a próxima letra usa '.hi'."""
        out = set()
        for name, g in glyphs.items():
            first = g.components[0].base if g.components else name
            if first.split(".")[0] in self.high_exit and not name.endswith(".tf"):
                out.add(name)
        return out


class ProjectFamily:
    """Monta a FamilySpec a partir do projeto (configuração + receitas cursivas)."""

    @staticmethod
    def build(project) -> FamilySpec:
        from ..design.recipes import CursiveRecipes
        cfg = project.config()
        recipes = CursiveRecipes(project.cursive_recipes())
        layers = ((project.cursive,) if recipes else ()) + (project.common, project.skeletons)
        info = FontInfo(cfg.familia, cfg.autor, f"https://github.com/{cfg.github}", cfg.repositorio, cfg.ano)
        return FamilySpec(cfg.familia, cfg.arquivo, layers, info, frozenset(recipes.high_exit), bool(recipes))
