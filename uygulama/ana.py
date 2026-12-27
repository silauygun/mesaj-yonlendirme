"""Web API'si ve panel.  Çalıştırma:  uvicorn uygulama.ana:app --reload"""
import json
import logging
import secrets
import time
from collections import deque
from contextlib import asynccontextmanager
from enum import Enum
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, field_validator

from . import siniflandir as sn
from . import veritabani as vt
from .duygu import ESIK, olumsuzluk
from .gizle import gizle

KLASOR = Path(__file__).parent
kayit = logging.getLogger("uvicorn.error")
Konu = Enum("Konu", {k: k for k in sn.KONULAR}, type=str)
Durum = Enum("Durum", {"acik": "acik", "kapali": "kapali"}, type=str)
Oncelik = Enum("Oncelik", {"yuksek": "yuksek", "normal": "normal", "dusuk": "dusuk"}, type=str)


class Sinir:
    """Belirli sürede en fazla n işleme izin verir. Herkese açık demoda ücretsiz kotayı korur."""

    def __init__(self, n, saniye):
        self.n, self.saniye, self.zamanlar = n, saniye, deque()

    def izin(self):
        simdi = time.monotonic()
        while self.zamanlar and simdi - self.zamanlar[0] > self.saniye:
            self.zamanlar.popleft()
        if len(self.zamanlar) >= self.n:
            return False
        self.zamanlar.append(simdi)
        return True


mesaj_siniri = Sinir(30, 60)
gemini_dakika, gemini_gun = Sinir(12, 60), Sinir(300, 86_400)
ORNEKLER = json.loads((KLASOR / "ornekler.json").read_text(encoding="utf-8"))


@asynccontextmanager
async def yasam(_):
    vt.kur()
    yield


app = FastAPI(title="Akıllı Mesaj Yönlendirme API", version="1.0", lifespan=yasam,
              description="Müşteri mesajını konusuna, duygusuna ve önceliğine göre etiketleyip ilgili birime yönlendirir.")


def oturum(request: Request, response: Response) -> str:
    """Her ziyaretçi yalnızca kendi mesajlarını görür. İlk girişte örnek mesajlar eklenir."""
    o = request.cookies.get("oturum", "")
    if len(o) == 32 and o.isalnum():
        return o
    o = secrets.token_hex(16)
    vt.eskileri_sil()
    for metin, konu, ozet in reversed(ORNEKLER):
        skor = olumsuzluk(metin)
        vt.ekle(o, metin, ozet, konu, skor, sn.oncelik(metin, konu, skor), "ornek")
    guvenli = request.headers.get("x-forwarded-proto", request.url.scheme) == "https"
    response.set_cookie("oturum", o, max_age=86_400, httponly=True, samesite="lax", secure=guvenli)
    return o


Oturum = Annotated[str, Depends(oturum)]


class YeniMesaj(BaseModel):
    metin: str = Field(min_length=3, max_length=1000, examples=["Kargom 5 gündür gelmedi, nerede?"])

    @field_validator("metin")
    @classmethod
    def bos_olmasin(cls, v):
        v = v.strip()
        if len(v) < 3:
            raise ValueError("Mesaj boş olamaz")
        return v


class Degisiklik(BaseModel):
    konu: Konu | None = None
    durum: Durum | None = None


class Mesaj(BaseModel):
    id: int
    metin: str
    ozet: str
    konu: Konu
    konu_adi: str
    birim: str
    duygu: str
    skor: float = Field(description="Olumsuzluk skoru, 0-1. Olasılık değildir.")
    oncelik: Oncelik
    durum: Durum
    yontem: str = Field(description="gemini, kural (yedek) veya ornek")
    zaman: str


def goster(m: dict) -> dict:
    ad, birim, _ = sn.KONULAR[m["konu"]]
    return {**m, "konu_adi": ad, "birim": birim, "duygu": "olumsuz" if m["skor"] >= ESIK else "olumlu"}


def konu_bul(metin):
    """Önce Gemini; anahtar yoksa, kota dolduysa ya da hata olursa kelime kuralları. Mesaj asla kaybolmaz."""
    if sn.anahtar() and gemini_dakika.izin() and gemini_gun.izin():
        try:
            return *sn.gemini(metin), "gemini"
        except Exception as h:
            kayit.warning("Gemini cevap vermedi (%s %s), kurala geçildi", type(h).__name__, getattr(h, "code", ""))
    return sn.kural(metin), "", "kural"


@app.post("/mesajlar", status_code=201, response_model=Mesaj, summary="Mesajı etiketle ve yönlendir")
def mesaj_ekle(yeni: YeniMesaj, o: Oturum):
    if not mesaj_siniri.izin():
        raise HTTPException(429, "Çok fazla istek geldi, bir dakika sonra tekrar dene.")
    metin = gizle(yeni.metin)
    konu, ozet, yontem = konu_bul(metin)
    skor = olumsuzluk(metin)
    return goster(vt.ekle(o, metin, ozet, konu, skor, sn.oncelik(metin, konu, skor), yontem))


@app.get("/mesajlar", response_model=list[Mesaj], summary="Mesajları listele ve süz")
def mesaj_listele(o: Oturum, konu: Konu | None = None, durum: Durum | None = None, oncelik: Oncelik | None = None,
                  adet: Annotated[int, Query(ge=1, le=200)] = 50, atla: Annotated[int, Query(ge=0)] = 0):
    deger = [x.value if x else None for x in (konu, durum, oncelik)]
    return [goster(m) for m in vt.listele(o, *deger, adet, atla)]


@app.patch("/mesajlar/{id}", response_model=Mesaj, summary="Konuyu düzelt ya da mesajı kapat")
def mesaj_guncelle(id: int, d: Degisiklik, o: Oturum):
    m = vt.getir(o, id)
    if not m:
        raise HTTPException(404, "Mesaj bulunamadı")
    konu = d.konu.value if d.konu else m["konu"]
    durum = d.durum.value if d.durum else m["durum"]
    return goster(vt.guncelle(o, id, konu, durum, sn.oncelik(m["metin"], konu, m["skor"])))


@app.get("/istatistik", summary="Birimlere göre özet")
def istatistik(o: Oturum):
    s = vt.istatistik(o)
    sayi = {k["konu"]: k for k in s["konular"]}
    bos = {"toplam": 0, "acik": 0, "acil": 0}
    return {"konular": [{"konu": k, "konu_adi": v[0], "birim": v[1],
                         **{a: sayi.get(k, bos)[a] for a in bos}} for k, v in sn.KONULAR.items()],
            "duzeltilen": s["duzeltilen"]}


@app.get("/saglik", summary="Servis çalışıyor mu?")
def saglik():
    return {"durum": "calisiyor", "gemini_anahtari": bool(sn.anahtar())}


@app.get("/", include_in_schema=False)
def panel():
    return FileResponse(KLASOR / "panel.html")
