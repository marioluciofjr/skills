"""Métricas-alvo da fonte (Value Object) e sua estimativa a partir da letra da pessoa.

Todos os valores são VISUAIS (onde a borda do traço fica). A altura das
maiúsculas é sempre 700 (a escala da vetorização é calculada para isso);
as demais saem da escrita da pessoa, com harmonização LEVE:
- altura-x sobe ~10% (legibilidade), limitada a 52–68% das maiúsculas;
- ascendentes e descendentes seguem a medida, com limites seguros.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np


@dataclass(frozen=True)
class Metrics:
    upm: int = 1000
    baseline: float = 0
    x_height: float = 430
    cap_height: float = 700
    ascender: float = 720
    descender: float = -230
    t_height: float = 600
    digit_height: float = 680
    overshoot: float = 10
    math_axis: float = 300
    hyphen_axis: float = 250
    paren_top: float = 760
    paren_bottom: float = -140
    underscore_axis: float = -120
    sitting_offset: float = 20  # quanto a escrita 'flutua' acima da guia impressa

    # Métricas verticais da fonte (regras do GF: typo = hhea, lineGap 0,
    # maiúsculas centralizadas: ascender − capHeight = |descender|)
    @property
    def typo_ascender(self) -> int:
        return 1000

    @property
    def typo_descender(self) -> int:
        return -300

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Metrics":
        known = cls.__dataclass_fields__
        return cls(**{k: v for k, v in d.items() if k in known}) if d else cls()


class ActiveMetrics:
    """Métricas do projeto em uso (carregadas do projeto.json pela CLI)."""

    _current = [Metrics()]

    @classmethod
    def get(cls) -> Metrics:
        return cls._current[0]

    @classmethod
    def set(cls, m: Metrics) -> None:
        cls._current[0] = m


def active_metrics() -> Metrics:
    return ActiveMetrics.get()


class MetricsEstimator:
    """Mede a escrita (esqueletos brutos, maiúsculas ≈ 700) e propõe as métricas-alvo."""

    X_ONLY = "acemnorsuvwxz"
    ASC = "bdhkl"
    DESC = "gpqy"
    FLAT_CAPS = "EFHIKLMNTZ"
    DIGITS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]

    def __init__(self, glyphs: dict):
        self.glyphs = glyphs

    def _ext(self, names) -> np.ndarray:
        rows = []
        for n in names:
            g = self.glyphs.get(n)
            if g and g.strokes:
                b = g.bounds()
                rows.append((b[1], b[3]))
        return np.array(rows) if rows else np.zeros((0, 2))

    @staticmethod
    def _r10(v: float) -> float:
        return float(round(v / 10) * 10)

    @staticmethod
    def _med(a: np.ndarray, col: int, default: float) -> float:
        """Mediana da coluna (0 = base, 1 = topo) ou o padrão se não houver glifos."""
        return float(np.median(a[:, col])) if len(a) else default

    def measure(self) -> dict:
        caps, xo, asc, desc = (self._ext(s) for s in (self.FLAT_CAPS, self.X_ONLY, self.ASC, self.DESC))
        digits, t = self._ext(self.DIGITS), self._ext("t")
        sit = float(np.median(caps[:, 0])) if len(caps) else 0.0
        med = self._med
        return {
            "sitting": sit,
            "x_height": med(xo, 1, 430 + sit) - med(xo, 0, sit),
            "ascender": med(asc, 1, 720 + sit) - sit,
            "descender": med(desc, 0, -230 + sit) - sit,
            "digits": (med(digits, 1, 680) - med(digits, 0, 0)),
            "t": med(t, 1, 600 + sit) - sit,
        }

    def estimate(self) -> Metrics:
        m = self.measure()
        cap = 700.0
        xh = self._r10(np.clip(m["x_height"] * 1.10, 0.52 * cap, 0.68 * cap))
        asc = self._r10(np.clip(m["ascender"], cap + 10, 790))
        desc = -self._r10(np.clip(abs(m["descender"]) * 1.05, 180, 270))
        return Metrics(
            x_height=xh, ascender=asc, descender=desc,
            t_height=self._r10(np.clip(m["t"], xh + 80, asc - 40)),
            digit_height=self._r10(np.clip(m["digits"], 600, 700)),
            math_axis=self._r10(0.7 * xh), hyphen_axis=self._r10(0.58 * xh),
            paren_top=asc + 40, paren_bottom=desc + 90,
            sitting_offset=float(np.clip(m["sitting"], -40, 80)),
        )


DEFAULT_METRICS = Metrics()
