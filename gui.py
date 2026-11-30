"""
GUI (tkinter) per il calcolo di ingredienti e tempistiche.

Al click su "Calcola" esegue prima la parte 1 (utils/ingredienti.py:
percentuali -> grammi), poi elabora le misure di temperatura e volume
(utils/misure.py: T iniziale, T pre-frigo, τ, confronto del volume) e infine la
parte 2 (utils/pianificazione.py: ingredienti + fattori -> tempistiche; non ancora
disponibile per la biga). Le librerie dell'interfaccia sono in gui_utils/. Ogni
giorno di lavoro è una "prova" salvata in %APPDATA%\\pizza_recipes (vedi
gui_utils/archivio.py). Avvio: python gui.py
"""

import tkinter as tk
from dataclasses import replace
from datetime import date, timedelta
from tkinter import messagebox, ttk

from gui_utils import archivio
from gui_utils.aiuti import AIUTI
from gui_utils.barra_ingredienti import BarraIngredienti
from gui_utils.campi import Campi
from gui_utils.dialoghi import (
    CHIAVI_COSTANTI, CHIAVI_ESITO, definisci_costanti, definisci_esito, finestra_costanti,
    finestra_esito, finestra_limiti,
)
from gui_utils.elenco_prove import ElencoProve
from gui_utils.grafico_andamento import GraficoAndamento
from gui_utils.icona import imposta_icona
from gui_utils.misure_ui import PannelloMisure
from gui_utils.storico import Storico
from gui_utils.timeline import Timeline
from gui_utils.tooltip import Tooltip
from utils.esito import righe_esito
from utils.ingredienti import Ricetta, calcola_ingredienti, report_ingredienti
from utils.misure import (
    GIORNI_MAX, MisureModello, adatta_volume, da_misure, profilo_aria, righe_adattamento,
)
from utils.modello_fisico import Costanti, ProfiliAmbiente
from utils.versione import VERSIONE
from utils.pianificazione import (
    Intervalli, Parametri, pianifica, report_piano, report_sensibilita, sensibilita,
)

R0, P0 = Ricetta(), Parametri()

# Righe del log da evidenziare in rosso: titolo e voci di "NOTE" e avvisi sugli ingredienti
PREFISSI_NOTE = ("NOTE:", "  ! ", "!! ATTENZIONE")


