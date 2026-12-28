# İki hatta üretim planlama · Google OR-Tools ve Qiskit

> **Built by [MeSoft](https://mesoft.dev) — Turkey-based On-Premise AI & SAP/ERP Engineering**
> Türkiye genelindeki KOBİ ve fabrikalar için [Fabrika Dijitalleşmesi (TR)](https://mesoft.dev/tr/solutions/fabrika-dijitallesmesi) · [Factory Digitalization (EN)](https://mesoft.dev/en/solutions/factory-digitalization) · [SAP/ERP & Fabrika Otomasyonu Rehberi](https://mesoft.dev/tr/blog/turkiye-sap-erp-entegrasyonu-ve-fabrika-otomasyonu-karsilastirma-rehberi)

Bir vardiyadaki iş emirlerini iki eş hatta dağıtın, son işin ne zaman biteceğini ve sevkiyata kaç dakika kaldığını hesaplayın. Örnekler Python ile yerelde çalışır. Gerçek MES bağlantısı veya kuantum hesabı gerekmez.

**[Müşteri verisine uyarlama](UYARLAMA.md)** · [Örnek vardiya](ornek_vardiya.json) · [Örnek çıktı](ornek_plan.json) · [Tanıtım PDF’si](VAKA-02.pdf)

## Örnek sonuç

[Paketleme örneği](mes_ornegi.py) 07.30’da başlayan bir vardiya için dört iş emrini okur. Adet ve çevrim süresinden hesaplanan işler 30, 45, 30 ve 75 dakikadır.

| Plan | Hat yükleri | Son paket | 09.15 hedefi |
|---|---|---|---|
| Sıradaki işi ilk boşalan hatta ver | 60 ve 120 dk | 09.30 | 15 dk geç |
| OR-Tools CP-SAT ile dengele | 75 ve 105 dk | 09.15 | Tam zamanında |

Her iki planda da toplam iş yükü 180 dakikadır. 75 dakikalık parti bölünemediği için iki hattı tam 90'ar dakika çalıştırmak mümkün olmaz.

## Hızlı başlangıç

Depoyu indirin ve proje klasöründe terminal açın. Python 3.13 ile test edildi. İlk kurulumda bağımlılıklar indirilir.

**Windows PowerShell**

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe mes_ornegi.py
```

**Linux veya macOS**

```sh
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python mes_ornegi.py
```

Aşağıdaki komutlarda `python` için bu sanal ortamın yorumlayıcısını kullanın. Çıktı, [örnek JSON](ornek_plan.json) ile aynı alanları içerir. Eşdeğer çözümlerde hat adları yer değiştirebilir.

```sh
python mes_ornegi.py --yontem ilk_bosalan
python mes_ornegi.py --yontem or_tools --cikti yerel/plan.json
python mes_ornegi.py --yontem qaoa
```

## Uygulamanızdan çağırın

İş süreleri zaten dakikaysa doğrudan [planla](planlama.py) fonksiyonunu çağırın. Bu örneği depo kökünde bir Python dosyasına kopyalayarak çalıştırabilirsiniz.

```python
from planlama import planla

plan = planla(
    {"IE-101": 30, "IE-102": 45, "IE-103": 30, "IE-104": 75},
    hatlar=["Paket-01", "Paket-02"],
    baslangic="07:30",
    hedef="09:15",
    yontem="or_tools",
)
print(plan["bitis"], plan["kalan_dk"])  # 09:15 0
for is_emri in plan["cizelge"]:
    print(is_emri["is_emri"], is_emri["hat"], is_emri["baslangic"], is_emri["bitis"])
```

Adet ve çevrim saniyesiyle çalışıyorsanız [MES örneğindeki](mes_ornegi.py) `vardiya_planla()` fonksiyonunu kullanın. [Uyarlama rehberi](UYARLAMA.md) alan eşlemeyi, özel vardiya dosyasını ve gecikme hesabını gösterir.

## İki karşılaştırma

| Senaryo | Sırayla atama | OR-Tools optimum | QAOA en iyi örnek | Ayrıntılar |
|---|---:|---:|---:|---|
| CNC atölyesi | 290 dk | 240 dk | 240 dk | [Model ve grafik](VAKA-01.md) · [Çizelge](SONUCLAR.md) |
| Kahve paketleme | 310 dk | 240 dk | 240 dk | [Sevkiyat raporu](VAKA-02.md) · [Sunum](VAKA-02.pdf) |

Kahve örneğinde OR-Tools aynı aramada 270, 250 ve 240 dakikalık planlar buldu. QAOA'nın en iyi ölçümü ilk ara plandan 30 dakika erken bitti ve kanıtlanmış optimuma ulaştı. Bu sonuçlar seçilmiş örnek veriye aittir. Qiskit devresi CPU üzerinde simüle edilir. QAOA her çalıştırmada optimumu garanti etmez.

```sh
python main.py
python sevkiyat.py
python -m unittest -v
python -m doctest planlama.py
```

İlk iki komut depodaki örnek raporları yeniler. Windows’ta Segoe UI yüklüyse `python sevkiyat.py --pdf` sunumu da günceller. Testler atamaları, kuantum maliyetini ve MES örneğini doğrular.

## Kapsam

- Demo 2–12 iş emri ve iki eş hızlı hat için tasarlandı. Tüm işler başlangıçta hazır ve her iki hatta da işlenebilir.
- Her iş tek hatta kesintisiz yürür. Molalar, arızalar, işe bağlı hat uygunluğu ve sıra bağımlı hazırlık süreleri model dışında kalır.
- Ortak teslim saati raporlama içindir. Çözücü son işin bitişini en aza indirir.
- Gerçek verileri `yerel/` altında tutun. Bu dizin ve `.env` Git dışında kalır. Paylaşılacak örneklere yalnızca sentetik veri ekleyin.
