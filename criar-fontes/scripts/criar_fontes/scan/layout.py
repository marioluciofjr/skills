"""Mapa do template YourFonts: qual caractere está em cada célula (10 colunas × 11 linhas).

Template oficial: https://www.yourfonts.com/wp-content/uploads/2025/03/template.pdf
(cópia em references/template-yourfonts.pdf). A página 1 termina com a célula
de assinatura (ocupa as 4 últimas colunas); a página 2 traz as acentuadas.
"""
from __future__ import annotations

from dataclasses import dataclass

from fontTools.agl import UV2AGL

ROWS, COLS = 11, 10
SIGNATURE = None  # célula de assinatura: ignorada


@dataclass(frozen=True)
class CellSpec:
    row: int
    col: int
    char: str

    @property
    def glyph_name(self) -> str:
        """Nome de produção (AGL); 'ı' vira 'idotless' como no resto do pipeline."""
        special = {0x0131: "idotless", 0x0237: "jdotless"}
        u = ord(self.char)
        return special.get(u) or UV2AGL.get(u, f"uni{u:04X}")


class SheetLayout:
    def __init__(self, page: int, rows: list[list[str | None]]):
        if len(rows) != ROWS or any(len(r) != COLS for r in rows):
            raise ValueError("O template tem 11 linhas de 10 células")
        self.page = page
        self.cells = [CellSpec(r, c, ch) for r, line in enumerate(rows) for c, ch in enumerate(line) if ch]

    def char_at(self, row: int, col: int) -> str | None:
        return next((c.char for c in self.cells if c.row == row and c.col == col), None)

    @classmethod
    def page1(cls) -> "SheetLayout":
        rows = [list("ABCDEFGHIJ"), list("KLMNOPQRST"), list("UVWXYZ?!%&"), list("abcdefghij"),
                list("klmnopqrst"), list("uvwxyz:;.,"), list("0123456789"), list("+-~=±#$€£¢"),
                list("[](){}<>\\/"), list("'\"*™@©®_|•"), list("¤§°¶†‡") + [SIGNATURE] * 4]
        return cls(1, rows)

    @classmethod
    def page2(cls) -> "SheetLayout":
        rows = ["ÀÁÂÃÄÅĄÇĆĈ", "ÈÉÊËĚĜĤÌÍÎ", "ÏĴŁŃÑÒÓÔÕÖ", "ŐØŚŜŠÙÚÛÜŬ", "ŰÝŸŹŻŽàáâã",
                "äåąçćĉèéêë", "ęƒĝĥıìíîïĵ", "łńñòóôõöőø", "śŝšùúûüŭűý", "ÿźżžÆŒÐÞßæ", "œðþµ¿¡«»¬²"]
        return cls(2, [list(r) for r in rows])

    @classmethod
    def for_page(cls, number: int) -> "SheetLayout":
        return cls.page1() if number == 1 else cls.page2()
