"""Mede a escrita, grava as métricas no projeto e harmoniza todos os esqueletos brutos."""
from __future__ import annotations

from ..skeleton.store import SkeletonStore
from .harmonizer import GlyphClassifier, Harmonizer
from .metrics import ActiveMetrics, MetricsEstimator


class HarmonizeRun:
    def __init__(self, project):
        self.project = project
        self.raw = SkeletonStore(project.raw)
        self.out = SkeletonStore(project.skeletons)

    def run(self) -> dict:
        glyphs = {g.name: g for g in self.raw.all()}
        estimator = MetricsEstimator(glyphs)
        measured, metrics = estimator.measure(), estimator.estimate()
        cfg = self.project.config()
        cfg.metricas = {"medidas": {k: round(v, 1) for k, v in measured.items()}, "alvo": metrics.to_dict()}
        self.project.save_config(cfg)
        ActiveMetrics.set(metrics)
        harmonizer = Harmonizer(GlyphClassifier(metrics))
        scales = harmonizer.class_scales(list(glyphs.values()))
        written, kept = 0, []
        for g in glyphs.values():
            if self.out.exists(g.name) and self.out.load(g.name).locked:
                kept.append(g.name)
                continue
            self.out.save(harmonizer.harmonize(g, scales))
            written += 1
        return {"harmonizados": written, "preservados": kept, "medidas": cfg.metricas["medidas"],
                "alvo": {k: metrics.to_dict()[k] for k in ("x_height", "ascender", "descender", "digit_height")}}
