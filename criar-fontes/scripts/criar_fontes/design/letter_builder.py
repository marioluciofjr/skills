"""Construtores que transformam receitas em esqueletos + a etapa 'derivar' do projeto."""
from __future__ import annotations

import numpy as np

from ..model import GlyphSkeleton
from ..skeleton.store import SkeletonStore
from .recipes import CursiveRecipes, RecipePoints
from .skeleton_pen import HandJitter, SkeletonPen

ANGLE_LOW = np.radians(35)
TAN_LOW = (float(np.cos(ANGLE_LOW)), float(np.sin(ANGLE_LOW)))
TAN_HIGH = (1.0, 0.0)


class RecipeReader:
    """Converte um item de receita (lista de pontos ou {'pontos', 'fechado'}) em Stroke."""

    @staticmethod
    def stroke(item):
        if isinstance(item, dict):
            pts = RecipePoints.parse_list(item["pontos"]) if "pontos" in item else item["points"]
            return SkeletonPen.spline(pts, closed=item.get("fechado", item.get("closed", False)))
        pts = [RecipePoints.parse(p) if isinstance(p, list) else p for p in item]
        return SkeletonPen.dot(pts[0]) if len(pts) == 1 else SkeletonPen.spline(pts)


class CursiveBuilder:
    """Minúsculas conectadas: entrada em (0, junção) e saída em (largura, junção).

    Variante '.hi': entra pela junção alta (depois de letras que saem pelo alto).
    As âncoras 'entry'/'exit' guardam a conexão; o Spacer usa 'exit' como largura.
    """

    def __init__(self, recipes: CursiveRecipes, jitter: HandJitter | None = None):
        self.recipes = recipes
        self.jitter = jitter or HandJitter()

    def build(self, letter: str, high_entry: bool = False) -> GlyphSkeleton:
        R = self.recipes
        rec = R.letters[letter]
        high_exit = rec.get("exit") == "high"
        j_in = R.join_high if high_entry else R.join_low
        j_out = R.join_high if high_exit else R.join_low
        pts = self._points(rec, j_in, j_out, high_entry)
        width = float(next(p[1] for p in rec["main"] if isinstance(p, tuple) and p and p[0] == "X"))
        entry, exit_ = (0.0, j_in), (width, j_out)
        main = SkeletonPen.spline(pts, start_tangent=TAN_HIGH if high_entry else TAN_LOW,
                                  end_tangent=TAN_HIGH if high_exit else TAN_LOW)
        name = f"{letter}.hi" if high_entry else letter
        strokes = [self.jitter.apply(main, name, protect=[entry, exit_])]
        strokes += [self.jitter.apply(SkeletonPen.spline(e), name + "x") for e in rec["extra"]]
        strokes += [SkeletonPen.dot(d) for d in rec["dots"]]
        return GlyphSkeleton(name, [] if high_entry else [ord(letter)], strokes, advance=width,
                             anchors={"entry": entry, "exit": exit_})

    @staticmethod
    def _points(rec, j_in, j_out, high_entry):
        lead = rec.get("lead", 0)
        main = rec["main"]
        if high_entry and rec.get("lead_hi") is not None:  # conector alto próprio da receita
            main = ["E", *rec["lead_hi"], *main[1 + lead:]]
            lead = 0
        out = []
        for i, p in enumerate(main):
            if p == "E":
                out.append((0.0, j_in))
            elif isinstance(p, tuple) and p and p[0] == "X":
                out.append((p[1], j_out))
            elif high_entry and 1 <= i <= lead and SkeletonPen.xy(p)[1] < j_in - 100:
                continue  # conector baixo não faz sentido quando a entrada vem do alto
            else:
                out.append(p)
        return out


class RedrawBuilder:
    """Glifos redesenhados a pedido da pessoa nas aprovações (sources/ajustes.json)."""

    def __init__(self, adjustments: dict, jitter: HandJitter | None = None):
        self.items = adjustments.get("redesenhar", {})
        self.jitter = jitter or HandJitter(amplitude=3.0)

    def all(self) -> list[GlyphSkeleton]:
        out = []
        for name, spec in self.items.items():
            strokes = [self.jitter.apply(RecipeReader.stroke(t), name) for t in spec["tracos"]]
            g = GlyphSkeleton(name, [int(spec["unicode"])] if "unicode" in spec else [], strokes)
            b = g.bounds()
            g.advance = b[2] - b[0] if b else 0.0
            out.append(g)
        return out


