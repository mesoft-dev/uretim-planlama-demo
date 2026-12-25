"""Deneyi çalıştır ve Türkçe karşılaştırma raporunu yenile."""
import argparse
import json
from pathlib import Path
from statistics import median
from time import perf_counter_ns

from planlama import clock, cp_sat, finish, first_free, loads, qaoa, schedule, unique_fields, validate_jobs

ROOT = Path(__file__).resolve().parent


def read_jobs(path):
    jobs = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_fields)
    validate_jobs(jobs)
    return jobs


def measure(fn, repeat):
    times = []
    for _ in range(repeat):
        start = perf_counter_ns()
        result = fn()
        times.append((perf_counter_ns() - start) / 1e6)
    return result, median(times)


def report(jobs, shots, seed, repeat):
    d = list(jobs.values())
    greedy = first_free(d)
    exact, cp_ms = measure(lambda: cp_sat(d), repeat)
    sample, q_ms = measure(lambda: qaoa(d, shots, seed), repeat)

    # Denetim çözümlerden sonra yapılır. QAOA'ya optimum verilmez.
    space = 1 << len(d)
    scores = [finish(d, mask) for mask in range(space)]
    optimum = min(scores)
    if scores[exact] != optimum or scores[sample.best] < optimum:
        raise RuntimeError("Çözücü sonucu bağımsız taramayla uyuşmuyor.")
    hits = sum(k for mask, k in sample.counts.items() if scores[mask] == optimum)
    average = sum(scores[m] * k for m, k in sample.counts.items()) / shots
    uniform = scores.count(optimum) / space
    saving = scores[greedy] - optimum
    gap = scores[sample.best] - optimum

    lines = [
        "# CNC planlama deneyi",
        "",
        f"**{len(d)} iş, iki tezgâh, toplam {sum(d)} tezgâh-dakika.** "
        f"İlk boşalan tezgâh kuralına göre optimum plan üretimin bitişini "
        f"{saving} dakika (%{100 * saving / scores[greedy]:.1f}) öne çekiyor. "
        "Toplam kesim süresi değişmiyor.",
        "",
        "| Yöntem | A (dk) | B (dk) | Bitiş | Geçen dakika | Hesaplama (ms) |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    plans = [
        ("İlk boşalan", greedy, "ölçülmedi"),
        ("OR-Tools CP-SAT", exact, f"{cp_ms:.3f}"),
        (f"QAOA · {shots} ölçümün en iyisi", sample.best, f"{q_ms:.3f}"),
    ]
    for label, mask, timing in plans:
        a, b = loads(d, mask)
        lines.append(f"| {label} | {a} | {b} | {clock(max(a, b))} | {max(a, b)} | {timing} |")
    lines += [
        "",
        "## Ne kazandık?",
        "",
        f"- OR-Tools sonucu OPTIMAL. {space} olası atamayı tek tek tarayınca da "
        f"en kısa süre {optimum} dakika çıkıyor.",
        f"- QAOA'nın seçtiği plan ile optimum arasındaki fark {gap} dakika. "
        f"OR-Tools'a göre ek üretim kazancı yok. "
        f"Yerel simülasyonun hesaplama süresi CP-SAT süresinin {q_ms / cp_ms:.1f} katı.",
        f"- QAOA ölçüm başına ortalama {average:.1f} dakikalık plan üretti. "
        f"{shots} ölçümden {hits} tanesi (%{100*hits/shots:.2f}) optimuma ulaştı. "
        "Bu oran yalnızca bu örneklem için geçerli.",
        f"- Eşit olasılıkla rastgele tek atamada optimum şansı "
        f"{scores.count(optimum)}/{space} (%{100*uniform:.2f}). "
        f"{shots} bağımsız rastgele denemede en az bir optimum bulma olasılığı "
        f"%{100*(1-(1-uniform)**shots):.2f}. En iyi örneğin optimuma ulaşması "
        "tek başına kuantum avantajı göstermez.",
        "",
        "## İş çizelgesi",
        "",
        "Saat 08:00'de başlanır. Her tezgâh kendi işlerini listedeki sırayla işler.",
        "",
        "| İş | Dakika | İlk boşalan | OR-Tools | QAOA |",
        "|---|---:|---|---|---|",
    ]
    for rows in zip(*(schedule(jobs, mask) for _, mask, _ in plans)):
        name, _, _, _, duration = rows[0]
        cells = [f"{machine} · {start}–{end}" for _, machine, start, end, _ in rows]
        lines.append(f"| {name} | {duration} | " + " | ".join(cells) + " |")
    lines += [
        "",
        "## Ölçüm koşulları",
        "",
        f"Süreler aynı girdilerle {repeat} çalıştırmanın medyanıdır. "
        f"Her tekrarda aynı tohum ({seed}) kullanıldı. Örneklem son çalıştırmaya ait. "
        "Python başlangıcı, modül yükleme, dosya işlemleri ve doğrulama taraması süreye dahil edilmedi.",
        "",
        f"CP-SAT tek iş parçacığıyla model kurma ve çözme süresini içerir. "
        f"QAOA süresine {len(d)} kübitlik iki katmanlı devrenin kurulması, "
        f"COBYLA ile {sample.evaluations} maliyet değerlendirmesi, "
        "ideal durum vektörü simülasyonu, örnekleme ve plan seçimi dahildir. "
        "Fiziksel kuantum işlemci kullanılmadı. Bu küçük deney donanım hızını ölçmez.",
    ]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=Path, help="İş dosyası")
    parser.add_argument("--shots", type=int, default=256, help="Ölçüm sayısı")
    parser.add_argument("--seed", type=int, default=42, help="Örnekleme tohumu")
    parser.add_argument("--repeat", type=int, default=5, help="Süre ölçümü için tekrar")
    args = parser.parse_args()
    if args.shots < 1 or args.repeat < 1 or args.seed < 0:
        parser.error("Ölçüm ve tekrar pozitif, tohum sıfır veya pozitif olmalı.")
    try:
        jobs = read_jobs(args.jobs or ROOT / "isler.json")
    except (OSError, ValueError) as error:
        parser.error(str(error))
    output = report(jobs, args.shots, args.seed, args.repeat)
    # Müşterinin verisiyle çalışırken depodaki örnek raporu koru.
    path = ROOT / "SONUCLAR.md" if args.jobs is None else ROOT / "yerel" / "SONUCLAR.md"
    path.parent.mkdir(exist_ok=True)
    path.write_text(output, encoding="utf-8")
    print(output.split("## İş çizelgesi")[0])
    print(f"Çizelge ve ölçüm ayrıntıları {path} dosyasına yazıldı.")


if __name__ == "__main__":
    main()
