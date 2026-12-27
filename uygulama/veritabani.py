"""SQLite işlemleri. SQL sorguları burada, web kodu ana.py dosyasında."""
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

YOL = os.environ.get("VERITABANI", str(Path(__file__).resolve().parent.parent / "mesajlar.db"))

SEMA = """
CREATE TABLE IF NOT EXISTS mesajlar (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    oturum    TEXT NOT NULL,
    metin     TEXT NOT NULL,
    ozet      TEXT NOT NULL DEFAULT '',
    konu      TEXT NOT NULL,
    skor      REAL NOT NULL,
    oncelik   TEXT NOT NULL CHECK (oncelik IN ('yuksek', 'normal', 'dusuk')),
    durum     TEXT NOT NULL DEFAULT 'acik' CHECK (durum IN ('acik', 'kapali')),
    yontem    TEXT NOT NULL,
    zaman     TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS ix_mesaj_oturum ON mesajlar (oturum, konu, durum);
-- Temsilcinin yaptığı her konu düzeltmesi saklanır: sistemin nerede yanıldığını gösterir.
CREATE TABLE IF NOT EXISTS duzeltmeler (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    mesaj_id  INTEGER NOT NULL REFERENCES mesajlar (id) ON DELETE CASCADE,
    eski_konu TEXT NOT NULL,
    yeni_konu TEXT NOT NULL,
    zaman     TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


@contextmanager
def baglan():
    b = sqlite3.connect(YOL, timeout=10)
    b.row_factory = sqlite3.Row
    b.execute("PRAGMA foreign_keys = ON")
    try:
        with b:  # hata olursa işlem geri alınır
            yield b
    finally:
        b.close()


def kur():
    with baglan() as b:
        b.executescript(SEMA)


def ekle(oturum, metin, ozet, konu, skor, oncelik, yontem):
    with baglan() as b:
        c = b.execute("INSERT INTO mesajlar (oturum, metin, ozet, konu, skor, oncelik, yontem) "
                      "VALUES (?, ?, ?, ?, ?, ?, ?)", (oturum, metin, ozet, konu, skor, oncelik, yontem))
        return dict(b.execute("SELECT * FROM mesajlar WHERE id = ?", (c.lastrowid,)).fetchone())


def listele(oturum, konu=None, durum=None, oncelik=None, adet=50, atla=0):
    kosul, deger = ["oturum = ?"], [oturum]
    for ad, d in (("konu", konu), ("durum", durum), ("oncelik", oncelik)):
        if d:
            kosul.append(f"{ad} = ?")  # sütun adı sabit listeden gelir, değer parametreyle gider
            deger.append(d)
    with baglan() as b:
        return [dict(s) for s in b.execute(
            f"SELECT * FROM mesajlar WHERE {' AND '.join(kosul)} "
            "ORDER BY durum = 'kapali', CASE oncelik WHEN 'yuksek' THEN 0 WHEN 'normal' THEN 1 ELSE 2 END, id DESC "
            "LIMIT ? OFFSET ?", (*deger, adet, atla))]


def getir(oturum, id):
    with baglan() as b:
        s = b.execute("SELECT * FROM mesajlar WHERE id = ? AND oturum = ?", (id, oturum)).fetchone()
        return dict(s) if s else None


def guncelle(oturum, id, konu, durum, oncelik):
    with baglan() as b:
        eski = b.execute("SELECT konu FROM mesajlar WHERE id = ? AND oturum = ?", (id, oturum)).fetchone()
        if eski["konu"] != konu:
            b.execute("INSERT INTO duzeltmeler (mesaj_id, eski_konu, yeni_konu) VALUES (?, ?, ?)",
                      (id, eski["konu"], konu))
        b.execute("UPDATE mesajlar SET konu = ?, durum = ?, oncelik = ? WHERE id = ?", (konu, durum, oncelik, id))
    return getir(oturum, id)


def istatistik(oturum):
    with baglan() as b:
        birimler = [dict(s) for s in b.execute(
            "SELECT konu, COUNT(*) AS toplam, SUM(durum = 'acik') AS acik, "
            "SUM(durum = 'acik' AND oncelik = 'yuksek') AS acil "
            "FROM mesajlar WHERE oturum = ? GROUP BY konu", (oturum,))]
        duzeltilen = b.execute(
            "SELECT COUNT(DISTINCT d.mesaj_id) FROM duzeltmeler d JOIN mesajlar m ON m.id = d.mesaj_id "
            "WHERE m.oturum = ?", (oturum,)).fetchone()[0]
    return {"konular": birimler, "duzeltilen": duzeltilen}


def eskileri_sil():
    """Demo verisi 24 saat sonra silinir."""
    with baglan() as b:
        b.execute("DELETE FROM mesajlar WHERE zaman < datetime('now', '-1 day')")
