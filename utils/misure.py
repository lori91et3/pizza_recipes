"""
Misure al cuore dell'impasto: da punti (ora, temperatura, volume) alle grandezze del
modello (temperatura iniziale, temperatura all'ingresso in frigo, costante di tempo τ)
e al confronto del volume con la lievitazione prevista. Nessuna dipendenza
dall'interfaccia.

Un punto è un dizionario di stringhe, come scritte nei campi:
    {"g": "1", "h": "16", "m": "30", "temp": "18,5", "vol": "0,85", "aria": "22"}
g = giorno (1 = giorno dell'impasto), h:m = ora, temp = temperatura al cuore dell'impasto
(°C), vol = volume in litri, aria = temperatura dell'aria attorno all'impasto (°C: della
stanza, o del frigo se il punto è in frigo). I tre valori sono facoltativi (campo vuoto = non
misurato); un punto senza nessuno è ignorato; un valore non valido solleva ValueError.

Insieme di misure (`misure`):
    {"prima": [punto, ...], "ingresso": {"g","h","m"} | None,
     "frigo": [punto, ...], "dopo": [punto, ...]}
"prima" = tra fine impastatura e frigo, "frigo" = in frigo, "dopo" = fuori frigo (appretto).
"""

import bisect
import math
from collections.abc import Callable
from dataclasses import dataclass, field

GIORNI_MAX = 7         #     giorni massimi di un processo (G1..G7), per misure e calendario
SOGLIA_DELTA = 0.5    # °C  differenza minima dall'ambiente per usare un punto (sotto è rumore)
GAP_INGRESSO_H = 0.25  # h   distanza massima tra l'ultima misura pre-frigo e l'ingresso in frigo
MIN_VARIAZIONE = 1.5   # °C  variazione minima tra primo e ultimo punto: sotto, il rumore domina τ
TOLL_COPPIE = 1.5      #     rapporto massimo tra i τ di coppie di punti per dirli coerenti
RMSE_ALTO = 1.0        # °C  scarto medio oltre il quale l'esponenziale semplice non descrive i dati
R2_BASSO = 0.8         #     R² del volume sotto il quale la forma del modello si discosta dai dati
MIN_PUNTI_VOLUME = 3   #     punti di volume necessari per confrontarlo con il modello
MIN_ESCURSIONE_LIEV = 0.5  # h-eq  variazione minima della lievitazione prevista tra i punti
CALO_DOPO_PICCO = 0.03     #       calo di volume dopo il picco (frazione) oltre il quale si avvisa


@dataclass(frozen=True)
class Misura:
    """Un valore misurato (temperatura in °C o volume in L) a un certo istante."""

    t: float      # h dalla mezzanotte di G1
    temp: float   # valore (il nome è storico: vale anche per il volume)


@dataclass
class TauStima:
    """Raffreddamento (o riscaldamento) esponenziale verso `env` stimato sui punti."""

    tau: float            # h
    n: int                # punti usati
    rmse: float           # °C  scarto medio tra misure e curva
    coppie: list[float]   # h   τ di ogni coppia di punti consecutivi (controllo di coerenza)
    env: float
    segno: int            # +1 se l'impasto parte più caldo dell'ambiente, -1 se più freddo
    a: float              # ln(|T - env|) a t_rif
    b: float              # pendenza = -1/τ
    t_rif: float

    def temp(self, t: float) -> float:
        """Temperatura della curva stimata all'ora `t` (h dalla mezzanotte di G1)."""
        return self.env + self.segno * math.exp(self.a + self.b * (t - self.t_rif))


@dataclass
class MisureModello:
    """Misure elaborate: grandezze per il modello, punti usati e report testuale."""

    t_iniziale: float | None = None
    t_pre_frigo: float | None = None
    tau_blocco: float = 0.0
    tau_palline: float = 0.0
    prima: list[Misura] = field(default_factory=list)
    frigo: list[Misura] = field(default_factory=list)
    dopo: list[Misura] = field(default_factory=list)
    ingresso: float | None = None
    volume: list[Misura] = field(default_factory=list)   # `temp` contiene il volume in L
    aria_prima: list[Misura] = field(default_factory=list)   # `temp` contiene la T dell'aria
    aria_frigo: list[Misura] = field(default_factory=list)
    aria_dopo: list[Misura] = field(default_factory=list)
    tau_frigo: TauStima | None = None
    tau_ambiente: TauStima | None = None
    tau_dopo: TauStima | None = None
    righe: list[str] = field(default_factory=list)   # report testuale ("  ! " = avviso)


