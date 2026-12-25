"""İki eş hattın iş yükünü dengeleme.

Uygulama kodu için planla() yeterlidir. Aşağıdaki düşük seviyeli çözücüler
atamayı tek bir tamsayıda tutar. Örneğin 0b010, listedeki ikinci işi B'ye,
ilk ve üçüncü işi A'ya verir. En sağdaki bit ilk işi gösterir.

    >>> sonuc = planla({"IE-1": 30, "IE-2": 20, "IE-3": 10}, baslangic="07:30")
    >>> sonuc["bitis"]
    '08:00'
"""
import re
from dataclasses import dataclass
from itertools import combinations

import numpy as np
from ortools.sat.python import cp_model
from qiskit import QuantumCircuit
from qiskit.quantum_info import SparsePauliOp, Statevector
from scipy.optimize import minimize


def loads(minutes, mask):
    """İki hattın toplam çalışma dakikalarını (A, B) sırasıyla döndür."""
    b = sum(d for i, d in enumerate(minutes) if mask & (1 << i))
    return sum(minutes) - b, b


def finish(minutes, mask):
    """Son işin bitişi, daha uzun çalışan hattın süresidir."""
    return max(loads(minutes, mask))


def first_free(minutes):
    """Listeyi sırayla işle. Eşit yükte A hattını seç."""
    busy = [0, 0]
    mask = 0
    for i, duration in enumerate(minutes):
        machine = int(busy[1] < busy[0])
        busy[machine] += duration
        mask |= machine << i
    return mask


def cp_sat(minutes, *, history=None):
    """En erken bitişi kanıtla. İstenirse bulunan ara planları history'ye ekle."""
    model = cp_model.CpModel()
    # Her iş için tek karar yeterli. B'ye atanmayan iş A'dadır.
    on_b = [model.new_bool_var(f"b_{i}") for i in range(len(minutes))]
    b = sum(d * x for d, x in zip(minutes, on_b))
    end = model.new_int_var(0, sum(minutes), "finish")
    # Örneğin toplam 90 ve B yükü 40 ise bitiş max(50, 40) = 50 dakikadır.
    model.add_max_equality(end, [sum(minutes) - b, b])
    model.minimize(end)

    solver = cp_model.CpSolver()
    solver.parameters.num_search_workers = 1

    class RecordPlans(cp_model.CpSolverSolutionCallback):
        def on_solution_callback(self):
            history.append(sum(self.value(x) << i for i, x in enumerate(on_b)))

    # İlk planı kaydetmek aramayı durdurmaz.
    status = solver.solve(model, RecordPlans() if history is not None else None)
    if status != cp_model.OPTIMAL:
        raise RuntimeError(f"Optimum kanıtlanamadı ({solver.status_name(status)})")
    return sum(solver.value(x) << i for i, x in enumerate(on_b))


def couplings(minutes):
    # (A-B)² / ölçek = 1 + Σ w_ij Z_i Z_j. Sabit terim sıralamayı etkilemez.
    scale = sum(d * d for d in minutes)
    return [(i, j, 2 * minutes[i] * minutes[j] / scale)
            for i, j in combinations(range(len(minutes)), 2)]


def circuit(n, pairs, angles):
    qc = QuantumCircuit(n)
    # Başlangıçta 2**n atamanın her biri eşit olasılıklıdır.
    qc.h(range(n))
    for gamma, beta in np.reshape(angles, (-1, 2)):
        # RZZ yük farkını faza kodlar. RX, atamalar arasında geçiş sağlar.
        for i, j, weight in pairs:
            qc.rzz(2 * gamma * weight, i, j)
        qc.rx(2 * beta, range(n))
    return qc


@dataclass
class Samples:
    best: int
    counts: dict[int, int]
    evaluations: int


def qaoa(minutes, shots, seed):
    """İdeal CPU simülasyonunda iki katmanlı devreyi eğit ve ölçülen en iyi planı seç."""
    if not 2 <= len(minutes) <= 12:
        raise ValueError("QAOA simülasyonu 2–12 iş destekler.")
    if type(shots) is not int or shots < 1 or type(seed) is not int or seed < 0:
        raise ValueError("Ölçüm sayısı pozitif, tohum sıfır veya pozitif tam sayı olmalı.")
    n = len(minutes)
    pairs = couplings(minutes)
    cost = SparsePauliOp.from_sparse_list(
        [("ZZ", [i, j], w) for i, j, w in pairs], num_qubits=n
    )

    def state(angles):
        return Statevector.from_instruction(circuit(n, pairs, angles))

    def objective(angles):
        return float(state(angles).expectation_value(cost).real)

    # COBYLA dört açıyı ayarlar. shots yalnızca son örnekleme adımını etkiler.
    result = minimize(objective, [0.35, -0.35, 0.6, -0.2], method="COBYLA",
                      options={"rhobeg": 0.15, "maxiter": 80, "tol": 1e-4})
    final = state(result.x)
    final.seed(seed)
    # Qiskit en sağda qubit 0'ı gösterir. int dönüşümü aynı bit sırasını korur.
    counts = {int(s, 2): int(k) for s, k in final.sample_counts(shots).items()}
    best = min(counts, key=lambda mask: (finish(minutes, mask), mask))
    return Samples(best, counts, result.nfev)


