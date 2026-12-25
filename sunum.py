"""Vaka 02 sonuçlarından 16:9 sunum sayfası üretir."""
import os
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from planlama import clock


def render(path, rows, deadline):
    fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    for key, file in [("Text", "segoeui.ttf"), ("Bold", "segoeuib.ttf")]:
        pdfmetrics.registerFont(TTFont(key, str(fonts / file)))
    c = Canvas(str(path), pagesize=(1280, 720))
    c.setTitle("Kahve paketleme · 12.15 sevkiyatı")
    ink, secondary, green = "#102E35", "#486068", "#00715C"
    paper, mint = "#F7F6EF", "#9FF2CB"

    def box(x, y, w, h, fill):
        c.setFillColor(HexColor(fill))
        c.rect(x, 720-y-h, w, h, stroke=0, fill=1)

    def label(x, y, value, size, color=ink, bold=False, right=False):
        c.setFillColor(HexColor(color))
        c.setFont("Bold" if bold else "Text", size)
        draw = c.drawRightString if right else c.drawString
        draw(x, 720-y, value)

    box(0, 0, 1280, 720, paper)
    box(0, 0, 1280, 195, ink)
    label(56, 45, "VAKA  02     /     KAHVE PAKETLEME", 17, mint, True)
    label(56, 111, "Paketler 12.15’e yetişir mi?", 52, paper, True)
    label(58, 156, "08.00 başlangıç    /    İki eş hat    /    Sekiz parti    /    Tek sevkiyat", 21, paper)
    gain = rows[1][1] - rows[2][1]
    label(1220, 93, f"{abs(gain)} dk", 58, mint, True, True)
    label(1220, 129, "QAOA ile ilk OR-Tools planı", 19, paper, False, True)
    label(1220, 155, "arasındaki bitiş farkı", 19, paper, False, True)

    left, width = 345, 580
    scale = width / max(deadline, *(r[1] for r in rows))
    cutoff = left + deadline * scale
    label(56, 246, "PLAN", 16, secondary, True)
    label(left, 246, "08.00", 16, secondary, True)
    label(cutoff-56, 246, "12.15 hedefi", 17, ink, True)
    label(1040, 246, "BİTİŞ", 16, secondary, True, True)
    label(1220, 246, "SEVKİYAT", 16, secondary, True, True)
    colors = ["#899C9D", "#BF763A", green, "#246281"]
    for i, (name, minutes, margin) in enumerate(rows):
        y = 296 + 74*i
        if i == 2:
            box(34, y-34, 1212, 68, "#DDF1E6")
        label(56, y+8, name, 23, ink, True)
        box(left, y-15, width, 30, "#E4E6DF")
        box(left, y-15, scale*minutes, 30, colors[i])
        label(left+14, y+6, f"{minutes} dk", 17, "#FFFFFF" if i > 0 else ink, True)
        label(1040, y+9, clock(minutes), 26, ink, True, True)
        label(1220, y+8, margin, 21, green if minutes <= deadline else "#9C4426", True, True)
    for y in range(258, 551, 10):
        box(cutoff-1, y, 2, 6, ink)
    box(56, 570, 1164, 1, "#B4C5C2")
    if rows[2][1] == rows[3][1]:
        message = f"QAOA simülasyonu ve OR-Tools’un nihai planı aynı saatte bitiyor ({clock(rows[3][1])})."
    else:
        message = f"OR-Tools’un kanıtladığı en erken bitiş saati {clock(rows[3][1])}."
    label(56, 612, message, 24, ink, True)
    label(56, 650, "İlk plan, OR-Tools’un arama sırasında bulduğu ilk geçerli atamadır. QAOA için 256 ölçümün en iyisi gösterildi.", 19, secondary)
    label(56, 681, "Seçilmiş örnek veri  /  Yerel kuantum simülasyonu  /  Çubuklar üretim süresini gösterir.", 18, secondary)
    c.save()
