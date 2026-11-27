"""Vetoriza as páginas do template YourFonts e grava os esqueletos brutos em JSON."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from ..scan.grid import Cell, Deskewer, GridSlicer
from ..scan.layout import SheetLayout
from ..scan.loader import SheetLoader
from .glyph_tracer import GlyphTracer, PixelToUnits
from .store import SkeletonStore

CAP_HEIGHT_UNITS = 700
FLAT_TOP_CAPS = "EFHIKLMNTZ"  # maiúsculas de topo reto: medida confiável da altura


class PageSet:
    """Carrega, endireita e identifica as páginas (1 e 2), em qualquer ordem."""

    def __init__(self, files: list[Path]):
        self.pages: dict[int, tuple[np.ndarray, dict[tuple[int, int], Cell]]] = {}
        for img in SheetLoader.load_all(files):
            img = Deskewer.straighten(img)
            cells, number = GridSlicer().slice(img)
            if number in self.pages:
                raise ValueError(f"Página {number} do template enviada duas vezes")
            self.pages[number] = (img, cells)
        if 1 not in self.pages:
            raise ValueError("A página 1 do template (maiúsculas, minúsculas e números) é obrigatória")


class CapHeightProbe:
    """Altura das maiúsculas em pixels → escala px → unidades (maiúsculas = 700)."""

    def __init__(self, tracer: GlyphTracer):
        self.tracer = tracer

    def measure(self, image, cells, layout: SheetLayout) -> float:
        heights = []
        for spec in layout.cells:
            if spec.char in FLAT_TOP_CAPS:
                cell = cells[(spec.row, spec.col)]
                rows = np.nonzero(self.tracer.ink_mask(cell.crop(image)).any(axis=1))[0]
                if len(rows):
                    heights.append(cell.baseline - rows.min())
        if not heights:
            raise ValueError("Não encontrei maiúsculas escritas na página 1")
        return float(np.median(heights))


class SheetTracer:
    def __init__(self, files: list[Path], out_dir: Path, tracer: GlyphTracer | None = None):
        self.files = files
        self.store = SkeletonStore(out_dir)
        self.tracer = tracer or GlyphTracer()

    def run(self) -> dict:
        pages = PageSet(self.files).pages
        img1, cells1 = pages[1]
        cap_px = CapHeightProbe(self.tracer).measure(img1, cells1, SheetLayout.page1())
        scale = CAP_HEIGHT_UNITS / cap_px  # a mesma escala vale para as duas páginas
        report = {"paginas": sorted(pages), "cap_height_px": cap_px, "scale": scale, "glyphs": {}, "vazias": []}
        for number, (img, cells) in sorted(pages.items()):
            for spec in SheetLayout.for_page(number).cells:
                cell = cells[(spec.row, spec.col)]
                glyph, width_px = self.tracer.trace(cell.crop(img), PixelToUnits(scale, 0.0, cell.baseline),
                                                    spec.glyph_name, [ord(spec.char)])
                if glyph is None:
                    report["vazias"].append(spec.char)
                    continue
                self.store.save(glyph)
                report["glyphs"][spec.glyph_name] = {"strokes": len(glyph.strokes),
                                                     "pen_units": round(width_px * scale, 1)}
        return report
