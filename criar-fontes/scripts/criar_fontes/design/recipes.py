"""Receitas de desenho em JSON (escritas pelo agente, letra a letra, olhando a escrita da pessoa).

Formato dos pontos (coordenadas visuais, UPM 1000, base = 0):
    [x, y]          ponto de passagem (curva suave)
    [x, y, "K"]     canto (quina)
    "E"             entrada da cursiva: (0, junção)
    ["X", largura]  saída da cursiva: (largura, junção)

sources/cursivas.json:
{
  "juncao_baixa": 110, "juncao_alta": 330,          (opcional: padrão ∝ altura-x)
  "letras": {
    "n": {"main": ["E", [50,250], [85,430,"K"], ..., ["X", 425]], "lead": 1},
    "o": {"main": [...], "lead": 2, "lead_hi": [[70,395]], "exit": "high"},
    "i": {"main": [...], "dots": [[125,600]]},
    "t": {"main": [...], "extra": [[[40,430],[260,440]]]}
  }
}

sources/ajustes.json (redesenhos pedidos nas aprovações):
{"redesenhar": {"zero": {"unicode": 48, "tracos": [{"pontos": [[150,680], ...], "fechado": true}]}},
 "lacos": {"o": {"centro": [225,340], "r0": 95, "r1": 115, "taxa": 0.0018}}}
"""
from __future__ import annotations

from .metrics import Metrics, active_metrics
from .skeleton_pen import Corner


class RecipePoints:
    """Converte pontos do JSON para o formato da SkeletonPen (tuplas e Corner)."""

    @staticmethod
    def parse(p):
        if p == "E" or (isinstance(p, list) and p and p[0] == "X"):
            return ("X", float(p[1])) if isinstance(p, list) else "E"
        if len(p) == 3 and str(p[2]).upper() == "K":
            return Corner(float(p[0]), float(p[1]))
        return (float(p[0]), float(p[1]))

    @classmethod
    def parse_list(cls, pts) -> list:
        return [cls.parse(p) for p in pts]


class CursiveRecipes:
    """Receitas das minúsculas conectadas de um projeto."""

    def __init__(self, data: dict, metrics: Metrics | None = None):
        m = metrics or active_metrics()
        # junções proporcionais à altura-x (na Petricor: 110 e 330 para altura-x 430)
        self.join_low = float(data.get("juncao_baixa", round(0.256 * m.x_height)))
        self.join_high = float(data.get("juncao_alta", round(0.767 * m.x_height)))
        self.letters = {name: self._letter(rec) for name, rec in data.get("letras", {}).items()}

    @staticmethod
    def _letter(rec: dict) -> dict:
        out = dict(rec)
        out["main"] = RecipePoints.parse_list(rec["main"])
        out["lead_hi"] = RecipePoints.parse_list(rec.get("lead_hi", [])) if "lead_hi" in rec else None
        out["extra"] = [RecipePoints.parse_list(e) for e in rec.get("extra", [])]
        out["dots"] = [tuple(map(float, d)) for d in rec.get("dots", [])]
        return out

    def __bool__(self) -> bool:
        return bool(self.letters)

    @property
    def high_exit(self) -> set[str]:
        """Letras que saem pela junção alta (a próxima usa a variante .hi)."""
        return {k for k, v in self.letters.items() if v.get("exit") == "high"}
