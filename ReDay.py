"""
reDay - Digital Menstrual Assistant
Tugas Proyek Pemrograman Dasar 2026

- GUI            : Tkinter (beranda, kalender 4 fase, catat, insight, Pengaturan)
- Pengolahan file: reday.json (profil, riwayat haid, catatan harian + mood)
- Class          : Siklus, Penyimpanan, ReDay
- Kondisi        : penentuan fase, pengingat, deteksi terlambat haid, validasi
- Pengulangan    : kalender, grafik, checklist, streak, statistik
"""

import calendar
import json
import os
import statistics
import tkinter as tk
from collections import Counter
from datetime import date, timedelta
from tkinter import messagebox

FILE_DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reday.json")
BG, KARTU, PINK, UNGU = "#E0B0FF", "#ffffff", "#9617D1", "#9617D1"
TEKS, ABU, MERAH, ORANYE = "#737577", "#737577", "#737577", "#737577"
BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
         "Agustus", "September", "Oktober", "November", "Desember"]
HARI = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]
GEJALA = ["Kram perut", "Sakit kepala", "Lelah", "Jerawat", "Mood swing", "Kembung", "Mual", "Nyeri otot"]
MOOD = [("😊", "Senang"), ("😐", "Biasa"), ("😢", "Sedih"), ("😡", "Kesal"), ("😴", "Lelah")]

# 4 fase siklus: nama, emoji, warna, kondisi tubuh, saran nutrisi & belajar
FASE = {
    "haid": ("Menstruasi", "🩸", "#E30B5D",
             "Lapisan rahim luruh; energi cenderung rendah dan kram bisa muncul."),
    "folikuler": ("Folikuler", "🌱", "#FFFF00",
                  "Energi dan mood naik perlahan, tubuh bersiap melepas sel telur."),
    "ovulasi": ("Ovulasi", "✨", "#57FEFF",
                "Puncak energi dan percaya diri; masa paling subur."),
    "luteal": ("Luteal", "🍂", "#FF6700",
               "Energi menurun perlahan; mood dan nafsu makan bisa berubah (PMS)."),
}

# makanan per mood: alasan singkat + daftar (menu, kandungan gizi)
MAKANAN = {
    "😊": {"alasan": "Pertahankan energi stabil dengan makanan seimbang.",
           "menu": [("Nasi merah, ayam panggang, tumis sayur", "karbohidrat kompleks, protein, serat"),
                    ("Salad buah dengan yogurt", "vitamin C, probiotik"),
                    ("Smoothie pisang dan oat", "kalium, serat")]},
    "😐": {"alasan": "Dorong semangat dengan omega-3 dan serat.",
           "menu": [("Ikan bakar dan brokoli", "omega-3, vitamin D"),
                    ("Oatmeal dengan almond", "serat, magnesium"),
                    ("Telur rebus dan alpukat", "protein, lemak sehat")]},
    "😢": {"alasan": "Makanan kaya triptofan, folat, dan magnesium dapat membantu mendukung mood.",
           "menu": [("Pisang dan segenggam almond", "triptofan, vitamin B6, magnesium"),
                    ("Sup bayam dengan tempe", "folat, zat besi, protein"),
                    ("Bubur oat hangat dengan madu", "karbohidrat kompleks, serat")]},
    "😡": {"alasan": "Pilih makanan menenangkan; batasi kafein dan gula berlebih.",
           "menu": [("Yogurt dengan buah beri", "probiotik, antioksidan"),
                    ("Roti gandum dan alpukat", "serat, lemak sehat, magnesium"),
                    ("Teh herbal hangat dan biskuit gandum", "bebas kafein, serat")]},
    "😴": {"alasan": "Atasi lelah dengan zat besi, protein, dan cairan yang cukup.",
           "menu": [("Nasi merah, daging tanpa lemak, bayam", "zat besi, protein"),
                    ("Telur, roti gandum, dan jeruk", "protein, vitamin C (membantu serap zat besi)"),
                    ("Kacang-kacangan dan air kelapa", "magnesium, elektrolit")]},
}


def format_tanggal(d):
    return f"{d.day} {BULAN[d.month - 1]} {d.year}"


