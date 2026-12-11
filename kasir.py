import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk
import os
import sys
from datetime import datetime
from reportlab.lib.pagesizes import A5
from reportlab.pdfgen import canvas
from database import connect_db, init_db, get_app_dir


def generate_kode_antrian(cursor, tanggal_hari_ini, prefix="A"):
    cursor.execute(
        """
        SELECT kode_antrian FROM transaksi
        WHERE tanggal LIKE ? AND kode_antrian LIKE ?
        ORDER BY id_transaksi DESC LIMIT 1
        """,
        (f"{tanggal_hari_ini}%", f"{prefix}%")
    )
    row = cursor.fetchone()

    nomor = 1
    if row and row["kode_antrian"]:
        angka_str = "".join(ch for ch in str(row["kode_antrian"]) if ch.isdigit())
        if angka_str.isdigit():
            nomor = int(angka_str) + 1

    while True:
        kode_baru = f"{prefix}{nomor:02d}"
        cursor.execute("SELECT 1 FROM transaksi WHERE kode_antrian = ? LIMIT 1", (kode_baru,))
        if not cursor.fetchone():
            return kode_baru
        nomor += 1


def simpan_transaksi(qty_per_produk, metode):
    """Simpan transaksi {id_produk: qty}. Harga & stok dibaca dari DB. Dipakai mode desktop dan web."""
    waktu_sekarang = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    tanggal_hari_ini = datetime.now().strftime("%Y-%m-%d")

    db = connect_db()
    try:
        cursor = db.cursor()
        # Kunci tulis sejak awal: desktop dan web bisa bayar bersamaan.
        cursor.execute("BEGIN IMMEDIATE")

        items = []
        for p_id, qty in qty_per_produk.items():
            cursor.execute("SELECT nama_produk, harga, stok FROM produk WHERE id_produk = ?", (p_id,))
            p = cursor.fetchone()
            if p is None:
                raise ValueError(f"Produk ID {p_id} tidak ditemukan")
            if qty <= 0 or qty > p["stok"]:
                raise ValueError(f"Stok {p['nama_produk']} hanya tersisa {p['stok']}")
            items.append({"id_produk": p_id, "nama": p["nama_produk"], "harga": p["harga"],
                          "qty": qty, "subtotal": p["harga"] * qty})

        total_harga = sum(it["subtotal"] for it in items)
        kode_antrian = generate_kode_antrian(cursor, tanggal_hari_ini, prefix="A")

        cursor.execute(
            """
            INSERT INTO transaksi (kode_antrian, nama_pelanggan, tipe_pesanan, metode_bayar, total_harga, status, tanggal)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (kode_antrian, "Umum", "Dine-In", metode, total_harga, "Selesai", waktu_sekarang)
        )
        id_transaksi_baru = cursor.lastrowid

        for it in items:
            cursor.execute(
                """
                INSERT INTO detail_transaksi (id_transaksi, id_produk, nama_produk, harga, qty, subtotal)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (id_transaksi_baru, it["id_produk"], it["nama"], it["harga"], it["qty"], it["subtotal"])
            )
            cursor.execute("UPDATE produk SET stok = stok - ? WHERE id_produk = ?", (it["qty"], it["id_produk"]))

        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

    return kode_antrian, waktu_sekarang, total_harga, items


