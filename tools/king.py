"""Ciddi hökmdar – 48 px boyunda, real nisbətlər, 6 kadrlıq yeriş.
Prinsiplər: tək işıq (yuxarı-sol), kölgədə soyuq/işıqda isti ton, kontur ən tünd rəngdən tünd,
hissələr arası ayırıcı xətt, yetim pikselsiz. Bədən 2D skeletlə hərəkət edir → kadrlar tutarlıdır.
İşlətmək: python3 tools/king.py
"""
import math
from pathlib import Path
from PIL import Image, ImageDraw

Wc, Hc = 44, 56
GROUND = 54

def hx(s): return tuple(int(s[i:i + 2], 16) for i in (1, 3, 5))
RAMP = {   # tünd → açıq, hue-shift ilə
    "steel":   ["#10131e", "#222a3c", "#3a4560", "#5d6c88", "#93a3bc"],
    "gold":    ["#4a2210", "#8a4c16", "#c48a2a", "#f0cc5c"],
    "cloak":   ["#22091c", "#420e26", "#6c162c", "#982a36", "#c2483e"],
    "lining":  ["#1a1430", "#2c2450", "#40377a"],
    "fur":     ["#2e2a34", "#5a545e", "#8c8488", "#c4bab2"],
    "skin":    ["#4a2626", "#8a4a3a", "#c07a58", "#e4aa80"],
    "beard":   ["#1a1216", "#33201e", "#553424", "#7a5034"],
    "leather": ["#1e1216", "#38221e", "#5a3a28", "#80583a"],
    "cloth":   ["#121018", "#221e2e", "#363048", "#4a4260"],
}
RAMP = {k: [hx(c) for c in v] for k, v in RAMP.items()}
OUTLINE = hx("#08060c")


class Part:
    def __init__(self, ramp, z, style="cyl"):
        self.mask = Image.new("1", (Wc, Hc), 0)
        self.d = ImageDraw.Draw(self.mask)
        self.ramp, self.z, self.style = RAMP[ramp], z, style
        self.fixed = {}  # (x,y) -> rəng (əl ilə qoyulmuş detallar)

    def poly(self, pts): self.d.polygon([(round(x), round(y)) for x, y in pts], fill=1)

    def limb(self, a, b, w0, w1):
        ang = math.atan2(b[1] - a[1], b[0] - a[0]) + math.pi / 2
        c, s = math.cos(ang), math.sin(ang)
        self.poly([(a[0] + c * w0 / 2, a[1] + s * w0 / 2), (b[0] + c * w1 / 2, b[1] + s * w1 / 2),
                   (b[0] - c * w1 / 2, b[1] - s * w1 / 2), (a[0] - c * w0 / 2, a[1] - s * w0 / 2)])
        self.d.ellipse([b[0] - w1 / 2 + .5, b[1] - w1 / 2 + .5, b[0] + w1 / 2 - .5, b[1] + w1 / 2 - .5], fill=1)

    def pixels(self):
        px = self.mask.load()
        return {(x, y) for y in range(Hc) for x in range(Wc) if px[x, y]}

    def shade(self):
        """Silindr kölgələmə: işıq yuxarı-soldan. Sol kənar işıqlı qalır (yastıq kölgə yoxdur)."""
        P = self.pixels()
        out, n = {}, len(self.ramp)
        rows = {}
        for x, y in P: rows.setdefault(y, []).append(x)
        ys = [y for y in rows]
        y0, y1 = (min(ys), max(ys)) if ys else (0, 1)
        for y, xs in rows.items():
            a, b = min(xs), max(xs)
            for x in xs:
                t = (x - a) / max(1, b - a)
                ty = (y - y0) / max(1, y1 - y0)
                if self.style == "cyl":
                    L = 1 - (t * .8 + ty * .25)
                elif self.style == "flat":
                    L = .62 - ty * .25 - t * .15
                else:  # "cloak": şaquli qırışlar
                    fold = math.sin((x - a) * 1.25 + self.phase) * .22
                    L = .55 - t * .25 - ty * .2 + fold
                idx = 1 + int(L * (n - 2) + .35)
                if x == b and b - a >= 2: idx = 1          # kölgə tərəfi kənarı
                out[(x, y)] = self.ramp[max(0, min(n - 1, idx))]
        out.update(self.fixed)
        return out