# ======================= CLASS =======================
class Siklus:
    """Perhitungan fase, prediksi haid, dan deteksi keterlambatan."""

    def __init__(self, riwayat, panjang_default, durasi, hari_ini):
        self.riwayat = sorted(riwayat)
        self.durasi = durasi
        self.hari_ini = hari_ini
        self.selisih = []
        for a, b in zip(self.riwayat, self.riwayat[1:]):
            if 21 <= (b - a).days <= 45:
                self.selisih.append((b - a).days)
        self.panjang = panjang_default
        self.telat = 0
        if len(self.riwayat) > 0:
            self.telat = max(0, (hari_ini - self.prediksi()).days)

    def prediksi(self):
        return self.riwayat[-1] + timedelta(days=self.panjang)

    def awal_siklus(self, tgl):
        if len(self.riwayat) == 0 or tgl < self.riwayat[0]:
            return None
        awal = [d for d in self.riwayat if d <= tgl][-1]
        if awal == self.riwayat[-1]:
            if self.telat > 0:                   # haid belum datang: masa depan belum bisa diprediksi
                if tgl > self.hari_ini:
                    return None
            else:                                # proyeksi siklus-siklus berikutnya
                awal += timedelta(days=((tgl - awal).days // self.panjang) * self.panjang)
        return awal

    def hari_ke(self, tgl):
        awal = self.awal_siklus(tgl)
        return None if awal is None else (tgl - awal).days + 1

    def fase(self, tgl):
        h = self.hari_ke(tgl)
        if h is None:
            return None
        ov = self.panjang - 14
        if h <= self.durasi:
            return "haid"
        if h < ov - 1:
            return "folikuler"
        if h <= ov + 1:
            return "ovulasi"
        return "luteal"

    def rentang(self, awal):
        """Tanggal mulai-akhir tiap fase pada satu siklus yang dimulai pada 'awal'."""
        ov = self.panjang - 14
        batas = [("haid", 1, self.durasi), ("folikuler", self.durasi + 1, ov - 2),
                 ("ovulasi", ov - 1, ov + 1), ("luteal", ov + 2, self.panjang)]
        hasil = []
        for kunci, a, b in batas:
            hasil.append((kunci, awal + timedelta(days=a - 1), awal + timedelta(days=b - 1)))
        return hasil

    def variasi(self):
        if len(self.selisih) < 2:
            return None
        return statistics.pstdev(self.selisih)


class Penyimpanan:
    def muat(self):
        if os.path.exists(FILE_DATA):
            try:
                with open(FILE_DATA, "r", encoding="utf-8") as f:
                    return json.load(f)
            except json.JSONDecodeError:
                pass
        return {"profil": {"nama": "", "panjang": 28, "durasi": 5}, "haid": [], "catatan": {}}
        
    def simpan(self, data):
        with open(FILE_DATA, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)


# ======================= GUI =======================
class ReDay(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("reDay - Digital Menstrual Assistant")
        self.geometry("430x540")
        self.configure(bg=BG)
        self.resizable(True, True)
        self.db = Penyimpanan()
        self.data = self.db.muat()
        self.hari_ini = date.today()
        self.dipilih = self.hari_ini
        self.bulan = (self.hari_ini.year, self.hari_ini.month)
        self.jendela_kal = None
        self.bulan_popup = self.bulan

        self.nav = tk.Frame(self, bg=KARTU)
        self.nav.pack(side="bottom", fill="x")
        self.isi = tk.Frame(self, bg=BG)
        self.isi.pack(fill="both", expand=True)
        menu = [("🏠\nBeranda", self.beranda), ("📅\nKalender", self.kalender),
                ("✍️\nCatat", self.buka_catat), ("📊\nInsight", self.insight), ("⚙️\nPengaturan", self.atur)]
        for teks, fungsi in menu:
            tk.Button(self.nav, text=teks, command=fungsi, bg=KARTU, fg=PINK, relief="flat",
                      font=("Segoe UI Black", 9,), takefocus=0, cursor="hand2").pack(
                side="left", expand=True, fill="x", pady=4)
        if len(self.data["haid"]) == 0:
            self.atur()
        else:
            self.beranda()
            self.after(400, self.popup_pengingat)
                 
 # ---------- pengaturan ----------
    def atur(self):
        f = self.bersih()
        p = self.data["profil"]
        self.teks(f, "⚙️ Pengaturan reDay", 16, PINK, True).pack(pady=(20, 8))
        k = self.kartu(f, "NAMA PANGGILAN")
        self.e_nama = tk.Entry(k, font=("Segoe UI Black", 12), width=30)
        self.e_nama.insert(0, p["nama"])
        self.e_nama.pack(anchor="w")
        k = self.kartu(f, "HARI PERTAMA HAID TERAKHIR (YYYY-MM-DD)")
        self.e_tgl = tk.Entry(k, font=("Segoe UI Black", 12), width=30)
        if len(self.data["haid"]) > 0:
            self.e_tgl.insert(0, self.data["haid"][-1])
        self.e_tgl.pack(anchor="w")
        k = self.kartu(f, "PANJANG SIKLUS & DURASI HAID (HARI)")
        baris = tk.Frame(k, bg=KARTU)
        baris.pack(anchor="w")
        self.s_panjang = tk.Spinbox(baris, from_=21, to=45, width=5, font=("Segoe UI Black", 12))
        self.s_panjang.delete(0, tk.END)
        self.s_panjang.insert(0, p["panjang"])
        self.s_panjang.pack(side="left", padx=(0, 12))
        self.s_durasi = tk.Spinbox(baris, from_=2, to=10, width=5, font=("Segoe UI Black", 12))
        self.s_durasi.delete(0, tk.END)
        self.s_durasi.insert(0, p["durasi"])
        self.s_durasi.pack(side="left")
        self.tombol(f, "💾 Simpan", self.simpan_atur).pack(pady=6)
        self.teks(f, "Data tersimpan lokal di reday.json, tidak dikirim ke mana pun 🔒",
                  9, ABU, wraplength=380).pack()

    # ---------- util ----------
    def siklus(self):
        riwayat = [date.fromisoformat(s) for s in self.data["haid"]]
        p = self.data["profil"]
        return Siklus(riwayat, p["panjang"], p["durasi"], self.hari_ini)

    def bersih(self):
        for w in self.isi.winfo_children():
            w.destroy()
        return self.isi

    def teks(self, induk, isi, ukuran=11, warna=TEKS, tebal=False, **kw):
        return tk.Label(induk, text=isi, bg=kw.pop("bg", BG), fg=warna,
                        font=("Segoe UI Black", ukuran, "bold" if tebal else "normal"), **kw)

    def kartu(self, induk, judul, warna_judul=ABU):
        k = tk.Frame(induk, bg=KARTU, padx=14, pady=8)
        k.pack(fill="x", padx=18, pady=4)
        self.teks(k, judul, 9, warna_judul, True, bg=KARTU).pack(anchor="w")
        return k

    def tombol(self, induk, isi, perintah, warna=PINK):
        return tk.Button(induk, text=isi, command=perintah, bg=warna, fg="white", relief="flat",
                         font=("Segoe UI Black", 11, "bold"), cursor="hand2", padx=14, pady=5,
                         activebackground=warna, activeforeground="white")

    def mood_hari(self, d):
        return self.data["catatan"].get(d.isoformat(), {}).get("mood", "")

    def streak(self):
        n, t = 0, self.hari_ini
        if t.isoformat() not in self.data["catatan"]:
            t -= timedelta(days=1)
        while t.isoformat() in self.data["catatan"]:
            n += 1
            t -= timedelta(days=1)
        return n

    def pengingat(self, s):
        """Kembalikan (teks, warna) pengingat: sedang haid, menuju haid, atau terlambat."""
        if len(s.riwayat) == 0:
            return "Isi tanggal haid terakhir di menu Pengaturan", ABU
        sisa = (s.prediksi() - self.hari_ini).days
        if s.telat > 0:
            return (f"⏰ Haid terlambat {s.telat} hari. Jika sudah mulai, tekan 'Haid mulai' di menu Catat. "
                    "Terlambat lebih dari 7 hari? Pertimbangkan konsultasi ke tenaga kesehatan."), MERAH
        if s.fase(self.hari_ini) == "haid":
            return f"🩸 Hari ke-{s.hari_ke(self.hari_ini)} menstruasi. Jaga tubuh hangat dan terhidrasi.", PINK
        if sisa == 0:
            return "🩸 Hari ini perkiraan haid dimulai. Siapkan perlengkapanmu!", PINK
        if sisa <= 3:
            return f"⚠️ Haid diprediksi {sisa} hari lagi. Siapkan perlengkapanmu!", ORANYE
        return f"🗓 Haid berikutnya {sisa} hari lagi ({s.prediksi().day} {BULAN[s.prediksi().month - 1]})", UNGU

    def popup_pengingat(self):
        s = self.siklus()
        sisa = (s.prediksi() - self.hari_ini).days
        if s.telat > 0 or (0 <= sisa <= 3 and s.fase(self.hari_ini) != "haid"):
            messagebox.showinfo("Pengingat reDay", self.pengingat(s)[0])

    # ---------- beranda ----------
    def beranda(self):
        f = self.bersih()
        s = self.siklus()
        nama = self.data["profil"]["nama"] or "bubi"
        self.teks(f, f"Hai, {nama} 🌸", 17, PINK, True).pack(anchor="w", padx=20, pady=(14, 0))
        self.teks(f, format_tanggal(self.hari_ini), 10, ABU).pack(anchor="w", padx=20)

        c = tk.Canvas(f, width=220, height=200, bg=BG, highlightthickness=0)
        c.pack(pady=2)
        c.config(cursor="hand2")
        c.bind("<Button-1>", lambda e: self.popup_kalender())
        c.create_oval(25, 15, 195, 185, outline="#f3dfe8", width=18)
        fase = s.fase(self.hari_ini)
        if fase is not None:
            info = FASE[fase]
            h = s.hari_ke(self.hari_ini)
            c.create_arc(25, 15, 195, 185, start=90, extent=-min(359.9, 360 * h / s.panjang),
                         style="arc", outline=MERAH if s.telat > 0 else info[2], width=18)
            c.create_text(110, 65, text=info[1], font=("Segoe UI Black Emoji", 26))
            c.create_text(110, 105, text=f"Hari ke-{h}", fill=TEKS, font=("Segoe UI Black", 18, "bold"))
            c.create_text(110, 134, text=info[0], fill=info[2], font=("Segoe UI Black", 11, "bold"))

        self.tombol(f, "📅 Lihat Kalender 4 Fase", self.popup_kalender, UNGU).pack(pady=(0, 2))

        teks, warna = self.pengingat(s)
        k = self.kartu(f, "PENGINGAT", warna)
        self.teks(k, teks, 10, warna, True, bg=KARTU, wraplength=360, justify="left").pack(anchor="w")

        n = self.streak()
        k = self.kartu(f, f"MOOD HARI INI   •   🔥 STREAK {n} HARI")
        baris = tk.Frame(k, bg=KARTU)
        baris.pack(pady=2)
        for emoji, nama_mood in MOOD:
            aktif = self.mood_hari(self.hari_ini) == emoji
            tk.Button(baris, text=f"{emoji}\n{nama_mood}", bg="#ffd6e4" if aktif else "#f7f0f4",
                      relief="flat", font=("Segoe UI Black", 9), width=6, cursor="hand2", takefocus=0,
                      command=lambda m=emoji: self.simpan_mood(m)).pack(side="left", padx=2)

        if fase is not None:
            k = self.kartu(f, "TUBUHMU & SARAN HARI INI")
            self.teks(k, info[3], 10, bg=KARTU, wraplength=360, justify="left").pack(anchor="w")
            

    def simpan_mood(self, m):
        cat = self.data["catatan"].setdefault(self.hari_ini.isoformat(),
                                              {"mood": "", "nyeri": 0, "gejala": [], "air": 0})
        cat["mood"] = m
        self.db.simpan(self.data)
        self.beranda()

        self.tampil_makanan(m)

    def tampil_makanan(self, mood):
        menu = MAKANAN.get(mood)
        if menu is None:
            return
        fase = self.siklus().fase(self.hari_ini)
        teks = menu["alasan"] + "\n\n"
        for nama, gizi in menu["menu"]:
            teks += f"• {nama}\n   ({gizi})\n"
        if fase == "haid":
            teks += "\n🩸 Saat haid: padukan dengan sumber zat besi (bayam, tempe) dan vitamin C (jeruk)."
        elif fase == "luteal":
            teks += "\n🍂 Fase luteal: kurangi garam dan kafein agar tidak kembung."
        teks += "\n\nSaran umum, bukan pengganti ahli gizi."
        messagebox.showinfo(f"Makanan untuk moodmu {mood}", teks)

    # ---------- pop-up kalender 4 fase (muncul saat diklik) ----------
    def popup_kalender(self):
        if self.jendela_kal is not None and self.jendela_kal.winfo_exists():
            self.jendela_kal.lift()
            return
        self.jendela_kal = tk.Toplevel(self)
        self.jendela_kal.title("Kalender 4 Fase - reDay")
        self.jendela_kal.configure(bg=BG)
        self.jendela_kal.resizable(False, False)
        self.bulan_popup = (self.hari_ini.year, self.hari_ini.month)
        self.gambar_popup()

    def geser_popup(self, arah):
        th, bl = self.bulan_popup
        bl += arah
        if bl == 0:
            th, bl = th - 1, 12
        elif bl == 13:
            th, bl = th + 1, 1
        self.bulan_popup = (th, bl)
        self.gambar_popup()

    def gambar_popup(self):
        p = self.jendela_kal
        for w in p.winfo_children():
            w.destroy()
        s = self.siklus()
        th, bl = self.bulan_popup
        self.teks(p, "📅 Kalender 4 Fase Siklus", 15, PINK, True).pack(padx=24, pady=(14, 6))
        if len(s.riwayat) == 0:
            self.teks(p, "Isi tanggal haid terakhir di menu Pengaturan dulu.", 10, ABU).pack(padx=24, pady=20)
            return

        k = self.kartu(p, "RENTANG FASE SIKLUS INI")
        for kunci, a, b in s.rentang(s.riwayat[-1]):
            info = FASE[kunci]
            baris = tk.Frame(k, bg=KARTU)
            baris.pack(fill="x", pady=1)
            tk.Label(baris, text=f"{info[1]} {info[0]}", bg=KARTU, fg=info[2], width=14, anchor="w",
                     font=("Segoe UI Black", 10, "bold")).pack(side="left")
            self.teks(baris, f"{a.day} {BULAN[a.month - 1][:3]} - {b.day} {BULAN[b.month - 1][:3]}",
                      10, bg=KARTU).pack(side="right")

        bar = tk.Frame(p, bg=BG)
        bar.pack(fill="x", padx=18, pady=(8, 2))
        self.tombol(bar, "◀", lambda: self.geser_popup(-1), UNGU).pack(side="left")
        self.tombol(bar, "▶", lambda: self.geser_popup(1), UNGU).pack(side="right")
        self.teks(bar, f"{BULAN[bl - 1]} {th}", 14, PINK, True).pack()

        grid = tk.Frame(p, bg=BG)
        grid.pack(padx=18)
        for i, h in enumerate(HARI):
            self.teks(grid, h, 9, ABU, True, width=5).grid(row=0, column=i)
        for r, minggu in enumerate(calendar.monthcalendar(th, bl), start=1):
            for c, hari in enumerate(minggu):
                if hari == 0:
                    continue
                d = date(th, bl, hari)
                fase = s.fase(d)
                tk.Label(grid, text=f"{hari}\n{self.mood_hari(d)}", width=4, height=2,
                         bg=FASE[fase][2] if fase is not None else KARTU,
                         fg="white" if fase is not None else TEKS, font=("Segoe UI Black", 9, "bold"),
                         highlightthickness=3,
                         highlightbackground=TEKS if d == self.hari_ini else BG).grid(row=r, column=c, padx=1, pady=1)

        legenda = tk.Frame(p, bg=BG)
        legenda.pack(pady=6)
        for kunci, info in FASE.items():
            tk.Label(legenda, text=f"■ {info[0]}", bg=BG, fg=info[2],
                     font=("Segoe UI Black", 9, "bold")).pack(side="left", padx=6)
        self.tombol(p, "Tutup", p.destroy, UNGU).pack(pady=(2, 14))

    # ---------- kalender 4 fase ----------
    def kalender(self):
        f = self.bersih()
        s = self.siklus()
        th, bl = self.bulan
        bar = tk.Frame(f, bg=BG)
        bar.pack(fill="x", padx=18, pady=(12, 2))
        self.tombol(bar, "◀", lambda: self.geser(-1), UNGU).pack(side="left")
        self.tombol(bar, "▶", lambda: self.geser(1), UNGU).pack(side="right")
        self.teks(bar, f"{BULAN[bl - 1]} {th}", 15, PINK, True).pack()
        teks, warna = self.pengingat(s)
        self.teks(f, teks, 9, warna, True, wraplength=390).pack(pady=(0, 4))

        grid = tk.Frame(f, bg=BG)
        grid.pack()
        for i, h in enumerate(HARI):
            self.teks(grid, h, 9, ABU, True, width=5).grid(row=0, column=i)
        for r, minggu in enumerate(calendar.monthcalendar(th, bl), start=1):
            for c, hari in enumerate(minggu):
                if hari == 0:
                    continue
                d = date(th, bl, hari)
                fase = s.fase(d)
                if d == self.hari_ini:
                    tepi = TEKS
                elif d == self.dipilih:
                    tepi = UNGU
                else:
                    tepi = BG
                kotak = tk.Label(grid, text=f"{hari}\n{self.mood_hari(d)}", width=4, height=2,
                                 bg=FASE[fase][2] if fase is not None else KARTU,
                                 fg="white" if fase is not None else TEKS, cursor="hand2",
                                 font=("Segoe UI Black", 9, "bold"), highlightthickness=3, highlightbackground=tepi)
                kotak.grid(row=r, column=c, padx=1, pady=1)
                kotak.bind("<Button-1>", lambda e, tgl=d: self.pilih_tanggal(tgl))

        legenda = tk.Frame(f, bg=BG)
        legenda.pack(pady=5)
        for kunci, info in FASE.items():
            tk.Label(legenda, text=f"■ {info[0]}", bg=BG, fg=info[2],
                     font=("Segoe UI Black", 9, "bold")).pack(side="left", padx=6)

        d = self.dipilih
        fase = s.fase(d)
        k = self.kartu(f, format_tanggal(d).upper())
        if fase is not None:
            info = FASE[fase]
            self.teks(k, f"{info[1]} {info[0]}  •  hari ke-{s.hari_ke(d)}", 11, info[2], True, bg=KARTU).pack(anchor="w")
            self.teks(k, info[3], 9, bg=KARTU, wraplength=360, justify="left").pack(anchor="w")
        else:
            self.teks(k, "Belum ada prediksi untuk tanggal ini.", 10, bg=KARTU).pack(anchor="w")
        mood = self.mood_hari(d)
        self.teks(k, f"Mood: {mood}" if mood else "Mood: belum dicatat", 10, bg=KARTU).pack(anchor="w")
        self.tombol(k, "✍️ Catat tanggal ini", self.catat).pack(anchor="w", pady=(4, 0))

    def geser(self, arah):
        th, bl = self.bulan
        bl += arah
        if bl == 0:
            th, bl = th - 1, 12
        elif bl == 13:
            th, bl = th + 1, 1
        self.bulan = (th, bl)
        self.kalender()

    def pilih_tanggal(self, d):
        self.dipilih = d
        self.kalender()

    # ---------- catat ----------
    def buka_catat(self):
        self.dipilih = self.hari_ini
        self.catat()

    def catat(self):
        f = self.bersih()
        lama = self.data["catatan"].get(self.dipilih.isoformat(), {"mood": "", "nyeri": 0, "gejala": [], "air": 0})
        self.var_mood = tk.StringVar(value=lama["mood"])
        self.var_nyeri = tk.IntVar(value=lama["nyeri"])
        self.var_air = tk.IntVar(value=lama["air"])
        self.var_gejala = {}
        for g in GEJALA:
            self.var_gejala[g] = tk.BooleanVar(value=g in lama["gejala"])

        self.teks(f, f"Catatan {format_tanggal(self.dipilih)}", 15, PINK, True).pack(pady=(14, 4))
        k = self.kartu(f, "MOOD")
        baris = tk.Frame(k, bg=KARTU)
        baris.pack()
        for emoji, _ in MOOD:
            tk.Radiobutton(baris, text=emoji, variable=self.var_mood, value=emoji, indicatoron=0,
                           font=("Segoe UI Black Emoji", 18), bg=KARTU, selectcolor="#ffd6e4",
                           relief="flat", width=3).pack(side="left", padx=3)
        k = self.kartu(f, "TINGKAT NYERI (0 = tidak nyeri, 5 = sangat nyeri)")
        tk.Scale(k, from_=0, to=5, orient="horizontal", variable=self.var_nyeri, bg=KARTU,
                 highlightthickness=0, troughcolor="#f3dfe8", length=330).pack()
        k = self.kartu(f, "GEJALA")
        kotak = tk.Frame(k, bg=KARTU)
        kotak.pack(anchor="w")
        for i, g in enumerate(GEJALA):
            tk.Checkbutton(kotak, text=g, variable=self.var_gejala[g], bg=KARTU, anchor="w",
                           font=("Segoe UI Black", 10), width=16).grid(row=i // 2, column=i % 2)
        k = self.kartu(f, "💧 AIR MINUM (Liter)")
        baris = tk.Frame(k, bg=KARTU)
        baris.pack()
        self.tombol(baris, "−", lambda: self.var_air.set(max(0, self.var_air.get() - 1)), UNGU).pack(side="left")
        tk.Label(baris, textvariable=self.var_air, bg=KARTU, font=("Segoe UI Black", 16, "bold"), width=4).pack(side="left")
        self.tombol(baris, "+", lambda: self.var_air.set(self.var_air.get() + 1), UNGU).pack(side="left")

        aksi = tk.Frame(f, bg=BG)
        aksi.pack(pady=10)
        self.tombol(aksi, "💾 Simpan", self.simpan_catatan).pack(side="left", padx=5)
        self.tombol(aksi, "🩸 Haid mulai", self.tandai_haid, UNGU).pack(side="left", padx=5)

    def simpan_catatan(self):
        gejala = []
        for g, v in self.var_gejala.items():
            if v.get():
                gejala.append(g)
        self.data["catatan"][self.dipilih.isoformat()] = {
            "mood": self.var_mood.get(), "nyeri": self.var_nyeri.get(),
            "gejala": gejala, "air": self.var_air.get()}
        self.db.simpan(self.data)
        self.dipilih = self.hari_ini
        self.beranda()

    def tandai_haid(self):
        kunci = self.dipilih.isoformat()
        if kunci in self.data["haid"]:
            messagebox.showinfo("reDay", "Tanggal ini sudah tercatat sebagai awal haid.")
            return
        for lama in self.data["haid"]:
            if abs((self.dipilih - date.fromisoformat(lama)).days) < 15:
                messagebox.showwarning("reDay", "Tanggal ini terlalu dekat dengan haid yang sudah tercatat (kurang dari 15 hari).")
                return
        self.data["haid"].append(kunci)
        self.data["haid"].sort()
        self.db.simpan(self.data)
        messagebox.showinfo("reDay", f"Awal haid {format_tanggal(self.dipilih)} dicatat. Prediksi diperbarui!")
        self.dipilih = self.hari_ini
        self.beranda()

    # ---------- insight ----------
    def insight(self):
        f = self.bersih()
        s = self.siklus()
        self.teks(f, "📊 Insight Siklusmu", 16, PINK, True).pack(pady=(14, 2))
        k = self.kartu(f, "RINGKASAN")
        sd = s.variasi()
        if sd is None:
            teratur = "Butuh 3+ catatan haid"
        elif sd <= 3:
            teratur = "Teratur ✅"
        else:
            teratur = "Kurang teratur ⚠️"
        for judul, nilai in [("Panjang siklus", f"{s.panjang} hari"), ("Durasi haid", f"{s.durasi} hari"),
                             ("Keteraturan", teratur)]:
            baris = tk.Frame(k, bg=KARTU)
            baris.pack(fill="x")
            self.teks(baris, judul, 10, bg=KARTU).pack(side="left")
            self.teks(baris, nilai, 10, PINK, True, bg=KARTU).pack(side="right")

        # mood selama menstruasi
        hitung = Counter()
        for kunci, cat in self.data["catatan"].items():
            if cat["mood"] != "" and s.fase(date.fromisoformat(kunci)) == "haid":
                hitung[cat["mood"]] += 1
        k = self.kartu(f, "MOOD SAAT MENSTRUASI")
        if len(hitung) == 0:
            self.teks(k, "Belum ada mood tercatat saat haid.", 10, bg=KARTU).pack(anchor="w")
        else:
            baris = tk.Frame(k, bg=KARTU)
            baris.pack(anchor="w")
            for emoji, n in hitung.most_common():
                self.teks(baris, f"{emoji} {n}x", 13, bg=KARTU).pack(side="left", padx=6)

        k = self.kartu(f, "NYERI 7 HARI TERAKHIR")
        c = tk.Canvas(k, width=350, height=120, bg=KARTU, highlightthickness=0)
        c.pack()
        berat = 0
        for i in range(7):
            d = self.hari_ini - timedelta(days=6 - i)
            nyeri = self.data["catatan"].get(d.isoformat(), {}).get("nyeri", 0)
            if nyeri >= 4:
                warna = "#e8457c"
                berat += 1
            elif nyeri >= 2:
                warna = "#f0b04a"
            else:
                warna = "#4fc99a"
            x = 15 + i * 48
            c.create_rectangle(x, 92 - nyeri * 15, x + 34, 92, fill=warna, outline="")
            c.create_text(x + 17, 106, text=HARI[d.weekday()], fill=ABU, font=("Segoe UI Black", 8))
            c.create_text(x + 17, 84 - nyeri * 15, text=str(nyeri), fill=TEKS, font=("Segoe UI Black", 8, "bold"))

        k = self.kartu(f, "💡 SARAN")
        saran = []
        if s.panjang < 21 or s.panjang > 35:
            saran.append("Panjang siklus di luar rentang umum (21-35 hari). Pertimbangkan konsultasi ke tenaga kesehatan.")
        if berat >= 2:
            saran.append("Nyeri berat berulang minggu ini. Jika mengganggu aktivitas, periksakan ke dokter.")
        if s.telat > 7:
            saran.append("Haid terlambat lebih dari 7 hari. Sebaiknya konsultasi ke tenaga kesehatan.")
        if len(saran) == 0:
            saran.append("Tidak ada hal yang perlu dikhawatirkan dari datamu. Pertahankan pola hidup sehat!")
        for t in saran:
            self.teks(k, t, 10, bg=KARTU, wraplength=360, justify="left").pack(anchor="w")
        self.teks(f, "reDay bukan alat diagnosis medis.", 8, ABU).pack(pady=3)

    def simpan_atur(self):
        try:
            tgl = date.fromisoformat(self.e_tgl.get().strip())
            panjang = int(self.s_panjang.get())
            durasi = int(self.s_durasi.get())
        except ValueError:
            messagebox.showwarning("Input tidak valid", "Isi tanggal dengan format YYYY-MM-DD, mis. 2026-11-20.")
            return
        if tgl > self.hari_ini:
            messagebox.showwarning("Tanggal salah", "Tanggal tidak boleh di masa depan.")
            return
        if not (21 <= panjang <= 45) or not (2 <= durasi <= 10):
            messagebox.showwarning("Input tidak valid", "Siklus 21-45 hari dan durasi haid 2-10 hari.")
            return
        self.data["profil"]["nama"] = self.e_nama.get().strip()
        self.data["profil"]["panjang"] = panjang
        self.data["profil"]["durasi"] = durasi

        kunci = tgl.isoformat()
        if kunci not in self.data["haid"]:
            self.data["haid"].append(kunci)
            self.data["haid"].sort()

        self.db.simpan(self.data)
        self.beranda()


if __name__ == "__main__":
    ReDay().mainloop()