def buat_struk_pdf(kode_antrian, waktu, nama_kasir, metode, total, items):
    filename = os.path.join(get_app_dir(), f"struk_{kode_antrian}.pdf")
    c = canvas.Canvas(filename, pagesize=A5)
    width, height = A5

    c.setFont("Helvetica-Bold", 14)
    c.drawCentredString(width / 2.0, height - 40, "CAFE CERITA")
    c.setFont("Helvetica", 9)
    c.drawCentredString(width / 2.0, height - 55, "Sistem Kasir Pintar")

    c.drawString(40, height - 80, f"No. Antrian : {kode_antrian}")
    c.drawString(40, height - 95, f"Tanggal     : {waktu}")
    c.drawString(40, height - 110, f"Kasir       : {nama_kasir}")
    c.drawString(40, height - 125, f"Pembayaran  : {metode}")

    c.setDash(1, 2)
    c.line(40, height - 135, width - 40, height - 135)
    c.setDash()

    y = height - 150
    c.setFont("Helvetica-Bold", 9)
    c.drawString(40, y, "Item")
    c.drawString(220, y, "Qty")
    c.drawString(270, y, "Subtotal")

    y -= 15
    c.setFont("Helvetica", 9)
    for item in items:
        c.drawString(40, y, item["nama"][:30])
        c.drawString(220, y, str(item["qty"]))
        c.drawString(270, y, f"Rp {item['subtotal']:,}")
        y -= 15

    c.setDash(1, 2)
    c.line(40, y - 5, width - 40, y - 5)
    c.setDash()

    y -= 25
    c.setFont("Helvetica-Bold", 10)
    c.drawString(40, y, "Total Belanja:")
    c.drawString(270, y, f"Rp {total:,}")

    y -= 40
    c.setFont("Helvetica-Oblique", 9)
    c.drawCentredString(width / 2.0, y, "Terima kasih telah berkunjung di Cafe Cerita!")

    c.save()
    return filename


