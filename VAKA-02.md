# Vaka 02 · Kahve paketleme ve 12.15 sevkiyatı

İki eş paketleme hattı 08.00'de başlıyor. Sekiz parti hazır. Son paketin 12.15'e kadar hazır olması gerekiyor. Amaç son partiyi olabildiğince erken bitirmek. Her parti tek hatta, bölünmeden işleniyor. Geçiş süreleri ve yükleme süresi model dışında.

| Plan | Hat A | Hat B | Toplam geçen süre | Bitiş | 12.15'e göre |
|---|---:|---:|---:|---:|---:|
| İlk boşalan hat | 310 dk | 170 dk | 310 dk | 13:10 | 55 dk geç |
| OR-Tools · ilk plan | 270 dk | 210 dk | 270 dk | 12:30 | 15 dk geç |
| QAOA · en iyi ölçüm | 240 dk | 240 dk | 240 dk | 12:00 | 15 dk erken |
| OR-Tools · optimum | 240 dk | 240 dk | 240 dk | 12:00 | 15 dk erken |

## Tanıtımda kullanılabilecek sonuç

OR-Tools'un ilk planı sırayla atamaya göre 40 dakika kazandırdı. QAOA simülasyonunun en iyi planı, bu ilk plana göre 30 dakika (%11.1) daha erken bitti.

OR-Tools tek aramada şu süreleri buldu (dakika) **270 → 250 → 240**. İlk plan çözücünün bir ara sonucudur. Aramayı durdurmadık. Kanıtlanmış optimum 240 dakika. QAOA'nın en iyi planı ile optimum arasındaki fark 0 dakika.

## Parti bazında çizelge

| Parti | Dakika | İlk boşalan | OR-Tools ilk | QAOA en iyi | OR-Tools son |
|---|---:|---|---|---|---|
| Espresso | 60 | A 08:00–09:00 | A 08:00–09:00 | B 08:00–09:00 | A 08:00–09:00 |
| Brezilya | 40 | B 08:00–08:40 | A 09:00–09:40 | A 08:00–08:40 | B 08:00–08:40 |
| Kolombiya | 40 | B 08:40–09:20 | A 09:40–10:20 | A 08:40–09:20 | B 08:40–09:20 |
| Filtre | 60 | A 09:00–10:00 | A 10:20–11:20 | B 09:00–10:00 | A 09:00–10:00 |
| Kafeinsiz | 20 | B 09:20–09:40 | B 08:00–08:20 | A 09:20–09:40 | B 09:20–09:40 |
| Türk kahvesi | 70 | B 09:40–10:50 | A 11:20–12:30 | B 10:00–11:10 | A 10:00–11:10 |
| Etiyopya | 50 | A 10:00–10:50 | B 08:20–09:10 | B 11:10–12:00 | A 11:10–12:00 |
| Otel harmanı | 140 | A 10:50–13:10 | B 09:10–11:30 | A 09:40–12:00 | B 09:40–12:00 |

## Deneyin sınırları

- Bu sentetik örneği, iki aşamalı iyileşmeyi gösterebildiğimiz için seçtik. Yüzdeler bu vardiyaya özgü. İlk çözüm paket sürümüne göre değişebilir.
- Aynı veri ve hedefle iki bağımsız çözüm aldık. QAOA, OR-Tools'tan başlangıç planı almadı. 8 kübitlik Qiskit devresini CPU üzerinde simüle ettik. 256 ölçümün 27 tanesi optimuma ulaştı (tohum 42). Tüm 256 olası atamanın 10 tanesi optimum.
- Üç tekrarın medyan hesaplama süresi OR-Tools için ilk plandan optimuma kadar toplam 9.196 ms, QAOA simülasyonu için 765.310 ms. Aynı tohum kullanıldı. Doğrulama taraması ve dosya yazımı bu sürelerin dışında.
- Bu örnek kuantum hız avantajı göstermiyor. Dakika cinsinden farklar hatların planlanan bitiş saatlerini ifade ediyor.

## Tekrar çalıştırma

Proje klasöründe PowerShell ile çalıştırın. PDF için Windows Segoe UI yazı tipleri gerekir.

```powershell
.\.venv\Scripts\python.exe sevkiyat.py --pdf
```
