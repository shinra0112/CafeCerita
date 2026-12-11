import sqlite3
import os
import sys


def get_app_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


DB_PATH = os.path.join(get_app_dir(), "cafe_cerita.db")


def connect_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db():
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS kategori (
            id_kategori INTEGER PRIMARY KEY AUTOINCREMENT,
            nama_kategori TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS produk (
            id_produk INTEGER PRIMARY KEY AUTOINCREMENT,
            id_kategori INTEGER,
            nama_produk TEXT NOT NULL,
            harga INTEGER NOT NULL,
            stok INTEGER NOT NULL,
            gambar TEXT,
            FOREIGN KEY (id_kategori) REFERENCES kategori(id_kategori)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id_user INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            role TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transaksi (
            id_transaksi INTEGER PRIMARY KEY AUTOINCREMENT,
            kode_antrian TEXT UNIQUE,
            nama_pelanggan TEXT,
            tipe_pesanan TEXT,
            metode_bayar TEXT,
            total_harga INTEGER NOT NULL,
            status TEXT,
            tanggal TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS detail_transaksi (
            id_detail INTEGER PRIMARY KEY AUTOINCREMENT,
            id_transaksi INTEGER,
            id_produk INTEGER,
            nama_produk TEXT,
            harga INTEGER,
            qty INTEGER NOT NULL,
            subtotal INTEGER,
            FOREIGN KEY (id_transaksi) REFERENCES transaksi(id_transaksi),
            FOREIGN KEY (id_produk) REFERENCES produk(id_produk)
        )
    """)

    cursor.execute("SELECT COUNT(*) AS cnt FROM kategori")
    if cursor.fetchone()["cnt"] == 0:
        cursor.executemany(
            "INSERT INTO kategori (id_kategori, nama_kategori) VALUES (?, ?)",
            [(1, "Coffee"), (2, "Non-Coffee"), (3, "Makanan"), (4, "Cemilan")]
        )

    cursor.execute("SELECT COUNT(*) AS cnt FROM users")
    if cursor.fetchone()["cnt"] == 0:
        cursor.executemany(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            [("admin", "123", "admin"), ("kasir", "123", "kasir")]
        )

    conn.commit()
    conn.close()