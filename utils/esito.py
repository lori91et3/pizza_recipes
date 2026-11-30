"""
Esito di una prova: misure oggettive sul prodotto cotto e punteggi soggettivi.

I campi sono quelli salvati con la prova (stringhe): `esito_peso_crudo` (g),
`esito_peso` (g, cotto), `esito_volume` (mL, cotto), `esito_alveolatura`, `esito_consistenza`,
`esito_sapore`, `esito_digeribilita` (1-9) ed `esito_collasso` (vero se l'impasto è ceduto).
Nessuna dipendenza dall'interfaccia.

I pesi e il volume sono di un **pezzo di prova senza condimento** (una pallina piccola infornata
insieme alla pizza, oppure un pezzo di cornicione pulito), mai della pizza condita:
- peso crudo e peso cotto danno la perdita di cottura (%);
- peso cotto e volume cotto danno il volume specifico (mL/g), una misura standard della
  leggerezza e dell'alveolatura; il volume si misura per spostamento di semi o riso;
- i confronti tra prove valgono solo a parità di forno e di cottura;
- i punteggi sono soggettivi: servono per confrontare prove, non per misurare.
"""

PUNTEGGI = (("esito_alveolatura", "alveolatura"), ("esito_consistenza", "consistenza"),
            ("esito_sapore", "sapore"), ("esito_digeribilita", "digeribilità"))


def _numero(v: dict, chiave: str) -> tuple[float | None, str | None]:
    """(valore, errore) del campo `chiave`: valore None se vuoto, errore se non è un numero."""
    testo = str(v.get(chiave, "")).strip().replace(",", ".")
    if not testo:
        return None, None
    try:
        return float(testo), None
    except ValueError:
        return None, f"valore non numerico in '{chiave}': {testo!r}"


def righe_esito(v: dict) -> list[str]:
    """Righe del report dell'esito; lista vuota se non c'è niente da mostrare."""
    righe, errori = [], []
    crudo, e0 = _numero(v, "esito_peso_crudo")
    peso, e1 = _numero(v, "esito_peso")
    volume, e2 = _numero(v, "esito_volume")
    errori += [e for e in (e0, e1, e2) if e]
    if crudo and peso is not None and crudo > 0:
        if peso <= crudo:
            righe.append(f"  Perdita di cottura del pezzo di prova: {100 * (crudo - peso) / crudo:.1f}% "
                         f"({crudo:g} g crudo, {peso:g} g cotto)")
        else:
            errori.append("il peso cotto supera quello crudo: controlla le pesate")
    if peso and volume and peso > 0:
        righe.append(f"  Volume specifico del pezzo di prova cotto: {volume / peso:.2f} mL/g "
                     f"(peso {peso:g} g, volume {volume:g} mL)")
    punteggi = []
    for chiave, nome in PUNTEGGI:
        valore, errore = _numero(v, chiave)
        if errore:
            errori.append(errore)
        elif valore is not None:
            if 1 <= valore <= 9:
                punteggi.append(f"{nome} {valore:g}")
            else:
                errori.append(f"punteggio '{nome}' fuori dalla scala 1-9: {valore:g}")
    if punteggi:
        righe.append("  Punteggi (1-9, soggettivi): " + ", ".join(punteggi))
    if v.get("esito_collasso") in (True, "1", 1, "True", "true"):
        righe.append("  Collasso osservato: sì")
    if not (righe or errori):
        return []
    return ["ESITO"] + righe + [f"  ! {e}" for e in errori]