def unique_fields(pairs):
    """JSON içinde yinelenen bir kodun önceki iş emrini silmesini önle."""
    fields = {}
    for key, value in pairs:
        if key in fields:
            raise ValueError(f"Tekrarlanan alan veya iş emri: {key}")
        fields[key] = value
    return fields


def validate_jobs(jobs):
    """İşler benzersiz referanslardan tam işlem dakikalarına eşlenir."""
    if not isinstance(jobs, dict) or not 2 <= len(jobs) <= 12:
        raise ValueError("2–12 iş emri içeren bir sözlük bekleniyor.")
    for name, duration in jobs.items():
        if not isinstance(name, str) or not name.strip() or any(c in name for c in "|\r\n"):
            raise ValueError("Geçersiz iş emri kodu.")
        if type(duration) is not int or not 1 <= duration <= 1440:
            raise ValueError(f"{name} için 1–1440 arasında tam dakika girin.")


def _minute(value):
    if not isinstance(value, str) or not re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", value):
        raise ValueError("Saati 00:00–23:59 aralığında SS:DD biçiminde girin.")
    return int(value[:2]) * 60 + int(value[3:])


def clock(elapsed, start=480):
    """Vardiya başlangıcına dakika ekle. Gece yarısından sonra gün farkını koru."""
    hours, minute = divmod(start + elapsed, 60)
    day, hour = divmod(hours, 24)
    return (f"+{day}g " if day else "") + f"{hour:02}:{minute:02}"


def schedule(jobs, mask, start=480, lines=("A", "B")):
    """Hat bazında ayrı sayaç tut. Her hat üzerindeki sıra girdi sırasıdır."""
    ends = [0, 0]
    for i, (name, duration) in enumerate(jobs.items()):
        machine = (mask >> i) & 1
        begin = ends[machine]
        ends[machine] += duration
        yield name, lines[machine], clock(begin, start), clock(ends[machine], start), duration


def planla(
    isler: dict[str, int], *, hatlar=("A", "B"), baslangic="08:00",
    hedef=None, yontem="or_tools", shots=256, seed=42,
) -> dict:
    """İki eş hatta, JSON'a çevrilebilir bir üretim çizelgesi oluştur.

    isler, iş emri kodunu toplam işlem dakikasına eşler. Örneğin
    {"IE-10": 50, "IE-20": 40}. Hedef saat sadece teslim farkını ölçer.
    Başlangıçtan önceki hedef ertesi gün kabul edilir. Pozitif kalan_dk
    erken bitiş, negatif değer gecikmedir. Hedef verilmezse değer None olur.

    yontem seçenekleri or_tools, ilk_bosalan ve qaoa. Yalnızca or_tools
    optimumu kanıtlar. shots ve seed sadece QAOA örneklemesinde kullanılır.
    """
    validate_jobs(isler)
    if (not isinstance(hatlar, (list, tuple)) or len(hatlar) != 2
            or any(not isinstance(h, str) or not h.strip() for h in hatlar)
            or hatlar[0].strip() == hatlar[1].strip()):
        raise ValueError("İki farklı, boş olmayan hat adı girin.")
    start = _minute(baslangic)
    budget = None if hedef is None else (_minute(hedef) - start) % 1440
    minutes = list(isler.values())
    if yontem == "or_tools":
        mask = cp_sat(minutes)
    elif yontem == "ilk_bosalan":
        mask = first_free(minutes)
    elif yontem == "qaoa":
        mask = qaoa(minutes, shots, seed).best
    else:
        raise ValueError("Yöntem or_tools, ilk_bosalan veya qaoa olmalı.")

    duration = finish(minutes, mask)
    return {
        "yontem": yontem,
        "baslangic": baslangic,
        "bitis": clock(duration, start),
        "sure_dk": duration,
        "hedef": hedef,
        "kalan_dk": None if budget is None else budget - duration,
        "hat_yukleri_dk": dict(zip(hatlar, loads(minutes, mask))),
        "cizelge": [
            {"is_emri": code, "hat": line, "baslangic": begin, "bitis": end, "sure_dk": d}
            for code, line, begin, end, d in schedule(isler, mask, start, hatlar)
        ],
    }
