"""
GUI (tkinter) per il calcolo di ingredienti e tempistiche.

Al click su "Calcola" esegue prima la parte 1 (utils/ingredienti.py:
percentuali -> grammi) e poi la parte 2 (utils/pianificazione.py:
ingredienti + fattori -> tempistiche; non ancora disponibile per la biga).
Le librerie dell'interfaccia sono in gui_utils/ (campi, tooltip, testi dei
suggerimenti, stato salvato). Avvio: python gui.py
"""

import tkinter as tk
from tkinter import ttk

from gui_utils.barra_ingredienti import BarraIngredienti
from gui_utils.campi import Campi
from gui_utils.icona import imposta_icona
from gui_utils.stato import carica_stato, salva_stato
from gui_utils.timeline import Timeline
from utils.ingredienti import Ricetta, calcola_ingredienti, report_ingredienti
from utils.pianificazione import Parametri, pianifica, report_piano

R0, P0 = Ricetta(), Parametri()


class App(ttk.Frame):
    def __init__(self, root: tk.Tk) -> None:
        super().__init__(root, padding=8)
        self.root = root
        self.c = Campi()
        self.grid(sticky="nsew")
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)
        self.columnconfigure(2, weight=1)
        self.rowconfigure(0, weight=1)

        sx = ttk.Frame(self)
        sx.grid(row=0, column=0, sticky="n", padx=(0, 8))
        dx = ttk.Frame(self)
        dx.grid(row=0, column=1, sticky="n", padx=(0, 8))
        self._colonna_ricetta(sx)
        self._colonna_processo(dx)

        # colonna destra: barra ingredienti, timeline, log testuale
        dest = ttk.Frame(self)
        dest.grid(row=0, column=2, sticky="nsew")
        dest.columnconfigure(0, weight=1)
        dest.rowconfigure(2, weight=1)
        self.barra = BarraIngredienti(dest)
        self.barra.grid(row=0, column=0, sticky="ew")
        self.timeline = Timeline(dest)
        self.timeline.grid(row=1, column=0, sticky="ew", pady=(6, 6))
        self.out = tk.Text(dest, width=70, height=18, font=("Consolas", 10), wrap="none")
        self.out.grid(row=2, column=0, sticky="nsew")
        self.out.tag_configure("errore", foreground="#b00020")
        self.out.configure(state="disabled")

        carica_stato(self.c.vars)
        for chiave in ("bloccato", "tipo_ricetta"):
            self.c.vars[chiave].trace_add("write", lambda *_: self._aggiorna_stati())
        self._aggiorna_stati()
        root.bind("<Return>", lambda _e: self.calcola())
        root.protocol("WM_DELETE_WINDOW", self._chiudi)
        self.calcola()

    # ------------------------------------------------------------ costruzione
    def _colonna_ricetta(self, sx: ttk.Frame) -> None:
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
        c = self.c
        w_min, w_max = P0.flour_w if isinstance(P0.flour_w, tuple) else (P0.flour_w, None)
        f = c.gruppo(dx, "2) Ambiente e orari")
        r = c.num(f, 0, "temp_amb", "T ambiente (°C)", P0.temp_amb)
        r = c.num(f, r, "temp_frigo", "T frigo (°C)", P0.temp_frigo)
        r = c.num(f, r, "w_min", "W farina (min)", w_min)
        r = c.num(f, r, "w_max", "W farina (max, opz.)", w_max)
        r = c.ora(f, r, "impasto_ora", "Ora impasto G1", P0.impasto_ora)
        r = c.ora(f, r, "stesura_ora", "Ora stesura", P0.stesura_ora)
        r = c.num(f, r, "giorni_totali", "Giorni totali", P0.giorni_totali)
        c.spunta(f, "staglio", "Staglio prima del frigo", P0.staglio_prima_frigo
                 ).grid(row=r, column=0, columnspan=2, sticky="w")

        f = c.gruppo(dx, "3) Misure (vuoto = non misurato)")
        r = 0
        for chiave, etichetta, valore in [
                ("t_impasto_iniziale", "T impasto iniziale (°C)", P0.t_impasto_iniziale),
                ("t_impasto_pre_frigo", "T impasto pre-frigo (°C)", P0.t_impasto_pre_frigo),
                ("tau_blocco_h", "τ blocco (h)", P0.tau_blocco_h),
                ("tau_palline_h", "τ palline (h)", P0.tau_palline_h)]:
            r = c.num(f, r, chiave, etichetta, valore)

        f = c.gruppo(dx, "Limiti")
        r = c.ora(f, 0, "ora_min", "Ora impasto min", P0.ora_min)
        c.ora(f, r, "ora_max", "Ora impasto max", P0.ora_max)

        ttk.Button(dx, text="Calcola", command=self.calcola).pack(fill="x", pady=(8, 0))

    def _aggiorna_stati(self) -> None:
        bloccato = bool(self.c.vars["bloccato"].get())
        biga = self.c.vars["tipo_ricetta"].get() == "biga"
        self.c.abilita("ricetta", not bloccato)
        self.c.abilita("biga", not bloccato and biga)

    # ------------------------------------------------------------- lettura
    def _leggi_ricetta(self) -> Ricetta:
        n, v = self.c.n, self.c.vars
        return Ricetta(
            acqua=n("acqua") / 100, sale=n("sale") / 100, lievito=n("lievito") / 100,
            olio=n("olio") / 100, malto=n("malto") / 100,
            peso_panetto=n("peso_panetto"), n_panetti=int(n("n_panetti")),
            tipo_lievito=v["tipo_lievito"].get(),  # type: ignore[arg-type]
            tipo=v["tipo_ricetta"].get(),  # type: ignore[arg-type]
            biga_farina=n("biga_farina") / 100, biga_acqua=n("biga_acqua") / 100,
            biga_lievito=n("biga_lievito") / 100)

    def _leggi_parametri(self) -> Parametri:
        n, ora = self.c.n, self.c.ora_val
        w_min, w_max = n("w_min"), n("w_max", True)
        return Parametri(
            temp_amb=n("temp_amb"), temp_frigo=n("temp_frigo"),
            flour_w=w_min if w_max is None or w_max == w_min
            else (min(w_min, w_max), max(w_min, w_max)),
            impasto_ora=ora("impasto_ora"), stesura_ora=ora("stesura_ora"),
            giorni_totali=int(n("giorni_totali")),
            staglio_prima_frigo=bool(self.c.vars["staglio"].get()),
            t_impasto_iniziale=n("t_impasto_iniziale", True),
            t_impasto_pre_frigo=n("t_impasto_pre_frigo", True),
            tau_blocco_h=n("tau_blocco_h", True) or 0.0,
            tau_palline_h=n("tau_palline_h", True) or 0.0,
            ora_min=ora("ora_min"), ora_max=ora("ora_max"))

    # ------------------------------------------------------------- calcolo
    def calcola(self) -> None:
        salva_stato(self.c.vars)
        self.barra.mostra(None)
        self.timeline.vuoto()
        try:
            ingredienti = calcola_ingredienti(self._leggi_ricetta())    # parte 1
            self.barra.mostra(ingredienti)
            testo = report_ingredienti(ingredienti)
            if ingredienti.biga is not None:
                self.timeline.vuoto("Timeline non ancora disponibile per la biga")
                self._mostra(testo + "\n\nPianificazione per la ricetta con biga: "
                             "non ancora disponibile.", errore=False)
                return
            parametri = self._leggi_parametri()
            piano = pianifica(ingredienti, parametri)                   # parte 2
            if piano.errori:
                self.timeline.vuoto("Orari non realizzabili: vedi il log")
            else:
                self.timeline.mostra(piano, parametri.staglio_prima_frigo)
            self._mostra(testo + "\n\n" + report_piano(parametri, piano), errore=bool(piano.errori))
        except ZeroDivisionError:
            self._mostra("Errore: con lievito = 0 le fasi non terminano.", errore=True)
        except (ValueError, KeyError) as e:
            self._mostra(f"Errore: {e}", errore=True)

    def _mostra(self, testo: str, errore: bool) -> None:
        self.out.configure(state="normal")
        self.out.delete("1.0", "end")
        self.out.insert("end", testo, "errore" if errore else "")
        self.out.configure(state="disabled")

    def _chiudi(self) -> None:
        salva_stato(self.c.vars)
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    root.title("Pizza: ingredienti e tempistiche")
    imposta_icona(root)
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
