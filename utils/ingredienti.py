"""
Parte 1: dalle percentuali (baker's %) agli ingredienti in grammi.

Due tipi di ricetta: "diretto" (impasto unico) e "biga" (parte della farina
fermenta prima come biga, il resto è il rinfresco). Non sa nulla di tempi e
temperature: l'output (`Ingredienti`) è l'ingresso della parte 2
(`utils/pianificazione.py`).
"""

from dataclasses import dataclass
from typing import Literal

TipoLievito = Literal["fresco", "secco"]
TipoRicetta = Literal["diretto", "biga"]


@dataclass(frozen=True)
class Ricetta:
    """Percentuali sulla farina (0.70 = 70%) e formato dei panetti."""

    acqua: float = 0.70           # acqua totale (biga + rinfresco)
    sale: float = 0.035
    lievito: float = 0.0021       # lievito totale (biga + rinfresco)
    olio: float = 0.0
    malto: float = 0.0
    peso_panetto: float = 240.0   # g
    n_panetti: int = 4
    tipo_lievito: TipoLievito = "fresco"  # tipo a cui si riferisce `lievito`
    tipo: TipoRicetta = "diretto"
    # Solo per tipo == "biga"
    biga_farina: float = 0.40     # quota della farina totale che va in biga
    biga_acqua: float = 0.44      # idratazione della biga (acqua / farina di biga)
    biga_lievito: float = 0.01    # lievito sulla farina di biga


@dataclass(frozen=True)
class Biga:
    """Quantità in grammi."""

    peso: float
    farina: float
    acqua: float
    lievito: float


@dataclass(frozen=True)
class Rinfresco:
    """Quantità in grammi (il peso comprende anche sale, olio e malto)."""

    peso: float
    farina: float
    acqua: float
    lievito: float


@dataclass(frozen=True)
class Ingredienti:
    """Quantità in grammi. `lievito` è il totale (biga + rinfresco)."""

    peso_impasto: float
    farina: float
    acqua: float
    sale: float
    olio: float
    lievito: float
    tipo_lievito: TipoLievito
    malto: float = 0.0
    biga: Biga | None = None
    rinfresco: Rinfresco | None = None
    avvisi: tuple[str, ...] = ()


def calcola_ingredienti(r: Ricetta) -> Ingredienti:
    """farina * (1 + acqua% + sale% + olio% + lievito% + malto%) = peso impasto"""
    if r.peso_panetto <= 0 or r.n_panetti <= 0:
        raise ValueError("peso del panetto e numero di panetti devono essere positivi")
    if min(r.acqua, r.sale, r.lievito, r.olio, r.malto) < 0:
        raise ValueError("le percentuali non possono essere negative")
    if r.tipo not in ("diretto", "biga"):
        raise ValueError(f"tipo di ricetta sconosciuto: {r.tipo!r}")

    peso = r.peso_panetto * r.n_panetti
    farina = peso / (1 + r.acqua + r.sale + r.olio + r.lievito + r.malto)
    acqua = farina * r.acqua
    lievito = farina * r.lievito
    comuni = dict(peso_impasto=peso, farina=farina, acqua=acqua, sale=farina * r.sale,
                  olio=farina * r.olio, lievito=lievito, malto=farina * r.malto,
                  tipo_lievito=r.tipo_lievito)
    if r.tipo == "diretto":
        return Ingredienti(**comuni)

    if not (0 < r.biga_farina < 1):
        raise ValueError("la quota di farina in biga deve essere tra 0% e 100% (esclusi)")
    if min(r.biga_acqua, r.biga_lievito) < 0:
        raise ValueError("le percentuali della biga non possono essere negative")
    b_farina = farina * r.biga_farina
    b_acqua = b_farina * r.biga_acqua
    b_lievito = b_farina * r.biga_lievito
    biga = Biga(peso=b_farina + b_acqua + b_lievito,
                farina=b_farina, acqua=b_acqua, lievito=b_lievito)
    if b_acqua > acqua:
        raise ValueError(f"l'acqua della biga ({b_acqua:.0f} g) supera l'acqua totale ({acqua:.0f} g)")
    avvisi = []
    rinf_lievito = lievito - b_lievito
    if rinf_lievito < 0:
        avvisi.append(f"lievito biga ({b_lievito:.2f} g) > lievito totale ({lievito:.2f} g): "
                      "nessun lievito nel rinfresco")
        rinf_lievito = 0.0
    rinfresco = Rinfresco(peso=peso - biga.peso, farina=farina - b_farina,
                          acqua=acqua - b_acqua, lievito=rinf_lievito)
    return Ingredienti(**comuni, biga=biga, rinfresco=rinfresco, avvisi=tuple(avvisi))


def report_ingredienti(ing: Ingredienti) -> str:
    """Testo con le quantità in grammi (e biga e rinfresco, se presenti)."""
    righe = [
        f"Dough weight = {ing.peso_impasto:.0f} g",
        f"Flour  = {ing.farina:.0f} g",
        f"Water  = {ing.acqua:.0f} g",
        f"Salt   = {ing.sale:.1f} g",
        f"Oil    = {ing.olio:.1f} g",
        f"Yeast  = {ing.lievito:.2f} g ({ing.tipo_lievito})",
    ]
    if ing.malto > 0:
        righe.append(f"Malt   = {ing.malto:.1f} g")
    if ing.biga and ing.rinfresco:
        b, r = ing.biga, ing.rinfresco
        righe += [
            "",
            f"Biga weight = {b.peso:.0f} g",
            f"Biga flour  = {b.farina:.0f} g",
            f"Biga water  = {b.acqua:.0f} g",
            f"Biga yeast  = {b.lievito:.2f} g",
            "",
            f"Rinfresco weight = {r.peso:.0f} g",
            f"Rinfresco flour  = {r.farina:.0f} g",
            f"Rinfresco water  = {r.acqua:.0f} g",
            f"Rinfresco yeast  = {r.lievito:.2f} g",
        ]
    for a in ing.avvisi:
        righe.append(f"!! ATTENZIONE: {a}")
    return "\n".join(righe)