HEAD = [  # 12x13, sağa baxır.  y = qızıl tünd, g = qızıl, G = qızıl açıq, j = daş
    "....G...G...",
    "...gG..gG..G",
    "..ygggjggggg",
    "..yyyyyyyyyy",
    ".hHHHHHHsSSk",
    "hHHHHHHsSSSs",
    "hHHHHHksSeSSs",
    "hHHHHkkSSSSSS",
    ".hHHHkSSSSSs.",
    ".hHHkbBSSSb..",
    "..hhbBBBBBBb.",
    "...bbBBBBBb..",
    "....bbBBBb...",
    ".....bbBb....",
]
HEADC = {"G": RAMP["gold"][3], "g": RAMP["gold"][2], "y": RAMP["gold"][1], "j": hx("#3aa6c8"),
         "h": RAMP["beard"][0], "H": RAMP["beard"][1], "s": RAMP["skin"][3], "S": RAMP["skin"][2],
         "k": RAMP["skin"][1], "e": hx("#140c10"), "b": RAMP["beard"][1], "B": RAMP["beard"][2]}

# 6 kadrlıq yeriş: (ön bud, ön baldır, arxa bud, arxa baldır) bucaqları (dərəcə, 0 = aşağı, + = irəli),
# bədən qalxması, plaş fazası, arxa qol bucağı
WALK = [
    (24, -4, -20, -14, 0, 0.0, 14),    # təmas
    (12, -2, -12, -30, 1, 0.9, 8),     # enmə
    (0, 0, 8, -48, 0, 1.8, 0),         # keçid
    (-20, -14, 24, -4, 0, 2.7, -14),   # təmas (əks)
    (-12, -30, 12, -2, 1, 3.6, -8),
    (8, -48, 0, 0, 0, 4.5, 0),
]


def leg_points(hip, a_thigh, a_shin, lth=10, lsh=10):
    t = math.radians(a_thigh)
    knee = (hip[0] + math.sin(t) * lth, hip[1] + math.cos(t) * lth)
    s = math.radians(a_thigh + a_shin)
    ankle = (knee[0] + math.sin(s) * lsh, knee[1] + math.cos(s) * lsh)
    return knee, ankle


