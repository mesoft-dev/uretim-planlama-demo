"""Vaka 2 — Kahve paketleme hatlarının sevkiyat öncesi planlanması."""
import argparse

from main import ROOT, measure, read_jobs
from planlama import clock, cp_sat, finish, first_free, loads, qaoa, schedule

DEADLINE = 255  # 08.00'den 12.15'e kadar geçen dakika
SHOTS = 256
SEED = 42


def delivery(duration):
    margin = DEADLINE - duration
    if not margin:
        return "Tam zamanında"
    return f"{abs(margin)} dk " + ("erken" if margin > 0 else "geç")


def solve(jobs):
    """Sabit tanıtım senaryosunu çalıştır. Özel vardiyalar için mes_ornegi.py kullan."""
    d = list(jobs.values())

    # İlk ara plan ve nihai plan aynı aramadan gelir. Farklı süre bütçeleri yok.
    def classical():
        history = []
        optimum = cp_sat(d, history=history)
        return history, optimum

    (history, optimum), cp_ms = measure(classical, 3)
    sample, q_ms = measure(lambda: qaoa(d, SHOTS, SEED), 3)
    # Bu kontrol örnek boyutları için ucuzdur. İki yönteme de ipucu vermez.
    scores = [finish(d, mask) for mask in range(1 << len(d))]
    best = min(scores)
    if not history or scores[optimum] != best or scores[history[-1]] != best:
        raise RuntimeError("Çözüm geçmişi veya optimum doğrulanamadı.")
    plans = [
        ("İlk boşalan hat", first_free(d)),
        ("OR-Tools · ilk plan", history[0]),
        ("QAOA · en iyi ölçüm", sample.best),
        ("OR-Tools · optimum", optimum),
    ]
    hits = sum(c for m, c in sample.counts.items() if scores[m] == best)
    rows = [(label, scores[m], delivery(scores[m])) for label, m in plans]
    path = " → ".join(str(scores[m]) for m in history)
    gain = scores[history[0]] - scores[sample.best]
    lines = [
        "# Vaka 02 · Kahve paketleme ve 12.15 sevkiyatı",
        "",
        "İki eş paketleme hattı 08.00'de başlıyor. Sekiz parti hazır. "
        "Son paketin 12.15'e kadar hazır olması gerekiyor. Amaç son partiyi "
        "olabildiğince erken bitirmek. Her parti tek hatta, bölünmeden işleniyor. "
        "Geçiş süreleri ve yükleme süresi model dışında.",
        "",
        "| Plan | Hat A | Hat B | Toplam geçen süre | Bitiş | 12.15'e göre |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for (label, mask), (_, duration, margin) in zip(plans, rows):
        a, b = loads(d, mask)
        lines.append(f"| {label} | {a} dk | {b} dk | {duration} dk | {clock(duration)} | {margin} |")

    lines += [
        "",
        "## Tanıtımda kullanılabilecek sonuç",
        "",
        f"OR-Tools'un ilk planı sırayla atamaya göre {rows[0][1]-rows[1][1]} dakika kazandırdı. "
        f"QAOA simülasyonunun en iyi planı, bu ilk plana göre {gain} dakika "
        f"(%{100*gain/rows[1][1]:.1f}) daha erken bitti." if gain > 0 else
        "Bu çalıştırmada QAOA ilk OR-Tools planını iyileştirmedi.",
        "",
        f"OR-Tools tek aramada şu süreleri buldu (dakika) **{path}**. "
        "İlk plan çözücünün bir ara sonucudur. Aramayı durdurmadık. "
        f"Kanıtlanmış optimum {best} dakika. "
        f"QAOA'nın en iyi planı ile optimum arasındaki fark {rows[2][1]-best} dakika.",
        "",
        "## Parti bazında çizelge",
        "",
        "| Parti | Dakika | İlk boşalan | OR-Tools ilk | QAOA en iyi | OR-Tools son |",
        "|---|---:|---|---|---|---|",
    ]
    for assignments in zip(*(schedule(jobs, mask) for _, mask in plans)):
        name, _, _, _, duration = assignments[0]
        cells = [f"{line} {start}–{end}" for _, line, start, end, _ in assignments]
        lines.append(f"| {name} | {duration} | " + " | ".join(cells) + " |")
    lines += [
        "",
        "## Deneyin sınırları",
        "",
        "- Bu sentetik örneği, iki aşamalı iyileşmeyi gösterebildiğimiz için seçtik. "
        "Yüzdeler bu vardiyaya özgü. İlk çözüm paket sürümüne göre değişebilir.",
        f"- Aynı veri ve hedefle iki bağımsız çözüm aldık. QAOA, OR-Tools'tan "
        f"başlangıç planı almadı. {len(d)} kübitlik Qiskit devresini CPU üzerinde "
        f"simüle ettik. {SHOTS} ölçümün {hits} tanesi optimuma ulaştı (tohum {SEED}). "
        f"Tüm {len(scores)} olası atamanın {scores.count(best)} tanesi optimum.",
        f"- Üç tekrarın medyan hesaplama süresi OR-Tools için ilk plandan optimuma "
        f"kadar toplam {cp_ms:.3f} ms, QAOA simülasyonu için {q_ms:.3f} ms. "
        "Aynı tohum kullanıldı. Doğrulama taraması ve dosya yazımı bu sürelerin dışında.",
        "- Bu örnek kuantum hız avantajı göstermiyor. Dakika cinsinden farklar "
        "hatların planlanan bitiş saatlerini ifade ediyor.",
        "",
        "## Tekrar çalıştırma",
        "",
        "Proje klasöründe PowerShell ile çalıştırın. PDF için Windows Segoe UI yazı tipleri gerekir.",
        "",
        "```powershell",
        r".\.venv\Scripts\python.exe sevkiyat.py --pdf",
        "```",
    ]
    return rows, "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", action="store_true", help="Tek sayfalık sunumu da oluştur")
    args = parser.parse_args()
    rows, report = solve(read_jobs(ROOT / "partiler.json"))
    (ROOT / "VAKA-02.md").write_text(report, encoding="utf-8")
    print(report.split("## Parti")[0])
    if args.pdf:
        from sunum import render
        render(ROOT / "VAKA-02.pdf", rows, DEADLINE)
