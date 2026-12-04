import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
from grammar import load_grammar
from cnf import cnf_convert, RuleCNF
from cyk import cyk_parse, get_diagnostics
from patterns import identify_pattern
from tree import reconstruct_tree, render_tree

# --- PALET WARNA KHAS BALI ---
BG_CREAM = "#FAF6F0"        # Krem Lontar (latar utama)
BG_WHITE = "#FFFFFF"        # Putih Bersih (kartu)
BALI_RED = "#8B1E1E"        # Merah Bata Pura
BALI_RED_HOVER = "#6B1414"  # Merah Marun Tua
BALI_GOLD = "#C59B27"       # Emas Prada
BALI_GOLD_SOFT = "#FDF6E3"  # Emas Lembut
BALI_DARK = "#1C1917"       # Hitam Arang Poleng
TEXT_MUTED = "#78716C"      # Abu Hangat
BORDER_CREAM = "#E7E0D5"    # Garis Batas


class FinalBaliValidatorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Validator Pola Kalimat Bahasa Bali — Kasus 5 (Predikat PP)")
        self.root.geometry("1060x760")
        self.root.minsize(940, 680)
        self.root.configure(bg=BG_CREAM)

        # Munculkan otomatis di depan saat dijalankan
        self.root.attributes("-topmost", True)
        self.root.after(200, lambda: self.root.attributes("-topmost", False))

        # Muat Grammar & CNF
        try:
            self.g = load_grammar()
            self.cnf_grammar = cnf_convert(self.g)
            existing_lex = {(r.lhs, r.rhs[0]) for r in self.cnf_grammar.lexical_rules}
            for word, classes in self.g.get_lexicon().items():
                for cls in classes:
                    if cls not in self.cnf_grammar.removed_unreachable and (cls, word) not in existing_lex:
                        self.cnf_grammar.lexical_rules.append(RuleCNF(cls, (word,), (), "lexical"))
                        existing_lex.add((cls, word))
        except Exception as e:
            messagebox.showerror("Error Memuat Grammar", f"Gagal memuat file CFG/Leksikon:\n{e}")
            root.destroy()
            return

        self._setup_styles()
        self._build_ui()

        # Mulai dalam keadaan kosong bersih dan kursor aktif di kotak input
        self.reset_tampilan()
        self.entry_kalimat.focus()

    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", font=("Segoe UI", 9), rowheight=25, background=BG_WHITE, fieldbackground=BG_WHITE, borderwidth=0)
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"), background="#EFE8DC", foreground=BALI_DARK, relief="flat")
        style.configure("TNotebook.Tab", font=("Segoe UI", 9, "bold"), padding=[12, 5])

    def _build_ui(self):
        # =====================================================================
        # 1. HEADER NUANSA BALI + TOMBOL POP-UP INFO CFG
        # =====================================================================
        header = tk.Frame(self.root, bg=BALI_RED, padx=24, pady=12)
        header.pack(fill="x")

        left_h = tk.Frame(header, bg=BALI_RED)
        left_h.pack(side="left")

        tk.Label(
            left_h, text="❖  VALIDATOR POLA KALIMAT BAHASA BALI (PREDIKAT PP)",
            font=("Segoe UI", 13, "bold"), bg=BALI_RED, fg="white"
        ).pack(anchor="w")
        tk.Label(
            left_h, text="Implementasi Context-Free Grammar (CFG), Chomsky Normal Form (CNF), dan Algoritma CYK",
            font=("Segoe UI", 9), bg=BALI_RED, fg="#FDE68A"
        ).pack(anchor="w", pady=(2, 0))

        right_box = tk.Frame(header, bg=BALI_RED)
        right_box.pack(side="right")

        # Tombol Pop-up Aturan CFG & Leksikon
        tk.Button(
            right_box, text="📜 Aturan CFG & Info", font=("Segoe UI", 9, "bold"),
            bg=BALI_GOLD, fg=BALI_DARK, activebackground="#D4AC38",
            relief="flat", padx=12, pady=6, cursor="hand2",
            command=self.buka_popup_info
        ).pack(side="left", padx=(0, 10))

        # Badge Kelompok
        tk.Label(
            right_box, text="Kelompok 4 • Kasus 5\nAkurasi: 98.00%",
            font=("Segoe UI", 8, "bold"), bg=BALI_RED_HOVER, fg=BALI_GOLD,
            padx=12, pady=5, justify="right"
        ).pack(side="left")

        tk.Frame(self.root, bg=BALI_GOLD, height=3).pack(fill="x")

        # =====================================================================
        # 2. CONTAINER UTAMA
        # =====================================================================
        main_box = tk.Frame(self.root, bg=BG_CREAM, padx=24, pady=12)
        main_box.pack(fill="both", expand=True)

        # --- KARTU INPUT KALIMAT ---
        input_card = tk.Frame(main_box, bg=BG_WHITE, highlightbackground=BORDER_CREAM, highlightthickness=1, padx=16, pady=11)
        input_card.pack(fill="x", pady=(0, 10))

        tk.Label(input_card, text="Masukkan Kalimat Bahasa Bali:", font=("Segoe UI", 9, "bold"), bg=BG_WHITE, fg=BALI_DARK).pack(anchor="w")

        row_entry = tk.Frame(input_card, bg=BG_WHITE)
        row_entry.pack(fill="x", pady=(5, 8))

        self.entry_kalimat = tk.Entry(
            row_entry, font=("Segoe UI", 11), bg="#FDFBF7", fg=BALI_DARK,
            relief="solid", bd=1
        )
        self.entry_kalimat.pack(side="left", fill="x", expand=True, ipady=5, padx=(0, 10))
        self.entry_kalimat.bind("<Return>", lambda e: self.proses_kalimat())

        tk.Button(
            row_entry, text="Validasi Kalimat", font=("Segoe UI", 9, "bold"),
            bg=BALI_RED, fg="white", activebackground=BALI_RED_HOVER, activeforeground="white",
            relief="flat", padx=18, pady=6, cursor="hand2", command=self.proses_kalimat
        ).pack(side="left", padx=(0, 6))

        tk.Button(
            row_entry, text="Reset Input", font=("Segoe UI", 9),
            bg="#EFE8DC", fg=BALI_DARK, activebackground="#E2D8C8",
            relief="flat", padx=12, pady=6, cursor="hand2", command=self.reset_tampilan
        ).pack(side="left")

        # Baris Contoh Cepat
        row_quick = tk.Frame(input_card, bg=BG_WHITE)
        row_quick.pack(fill="x")
        tk.Label(row_quick, text="Uji Cepat:", font=("Segoe UI", 8, "bold"), bg=BG_WHITE, fg=TEXT_MUTED).pack(side="left", padx=(0, 6))

        contoh_list = [
            ("✓ Valid (S–P)", "I meme di peken.", BALI_GOLD_SOFT, BALI_DARK),
            ("✓ Valid (S–P–Ket)", "I meme di paon jani.", BALI_GOLD_SOFT, BALI_DARK),
            ("✓ Valid (Kompleks)", "Baju barak ento di duur kasur", BALI_GOLD_SOFT, BALI_DARK),
            ("✗ Invalid (Tanpa NP)", "I Bapa di.", "#FEE2E2", "#991B1B"),
            ("✗ Invalid (Predikat VP)", "I Meme nyampat paon.", "#FEE2E2", "#991B1B"),
            ("⚠ Uji Kasus FP", "I bapa di abian umahe.", "#FEF3C7", "#92400E"),
        ]
        for label_btn, kal, bg_b, fg_b in contoh_list:
            tk.Button(
                row_quick, text=label_btn, font=("Segoe UI", 8),
                bg=bg_b, fg=fg_b, activebackground="#E7DEC8",
                relief="flat", padx=8, pady=3, cursor="hand2",
                command=lambda t=kal: self.isi_contoh(t)
            ).pack(side="left", padx=2)

        # --- BANNER STATUS HASIL VALIDASI ---
        self.status_banner = tk.Frame(main_box, bg="#EFE8DC", highlightbackground=BORDER_CREAM, highlightthickness=1, padx=16, pady=8)
        self.status_banner.pack(fill="x", pady=(0, 10))

        self.lbl_status = tk.Label(self.status_banner, text="STATUS: Menunggu input kalimat...", font=("Segoe UI", 10, "bold"), bg="#EFE8DC", fg=BALI_DARK)
        self.lbl_status.pack(anchor="w")

        self.lbl_meta = tk.Label(self.status_banner, text="Hasil Tokenisasi: -   |   Pola Sintaksis: -   |   Predikat: -", font=("Segoe UI", 9), bg="#EFE8DC", fg=TEXT_MUTED)
        self.lbl_meta.pack(anchor="w", pady=(2, 0))

        # --- AREA TENGAH BERDAMPINGAN (KIRI: POHON SINTAKSIS | KANAN: TABEL CYK) ---
        split_area = tk.Frame(main_box, bg=BG_CREAM)
        split_area.pack(fill="both", expand=True, pady=(0, 10))

        # Panel Kiri: Pohon Sintaksis (Latar Krem Lontar Terang & Teks Merah Marun)
        left_panel = tk.Frame(split_area, bg=BG_WHITE, highlightbackground=BORDER_CREAM, highlightthickness=1, padx=12, pady=8)
        left_panel.pack(side="left", fill="both", expand=True, padx=(0, 8))

        tk.Label(left_panel, text="🌳 Pohon Sintaksis (Parse Tree)", font=("Segoe UI", 9, "bold"), bg=BG_WHITE, fg=BALI_RED).pack(anchor="w", pady=(0, 4))
        self.txt_tree = scrolledtext.ScrolledText(
            left_panel, font=("Consolas", 10, "bold"), bg="#FDFBF7", fg=BALI_RED_HOVER,
            relief="solid", bd=1, padx=12, pady=8, width=42, height=11
        )
        self.txt_tree.pack(fill="both", expand=True)

        # Panel Kanan: Tabel Segitiga CYK
        right_panel = tk.Frame(split_area, bg=BG_WHITE, highlightbackground=BORDER_CREAM, highlightthickness=1, padx=12, pady=8)
        right_panel.pack(side="right", fill="both", expand=True, padx=(8, 0))

        tk.Label(right_panel, text="📊 Tabel Segitiga CYK (Bottom-Up)", font=("Segoe UI", 9, "bold"), bg=BG_WHITE, fg=BALI_RED).pack(anchor="w", pady=(0, 4))
        self.txt_cyk = scrolledtext.ScrolledText(
            right_panel, font=("Consolas", 9), bg="#FDFBF7", fg=BALI_DARK,
            relief="solid", bd=1, padx=10, pady=8, width=46, height=11
        )
        self.txt_cyk.pack(fill="both", expand=True)

        # --- PANEL BAWAH: DAFTAR KALIMAT YANG SUDAH DICEK & STATUSNYA ---
        history_card = tk.Frame(main_box, bg=BG_WHITE, highlightbackground=BORDER_CREAM, highlightthickness=1, padx=14, pady=8)
        history_card.pack(fill="x")

        hist_header = tk.Frame(history_card, bg=BG_WHITE)
        hist_header.pack(fill="x", pady=(0, 5))

        self.lbl_hist_title = tk.Label(
            hist_header, text="📋 Daftar Kalimat yang Sudah Dicek (0 Kalimat)",
            font=("Segoe UI", 9, "bold"), bg=BG_WHITE, fg=BALI_RED
        )
        self.lbl_hist_title.pack(side="left")

        tk.Label(
            hist_header, text="💡 Klik baris untuk memuat ulang hasil parsing",
            font=("Segoe UI", 8, "italic"), bg=BG_WHITE, fg=TEXT_MUTED
        ).pack(side="left", padx=(12, 0))

        tk.Button(
            hist_header, text="Hapus Riwayat", font=("Segoe UI", 8),
            bg="#FEE2E2", fg="#991B1B", activebackground="#FECACA",
            relief="flat", padx=10, pady=2, cursor="hand2", command=self.hapus_riwayat
        ).pack(side="right")

        cols = ("no", "kalimat", "pola", "predikat", "status")
        self.tree_history = ttk.Treeview(history_card, columns=cols, show="headings", height=4)
        self.tree_history.heading("no", text="No")
        self.tree_history.heading("kalimat", text="Kalimat yang Diuji")
        self.tree_history.heading("pola", text="Pola Sintaksis")
        self.tree_history.heading("predikat", text="Predikat")
        self.tree_history.heading("status", text="Status Validasi")

        self.tree_history.column("no", width=45, anchor="center")
        self.tree_history.column("kalimat", width=430, anchor="w")
        self.tree_history.column("pola", width=140, anchor="center")
        self.tree_history.column("predikat", width=110, anchor="center")
        self.tree_history.column("status", width=150, anchor="center")

        self.tree_history.tag_configure("valid_row", foreground="#15803D", background="#F0FDF4")
        self.tree_history.tag_configure("invalid_row", foreground="#B91C1C", background="#FEF2F2")

        scrollbar_hist = ttk.Scrollbar(history_card, orient="vertical", command=self.tree_history.yview)
        self.tree_history.configure(yscrollcommand=scrollbar_hist.set)

        self.tree_history.pack(side="left", fill="x", expand=True)
        scrollbar_hist.pack(side="right", fill="y")

        self.tree_history.bind("<<TreeviewSelect>>", self.pilih_dari_riwayat)

    # =========================================================================
    # POP-UP ATURAN CFG, LEKSIKON & METRIK EVALUASI
    # =========================================================================
    def buka_popup_info(self):
        win = tk.Toplevel(self.root)
        win.title("Spesifikasi Aturan CFG, CNF & Evaluasi — Kelompok 4")
        win.geometry("760x540")
        win.configure(bg=BG_CREAM)
        win.transient(self.root)

        hdr = tk.Frame(win, bg=BALI_RED, padx=18, pady=10)
        hdr.pack(fill="x")
        tk.Label(hdr, text="📜 SPESIFIKASI TATA BAHASA (CFG/CNF) & EVALUASI MODEL", font=("Segoe UI", 11, "bold"), bg=BALI_RED, fg="white").pack(anchor="w")

        nb = ttk.Notebook(win)
        nb.pack(fill="both", expand=True, padx=16, pady=12)

        # Tab 1: Aturan CFG & CNF
        t_cfg = tk.Frame(nb, bg=BG_WHITE, padx=10, pady=10)
        nb.add(t_cfg, text=" Aturan CFG & CNF ")
        txt_cfg = scrolledtext.ScrolledText(t_cfg, font=("Consolas", 9), bg="#FDFBF7", fg=BALI_DARK)
        txt_cfg.pack(fill="both", expand=True)
        txt_cfg.insert(tk.END, f"=== ATURAN PRODUKSI CFG ASLI ({len(self.g.get_rules())} ATURAN) ===\n")
        for r in self.g.get_rules():
            txt_cfg.insert(tk.END, f"  {r}\n")
        txt_cfg.insert(tk.END, f"\n=== ATURAN PRODUKSI CNF BINER ({len(self.cnf_grammar.binary_rules)} ATURAN) ===\n")
        for r in self.cnf_grammar.binary_rules:
            txt_cfg.insert(tk.END, f"  {r}\n")
        txt_cfg.configure(state="disabled")

        # Tab 2: Leksikon / Kamus Kata
        t_lex = tk.Frame(nb, bg=BG_WHITE, padx=10, pady=10)
        nb.add(t_lex, text=" Kamus Leksikon ")
        txt_lex = scrolledtext.ScrolledText(t_lex, font=("Consolas", 9), bg="#FDFBF7", fg=BALI_DARK)
        txt_lex.pack(fill="both", expand=True)
        lex = self.g.get_lexicon()
        txt_lex.insert(tk.END, f"=== DAFTAR ENTRI LEKSIKON BAHASA BALI ({len(lex)} KATA) ===\n\n")
        for word, classes in sorted(lex.items()):
            txt_lex.insert(tk.END, f"  {word:<22} -> {', '.join(classes)}\n")
        txt_lex.configure(state="disabled")

        # Tab 3: Hasil Evaluasi Kelompok
        t_eval = tk.Frame(nb, bg=BG_WHITE, padx=16, pady=16)
        nb.add(t_eval, text=" Hasil Evaluasi (98%) ")
        info = self.g.summary_dict()
        eval_text = (
            f"RINGKASAN SPESIFIKASI & EVALUASI KELOMPOK 4 (KASUS 5: PREDIKAT PP)\n"
            f"==================================================================\n\n"
            f"1. Statistik Tata Bahasa:\n"
            f"   • Simbol Awal (Start Symbol) : {info['start_symbol']}\n"
            f"   • Aturan CFG Asli            : {info['n_rules']} aturan\n"
            f"   • Produksi CNF Biner (A→BC)  : {len(self.cnf_grammar.binary_rules)} aturan\n"
            f"   • Produksi CNF Leksikal (A→a): {len(self.cnf_grammar.lexical_rules)} aturan\n"
            f"   • Total Bentuk Kata Leksikon : {info['n_lexicon_forms']} kata\n\n"
            f"2. Hasil Pengujian Dataset (50 Kalimat: 25 Valid, 25 Invalid):\n"
            f"   • True Positive (TP)  : 25 kalimat\n"
            f"   • True Negative (TN)  : 24 kalimat\n"
            f"   • False Positive (FP) : 1 kalimat (NEG-08: 'I bapa di abian umahe.')\n"
            f"   • False Negative (FN) : 0 kalimat\n\n"
            f"3. Metrik Performa:\n"
            f"   • Accuracy  : 98.00%\n"
            f"   • Precision : 96.15%\n"
            f"   • Recall    : 100.00%\n"
            f"   • F1-Score  : 98.04%\n"
        )
        tk.Label(t_eval, text=eval_text, font=("Consolas", 9), bg=BG_WHITE, fg=BALI_DARK, justify="left", anchor="nw").pack(fill="both", expand=True)

    # =========================================================================
    # LOGIKA PEMROSESAN KALIMAT
    # =========================================================================
    def isi_contoh(self, teks):
        self.entry_kalimat.delete(0, tk.END)
        self.entry_kalimat.insert(0, teks)
        self.proses_kalimat()

    def reset_tampilan(self):
        self.entry_kalimat.delete(0, tk.END)
        self.status_banner.configure(bg="#EFE8DC", highlightbackground=BORDER_CREAM)
        self.lbl_status.configure(text="STATUS: Menunggu input kalimat...", bg="#EFE8DC", fg=BALI_DARK)
        self.lbl_meta.configure(text="Hasil Tokenisasi: -   |   Pola Sintaksis: -   |   Predikat: -", bg="#EFE8DC", fg=TEXT_MUTED)
        self.txt_tree.delete("1.0", tk.END)
        self.txt_cyk.delete("1.0", tk.END)
        self.entry_kalimat.focus()

    def hapus_riwayat(self):
        for item in self.tree_history.get_children():
            self.tree_history.delete(item)
        self.lbl_hist_title.configure(text="📋 Daftar Kalimat yang Sudah Dicek (0 Kalimat)")

    def pilih_dari_riwayat(self, event):
        selected = self.tree_history.selection()
        if not selected:
            return
        values = self.tree_history.item(selected[0], "values")
        if values and len(values) >= 2:
            kalimat_pilih = values[1]
            self.entry_kalimat.delete(0, tk.END)
            self.entry_kalimat.insert(0, kalimat_pilih)
            self.proses_kalimat(catat_riwayat=False)

    def proses_kalimat(self, catat_riwayat=True):
        kalimat = self.entry_kalimat.get().strip()
        if not kalimat:
            messagebox.showwarning("Input Kosong", "Silakan masukkan kalimat Bahasa Bali terlebih dahulu.")
            return

        raw_tokens = self.g.tokenize(kalimat)
        if not raw_tokens:
            return
        tokens = [t.casefold() for t in raw_tokens]
        token_bersih = "  •  ".join(tokens)

        accepted, chart, backpointers = cyk_parse(tokens, self.cnf_grammar)

        self.txt_tree.delete("1.0", tk.END)
        self.txt_cyk.delete("1.0", tk.END)

        if accepted:
            pohon = reconstruct_tree(
                backpointers,
                self.cnf_grammar.start_symbol,
                (0, len(tokens) - 1),
                tokens,
                metadata={"introduced_symbols": self.cnf_grammar.introduced_symbols},
            )
            pola = identify_pattern(pohon)
            pola_str = pola["pattern_string"]
            pred_str = pola["predicate_category"]
            status_str = "VALID ✓"
            tag_row = "valid_row"

            self.status_banner.configure(bg="#DCFCE7", highlightbackground="#86EFAC")
            self.lbl_status.configure(text="STATUS: VALID ✓  (Kalimat diterima oleh Grammar Kasus 5 - PP)", bg="#DCFCE7", fg="#166534")
            self.lbl_meta.configure(
                text=f"Tokenisasi ({len(tokens)} kata):  {token_bersih}    |    Pola: {pola_str}    |    Predikat: {pred_str}",
                bg="#DCFCE7", fg="#15803D"
            )
            self.txt_tree.insert(tk.END, render_tree(pohon))
        else:
            alasan = get_diagnostics(tokens, chart, start_symbol=self.cnf_grammar.start_symbol)
            pola_str = "-"
            pred_str = "-"
            status_str = "INVALID ✗"
            tag_row = "invalid_row"

            self.status_banner.configure(bg="#FEE2E2", highlightbackground="#FCA5A5")
            self.lbl_status.configure(text="STATUS: INVALID ✗  (Kalimat ditolak oleh Grammar)", bg="#FEE2E2", fg="#991B1B")
            self.lbl_meta.configure(
                text=f"Tokenisasi ({len(tokens)} kata):  {token_bersih}    |    Alasan: {alasan}",
                bg="#FEE2E2", fg="#B91C1C"
            )
            self.txt_tree.insert(tk.END, f"[Pohon Sintaksis tidak terbentuk]\n\nDiagnostik Penolakan:\n{alasan}")

        # Tambahkan ke daftar riwayat di bagian bawah
        if catat_riwayat:
            urutan = len(self.tree_history.get_children()) + 1
            self.tree_history.insert(
                "", 0,
                values=(urutan, kalimat, pola_str, pred_str, status_str),
                tags=(tag_row,)
            )
            total_cek = len(self.tree_history.get_children())
            valid_count = sum(1 for item in self.tree_history.get_children() if self.tree_history.item(item, "values")[4] == "VALID ✓")
            invalid_count = total_cek - valid_count
            self.lbl_hist_title.configure(
                text=f"📋 Daftar Kalimat yang Sudah Dicek ({total_cek} Kalimat  •  {valid_count} Valid, {invalid_count} Invalid)"
            )

        # Tampilkan Tabel Segitiga CYK
        n = len(tokens)
        header_tok = " | ".join(f"[{i+1}] {tok}" for i, tok in enumerate(tokens))
        self.txt_cyk.insert(tk.END, f"Token : {header_tok}\n")
        self.txt_cyk.insert(tk.END, "-" * 58 + "\n\n")
        for span_len in range(n, 0, -1):
            baris_str = f"Span {span_len} : "
            sel_list = []
            for i in range(n - span_len + 1):
                j = i + span_len - 1
                isi = ", ".join(sorted(chart[i][j])) if chart[i][j] else "∅"
                sel_list.append(f"({i+1},{j+1}):{{{isi}}}")
            self.txt_cyk.insert(tk.END, baris_str + "  ".join(sel_list) + "\n")


if __name__ == "__main__":
    root = tk.Tk()
    app = FinalBaliValidatorApp(root)
    root.mainloop()