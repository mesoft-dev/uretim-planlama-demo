"""MES iş emirlerini planlayıcıya bağlayan çalışır örnek.

    python mes_ornegi.py
    python mes_ornegi.py yerel/vardiya.json --yontem qaoa --cikti yerel/plan.json

Tüm kayıtlar örnektir. Kod bir MES'e bağlanmaz ve üretim emri yayımlamaz.
"""
import argparse
import json
from pathlib import Path

from planlama import planla, unique_fields


def sureleri_hesapla(emirler: list[dict]) -> dict[str, int]:
    """MES alanlarını {iş emri kodu: toplam dakika} biçimine dönüştür."""
    if not isinstance(emirler, list):
        raise ValueError("emirler bir liste olmalı.")
    sureler = {}
    for no, row in enumerate(emirler, 1):
        if not isinstance(row, dict):
            raise ValueError(f"{no}. iş emri bir JSON nesnesi olmalı.")

        # Kendi sisteminizdeki alan adlarını burada eşleyin.
        # Aynı ürüne ait farklı emirler için ürün kodu yerine emir kodunu kullanın.
        code = row.get("is_emri")
        quantity = row.get("adet")
        seconds = row.get("cevrim_sn")
        if not isinstance(code, str) or not code.strip():
            raise ValueError(f"{no}. satırda is_emri eksik.")
        code = code.strip()
        if code in sureler:
            raise ValueError(f"Tekrarlanan iş emri: {code}")
        if any(type(v) is not int or v <= 0 for v in (quantity, seconds)):
            raise ValueError(f"{code} için adet ve cevrim_sn pozitif tam sayı olmalı.")

        # Bir çevrim bir parça üretir. Sadece toplamı yukarı yuvarlarız.
        # 121 adet × 15 saniye = 1815 saniye. Hat 31 dakika ayrılır.
        sureler[code] = (quantity * seconds + 59) // 60
    return sureler


def vardiya_planla(veri: dict, yontem="or_tools") -> dict:
    """Veriyi dosyadan veya mevcut servisten alan uygulamaların giriş noktası."""
    if not isinstance(veri, dict):
        raise ValueError("Vardiya bir JSON nesnesi olmalı.")
    for field in ("emirler", "hatlar", "baslangic"):
        if field not in veri:
            raise ValueError(f"Eksik vardiya alanı: {field}")
    return planla(
        sureleri_hesapla(veri["emirler"]),
        hatlar=veri["hatlar"],
        baslangic=veri["baslangic"],
        hedef=veri.get("hedef"),
        yontem=yontem,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("dosya", type=Path, nargs="?", default=Path(__file__).with_name("ornek_vardiya.json"))
    parser.add_argument("--yontem", choices=["or_tools", "ilk_bosalan", "qaoa"], default="or_tools")
    parser.add_argument("--cikti", type=Path, help="Planı ayrıca bu JSON dosyasına yaz")
    args = parser.parse_args()
    try:
        data = json.loads(args.dosya.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_fields)
        result = vardiya_planla(data, args.yontem)
        output = json.dumps(result, ensure_ascii=False, indent=2)
        if args.cikti:
            if args.cikti.resolve() == args.dosya.resolve():
                raise ValueError("Girdi ve çıktı için farklı dosyalar seçin.")
            args.cikti.parent.mkdir(parents=True, exist_ok=True)
            args.cikti.write_text(output + "\n", encoding="utf-8")
        print(output)
    except (ValueError, OSError, RuntimeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