@dataclass
class AdattamentoVolume:
    """Retta V ≈ a + b·L(t) tra volume misurato e lievitazione cumulata del modello."""

    a: float      # L       volume dell'impasto senza gas
    b: float      # L/h-eq  volume di gas per unità di lievitazione
    n: int
    rmse: float   # L
    r2: float

    def volume(self, liev: float) -> float:
        """Volume (L) previsto per una lievitazione cumulata `liev` (h-eq)."""
        return self.a + self.b * liev


# ---------------------------------------------------------------------- lettura
def _numero(s: object, cosa: str) -> float | None:
    """Numero da testo (virgola decimale ammessa); vuoto = None."""
    testo = str(s).strip().replace(",", ".")
    if not testo:
        return None
    try:
        return float(testo)
    except ValueError:
        raise ValueError(f"{cosa}: {testo!r}") from None


def ore_da_dict(d: dict, nome: str = "misura") -> float:
    """Ore dalla mezzanotte di G1 da {"g","h","m"}."""
    try:
        g, h, m = int(float(d["g"])), int(float(d["h"])), int(float(d["m"]))
    except (KeyError, TypeError, ValueError):
        raise ValueError(f"ora non valida in {nome}") from None
    if not (1 <= g <= GIORNI_MAX and 0 <= h <= 23 and 0 <= m <= 59):
        raise ValueError(f"ora non valida in {nome}: G{g} {h}:{m:02d}")
    return (g - 1) * 24 + h + m / 60


def leggi_punti(righe: list[dict], nome: str, chiave: str = "temp",
                cosa: str = "temperatura non valida") -> list[Misura]:
    """Punti (ora, valore) dalle righe; `chiave` è il campo del valore ("temp" o "vol").
    Il valore va in `Misura.temp` in ogni caso."""
    punti = []
    for d in righe:
        valore = _numero(d.get(chiave, ""), cosa)
        if valore is not None:
            punti.append(Misura(ore_da_dict(d, nome), valore))
    return sorted(punti, key=lambda m: m.t)


def profilo_aria(punti: list[Misura]) -> Callable[[float], float] | None:
    """
    Temperatura dell'aria nel tempo dai punti: interpolazione lineare tra un punto e il
    successivo, costante prima del primo e dopo l'ultimo. None se non ci sono punti.
    """
    if not punti:
        return None
    punti = sorted(punti, key=lambda m: m.t)
    ore = [m.t for m in punti]

    def aria(t: float) -> float:
        """Temperatura dell'aria all'ora assoluta `t` (h dalla mezzanotte di G1)."""
        i = bisect.bisect_left(ore, t)
        if i <= 0:
            return punti[0].temp
        if i >= len(punti):
            return punti[-1].temp
        a, b = punti[i - 1], punti[i]
        return a.temp + (b.temp - a.temp) * (t - a.t) / (b.t - a.t) if b.t > a.t else b.temp

    return aria


def formatta_ora(t: float) -> str:
    """'G1 16:30'."""
    minuti = round(t * 60)
    return f"G{minuti // 1440 + 1} {minuti % 1440 // 60:02d}:{minuti % 60:02d}"


