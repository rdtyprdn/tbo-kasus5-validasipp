# Validator Pola Kalimat Bahasa Bali Berpredikat Frasa Preposisi (PP)

Tugas Kelompok 2 — Teori Bahasa dan Otomata (Kelas A / Semester 3)  
Kelompok 4 — Kasus 5 (Predikat PP)

Program ini memeriksa validitas struktur kalimat Bahasa Bali dengan predikat berupa Frasa Preposisi (PP) menggunakan pemodelan Context-Free Grammar (CFG), konversi Chomsky Normal Form (CNF), dan algoritma parsing CYK. Cakupan pola kalimat meliputi pola dasar `S–P` dan pola perluasan `S–P–Ket`.

---

## Anggota dan Peran

| Anggota | NIM | Peran utama |
|---|---|---|
| I Gusti Agung Gde Raditya Pradana (Gungde) | 2508561011 | Bab I–III; CFG dan leksikon; `grammar.py`, `grammar/` |
| Putu Alia Devi Junita Lestari (Alia) | 2508561009 | Bab IV 4.1–4.3; `cnf.py`; diagram arsitektur |
| I Putu Aditya Widiantara Putra (Adit) | 2508561006 | Bab IV 4.4–4.5; `cyk.py`, `patterns.py`, `tree.py`; tabel CYK manual |
| Visvani Bhavanti Jyothi | 2508561003 | Bab V; kurasi dataset 50 kalimat; `evaluate.py`; perhitungan metrik |
| Ni Luh Putu Tryas Swandewani (Tryas) | 2508561021 | Bab VI; `main.py` dan README; penggabungan laporan |

---

## Struktur Berkas

```text
.
├── grammar/
│   ├── cfg.json                 # Aturan produksi CFG asli (R01–R24)
│   └── lexicon.json             # Kamus leksikon (222 entri, 207 kata unik)
├── data/
│   ├── Dataset_Kelompok_TBO_Kasus5_5_Anggota.xlsx   # Dataset (sheet Kandidat_Evaluasi = 50 kalimat uji;
│   │                                                #   sheet Kandidat_Pengembangan = 97 kalimat pengembangan)
│   └── dataset_evaluasi_50_kalimat.csv              # Salinan CSV sheet Kandidat_Evaluasi
├── tests/
│   └── test_grammar.py          # Uji unit untuk grammar.py (pytest)
├── grammar.py                   # Pemuatan grammar, normalisasi, dan tokenisasi
├── cnf.py                       # Konversi CFG ke CNF dan audit spesifikasi CNF
├── cyk.py                       # Algoritma CYK (tabel segitiga & backpointer)
├── patterns.py                  # Identifikasi fungsi sintaksis (S, P, Ket)
├── tree.py                      # Rekonstruksi dan tampilan pohon sintaksis
├── evaluate.py                  # Confusion matrix, metrik, dan analisis kesalahan
├── preprocessing.py             # Pembantu pembersihan dan normalisasi teks (berdiri sendiri)
├── main.py                      # Antarmuka utama aplikasi (GUI Tkinter)
├── Evaluasi_TBO_Final.ipynb     # Notebook eksperimen dan pengujian lengkap
├── requirements.txt             # Daftar dependensi eksternal
├── .gitignore
└── README.md
```

---

## Cara Menjalankan

Prasyarat: Python 3.10 atau lebih baru.

```bash
# 1. (opsional) buat lingkungan virtual
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 2. pasang dependensi
pip install -r requirements.txt
```

### Aplikasi GUI (validator kalimat)

```bash
python main.py
```

`main.py` memakai Tkinter. Tkinter sudah termasuk pada Python untuk Windows dan macOS; pada Linux pasang dengan `sudo apt install python3-tk`. Masukkan kalimat Bahasa Bali, lalu aplikasi menampilkan status valid/tidak valid, pola (S–P atau S–P–Ket), tabel CYK, dan pohon sintaksis. Tab spesifikasi memperlihatkan aturan CFG, aturan CNF, dan ringkasan evaluasi.

### Pemeriksaan grammar dari terminal

```bash
python grammar.py                              # ringkasan validasi CFG + leksikon
python grammar.py --pretty                     # daftar aturan lengkap
python grammar.py --lookup di                  # kelas kata sebuah token
python grammar.py --tokenize "I meme di paon." # hasil tokenisasi
python -m pytest tests                         # uji unit grammar.py
```

### Notebook eksperimen

`Evaluasi_TBO_Final.ipynb` memuat dataset 50 kalimat, memanggil `cnf.py` dan `cyk.py`, lalu menghitung confusion matrix, metrik (accuracy, precision, recall, F1), identifikasi pola, dan waktu proses.

* **Lokal:** jalankan `jupyter notebook` dari folder repositori ini (agar `grammar/` dan `data/` terbaca), buka notebook, lalu `Run All`. Sel pertama mendeteksi mode lokal dan memakai berkas pada `grammar/` dan `data/`.
* **Google Colab:** unggah notebook ke Colab, jalankan sel pertama, lalu unggah `tree.py`, `patterns.py`, `cyk.py`, `cnf.py`, `grammar.py`, `evaluate.py`, `cfg.json`, `lexicon.json` (dari `grammar/`), dan `Dataset_Kelompok_TBO_Kasus5_5_Anggota.xlsx` (dari `data/`). Seluruh berkas diunggah ke folder yang sama (tanpa subfolder).

Berkas keluaran notebook (`Hasil_Eksperimen_TBO_Kasus5.xlsx`) dan hasil ekspor CNF (`grammar/cnf_output.json`, dibuat oleh `python cnf.py`) dibuat saat program dijalankan dan tidak disimpan di repositori (lihat `.gitignore`).

---

## Ringkasan Hasil (lihat laporan untuk rincian)

| Item | Nilai |
|---|---|
| Aturan CFG asli | 24 aturan (R01–R24), simbol awal `K` |
| Leksikon | 222 entri, 207 kata unik, 14 kelas kata |
| Dataset uji | 50 kalimat unik (25 positif, 25 negatif) |
| Confusion matrix | TP = 25, TN = 24, FP = 1 (NEG-08), FN = 0 |
| Accuracy / Precision / Recall / F1 | 98,00% / 96,15% / 100,00% / 98,04% |

Pengujian bersifat *in-sample* karena sebagian data uji turut menjadi sumber penyusunan grammar; hasilnya belum menggambarkan kinerja pada kalimat baru. Label dataset masih berstatus "perlu verifikasi kelompok" dan belum diverifikasi penutur ahli.

---

## Catatan Dataset

Sheet `Kandidat_Evaluasi` memuat kolom `id`, `kalimat_bali`, `terjemahan_indonesia`, `gold_valid` (1 = valid, 0 = tidak valid), `tipe_predikat_target`, `gold_pola`, `kategori_uji`, `alasan_label`, `sumber/status_validasi`, `anggota`, serta analisis fungsi dan kelas kata. Sebanyak 10 kalimat (POS-01, POS-02, POS-11, POS-12, POS-21, NEG-01, NEG-02, NEG-11, NEG-12, NEG-21) berstatus "Konstruksi berbantuan AI; ditinjau ulang oleh penyusun; perlu verifikasi kelompok."
