"""32x32 kölgəli hökmdar + 4 kadrlıq yeriş animasiyası (koddan, əl ilə çəkilmiş üsul).
İşlətmək: python3 tools/hand_ruler.py
"""
from pathlib import Path
from PIL import Image

PAL = {
    "Y": (255, 231, 98), "G": (247, 183, 51), "g": (192, 115, 38),      # qızıl
    "s": (250, 214, 172), "S": (226, 160, 118), "z": (180, 108, 84),    # dəri
    "h": (122, 72, 52), "H": (78, 44, 38),                              # saç
    "c": (232, 80, 76), "C": (184, 42, 58), "q": (118, 24, 48),         # plaş
    "t": (96, 150, 210), "T": (58, 96, 168), "v": (38, 52, 112),        # tunika
    "L": (150, 96, 54), "l": (96, 58, 38),                              # kəmər
    "p": (92, 80, 104), "P": (58, 48, 72),                              # şalvar
    "o": (84, 52, 40), "O": (48, 30, 28),                               # çəkmə
    "W": (245, 245, 240), "k": (30, 22, 34),                            # göz
    "w": (200, 160, 90),                                                # əsa çubuğu
}

# Bədənin yuxarı hissəsi (baş, gövdə, plaşın yuxarısı). Sağa baxır.
UPPER = """
..........Y..Y..Y...
..........YGYYGYY...
.........gGGGcGGGg..
.........ggggggggg..
........HhhhhhhhH...
.......HhhhhhssssS..
.......HhhhhSsWks...
.......HhhhSSSSsSs..
.......HHhzSSSSSS...
........HHzzSSzz..GY
.........q.zSz....gG
.......qCcGGtttTT.w.
......qCccGYttttTSsw
.....qCCcccTtttTTSSw
.....qCCccTTtttTT.w.
....qqCCccTTtttTT.w.
....qCCcccTTtttTv.w.
....qCCccvTTtttTv.w.
...qqCCccLLlLGLLl.w.
...qCCcccvTTtttTv.w.
...qCCccvvTTtttvv.w.
"""

# Plaşın aşağı hissəsi – kadra görə yellənir
CAPE_LOW = [
    ["...qCCcc", "..qqCCc.", "..qCCc..", "..qqC...", "...q...."],
    ["...qCCcc", "...qCCc.", "...qCCc.", "...qqC..", "....q..."],
    ["...qCCcc", "..qqCCc.", ".qqCCc..", ".qqCC...", "..qq...."],
    ["...qCCcc", "...qCCc.", "...qCCc.", "...qCC..", "...qq..."],
]

# Ayaqlar: (ön ayaq ofseti, arxa ayaq ofseti, ön qaldırma, arxa qaldırma)
LEGS = [(3, -3, 0, 0), (1, -1, 0, 1), (-3, 3, 0, 0), (-1, 1, 1, 0)]
BOB = [0, -1, 0, -1]

OX = 6  # üfüqi yerləşmə


def paint(img, x, y, ch):
    if ch in PAL and 0 <= x < 32 and 0 <= y < 32:
        img.putpixel((x, y), (*PAL[ch], 255))


def draw_leg(img, hip_x, hip_y, dx, lift, front):
    pant = "p" if front else "P"
    shade = "P"
    boot, boot_d = ("o", "O") if front else ("O", "O")
    length = 8
    for i in range(length - lift):
        t = i / (length - 1)
        x = round(hip_x + dx * t)
        y = hip_y + i
        paint(img, x, y, pant)
        paint(img, x + 1, y, pant if front else shade)
        paint(img, x - 1, y, shade)
    fy = hip_y + length - lift
    fx = hip_x + dx
    for bx in range(-1, 3):
        paint(img, fx + bx, fy, boot if bx < 2 else boot_d)
    paint(img, fx - 1, fy - 1, boot_d)
    paint(img, fx, fy - 1, boot)


def outline(img):
    """Rəngli kontur: şəffaf qonşu piksellər bədənin tünd tonu ilə rənglənir."""
    src = img.copy()
    W, H = img.size
    for y in range(H):
        for x in range(W):
            if src.getpixel((x, y))[3]:
                continue
            nb = [src.getpixel((x + dx, y + dy)) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                  if 0 <= x + dx < W and 0 <= y + dy < H and src.getpixel((x + dx, y + dy))[3]]
            if nb:
                d = min(nb, key=lambda c: sum(c[:3]))
                img.putpixel((x, y), (int(d[0] * .35) + 12, int(d[1] * .3) + 8, int(d[2] * .35) + 18, 255))


def frame(n):
    img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    bob = BOB[n]
    top = 1 + bob
    fdx, bdx, flift, blift = LEGS[n]
    hip_y = top + len(UPPER.strip().splitlines())
    draw_leg(img, OX + 11, hip_y - 1, bdx, blift, front=False)      # arxa ayaq
    for y, row in enumerate(UPPER.strip("\n").splitlines()):
        for x, ch in enumerate(row):
            paint(img, OX + x, top + y, ch)
    for y, row in enumerate(CAPE_LOW[n]):
        for x, ch in enumerate(row):
            paint(img, OX + x, hip_y + y, ch)
    draw_leg(img, OX + 13, hip_y - 1, fdx, flift, front=True)       # ön ayaq
    outline(img)
    return img


def main():
    root = Path(__file__).resolve().parent.parent
    out = root / "assets" / "compare"
    out.mkdir(parents=True, exist_ok=True)
    frames = [frame(i) for i in range(4)]
    sheet = Image.new("RGBA", (32 * 4, 32), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        sheet.alpha_composite(f, (32 * i, 0))
    sheet.save(out / "hand_walk_sheet.png")
    big = [f.resize((256, 256), Image.NEAREST) for f in frames]
    bg = (40, 46, 66, 255)
    big_frames = []
    for b in big:
        c = Image.new("RGBA", b.size, bg)
        c.alpha_composite(b)
        big_frames.append(c.convert("RGB"))
    big_frames[0].save(out / "hand_walk.gif", save_all=True, append_images=big_frames[1:], duration=150, loop=0)
    print("ok")


if __name__ == "__main__":
    main()
