"""Leitura das folhas preenchidas: imagens (PNG/JPG) ou PDF (cada página vira imagem)."""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"}


class SheetLoader:
    """Carrega páginas em BGR (formato do OpenCV); PDFs são renderizados a 600 dpi
    (cada célula do template tem só ~1,7 cm: resolução alta preserva o traço)."""

    DPI = 600

    @classmethod
    def load_all(cls, paths: list[Path | str]) -> list[np.ndarray]:
        pages: list[np.ndarray] = []
        for p in map(Path, paths):
            if p.suffix.lower() == ".pdf":
                pages += cls._pdf_pages(p)
            elif p.suffix.lower() in IMAGE_EXT:
                pages.append(cls.load(p))
            else:
                raise ValueError(f"Formato não suportado: {p.name} (use PDF, PNG ou JPG)")
        return pages

    @staticmethod
    def load(path: Path | str) -> np.ndarray:
        # cv2.imread falha com acentos no caminho (Windows); imdecode não
        data = np.fromfile(str(path), dtype=np.uint8)
        image = cv2.imdecode(data, cv2.IMREAD_COLOR)
        if image is None:
            raise FileNotFoundError(f"Não foi possível ler a imagem: {path}")
        return image

    @classmethod
    def _pdf_pages(cls, path: Path) -> list[np.ndarray]:
        import pymupdf  # importado só quando há PDF
        out = []
        with pymupdf.open(str(path)) as doc:
            for page in doc:
                pix = page.get_pixmap(dpi=cls.DPI)
                arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
                out.append(cv2.cvtColor(arr, cv2.COLOR_RGBA2BGR if pix.n == 4 else cv2.COLOR_RGB2BGR))
        return out
