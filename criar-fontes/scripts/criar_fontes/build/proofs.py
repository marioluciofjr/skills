"""Provas visuais para os 3 pontos de aprovação (e a folha de trabalho das cursivas)."""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from ..outline.composer import MasterGlyphSet
from ..outline.family import FamilySpec
from ..outline.glyph_factory import OutlineGlyphFactory
from ..outline.weight_profile import profile
from ..scan.layout import SheetLayout
from ..skeleton.sheet_tracer import PageSet
from ..skeleton.store import SkeletonStore
from .specimen import SpecimenRenderer


class ImageFile:
    @staticmethod
    def save(img: np.ndarray, path: Path) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        cv2.imencode(".png", img)[1].tofile(str(path))
        return path


class TraceProof:
    """Prova 1: cada célula original ao lado do esqueleto vetorial (vermelho)."""

    TILE = (150, 150)

    def __init__(self, files: list[Path], raw_dir: Path, scale: float):
        self.files, self.store, self.scale = files, SkeletonStore(raw_dir), scale

    def render(self, out: Path) -> Path:
        rows = []
        for number, (img, cells) in sorted(PageSet(self.files).pages.items()):
            layout = SheetLayout.for_page(number)
            for r in range(11):
                tiles = [self._pair(img, cells[(s.row, s.col)], s) for s in layout.cells if s.row == r]
                tiles += [np.full_like(tiles[0], 255)] * (10 - len(tiles))
                rows.append(np.hstack(tiles))
        return ImageFile.save(np.vstack(rows), out)

    def _pair(self, img, cell, spec):
        crop = cell.crop(img).copy()
        vec = np.full_like(crop, 255)
        if self.store.exists(spec.glyph_name):
            for stroke in self.store.load(spec.glyph_name).strokes:
                pts = stroke.sample(24)
                px = np.column_stack([pts[:, 0] / self.scale, cell.baseline - pts[:, 1] / self.scale])
                cv2.polylines(vec, [px.round().astype(np.int32)], stroke.closed, (40, 40, 220), 2, cv2.LINE_AA)
        cv2.line(vec, (0, cell.baseline), (vec.shape[1], cell.baseline), (200, 200, 200), 1)
        both = np.hstack([cv2.resize(crop, self.TILE), cv2.resize(vec, self.TILE)])
        return cv2.copyMakeBorder(both, 2, 2, 2, 2, cv2.BORDER_CONSTANT, value=(180, 180, 180))


class HarmonizeProof:
    """Prova 2: alfabeto antes × depois da harmonização, no Regular."""

    LINES = ["ABCDEFGHIJKLM", "NOPQRSTUVWXYZ", "abcdefghijklm", "nopqrstuvwxyz", "0123456789 &@",
             "!?.,;:'\"()[]{}", "#$%€£¢*+=<>/\\|-_~°"]

    def __init__(self, raw_dir: Path, base_dir: Path, sample_words: list[str]):
        self.raw, self.base = SkeletonStore(raw_dir), SkeletonStore(base_dir)
        self.words = sample_words
        self.factory, self.prof = OutlineGlyphFactory(), profile("Regular")

    def _outlines(self, store):
        glyphs = {g.name: self.factory.build(g, self.prof) for g in store.all()}
        return glyphs, {chr(u): g.name for g in glyphs.values() for u in g.unicodes}

    def render(self, out: Path) -> Path:
        raw, cmap = self._outlines(self.raw)
        harm, _ = self._outlines(self.base)
        before = SpecimenRenderer(raw, cmap).render([("ANTES (vetorizado)", self.LINES[:5], 110)])
        after = SpecimenRenderer(harm, cmap).render([("DEPOIS (harmonizado) - Regular", self.LINES, 110),
                                                     ("Palavras", self.words, 140)])
        return ImageFile.save(np.vstack([before, after]), out)


class FamilyProof:
    """Prova 3: alfabeto, texto corrido e acentos com os glifos finais (antes de compilar)."""

    TEXT = ["O cheiro da terra molhada", "chama-se petricor. Ele vem", "da chuva que bate no chão."]
    ACCENTS = ["Pão de açúcar, maçã, ônibus", "Àquela época, você já sabia?", "¿Qué pasó? ¡Señor! «Ça va»",
               "Größe, Øre, œuvre, Łódź, ß", "“Aspas” — travessão… © ® ™", "ÁÉÍÓÚ ÂÊÔ ÃÕ Ç ÀÜ Ñ Ž Š Č"]

    def __init__(self, family: FamilySpec, weight: str = "Regular"):
        self.family, self.prof = family, profile(weight)

    def render(self, out: Path) -> Path:
        skel = self.family.glyphs()
        outlines = MasterGlyphSet().build(skel, self.prof)
        cmap = {chr(u): g.name for g in outlines.values() for u in g.unicodes}
        r = SpecimenRenderer(outlines, cmap, high_exit=self.family.high_exit_names(skel))
        img = r.render([(f"{self.family.name} - {self.prof.name}", HarmonizeProof.LINES[:5], 110),
                        ("Texto", self.TEXT, 120), ("Acentos e sinais", self.ACCENTS, 110)])
        return ImageFile.save(img, out)


class CursiveSheet:
    """Folha de trabalho: minúsculas com régua e linhas-guia, para escrever as receitas cursivas."""

    S, W, H = 0.42, 430, 450

    def __init__(self, store_dir: Path, metrics, joins: tuple[float, float]):
        self.store, self.m, self.joins = SkeletonStore(store_dir), metrics, joins

    def render(self, out: Path, letters: str = "abcdefghijklmnopqrstuvwxyz") -> Path:
        tiles = [self._tile(ch) for ch in letters if self.store.exists(ch)]
        rows = [np.hstack(tiles[i:i + 7] + [np.full_like(tiles[0], 255)] * (7 - len(tiles[i:i + 7])))
                for i in range(0, len(tiles), 7)]
        return ImageFile.save(np.vstack(rows), out)

    def _T(self, p):
        return int(15 + p[0] * self.S), int(345 - p[1] * self.S)

    def _tile(self, ch: str) -> np.ndarray:
        img = np.full((self.H, self.W, 3), 255, np.uint8)
        m = self.m
        for y, col in [(0, (190, 190, 190)), (m.x_height, (190, 190, 190)), (m.ascender, (220, 220, 220)),
                       (m.descender, (220, 220, 220)), (self.joins[0], (150, 150, 255)), (self.joins[1], (150, 150, 255))]:
            cv2.line(img, (0, self._T((0, y))[1]), (self.W, self._T((0, y))[1]), col, 1)
        for x in range(0, 1000, 100):
            X = self._T((x, 0))[0]
            cv2.putText(img, str(x // 100), (X - 3, 365), cv2.FONT_HERSHEY_PLAIN, 0.8, (120, 120, 120), 1)
        colors = [(220, 60, 60), (40, 140, 40), (40, 40, 220), (200, 120, 0), (150, 0, 150)]
        for i, st in enumerate(self.store.load(ch).strokes):
            P = np.array([self._T(p) for p in st.sample(20)], np.int32)
            c = colors[i % len(colors)]
            cv2.polylines(img, [P], False, c, 2, cv2.LINE_AA)
            cv2.circle(img, tuple(P[0]), 5, c, -1)
            cv2.circle(img, tuple(P[-1]), 6, c, 1)
        cv2.putText(img, ch, (5, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)
        return cv2.copyMakeBorder(img, 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=(180, 180, 180))
