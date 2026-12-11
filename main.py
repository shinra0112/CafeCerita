import argparse
import threading
import tkinter as tk
from tkinter import messagebox
from database import connect_db, init_db


class FormLogin:
    def __init__(self, root):
        init_db()
        self.root = root
        self.root.title("Login - Cafe Cerita")
        self.root.geometry("380x300")
        self.root.resizable(False, False)
        self.root.config(bg="#f8f9fa")

        tk.Label(
            root, text="CAFE CERITA", font=("Arial", 16, "bold"), bg="#f8f9fa", fg="#333"
        ).pack(pady=20)

        frame_form = tk.Frame(root, bg="#f8f9fa")
        frame_form.pack(pady=10)

        tk.Label(frame_form, text="Username:", font=("Arial", 10), bg="#f8f9fa", anchor="w").pack(fill="x")
        self.entry_user = tk.Entry(frame_form, font=("Arial", 11), width=28)
        self.entry_user.pack(pady=(0, 10))

        tk.Label(frame_form, text="Password:", font=("Arial", 10), bg="#f8f9fa", anchor="w").pack(fill="x")
        self.entry_pass = tk.Entry(frame_form, font=("Arial", 11), width=28, show="*")
        self.entry_pass.pack(pady=(0, 15))

        tk.Button(
            root, text="LOGIN", bg="#28a745", fg="white",
            font=("Arial", 11, "bold"), width=22, relief="flat",
            command=self.cek_login
        ).pack(pady=10)

    def cek_login(self):
        username = self.entry_user.get().strip()
        password = self.entry_pass.get().strip()

        if not username or not password:
            messagebox.showwarning("Peringatan", "Username dan Password tidak boleh kosong!")
            return

        try:
            conn = connect_db()
            cursor = conn.cursor()
            cursor.execute(
                "SELECT username, role FROM users WHERE username = ? AND password = ?",
                (username, password)
            )
            user = cursor.fetchone()
            conn.close()

            if user:
                nama_user = user["username"]
                role = str(user["role"]).lower()
                self.root.destroy()

                if role == "admin":
                    from admin import MenuAdminApp
                    admin_root = tk.Tk()
                    app = MenuAdminApp(admin_root)
                    admin_root.mainloop()
                else:
                    from kasir import AplikasiKasir
                    kasir_root = tk.Tk()
                    app = AplikasiKasir(kasir_root, nama_user)
                    kasir_root.mainloop()
            else:
                messagebox.showerror("Gagal", "Username atau Password salah!")
        except Exception as e:
            messagebox.showerror("Database Error", f"Gagal terhubung ke database:\n{e}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Cafe Cerita: mode desktop dan web berjalan bersamaan")
    parser.add_argument("--host", default="127.0.0.1", help="0.0.0.0 agar web bisa dibuka dari perangkat lain di jaringan")
    parser.add_argument("--port", type=int, default=5000)
    args = parser.parse_args()

    init_db()
    from web import app
    threading.Thread(
        target=app.run, kwargs={"host": args.host, "port": args.port, "use_reloader": False}, daemon=True
    ).start()
    print(f"Mode web aktif: http://{args.host}:{args.port}  (tutup jendela desktop untuk menghentikan keduanya)")

    root = tk.Tk()
    login_app = FormLogin(root)
    root.mainloop()