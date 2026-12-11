import os
from functools import wraps

from flask import Flask, abort, flash, redirect, render_template, request, send_from_directory, session, url_for
from jinja2 import DictLoader
from werkzeug.utils import secure_filename

from database import connect_db, get_app_dir
from kasir import buat_struk_pdf, simpan_transaksi

IMG_DIR = os.path.join(get_app_dir(), "img")
EKSTENSI_GAMBAR = {".jpg", ".jpeg", ".png"}

TEMPLATES = {
    "base.html": """<!doctype html>
<html lang="id"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#343a40">
<title>{% block title %}Cafe Cerita{% endblock %}</title>
<style>
*{box-sizing:border-box}
body{font-family:"Segoe UI",Roboto,Arial,sans-serif;background:#f4f6f9;margin:0;color:#333;font-size:15px}
header{background:#343a40;color:#fff;padding:10px 15px;display:flex;flex-wrap:wrap;gap:6px;justify-content:space-between;align-items:center;position:sticky;top:0;z-index:10}
header strong{font-size:17px}header .sub{font-weight:normal;opacity:.8}
header a{color:#fff;padding:6px 10px;border:1px solid #6c757d;border-radius:6px;text-decoration:none}
main{padding:12px;max-width:1300px;margin:auto}
.layout{display:grid;gap:12px;grid-template-columns:minmax(0,1fr)}
@media (min-width:900px){.layout.kasir{grid-template-columns:minmax(0,1fr) 380px;align-items:start}.layout.kasir .side{position:sticky;top:64px}
.layout.admin{grid-template-columns:320px minmax(0,1fr);align-items:start}}
.box{background:#fff;border-radius:10px;box-shadow:0 1px 3px rgba(0,0,0,.12);padding:14px}
h2{font-size:16px;margin:0 0 10px}
.btn{border:0;border-radius:8px;padding:10px 14px;min-height:42px;color:#fff;background:#007bff;cursor:pointer;font-weight:bold;font-size:15px;font-family:inherit;text-decoration:none;display:inline-flex;align-items:center;justify-content:center;gap:4px}
.btn:active{filter:brightness(.9)}
.green{background:#28a745}.yellow{background:#ffc107;color:#333}.red{background:#dc3545}.grey{background:#6c757d}.light{background:#e9ecef;color:#333}
.full{width:100%}
.flash{padding:10px 12px;margin:12px 12px 0;background:#fff3cd;border:1px solid #ffe08a;border-radius:8px}
.search{display:flex;gap:8px}
.chips{display:flex;gap:8px;overflow-x:auto;padding:10px 0;margin-bottom:4px;-webkit-overflow-scrolling:touch}
.chips .btn{white-space:nowrap;border-radius:20px;min-height:38px;padding:8px 14px;flex:none}
.grid{display:grid;gap:10px;grid-template-columns:repeat(auto-fill,minmax(140px,1fr))}
.card{margin:0}
.card button{width:100%;height:100%;border:1px solid #e3e6ea;border-radius:10px;background:#fff;padding:8px;cursor:pointer;display:flex;flex-direction:column;gap:4px;font:inherit;color:inherit;text-align:center}
.card button:disabled{opacity:.5;cursor:not-allowed}
.card img,.noimg{width:100%;aspect-ratio:1/1;object-fit:cover;border-radius:8px;background:#f1f3f5}
.noimg{color:#868e96;display:flex;align-items:center;justify-content:center}
.card .nama{font-weight:bold;flex:1}
.card .stok{font-size:12px;color:#777}
.card .harga{background:#007bff;color:#fff;border-radius:6px;padding:6px;font-weight:bold}
.item{display:flex;align-items:center;gap:8px;padding:10px 0;border-bottom:1px solid #f1f3f5}
.item .info{flex:1;min-width:0}.item small{color:#888}
.qty{display:flex;align-items:center;gap:6px}.qty form{margin:0}.qty .btn{width:40px;padding:0}
.qty span{min-width:22px;text-align:center;font-weight:bold}
.sub-total{min-width:85px;text-align:right;font-weight:bold}
.pay{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:8px 0}
.pay input{position:absolute;opacity:0}
.pay span{display:block;text-align:center;padding:10px;border:2px solid #dee2e6;border-radius:8px;font-weight:bold;cursor:pointer}
.pay input:checked+span{border-color:#007bff;background:#e7f1ff;color:#007bff}
.pay input:focus-visible+span{outline:2px solid #007bff}
.total{display:flex;justify-content:space-between;font-size:18px;font-weight:bold;margin:12px 0}.total b{color:#007bff}
.cartbar{position:sticky;bottom:0;padding:10px 12px;background:#fff;box-shadow:0 -2px 6px rgba(0,0,0,.1);z-index:10}
@media (min-width:900px){.cartbar{display:none}}
label{display:block;font-weight:bold;margin:10px 0 4px}
input,select{width:100%;padding:10px;font-size:16px;border:1px solid #ced4da;border-radius:8px;background:#fff}
.table-wrap{overflow-x:auto}
table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #eee;padding:8px 6px;text-align:left;vertical-align:middle}
.aksi{display:flex;gap:6px}.aksi form{margin:0}
@media (max-width:600px){.hide-sm{display:none}.aksi{flex-direction:column}.aksi .btn{width:100%}}
</style></head><body>
<header><strong>CAFE CERITA {% block heading %}{% endblock %}</strong>
{% if session.username %}<span>{{ session.username }} ({{ session.role }}) <a href="{{ url_for('logout') }}">Logout</a></span>{% endif %}
</header>
{% for m in get_flashed_messages() %}<div class="flash" role="alert">{{ m }}</div>{% endfor %}
{% block content %}{% endblock %}
</body></html>""",

    "login.html": """{% extends "base.html" %}{% block title %}Login - Cafe Cerita{% endblock %}
{% block content %}<main><form method="post" class="box" style="max-width:360px;margin:40px auto">
<h2 style="text-align:center">Login</h2>
<label for="u">Username</label><input id="u" name="username" required autofocus autocomplete="username" autocapitalize="none">
<label for="p">Password</label><input id="p" name="password" type="password" required autocomplete="current-password">
<p><button class="btn green full">LOGIN</button></p></form></main>{% endblock %}""",

    "kasir.html": """{% extends "base.html" %}{% block title %}Cafe Cerita - Sistem Kasir{% endblock %}
{% block heading %}<span class="sub">Kasir</span>{% endblock %}
{% block content %}<main class="layout kasir">
<section class="box">
<form method="get" class="search"><input type="search" name="q" value="{{ q }}" placeholder="Cari menu..." aria-label="Cari menu">
{% if kat %}<input type="hidden" name="kat" value="{{ kat }}">{% endif %}<button class="btn">Cari</button></form>
<nav class="chips" aria-label="Kategori">
<a class="btn {{ '' if not kat else 'light' }}" href="{{ url_for('kasir', q=q or None) }}">Semua</a>
{% for k in kategori %}<a class="btn {{ '' if kat == k.id_kategori else 'light' }}" href="{{ url_for('kasir', q=q or None, kat=k.id_kategori) }}">{{ k.nama_kategori }}</a>{% endfor %}
</nav>
<div class="grid">{% for p in produk %}
<form method="post" action="{{ url_for('tambah_item', p_id=p.id_produk) }}" class="card">
<input type="hidden" name="q" value="{{ q }}"><input type="hidden" name="kat" value="{{ kat or '' }}">
<button {{ 'disabled' if p.stok <= 0 }} aria-label="Tambah {{ p.nama_produk }}">
{% if p.ada_gambar %}<img src="{{ url_for('gambar', filename=p.gambar) }}" alt="" loading="lazy">{% else %}<div class="noimg">No Image</div>{% endif %}
<span class="nama">{{ p.nama_produk }}</span><span class="stok">{{ 'Habis' if p.stok <= 0 else 'Stok: ' ~ p.stok }}</span>
<span class="harga">Rp {{ "{:,}".format(p.harga) }}</span></button></form>
{% else %}<p>Tidak ada menu.</p>{% endfor %}</div>
</section>
<section class="box side" id="keranjang">
<h2>Keranjang <small style="font-weight:normal;color:#777">- Petugas: {{ session.username }}</small></h2>
{% if struk %}<p><a class="btn grey full" href="{{ url_for('struk', kode=struk) }}" target="_blank">Buka Struk PDF {{ struk }}</a></p>{% endif %}
{% for it in cart %}<div class="item"><div class="info"><strong>{{ it.nama }}</strong><br><small>Rp {{ "{:,}".format(it.harga) }}</small></div>
<div class="qty">
<form method="post" action="{{ url_for('kurang_item', p_id=it.id_produk) }}"><input type="hidden" name="q" value="{{ q }}"><input type="hidden" name="kat" value="{{ kat or '' }}"><button class="btn light" aria-label="Kurangi {{ it.nama }}">-</button></form>
<span>{{ it.qty }}</span>
<form method="post" action="{{ url_for('tambah_item', p_id=it.id_produk) }}"><input type="hidden" name="q" value="{{ q }}"><input type="hidden" name="kat" value="{{ kat or '' }}"><button class="btn light" aria-label="Tambah {{ it.nama }}">+</button></form>
</div><div class="sub-total">Rp {{ "{:,}".format(it.subtotal) }}</div></div>
{% else %}<p style="color:#777">Keranjang kosong. Ketuk menu untuk menambah.</p>{% endfor %}
<form method="post" action="{{ url_for('bayar') }}">
<label>Metode Pembayaran</label>
<div class="pay">{% for m in ["Cash", "Bank", "QRIS"] %}<label style="margin:0"><input type="radio" name="metode" value="{{ m }}" {{ 'checked' if loop.first }}><span>{{ m }}</span></label>{% endfor %}</div>
<div class="total"><span>Total</span><b>Rp {{ "{:,}".format(total) }}</b></div>
<button class="btn green full" style="min-height:50px">Bayar Rp {{ "{:,}".format(total) }}</button></form>
</section></main>
{% if cart %}<div class="cartbar"><a class="btn green full" href="#keranjang">Keranjang ({{ cart|sum(attribute='qty') }}) - Rp {{ "{:,}".format(total) }}</a></div>{% endif %}
{% endblock %}""",

    "admin.html": """{% extends "base.html" %}{% block title %}Cafe Cerita - Panel Admin{% endblock %}
{% block heading %}<span class="sub">Admin</span>{% endblock %}
{% block content %}<main class="layout admin">
<form method="post" action="{{ url_for('admin_simpan') }}" enctype="multipart/form-data" class="box" id="form">
<h2>{{ 'Update' if edit else 'Tambah' }} Menu</h2>
{% if edit %}<input type="hidden" name="id_produk" value="{{ edit.id_produk }}">{% endif %}
<label for="nama">Nama Menu</label><input id="nama" name="nama" required value="{{ edit.nama_produk if edit }}">
<label for="kat">Kategori</label><select id="kat" name="id_kategori">
{% for k in kategori %}<option value="{{ k.id_kategori }}" {{ 'selected' if edit and edit.id_kategori == k.id_kategori }}>{{ k.id_kategori }} - {{ k.nama_kategori }}</option>{% endfor %}</select>
<label for="harga">Harga (Rp)</label><input id="harga" name="harga" type="number" inputmode="numeric" min="0" required value="{{ edit.harga if edit }}">
<label for="stok">Stok</label><input id="stok" name="stok" type="number" inputmode="numeric" min="0" required value="{{ edit.stok if edit }}">
<label for="gambar">File Gambar (.jpg/.png)</label><input id="gambar" name="gambar" type="file" accept=".jpg,.jpeg,.png">
{% if edit %}<small>Sekarang: {{ edit.gambar }}</small>{% endif %}
<p style="display:flex;gap:8px"><button class="btn {{ 'yellow' if edit else 'green' }}" style="flex:1">{{ 'Update' if edit else 'Tambah' }}</button>
<a class="btn grey" href="{{ url_for('admin') }}">Reset Form</a></p></form>
<section class="box"><h2>Daftar Menu Tersedia di Database</h2>
<div class="table-wrap"><table><tr><th class="hide-sm">ID</th><th class="hide-sm">Kat</th><th>Nama Menu</th><th>Harga</th><th>Stok</th><th class="hide-sm">File Gambar</th><th></th></tr>
{% for p in produk %}<tr><td class="hide-sm">{{ p.id_produk }}</td><td class="hide-sm">{{ p.id_kategori }}</td><td>{{ p.nama_produk }}</td>
<td style="white-space:nowrap">Rp {{ "{:,}".format(p.harga) }}</td><td>{{ p.stok }}</td><td class="hide-sm">{{ p.gambar }}</td>
<td><div class="aksi"><a class="btn yellow" href="{{ url_for('admin', edit=p.id_produk) }}#form">Edit</a>
<form method="post" action="{{ url_for('admin_hapus', p_id=p.id_produk) }}" onsubmit="return confirm('Apakah kamu yakin ingin menghapus menu ini?')">
<button class="btn red">Hapus</button></form></div></td></tr>{% endfor %}</table></div></section>
</main>{% endblock %}""",
}

