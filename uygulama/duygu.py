"""Duygu skoru: 1. projede (turkce-yorum-analizi) eğitilen TF-IDF modeli."""
import re
from pathlib import Path

import joblib

_paket = joblib.load(Path(__file__).resolve().parent.parent / "model" / "duygu.joblib")
ESIK = _paket["esik"]


def temizle(metin: str) -> str:
    """Eğitimdeki temizliğin aynısı; farklı olsaydı model başka türlü metin görürdü."""
    metin = metin.replace("I", "ı").replace("İ", "i").lower().replace("\u0307", "")
    return re.sub(r"\s+", " ", metin).strip()


def olumsuzluk(metin: str) -> float:
    return round(float(_paket["model"].predict_proba([temizle(metin)])[0, 0]), 3)
