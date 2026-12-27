"""Kelime kuralları ile Gemini'yi elle verilen etiketlere göre karşılaştırır.

Çalıştırma:  python -m arac.olc     (önce: python -m arac.etiketle)
"""
import json
import time
from pathlib import Path

from sklearn.metrics import accuracy_score, f1_score

from uygulama import siniflandir as sn
from uygulama.gizle import gizle

from .etiketle import oku

RAPOR = Path(__file__).resolve().parent.parent / "raporlar" / "sonuclar.json"


def gemini_dene(metin, deneme=6):
    for i in range(deneme):
        try:
            return sn.gemini(metin)[0]
        except Exception as h:
            kod = getattr(h, "code", None)
            if i == deneme - 1 or kod in (400, 401, 403):
                raise
            time.sleep(min(60, 5 * 2 ** i))


def ozetle(ad, s, tahmin):
    y = [x["etiket"] for x in s]
    print(f"\n{ad}: doğruluk %{100 * accuracy_score(y, tahmin):.0f}, makro F1 {f1_score(y, tahmin, average='macro'):.2f}")
    sonuc = {"dogruluk": round(accuracy_score(y, tahmin), 3), "makro_f1": round(f1_score(y, tahmin, average="macro"), 3)}
    for k in dict.fromkeys(x["kaynak"] for x in s):
        idx = [i for i, x in enumerate(s) if x["kaynak"] == k]
        d = sum(y[i] == tahmin[i] for i in idx)
        print(f"   {k}: {d}/{len(idx)}")
        sonuc[k] = f"{d}/{len(idx)}"
    sonuc["hatalar"] = [{"metin": x["metin"], "sen": x["etiket"], "sistem": t} for x, t in zip(s, tahmin) if x["etiket"] != t]
    return sonuc


def main():
    s = [x for x in oku() if x["etiket"]]
    if not s:
        raise SystemExit("Etiketli mesaj yok. Önce: python -m arac.etiketle")
    sonuc = {"mesaj": len(s), "kural": ozetle("Kelime kuralları", s, [sn.kural(x["metin"]) for x in s])}
    if sn.anahtar():
        tahmin = []
        for i, x in enumerate(s, 1):
            tahmin.append(gemini_dene(gizle(x["metin"])))
            print(f"\rGemini: {i}/{len(s)}", end="", flush=True)
            time.sleep(4)  # ücretsiz katmanın dakikalık sınırı
        sonuc["gemini"] = ozetle("Gemini", s, tahmin)
        print("\nGemini'nin senden farklı karar verdikleri:")
        for h in sonuc["gemini"]["hatalar"]:
            print(f"   {h['metin'][:90]}\n      sen: {h['sen']}, gemini: {h['sistem']}")
    else:
        print("\nGEMINI_API_KEY yok, yalnızca kurallar ölçüldü.")
    RAPOR.parent.mkdir(exist_ok=True)
    RAPOR.write_text(json.dumps(sonuc, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
