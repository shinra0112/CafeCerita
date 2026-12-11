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
<title>{% block title %}Cafe Cerita{% endblock %}</title>
<style>
body{font-family:"Segoe UI",Arial,sans-serif;background:#f4f6f9;margin:0;color:#333}
header{background:#343a40;color:#fff;padding:12px 20px;display:flex;justify-content:space-between;align-items:center}
header a{color:#fff}
main{padding:15px;display:flex;gap:15px;flex-wrap:wrap}
.box{background:#fff;border:1px solid #ccc;padding:15px}
.btn{border:0;padding:6px 12px;color:#fff;background:#007bff;cursor:pointer;font-weight:bold;text-decoration:none;display:inline-block}
.green{background:#28a745}.yellow{background:#ffc107;color:#333}.red{background:#dc3545}.grey{background:#6c757d}.light{background:#e9ecef;color:#333}
.flash{padding:8px 12px;margin:10px 15px 0;background:#fff3cd;border:1px solid #ffe08a}
.grid{display:flex;flex-wrap:wrap;gap:12px}
.card{width:165px;border:1px solid #ccc;text-align:center;padding:8px;background:#fff}
.card img{width:110px;height:100px;object-fit:cover}
.noimg{width:110px;height:100px;margin:auto;background:#f1f3f5;color:#868e96;display:flex;align-items:center;justify-content:center}
table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #eee;padding:6px;text-align:left}
label{display:block;font-weight:bold;margin-top:10px}input,select{width:100%;padding:5px;box-sizing:border-box}
</style></head><body>
<header><strong>CAFE CERITA {% block heading %}{% endblock %}</strong>
{% if session.username %}<span>{{ session.username }} ({{ session.role }}) | <a href="{{ url_for('logout') }}">Logout</a></span>{% endif %}
</header>
{% for m in get_flashed_messages() %}<div class="flash" role="alert">{{ m }}</div>{% endfor %}
{% block content %}{% endblock %}
</body></html>""",

    "login.html": """{% extends "base.html" %}{% block title %}Login - Cafe Cerita{% endblock %}
{% block content %}<main style="justify-content:center"><form method="post" class="box" style="width:300px">
<label for="u">Username:</label><input id="u" name="username" required autofocus>
<label for="p">Password:</label><input id="p" name="password" type="password" required>
<p><button class="btn green" style="width:100%">LOGIN</button></p></form></main>{% endblock %}""",

    "kasir.html": """{% extends "base.html" %}{% block title %}Cafe Cerita - Sistem Kasir{% endblock %}
{% block heading %}- Sistem Kasir{% endblock %}
{% block content %}<main>
<section class="box" style="flex:1;min-width:320px">
<form method="get"><input name="q" value="{{ q }}" placeholder="Cari menu..." aria-label="Cari menu">
{% if kat %}<input type="hidden" name="kat" value="{{ kat }}">{% endif %}</form>
<p>
<a class="btn {{ '' if not kat else 'light' }}" href="{{ url_for('kasir', q=q) }}">Semua</a>
{% for k in kategori %}<a class="btn {{ '' if kat == k.id_kategori else 'light' }}" href="{{ url_for('kasir', q=q, kat=k.id_kategori) }}">{{ k.nama_kategori }}</a> {% endfor %}
</p>
<div class="grid">{% for p in produk %}
<form method="post" action="{{ url_for('tambah_item', p_id=p.id_produk) }}" class="card">
<input type="hidden" name="q" value="{{ q }}"><input type="hidden" name="kat" value="{{ kat or '' }}">
{% if p.ada_gambar %}<img src="{{ url_for('gambar', filename=p.gambar) }}" alt="{{ p.nama_produk }}">{% else %}<div class="noimg">No Image</div>{% endif %}
<div><strong>{{ p.nama_produk }}</strong></div><div>Stok: {{ p.stok }}</div>
<button class="btn">Rp {{ "{:,}".format(p.harga) }}</button></form>
{% else %}<p>Tidak ada menu.</p>{% endfor %}</div>
</section>
<section class="box" style="width:400px">
<p><strong>Petugas:</strong> {{ session.username }}</p>
{% if struk %}<p><a class="btn grey" href="{{ url_for('struk', kode=struk) }}" target="_blank">Buka Struk PDF {{ struk }}</a></p>{% endif %}
<table>{% for it in cart %}<tr><td>{{ it.nama }}<br><small>Rp {{ "{:,}".format(it.harga) }}</small></td>
<td style="white-space:nowrap">
<form method="post" action="{{ url_for('kurang_item', p_id=it.id_produk) }}" style="display:inline"><input type="hidden" name="q" value="{{ q }}"><input type="hidden" name="kat" value="{{ kat or '' }}"><button class="btn light" aria-label="Kurangi">-</button></form>
{{ it.qty }}
<form method="post" action="{{ url_for('tambah_item', p_id=it.id_produk) }}" style="display:inline"><input type="hidden" name="q" value="{{ q }}"><input type="hidden" name="kat" value="{{ kat or '' }}"><button class="btn light" aria-label="Tambah">+</button></form>
</td><td style="text-align:right">Rp {{ "{:,}".format(it.subtotal) }}</td></tr>
{% else %}<tr><td>Keranjang kosong.</td></tr>{% endfor %}</table>
<form method="post" action="{{ url_for('bayar') }}">
<label>Metode Pembayaran</label>
{% for m in ["Cash", "Bank", "QRIS"] %}<label style="display:inline;font-weight:normal"><input type="radio" name="metode" value="{{ m }}" style="width:auto" {{ 'checked' if loop.first }}> {{ m }}</label> {% endfor %}
<h3>Total: Rp {{ "{:,}".format(total) }}</h3>
<button class="btn green" style="width:100%;padding:12px">Bayar Rp {{ "{:,}".format(total) }}</button></form>
</section></main>{% endblock %}""",

    "admin.html": """{% extends "base.html" %}{% block title %}Cafe Cerita - Panel Admin{% endblock %}
{% block heading %}- PANEL ADMIN{% endblock %}
{% block content %}<main>
<form method="post" action="{{ url_for('admin_simpan') }}" enctype="multipart/form-data" class="box" style="width:280px">
<strong>{{ 'Update' if edit else 'Tambah' }} Menu</strong>
{% if edit %}<input type="hidden" name="id_produk" value="{{ edit.id_produk }}">{% endif %}
<label for="nama">Nama Menu:</label><input id="nama" name="nama" required value="{{ edit.nama_produk if edit }}">
<label for="kat">Kategori:</label><select id="kat" name="id_kategori">
{% for k in kategori %}<option value="{{ k.id_kategori }}" {{ 'selected' if edit and edit.id_kategori == k.id_kategori }}>{{ k.id_kategori }} - {{ k.nama_kategori }}</option>{% endfor %}</select>
<label for="harga">Harga (Rp):</label><input id="harga" name="harga" type="number" min="0" required value="{{ edit.harga if edit }}">
<label for="stok">Stok:</label><input id="stok" name="stok" type="number" min="0" required value="{{ edit.stok if edit }}">
<label for="gambar">File Gambar (.jpg/.png):</label><input id="gambar" name="gambar" type="file" accept=".jpg,.jpeg,.png">
{% if edit %}<small>Sekarang: {{ edit.gambar }}</small>{% endif %}
<p><button class="btn {{ 'yellow' if edit else 'green' }}">{{ 'Update' if edit else 'Tambah' }}</button>
<a class="btn grey" href="{{ url_for('admin') }}">Reset Form</a></p></form>
<section class="box" style="flex:1;min-width:400px"><strong>Daftar Menu Tersedia di Database</strong>
<table><tr><th>ID</th><th>Kat</th><th>Nama Menu</th><th>Harga</th><th>Stok</th><th>File Gambar</th><th></th></tr>
{% for p in produk %}<tr><td>{{ p.id_produk }}</td><td>{{ p.id_kategori }}</td><td>{{ p.nama_produk }}</td>
<td>Rp {{ "{:,}".format(p.harga) }}</td><td>{{ p.stok }}</td><td>{{ p.gambar }}</td>
<td style="white-space:nowrap"><a class="btn yellow" href="{{ url_for('admin', edit=p.id_produk) }}">Edit</a>
<form method="post" action="{{ url_for('admin_hapus', p_id=p.id_produk) }}" style="display:inline" onsubmit="return confirm('Apakah kamu yakin ingin menghapus menu ini?')">
<button class="btn red">Hapus</button></form></td></tr>{% endfor %}</table></section>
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