class App(ttk.Frame):
    """Finestra principale: moduli a sinistra, grafici e log a destra."""

    def __init__(self, root: tk.Tk) -> None:
        """Costruisce l'interfaccia, ripristina la prova corrente e fa il primo calcolo."""
        super().__init__(root, padding=8)
        self.root = root
        self.c = Campi()
        self.prova = archivio.avvia()
        self.nota = tk.StringVar()
        self._applicando = False                  # True mentre si caricano i campi di una prova
        self._imp_prec: date | None = None        # giorno dell'impasto prima dell'ultima modifica
        self.grid(sticky="nsew")
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)
        self.columnconfigure(2, weight=1)
        self.rowconfigure(1, weight=1)

        self._menu()
        self._barra_prova()
        sx = ttk.Frame(self)
        sx.grid(row=1, column=0, sticky="n", padx=(0, 8))
        dx = ttk.Frame(self)
        dx.grid(row=1, column=1, sticky="n", padx=(0, 8))
        self._colonna_ricetta(sx)
        self._colonna_processo(dx)
        self._colonna_risultati()

        self._applica_prova(self.prova)
        for chiave in ("bloccato", "tipo_ricetta"):
            self.c.vars[chiave].trace_add("write", lambda *_: self._aggiorna_stati())
        self.c.vars["impasto_data"].trace_add("write", lambda *_: self._impasto_cambiato())
        self._aggiorna_stati()
        root.bind("<Return>", lambda _e: self.calcola())
        root.protocol("WM_DELETE_WINDOW", self._chiudi)
        self.calcola()

    # ------------------------------------------------------------ costruzione
    def _barra_prova(self) -> None:
        """Riga in alto: data della prova, nota e pulsanti "Nuova prova" e "Calcola"."""
        barra = ttk.Frame(self)
        barra.grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 8))
        self.lbl_prova = ttk.Label(barra, font=("Segoe UI", 10, "bold"))
        self.lbl_prova.pack(side="left")
        etichetta = ttk.Label(barra, text="Nota:")
        etichetta.pack(side="left", padx=(16, 4))
        campo = ttk.Entry(barra, textvariable=self.nota, width=40)
        campo.pack(side="left")
        for w in (etichetta, campo):
            Tooltip(w, AIUTI["nota_prova"])
        nuova = ttk.Button(barra, text="Nuova prova", command=self._nuova)
        nuova.pack(side="left", padx=(12, 0))
        Tooltip(nuova, AIUTI["nuova_prova"])
        calcola = ttk.Button(barra, text="Calcola", command=self.calcola)
        calcola.pack(side="left", padx=(8, 0))
        Tooltip(calcola, AIUTI["calcola"])

    def _menu(self) -> None:
        """Barra dei menu: Prova, Archivio, Impostazioni e Aiuto (informazioni e versione)."""
        barra = tk.Menu(self.root)
        prova = tk.Menu(barra, tearoff=False)
        prova.add_command(label="Nuova prova", command=self._nuova, accelerator="Ctrl+N")
        prova.add_command(label="Esito della prova…", command=self._esito)
        barra.add_cascade(label="Prova", menu=prova)
        archivio = tk.Menu(barra, tearoff=False)
        archivio.add_command(label="Storico (dettagli e grafici)…", command=self._storico)
        archivio.add_command(label="Elenco e pulizia delle prove…", command=self._elenco_prove)
        barra.add_cascade(label="Archivio", menu=archivio)
        impostazioni = tk.Menu(barra, tearoff=False)
        impostazioni.add_command(label="Costanti del modello…", command=self._costanti)
        impostazioni.add_command(label="Limiti orari impasto…", command=self._limiti)
        barra.add_cascade(label="Impostazioni", menu=impostazioni)
        aiuto = tk.Menu(barra, tearoff=False)
        aiuto.add_command(label="Informazioni…", command=self._informazioni)
        barra.add_cascade(label="Aiuto", menu=aiuto)
        self.root.configure(menu=barra)
        self.root.bind("<Control-n>", lambda _e: self._nuova())

    def _informazioni(self) -> None:
        """Mostra versione, scopo del programma e cartella dei dati."""
        messagebox.showinfo(
            "Informazioni",
            f"Pizza {VERSIONE}\n\n"
            "Pianificazione di impasto e tempi di lievitazione, con misure di temperatura e "
            "volume.\n\n"
            "I Q10 del modello sono stime e gli obiettivi di puntata e appretto sono "
            "convenzioni: il log mostra l'incertezza (vedi README).\n\n"
            f"Dati salvati in:\n{archivio.cartella()}",
            parent=self.root)

    def _costanti(self) -> None:
        """Apre la finestra delle costanti del modello (obiettivi, lievito di riferimento, Q10)."""
        finestra_costanti(self.root, self.c)

    def _esito(self) -> None:
        """Apre la finestra dell'esito della prova (misure sul cotto e punteggi)."""
        finestra_esito(self.root, self.c)

    def _limiti(self) -> None:
        """Apre la finestra dei limiti orari dell'impasto."""
        finestra_limiti(self.root, self.c, P0.ora_min, P0.ora_max)

    def _colonna_ricetta(self, sx: ttk.Frame) -> None:
        """Colonna sinistra: ricetta, biga e spunta "Blocca ingredienti"."""
        c = self.c
        f = c.gruppo(sx, "1) Ricetta (% sulla farina)")
        r = c.combo(f, 0, "tipo_ricetta", "Tipo ricetta", R0.tipo, ["diretto", "biga"], "ricetta")
        for chiave, etichetta, valore in [
                ("acqua", "Acqua %", R0.acqua * 100), ("sale", "Sale %", R0.sale * 100),
                ("lievito", "Lievito %", R0.lievito * 100), ("olio", "Olio %", R0.olio * 100),
                ("malto", "Malto %", R0.malto * 100),
                ("peso_panetto", "Peso panetto (g)", R0.peso_panetto),
                ("n_panetti", "N. panetti", R0.n_panetti)]:
            r = c.num(f, r, chiave, etichetta, valore, "ricetta")
        c.combo(f, r, "tipo_lievito", "Tipo lievito", R0.tipo_lievito, ["fresco", "secco"], "ricetta")

        f = c.gruppo(sx, "Biga")
        r = 0
        for chiave, etichetta, valore in [
                ("biga_farina", "Farina in biga %", R0.biga_farina * 100),
                ("biga_acqua", "Idratazione biga %", R0.biga_acqua * 100),
                ("biga_lievito", "Lievito biga %", R0.biga_lievito * 100)]:
            r = c.num(f, r, chiave, etichetta, valore, "biga")

        c.spunta(sx, "bloccato", "Blocca ingredienti", False).pack(anchor="w", pady=(2, 0))

    def _colonna_processo(self, dx: ttk.Frame) -> None:
        """Colonna centrale: ambiente e orari e pannello delle misure."""
        c = self.c
        w_min, w_max = P0.flour_w if isinstance(P0.flour_w, tuple) else (P0.flour_w, None)
        f = c.gruppo(dx, "2) Ambiente e orari")
        r = c.num(f, 0, "temp_amb", "T ambiente (°C)", P0.temp_amb)
        r = c.num(f, r, "temp_frigo", "T frigo (°C)", P0.temp_frigo)
        r = c.num(f, r, "w_min", "W farina (min)", w_min)
        r = c.num(f, r, "w_max", "W farina (max, opz.)", w_max)
        oggi = date.today()
        r = c.data_ora(f, r, "impasto_ora", "Impasto", P0.impasto_ora, "impasto_data", oggi)
        r = c.data_ora(f, r, "stesura_ora", "Stesura", P0.stesura_ora, "stesura_data",
                       oggi + timedelta(days=P0.giorni_totali - 1), self._data_g1)
        c.spunta(f, "staglio", "Staglio prima del frigo", P0.staglio_prima_frigo
                 ).grid(row=r, column=0, columnspan=2, sticky="w")

        self.misure = PannelloMisure(dx, self._salva, self._giorno_oggi, self._data_g1)
        self.misure.pack(fill="x", pady=(0, 6))

        # i limiti orari si modificano dal menu Impostazioni, ma restano nei dati salvati
        c.definisci_ora("ora_min", P0.ora_min)
        c.definisci_ora("ora_max", P0.ora_max)
        definisci_costanti(c)    # costanti del modello e esito: finestre aperte dai menu
        definisci_esito(c)


    def _colonna_risultati(self) -> None:
        """Colonna destra: barra ingredienti, schede dei grafici e log a capo automatico."""
        dest = ttk.Frame(self)
        dest.grid(row=1, column=2, sticky="nsew")
        dest.columnconfigure(0, weight=1)
        dest.rowconfigure(2, weight=1)
        self.barra = BarraIngredienti(dest)
        self.barra.grid(row=0, column=0, sticky="ew")
        self.schede = ttk.Notebook(dest)
        self.schede.grid(row=1, column=0, sticky="ew", pady=(6, 6))
        self.timeline = Timeline(self.schede)
        self.andamento = GraficoAndamento(self.schede)
        self.schede.add(self.timeline, text="Timeline")
        self.schede.add(self.andamento, text="Andamento: temperatura e volume")

        log = ttk.Frame(dest)
        log.grid(row=2, column=0, sticky="nsew")
        log.columnconfigure(0, weight=1)
        log.rowconfigure(0, weight=1)
        self.out = tk.Text(log, width=50, height=18, font=("Consolas", 10), wrap="word")
        self.out.grid(row=0, column=0, sticky="nsew")
        scorri = ttk.Scrollbar(log, orient="vertical", command=self.out.yview)
        scorri.grid(row=0, column=1, sticky="ns")
        self.out.configure(yscrollcommand=scorri.set, state="disabled")
        self.out.tag_configure("errore", foreground="#b00020")
        self.out.tag_configure("nota", foreground="#b00020")

    def _aggiorna_stati(self) -> None:
        """Abilita o disabilita i campi della ricetta (blocco) e della biga (tipo di ricetta)."""
        bloccato = bool(self.c.vars["bloccato"].get())
        biga = self.c.vars["tipo_ricetta"].get() == "biga"
        self.c.abilita("ricetta", not bloccato)
        self.c.abilita("biga", not bloccato and biga)

    # ---------------------------------------------------------------- prove
    def _leggi_data(self, chiave: str) -> date | None:
        """Data del campo `chiave`, o None se non è valida."""
        try:
            return self.c.data(chiave)
        except ValueError:
            return None

    def _data_g1(self) -> date:
        """Data del giorno 1 (il giorno dell'impasto); la data della prova se non è valida."""
        return self._leggi_data("impasto_data") or self.prova.data

    def _giorno_oggi(self) -> int:
        """Giorno (1 = giorno dell'impasto) da proporre per le nuove misure."""
        return max(1, min(7, (date.today() - self._data_g1()).days + 1))

    def _impasto_cambiato(self) -> None:
        """Quando si cambia il giorno dell'impasto sposta la stesura dello stesso numero di giorni."""
        nuova = self._leggi_data("impasto_data")
        stesura = self._leggi_data("stesura_data")
        if not self._applicando and nuova and self._imp_prec and stesura:
            spostata = stesura + (nuova - self._imp_prec)
            self.c.vars["stesura_data"].set(spostata.isoformat())
        self._imp_prec = nuova

    def _applica_prova(self, p: archivio.Prova) -> None:
        """Mostra nei campi i dati della prova `p`. Le prove salvate senza date (con i giorni
        totali) ricevono le date: impasto il giorno della prova, stesura dopo i giorni indicati."""
        self._applicando = True
        try:
            # costanti ed esito mancanti nella prova (prove più vecchie o nuove): valori iniziali
            self.c.ripristina([k for k in CHIAVI_COSTANTI + CHIAVI_ESITO if k not in p.vars])
            archivio.applica(p.vars, self.c.vars)
            if "impasto_data" not in p.vars:
                try:
                    giorni = int(float(str(p.vars.get("giorni_totali", P0.giorni_totali))
                                       .replace(",", ".")))
                except ValueError:
                    giorni = P0.giorni_totali
                self.c.vars["impasto_data"].set(p.data.isoformat())
                self.c.vars["stesura_data"].set(
                    (p.data + timedelta(days=max(giorni, 1) - 1)).isoformat())
            self.nota.set(p.nota)
            self.misure.set(p.misure)
            self.lbl_prova.configure(text=f"Prova del {p.etichetta(con_nota=False)}")
            self._aggiorna_stati()
        finally:
            self._applicando = False
        self._imp_prec = self._leggi_data("impasto_data")

    def _salva(self) -> None:
        """Scrive la prova corrente (campi, misure, nota) nell'archivio."""
        self.prova.vars = archivio.valori(self.c.vars)
        self.prova.misure = self.misure.get()
        self.prova.nota = self.nota.get()
        self.prova.versione = VERSIONE
        archivio.salva_prova(self.prova)

    def _nuova(self) -> None:
        """Salva la prova corrente e ne inizia una nuova: stesse impostazioni, senza misure,
        con l'impasto oggi e la stesura dopo lo stesso numero di giorni."""
        self._salva()
        valori = {k: v for k, v in archivio.valori(self.c.vars).items()
                  if not k.startswith("esito_")}     # l'esito appartiene alla prova vecchia
        impasto, stesura = self._leggi_data("impasto_data"), self._leggi_data("stesura_data")
        if impasto and stesura:
            oggi = date.today()
            valori["impasto_data"] = oggi.isoformat()
            valori["stesura_data"] = (oggi + (stesura - impasto)).isoformat()
        self.prova = archivio.nuova_prova(valori)
        self._applica_prova(self.prova)
        self.calcola()

    def _apri_prova(self, id_: str) -> None:
        """Salva la prova corrente e apre quella con id `id_` (dallo storico)."""
        self._salva()
        p = archivio.carica_prova(id_)
        if p is not None:
            self.prova = p
            self._applica_prova(p)
            self.calcola()

    def _elenco_prove(self) -> None:
        """Apre l'elenco delle prove, con selezione multipla ed eliminazione."""
        self._salva()
        ElencoProve(self.root, self.prova.id, self._apri_prova)

    def _storico(self) -> None:
        """Apre la finestra con le prove passate."""
        self._salva()
        Storico(self.root, self.prova.id, self._apri_prova)

    # ------------------------------------------------------------- lettura
    def _leggi_ricetta(self) -> Ricetta:
        """Ricetta dai campi (percentuali scritte in %, convertite in frazioni)."""
        n, v = self.c.n, self.c.vars
        return Ricetta(
            acqua=n("acqua") / 100, sale=n("sale") / 100, lievito=n("lievito") / 100,
            olio=n("olio") / 100, malto=n("malto") / 100,
            peso_panetto=n("peso_panetto"), n_panetti=int(n("n_panetti")),
            tipo_lievito=v["tipo_lievito"].get(),  # type: ignore[arg-type]
            tipo=v["tipo_ricetta"].get(),  # type: ignore[arg-type]
            biga_farina=n("biga_farina") / 100, biga_acqua=n("biga_acqua") / 100,
            biga_lievito=n("biga_lievito") / 100)

    def _leggi_costanti(self) -> tuple[Costanti, Intervalli]:
        """Costanti del modello e intervalli di incertezza dai campi (con controlli)."""
        n = self.c.n
        k = Costanti(q10_liev=n("q10_liev"), q10_matur=n("q10_matur"),
                     puntata_target=n("obiettivo_puntata"), appretto_target=n("obiettivo_appretto"),
                     y_rif=n("y_rif") / 100)
        iv = Intervalli(q10_liev=(n("q10_liev_min"), n("q10_liev_max")),
                        q10_matur=(n("q10_matur_min"), n("q10_matur_max")))
        if min(k.puntata_target, k.appretto_target, k.y_rif, k.q10_liev, k.q10_matur) <= 0:
            raise ValueError("obiettivi, lievito di riferimento e Q10 devono essere positivi")
        for nome, (basso, alto) in (("lievitazione", iv.q10_liev), ("maturazione", iv.q10_matur)):
            if not 0 < basso <= alto:
                raise ValueError(f"intervallo del Q10 della {nome}: serve 0 < min <= max")
        return k, iv

    def _leggi_parametri(self) -> Parametri:
        """Parametri del processo dai campi (senza le misure, che si aggiungono dopo)."""
        n, ora = self.c.n, self.c.ora_val
        w_min, w_max = n("w_min"), n("w_max", True)
        impasto_ora, stesura_ora = ora("impasto_ora"), ora("stesura_ora")
        giorni = (self.c.data("stesura_data") - self.c.data("impasto_data")).days + 1
        if giorni < 1 or (giorni - 1) * 24 + stesura_ora <= impasto_ora:
            raise ValueError("la stesura deve essere dopo l'impasto")
        if giorni > GIORNI_MAX:
            raise ValueError(f"il processo dura {giorni} giorni (massimo {GIORNI_MAX}): "
                             "controlla le date di impasto e stesura")
        return Parametri(
            temp_amb=n("temp_amb"), temp_frigo=n("temp_frigo"),
            flour_w=w_min if w_max is None or w_max == w_min
            else (min(w_min, w_max), max(w_min, w_max)),
            impasto_ora=impasto_ora, stesura_ora=stesura_ora, giorni_totali=giorni,
            staglio_prima_frigo=bool(self.c.vars["staglio"].get()),
            ora_min=ora("ora_min"), ora_max=ora("ora_max"))

    # ------------------------------------------------------------- calcolo
    def calcola(self) -> None:
        """Parte 1 (ingredienti), misure, parte 2 (tempistiche); aggiorna grafici e log."""
        self._salva()
        self.barra.mostra(None)
        self.timeline.vuoto()
        self.andamento.vuoto()
        self.misure.mostra_risultato("")
        try:
            ingredienti = calcola_ingredienti(self._leggi_ricetta())    # parte 1
            self.barra.mostra(ingredienti)
            sezioni = [report_ingredienti(ingredienti)]
            if ingredienti.biga is not None:
                self.timeline.vuoto("Timeline non ancora disponibile per la biga")
                self.andamento.vuoto("Andamento non ancora disponibile per la biga")
                sezioni.append("Pianificazione per la ricetta con biga: non ancora disponibile.")
                self._mostra("\n\n".join(sezioni), errore=False)
                return
            parametri = self._leggi_parametri()
            costanti, intervalli = self._leggi_costanti()
            mm = da_misure(self.misure.get(), parametri.temp_amb, parametri.temp_frigo,
                           parametri.staglio_prima_frigo, parametri.impasto_ora,
                           ingredienti.peso_impasto)
            self._mostra_tau(mm, parametri.staglio_prima_frigo)
            profili = ProfiliAmbiente(profilo_aria(mm.aria_prima), profilo_aria(mm.aria_frigo),
                                      profilo_aria(mm.aria_dopo))
            parametri = replace(parametri, t_impasto_iniziale=mm.t_iniziale,
                                t_impasto_pre_frigo=mm.t_pre_frigo,
                                tau_blocco_h=mm.tau_blocco, tau_palline_h=mm.tau_palline,
                                costanti=costanti, profili=profili)
            piano = pianifica(ingredienti, parametri)                   # parte 2
            adattamento, incertezza = None, []
            if piano.errori:
                self.timeline.vuoto("Orari non realizzabili: vedi il log")
                self.andamento.vuoto("Orari non realizzabili: vedi il log")
            else:
                adattamento = adatta_volume(mm.volume, piano.processo["serie"],
                                            piano.tempi["impasto"])
                incertezza = report_sensibilita(
                    piano, sensibilita(ingredienti, parametri, piano, intervalli), intervalli)
                self.timeline.mostra(piano, parametri.staglio_prima_frigo)
                self.andamento.mostra(piano, mm, parametri.temp_frigo, adattamento)
            if mm.righe:
                sezioni.append("\n".join(mm.righe))
            if adattamento:
                sezioni.append("\n".join(righe_adattamento(
                    adattamento, ingredienti.peso_impasto, piano.processo)))
            esito = righe_esito(archivio.valori(self.c.vars))
            if esito:
                sezioni.append("\n".join(esito))
            sezioni.append(report_piano(parametri, piano))
            if incertezza:
                sezioni.append("\n".join(incertezza))
            self._mostra("\n\n".join(sezioni), errore=bool(piano.errori))
        except ZeroDivisionError:
            self._mostra("Errore: con lievito = 0 le fasi non terminano.", errore=True)
        except (ValueError, KeyError) as e:
            self.misure.mostra_risultato(f"Errore: {e}", errore=True)
            self._mostra(f"Errore: {e}", errore=True)

    def _mostra_tau(self, mm: MisureModello, staglio: bool) -> None:
        """Riepilogo di τ e temperature misurate sotto le liste di punti."""
        oggetto = "palline" if staglio else "blocco"
        if mm.tau_frigo:
            testo = (f"τ {oggetto} = {mm.tau_frigo.tau:.2f} h  ({mm.tau_frigo.n} punti, "
                     f"scarto {mm.tau_frigo.rmse:.2f} °C)")
        elif mm.frigo:
            self.misure.mostra_risultato("τ non calcolabile: vedi il log", errore=True)
            return
        else:
            testo = "τ: nessuna misura in frigo (assunto 0)"
        extra = []
        if mm.tau_dopo and not staglio:
            extra.append(f"τ palline (appretto) {mm.tau_dopo.tau:.2f} h")
        if mm.t_iniziale is not None:
            extra.append(f"T iniziale {mm.t_iniziale:.1f} °C")
        if mm.t_pre_frigo is not None:
            extra.append(f"T pre-frigo {mm.t_pre_frigo:.1f} °C")
        self.misure.mostra_risultato(testo + ("\n" + ", ".join(extra) if extra else ""))

    def _mostra(self, testo: str, errore: bool) -> None:
        """Scrive il log: tutto rosso se `errore`, altrimenti solo note e avvisi in rosso."""
        self.out.configure(state="normal")
        self.out.delete("1.0", "end")
        self.out.insert("end", testo, "errore" if errore else "")
        if not errore:
            for i, riga in enumerate(testo.split("\n"), start=1):
                if riga.startswith(PREFISSI_NOTE):
                    self.out.tag_add("nota", f"{i}.0", f"{i}.end")
        self.out.configure(state="disabled")

    def _chiudi(self) -> None:
        """Salva la prova corrente e chiude la finestra."""
        self._salva()
        self.root.destroy()


def main() -> None:
    """Crea la finestra e avvia il ciclo degli eventi."""
    root = tk.Tk()
    root.title(f"Pizza {VERSIONE}: ingredienti e tempistiche")
    imposta_icona(root)
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