# ------------------------------------------------------------------------ stima
def stima_tau(punti: list[Misura], env: float) -> TauStima | None:
    """
    Regressione di ln|T − env| contro il tempo: T(t) = env ± e^(a + b·(t − t_rif)), τ = −1/b.
    Usa solo i punti ad almeno SOGLIA_DELTA dall'ambiente e dalla stessa parte del primo.
    None se i punti utili sono meno di 2, la variazione è sotto MIN_VARIAZIONE o la
    temperatura non si avvicina all'ambiente.
    """
    if not punti:
        return None
    punti = sorted(punti, key=lambda m: m.t)
    segno = 1 if punti[0].temp > env else -1
    ok = [m for m in punti if (m.temp - env) * segno >= SOGLIA_DELTA]
    if len(ok) < 2 or abs(ok[0].temp - ok[-1].temp) < MIN_VARIAZIONE:
        return None
    ts = [m.t for m in ok]
    ys = [math.log((m.temp - env) * segno) for m in ok]
    n = len(ok)
    mt, my = sum(ts) / n, sum(ys) / n
    sxx = sum((t - mt) ** 2 for t in ts)
    if sxx == 0:
        return None
    b = sum((t - mt) * (y - my) for t, y in zip(ts, ys)) / sxx
    if b >= 0:
        return None
    t_rif = ts[0]
    stima = TauStima(tau=-1 / b, n=n, rmse=0.0, coppie=[], env=env, segno=segno,
                     a=my + b * (t_rif - mt), b=b, t_rif=t_rif)
    stima.rmse = math.sqrt(sum((m.temp - stima.temp(m.t)) ** 2 for m in ok) / n)
    for (t1, y1), (t2, y2) in zip(zip(ts, ys), zip(ts[1:], ys[1:])):
        if t2 > t1 and y2 < y1:
            stima.coppie.append((t2 - t1) / (y1 - y2))
    return stima


def _t_estremi(prima: list[Misura], ingresso: float | None,
               impasto_ora: float | None) -> tuple[float | None, float | None, list[str]]:
    """(T iniziale, T pre-frigo, avvisi) dai punti prima del frigo."""
    avvisi: list[str] = []
    if not prima:
        return None, None, avvisi
    if len(prima) >= 2:
        t_iniz, t_pre = prima[0], prima[-1]
    else:
        p = prima[0]
        vicino_a_frigo = (ingresso is not None and impasto_ora is not None
                          and abs(p.t - ingresso) < abs(p.t - impasto_ora))
        t_iniz, t_pre = (None, p) if vicino_a_frigo else (p, None)
    if t_iniz and impasto_ora is not None and t_iniz.t - impasto_ora > 1 / 3:
        avvisi.append(f"la prima misura è {60 * (t_iniz.t - impasto_ora):.0f} min dopo l'impasto: "
                      "la temperatura iniziale potrebbe essere sottostimata")
    return (t_iniz.temp if t_iniz else None), (t_pre.temp if t_pre else None), avvisi


def _punti_tau_frigo(frigo: list[Misura], prima: list[Misura],
                     ingresso: float | None) -> tuple[list[Misura], list[str]]:
    """Punti per τ in frigo: misure in frigo più, se vicina all'ingresso, l'ultima pre-frigo."""
    avvisi: list[str] = []
    punti = list(frigo)
    if ingresso is None:
        return punti, avvisi
    precedenti = [m for m in frigo if m.t < ingresso]
    if precedenti:
        avvisi.append(f"{len(precedenti)} misura/e in frigo precedono l'ingresso: ignorate")
        punti = [m for m in frigo if m.t >= ingresso]
    if prima:
        gap = ingresso - prima[-1].t
        if 0 <= gap <= GAP_INGRESSO_H:
            punti.append(Misura(ingresso, prima[-1].temp))
        else:
            avvisi.append("l'ultima misura pre-frigo è lontana dall'ingresso in frigo: "
                          "non usata per τ (resta come temperatura pre-frigo)")
    return punti, avvisi


