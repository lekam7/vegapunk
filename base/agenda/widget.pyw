"""Widget da desktop con l'agenda di Vegapunk (legge agenda.json, si aggiorna ogni minuto).
Prima volta: copia agenda.example.json in agenda.json nella stessa cartella.
Mostra oggi e i prossimi 3 giorni. Clic sul widget: si apre il calendario del mese con le cose in sospeso.
Trascina per spostarlo; tasto destro: Apri calendario / Aggiorna / Chiudi."""
import ctypes, datetime as dt, json, os, tkinter as tk
from tkinter import font as tkfont, ttk

QUI = os.path.dirname(os.path.abspath(__file__))
AGENDA, POS = os.path.join(QUI, 'agenda.json'), os.path.join(QUI, 'posizione.json')
BG, CARD, TXT, MUTED, ACCENT, LINE = '#1C1E24', '#23262E', '#E6E8EE', '#8A90A0', '#8FA6FF', '#2E323C'
SCURO, SCELTO, SPENTO, FERMA = '#14161B', '#30354A', '#555B6A', '#F0A35E'
AGENTI = {'vegapunk': ('#FF8A3D', 'Vegapunk'), 'organizzatore': ('#8FA6FF', 'Organizzatore'),
          'buggy': ('#6FD3A8', 'Buggy'), 'stratega': ('#B39DFF', 'Stratega'),
          'custode': ('#A8C97F', 'Custode'),
          'investimenti': ('#E8C547', 'Investimenti')}  # per un nuovo agente aggiungi qui: 'nome': ('#colore', 'Etichetta')
GIORNI = ['lun', 'mar', 'mer', 'gio', 'ven', 'sab', 'dom']
NOMI = ['Lunedì', 'Martedì', 'Mercoledì', 'Giovedì', 'Venerdì', 'Sabato', 'Domenica']
MESI = ['Gennaio', 'Febbraio', 'Marzo', 'Aprile', 'Maggio', 'Giugno', 'Luglio', 'Agosto',
        'Settembre', 'Ottobre', 'Novembre', 'Dicembre']
LARGH = 380
GIORNI_WIDGET = 4  # oggi + i prossimi 3


def carica():
    try:
        with open(AGENDA, encoding='utf-8') as f:
            return json.load(f), None
    except Exception as e:
        return {}, f'Agenda non leggibile: {type(e).__name__}'


def ricorrenti(a):
    """Divide le ricorrenti in: ogni giorno, in certi giorni della settimana, non piazzabili."""
    quot, sett, altre = [], [], []
    for r in a.get('ricorrenti', []):
        g = r.get('giorni')
        if g == 'tutti':
            quot.append(r)
        elif isinstance(g, str) and g in GIORNI:
            sett.append(dict(r, giorni=[g]))
        elif isinstance(g, list) and g and all(x in GIORNI for x in g):
            sett.append(r)
        else:
            altre.append(r)
    return quot, sett, altre


def voci_del_giorno(a, g, sett):
    """Eventi con quella data + ricorrenti settimanali di quel giorno: (titolo, agente, ora)."""
    v = [(r.get('titolo', ''), r.get('agente'), r.get('ora')) for r in sett if GIORNI[g.weekday()] in r['giorni']]
    v += [(e.get('titolo', ''), e.get('agente'), e.get('ora')) for e in a.get('eventi', [])
          if e.get('data') == g.isoformat()]
    v.sort(key=lambda x: x[2] or '99')
    return v


def area(s):
    return 'officina' if str(s.get('area', '')).lower() == 'officina' else 'vita'


def ferma_da(s):
    try:
        return (dt.date.today() - dt.date.fromisoformat(s.get('dal', ''))).days
    except Exception:
        return None


def ogni_giorno(quot):
    return 'Ogni giorno: ' + ' · '.join(
        f"{r.get('ora', '')} {r.get('titolo', '')[:1].lower() + r.get('titolo', '')[1:]}".strip() for r in quot)


def corto_px(t, fnt, px):
    """Accorcia il testo con '…' finche' non sta nella larghezza indicata (in pixel)."""
    if fnt.measure(t) <= px: return t
    while len(t) > 1 and fnt.measure(t + '…') > px:
        t = t[:-1]
    return t.rstrip() + '…'


