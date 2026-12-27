import pytest
from fastapi.testclient import TestClient

from uygulama import ana, siniflandir as sn, veritabani as vt
from uygulama.gizle import gizle


@pytest.fixture
def istemci(tmp_path, monkeypatch):
    monkeypatch.setattr(vt, "YOL", str(tmp_path / "t.db"))
    monkeypatch.setattr(sn, "anahtar", lambda: "")
    monkeypatch.setattr(ana, "mesaj_siniri", ana.Sinir(30, 60))
    with TestClient(ana.app) as c:
        yield c


def test_mesaj_yonlendirilir(istemci):
    r = istemci.post("/mesajlar", json={"metin": "Kargo hâlâ gelmedi, paket nerede?"})
    assert r.status_code == 201
    assert (r.json()["konu"], r.json()["birim"], r.json()["yontem"]) == ("kargo", "Lojistik", "kural")


def test_gemini_hata_verirse_mesaj_kaybolmaz(istemci, monkeypatch):
    def patla(_):
        raise RuntimeError
    monkeypatch.setattr(sn, "anahtar", lambda: "x")
    monkeypatch.setattr(sn, "gemini", patla)
    assert istemci.post("/mesajlar", json={"metin": "faturam gelmedi"}).json()["yontem"] == "kural"


def test_kisisel_bilgi_maskelenir(istemci):
    m = "Beni 0532 123 45 67 ya da ali.veli@ornek.com.tr adresinden arayın, kartım 4111 1111 1111 1111"
    t = istemci.post("/mesajlar", json={"metin": m}).json()["metin"]
    assert "[telefon]" in t and "[e-posta]" in t and "[kart no]" in t and "4111" not in t


def test_maskeleme_siradan_sayilara_dokunmaz():
    m = "Sipariş 48213, 1500 TL, 12 gün oldu"
    assert gizle(m) == m


def test_duzeltme_kaydedilir_ve_listeden_suzulur(istemci):
    id = istemci.post("/mesajlar", json={"metin": "kargo gelmedi"}).json()["id"]
    r = istemci.patch(f"/mesajlar/{id}", json={"konu": "odeme"})
    assert r.json()["birim"] == "Muhasebe"
    assert istemci.get("/istatistik").json()["duzeltilen"] == 1
    assert id in [m["id"] for m in istemci.get("/mesajlar", params={"konu": "odeme"}).json()]


def test_ziyaretciler_birbirini_goremez(istemci):
    id = istemci.post("/mesajlar", json={"metin": "gizli mesajım"}).json()["id"]
    istemci.cookies.clear()
    assert "gizli mesajım" not in istemci.get("/mesajlar").text
    assert istemci.patch(f"/mesajlar/{id}", json={"durum": "kapali"}).status_code == 404


def test_hatali_istekler(istemci):
    assert istemci.post("/mesajlar", json={"metin": "   "}).status_code == 422
    assert istemci.get("/mesajlar", params={"konu": "x' OR 1=1"}).status_code == 422


def test_oncelik():
    assert sn.oncelik("adaptör patladı", "bilgi", 0.1) == "yuksek"
    assert sn.oncelik("bozuldu", "teknik", 0.95) == "yuksek"
    assert sn.oncelik("teşekkürler", "diger", 0.1) == "dusuk"
    assert sn.oncelik("kargom nerede", "kargo", 0.5) == "normal"


def test_istek_siniri(istemci, monkeypatch):
    monkeypatch.setattr(ana, "mesaj_siniri", ana.Sinir(1, 60))
    assert istemci.post("/mesajlar", json={"metin": "merhaba"}).status_code == 201
    assert istemci.post("/mesajlar", json={"metin": "merhaba"}).status_code == 429