class LayerStack:
    """Consulta várias camadas de esqueletos; a primeira que tiver o glifo vence."""

    def __init__(self, stores: list[SkeletonStore]):
        self.stores = stores

    def has(self, name: str) -> bool:
        return any(s.exists(name) for s in self.stores)

    def get(self, name: str) -> GlyphSkeleton:
        for s in self.stores:
            if s.exists(name):
                return s.load(name)
        raise KeyError(name)


class DeriveRun:
    """Gera as camadas derivadas: common/ (acentos, extras, compostos, ajustes) e cursive/."""

    def __init__(self, project, measured: dict, metrics):
        self.project = project
        self.measured, self.metrics = measured, metrics
        self.raw = SkeletonStore(project.raw)
        self.base = SkeletonStore(project.skeletons)
        self.common = SkeletonStore(project.common)
        self.cursive = SkeletonStore(project.cursive)
        self.recipes = CursiveRecipes(project.cursive_recipes(), metrics)
        self.base_unicodes = {u for g in self.base.all() for u in g.unicodes}
        self.report: dict[str, list] = {"salvos": [], "pulados": []}

    def _save(self, store: SkeletonStore, g: GlyphSkeleton, only_if_missing: bool = False) -> None:
        if only_if_missing and any(u in self.base_unicodes for u in g.unicodes):
            return  # a pessoa escreveu este glifo: vale o dela
        if store.exists(g.name) and store.load(g.name).locked:
            return  # editado à mão: preserva
        store.save(g)
        self.report["salvos"].append(g.name)

    def _clean(self) -> None:
        """Apaga derivados antigos (não travados) para refletir as receitas atuais."""
        for store in (self.common, self.cursive):
            if store.folder.exists():
                for p in store.folder.glob("*.json"):
                    if not store.load_path(p).locked:
                        p.unlink()

    def run(self) -> dict:
        self._clean()
        self._marks()
        self._cursive_letters()
        self._extras()
        self._composites()
        for g in RedrawBuilder(self.project.adjustments()).all():
            self._save(self.common, g)
        return self.report

    def _marks(self) -> None:
        from .accents import MARKS, SPACING_MARKS, MarkBuilder, MarkHarvester, SpacingMarkBuilder
        m = self.measured
        x_top = m["sitting"] + m["x_height"]
        harvester = MarkHarvester(self.raw, x_top, m["x_height"], self.metrics.x_height / max(m["x_height"], 1))
        harvested = harvester.harvest()
        self.report["acentos_da_pessoa"] = sorted(harvested)
        builder = MarkBuilder(self.base, harvested=harvested)
        for spec in MARKS:
            self._save(self.common, builder.build(spec))
        for u in SPACING_MARKS:
            self._save(self.common, SpacingMarkBuilder.build(u))

    def _cursive_letters(self) -> None:
        if not self.recipes:
            return
        b = CursiveBuilder(self.recipes)
        for letter in self.recipes.letters:
            self._save(self.cursive, b.build(letter))
            self._save(self.cursive, b.build(letter, high_entry=True))

    def _extras(self) -> None:
        from .extras import ExtraBuilder
        common_stack = LayerStack([self.common, self.base])
        for group in ExtraBuilder(common_stack.get).common_groups():
            try:
                for g in group():
                    self._save(self.common, g, only_if_missing=True)
            except KeyError as e:  # célula deixada em branco no template
                self.report["pulados"].append(f"{group.__name__}: falta {e}")
        cursive = bool(self.recipes)
        layer = self.cursive if cursive else self.common
        stack = LayerStack([layer, self.common, self.base])
        try:
            for g in ExtraBuilder(stack.get).family(cursive, stack.has, LayerStack([self.base]).get):
                self._save(layer, g, only_if_missing=not cursive)
        except KeyError as e:
            self.report["pulados"].append(f"extras de minúsculas: falta {e}")

    def _composites(self) -> None:
        import glyphsets

        from .accents import AccentCatalog
        catalog = AccentCatalog()
        composites = catalog.composites(sorted(glyphsets.unicodes_per_glyphset("GF_Latin_Core")))
        composites.append(catalog.dotless_iogonek())
        for g in composites:
            self._save(self.common, g)
        if self.recipes:
            cursive_stack = LayerStack([self.cursive, self.common, self.base])
            for g in catalog.high_variants(composites, cursive_stack.has):
                self._save(self.cursive, g)