def build_frame(i):
    fth, fsh, bth, bsh, bob, phase, arm = WALK[i]
    oy = bob
    hip_b, hip_f = (19, 31 + oy), (21, 31 + oy)
    parts = []

    # Plaş (arxa)
    cloak = Part("cloak", 0, "cloak"); cloak.phase = phase
    sway = math.sin(phase) * 1.5
    cloak.poly([(17, 17 + oy), (23, 17 + oy), (21, 30 + oy), (19 + sway * .3, 47 + oy * 0),
                (9 + sway, 48), (6 + sway, 46), (11, 30 + oy), (14, 20 + oy)])
    parts.append(cloak)
    lining = Part("lining", 1, "flat")
    lining.poly([(9 + sway, 47), (19 + sway * .3, 46), (18 + sway * .3, 48), (8 + sway, 48)])
    parts.append(lining)

    # Arxa ayaq
    kb, ab = leg_points(hip_b, bth, bsh)
    bleg = Part("cloth", 2); bleg.limb(hip_b, kb, 5, 4); bleg.limb(kb, ab, 4, 3); parts.append(bleg)
    bboot = Part("leather", 3); bboot.limb((ab[0], ab[1] - 2), (ab[0] + 3, ab[1] + .5), 3, 3); parts.append(bboot)
    bgrv = Part("steel", 3); bgrv.limb((kb[0], kb[1]), (ab[0], ab[1] - 2), 4, 3); parts.append(bgrv)

    # Arxa qol
    sh_b = (19, 20 + oy)
    ra = math.radians(-arm)
    elb = (sh_b[0] + math.sin(ra) * 7, sh_b[1] + math.cos(ra) * 7)
    hand_b = (elb[0] + math.sin(ra + .3) * 6, elb[1] + math.cos(ra + .3) * 6)
    barm = Part("steel", 4); barm.limb(sh_b, elb, 4, 3); barm.limb(elb, hand_b, 3, 3); parts.append(barm)

    # Gövdə – zireh
    torso = Part("steel", 5)
    torso.poly([(15, 19 + oy), (24, 18 + oy), (26, 22 + oy), (25, 29 + oy), (24, 33 + oy), (16, 33 + oy), (15, 27 + oy)])
    parts.append(torso)
    # Zirehin qızıl haşiyəsi
    trim = Part("gold", 6, "flat")
    trim.poly([(16, 32 + oy), (24, 32 + oy), (24, 33 + oy), (16, 33 + oy)])
    trim.poly([(22, 21 + oy), (23, 21 + oy), (23, 31 + oy), (22, 31 + oy)])
    parts.append(trim)
    # Ətək (tunika)
    skirt = Part("cloak", 6, "cyl")
    skirt.poly([(16, 34 + oy), (25, 34 + oy), (27, 40 + oy), (14, 40 + oy)])
    parts.append(skirt)
    belt = Part("leather", 7, "flat")
    belt.poly([(15, 33 + oy), (25, 33 + oy), (25, 34 + oy), (15, 34 + oy)])
    belt.fixed[(21, 33 + oy)] = RAMP["gold"][3]; belt.fixed[(21, 34 + oy)] = RAMP["gold"][2]
    parts.append(belt)

    # Qılınc (qında, ombada)
    sword = Part("leather", 1.5, "cyl")
    sword.limb((17, 35 + oy), (12, 46 + oy), 2, 2)
    parts.append(sword)
    hilt = Part("gold", 1.6, "flat")
    hilt.limb((18, 32 + oy), (17, 35 + oy), 1, 1); hilt.limb((15, 34 + oy), (19, 35 + oy), 1, 1)
    parts.append(hilt)

    # Ön ayaq
    kf, af = leg_points(hip_f, fth, fsh)
    fleg = Part("cloth", 9); fleg.limb(hip_f, kf, 5, 4); fleg.limb(kf, af, 4, 3); parts.append(fleg)
    fgrv = Part("steel", 10); fgrv.limb((kf[0], kf[1]), (af[0], af[1] - 2), 4, 3); parts.append(fgrv)
    fboot = Part("leather", 11); fboot.limb((af[0], af[1] - 2), (af[0] + 3, af[1] + .5), 3, 3); parts.append(fboot)

    # Xəz yaxalıq
    fur = Part("fur", 12)
    fur.poly([(13, 18 + oy), (17, 16 + oy), (24, 16 + oy), (26, 18 + oy), (25, 21 + oy), (20, 22 + oy), (14, 21 + oy)])
    parts.append(fur)

    # Ön qol – əli qılınc qəbzəsində
    sh_f = (22, 20 + oy)
    farm = Part("steel", 13)
    farm.limb(sh_f, (24, 26 + oy), 4, 4); farm.limb((24, 26 + oy), (26, 31 + oy), 4, 3)
    farm.poly([(21, 18 + oy), (25, 18 + oy), (26, 22 + oy), (21, 22 + oy)])   # çiyin lövhəsi
    parts.append(farm)
    gaunt = Part("steel", 14, "flat"); gaunt.limb((26, 31 + oy), (26, 33 + oy), 3, 3); parts.append(gaunt)

    # Kompozisiya
    img = Image.new("RGBA", (Wc, Hc), (0, 0, 0, 0))
    owner = {}
    for p in sorted(parts, key=lambda p: p.z):
        for (x, y), c in p.shade().items():
            img.putpixel((x, y), (*c, 255)); owner[(x, y)] = p
    # Baş (əl ilə)
    hx0, hy0 = 15, 3 + oy
    for y, row in enumerate(HEAD):
        for x, ch in enumerate(row):
            if ch in HEADC:
                img.putpixel((hx0 + x, hy0 + y), (*HEADC[ch], 255)); owner[(hx0 + x, hy0 + y)] = "head"

    # Hissələr arası ayırıcı: arxadakı piksel öndəki ilə qonşudursa tündləşir
    px = img.load()
    for (x, y), p in list(owner.items()):
        if p == "head": continue
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = owner.get((x + dx, y + dy))
            if q is not None and q != p and (q == "head" or q.z > p.z + 1) and (q == "head" or q.ramp != p.ramp):
                px[x, y] = (*p.ramp[0], 255); break
    # Xarici kontur
    src = img.copy(); sp = src.load()
    for y in range(Hc):
        for x in range(Wc):
            if sp[x, y][3]: continue
            if any(0 <= x + dx < Wc and 0 <= y + dy < Hc and sp[x + dx, y + dy][3]
                   for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                px[x, y] = (*OUTLINE, 255)
    return img


def main():
    root = Path(__file__).resolve().parent.parent
    out = root / "assets" / "king"; out.mkdir(parents=True, exist_ok=True)
    frames = [build_frame(i) for i in range(6)]
    sheet = Image.new("RGBA", (Wc * 6, Hc), (0, 0, 0, 0))
    for i, f in enumerate(frames): sheet.alpha_composite(f, (Wc * i, 0))
    sheet.save(out / "king_walk_sheet.png")
    S = 6
    gif = []
    for f in frames:
        c = Image.new("RGBA", (Wc * S, Hc * S), (38, 42, 58, 255))
        c.alpha_composite(f.resize((Wc * S, Hc * S), Image.NEAREST)); gif.append(c.convert("RGB"))
    gif[0].save(out / "king_walk.gif", save_all=True, append_images=gif[1:], duration=125, loop=0)
    prev = Image.new("RGBA", (sheet.width, Hc), (38, 42, 58, 255)); prev.alpha_composite(sheet)
    prev.resize((sheet.width * S, Hc * S), Image.NEAREST).save(out / "king_preview.png")
    print("ok")


if __name__ == "__main__":
    main()