def da_misure(misure: dict, t_amb: float, t_frigo: float, staglio_prima_frigo: bool,
              impasto_ora: float | None = None,
              peso_impasto_g: float | None = None) -> MisureModello:
    """Grandezze per il modello e report. Tutto vuoto se non ci sono misure.
    `peso_impasto_g` serve solo per il volume specifico (L/kg)."""
    righe_prima, righe_frigo = misure.get("prima", []), misure.get("frigo", [])
    righe_dopo = misure.get("dopo", [])
    prima = leggi_punti(righe_prima, "misure prima del frigo")
    frigo = leggi_punti(righe_frigo, "misure in frigo")
    dopo = leggi_punti(righe_dopo, "misure fuori frigo")
    volume = leggi_punti(righe_prima + righe_frigo + righe_dopo, "misure di volume",
                         "vol", "volume non valido")
    ing_d = misure.get("ingresso")
    ingresso = ore_da_dict(ing_d, "ingresso in frigo") if ing_d else None
    aria = [leggi_punti(r, n, "aria", "temperatura dell'aria non valida") for r, n in (
        (righe_prima, "misure prima del frigo"), (righe_frigo, "misure in frigo"),
        (righe_dopo, "misure fuori frigo"))]
    mm = MisureModello(prima=prima, frigo=frigo, dopo=dopo, ingresso=ingresso, volume=volume,
                       aria_prima=aria[0], aria_frigo=aria[1], aria_dopo=aria[2])
    temperature = bool(prima or frigo or dopo or ingresso is not None)
    if not (temperature or volume or any(aria)):
        return mm
    if not temperature:    # solo volume e/o temperatura dell'aria
        mm.righe = ["MISURE"] + _righe_aria(mm) + _righe_volume(mm, peso_impasto_g)
        return mm

    mm.t_iniziale, mm.t_pre_frigo, avvisi = _t_estremi(prima, ingresso, impasto_ora)
    punti_frigo, avvisi_frigo = _punti_tau_frigo(frigo, prima, ingresso)
    avvisi += avvisi_frigo
    mm.tau_frigo = stima_tau(punti_frigo, t_frigo)
    if frigo and mm.tau_frigo is None:
        avvisi.append("τ non calcolabile: servono almeno 2 punti in frigo (ingresso compreso), "
                      f"ad almeno {SOGLIA_DELTA:g} °C dalla temperatura del frigo e con un calo "
                      f"di almeno {MIN_VARIAZIONE:g} °C tra il primo e l'ultimo")
    if len(prima) >= 2:
        mm.tau_ambiente = stima_tau(prima, t_amb)
    if len(dopo) >= 2:
        mm.tau_dopo = stima_tau(dopo, t_amb)

    tf = mm.tau_frigo
    if tf:
        if staglio_prima_frigo:
            mm.tau_palline = tf.tau
        else:
            mm.tau_blocco = tf.tau
        if tf.coppie and max(tf.coppie) / min(tf.coppie) > TOLL_COPPIE:
            avvisi.append("i τ delle coppie di punti sono molto diversi: il raffreddamento non è "
                          "un'esponenziale semplice (il primo tratto è spesso più veloce)")
        if tf.rmse > RMSE_ALTO:
            avvisi.append(f"scarto medio {tf.rmse:.1f} °C: la curva descrive male i punti")
    if mm.tau_dopo and not staglio_prima_frigo:    # le palline non hanno altra misura
        mm.tau_palline = mm.tau_dopo.tau

    mm.righe = (_report(mm, t_frigo, staglio_prima_frigo, peso_impasto_g)
                + [f"  ! {a}" for a in avvisi])
    return mm


