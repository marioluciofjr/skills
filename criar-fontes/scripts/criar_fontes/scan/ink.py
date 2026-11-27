"""Separa a tinta da pessoa (qualquer cor de caneta) do papel e da grade impressa.

O recorte já vem sem as divisórias (margem interna). Sobra papel + tinta:
um limiar automático (Otsu) sobre o cinza resolve, e um fechamento
morfológico reconecta pequenas falhas do traço.
"""
from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np


@dataclass(frozen=True)
class InkThresholds:
    min_area: int = 25      # componentes menores que isso são sujeira
    close_px: int = 3       # "pincel" que reconecta pequenas falhas do traço
    min_contrast: int = 60  # diferença mínima papel × tinta para haver tinta


class InkExtractor:
    def __init__(self, thresholds: InkThresholds | None = None):
        self.t = thresholds or InkThresholds()

    def extract(self, bgr: np.ndarray) -> np.ndarray:
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        paper = float(np.percentile(gray, 90))
        if paper - float(gray.min()) < self.t.min_contrast:
            return np.zeros(gray.shape, bool)  # célula em branco
        _, mask = cv2.threshold(gray, 0, 1, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (self.t.close_px, self.t.close_px))
        mask = cv2.morphologyEx(mask.astype(np.uint8), cv2.MORPH_CLOSE, k)
        return self._drop_specks(mask).astype(bool)

    def _drop_specks(self, mask: np.ndarray) -> np.ndarray:
        n, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
        keep = np.zeros(n, bool)
        keep[1:] = stats[1:, cv2.CC_STAT_AREA] >= self.t.min_area
        return keep[labels]