class Widget(tk.Tk):
    def __init__(self):
        super().__init__()
        self.overrideredirect(True)
        self.configure(bg=BG, highlightthickness=1, highlightbackground=LINE)
        self.attributes('-alpha', 0.96)
        x, y = self.posizione()
        self.geometry(f'+{x}+{y}')
        self.menu = tk.Menu(self, tearoff=0, bg=CARD, fg=TXT, activebackground=ACCENT)
        self.menu.add_command(label='Apri calendario', command=self.apri_calendario)
        self.menu.add_command(label='Aggiorna', command=self.aggiorna)
        self.menu.add_command(label='Chiudi', command=self.destroy)
        self.bind('<Button-3>', lambda e: self.menu.tk_popup(e.x_root, e.y_root))
        # Clic = apre il calendario; trascinamento = sposta il widget (da qualunque punto)
        self.bind('<ButtonPress-1>', self.premi)
        self.bind('<B1-Motion>', self.trascina)
        self.bind('<ButtonRelease-1>', self.rilascia)
        self.corpo, self.cal, self._drag = None, None, None
        self.disegna()
        self.after(60_000, self.ciclo)

    def posizione(self):
        try:
            with open(POS) as f:
                p = json.load(f); return p['x'], p['y']
        except Exception:
            return self.winfo_screenwidth() - LARGH - 40, 40

    def salva_pos(self):
        try:
            with open(POS, 'w') as f:
                json.dump({'x': self.winfo_x(), 'y': self.winfo_y()}, f)
        except Exception:
            pass

    def premi(self, e):
        self._drag = (e.x_root - self.winfo_x(), e.y_root - self.winfo_y(), e.x_root, e.y_root, False)

    def trascina(self, e):
        if not self._drag: return
        dx, dy, x0, y0, mosso = self._drag
        if mosso or abs(e.x_root - x0) + abs(e.y_root - y0) > 5:
            self._drag = (dx, dy, x0, y0, True)
            self.geometry(f'+{e.x_root - dx}+{e.y_root - dy}')

    def rilascia(self, e):
        if not self._drag: return
        mosso = self._drag[4]; self._drag = None
        if mosso: self.salva_pos()
        else: self.apri_calendario()

    def apri_calendario(self):
        if self.cal is not None and self.cal.winfo_exists():
            self.cal.deiconify(); self.cal.lift(); self.cal.focus_force()
        else:
            self.cal = Calendario(self)

    def aggiorna(self):
        self.disegna()
        if self.cal is not None and self.cal.winfo_exists():
            self.cal.disegna()

    def ciclo(self):
        # All'accensione lo schermo puo' non essere ancora pronto (monitor spento): se non c'e' una
        # posizione scelta dall'utente, rimette il widget in alto a destra ogni minuto.
        if not os.path.exists(POS):
            x, y = self.posizione(); self.geometry(f'+{x}+{y}')
        try:
            self.aggiorna()
        finally:
            self.after(60_000, self.ciclo)

    def testo(self, parent, t, size=10, color=TXT, bold=False, **kw):
        return tk.Label(parent, text=t, bg=parent['bg'], fg=color, anchor='w', justify='left',
                        font=('Segoe UI', size, 'bold' if bold else 'normal'), wraplength=LARGH - 60, **kw)

    def voce(self, parent, titolo, agente, ora=None):
        riga = tk.Frame(parent, bg=parent['bg']); riga.pack(fill='x', pady=1)
        col, nome = AGENTI.get(agente, (MUTED, agente or ''))
        tk.Label(riga, text='●', bg=riga['bg'], fg=col, font=('Segoe UI', 9)).pack(side='left', anchor='n')
        if ora:
            self.testo(riga, ora, 9, MUTED).pack(side='left', anchor='n', padx=(2, 4))
        self.testo(riga, titolo, 10).pack(side='left', anchor='n', fill='x')

    def disegna(self):
        # Se le voci sono tante, ne mostra meno per giorno: mai piu' alto di meta' schermo.
        for maxv in (5, 3, 2, 1):
            self._disegna(maxv)
            self.update_idletasks()
            if self.winfo_reqheight() <= self.winfo_screenheight() // 2:
                break

    def _disegna(self, maxv):
        if self.corpo: self.corpo.destroy()
        a, err = carica()
        c = self.corpo = tk.Frame(self, bg=BG, width=LARGH); c.pack(fill='both')
        oggi = dt.date.today()
        bar = tk.Frame(c, bg=BG); bar.pack(fill='x', padx=14, pady=(12, 6))
        self.testo(bar, '🔬 Agenda di Vegapunk', 12, TXT, True).pack(side='left')
        self.testo(bar, f'{NOMI[oggi.weekday()]} {oggi:%d/%m}', 10, MUTED).pack(side='right')
        if err:
            self.testo(c, err, 10, '#FF6B6B').pack(fill='x', padx=14, pady=6); return
        quot, sett, _ = ricorrenti(a)
        if quot:
            self.testo(c, ogni_giorno(quot), 9, MUTED).pack(fill='x', padx=14, pady=(0, 6))
        box4 = tk.Frame(c, bg=CARD); box4.pack(fill='x', padx=10, pady=4)
        usati = set()
        for i in range(GIORNI_WIDGET):
            g = oggi + dt.timedelta(days=i)
            voci = voci_del_giorno(a, g, sett)
            mostra = voci if len(voci) <= maxv else voci[:maxv - 1]
            box = tk.Frame(box4, bg=CARD); box.pack(fill='x', padx=10, pady=(6 if i == 0 else 2, 2))
            nome = 'Oggi' if i == 0 else ('Domani' if i == 1 else NOMI[g.weekday()])
            self.testo(box, f'{nome} {g:%d/%m}', 9, ACCENT if i == 0 else MUTED, True).pack(fill='x')
            for v in mostra:
                self.voce(box, *v); usati.add(v[1])
            if len(voci) > len(mostra):
                self.testo(box, f'+{len(voci) - len(mostra)} altre', 9, MUTED).pack(fill='x', padx=(14, 0))
            if not voci and i == 0:
                self.testo(box, 'Niente in programma', 9, MUTED).pack(fill='x')
        tk.Frame(box4, bg=CARD, height=6).pack()
        sos = a.get('sospeso', [])
        nv = sum(area(s) == 'vita' for s in sos)
        riga = tk.Frame(c, bg=BG); riga.pack(fill='x', padx=14, pady=(10, 2))
        self.testo(riga, f'{len(sos)} in sospeso', 10, TXT, True).pack(side='left')
        self.testo(riga, f'Vita {nv} · Officina {len(sos) - nv}', 9, MUTED).pack(side='right')
        leg = tk.Frame(c, bg=BG); leg.pack(fill='x', padx=14, pady=(4, 2))
        for k, (col, nome) in AGENTI.items():
            if k in usati:
                tk.Label(leg, text=f'● {nome}', bg=BG, fg=col, font=('Segoe UI', 8)).pack(side='left', padx=(0, 8))
        self.testo(c, 'Clic per aprire il calendario', 8, SPENTO).pack(fill='x', padx=14, pady=(0, 10))