app = Flask(__name__)
app.secret_key = os.urandom(32)  # sesi web reset tiap aplikasi di-restart
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"  # cegah POST lintas situs memakai sesi login
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
app.jinja_loader = DictLoader(TEMPLATES)


def butuh_role(role):
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if "username" not in session:
                return redirect(url_for("login"))
            if session.get("role") != role:
                abort(403)
            return view(*args, **kwargs)
        return wrapper
    return decorator


def ambil_kategori(cursor):
    cursor.execute("SELECT * FROM kategori ORDER BY id_kategori")
    return cursor.fetchall()


def kembali_ke_kasir():
    return redirect(url_for("kasir", q=request.form.get("q") or None, kat=request.form.get("kat") or None))


@app.route("/")
def index():
    if "username" not in session:
        return redirect(url_for("login"))
    return redirect(url_for("admin" if session["role"] == "admin" else "kasir"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        db = connect_db()
        user = db.execute(
            "SELECT username, role FROM users WHERE username = ? AND password = ?", (username, password)
        ).fetchone()
        db.close()
        if user:
            session.clear()
            session["username"] = user["username"]
            session["role"] = "admin" if str(user["role"]).lower() == "admin" else "kasir"
            session["cart"] = {}
            return redirect(url_for("index"))
        flash("Username atau Password salah!")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/img/<path:filename>")
def gambar(filename):
    return send_from_directory(IMG_DIR, filename)


@app.route("/kasir")
@butuh_role("kasir")
def kasir():
    q = request.args.get("q", "").strip()
    kat = request.args.get("kat", type=int)

    sql, params = "SELECT * FROM produk WHERE nama_produk LIKE ?", [f"%{q}%"]
    if kat is not None:
        sql += " AND id_kategori = ?"
        params.append(kat)

    db = connect_db()
    cursor = db.cursor()
    kategori = ambil_kategori(cursor)
    produk = [dict(p) for p in cursor.execute(sql, params).fetchall()]

    cart = []
    for p_id, qty in session.get("cart", {}).items():
        p = cursor.execute("SELECT nama_produk, harga FROM produk WHERE id_produk = ?", (int(p_id),)).fetchone()
        if p:
            cart.append({"id_produk": int(p_id), "nama": p["nama_produk"], "harga": p["harga"],
                         "qty": qty, "subtotal": p["harga"] * qty})
    db.close()

    for p in produk:
        p["ada_gambar"] = bool(p["gambar"]) and os.path.exists(os.path.join(IMG_DIR, p["gambar"]))

    return render_template("kasir.html", q=q, kat=kat, kategori=kategori, produk=produk, struk=session.pop("struk", None),
                           cart=cart, total=sum(it["subtotal"] for it in cart))


@app.route("/kasir/tambah/<int:p_id>", methods=["POST"])
@butuh_role("kasir")
def tambah_item(p_id):
    db = connect_db()
    p = db.execute("SELECT nama_produk, stok FROM produk WHERE id_produk = ?", (p_id,)).fetchone()
    db.close()
    if p is None:
        abort(404)

    cart = session.get("cart", {})
    qty = cart.get(str(p_id), 0) + 1
    if p["stok"] <= 0:
        flash(f"Maaf, stok {p['nama_produk']} sedang habis!")
    elif qty > p["stok"]:
        flash(f"Stok {p['nama_produk']} hanya tersisa {p['stok']}!")
    else:
        cart[str(p_id)] = qty
        session["cart"] = cart
    return kembali_ke_kasir()


@app.route("/kasir/kurang/<int:p_id>", methods=["POST"])
@butuh_role("kasir")
def kurang_item(p_id):
    cart = session.get("cart", {})
    if str(p_id) in cart:
        cart[str(p_id)] -= 1
        if cart[str(p_id)] <= 0:
            del cart[str(p_id)]
        session["cart"] = cart
    return kembali_ke_kasir()


@app.route("/kasir/bayar", methods=["POST"])
@butuh_role("kasir")
def bayar():
    cart = session.get("cart", {})
    if not cart:
        flash("Keranjang masih kosong!")
        return redirect(url_for("kasir"))

    metode = request.form.get("metode", "Cash")
    if metode not in ("Cash", "Bank", "QRIS"):
        abort(400)

    try:
        kode, waktu, total, items = simpan_transaksi({int(k): v for k, v in cart.items()}, metode)
    except Exception as e:
        flash(f"Gagal menyimpan transaksi: {e}")
        return redirect(url_for("kasir"))

    session["cart"] = {}
    try:
        buat_struk_pdf(kode, waktu, session["username"], metode, total, items)
        session["struk"] = kode
        flash(f"No. Antrian: {kode}. Pembayaran Rp {total:,} via {metode} berhasil!")
    except Exception as e:
        flash(f"No. Antrian: {kode}. Transaksi berhasil disimpan, namun gagal mencetak PDF: {e}")
    return redirect(url_for("kasir"))


@app.route("/struk/<kode>")
def struk(kode):
    if "username" not in session:
        return redirect(url_for("login"))
    return send_from_directory(get_app_dir(), f"struk_{secure_filename(kode)}.pdf")


@app.route("/admin")
@butuh_role("admin")
def admin():
    db = connect_db()
    cursor = db.cursor()
    kategori = ambil_kategori(cursor)
    produk = cursor.execute("SELECT * FROM produk").fetchall()
    edit_id = request.args.get("edit", type=int)
    edit = cursor.execute("SELECT * FROM produk WHERE id_produk = ?", (edit_id,)).fetchone() if edit_id else None
    db.close()
    return render_template("admin.html", kategori=kategori, produk=produk, edit=edit)


@app.route("/admin/simpan", methods=["POST"])
@butuh_role("admin")
def admin_simpan():
    nama = request.form.get("nama", "").strip()
    try:
        id_kategori = int(request.form["id_kategori"])
        harga = int(request.form["harga"])
        stok = int(request.form["stok"])
        id_produk = int(request.form["id_produk"]) if request.form.get("id_produk") else None
    except (KeyError, ValueError):
        flash("Kategori, harga, dan stok harus berupa angka!")
        return redirect(url_for("admin"))
    if not nama or harga < 0 or stok < 0:
        flash("Nama, harga, dan stok wajib diisi dengan benar!")
        return redirect(url_for("admin"))

    nama_file_gambar = None
    file = request.files.get("gambar")
    if file and file.filename:
        nama_file_gambar = secure_filename(file.filename)
        if os.path.splitext(nama_file_gambar)[1].lower() not in EKSTENSI_GAMBAR:
            flash("File gambar harus .jpg, .jpeg, atau .png!")
            return redirect(url_for("admin"))
        os.makedirs(IMG_DIR, exist_ok=True)
        file.save(os.path.join(IMG_DIR, nama_file_gambar))

    db = connect_db()
    if id_produk is None:
        db.execute(
            "INSERT INTO produk (id_kategori, nama_produk, harga, stok, gambar) VALUES (?, ?, ?, ?, ?)",
            (id_kategori, nama, harga, stok, nama_file_gambar or "default.jpg")
        )
        flash("Menu baru berhasil ditambahkan!")
    elif nama_file_gambar:
        db.execute(
            "UPDATE produk SET id_kategori=?, nama_produk=?, harga=?, stok=?, gambar=? WHERE id_produk=?",
            (id_kategori, nama, harga, stok, nama_file_gambar, id_produk)
        )
        flash("Menu berhasil diperbarui!")
    else:
        db.execute(
            "UPDATE produk SET id_kategori=?, nama_produk=?, harga=?, stok=? WHERE id_produk=?",
            (id_kategori, nama, harga, stok, id_produk)
        )
        flash("Menu berhasil diperbarui!")
    db.commit()
    db.close()
    return redirect(url_for("admin"))


@app.route("/admin/hapus/<int:p_id>", methods=["POST"])
@butuh_role("admin")
def admin_hapus(p_id):
    db = connect_db()
    try:
        db.execute("DELETE FROM produk WHERE id_produk = ?", (p_id,))
        db.commit()
        flash("Menu berhasil dihapus!")
    except Exception as e:
        flash(f"Gagal menghapus menu: {e}")
    finally:
        db.close()
    return redirect(url_for("admin"))


if __name__ == "__main__":
    from database import init_db
    init_db()
    app.run(debug=False)