def _report(mm: MisureModello, t_frigo: float, staglio: bool,
            peso_impasto_g: float | None) -> list[str]:
    """Righe di testo del report delle misure (senza gli avvisi)."""
    r = ["MISURE DI TEMPERATURA"]
    if mm.prima:
        r.append(f"  Prima del frigo   : {_punti(len(mm.prima))}"
                 + (f"  (iniziale {mm.t_iniziale:.1f} °C)" if mm.t_iniziale is not None else "")
                 + (f"  (pre-frigo {mm.t_pre_frigo:.1f} °C)" if mm.t_pre_frigo is not None else ""))
    if mm.ingresso is not None:
        r.append(f"  Ingresso in frigo : {formatta_ora(mm.ingresso)}")
    if mm.frigo:
        r.append(f"  In frigo          : {_punti(len(mm.frigo))}")
    if mm.dopo:
        r.append(f"  Fuori frigo       : {_punti(len(mm.dopo))}")
    tf, oggetto = mm.tau_frigo, "palline" if staglio else "blocco"
    if tf:
        coppie = (f"; coppie {min(tf.coppie):.1f}-{max(tf.coppie):.1f} h" if tf.coppie else "")
        r.append(f"  τ {oggetto} in frigo ({t_frigo:g} °C): {tf.tau:.2f} h"
                 f"  [{tf.n} punti, scarto {tf.rmse:.2f} °C{coppie}]")
    else:
        r.append(f"  τ {oggetto} in frigo: non misurato (0)")
    if mm.tau_dopo:
        nota = ("  (solo confronto, il modello usa il τ delle palline ricavato in frigo)"
                if staglio else "  (usato per le palline nell'appretto)")
        r.append(f"  τ palline in appretto: {mm.tau_dopo.tau:.2f} h"
                 f"  [{mm.tau_dopo.n} punti, scarto {mm.tau_dopo.rmse:.2f} °C]{nota}")
    elif not staglio:
        r.append("  τ palline in appretto: non misurato (0)")
    if mm.tau_ambiente:
        r.append(f"  τ in ambiente da punti pre-frigo: {mm.tau_ambiente.tau:.2f} h"
                 "  (solo confronto, il modello usa un τ per oggetto)")
    return r + _righe_aria(mm) + _righe_volume(mm, peso_impasto_g)


def _righe_aria(mm: MisureModello) -> list[str]:
    """Riepilogo della temperatura dell'aria misurata, per fase."""
    r = []
    for nome, punti in (("prima del frigo", mm.aria_prima), ("in frigo", mm.aria_frigo),
                        ("fuori frigo", mm.aria_dopo)):
        if punti:
            valori = [m.temp for m in punti]
            intervallo = (f"{min(valori):g}" if min(valori) == max(valori)
                          else f"{min(valori):g}-{max(valori):g}")
            r.append(f"  Aria {nome:<15}: {_punti(len(punti))}, {intervallo} °C "
                     "(il modello usa queste temperature, interpolate, al posto di quella fissa)")
    return r


def _punti(n: int) -> str:
    """'1 punto' / 'N punti'."""
    return f"{n} punto" if n == 1 else f"{n} punti"


def _righe_volume(mm: MisureModello, peso_impasto_g: float | None) -> list[str]:
    """Riepilogo del volume: crescita, frazione di gas e volume specifico."""
    if not mm.volume:
        return []
    v0, v1 = mm.volume[0].temp, mm.volume[-1].temp
    r = [f"  Volume            : {_punti(len(mm.volume))}, da {v0:g} a {v1:g} L"
         + (f" ({100 * (v1 / v0 - 1):+.0f}%)" if v0 > 0 else "")]
    if v0 > 0 and v1 > 0 and len(mm.volume) >= 2:
        r.append(f"  Frazione di gas   : {100 * (1 - v0 / v1):.0f}% dell'ultimo volume "
                 "(assume il primo volume senza gas)")
    if peso_impasto_g and v1 > 0:
        r.append(f"  Volume specifico  : {v1 / (peso_impasto_g / 1000):.2f} L/kg di impasto "
                 "all'ultimo punto")
    picco = picco_volume(mm.volume)
    if picco:
        massimo, calo = picco
        r.append(f"  Picco di volume   : {massimo.temp:g} L a {formatta_ora(massimo.t)}")
        if calo >= CALO_DOPO_PICCO:
            r.append(f"  ! dopo il picco il volume cala del {100 * calo:.0f}%: possibile cedimento "
                     "della rete (la tenuta si legge qui, sulle tue misure)")
    return r


def picco_volume(volume: list[Misura]) -> tuple[Misura, float] | None:
    """
    (punto di volume massimo, calo massimo dopo il picco come frazione del picco).
    None con meno di 3 punti. Il calo è 0 se dopo il picco il volume non scende.
    """
    if len(volume) < 3:
        return None
    massimo = max(volume, key=lambda m: m.temp)
    dopo = [m.temp for m in volume if m.t > massimo.t]
    calo = (massimo.temp - min(dopo)) / massimo.temp if dopo and massimo.temp > 0 else 0.0
    return massimo, max(calo, 0.0)


