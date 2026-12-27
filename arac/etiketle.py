"""Test mesajlarını elle etiketleme aracı.  Çalıştırma:  python -m arac.etiketle

Sistemin tahmini bilerek gösterilmez; kararı etkilemesin diye.
"""
import csv
from pathlib import Path

from uygulama.siniflandir import KONULAR

DOSYA = Path(__file__).resolve().parent.parent / "test" / "mesajlar.csv"


def oku():
    with open(DOSYA, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def yaz(satirlar):
    with open(DOSYA, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, ["metin", "kaynak", "etiket"], delimiter=";")
        w.writeheader()
        w.writerows(satirlar)


def main():
    s, kodlar = oku(), list(KONULAR)
    i = next((n for n, x in enumerate(s) if not x["etiket"]), len(s))
    print("Her mesaj için ilgili birimin numarasını yaz, Enter'a bas. g = geri dön, q = çık (kaydedilir)")
    while i < len(s):
        print(f"\n[{i + 1}/{len(s)}] {s[i]['metin']}\n")
        for n, k in enumerate(kodlar, 1):
            print(f"  {n}. {KONULAR[k][0]}")
        c = input("Seçimin: ").strip().lower()
        if c == "q":
            break
        if c == "g":
            i = max(0, i - 1)
        elif c in {str(n) for n in range(1, len(kodlar) + 1)}:
            s[i]["etiket"] = kodlar[int(c) - 1]
            yaz(s)
            i += 1
        else:
            print("  1 ile 6 arasında bir sayı, g ya da q yaz.")
    print(f"\nEtiketlenen: {sum(bool(x['etiket']) for x in s)}/{len(s)}")


if __name__ == "__main__":
    main()