class Calendario(tk.Toplevel):
    """Finestra grande: mese a quadrettoni a sinistra, cose in sospeso a destra."""

    def __init__(self, widget):
        super().__init__(widget)
        self.w = widget
        self.title('Calendario di Vegapunk')
        self.configure(bg=BG)
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.W, self.H = min(1280, sw - 60), min(820, sh - 100)
        self.geometry(f'{self.W}x{self.H}+{max(0, (sw - self.W) // 2)}+{max(10, (sh - self.H) // 2 - 20)}')
        self.minsize(min(820, self.W), min(560, self.H))
        oggi = dt.date.today()
        self.mese, self.scelto = oggi.replace(day=1), oggi
        self.aperti = {'vita': True, 'officina': False}
        self.corpo, self.canvas, self._y = None, None, 0.0
        st = ttk.Style(self)
        try:
            st.theme_use('clam')
            st.configure('Scuro.Vertical.TScrollbar', background=LINE, troughcolor=BG, bordercolor=BG,
                         arrowcolor=MUTED, lightcolor=LINE, darkcolor=LINE)
        except Exception:
            pass
        self.bind('<Escape>', lambda e: self.chiudi())
        self.protocol('WM_DELETE_WINDOW', self.chiudi)
        self.barra_scura()
        self.disegna()
        self.lift(); self.focus_force()

    def barra_scura(self):
        try:  # barra del titolo scura di Windows (se non riesce, resta quella normale)
            self.update_idletasks()
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
            v = ctypes.c_int(1)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(v), ctypes.sizeof(v))
        except Exception:
            pass

    def chiudi(self):
        try: self.unbind_all('<MouseWheel>')
        except Exception: pass
        self.w.cal = None
        self.destroy()

    def testo(self, parent, t, size=10, color=TXT, bold=False, wrap=0, **kw):
        return tk.Label(parent, text=t, bg=parent['bg'], fg=color, anchor='w', justify='left',
                        font=('Segoe UI', size, 'bold' if bold else 'normal'), wraplength=wrap, **kw)

    def bottone(self, parent, t, cmd):
        b = tk.Label(parent, text=t, bg=CARD, fg=TXT, font=('Segoe UI', 10, 'bold'), padx=10, pady=3, cursor='hand2')
        b.bind('<Button-1>', lambda e: cmd())
        b.bind('<Enter>', lambda e: b.configure(bg=LINE)); b.bind('<Leave>', lambda e: b.configure(bg=CARD))
        return b

    def sposta(self, d):
        m = self.mese.month - 1 + d
        self.mese = dt.date(self.mese.year + m // 12, m % 12 + 1, 1); self.disegna()

    def vai_oggi(self):
        oggi = dt.date.today(); self.mese, self.scelto = oggi.replace(day=1), oggi; self.disegna()

    def scegli(self, g):
        self.scelto = g
        if (g.year, g.month) != (self.mese.year, self.mese.month):
            self.mese = g.replace(day=1)
        self.disegna()

    def apri_chiudi(self, gruppo):
        self.aperti[gruppo] = not self.aperti[gruppo]; self.disegna()

    def disegna(self):
        if self.canvas is not None:
            try: self._y = self.canvas.yview()[0]
            except Exception: pass
        if self.corpo: self.corpo.destroy()
        a, err = carica()
        c = self.corpo = tk.Frame(self, bg=BG); c.pack(fill='both', expand=True)
        if err:
            self.testo(c, err, 12, '#FF6B6B').pack(fill='x', padx=20, pady=20); return
        W, H = self.winfo_width(), self.winfo_height()
        if W < 200 or H < 200: W, H = self.W, self.H
        destra = min(440, W // 3)
        dx = tk.Frame(c, bg=BG, width=destra); dx.pack(side='right', fill='y', padx=(0, 14), pady=14)
        dx.pack_propagate(False)
        sx = tk.Frame(c, bg=BG); sx.pack(side='left', fill='both', expand=True, padx=14, pady=14)
        self.sinistra(sx, a, W - destra - 56)
        self.destra(dx, a, destra)

    def sinistra(self, sx, a, larg):
        quot, sett, altre = ricorrenti(a)
        oggi = dt.date.today()
        top = tk.Frame(sx, bg=BG); top.pack(fill='x')
        self.bottone(top, '◀', lambda: self.sposta(-1)).pack(side='left')
        self.testo(top, f'{MESI[self.mese.month - 1]} {self.mese.year}', 15, TXT, True).pack(side='left', padx=12)
        self.bottone(top, '▶', lambda: self.sposta(1)).pack(side='left')
        self.bottone(top, 'Oggi', self.vai_oggi).pack(side='left', padx=12)
        self.testo(top, 'Esc per chiudere', 8, SPENTO).pack(side='right')
        if quot:
            self.testo(sx, ogni_giorno(quot), 9, MUTED, wrap=larg).pack(fill='x', pady=(6, 0))
        # In basso: ricorrenti non piazzabili e dettaglio del giorno scelto (la griglia prende il resto)
        if altre:
            ab = tk.Frame(sx, bg=BG); ab.pack(side='bottom', fill='x', pady=(8, 0))
            self.testo(ab, 'Ricorrenti senza un giorno preciso', 9, MUTED, True).pack(fill='x')
            for r in altre:
                self.voce(ab, r.get('titolo', ''), r.get('agente'), r.get('ora'), larg - 40)
        det = tk.Frame(sx, bg=CARD, height=170); det.pack(side='bottom', fill='x', pady=(10, 0))
        det.pack_propagate(False)
        g = self.scelto
        self.testo(det, f'{NOMI[g.weekday()]} {g.day} {MESI[g.month - 1].lower()} {g.year}', 11,
                   ACCENT if g == oggi else TXT, True).pack(fill='x', padx=12, pady=(8, 4))
        voci = voci_del_giorno(a, g, sett)
        if not voci:
            self.testo(det, 'Niente in programma' + (' (oltre alle cose di ogni giorno)' if quot else ''),
                       9, MUTED).pack(fill='x', padx=12)
        for t, ag, ora in voci:
            self.voce(det, t, ag, ora, larg - 200, nome_agente=True)
        # Griglia del mese
        griglia = tk.Frame(sx, bg=BG); griglia.pack(fill='both', expand=True, pady=(8, 0))
        for j, n in enumerate(GIORNI):
            griglia.columnconfigure(j, weight=1, uniform='c')
            tk.Label(griglia, text=n.capitalize(), bg=BG, fg=MUTED if j < 5 else ACCENT,
                     font=('Segoe UI', 9, 'bold')).grid(row=0, column=j, pady=(0, 2))
        for r in range(1, 7):
            griglia.rowconfigure(r, weight=1, uniform='r')
        inizio = self.mese - dt.timedelta(days=self.mese.weekday())
        celle = []
        for k in range(42):
            g = inizio + dt.timedelta(days=k)
            nel = g.month == self.mese.month
            fondo = SCELTO if g == self.scelto else (CARD if nel else BG)
            cel = tk.Frame(griglia, bg=fondo, highlightthickness=2 if g == oggi else 1,
                           highlightbackground=ACCENT if g == oggi else LINE, cursor='hand2')
            cel.grid(row=1 + k // 7, column=k % 7, sticky='nsew', padx=1, pady=1)
            cel.pack_propagate(False)
            testa = tk.Frame(cel, bg=fondo); testa.pack(fill='x', padx=5, pady=(2, 0))
            tk.Label(testa, text=str(g.day), bg=fondo, fg=ACCENT if g == oggi else (TXT if nel else SPENTO),
                     font=('Segoe UI', 10, 'bold' if g == oggi else 'normal'), anchor='w').pack(side='left')
            celle.append((cel, testa, g, nel, fondo))
        # Misura le dimensioni vere dei quadrati: quante etichette ci stanno e quanto possono essere lunghe
        self.update_idletasks()
        fnt = tkfont.Font(self, family='Segoe UI', size=8)
        prova = tk.Label(griglia, text='Ag', font=fnt, padx=3); alt_et = prova.winfo_reqheight() + 2; prova.destroy()
        for cel, testa, g, nel, fondo in celle:
            max_et = max(1, (cel.winfo_height() - testa.winfo_reqheight() - 6) // alt_et)
            max_px = cel.winfo_width() - 22
            voci = voci_del_giorno(a, g, sett)
            mostra = voci[:max_et]
            for t, ag, ora in mostra:
                col = AGENTI.get(ag, (MUTED, ''))[0]
                tk.Label(cel, text=corto_px(t, fnt, max_px), bg=col if nel else SPENTO, fg=SCURO, font=fnt,
                         anchor='w', padx=3).pack(fill='x', padx=4, pady=1)
            if len(voci) > len(mostra):  # le voci che non ci stanno: "+N" accanto al numero del giorno
                tk.Label(testa, text=f'+{len(voci) - len(mostra)}', bg=fondo, fg=FERMA,
                         font=('Segoe UI', 9, 'bold')).pack(side='right')
            for w in [cel] + cel.winfo_children() + testa.winfo_children():
                w.bind('<Button-1>', lambda e, g=g: self.scegli(g))

    def voce(self, parent, titolo, agente, ora=None, wrap=400, nome_agente=False):
        riga = tk.Frame(parent, bg=parent['bg']); riga.pack(fill='x', padx=12, pady=1)
        col, nome = AGENTI.get(agente, (MUTED, agente or ''))
        tk.Label(riga, text='●', bg=riga['bg'], fg=col, font=('Segoe UI', 9)).pack(side='left', anchor='n')
        self.testo(riga, ora or '', 9, MUTED, width=6).pack(side='left', anchor='n', padx=(2, 4))
        if nome_agente and nome:
            self.testo(riga, nome, 9, col).pack(side='right', anchor='n')
        self.testo(riga, titolo, 10, wrap=wrap).pack(side='left', anchor='n', fill='x')

    def destra(self, dx, a, larg):
        sos = a.get('sospeso', [])
        self.testo(dx, f'In sospeso ({len(sos)})', 14, TXT, True).pack(fill='x', pady=(0, 6))
        zona = tk.Frame(dx, bg=BG); zona.pack(fill='both', expand=True)
        cv = self.canvas = tk.Canvas(zona, bg=BG, highlightthickness=0, bd=0)
        sb = ttk.Scrollbar(zona, orient='vertical', command=cv.yview, style='Scuro.Vertical.TScrollbar')
        cv.configure(yscrollcommand=sb.set)
        sb.pack(side='right', fill='y'); cv.pack(side='left', fill='both', expand=True)
        dentro = tk.Frame(cv, bg=BG)
        win = cv.create_window(0, 0, window=dentro, anchor='nw')
        dentro.bind('<Configure>', lambda e: cv.configure(scrollregion=cv.bbox('all')))
        cv.bind('<Configure>', lambda e: cv.itemconfigure(win, width=e.width))
        cv.bind('<Enter>', lambda e: self.bind_all('<MouseWheel>', self.rotella))
        cv.bind('<Leave>', lambda e: self.unbind_all('<MouseWheel>'))
        wrap = larg - 70
        for gruppo, titolo in (('vita', 'Vita'), ('officina', 'Officina')):
            voci = sorted((s for s in sos if area(s) == gruppo), key=lambda s: s.get('dal') or '9999')
            aperto = self.aperti[gruppo]
            tes = tk.Label(dentro, text=f"{'▾' if aperto else '▸'}  {titolo} ({len(voci)})", bg=CARD, fg=TXT,
                           font=('Segoe UI', 11, 'bold'), anchor='w', padx=10, pady=5, cursor='hand2')
            tes.pack(fill='x', pady=(0 if gruppo == 'vita' else 10, 4), padx=(0, 6))
            tes.bind('<Button-1>', lambda e, gr=gruppo: self.apri_chiudi(gr))
            if not aperto: continue
            for s in voci:
                col, nome = AGENTI.get(s.get('agente'), (MUTED, s.get('agente') or ''))
                riga = tk.Frame(dentro, bg=BG); riga.pack(fill='x', pady=3, padx=(4, 6))
                tk.Label(riga, text='●', bg=BG, fg=col, font=('Segoe UI', 9)).pack(side='left', anchor='n')
                testo = tk.Frame(riga, bg=BG); testo.pack(side='left', fill='x', expand=True, padx=(4, 0))
                self.testo(testo, s.get('titolo', ''), 10, wrap=wrap).pack(fill='x')
                n = ferma_da(s)
                if n is None: quando = ''
                elif n <= 0: quando = 'da oggi'
                else: quando = f"ferma da {n} giorn{'o' if n == 1 else 'i'}"
                info = ' · '.join(x for x in (quando, nome) if x)
                self.testo(testo, info, 8, FERMA if (n or 0) >= 14 else MUTED).pack(fill='x')
        self.update_idletasks()
        cv.configure(scrollregion=cv.bbox('all'))
        cv.yview_moveto(self._y)

    def rotella(self, e):
        try:
            box = self.canvas.bbox('all')
            if box and box[3] - box[1] > self.canvas.winfo_height():
                self.canvas.yview_scroll(int(-e.delta / 120), 'units')
        except Exception: pass


if __name__ == '__main__':
    Widget().mainloop()