# --------------------------------------------------------- volume e modello
def _liev_a(serie: list[tuple[float, float, float, float]], tempi: list[float],
            t_rel: float) -> float:
    """Lievitazione cumulata (h-eq) del modello all'ora `t_rel` dall'impasto (interpolata)."""
    i = bisect.bisect_left(tempi, t_rel)
    if i <= 0:
        return serie[0][2]
    if i >= len(serie):
        return serie[-1][2]
    (t0, _, l0, _), (t1, _, l1, _) = serie[i - 1], serie[i]
    return l0 + (l1 - l0) * (t_rel - t0) / (t1 - t0) if t1 > t0 else l1


def adatta_volume(volume: list[Misura], serie: list[tuple[float, float, float, float]],
                  t_impasto: float) -> AdattamentoVolume | None:
    """
    Regressione lineare del volume misurato sulla lievitazione cumulata del modello,
    V ≈ a + b·L(t). Non modifica nessun parametro del modello: serve a vedere se la forma
    temporale prevista regge. None con meno di MIN_PUNTI_VOLUME punti nel periodo simulato
    o se la lievitazione prevista varia meno di MIN_ESCURSIONE_LIEV tra i punti.
    """
    if not serie:
        return None
    tempi = [s[0] for s in serie]
    xs, ys = [], []
    for m in volume:
        t_rel = m.t - t_impasto
        if 0 <= t_rel <= tempi[-1]:
            xs.append(_liev_a(serie, tempi, t_rel))
            ys.append(m.temp)
    n = len(xs)
    if n < MIN_PUNTI_VOLUME:
        return None
    if max(xs) - min(xs) < MIN_ESCURSIONE_LIEV:
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    a = my - b * mx
    res = sum((y - (a + b * x)) ** 2 for x, y in zip(xs, ys))
    tot = sum((y - my) ** 2 for y in ys)
    return AdattamentoVolume(a=a, b=b, n=n, rmse=math.sqrt(res / n),
                             r2=1 - res / tot if tot > 0 else 1.0)


def righe_adattamento(ad: AdattamentoVolume, peso_impasto_g: float | None,
                      processo: dict | None = None) -> list[str]:
    """Report del confronto tra volume misurato e lievitazione del modello. Se `processo`
    (risultato di `simula_processo`) è dato, aggiunge il volume atteso a fine puntata, a inizio
    appretto e alla stesura secondo la retta: traduce gli obiettivi in h-eq in litri."""
    r = ["VOLUME E LIEVITAZIONE DEL MODELLO",
         f"  V ≈ {ad.a:.2f} L {'+' if ad.b >= 0 else '−'} {abs(ad.b):.3f} L/h-eq × lievitazione   "
         f"[{ad.n} punti, scarto {ad.rmse:.3f} L, R² {ad.r2:.2f}]"]
    if peso_impasto_g and ad.a > 0:
        r.append(f"  Densità dell'impasto senza gas: {peso_impasto_g / 1000 / ad.a:.2f} kg/L")
    if processo and ad.b > 0 and ad.a > 0:
        punti = (("fine puntata", processo["liev_punt"]),
                 ("inizio appretto", processo["liev_punt"] + processo["liev_frigo"]),
                 ("stesura", processo["liev_punt"] + processo["liev_frigo"] + processo["liev_appr"]))
        r.append("  Volume atteso secondo la retta: " + "; ".join(
            f"{nome} {ad.volume(liev):.2f} L ({100 * ad.b * liev / ad.a:+.0f}%)"
            for nome, liev in punti))
    if ad.b <= 0:
        r.append("  ! il volume non cresce con la lievitazione prevista dal modello")
    elif ad.r2 < R2_BASSO:
        r.append("  ! la forma temporale del modello spiega poco l'andamento del volume (R² basso): "
                 "possibili cause sono la CO₂ disciolta al freddo, la tenuta della rete, "
                 "errori di misura o un modello da rivedere")
    return r