class AplikasiKasir:
    def __init__(self, root, nama_kasir):
        init_db()
        self.root = root
        self.root.title("Cafe Cerita - Sistem Kasir")
        self.root.geometry("1200x720")
        self.root.config(bg="#f4f6f9")

        self.nama_kasir = nama_kasir
        self.cart = {}
        self.kategori_aktif = None

        main_frame = tk.Frame(root, bg="#f4f6f9")
        main_frame.pack(fill="both", expand=True, padx=15, pady=15)

        left_frame = tk.Frame(main_frame, bg="#ffffff", bd=1, relief="solid")
        left_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))

        search_bar_frame = tk.Frame(left_frame, bg="#ffffff", padx=15, pady=12)
        search_bar_frame.pack(fill="x")

        tk.Label(
            search_bar_frame,
            text="CAFE CERITA",
            font=("Segoe UI", 14, "bold"),
            bg="#ffffff",
            fg="#333333"
        ).pack(side="left", padx=(0, 15))

        self.search_var = tk.StringVar()
        self.search_var.trace("w", self.cari_menu)

        search_entry = tk.Entry(
            search_bar_frame,
            textvariable=self.search_var,
            font=("Segoe UI", 11),
            bg="#f1f3f5",
            relief="solid",
            bd=1,
            width=25
        )
        search_entry.pack(side="right", fill="x", expand=True, ipady=4)

        tk.Frame(left_frame, bg="#e0e0e0", height=1).pack(fill="x")

        cat_bar = tk.Frame(left_frame, bg="#ffffff", pady=10, padx=15)
        cat_bar.pack(fill="x")

        kategori_list = [
            ("Semua", None),
            ("Coffee", 1),
            ("Non-Coffee", 2),
            ("Makanan", 3),
            ("Cemilan", 4)
        ]

        self.cat_buttons = {}
        for nama_kat, id_kat in kategori_list:
            btn = tk.Button(
                cat_bar,
                text=nama_kat,
                font=("Segoe UI", 9, "bold"),
                bg="#e9ecef" if id_kat is not None else "#007bff",
                fg="#333333" if id_kat is not None else "#ffffff",
                relief="flat",
                padx=10,
                pady=4,
                cursor="hand2",
                command=lambda k=id_kat: self.filter_kategori(k)
            )
            btn.pack(side="left", padx=3)
            self.cat_buttons[id_kat] = btn

        tk.Frame(left_frame, bg="#e0e0e0", height=1).pack(fill="x")

        canvas_container = tk.Frame(left_frame, bg="#ffffff")
        canvas_container.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(canvas_container, bg="#ffffff", highlightthickness=0)
        scrollbar = tk.Scrollbar(canvas_container, orient="vertical", command=self.canvas.yview)

        self.menu_grid_frame = tk.Frame(self.canvas, bg="#ffffff", padx=15, pady=15)

        self.menu_grid_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )

        self.canvas.create_window((0, 0), window=self.menu_grid_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        def _on_mousewheel(event):
            self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        self.canvas.bind_all("<MouseWheel>", _on_mousewheel)

        right_frame = tk.Frame(main_frame, bg="#ffffff", width=430, bd=1, relief="solid")
        right_frame.pack(side="right", fill="y")
        right_frame.pack_propagate(False)

        info_frame = tk.Frame(right_frame, bg="#ffffff", padx=15, pady=12)
        info_frame.pack(fill="x")

        tk.Label(
            info_frame,
            text="Petugas:",
            font=("Segoe UI", 10, "bold"),
            bg="#ffffff",
            fg="#555555"
        ).pack(side="left")
        tk.Label(
            info_frame,
            text=self.nama_kasir,
            font=("Segoe UI", 10),
            bg="#f1f3f5",
            padx=8,
            pady=2
        ).pack(side="left", padx=5)

        tgl_sekarang = datetime.now().strftime("%d-%m-%Y")
        tk.Label(
            info_frame,
            text=tgl_sekarang,
            font=("Segoe UI", 10),
            bg="#f1f3f5",
            padx=8,
            pady=2
        ).pack(side="right")

        tk.Frame(right_frame, bg="#e0e0e0", height=1).pack(fill="x")

        self.cart_items_frame = tk.Frame(right_frame, bg="#ffffff", padx=15, pady=10)
        self.cart_items_frame.pack(fill="both", expand=True)

        bottom_frame = tk.Frame(right_frame, bg="#f8f9fa", padx=15, pady=15)
        bottom_frame.pack(fill="x", side="bottom")

        tk.Label(
            bottom_frame,
            text="Metode Pembayaran",
            font=("Segoe UI", 10, "bold"),
            bg="#f8f9fa",
            fg="#333333"
        ).pack(anchor="w")

        self.payment_var = tk.StringVar(value="Cash")
        pay_frame = tk.Frame(bottom_frame, bg="#f8f9fa", pady=5)
        pay_frame.pack(fill="x")

        for mode in ["Cash", "Bank", "QRIS"]:
            tk.Radiobutton(
                pay_frame,
                text=mode,
                variable=self.payment_var,
                value=mode,
                font=("Segoe UI", 10, "bold"),
                bg="#f8f9fa",
                cursor="hand2"
            ).pack(side="left", padx=(0, 15))

        tk.Frame(bottom_frame, bg="#dee2e6", height=1).pack(fill="x", pady=8)

        total_row = tk.Frame(bottom_frame, bg="#f8f9fa")
        total_row.pack(fill="x", pady=5)
        tk.Label(
            total_row,
            text="Total",
            font=("Segoe UI", 13, "bold"),
            bg="#f8f9fa",
            fg="#333333"
        ).pack(side="left")
        self.lbl_total = tk.Label(
            total_row,
            text="Rp 0",
            font=("Segoe UI", 14, "bold"),
            bg="#f8f9fa",
            fg="#007bff"
        )
        self.lbl_total.pack(side="right")

        self.btn_bayar = tk.Button(
            bottom_frame,
            text="Bayar Rp 0",
            font=("Segoe UI", 12, "bold"),
            bg="#28a745",
            fg="white",
            relief="flat",
            height=2,
            cursor="hand2",
            command=self.proses_bayar
        )
        self.btn_bayar.pack(fill="x", pady=(10, 0))

        self.load_menu()

    def filter_kategori(self, id_kat):
        self.kategori_aktif = id_kat
        for k, btn in self.cat_buttons.items():
            if k == id_kat:
                btn.config(bg="#007bff", fg="#ffffff")
            else:
                btn.config(bg="#e9ecef", fg="#333333")
        self.load_menu()

    def cari_menu(self, *args):
        self.load_menu()

    def load_menu(self):
        for widget in self.menu_grid_frame.winfo_children():
            widget.destroy()

        keyword = self.search_var.get().strip()
        base_dir = get_app_dir()

        try:
            db = connect_db()
            cursor = db.cursor()

            if keyword:
                if self.kategori_aktif is None:
                    cursor.execute("SELECT * FROM produk WHERE nama_produk LIKE ?", (f"%{keyword}%",))
                else:
                    cursor.execute(
                        "SELECT * FROM produk WHERE id_kategori = ? AND nama_produk LIKE ?",
                        (self.kategori_aktif, f"%{keyword}%")
                    )
            else:
                if self.kategori_aktif is None:
                    cursor.execute("SELECT * FROM produk")
                else:
                    cursor.execute("SELECT * FROM produk WHERE id_kategori = ?", (self.kategori_aktif,))

            products = cursor.fetchall()
            db.close()

            row_idx = 0
            col_idx = 0

            for p in products:
                card = tk.Frame(
                    self.menu_grid_frame,
                    bg="#ffffff",
                    bd=1,
                    relief="solid",
                    width=165,
                    height=205,
                    cursor="hand2"
                )
                card.grid(row=row_idx, column=col_idx, padx=8, pady=8)
                card.grid_propagate(False)

                nama_file = p["gambar"]
                path_gambar = os.path.join(base_dir, "img", nama_file) if nama_file else ""

                if nama_file and os.path.exists(path_gambar):
                    img = Image.open(path_gambar)
                    img = img.resize((110, 100), Image.Resampling.LANCZOS)
                    photo = ImageTk.PhotoImage(img)
                    lbl_img = tk.Label(card, image=photo, bg="#ffffff")
                    lbl_img.image = photo
                    lbl_img.pack(pady=(8, 4))
                else:
                    lbl_img = tk.Label(
                        card,
                        text="No Image",
                        font=("Segoe UI", 9),
                        bg="#f1f3f5",
                        fg="#868e96",
                        width=16,
                        height=5
                    )
                    lbl_img.pack(pady=(8, 4))

                lbl_nama = tk.Label(
                    card,
                    text=p["nama_produk"],
                    font=("Segoe UI", 9, "bold"),
                    bg="#ffffff",
                    fg="#333333",
                    wraplength=150
                )
                lbl_nama.pack(pady=2)

                lbl_harga = tk.Label(
                    card,
                    text=f"Rp {p['harga']:,}",
                    font=("Segoe UI", 9, "bold"),
                    bg="#007bff",
                    fg="white",
                    padx=10,
                    pady=2
                )
                lbl_harga.pack(side="bottom", pady=8)

                for widget in (card, lbl_img, lbl_nama, lbl_harga):
                    widget.bind("<Button-1>", lambda e, prod=dict(p): self.tambah_item(prod))

                col_idx += 1
                if col_idx > 3:
                    col_idx = 0
                    row_idx += 1

        except Exception as e:
            messagebox.showerror("Error", f"Gagal memuat menu: {e}")

    def tambah_item(self, produk):
        p_id = produk["id_produk"]
        stok_tersedia = produk["stok"] if produk["stok"] is not None else 999

        if stok_tersedia <= 0:
            messagebox.showwarning("Stok Habis", f"Maaf, stok {produk['nama_produk']} sedang habis!")
            return

        if p_id in self.cart:
            if self.cart[p_id]["qty"] + 1 > stok_tersedia:
                messagebox.showwarning("Stok Terbatas", f"Stok {produk['nama_produk']} hanya tersisa {stok_tersedia}!")
                return
            self.cart[p_id]["qty"] += 1
        else:
            self.cart[p_id] = {
                "nama": produk["nama_produk"],
                "harga": produk["harga"],
                "qty": 1,
                "stok": stok_tersedia
            }
        self.update_cart_display()

    def kurang_item(self, p_id):
        if p_id in self.cart:
            self.cart[p_id]["qty"] -= 1
            if self.cart[p_id]["qty"] <= 0:
                del self.cart[p_id]
        self.update_cart_display()

    def update_cart_display(self):
        for widget in self.cart_items_frame.winfo_children():
            widget.destroy()

        total_harga = 0

        for p_id, item in self.cart.items():
            subtotal = item["harga"] * item["qty"]
            total_harga += subtotal

            row = tk.Frame(self.cart_items_frame, bg="#ffffff", pady=6)
            row.pack(fill="x")

            info = tk.Frame(row, bg="#ffffff")
            info.pack(side="left", fill="x", expand=True)
            tk.Label(
                info,
                text=item["nama"],
                font=("Segoe UI", 10, "bold"),
                bg="#ffffff",
                fg="#333333"
            ).pack(anchor="w")
            tk.Label(
                info,
                text=f"Rp {item['harga']:,}",
                font=("Segoe UI", 9),
                bg="#ffffff",
                fg="#888888"
            ).pack(anchor="w")

            qty_box = tk.Frame(row, bg="#ffffff")
            qty_box.pack(side="left", padx=10)

            tk.Button(
                qty_box,
                text="-",
                font=("Segoe UI", 9, "bold"),
                bg="#f1f3f5",
                width=2,
                relief="flat",
                command=lambda pid=p_id: self.kurang_item(pid)
            ).pack(side="left")
            tk.Label(
                qty_box,
                text=str(item["qty"]),
                font=("Segoe UI", 10, "bold"),
                bg="#ffffff",
                width=3
            ).pack(side="left")
            tk.Button(
                qty_box,
                text="+",
                font=("Segoe UI", 9, "bold"),
                bg="#f1f3f5",
                width=2,
                relief="flat",
                command=lambda pid=p_id, it=item: self.tambah_item({
                    "id_produk": pid,
                    "nama_produk": it["nama"],
                    "harga": it["harga"],
                    "stok": it["stok"]
                })
            ).pack(side="left")

            tk.Label(
                row,
                text=f"Rp {subtotal:,}",
                font=("Segoe UI", 10, "bold"),
                bg="#ffffff",
                fg="#333333",
                width=11,
                anchor="e"
            ).pack(side="right")

            tk.Frame(self.cart_items_frame, bg="#f1f3f5", height=1).pack(fill="x")

        self.lbl_total.config(text=f"Rp {total_harga:,}")
        self.btn_bayar.config(text=f"Bayar Rp {total_harga:,}")

    def proses_bayar(self):
        if not self.cart:
            messagebox.showwarning("Peringatan", "Keranjang masih kosong!")
            return

        metode = self.payment_var.get()
        try:
            kode_antrian, waktu, total_harga, items = simpan_transaksi(
                {p_id: item["qty"] for p_id, item in self.cart.items()}, metode
            )
        except Exception as e:
            messagebox.showerror("Database Error", f"Gagal menyimpan transaksi: {e}")
            self.load_menu()
            return

        try:
            buat_struk_pdf(kode_antrian, waktu, self.nama_kasir, metode, total_harga, items)
        except Exception as e:
            messagebox.showwarning("Peringatan PDF", f"Transaksi berhasil disimpan, namun gagal mencetak PDF: {e}")

        messagebox.showinfo(
            "Transaksi Berhasil",
            f"No. Antrian: {kode_antrian}\nPembayaran Rp {total_harga:,} via {metode} berhasil!\nStruk PDF berhasil dicetak (struk_{kode_antrian}.pdf)"
        )

        self.cart.clear()
        self.update_cart_display()
        self.load_menu()


if __name__ == "__main__":
    nama_petugas = sys.argv[1] if len(sys.argv) > 1 else "Kasir"
    root = tk.Tk()
    app = AplikasiKasir(root, nama_petugas)
    root.mainloop()