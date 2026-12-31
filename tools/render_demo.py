"""Render a scripted replay from a generated OCT and one recorded model coordinate."""
from pathlib import Path
import math
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONTS = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"


def font(size, bold=False):
    return ImageFont.truetype(str(FONTS / ('msyhbd.ttc' if bold else 'msyh.ttc')), size)


title, body, small, label = font(24, True), font(20), font(15), font(16, True)
mint, white, gray = "#56e0c2", "#f1f7fc", "#98adc5"
base = Image.new("RGB", (880, 540), "#0b1422")
d = ImageDraw.Draw(base)
d.text((28, 15), "MedDesk", white, title)
d.text((850, 33), "示意定位   /   POINTER REPLAY", mint, label, anchor="rm")
d.rounded_rectangle((24, 158, 856, 485), 15, "#121f31")
d.text((45, 171), "黄斑水肿 OCT   /   Macular edema", gray, small)
d.text((834, 171), "01   /   01", gray, small, anchor="ra")
scan = Image.open(ROOT / "docs/synthetic-oct.png")
assert scan.size == (2172, 724)
base.paste(scan.resize((790, 263), Image.Resampling.LANCZOS), (45, 205))
# Normalized MedGemma response recorded on the generated example only.
target = (45 + 790 * .588, 205 + 263 * .466)
frames, times = [], []
for i in range(49):
    im = base.copy()
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((24, 62, 856, 143), 18, "#1b2c41")
    phase = 0 if i < 17 else 1 if i < 24 else 2
    d.ellipse((46, 84, 58, 96), fill=mint)
    question = "请指出最大的视网膜内囊样暗区。"
    d.text((73, 76), question[:min(i + 1, len(question))], white, body)
    d.text((73, 109), "Point to the largest intraretinal cystoid space.", gray, small)
    d.text((827, 92), ["提问   /   Ask", "分析中   /   Reading", "指示位置   /   Point"][phase],
           mint, label, anchor="rm")
    d.text((28, 501), ["键盘输入   /   Text input", "当前帧   /   Still frame",
           "最大暗区在中央偏右。  /  The largest dark space is just right of center."][phase], white, label)
    t = min(1, max(0, (i-24)/13))
    t = t*t*(3-2*t)
    a, b = round(214 + (target[0]-214)*t), round(423 + (target[1]-423)*t)
    if i >= 37:
        r = 17 + round(7 * math.sin((i-37)*math.pi/11))
        d.ellipse((a-r,b-r,a+r,b+r), outline=mint, width=3)
    d.polygon([(a,b),(a+3,b+27),(a+10,b+21),(a+16,b+33),(a+22,b+30),
               (a+16,b+18),(a+26,b+17)], fill=white, outline="#07121c", width=2)
    frames.append(im.quantize(colors=128, method=Image.Quantize.FASTOCTREE))
    times.append(1800 if i == 48 else 90)
frames[0].save(ROOT / "docs/demo.gif", save_all=True, append_images=frames[1:],
               loop=0, duration=times, optimize=True, disposal=1)
