"""Localiza a grade do template YourFonts numa página digitalizada.

Passos:
1. Endireita a página (o scanner costuma deixá-la levemente torta).
2. Acha as linhas longas da grade: horizontais (limites das faixas de rótulo
   e das caixas de escrita) e verticais (colunas).
3. Cada linha da grade = faixa de rótulo (fina) + caixa de escrita (alta).
4. A linha de base de cada caixa vem das marquinhas-guia nas laterais
   (a 3ª de cima para baixo); se não forem achadas, usa 70% da altura.
5. A página 1 se reconhece pela célula de assinatura (sem divisórias nas
   4 últimas colunas da última linha).
"""
from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

from .layout import COLS, ROWS


@dataclass(frozen=True)
class Cell:
    row: int
    col: int
    x: int
    y: int
    w: int
    h: int
    baseline: int  # y da linha de base, relativo ao topo da caixa de escrita

    def crop(self, image: np.ndarray) -> np.ndarray:
        return image[self.y:self.y + self.h, self.x:self.x + self.w]


class LineFinder:
    """Encontra linhas retas longas (da grade impressa) por morfologia."""

    @staticmethod
    def binarize(image: np.ndarray) -> np.ndarray:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        return cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 31, 15)

    @staticmethod
    def lines(binary: np.ndarray, horizontal: bool, frac: float = 0.35) -> np.ndarray:
        h, w = binary.shape
        size = (max(int(w * frac), 10), 1) if horizontal else (1, max(int(h * frac * 0.5), 10))
        k = cv2.getStructuringElement(cv2.MORPH_RECT, size)
        return cv2.morphologyEx(binary, cv2.MORPH_OPEN, k)

    @staticmethod
    def positions(mask: np.ndarray, axis: int, min_fill: float) -> list[int]:
        """Centros das linhas: trechos da projeção acima de min_fill (fração do comprimento)."""
        proj = mask.sum(axis=axis) / 255.0
        length = mask.shape[axis]
        on = proj > min_fill * length
        out, start = [], None
        for i, v in enumerate(on):
            if v and start is None:
                start = i
            elif not v and start is not None:
                out.append((start + i - 1) // 2)
                start = None
        if start is not None:
            out.append((start + len(on) - 1) // 2)
        return out


class Deskewer:
    """Gira a página para as linhas horizontais da grade ficarem retas."""

    @staticmethod
    def angle(binary: np.ndarray) -> float:
        hmask = LineFinder.lines(binary, horizontal=True, frac=0.25)
        lines = cv2.HoughLinesP(hmask, 1, np.pi / 1800, threshold=200,
                                minLineLength=binary.shape[1] // 3, maxLineGap=20)
        if lines is None:
            return 0.0
        # reshape: OpenCV 4 devolve (N, 1, 4) e o OpenCV 5, (N, 4)
        angles = [np.degrees(np.arctan2(y2 - y1, x2 - x1)) for x1, y1, x2, y2 in lines.reshape(-1, 4)]
        angles = [a for a in angles if abs(a) < 5]
        return float(np.median(angles)) if angles else 0.0

    @classmethod
    def straighten(cls, image: np.ndarray) -> np.ndarray:
        a = cls.angle(LineFinder.binarize(image))
        if abs(a) < 0.05:
            return image
        h, w = image.shape[:2]
        m = cv2.getRotationMatrix2D((w / 2, h / 2), a, 1.0)
        return cv2.warpAffine(image, m, (w, h), flags=cv2.INTER_CUBIC, borderValue=(255, 255, 255))


class GridSlicer:
    """Recorta as 110 caixas de escrita (11 linhas × 10 colunas) de uma página."""

    BASELINE_FALLBACK = 0.70

    def slice(self, image: np.ndarray) -> tuple[dict[tuple[int, int], Cell], int]:
        """Devolve (células, número da página: 1 ou 2). A imagem já deve estar endireitada."""
        binary = LineFinder.binarize(image)
        hmask, vmask = LineFinder.lines(binary, True), LineFinder.lines(binary, False)
        ys = self._merge(LineFinder.positions(hmask, 1, 0.45))
        xs = self._merge(LineFinder.positions(vmask, 0, 0.30))
        if len(xs) < COLS + 1 or len(ys) < 2 * ROWS:
            raise RuntimeError(f"Grade não encontrada (linhas: {len(ys)}, colunas: {len(xs)}). "
                               "Digitalize a folha inteira, reta, com boa luz.")
        xs = self._regular(xs, COLS + 1)
        boxes = self._writing_boxes(ys)
        cells = {}
        for r, (top, bottom) in enumerate(boxes):
            for c in range(COLS):
                x0, x1 = xs[c], xs[c + 1]
                base = self._baseline(binary, x0, top, bottom)
                cells[(r, c)] = Cell(r, c, x0, top, x1 - x0, bottom - top, base)
        return cells, self._page_number(vmask, cells)

    @staticmethod
    def _merge(pos: list[int], gap: int = 6) -> list[int]:
        out = []
        for p in pos:
            if out and p - out[-1] <= gap:
                out[-1] = (out[-1] + p) // 2
            else:
                out.append(p)
        return out

    @staticmethod
    def _regular(xs: list[int], n: int) -> list[int]:
        """Escolhe as n divisórias mais regulares (descarta riscos soltos)."""
        if len(xs) == n:
            return xs
        span = (xs[-1] - xs[0]) / (n - 1)
        return [min(xs, key=lambda x: abs(x - (xs[0] + i * span))) for i in range(n)]

    @staticmethod
    def _writing_boxes(ys: list[int]) -> list[tuple[int, int]]:
        """Faixas de rótulo são finas; caixas de escrita, altas. Pega as 11 mais altas."""
        gaps = [(ys[i + 1] - ys[i], ys[i], ys[i + 1]) for i in range(len(ys) - 1)]
        tall = sorted(gaps, reverse=True)[:ROWS]
        return sorted((a, b) for _, a, b in tall)

    def _baseline(self, binary: np.ndarray, x0: int, top: int, bottom: int) -> int:
        """Marquinhas-guia: risquinhos horizontais curtos colados à divisória da esquerda."""
        h = bottom - top
        strip = binary[top:bottom, x0 + 2:x0 + max(8, h // 12)]
        rows = np.nonzero(strip.mean(axis=1) > 0.5 * 255)[0]
        groups: list[list[int]] = []
        for y in rows:
            if groups and y - groups[-1][-1] <= 2:
                groups[-1].append(y)
            else:
                groups.append([y])
        ticks = [int(np.mean(g)) for g in groups if 0.05 * h < np.mean(g) < 0.95 * h]
        if len(ticks) == 4:
            return ticks[2]  # topo, altura-x, BASE, descendente
        return int(self.BASELINE_FALLBACK * h)

    @staticmethod
    def _page_number(vmask: np.ndarray, cells) -> int:
        """Página 1: na última linha não há divisória entre as células da assinatura."""
        cell = cells[(ROWS - 1, 8)]
        band = vmask[cell.y + 5:cell.y + cell.h - 5, max(0, cell.x - 3):cell.x + 4]
        return 1 if band.mean() < 0.2 * 255 else 2
