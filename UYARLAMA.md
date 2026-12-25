# MES verisini kendi hattınıza uyarlama

[Kurulum](README.md#hızlı-başlangıç) sonrasında [mes_ornegi.py](mes_ornegi.py) ile başlayın. Örnek uygulama bir JSON dosyası okur, yerelde hesaplama yapar ve bir plan önerisi döndürür. Üretim sistemine kayıt yazmaz.

## 1. Kendi vardiyanızı çalıştırın

PowerShell'de örneği kopyalayın. Depodaki örnek dosya ve sunumlar bu işlemden etkilenmez.

```powershell
New-Item -ItemType Directory -Force yerel
Copy-Item ornek_vardiya.json yerel/vardiya.json
.\.venv\Scripts\python.exe mes_ornegi.py yerel/vardiya.json --cikti yerel/plan.json
```

Örneğin `yerel/vardiya.json` içindeki `hedef` değerini `"09:00"` yapıp son komutu tekrar çalıştırın. Bitiş 09.15 olarak kalır. `kalan_dk` artık `-15` olur. Hedefi değiştirmek bir işin işlem süresini değiştirmez.

| Alan | Örnek | Anlamı |
|---|---|---|
| `hatlar` | `["Paket-01", "Paket-02"]` | Birbirinden farklı iki hat kodu |
| `baslangic` | `"07:30"` | İki hattın ortak başlangıç saati |
| `hedef` | `"09:15"` | İsteğe bağlı ortak teslim saati |
| `emirler[].is_emri` | `"IE-101"` | Benzersiz metin kodu |
| `emirler[].adet` | `120` | Bu vardiyada üretilecek kalan adet |
| `emirler[].cevrim_sn` | `15` | Tek parçanın çevrim süresi, tam saniye |

Örnek, bir çevrimde tek parça üretildiğini varsayar. Pozitif tam sayı olarak gelen adet ve saniyeyi çarpar, toplamı bir kez yukarı yuvarlar. Örneğin 121 × 15 = 1815 saniye için 31 dakika ayrılır. Her emrin işlem süresi 1–1440 dakika olmalıdır.

## 2. Mevcut ERP veya MES alanlarını eşleyin

Aşağıdaki kodu proje kökünde çalıştırabilirsiniz. `kayitlar` yerine mevcut servisinizin döndürdüğü satırları kullanın. Aynı ürünün birden fazla siparişi olabileceğinden iş emri kimliğini koruyun.

```python
from mes_ornegi import vardiya_planla

kayitlar = [
    {"WorkOrderNo": "S-01", "RemainingQty": 90, "CycleSeconds": 20},
    {"WorkOrderNo": "S-02", "RemainingQty": 60, "CycleSeconds": 30},
    {"WorkOrderNo": "S-03", "RemainingQty": 30, "CycleSeconds": 20},
]

vardiya = {
    "hatlar": ["Dolum-1", "Dolum-2"],
    "baslangic": "23:30",
    "hedef": "00:15",
    "emirler": [
        {
            "is_emri": satir["WorkOrderNo"],
            "adet": satir["RemainingQty"],
            "cevrim_sn": satir["CycleSeconds"],
        }
        for satir in kayitlar
    ],
}

sonuc = vardiya_planla(vardiya)
assert sonuc["bitis"] == "+1g 00:10"
assert sonuc["kalan_dk"] == 5
```

Sisteminiz işlem süresini zaten dakika olarak veriyorsa doğrudan [planla() örneğini](README.md#uygulamanızdan-çağırın) kullanın. Koli başına birden fazla ürün çıkıyorsa veya saniyeler kesirliyse [sureleri_hesapla()](mes_ornegi.py) içindeki dönüşümü kendi üretim kuralınıza göre düzenleyin. Kaynak sistemde tamamlanmış veya iptal edilmiş emirleri planlama öncesinde ayırın.

## 3. Sonucu kullanın

[Örnek plan](ornek_plan.json) içindeki `cizelge` her emri bir defa içerir. `hat`, `baslangic`, `bitis` ve `sure_dk` alanları planlama ekranında gösterilebilir. Aynı hattaki işlemler girdi sırasıyla yürür. Satırlar iki hattı birleştiren kronolojik bir liste oluşturmaz.

- `sure_dk` üst düzeyde son pakete kadar geçen dakikadır. Satırda ilgili emrin süresini gösterir.
- `hat_yukleri_dk` iki hattın ayrı ayrı toplam yükünü verir.
- `kalan_dk` pozitifse erken, sıfırsa tam zamanında, negatifse geç bitişi gösterir. Hedef verilmezse JSON değeri `null` olur.
- Başlangıçtan küçük hedef saati ertesi gün sayılır. Eşit saatler sıfır dakika fark anlamına gelir. `+1g` ertesi günü belirtir. Takvim, saat dilimi ve tatiller örneğe dahil değildir.

## 4. Yöntem seçin ve doğrulayın

| Yöntem | Ne zaman kullanılır? |
|---|---|
| `ilk_bosalan` | Mevcut sırayla hat ataması için referans sonuç |
| `or_tools` | Varsayılan yöntem. Bu modelde en kısa bitişi kanıtlayan CP-SAT çözümü |
| `qaoa` | Aynı problemi kuantum devresiyle yerelde denemek için örnekleme |

`planla(isler, yontem="qaoa", shots=256, seed=42)` çağrısında `shots` son ölçüm sayısıdır. `seed` örneklemeyi tekrarlamaya yardımcı olur. İki hattın hızları farklıysa, bir emrin belirli bir hatta çalışması gerekiyorsa veya hat sayısı artarsa [modelin](planlama.py) ve testlerin de değişmesi gerekir.

Hatalı veride Python fonksiyonları `ValueError` üretir. Komut satırı hata mesajıyla durur. Önceki bir çıktı dosyası mevcut olabilir. Otomasyonlarda yalnızca işlem başarı kodu 0 döndüğünde sonucu kullanın. [Entegrasyon testleri](test_entegrasyon.py) gece vardiyası, yinelenen emir ve hat çakışması gibi durumları örnekler.
