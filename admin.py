import tkinter as tk
from tkinter import messagebox, filedialog, ttk
import os
import shutil
from database import connect_db, init_db, get_app_dir


class MenuAdminApp:
    def __init__(self, root):
        init_db()
        self.root = root
        self.root.title("Cafe Cerita - Panel Admin (Manajemen Menu)")
        self.root.geometry("1050x620")
        self.root.config(bg="#f4f6f9")

        self.selected_image_path = None
        self.selected_produk_id = None

        header_frame = tk.Frame(root, bg="#343a40", pady=15, padx=20)
        header_frame.pack(fill="x")
        tk.Label(
            header_frame,
            text="PANEL ADMIN - KELOLA MENU CAFE CERITA",
            font=("Segoe UI", 16, "bold"),
            bg="#343a40",
            fg="white"
        ).pack(side="left")

        main_frame = tk.Frame(root, bg="#f4f6f9", padx=15, pady=15)
        main_frame.pack(fill="both", expand=True)

        form_frame = tk.LabelFrame(
            main_frame,
            text=" Form Kelola Menu ",
            font=("Segoe UI", 11, "bold"),
            bg="#ffffff",
            fg="#333333",
            padx=15,
            pady=15
        )
        form_frame.pack(side="left", fill="y", padx=(0, 15))

        tk.Label(
            form_frame,
            text="Nama Menu:",
            font=("Segoe UI", 10, "bold"),
            bg="#ffffff",
            anchor="w"
        ).pack(fill="x", pady=(5, 0))
        self.ent_nama = tk.Entry(form_frame, font=("Segoe UI", 11), width=25, relief="solid", bd=1)
        self.ent_nama.pack(fill="x", pady=(2, 10))

        tk.Label(
            form_frame,
            text="Kategori:",
            font=("Segoe UI", 10, "bold"),
            bg="#ffffff",
            anchor="w"
        ).pack(fill="x")
        self.cmb_kategori = ttk.Combobox(form_frame, font=("Segoe UI", 11), state="readonly", width=23)
        self.cmb_kategori["values"] = ("1 - Coffee", "2 - Non-Coffee", "3 - Makanan", "4 - Cemilan")
        self.cmb_kategori.pack(fill="x", pady=(2, 10))
        self.cmb_kategori.current(0)

        tk.Label(
            form_frame,
            text="Harga (Rp):",
            font=("Segoe UI", 10, "bold"),
            bg="#ffffff",
            anchor="w"
        ).pack(fill="x")
        self.ent_harga = tk.Entry(form_frame, font=("Segoe UI", 11), width=25, relief="solid", bd=1)
        self.ent_harga.pack(fill="x", pady=(2, 10))

        tk.Label(
            form_frame,
            text="Stok:",
            font=("Segoe UI", 10, "bold"),
            bg="#ffffff",
            anchor="w"
        ).pack(fill="x")
        self.ent_stok = tk.Entry(form_frame, font=("Segoe UI", 11), width=25, relief="solid", bd=1)
        self.ent_stok.pack(fill="x", pady=(2, 10))

        tk.Label(
            form_frame,
            text="File Gambar (.jpg/.png):",
            font=("Segoe UI", 10, "bold"),
            bg="#ffffff",
            anchor="w"
        ).pack(fill="x")
        img_btn_frame = tk.Frame(form_frame, bg="#ffffff")
        img_btn_frame.pack(fill="x", pady=(2, 15))

        tk.Button(
            img_btn_frame,
            text="Pilih Gambar",
            font=("Segoe UI", 9, "bold"),
            bg="#6c757d",
            fg="white",
            relief="flat",
            command=self.browse_image
        ).pack(side="left")
        self.lbl_img_name = tk.Label(
            img_btn_frame,
            text="Belum ada file",
            font=("Segoe UI", 9, "italic"),
            bg="#ffffff",
            fg="#666666"
        )
        self.lbl_img_name.pack(side="left", padx=10)

        btn_action_frame = tk.Frame(form_frame, bg="#ffffff")
        btn_action_frame.pack(fill="x", pady=10)

        tk.Button(
            btn_action_frame,
            text="Tambah",
            font=("Segoe UI", 10, "bold"),
            bg="#28a745",
            fg="white",
            relief="flat",
            width=11,
            command=self.tambah_menu
        ).grid(row=0, column=0, padx=2, pady=2)
        tk.Button(
            btn_action_frame,
            text="Update",
            font=("Segoe UI", 10, "bold"),
            bg="#ffc107",
            fg="#333333",
            relief="flat",
            width=11,
            command=self.update_menu
        ).grid(row=0, column=1, padx=2, pady=2)
        tk.Button(
            btn_action_frame,
            text="Hapus",
            font=("Segoe UI", 10, "bold"),
            bg="#dc3545",
            fg="white",
            relief="flat",
            width=11,
            command=self.hapus_menu
        ).grid(row=1, column=0, padx=2, pady=2)
        tk.Button(
            btn_action_frame,
            text="Reset Form",
            font=("Segoe UI", 10, "bold"),
            bg="#17a2b8",
            fg="white",
            relief="flat",
            width=11,
            command=self.reset_form
        ).grid(row=1, column=1, padx=2, pady=2)

        table_frame = tk.Frame(main_frame, bg="#ffffff", bd=1, relief="solid")
        table_frame.pack(side="right", fill="both", expand=True)

        tk.Label(
            table_frame,
            text="Daftar Menu Tersedia di Database",
            font=("Segoe UI", 11, "bold"),
            bg="#ffffff",
            fg="#333333",
            padx=10,
            pady=10
        ).pack(anchor="w")

        columns = ("id", "kategori", "nama", "harga", "stok", "gambar")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=18)

        self.tree.heading("id", text="ID")
        self.tree.heading("kategori", text="Kat")
        self.tree.heading("nama", text="Nama Menu")
        self.tree.heading("harga", text="Harga")
        self.tree.heading("stok", text="Stok")
        self.tree.heading("gambar", text="File Gambar")

        self.tree.column("id", width=40, anchor="center")
        self.tree.column("kategori", width=40, anchor="center")
        self.tree.column("nama", width=170)
        self.tree.column("harga", width=90, anchor="e")
        self.tree.column("stok", width=50, anchor="center")
        self.tree.column("gambar", width=130)

        scrollbar_table = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar_table.set)

        self.tree.pack(side="left", fill="both", expand=True, padx=10, pady=10)
        scrollbar_table.pack(side="right", fill="y", pady=10)

        self.tree.bind("<ButtonRelease-1>", self.select_menu_data)

        self.load_data()

    def browse_image(self):
        file_path = filedialog.askopenfilename(
            title="Pilih Foto Menu",
            filetypes=[("Image Files", "*.jpg *.jpeg *.png")]
        )
        if file_path:
            self.selected_image_path = file_path
            base_name = os.path.basename(file_path)
            self.lbl_img_name.config(text=base_name)

    def load_data(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        try:
            db = connect_db()
            cursor = db.cursor()
            cursor.execute("SELECT * FROM produk")
            results = cursor.fetchall()
            db.close()

            for p in results:
                self.tree.insert(
                    "",
                    "end",
                    values=(
                        p["id_produk"],
                        p["id_kategori"],
                        p["nama_produk"],
                        f"Rp {p['harga']:,}",
                        p["stok"],
                        p["gambar"]
                    )
                )
        except Exception as e:
            messagebox.showerror("Error", f"Gagal memuat data: {e}")

    def select_menu_data(self, event):
        selected_item = self.tree.selection()
        if selected_item:
            item_data = self.tree.item(selected_item)["values"]
            self.selected_produk_id = item_data[0]

            self.ent_nama.delete(0, tk.END)
            self.ent_nama.insert(0, item_data[2])

            kat_id = int(item_data[1])
            self.cmb_kategori.current(kat_id - 1)

            harga_clean = str(item_data[3]).replace("Rp ", "").replace(",", "")
            self.ent_harga.delete(0, tk.END)
            self.ent_harga.insert(0, harga_clean)

            self.ent_stok.delete(0, tk.END)
            self.ent_stok.insert(0, item_data[4])

            self.lbl_img_name.config(text=str(item_data[5]))
            self.selected_image_path = None

    def tambah_menu(self):
        nama = self.ent_nama.get().strip()
        harga = self.ent_harga.get().strip()
        stok = self.ent_stok.get().strip()
        kategori_str = self.cmb_kategori.get()
        id_kategori = int(kategori_str.split(" - ")[0])

        if not nama or not harga or not stok:
            messagebox.showwarning("Peringatan", "Nama, harga, dan stok wajib diisi!")
            return

        nama_file_gambar = "default.jpg"
        if self.selected_image_path:
            nama_file_gambar = os.path.basename(self.selected_image_path)
            tujuan_folder = os.path.join(get_app_dir(), "img")
            os.makedirs(tujuan_folder, exist_ok=True)
            shutil.copy(self.selected_image_path, os.path.join(tujuan_folder, nama_file_gambar))

        try:
            db = connect_db()
            cursor = db.cursor()
            query = "INSERT INTO produk (id_kategori, nama_produk, harga, stok, gambar) VALUES (?, ?, ?, ?, ?)"
            cursor.execute(query, (id_kategori, nama, int(harga), int(stok), nama_file_gambar))
            db.commit()
            db.close()

            messagebox.showinfo("Sukses", "Menu baru berhasil ditambahkan!")
            self.load_data()
            self.reset_form()
        except Exception as e:
            messagebox.showerror("Error", f"Gagal menyimpan ke database: {e}")

    def update_menu(self):
        if not self.selected_produk_id:
            messagebox.showwarning("Peringatan", "Pilih menu yang ingin di-update dari tabel di sebelah kanan!")
            return

        nama = self.ent_nama.get().strip()
        harga = self.ent_harga.get().strip()
        stok = self.ent_stok.get().strip()
        kategori_str = self.cmb_kategori.get()
        id_kategori = int(kategori_str.split(" - ")[0])

        try:
            db = connect_db()
            cursor = db.cursor()

            if self.selected_image_path:
                nama_file_gambar = os.path.basename(self.selected_image_path)
                tujuan_folder = os.path.join(get_app_dir(), "img")
                os.makedirs(tujuan_folder, exist_ok=True)
                shutil.copy(self.selected_image_path, os.path.join(tujuan_folder, nama_file_gambar))

                query = "UPDATE produk SET id_kategori=?, nama_produk=?, harga=?, stok=?, gambar=? WHERE id_produk=?"
                cursor.execute(query, (id_kategori, nama, int(harga), int(stok), nama_file_gambar, self.selected_produk_id))
            else:
                query = "UPDATE produk SET id_kategori=?, nama_produk=?, harga=?, stok=? WHERE id_produk=?"
                cursor.execute(query, (id_kategori, nama, int(harga), int(stok), self.selected_produk_id))

            db.commit()
            db.close()

            messagebox.showinfo("Sukses", "Menu berhasil diperbarui!")
            self.load_data()
            self.reset_form()
        except Exception as e:
            messagebox.showerror("Error", f"Gagal memperbarui menu: {e}")

    def hapus_menu(self):
        if not self.selected_produk_id:
            messagebox.showwarning("Peringatan", "Pilih menu yang ingin dihapus dari tabel!")
            return

        konfirmasi = messagebox.askyesno("Konfirmasi", "Apakah kamu yakin ingin menghapus menu ini?")
        if konfirmasi:
            try:
                db = connect_db()
                cursor = db.cursor()
                cursor.execute("DELETE FROM produk WHERE id_produk = ?", (self.selected_produk_id,))
                db.commit()
                db.close()

                messagebox.showinfo("Sukses", "Menu berhasil dihapus!")
                self.load_data()
                self.reset_form()
            except Exception as e:
                messagebox.showerror("Error", f"Gagal menghapus menu: {e}")

    def reset_form(self):
        self.selected_produk_id = None
        self.selected_image_path = None
        self.ent_nama.delete(0, tk.END)
        self.ent_harga.delete(0, tk.END)
        self.ent_stok.delete(0, tk.END)
        self.cmb_kategori.current(0)
        self.lbl_img_name.config(text="Belum ada file")


if __name__ == "__main__":
    root = tk.Tk()
    app = MenuAdminApp(root)
    root.mainloop()