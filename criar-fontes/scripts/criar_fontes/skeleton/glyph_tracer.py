"""Vetoriza UMA célula: recorte → tinta → esqueleto → Bézier → unidades da fonte."""
from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

from ..model import GlyphSkeleton, Point
from ..scan.ink import InkExtractor
from .fitter import BezierFitter
from .skeletonizer import Skeletonizer
from .tracer import StrokeTracer


@dataclass(frozen=True)
class PixelToUnits:
    """Converte (x, y) da imagem para unidades da fonte (y invertido; base da célula = 0)."""

    scale: float
    origin_x: float
    baseline_y: float

    def __call__(self, p: Point) -> Point:
        return ((p[0] - self.origin_x) * self.scale, (self.baseline_y - p[1]) * self.scale)


class ComponentFilter:
    """Remove manchas pequenas, preservando pingos e tremas.

    Um componente fica se for relevante perto do maior traço (≥ 3%) OU se
    for relevante para o tamanho da célula (≥ 0,08% da área): assim os
    pontinhos do Ä/Ë (pequenos perto de uma maiúscula) não são descartados.
    """

    def __init__(self, rel_min_area: float = 0.03, cell_min_frac: float = 0.0008):
        self.rel_min_area = rel_min_area
        self.cell_min_frac = cell_min_frac

    def apply(self, mask: np.ndarray) -> np.ndarray:
        n, labels, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=8)
        if n <= 2:
            return mask
        areas = stats[1:, cv2.CC_STAT_AREA]
        keep = np.zeros(n, bool)
        keep[1:] = (areas >= self.rel_min_area * areas.max()) | (areas >= self.cell_min_frac * mask.size)
        return keep[labels]


@dataclass
class TracingParts:
    """As peças trocáveis da vetorização (injeção de dependência)."""

    ink: InkExtractor = None
    skeletonizer: Skeletonizer = None
    tracer: StrokeTracer = None
    fitter: BezierFitter = None

    def __post_init__(self):
        self.ink = self.ink or InkExtractor()
        self.skeletonizer = self.skeletonizer or Skeletonizer()
        self.tracer = self.tracer or StrokeTracer()
        self.fitter = self.fitter or BezierFitter()


class GlyphTracer:
    # margens internas: laterais escondem divisórias e marquinhas-guia do template
    INSET_X = 0.09
    INSET_Y = 0.025

    def __init__(self, parts: TracingParts | None = None):
        parts = parts or TracingParts()
        self.ink, self.skeletonizer = parts.ink, parts.skeletonizer
        self.tracer, self.fitter = parts.tracer, parts.fitter
        self.filter = ComponentFilter()

    def ink_mask(self, cell_bgr: np.ndarray) -> np.ndarray:
        mask = self.ink.extract(cell_bgr)
        h, w = mask.shape
        ix, iy = max(2, int(self.INSET_X * w)), max(2, int(self.INSET_Y * h))
        mask[:iy, :] = mask[-iy:, :] = False
        mask[:, :ix] = mask[:, -ix:] = False
        return self.filter.apply(mask) if mask.any() else mask

    def trace(self, cell_bgr: np.ndarray, to_units: PixelToUnits, name: str,
              unicodes: list[int]) -> tuple[GlyphSkeleton | None, float]:
        mask = self.ink_mask(cell_bgr)
        if not mask.any():
            return None, 0.0  # célula em branco
        res = self.skeletonizer.run(mask)
        strokes = []
        for path in self.tracer.trace(res.skeleton, res.stroke_width):
            stroke = self.fitter.fit(path)
            if stroke is not None:
                strokes.append(stroke.transformed(to_units))
        if not strokes:
            return None, 0.0
        glyph = GlyphSkeleton(name, unicodes, strokes)
        b = glyph.bounds()
        glyph.advance = b[2] - b[0]
        return glyph, res.stroke_width
