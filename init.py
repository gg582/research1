#!/usr/bin/env python3
"""堆象圖說 — cover, contents, preface, four front-matter plates, and twenty mathematical plates.

Principles
  * Preserve the original 術文 and 註. Use vertical Chinese composition, right to left.
    Omit phrase punctuation, mark sentence breaks with small circles, and render notes as 雙行夾註.
  * Compute every geometric coordinate once in compute_*().
    Compare values derived from the text with those derived from the drawn coordinates;
    stop before producing the PDF if any check fails.
  * Keep modern notation out of the plates. Validation remains internal and prints no appendix.
  * Use double borders, ruled columns, and a central 版心 with 魚尾 and 黑口.

도설 해석
  半方      : 徑 = 一. 中田(邊 半徑)을 넷으로 쪼갠 小田(邊 四分徑)을 中田 上下左右에 붙인다.
              積 = 中田 + 四小 = 二中田 = 八小田.
  三分名古率: 邊 = 徑/三 인 中田을 가운데 두고 六田을 둘러(上二·中三·下二) 七田. 中田 因六 + 中心.
              圓과 견주면 青(圓有田無)과 黑(田有圓無)이 거의 相消 — 古率(三)에 가까운 近似(二十八/九).
  六倍積    : 圓에 꽉 찬 正六角. 七點(六角點 + 中心)에서 中心 한 점을 비우면(虛一) 六 三角이 맞물린다.
              三角 하나의 倍積之實 = 開方三 以二除 (半徑 一), 六을 法으로 곱해 六倍積(= 六角積의 倍).
  旋花積術  : 南草花積 = 正五邊, 旋花積 = 正十邊.
  置凹凸立衡: 右臂 = 甲乙 平行 사다리꼴(丙 = 折矩), 나머지는 三斜求積, 合 = 繩圍(黑面).
  高足杯積  : 正田 十(杯口 四·杯身 三·足 三), 斜邊 等邊三角 四, 龜文(正六角) 一 = 三角 六. 모두 한 邊.
              三角 十, 正田 十 → 尖堆(一二三四). 法 二又三分一厘 = 正田/三角 = 4/√3 을 厘에서 반올림.
              正田積 = 十×法, 加十 → 高足杯積 (근사; 정확값과의 차는 法 반올림 몫).
  梯垜      : Rows decrease from nine to two; pairing opposite rows yields eleven per row.
  八方十二方層積: Layer k contains k similar polygons of radius k, hence k cubed base areas.
                  Omitting the first two layers gives the corresponding truncated sum.
  繩圍容井  : Measure the irregular field as before, then subtract a circular well using 古率三.
  方錐層積  : Layer k contains k square pyramids of unit proportional dimensions; 見冪 forms k cubed terms.
  火體山    : Correct nominal cubic layers with measured contour areas; sector refinement reduces error.
  朱青黑墨  : Vermilion auxiliary lines, blue deficits, and black excesses follow the textual color notation.
  正負      : Treat the well and crater as negative terms; truncate the crater by omitting its first two layers.
  正方嵐峰更落一積: Apply the series to cumulative heights and compare mean-contour and individual sums.
  弧田過不足: Refine inner and outer arcs by radius growth, center movement, and rotation using 八線表 values.
  土體山圓亭析層: Multiply each contour-corrected circular section by its thin-layer height.
  繩圍弧田: Combine convex and concave arc fields as positive and negative areas.
  方錐析層: Bracket volume by inner and outer layers; calculate sloping surface separately.
  過不足析分: Refine only excess and deficit regions with unequal angular divisions.
  層扇較差: Separate vertical layer error from horizontal sector error.
  旋花南草驗密: Bracket the circle by recursively doubled inscribed and circumscribed polygons.
"""

import math
import shutil
import subprocess
from pathlib import Path

EPS = 1e-9
MILU_NUM = 428_224_593_349_304
MILU_DEN = 136_308_121_570_117
MILU = MILU_NUM / MILU_DEN
RECORDS = []          # (쪽, 항목, 술문값, 도형값|None)
_SECTION = [""]


def section(name):
    _SECTION[0] = name


def check(name, a, b):
    assert abs(a - b) < 1e-7, f"검산 실패 [{_SECTION[0]}] {name}: {a!r} != {b!r}"
    RECORDS.append((_SECTION[0], name, a, b))


def info(name, v):
    RECORDS.append((_SECTION[0], name, v, None))


# ───────────────────────── 기하 도구 ─────────────────────────
def shoelace(pts):
    s = 0.0
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
        s += x1 * y2 - x2 * y1
    return abs(s) / 2


def dist(p, q):
    return math.hypot(p[0] - q[0], p[1] - q[1])


def sanxie(p, q, r):
    """秦九韶 三斜求積術: 小斜冪乗大斜冪, 減 ((小冪+大冪−中冪)/2)², 四約之, 開方."""
    a, b, c = sorted([dist(p, q), dist(q, r), dist(r, p)])
    return math.sqrt((a * a * c * c - ((a * a + c * c - b * b) / 2) ** 2) / 4)


def regular(n, r, start_deg=90.0, center=(0.0, 0.0)):
    return [(center[0] + r * math.cos(math.radians(start_deg + 360.0 * k / n)),
             center[1] + r * math.sin(math.radians(start_deg + 360.0 * k / n)))
            for k in range(n)]


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def rect_in_disk(r, R):
    """축정렬 사각형 ∩ 원(중심 원점, 반지름 R) 넓이."""
    from scipy.integrate import quad
    (x0, y0), _, (x1, y1), _ = r

    def h(x):
        s = math.sqrt(max(R * R - x * x, 0.0))
        return max(0.0, min(y1, s) - max(y0, -s))

    lo, hi = max(x0, -R), min(x1, R)
    if lo >= hi:
        return 0.0
    return quad(h, lo, hi, epsabs=1e-13, epsrel=1e-13, limit=200)[0]


def convex_hull(pts):
    pts = sorted(set(pts))

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lo, hi = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0:
            hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]


def path(pts):
    return " -- ".join(f"({x:.5f},{y:.5f})" for x, y in pts) + " -- cycle"


# ───────────────────────── 1면: 田分 ─────────────────────────
def compute_p1():
    D = 1.0                      # 入天元一為徑
    R = D / 2

    section("田分 · 半方")
    h = (D / 2) / 2
    s = D / 4                    # 小田之邊為四分徑
    zhong = (D / 2) ** 2         # 半分為實，以自乗之，得中田
    xiao = s ** 2
    zhong_sq = rect(-h, -h, h, h)
    sub = [rect(-h, 0, 0, h), rect(0, 0, h, h), rect(-h, -h, 0, 0), rect(0, -h, h, 0)]
    arms = {
        "上小": rect(-s / 2, h, s / 2, h + s),
        "下小": rect(-s / 2, -h - s, s / 2, -h),
        "左小": rect(-h - s, -s / 2, -h, s / 2),
        "右小": rect(h, -s / 2, h + s, s / 2),
    }
    cross = [(-s / 2, h + s), (s / 2, h + s), (s / 2, h), (h, h), (h, s / 2), (h + s, s / 2),
             (h + s, -s / 2), (h, -s / 2), (h, -h), (s / 2, -h), (s / 2, -h - s), (-s / 2, -h - s),
             (-s / 2, -h), (-h, -h), (-h, -s / 2), (-h - s, -s / 2), (-h - s, s / 2), (-h, s / 2),
             (-h, h), (-s / 2, h)]
    check("中田 (徑/2)² = 가운데 사각형 넓이", zhong, shoelace(zhong_sq))
    for c in sub:
        check("中田之分田 = 小田 (徑/4)²", xiao, shoelace(c))
    for k, c in arms.items():
        check(f"{k} = 小田", xiao, shoelace(c))
    check("上下左右 四小 합 = 中田", zhong, sum(shoelace(c) for c in arms.values()))
    check("小田 바깥 끝 = 반지름", R, h + s)
    cells1 = [zhong_sq] + list(arms.values())
    area1 = sum(shoelace(c) for c in cells1)
    check("積 = 二中田 (외곽 넓이)", 2 * zhong, shoelace(cross))
    check("積 = 八小田", 8 * xiao, area1)
    inside = sum(rect_in_disk(c, R) for c in cells1)
    info("圓 넓이 π/4", math.pi * R * R)
    info("青 (圓 안 · 田 밖)", math.pi * R * R - inside)
    info("黑 (田 안 · 圓 밖)", area1 - inside)
    info("이 積이 뜻하는 圓率 (4×積/徑²)", 4 * area1)

    section("田分 · 三分名古率")
    c = D / 3                    # 以三除之為實
    zt = c ** 2                  # 自乗之積為中田
    cells = [rect(-c / 2, -c / 2, c / 2, c / 2),
             rect(-3 * c / 2, -c / 2, -c / 2, c / 2), rect(c / 2, -c / 2, 3 * c / 2, c / 2),
             rect(-c, c / 2, 0, 3 * c / 2), rect(0, c / 2, c, 3 * c / 2),
             rect(-c, -3 * c / 2, 0, -c / 2), rect(0, -3 * c / 2, c, -c / 2)]
    outline = [(-c, 1.5 * c), (c, 1.5 * c), (c, c / 2), (1.5 * c, c / 2), (1.5 * c, -c / 2),
               (c, -c / 2), (c, -1.5 * c), (-c, -1.5 * c), (-c, -c / 2), (-1.5 * c, -c / 2),
               (-1.5 * c, c / 2), (-c, c / 2)]
    for k in cells:
        check("각 田 = 中田 (徑/3)²", zt, shoelace(k))
    check("中田 因六 + 中心 = 七田 외곽 넓이", 6 * zt + zt, shoelace(outline))
    check("가로 세 칸 = 徑", D, 3 * c)
    inside = sum(rect_in_disk(k, R) for k in cells)
    circ = math.pi * R * R
    qing, hei = circ - inside, 7 * zt - inside
    info("圓 넓이 π/4", circ)
    info("青不足 (圓 안 · 田 밖)", qing)
    info("黑過足 (田 안 · 圓 밖)", hei)
    info("青 − 黑 (相消 후 남는 차)", qing - hei)
    info("이 積이 뜻하는 圓率 = 28/9", 4 * 7 * zt)
    info("古率", 3.0)

    return dict(arms=arms, zhong_sq=zhong_sq, cross=cross, cells=cells, outline=outline)


# ───────────────────────── 2면: 積角三 ─────────────────────────
def compute_p2():
    section("積角三 · 旋花積術")
    r = 1.0                      # 立天元一為半徑
    mi = r * r                   # 自乗為冪
    s5 = math.sqrt(5)
    nancao = math.sqrt(2 * s5 + 10) * mi * 5 / 8
    xuanhua = math.sqrt(10 - 2 * s5) * mi * 5 / 4
    dec = regular(10, r)
    pent = dec[0::2]
    check("南草花積 術 = 정오각형 넓이", nancao, shoelace(pent))
    check("旋花積 術 = 정십각형 넓이", xuanhua, shoelace(dec))
    check("(√5−1)×南草花積 = 旋花積", (s5 - 1) * nancao, xuanhua)
    cha = xuanhua - nancao
    tri_cha = [[dec[2 * k], dec[2 * k + 1], dec[(2 * k + 2) % 10]] for k in range(5)]
    check("(√5−2)×南草花積 = 差積", (s5 - 2) * nancao, cha)
    check("差積 = 빗금 다섯 삼각형 넓이", cha, sum(shoelace(t) for t in tri_cha))
    n = 1280
    info(f"復之: 변을 거듭 배로 ({n}변)", n / 2 * math.sin(2 * math.pi / n) * mi)
    info("圓面 π", math.pi)

    section("積角三 · 六倍積")
    hexa = regular(6, r, 90.0)               # 圓에 꽉 찬 六角, 邊 = 半徑
    tris = [[(0.0, 0.0), hexa[k], hexa[(k + 1) % 6]] for k in range(6)]
    jiao = math.sqrt(3) / 4 * r * r
    bei = math.sqrt(3) / 2                   # 開方三，以二除
    for t in tris:
        check("三角 하나 넓이 = √3/4", jiao, shoelace(t))
    for t in tris:
        check("倍積之實 √3/2 = 三角 넓이의 배", bei, 2 * shoelace(t))
    fa = 7 - 1                               # 置七虛一
    liubei = fa * bei
    check("六倍積 = 六角 넓이의 배", liubei, 2 * shoelace(hexa))
    check("六角 = 六 三角 (中心 虛一)", shoelace(hexa), sum(shoelace(t) for t in tris))
    info("法 (七點 虛一)", fa)

    return dict(dec=dec, pent=pent, tri_cha=tri_cha, hexa=hexa, tris=tris,
                nancao=nancao, xuanhua=xuanhua, liubei=liubei)


# ───────────────────────── 3면: 立表引繩 · 置凹凸立衡 ─────────────────────────
def compute_p3():
    section("立表引繩 · 置凹凸立衡")
    P = dict(L=(-4.6, 0.4), a=(-2.1, 1.9), b=(2.0, 1.2), e=(5.6, 1.2), f=(4.8, -0.6),
             g=(2.0, -0.6), c=(2.0, -1.6), q=(1.6, -3.8), m=(-0.1, -1.5),
             p=(-1.8, -3.6), d=(-2.2, -1.4))
    dc = (P["c"][0] - P["d"][0], P["c"][1] - P["d"][1])
    dm = (P["m"][0] - P["d"][0], P["m"][1] - P["d"][1])
    check("두 脚 사이 表는 中田 아래 繩 위", 0.0, dc[0] * dm[1] - dc[1] * dm[0])
    check("右臂 안쪽 表는 中田 오른 繩 위", P["b"][0], P["g"][0])
    outline = [P[k] for k in "aLdpmqcgfeb"]

    jia = P["e"][0] - P["b"][0]
    yi = P["f"][0] - P["g"][0]
    bing = P["b"][1] - P["g"][1]
    check("甲은 衡 위 (수평)", P["b"][1], P["e"][1])
    check("乙은 甲과 평행", P["g"][1], P["f"][1])
    info("甲", jia)
    info("乙", yi)
    info("丙 (折矩)", bing)
    junshu = (jia + yi) / 2
    info("均數 (甲+乙)/2", junshu)
    youbi = junshu * bing
    check("右臂 = 均數×丙 = 사다리꼴 넓이", youbi, shoelace([P[k] for k in "befg"]))

    pieces = {"左臂": "aLd", "左脚": "dpm", "右脚": "mqc", "中田 (引繩 一)": "abc", "中田 (引繩 二)": "acd"}
    total = youbi
    for k, ks in pieces.items():
        t = [P[x] for x in ks]
        v = sanxie(*t)
        check(f"{k} 三斜求積 = 도형 넓이", v, shoelace(t))
        total += v
    check("다섯 몫 합 = 繩圍(黑面) 넓이", total, shoelace(outline))
    hull = convex_hull(outline)
    info("朱面 (바깥으로 두른 줄) 넓이", shoelace(hull))
    assert shoelace(hull) > total + EPS
    return dict(P=P, outline=outline, hull=hull)


# ───────────────────────── 4면: 高足杯積 ─────────────────────────
def _overlap(P, Q):
    """두 볼록다각형이 넓이를 갖고 겹치는가 (분리축 정리; 변 맞닿음은 겹침 아님)."""
    for poly in (P, Q):
        for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
            nx, ny = y1 - y2, x2 - x1
            a = [nx * x + ny * y for x, y in P]
            b = [nx * x + ny * y for x, y in Q]
            if max(a) <= min(b) + 1e-9 or max(b) <= min(a) + 1e-9:
                return False
    return True


def compute_p4():
    section("高足杯積")
    s = 1.0                                  # 正田之邊 = 三角之邊
    h = s * math.sqrt(3) / 2
    hexa = regular(6, s, 0.0)                # 龜文: 上下 平邊
    v0, v1, v2, v3, v4, v5 = hexa
    tris = {                                 # 斜邊 넷에 等邊三角
        "上左": [v2, v3, (v2[0] + v3[0], v2[1] + v3[1])],
        "上右": [v0, v1, (v0[0] + v1[0], v0[1] + v1[1])],
        "下左": [v3, v4, (v3[0] + v4[0], v3[1] + v4[1])],
        "下右": [v5, v0, (v5[0] + v0[0], v5[1] + v0[1])],
    }
    squares = ([rect(x, h + s, x + s, h + 2 * s) for x in (-2.5 * s, -1.5 * s, 0.5 * s, 1.5 * s)]   # 杯口
               + [rect(x, h, x + s, h + s) for x in (-1.5 * s, -0.5 * s, 0.5 * s)]                 # 杯身
               + [rect(-0.5 * s, -h - k * s, 0.5 * s, -h - (k - 1) * s) for k in (1, 2, 3)])        # 足
    wedges = [[(0.0, 0.0), hexa[k], hexa[(k + 1) % 6]] for k in range(6)]

    tri = math.sqrt(3) / 4 * s * s           # 三角積
    check("正田 數", 10, len(squares))
    check("三角 數", 4, len(tris))
    for t in list(tris.values()) + wedges:
        for i in range(3):
            check("三角 三邊 等 (等邊)", s, dist(t[i], t[(i + 1) % 3]))
    for k in range(6):
        check("龜文 六邊 = 正田之邊", s, dist(hexa[k], hexa[(k + 1) % 6]))
    check("龜文 = 三角之六倍積", 6 * tri, shoelace(hexa))
    check("杯身 下邊 = 上 二三角 + 龜文 上邊", 3 * s, tris["上右"][2][0] - tris["上左"][2][0])
    check("杯身 下邊 높이 = 三角 上邊", squares[4][0][1], tris["上左"][2][1])
    check("足 上邊 = 龜文 下邊", squares[7][2][1], v4[1])

    pieces = squares + list(tris.values()) + [hexa]
    for i in range(len(pieces)):
        for j in range(i + 1, len(pieces)):
            assert not _overlap(pieces[i], pieces[j]), f"高足杯 조각 겹침 {i},{j}"
    key = lambda p: (round(p[0], 9) + 0.0, round(p[1], 9) + 0.0)
    pts = {key(p) for poly in pieces for p in poly}
    check("左右 對稱", 0, len(pts ^ {key((-x, y)) for x, y in pts}))

    n_tri = len(tris) + 6                    # 故三角有十
    jiandui = [(r, c) for r in range(4) for c in range(r + 1)]
    check("故三角有十", 10, n_tri)
    check("尖堆 一二三四 = 十", 10, len(jiandui))
    fa = 2.31                                # 二又三分一厘
    ratio = s * s / tri
    check("法 二又三分一厘 = 正田/三角 (厘 아래 반올림)", fa, round(ratio, 2))
    zhengtian = 10 * fa                      # 置十為實，相乗實法
    total = zhengtian + n_tri                # 加十
    info("正田積 (三角積 一)", zhengtian)
    info("高足杯積", total)
    exact = sum(shoelace(p) for p in pieces) / tri
    check("도형 넓이 / 三角 = 十×正田/三角 + 十", 10 * ratio + 10, exact)
    assert abs(total - exact) < 0.01
    return dict(s=s, h=h, hexa=hexa, tris=tris, squares=squares, jiandui=jiandui)


# ───────────────────────── 5면: 堆垜 · 梯垜 ─────────────────────────
def compute_p5():
    section("堆垜 · 梯垜")
    counts = list(range(9, 1, -1))
    layers = len(counts)
    for upper, lower in zip(counts, counts[1:]):
        check("梯垜 每層減一", 1, upper - lower)
    for k in range(layers):
        check("上下相併 每層十一", 11, counts[k] + counts[-1 - k])
    total = sum(counts)
    check("梯垜積", (counts[0] + counts[-1]) * layers / 2, total)
    return dict(counts=counts, layers=layers, total=total)


# ───────────────────────── 6면: 積角 · 八方十二方層積 ─────────────────────────
def compute_p6():
    section("積角 · 八方十二方層積")
    bases = {}
    for n, expected in ((8, math.sqrt(8)), (12, 3.0)):
        base = shoelace(regular(n, 1.0))
        bases[n] = base
        check(f"正{n}方 半徑一 本積", expected, base)
        layer_areas = []
        for k in range(1, 6):
            area = shoelace(regular(n, float(k)))
            check(f"正{n}方 半徑{k} 積如冪", k * k * base, area)
            layer_areas.append(k * area)
        check(f"正{n}方 五層緫積", base * sum(k ** 3 for k in range(1, 6)), sum(layer_areas))
        info(f"正{n}方 五層緫積", bases[n] * 225)
        info(f"正{n}方 闕初二層積", bases[n] * 216)
    full = sum(k ** 3 for k in range(1, 6))
    missing = sum(k ** 3 for k in range(1, 3))
    partial = sum(k ** 3 for k in range(3, 6))
    check("正方嵐峯積 = 十五自乗", 15 ** 2, full)
    check("闕初二層 = 全積減九", full - missing, partial)
    return dict(bases=bases, full=full, missing=missing, partial=partial)


def _point_segment_distance(p, a, b):
    vx, vy = b[0] - a[0], b[1] - a[1]
    wx, wy = p[0] - a[0], p[1] - a[1]
    t = max(0.0, min(1.0, (vx * wx + vy * wy) / (vx * vx + vy * vy)))
    return dist(p, (a[0] + t * vx, a[1] + t * vy))


def _inside_polygon(p, poly):
    x, y = p
    inside = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y):
            cross_x = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if cross_x > x:
                inside = not inside
    return inside


# ───────────────────────── 7면: 立表引繩 · 繩圍容井 ─────────────────────────
def compute_p7(g):
    section("立表引繩 · 繩圍容井")
    P = g["P"]
    outline = [P[k] for k in "aLdpmqcgfeb"]
    jia = P["e"][0] - P["b"][0]
    yi = P["f"][0] - P["g"][0]
    bing = P["b"][1] - P["g"][1]
    total = (jia + yi) / 2 * bing
    for ks in ("aLd", "dpm", "mqc", "abc", "acd"):
        total += sanxie(*[P[k] for k in ks])
    check("諸分積 = 繩圍積", total, shoelace(outline))

    center, radius = (3.6, 0.3), 0.5
    arm = [P[k] for k in "befg"]
    assert _inside_polygon(center, arm), "圓井中心이 右臂 밖에 있음"
    clearance = min(_point_segment_distance(center, a, b)
                    for a, b in zip(arm, arm[1:] + arm[:1]))
    assert clearance > radius + EPS, "圓井이 田界에 걸침"
    well = 3 * radius * radius
    net = total - well
    check("古率三 圓井積", 0.75, well)
    check("繩圍積減井積 = 實田", 26.36, net)
    info("圓井 幾何學的 넓이", math.pi * radius * radius)
    return dict(P=P, outline=outline, center=center, radius=radius,
                total=total, well=well, net=net)


# ───────────────────────── 8면: 商功 · 方錐層積 ─────────────────────────
def compute_p8():
    section("商功 · 方錐層積")
    side, height = 1.0, 1.0
    slant = math.sqrt(height * height + (side / 2) ** 2)
    check("句股 方錐斜高", math.sqrt(5) / 2, slant)
    base_area = side * side
    face_area = side * slant / 2
    base = base_area + 4 * face_area
    check("方錐 四面見冪", math.sqrt(5), 4 * face_area)
    check("方錐 全見冪 = 一加開方五", 1 + math.sqrt(5), base)
    layer_areas = []
    for k in range(1, 6):
        slant_k = math.sqrt(k * k + (k / 2) ** 2)
        side_triangle = [(0.0, 0.0), (float(k), 0.0), (k / 2, slant_k)]
        surface = k * k + 4 * shoelace(side_triangle)
        check(f"方錐 邊{k} 見冪如邊冪", base * k * k, surface)
        layer_areas.append(k * surface)
    check("方錐 五層全見冪", base * 225, sum(layer_areas))
    check("方錐 闕初二層見冪", base * 216, sum(layer_areas[2:]))
    info("方錐 五層全見冪", base * 225)
    info("方錐 闕初二層見冪", base * 216)
    return dict(slant=slant, base=base, full=base * 225, partial=base * 216)


# ───────────────────────── 9면: 火體山 · 圓錐層積 ─────────────────────────
def compute_p9():
    section("火體山 · 圓錐層積")
    levels = list(range(1, 6))
    nominal = [k ** 3 for k in levels]
    check("火體山 五層 正方嵐峯積", 225, sum(nominal))
    for k, value in zip(levels, nominal):
        check(f"第{k}層 本圓半徑與本積", k * value, k * k ** 3)
    return dict(levels=levels, nominal=nominal, total=sum(nominal))


CONTOUR_A, CONTOUR_B = 0.10, 0.04


def contour_radius(radius, theta):
    return radius * (1 + CONTOUR_A * math.cos(3 * theta) + CONTOUR_B * math.exp(math.sin(theta)))


def exact_contour_area(radius):
    from scipy.integrate import quad
    return quad(lambda t: contour_radius(radius, t) ** 2 / 2,
                0.0, 2 * math.pi, epsabs=1e-12, epsrel=1e-12)[0]


def sector_contour_area(radius, sectors):
    step = 2 * math.pi / sectors
    total = 0.0
    for i in range(sectors):
        theta = (i + 0.5) * step
        r = contour_radius(radius, theta)
        total += r * r * step / 2
    return total


# ───────────────────────── 10면: 火體山 · 等高截積 ─────────────────────────
def compute_p10():
    section("火體山 · 等高截積")
    from scipy.integrate import quad
    numerical = quad(lambda t: contour_radius(1.0, t) ** 2 / 2,
                     0.0, 2 * math.pi, epsabs=1e-12, epsrel=1e-12)[0]
    check("等高之界 實積", exact_contour_area(1.0), numerical)
    angles = [2 * math.pi * i / 48 for i in range(48)]
    assert any(contour_radius(1.0, t) > 1 for t in angles)
    assert any(contour_radius(1.0, t) < 1 for t in angles)

    factor = exact_contour_area(1.0) / math.pi
    exact_volume = 225 * factor
    check("五層實積 比例損益", sum(k ** 3 * exact_contour_area(k) / (math.pi * k * k)
                               for k in range(1, 6)), exact_volume)
    approximations, errors = {}, []
    for sectors in (4, 8, 12, 16):
        volume = sum(k ** 3 * sector_contour_area(k, sectors) / (math.pi * k * k)
                     for k in range(1, 6))
        error = abs(exact_volume - volume)
        approximations[sectors] = volume
        errors.append(error)
        info(f"{sectors}扇 火體山積", volume)
        info(f"{sectors}扇 差", error)
    assert all(a > b for a, b in zip(errors, errors[1:])), f"扇分加密 오차 감소 실패: {errors}"
    assert errors[-1] < 1e-8
    return dict(factor=factor, exact_volume=exact_volume,
                approximations=approximations, errors=errors)


# ───────────────────────── 11면: 正負 · 繩圍容井 ─────────────────────────
def compute_p11(g):
    section("正負 · 繩圍容井")
    positive = g["total"]
    negative = -g["well"]
    net = positive + negative
    check("正田負井相併", g["net"], net)
    check("正積不變", 27.11, positive)
    check("負井積", -0.75, negative)
    return dict(positive=positive, negative=negative, net=net, field=g)


CRATER_A, CRATER_B = 0.07, 0.03


def crater_radius(radius, theta):
    return radius * (1 + CRATER_A * math.cos(4 * theta) + CRATER_B * math.exp(-math.sin(2 * theta)))


def exact_crater_area(radius):
    from scipy.integrate import quad
    return quad(lambda t: crater_radius(radius, t) ** 2 / 2,
                0.0, 2 * math.pi, epsabs=1e-12, epsrel=1e-12)[0]


def sector_crater_area(radius, sectors):
    step = 2 * math.pi / sectors
    total = 0.0
    for i in range(sectors):
        theta = (i + 0.5) * step
        r = crater_radius(radius, theta)
        total += r * r * step / 2
    return total


# ───────────────────────── 12면: 火體山 · 火口正負 ─────────────────────────
def compute_p12(g):
    section("火體山 · 火口正負")
    terms = [3, 4, 5]
    nominal = sum(k ** 3 for k in terms)
    check("火口 闕初二層 截積", 216, nominal)
    factor = exact_crater_area(1.0) / math.pi
    check("三十二扇 火口實積", exact_crater_area(1.0), sector_crater_area(1.0, 32))
    check("倒錐全積減初二層", 225 * factor - 9 * factor, nominal * factor)
    negative = -nominal * factor
    net = g["exact_volume"] + negative
    assert net > 0
    check("正山負火口相併", g["exact_volume"] - nominal * factor, net)
    info("火口損益率", factor)
    info("火口負積", negative)
    info("實山積", net)
    return dict(factor=factor, nominal=nominal, negative=negative, net=net)


# ───────────────────────── 13면: 火體山 · 正方嵐峰更落一積 ─────────────────────────
def triangular_stack(n):
    return n * (n + 1) * (n + 2) / 6


def ridge_radius(radius, theta, mountain):
    amplitude = 0.06 + 0.01 * mountain
    return radius * (1 + amplitude * math.cos(3 * theta) + 0.04 * math.exp(math.sin(theta)))


def ridge_area_factor(mountain):
    from scipy.integrate import quad
    area = quad(lambda t: ridge_radius(1.0, t, mountain) ** 2 / 2,
                0.0, 2 * math.pi, epsabs=1e-12, epsrel=1e-12)[0]
    return area / math.pi


def compute_p13():
    section("火體山 · 正方嵐峰更落一積")
    n = 5
    s_n = triangular_stack(n)
    check("五 三角垜積", 35, s_n)
    coefficient = (3 * n * n + 6 * n + 1) / 10
    check("更落一率", 10.6, coefficient)
    combined = coefficient * s_n
    check("正方嵐峰更落一積", 371, combined)
    base = sum(triangular_stack(j) for j in range(1, n + 1))
    check("三角垜積 逐山本數", 70, base)
    height_correction = combined - base
    check("遞增補正", 301, height_correction)
    step = height_correction / sum(j - 1 for j in range(1, n + 1))
    weights = [triangular_stack(j) + (j - 1) * step for j in range(1, n + 1)]
    check("遞增各山相併", combined, sum(weights))
    factors = [ridge_area_factor(j) for j in range(1, n + 1)]
    mean_factor = ridge_area_factor((n + 1) / 2)
    batch = 225 * combined * mean_factor
    individual = 225 * sum(w * f for w, f in zip(weights, factors))
    error = individual - batch
    relative = error / individual
    check("中率併筭與逐山相併之差", 86.625, error)
    assert 0 < relative < 0.001
    info("中率併筭", batch)
    info("逐山相併", individual)
    info("併筭較差", error)
    info("差率", relative)
    return dict(n=n, s_n=s_n, coefficient=coefficient, combined=combined,
                base=base, height_correction=height_correction, step=step,
                weights=weights, factors=factors, mean_factor=mean_factor,
                batch=batch, individual=individual, error=error, relative=relative)


# ───────────────────────── 20면: 積角 · 旋花南草驗密 ─────────────────────────
def compute_p20():
    section("積角 · 旋花南草驗密")
    side = math.sqrt(10 - 2 * math.sqrt(5)) / 2
    values = {}
    for sides in (5, 10, 20, 40):
        apothem = math.sqrt(1 - (side / 2) ** 2)
        inner = sides * side * apothem / 2
        outer = inner / apothem ** 2
        span = outer - inner
        assert inner < MILU < outer
        values[sides] = dict(side=side, apothem=apothem, inner=inner,
                             outer=outer, span=span,
                             inner_error=MILU - inner, outer_error=outer - MILU)
        info(f"{sides}方 內積", inner)
        info(f"{sides}方 外積", outer)
        info(f"{sides}方 內外差", span)
        side = math.sqrt(2 - math.sqrt(4 - side ** 2))
    check("南草花積 開方本積", math.sqrt(2 * math.sqrt(5) + 10) * 5 / 8, values[5]["inner"])
    check("旋花積 開方本積", math.sqrt(10 - 2 * math.sqrt(5)) * 5 / 4, values[10]["inner"])
    for a, b in ((5, 10), (10, 20), (20, 40)):
        assert 3.9 < values[a]["span"] / values[b]["span"] < 4.1
    return dict(values=values)


# ───────────────────────── 18면: 火體山 · 過不足析分 ─────────────────────────
def uneven_radius(radius, theta):
    ridge = math.exp(-(math.sin((theta - 0.7) / 2) / 0.10) ** 2)
    return radius * (1 + 0.06 * math.cos(3 * theta) + 0.03 * math.exp(math.sin(theta)) + 0.12 * ridge)


def exact_uneven_area(radius=1.0):
    from scipy.integrate import quad
    return quad(lambda t: uneven_radius(radius, t) ** 2 / 2,
                0.0, 2 * math.pi, points=[0.7], limit=500,
                epsabs=1e-11, epsrel=1e-11)[0]


def uneven_area_edges(edges):
    return sum(uneven_radius(1.0, (a + b) / 2) ** 2 * (b - a) / 2
               for a, b in zip(edges, edges[1:]))


def adaptive_uneven_edges(sectors):
    samples = 8192
    angles = [2 * math.pi * i / samples for i in range(samples + 1)]
    weights = [abs(uneven_radius(1.0, angles[i + 1]) - uneven_radius(1.0, angles[i]))
               for i in range(samples)]
    floor = sum(weights) / samples * 0.02
    cumulative = [0.0]
    for weight in weights:
        cumulative.append(cumulative[-1] + weight + floor)
    edges, j = [0.0], 0
    for k in range(1, sectors):
        target = cumulative[-1] * k / sectors
        while j + 1 < samples and cumulative[j + 1] < target:
            j += 1
        part = (target - cumulative[j]) / (cumulative[j + 1] - cumulative[j])
        edges.append(angles[j] + part * (angles[j + 1] - angles[j]))
    return edges + [2 * math.pi]


def compute_p18():
    section("火體山 · 過不足析分")
    from scipy.integrate import quad
    exact = exact_uneven_area()
    positive = quad(lambda t: max(uneven_radius(1.0, t) ** 2 / 2 - 0.5, 0.0),
                    0.0, 2 * math.pi, points=[0.7], limit=500,
                    epsabs=1e-11, epsrel=1e-11)[0]
    negative = -quad(lambda t: min(uneven_radius(1.0, t) ** 2 / 2 - 0.5, 0.0),
                     0.0, 2 * math.pi, points=[0.7], limit=500,
                     epsabs=1e-11, epsrel=1e-11)[0]
    check("青黑相併為過不足", exact - math.pi, positive - negative)
    uniform = [2 * math.pi * i / 12 for i in range(13)]
    adaptive = adaptive_uneven_edges(12)
    uniform_area = uneven_area_edges(uniform)
    adaptive_area = uneven_area_edges(adaptive)
    uniform_error = abs(exact - uniform_area)
    adaptive_error = abs(exact - adaptive_area)
    assert adaptive_error < uniform_error / 10
    assert len(set(round(x, 8) for x in adaptive)) == 13
    info("黑過積", positive)
    info("青不足積", negative)
    info("均十二扇較差", uniform_error)
    info("疎密十二扇較差", adaptive_error)
    return dict(exact=exact, positive=positive, negative=negative,
                uniform=uniform, adaptive=adaptive,
                uniform_area=uniform_area, adaptive_area=adaptive_area,
                uniform_error=uniform_error, adaptive_error=adaptive_error)


# ───────────────────────── 19면: 火體山 · 層扇較差 ─────────────────────────
def sector_uneven_area(radius, sectors):
    step = 2 * math.pi / sectors
    return sum(uneven_radius(radius, (i + 0.5) * step) ** 2 * step / 2
               for i in range(sectors))


def compute_p19():
    section("火體山 · 層扇較差")
    area = exact_uneven_area()
    exact = area / 3
    vertical, horizontal = {}, {}
    for layers in (10, 20):
        value = area * sum((k + 0.5) ** 2 for k in range(layers)) / layers ** 3
        vertical[layers] = exact - value
        check(f"{layers}層 縱差", area / (12 * layers ** 2), vertical[layers])
    check("倍層縱差四除", 0.25, vertical[20] / vertical[10])
    for sectors in (12, 24):
        value = sector_uneven_area(1.0, sectors) / 3
        horizontal[sectors] = abs(exact - value)
        info(f"{sectors}扇 橫差", horizontal[sectors])
    assert horizontal[24] < horizontal[12] / 40
    combined = {}
    for layers, sectors in ((10, 12), (20, 12), (10, 24), (20, 24)):
        value = sector_uneven_area(1.0, sectors) * sum((k + 0.5) ** 2 for k in range(layers)) / layers ** 3
        combined[(layers, sectors)] = value
        info(f"{layers}層{sectors}扇 山積", value)
    return dict(exact=exact, vertical=vertical, horizontal=horizontal, combined=combined)


# ───────────────────────── 16면: 立表引繩 · 繩圍弧田 ─────────────────────────
def compute_p16():
    section("立表引繩 · 繩圍弧田")
    chord_field = rect(-4.0, -2.0, 4.0, 2.0)
    base = shoelace(chord_field)
    check("直界方田", 32.0, base)
    radius, allowance = math.sqrt(8.0), 0.005
    arcs = []
    for name, center, start, end, sign in (
            ("凸弧", (-2.0, 0.0), 135.0, 45.0, 1.0),
            ("凹弧", (2.0, 4.0), 225.0, 315.0, -1.0)):
        points = [(center[0] + radius * math.cos(math.radians(start + (end - start) * i / 200)),
                   center[1] + radius * math.sin(math.radians(start + (end - start) * i / 200)))
                  for i in range(201)]
        for p in points:
            check(f"{name} 半徑均齊", radius, dist(center, p))
        triangle = sanxie(center, points[0], points[-1])
        check(f"{name} 弦矢三角", 4.0, triangle)
        inner = arc_sector_area(center, radius - allowance, points) - triangle
        outer = arc_sector_area(center, radius + allowance, points) - triangle
        exact = 2 * MILU - 4
        assert inner < exact < outer
        assert outer - inner < 0.05
        middle = (inner + outer) / 2
        check(f"{name} 內外中數", exact + allowance ** 2 * math.pi / 4, middle)
        arcs.append(dict(name=name, center=center, points=points, sign=sign,
                         inner=inner, outer=outer, middle=middle, exact=exact))
    curved = base + sum(a["sign"] * a["middle"] for a in arcs)
    check("凸凹正負相消", base, curved)
    well = MILU / 4
    net = curved - well
    old_net = curved - 3 / 4
    check("密率實田", 32 - MILU / 4, net)
    check("古密較差", MILU / 4 - 3 / 4, old_net - net)
    info("密率實田", net)
    info("古率實田", old_net)
    return dict(chord_field=chord_field, base=base, arcs=arcs, curved=curved,
                well=well, net=net, old_net=old_net, difference=old_net - net,
                allowance=allowance)


# ───────────────────────── 17면: 商功 · 方錐析層 ─────────────────────────
def compute_p17():
    section("商功 · 方錐析層")
    exact = 1 / 3
    values = {}
    for layers in (5, 10, 20, 40):
        inner = (layers - 1) * (2 * layers - 1) / (6 * layers ** 2)
        outer = (layers + 1) * (2 * layers + 1) / (6 * layers ** 2)
        middle = (inner + outer) / 2
        difference = outer - inner
        stepped_surface = 3 + 2 / layers
        check(f"{layers}層 內外差", 1 / layers, difference)
        check(f"{layers}層 中數", exact + 1 / (6 * layers ** 2), middle)
        assert inner < exact < outer
        values[layers] = dict(inner=inner, outer=outer, middle=middle,
                              difference=difference, stepped_surface=stepped_surface)
        info(f"{layers}層 內積", inner)
        info(f"{layers}層 外積", outer)
        info(f"{layers}層 層面見冪", stepped_surface)
    check("五層內積", 6 / 25, values[5]["inner"])
    check("五層外積", 11 / 25, values[5]["outer"])
    check("方錐斜面見冪", math.sqrt(5), 4 * (math.sqrt(5) / 4))
    assert values[40]["stepped_surface"] > math.sqrt(5)
    return dict(exact=exact, values=values, surface=math.sqrt(5))


# ───────────────────────── 15면: 土體山 · 圓亭析層 ─────────────────────────
def soil_radius(radius, theta):
    return radius * (1 + 0.05 * math.cos(3 * theta) + 0.02 * math.exp(math.sin(theta)))


def exact_soil_area(radius):
    from scipy.integrate import quad
    return quad(lambda t: soil_radius(radius, t) ** 2 / 2,
                0.0, 2 * math.pi, epsabs=1e-12, epsrel=1e-12)[0]


def sector_soil_area(radius, sectors=48):
    step = 2 * math.pi / sectors
    return sum(soil_radius(radius, (i + 0.5) * step) ** 2 * step / 2
               for i in range(sectors))


def compute_p15():
    section("土體山 · 圓亭析層")
    check("密率與圓周實率", math.pi, MILU)
    lower, upper, height = 3.0, 1.0, 2.0
    nominal = MILU * height / 3 * (lower ** 2 + lower * upper + upper ** 2)
    factor = exact_soil_area(1.0) / math.pi
    exact = nominal * factor
    approximations, errors = {}, []
    for layers in (5, 10, 20, 40):
        thickness = height / layers
        value = 0.0
        for k in range(layers):
            radius = lower - (lower - upper) * (k + 0.5) / layers
            value += sector_soil_area(radius) * thickness
        error = exact - value
        expected = MILU * height * (lower - upper) ** 2 * factor / (12 * layers ** 2)
        approximations[layers] = value
        errors.append(error)
        check(f"{layers}層 圓截積較差", expected, error)
        info(f"{layers}層 土體山積", value)
        info(f"{layers}層 較差", error)
    assert all(error > 0 for error in errors)
    for a, b in zip(errors, errors[1:]):
        check("層倍則較差四除", 0.25, b / a)
    return dict(lower=lower, upper=upper, height=height, nominal=nominal,
                factor=factor, exact=exact, approximations=approximations, errors=errors)


# ───────────────────────── 14면: 立表引繩 · 弧田過不足 ─────────────────────────
def table_sin(degrees):
    value = math.sin(math.radians(degrees))
    lo = math.floor(degrees)
    hi = math.ceil(degrees)
    if lo == hi:
        return round(value, 8)
    a = round(math.sin(math.radians(lo)), 8)
    b = round(math.sin(math.radians(hi)), 8)
    return a + (b - a) * (degrees - lo)


def table_cos(degrees):
    return table_sin(90 - degrees)


def table_arccos(value):
    lo, hi = 0.0, 90.0
    for _ in range(36):
        mid = (lo + hi) / 2
        if table_cos(mid) > value:
            lo = mid
        else:
            hi = mid
    return math.radians((lo + hi) / 2)


def arc_metrics(center, points):
    distances = [dist(center, p) for p in points]
    inner, outer = min(distances), max(distances)
    left = distances[:len(distances) // 2]
    right = distances[len(distances) // 2:]
    return dict(inner=inner, outer=outer, span=outer - inner,
                left_span=max(left) - min(left), right_span=max(right) - min(right))


def arc_sector_area(center, radius, points):
    a, b = points[0], points[-1]
    u = (a[0] - center[0], a[1] - center[1])
    v = (b[0] - center[0], b[1] - center[1])
    cosine = (u[0] * v[0] + u[1] * v[1]) / (math.hypot(*u) * math.hypot(*v))
    angle = table_arccos(max(-1.0, min(1.0, cosine)))
    return radius * radius * angle / 2


def compute_p14():
    section("立表引繩 · 弧田過不足")
    points = []
    for i in range(401):
        x = -1 + 2 * i / 400
        points.append((x, 0.2 * x * x + 0.04 * x))
    center = [0.0, 0.0]
    step_y, step_angle = 0.3, 0.3
    history = []

    def record():
        metrics = arc_metrics(center, points)
        inner_area = arc_sector_area(center, metrics["inner"], points)
        outer_area = arc_sector_area(center, metrics["outer"], points)
        history.append(dict(center=tuple(center), inner_area=inner_area,
                            outer_area=outer_area, difference=outer_area - inner_area,
                            **metrics))

    record()
    for _ in range(16):
        candidates = [center, [center[0], center[1] - step_y], [center[0], center[1] + step_y]]
        center = list(min(candidates, key=lambda c: arc_metrics(c, points)["span"]))
        rho = math.hypot(*center)
        phi = math.atan2(center[1], center[0])
        candidates = [center,
                      (rho * math.cos(phi - step_angle), rho * math.sin(phi - step_angle)),
                      (rho * math.cos(phi + step_angle), rho * math.sin(phi + step_angle))]
        center = list(min(candidates, key=lambda c: arc_metrics(c, points)["span"]))
        record()
        step_y *= 0.65
        step_angle *= 0.65
    first, last = history[0], history[-1]
    assert last["outer"] > last["inner"] > 0
    assert last["span"] < first["span"] / 3
    assert last["difference"] < first["difference"] * 2 / 3
    assert last["left_span"] > 0 and last["right_span"] > 0
    assert all(a["difference"] >= b["difference"] for a, b in zip(history, history[1:]))
    for item in history:
        assert item["inner"] <= min(dist(item["center"], p) for p in points) + EPS
        assert item["outer"] >= max(dist(item["center"], p) for p in points) - EPS
    info("初弧差積", first["difference"])
    info("終弧差積", last["difference"])
    info("內外中數", (last["inner_area"] + last["outer_area"]) / 2)
    return dict(points=points, history=history, first=first, last=last)


HARWON_SINE = {30: 0.50000000, 36: 0.58778525, 45: 0.70710678,
               60: 0.86602540, 72: 0.95105652}


def check_harwon():
    section("割圜八線表")
    for degrees, tabulated in HARWON_SINE.items():
        exact = math.sin(math.radians(degrees))
        check(f"八線表 正弦 {degrees}度", tabulated, round(exact, 8))
        info(f"八線表 正弦 {degrees}度 較差", abs(exact - tabulated))
    check("五十四度 餘弦 = 三十六度 正弦", HARWON_SINE[36], round(math.cos(math.radians(54)), 8))


# ───────────────────────── 세로쓰기 조판 ─────────────────────────
PHRASE_BREAKS = "，、："
SENTENCE_BREAKS = "。；？"
PUNCTUATION = set(PHRASE_BREAKS + SENTENCE_BREAKS)
TXT_FONT = r"\fontsize{13.5pt}{13.5pt}\selectfont"
NOTE_FONT = r"\fontsize{8pt}{8pt}\selectfont"


def vtext(paras, x0, y0, y1, xmin, cell=0.56, colsep=0.80, body_font=TXT_FONT, rules=None):
    """세로쓰기, 오른쪽 열부터. paras: [(text, {indent, font, gap})]. 〔…〕 = 雙行夾註."""
    if x0 >= 0:
        x0 = 0.34 + (x0 - 0.34) * TEXT_X_SCALE
        xmin = 0.34 if abs(xmin) < EPS else 0.34 + (xmin - 0.34) * TEXT_X_SCALE
    else:
        x0 = -0.34 + (x0 + 0.34) * TEXT_X_SCALE
        xmin = -0.34 + (xmin + 0.34) * TEXT_X_SCALE
    colsep *= TEXT_X_SCALE
    y0, y1 = y0 * Y_SCALE, y1 * Y_SCALE
    if rules:
        rules = tuple(y * Y_SCALE for y in rules)
    out, x = [], x0
    column_centers = set()
    ncell = int((y0 - y1) / cell + 1e-9)
    nrow = cell * 0.52                     # 夾註 한 줄 높이
    for text, opt in paras:
        x -= opt.get("gap", 0) * colsep
        i = float(opt.get("indent", 0))
        font = opt.get("font", body_font)
        tag = opt.get("tag")
        if tag:
            if i + len(tag) + 1 >= ncell:
                x, i = x - colsep, 0.0
            column_centers.add(round(x, 5))
            y_top = y0 - i * cell
            tag_bottom = y_top - len(tag) * cell - 0.08
            out.append(f"\\fill ({x - 0.29:.3f},{y_top + 0.02:.3f}) rectangle ({x + 0.29:.3f},{tag_bottom:.3f});")
            for j, ch in enumerate(tag):
                out.append(f"\\node[text=white, inner sep=0pt, font=\\fontsize{{11pt}}{{11pt}}\\selectfont] at ({x:.3f},{y_top - (j + 0.5) * cell:.3f}) {{{ch}}};")
            i += len(tag) + 0.55
        k = 0
        while k < len(text):
            ch = text[k]
            if ch in PUNCTUATION:
                if ch in SENTENCE_BREAKS:
                    yb = y0 - i * cell
                    out.append(f"\\node[circle, draw, line width=0.45pt, inner sep=0.7pt] at ({x + 0.28:.3f},{yb + 0.10:.3f}) {{}};")
                k += 1
                continue
            if ch == "〔":
                j = text.index("〕", k)
                note = [c for c in text[k + 1:j] if c not in PUNCTUATION]
                k = j + 1
                while note:
                    rows_avail = int((ncell - i) * cell / nrow + 1e-9)
                    if rows_avail < 1:
                        x, i = x - colsep, 0.0
                        continue
                    r = min(math.ceil(len(note) / 2), rows_avail)
                    chunk, note = note[:2 * r], note[2 * r:]
                    rc = math.ceil(len(chunk) / 2)
                    for n, c in enumerate(chunk):
                        col, row = divmod(n, rc)
                        xx = x + (0.15 if col == 0 else -0.15)
                        yy = y0 - i * cell - (row + 0.5) * nrow
                        out.append(f"\\node[inner sep=0pt, font={NOTE_FONT}] at ({xx:.3f},{yy:.3f}) {{{c}}};")
                    i += math.ceil(rc * nrow / cell - 1e-9)
                    if note:
                        x, i = x - colsep, 0.0
                continue
            if i >= ncell:
                x, i = x - colsep, 0.0
            column_centers.add(round(x, 5))
            out.append(f"\\node[inner sep=0pt, font={font}] at ({x:.3f},{y0 - (i + 0.5) * cell:.3f}) {{{ch}}};")
            i += 1
            k += 1
        x -= colsep
    assert x + colsep >= xmin - 1e-6, f"세로쓰기 칸 넘침: {paras[0][0][:8]}…"
    if rules and column_centers:
        centers = sorted(column_centers, reverse=True)
        boundaries = [centers[0] + colsep / 2]
        boundaries += [(a + b) / 2 for a, b in zip(centers, centers[1:])]
        boundaries.append(centers[-1] - colsep / 2)
        top, bottom = rules
        ruled = [f"\\draw[line width=0.28pt] ({xx:.3f},{bottom:.3f}) -- ({xx:.3f},{top:.3f});"
                 for xx in boundaries]
        out = ruled + out
    return "\n".join(out)


def vlab(x, y, s, font=r"\scriptsize", extra="fill=white, inner sep=1pt"):
    body = "\\\\".join(s)
    return f"\\node[{extra}, font={font}, align=center] at ({x:.3f},{y:.3f}) {{\\shortstack{{{body}}}}};"


def dot(x, y, size="1.4pt"):
    return f"\\node[circle, fill, inner sep={size}] at ({x:.4f},{y:.4f}) {{}};"


def cn_num(n):
    digits = "〇一二三四五六七八九"
    if n < 10:
        return digits[n]
    if n < 20:
        return "十" + (digits[n % 10] if n % 10 else "")
    tens, ones = divmod(n, 10)
    return digits[tens] + "十" + (digits[ones] if ones else "")


def cn_int(n):
    assert 0 <= n < 10000
    if n < 20:
        return cn_num(n)
    digits = "〇一二三四五六七八九"
    out, zero = [], False
    for divisor, unit in ((1000, "千"), (100, "百"), (10, "十"), (1, "")):
        digit = n // divisor % 10
        if digit:
            if zero and out:
                out.append("〇")
            if digit != 1 or divisor != 10 or out:
                out.append(digits[digit])
            out.append(unit)
            zero = False
        elif out:
            zero = True
    return "".join(out)


def cn_measure(value, digits=4, unit="步"):
    """不滿一步則不書步, 首位之〇分·〇厘 亦不書 (例: 〇·〇四〇六 → 四厘〇毫六絲)."""
    scaled = int(round(value * 10 ** digits))
    whole, fraction = divmod(scaled, 10 ** digits)
    out = [cn_int(whole), unit] if whole else []
    names = "分厘毫絲忽微"
    for i in range(digits):
        digit = fraction // 10 ** (digits - i - 1) % 10
        if digit or out:
            out.extend(("〇一二三四五六七八九"[digit], names[i]))
    while len(out) > 2 and out[-2] == "〇":
        out = out[:-2]
    return "".join(out) or "〇" + unit


def cn_round(value, digits=4):
    """板上所書之數 (술문 표시값). 표시값끼리 가감해야 독자가 다시 셈해도 맞는다."""
    return round(value * 10 ** digits) / 10 ** digits


def radial_bottom(cy, radius, radial):
    return min(cy + radius * radial(1.0, t) * math.sin(t)
               for t in (2 * math.pi * i / 720 for i in range(720)))


def caption(x, top, s, font=r"\scriptsize", extra="inner sep=0pt"):
    """도형 아래 세로 캡션: 위끝을 고정하고 아래로 늘어나게 해서 글자 수와 무관하게 도형을 침범하지 않는다."""
    return vlab(x, top, s, font, extra + ", anchor=north")


Y_SCALE = 0.715
TEXT_X_SCALE = 1.506
DRAW_RIGHT = r"\begin{scope}[shift={(3.30,0)},scale=0.715]"
DRAW_LEFT = r"\begin{scope}[shift={(-3.30,0)},scale=0.715]"
DRAW_FULL = r"\begin{scope}[scale=0.715]"
DRAW_END = r"\end{scope}"


def plate(title, folio):
    """Draw a landscape double border and a central banxin with fishtails."""
    s = [r"\fill[white] (-0.34,-8.82) rectangle (0.34,8.82);",
         r"\draw[line width=1.25pt] (-13.0,-9.0) rectangle (13.0,9.0);",
         r"\draw[line width=0.45pt] (-12.82,-8.82) rectangle (12.82,8.82);",
         r"\fill (-0.34,8.04) rectangle (0.34,8.82);",
         r"\fill (-0.34,-8.82) rectangle (0.34,-8.04);",
         r"\fill (-0.34,7.83) -- (0.34,7.83) -- (0.00,7.40) -- cycle;",
         r"\fill (-0.34,6.97) -- (0.34,6.97) -- (0.00,7.40) -- cycle;",
         r"\fill (-0.34,-6.97) -- (0.34,-6.97) -- (0.00,-7.40) -- cycle;",
         r"\fill (-0.34,-7.83) -- (0.34,-7.83) -- (0.00,-7.40) -- cycle;",
         r"\draw[line width=0.65pt] (-0.34,-8.82) -- (-0.34,8.82);",
         r"\draw[line width=0.65pt] (0.34,-8.82) -- (0.34,8.82);"]
    y = 8.95 * Y_SCALE
    for ch in "堆象圖說":
        s.append(f"\\node[font=\\fontsize{{10pt}}{{10pt}}\\selectfont] at (0.00,{y:.3f}) {{{ch}}};")
        y -= 0.62 * Y_SCALE
    y = 5.70 * Y_SCALE
    for ch in title:
        if ch == " ":
            y -= 0.38 * Y_SCALE
            continue
        s.append(f"\\node[font=\\fontsize{{11pt}}{{11pt}}\\selectfont] at (0.00,{y:.3f}) {{{ch}}};")
        y -= 0.66 * Y_SCALE
    y = -8.20 * Y_SCALE
    for ch in folio:
        s.append(f"\\node[font=\\fontsize{{12pt}}{{12pt}}\\selectfont] at (0.00,{y:.3f}) {{{ch}}};")
        y -= 0.58 * Y_SCALE
    return "\n".join(s)


PREAMBLE = r"""\documentclass[11pt,a4paper,landscape]{article}
\usepackage[margin=12mm]{geometry}
\usepackage{tikz}
\usetikzlibrary{patterns}
\usepackage{xcolor}
\definecolor{zhu}{RGB}{158,54,45}
\definecolor{qing}{RGB}{38,83,112}
\definecolor{ink}{RGB}{25,25,25}
\usepackage{fontspec}
\usepackage{xeCJK}
\IfFontExistsTF{Liberation Serif}{\setmainfont{Liberation Serif}}{\setmainfont{DejaVu Serif}}
\IfFontExistsTF{Noto Serif CJK KR}{\setCJKmainfont{Noto Serif CJK KR}}{\setCJKmainfont{NanumMyeongjo}}
\xeCJKsetup{CJKspace=true}
\pagestyle{empty}
\begin{document}
\centering
"""


def page1(g):
    o = [r"\newpage\noindent\begin{tikzpicture}[x=1cm,y=1cm]", plate("田分", "一")]

    # ── 오른쪽 반: 半方 ──
    o.append(vtext([("半方", {"font": r"\Large"})], 7.4, 11.9, 9.0, 6.0))
    o.append(DRAW_RIGHT)
    o.append(r"\begin{scope}[shift={(4.0,8.25)}, scale=5.6]")
    o.append(r"\begin{scope}\clip " + path(g["cross"]) + r";\fill[black!85] (-0.6,-0.6) rectangle (0.6,0.6);\fill[white] (0,0) circle (0.5);\end{scope}")
    o.append(r"\draw[line width=1.1pt] (0,0) circle (0.5);")
    o.append(r"\draw[line width=1.1pt] " + path(g["zhong_sq"]) + ";")
    o.append(r"\draw[thin] (-0.25,0) -- (0.25,0) (0,-0.25) -- (0,0.25);")
    for k, c in g["arms"].items():
        o.append(r"\draw[line width=0.9pt] " + path(c) + ";")
        o.append(vlab((c[0][0] + c[2][0]) / 2, (c[0][1] + c[2][1]) / 2, k, r"\tiny", "inner sep=0pt"))
    o.append(vlab(-0.125, 0.125, "甲", r"\scriptsize", "inner sep=0pt"))
    o.append(vlab(0.125, -0.125, "中", r"\small\bfseries", "inner sep=0pt"))
    o.append(dot(0, 0))
    o.append(r"\end{scope}")
    o.append(DRAW_END)
    o.append(vtext([
        ('今有圓田，徑一。中田居中，上小、左小、右小、下小附之，積幾何。', {"tag": "問"}),
        ('二中田，或曰八小田。', {"tag": "答曰"}),
        ('入天元一為徑，半分為實，以自乗之，得中田。小田之邊為四分徑，自之得中田之分田。上小、左小、右小、下小，相併積成中田。加中田，即得。', {"tag": "術曰"}),
        ('〔四小田即中田之分田，故二中田亦八小田也。〕', {"tag": "註"}),
    ], 7.4, 4.6, -11.9, 0.0,
                   cell=0.62, body_font=r"\fontsize{15pt}{15pt}\selectfont", rules=(4.75, -12.32)))

    # ── 왼쪽 반: 三分名古率 ──
    o.append(vtext([("三分名古率", {"font": r"\Large"})], -1.55, 11.9, 6.0, -2.4))
    o.append(DRAW_LEFT)
    o.append(r"\begin{scope}[shift={(-5.0,8.25)}, scale=5.6]")
    o.append(r"\fill[qing!18] (0,0) circle (0.5);")
    o.append(r"\fill[pattern=north east lines, pattern color=qing] (0,0) circle (0.5);")
    o.append(r"\fill[white] " + path(g["outline"]) + ";")
    o.append(r"\begin{scope}\clip " + path(g["outline"]) + r";\fill[ink!85] (-0.6,-0.6) rectangle (0.6,0.6);\fill[white] (0,0) circle (0.5);\end{scope}")
    o.append(r"\draw[line width=1.1pt] (0,0) circle (0.5);")
    for c in g["cells"]:
        o.append(r"\draw[line width=0.8pt] " + path(c) + ";")
    o.append(vlab(0, 0.09, "中", r"\small\bfseries", "inner sep=0pt"))
    o.append(dot(0, 0))
    o.append(vlab(0.405, 0.30, "青", r"\tiny", "text=qing, fill=white, inner sep=0.5pt"))
    o.append(vlab(0.28, 0.465, "黑", r"\tiny", "text=white, inner sep=0pt"))
    o.append(r"\end{scope}")
    o.append(DRAW_END)
    o.append(vtext([
        ('今有圓田，徑一。三分其徑為中田之邊，積幾何。', {"tag": "問"}),
        ('七中田。', {"tag": "答曰"}),
        ('入天元一為徑，以三除之為實，自乗之積為中田。中田因六，加中心一田，為圓田積。', {"tag": "術曰"}),
        ('〔青不足，黑過足，相消得中心。其率二十八比九，見楊輝筭法。〕', {"tag": "註"}),
    ],
                   -1.55, 4.6, -11.9, -8.3, cell=0.62,
                   body_font=r"\fontsize{15pt}{15pt}\selectfont", rules=(4.75, -12.32)))
    o.append(r"\end{tikzpicture}")
    return "\n".join(o)


def page2(g):
    o = [r"\newpage\noindent\begin{tikzpicture}[x=1cm,y=1cm]", plate("積角三", "二"),
         r"\draw[line width=0.65pt] (0.34,3.396) -- (12.82,3.396);",
         r"\draw[line width=0.65pt] (-12.82,3.396) -- (-0.34,3.396);"]

    # ── 오른쪽: 旋花積 · 南草花積 ──
    o.append(vtext([("旋花積〔十方積〕", {"font": r"\large"}),
                    ("南草花積〔五方積〕", {"font": r"\large"})], 7.4, 11.9, 5.2, 5.0))
    o.append(DRAW_RIGHT)
    o.append(r"\begin{scope}[shift={(2.8,8.15)}, scale=2.6]")
    o.append(r"\draw[line width=0.6pt] (0,0) circle (1);")
    for t in g["tri_cha"]:
        o.append(r"\fill[pattern=north east lines] " + path(t) + ";")
    for x, y in g["dec"]:
        o.append(f"\\draw[zhu, line width=0.45pt] (0,0) -- ({x:.5f},{y:.5f});")
    o.append(r"\draw[line width=1.1pt] " + path(g["dec"]) + ";")
    o.append(r"\draw[line width=1.0pt] " + path(g["pent"]) + ";")
    o.append(dot(0, 0))
    o.append(r"\end{scope}")
    o.append(DRAW_END)

    # ── 왼쪽: 六分圖 ──
    o.append(vtext([("六分圖〔此積不包中宮〕", {"font": r"\large"})], -1.55, 11.9, 5.2, -2.4))
    o.append(DRAW_LEFT)
    o.append(r"\begin{scope}[shift={(-5.0,8.15)}, scale=2.6]")
    for k, t in enumerate(g["tris"]):
        if k % 2 == 0:
            o.append(r"\fill[pattern=north east lines] " + path(t) + ";")
    o.append(r"\draw[line width=1.1pt] (0,0) circle (1);")
    for t in g["tris"]:
        o.append(r"\draw[zhu, line width=0.65pt] " + path(t) + ";")
    o.append(r"\draw[line width=1.2pt] " + path(g["hexa"]) + ";")
    for x, y in g["hexa"]:
        o.append(dot(x, y, "1.6pt"))
    o.append(r"\node[circle, draw, fill=white, line width=0.9pt, inner sep=2.6pt] at (0,0) {};")
    o.append(vlab(0.0, -0.32, "虛一", r"\tiny", "fill=white, inner sep=0.5pt"))
    o.append(r"\end{scope}")
    o.append(DRAW_END)

    head = {"font": r"\large"}
    o.append(vtext([
        ('今有圓，半徑一步，內容五方、十方，各積及差積幾何。', {"tag": "問"}),
        (f"南草花積{cn_measure(g['nancao'], 3)}，旋花積{cn_measure(g['xuanhua'], 3)}，差積{cn_measure(cn_round(g['xuanhua'], 3) - cn_round(g['nancao'], 3), 3)}。", {"tag": "答曰"}),
        ('立天元一為半徑，自乗為冪。置五開方，倍之加十，復開方，乗冪，五因、八除，得南草花積。置五開方，倍之以減十，復開方，乗冪，五因、四除，得旋花積。相消得差積。', {"tag": "術曰"}),
        ('〔南草花積或曰五方積，旋花積或曰十方積。欲求其率，置五開方減一，乗南草花積，即得旋花積；減二乗之，即差積；復之得圓面。〕', {"tag": "註"}),
    ], 7.4, 4.2, -11.9, 0.0, rules=(4.75, -12.32)))
    o.append(vtext([
        ('又有圓，半徑一步，內容六方，六倍積幾何。', {"tag": "問"}),
        (f"{cn_measure(g['liubei'], 3)}。", {"tag": "答曰"}),
        ('開方三，以二除，得倍積之實。置七虛一，得六為法，以法乗實，得六倍積。', {"tag": "術曰"}),
        ('〔此積不包中宮。六角之點并中心為七，虛其中心，餘六三角相合。〕', {"tag": "註"}),
    ], -1.55, 4.2, -11.9, -8.3, rules=(4.75, -12.32)))
    o.append(r"\end{tikzpicture}")
    return "\n".join(o)


def page3(g):
    P = g["P"]
    names = "aLdpmqcgfeb"
    o = [r"\newpage\noindent\begin{tikzpicture}[x=1cm,y=1cm]",
         r"\draw[line width=0.65pt] (0.34,1.108) -- (12.82,1.108);",
         r"\draw[line width=0.65pt] (-12.82,1.108) -- (-0.34,1.108);"]
    o.append(DRAW_FULL)
    o.append(r"\begin{scope}[shift={(-0.2,6.8)}, scale=1.22]")
    for k, (x, y) in P.items():
        o.append(f"\\coordinate ({k}) at ({x},{y});")
    o.append(r"\draw[thin] plot[smooth cycle, tension=0.55] coordinates {"
             + " ".join(f"({P[k][0]},{P[k][1]})" for k in names) + "};")
    o.append(r"\draw[zhu, line width=0.7pt, dash pattern=on 4pt off 2pt] " + path(g["hull"]) + ";")
    o.append(r"\fill[pattern=north east lines] (b) -- (e) -- (f) -- (g) -- cycle;")
    o.append(r"\draw[line width=1.2pt] " + path(g["outline"]) + ";")
    o.append(r"\draw[line width=0.8pt] (a) -- (d) (a) -- (c) (d) -- (m) -- (c) (b) -- (g);")
    o.append(r"\draw[zhu, line width=0.6pt, densely dashed] (-4.9,1.2) -- (6.1,1.2);")
    o.append(r"\draw[line width=0.5pt] (2.0,1.0) -- (2.2,1.0) -- (2.2,1.2);")
    for k in names:
        o.append(dot(*P[k], "1.7pt"))
    for x, y, s in [(6.35, 1.2, "衡"), (3.8, 1.45, "甲"), (3.4, -0.85, "乙"), (1.72, 0.3, "丙"),
                    (2.42, 0.82, "矩"), (3.6, 0.3, "右臂"), (-2.95, 0.35, "左臂"), (-1.37, -2.3, "左脚"),
                    (1.17, -2.45, "右脚"), (-1.15, 0.65, "中田"), (0.85, -0.35, "引繩")]:
        o.append(vlab(x, y, s, r"\scriptsize"))
    o.append(vlab(0.75, -2.05, "凹", r"\tiny", "inner sep=0pt"))
    o.append(vlab(-5.0, 0.4, "凸", r"\tiny", "inner sep=0pt"))
    o.append(r"\end{scope}")
    o.append(DRAW_END)
    o.append(vtext([("大田定衡", {"font": r"\small"}), ("小田置角", {"font": r"\small"})],
                   -7.5, 11.6, 6.0, -8.3, cell=0.48, colsep=0.6))
    o.append(vtext([
        ('今有田，四界凹凸不齊，積幾何。', {"tag": "問"}),
        ('二十七步一分一厘。', {"tag": "答曰"}),
        ('置凹凸，立衡，以分面後之得密面。立衡，置甲位，折矩引繩得乙、丙。置甲為實，加乙以二除，得均數。取均數為橫，置丙為縱，相乗得右臂。以三斜求積術求左臂、左脚、右脚。引繩分中田，以三斜求積術得積。併之，即得。', {"tag": "術曰"}),
        ('〔朱面為大率，黑面為中率，密未知。〕', {"tag": "註"}),
    ], 7.4, 1.0, -11.9, -8.3, rules=(1.55, -12.32)))
    o.append(plate("立表引繩 置凹凸立衡", "三"))
    o.append(r"\end{tikzpicture}")
    return "\n".join(o)




def page4(g):
    s, h = g["s"], g["h"]
    o = [r"\newpage\noindent\begin{tikzpicture}[x=1cm,y=1cm]", plate("高足杯積", "四"),
         r"\draw[line width=0.65pt] (0.34,3.396) -- (12.82,3.396);",
         r"\draw[line width=0.65pt] (-12.82,3.396) -- (-0.34,3.396);"]

    # ── 오른쪽 반엽: 高足杯 ──
    o.append(DRAW_RIGHT)
    oy = 11.75 - (h + 2 * s)
    o.append(f"\\begin{{scope}}[shift={{(4.18,{oy:.4f})}}]")
    for q in g["squares"]:
        o.append(r"\draw[line width=0.9pt] " + path(q) + ";")
    for k in range(6):
        x, y = g["hexa"][k]
        o.append(f"\\draw[zhu, line width=0.6pt, dashed] (0,0) -- ({x:.5f},{y:.5f});")
    for t in g["tris"].values():
        o.append(r"\draw[zhu, line width=0.65pt] " + path(t) + ";")
    o.append(r"\draw[line width=1.1pt] " + path(g["hexa"]) + ";")
    o.append(dot(0, 0, "1.3pt"))
    o.append(vlab(1.33 * s, 0.0, "等邊", r"\scriptsize", "inner sep=0.5pt"))
    o.append(r"\end{scope}")
    o.append(DRAW_END)

    # ── 왼쪽 반엽: 尖堆 布筭 ──
    def jiandui(cx, top, mark):
        out, step = [], 0.66
        for r, c in g["jiandui"]:
            x = cx + (c - r / 2) * step
            y = top - r * step * 0.9
            if mark == "sq":
                out.append(f"\\draw[line width=0.8pt] ({x - 0.2:.3f},{y - 0.2:.3f}) rectangle ({x + 0.2:.3f},{y + 0.2:.3f});")
            else:
                a = 0.48
                out.append(f"\\draw[line width=0.8pt] ({x - a / 2:.3f},{y - a * 0.29:.3f}) -- ({x + a / 2:.3f},{y - a * 0.29:.3f}) -- ({x:.3f},{y + a * 0.58:.3f}) -- cycle;")
        return "\n".join(out)

    o.append(vtext([("乗正田倍", {"font": r"\large"}), ("法：二又三分一厘", {"font": r"\normalsize"})],
                   -1.55, 11.7, 5.2, -3.2, cell=0.6, colsep=0.72))
    o.append(DRAW_LEFT)
    o.append(jiandui(-3.95, 9.4, "sq"))
    o.append(DRAW_END)
    o.append(vtext([("乗三角倍", {"font": r"\large"})], -5.55, 11.7, 5.2, -6.4, cell=0.6))
    o.append(DRAW_LEFT)
    o.append(jiandui(-7.25, 9.4, "tri"))
    o.append(DRAW_END)

    big = dict(cell=0.62, body_font=r"\fontsize{15pt}{15pt}\selectfont", rules=(4.75, -12.32))
    o.append(vtext([
        ('今有高足杯，正田十，三角四，龜文一。三角積如一，緫積幾何。', {"tag": "問"}),
        ('三十三又一分。', {"tag": "答曰"}),
    ],
                   7.4, 4.6, -11.9, 0.0, **big))
    o.append(vtext([
        ('置十為實，以法為二又三分一厘，相乗實法，得正田積。加十，得高足杯積。', {"tag": "術曰"}),
        ('〔龜文如三角之六倍積，故三角有十，正田有十，尖堆以布筭。法者，正田與三角之比也。〕', {"tag": "註"}),
    ],
                   -1.55, 4.6, -11.9, -8.3, **big))
    o.append(r"\end{tikzpicture}")
    return "\n".join(o)


def page5(g):
    o = [r"\newpage\noindent\begin{tikzpicture}[x=1cm,y=1cm]", plate("堆垜 梯垜", "五"),
         r"\draw[line width=0.65pt] (0.34,3.396) -- (12.82,3.396);",
         r"\draw[line width=0.65pt] (-12.82,3.396) -- (-0.34,3.396);"]
    o.append(vtext([("梯垜", {"font": r"\Large"})], 7.4, 11.9, 9.0, 6.0))

    o.append(DRAW_RIGHT)
    cx, step, top = 4.05, 0.46, 10.85
    for row, count in enumerate(g["counts"]):
        y = top - row * 0.48
        for j in range(count):
            x = cx + (j - (count - 1) / 2) * step
            o.append(f"\\node[circle, draw, line width=0.65pt, inner sep=1.8pt] at ({x:.3f},{y:.3f}) {{}};")
        o.append(vlab(6.65, y, cn_num(count), r"\scriptsize", "inner sep=0pt"))
    o.append(r"\draw[line width=0.75pt] (1.80,11.15) -- (6.30,11.15) -- (4.70,7.05) -- (3.40,7.05) -- cycle;")
    o.append(DRAW_END)

    o.append(vtext([("上下相併", {"font": r"\Large"})], -1.55, 11.9, 9.0, -2.4))
    o.append(DRAW_LEFT)
    cx, step = -4.80, 0.38
    for row, count in enumerate(g["counts"]):
        y = top - row * 0.48
        for j in range(11):
            x = cx + (j - 5) * step
            style = "draw, line width=0.65pt" if j < count else "fill, line width=0.65pt"
            o.append(f"\\node[circle, {style}, inner sep=1.55pt] at ({x:.3f},{y:.3f}) {{}};")
    o.append(r"\draw[line width=0.75pt] (-7.00,11.12) rectangle (-2.60,7.08);")
    o.append(vlab(-2.20, 9.10, "每併得十一", r"\scriptsize", "fill=white, inner sep=1pt"))
    o.append(DRAW_END)

    big = dict(cell=0.62, body_font=r"\fontsize{15pt}{15pt}\selectfont", rules=(4.75, -12.32))
    o.append(vtext([
        ('今有梯垜，上層九，以次減一，至二而止，凡八層，積幾何。', {"tag": "問"}),
        ('四十四。', {"tag": "答曰"}),
        ('併上下層得十一，以八層乗之，半之，即得。', {"tag": "術曰"}),
        ('〔此平垜也，其形如梯，故併上下而半之。〕', {"tag": "註"}),
    ], 7.4, 4.6, -11.9, 0.0, **big))
    o.append(r"\end{tikzpicture}")
    return "\n".join(o)


def page6(g):
    o = [r"\newpage\noindent\begin{tikzpicture}[x=1cm,y=1cm]", plate("積角 八方十二方層積", "六"),
         r"\draw[line width=0.65pt] (0.34,3.396) -- (12.82,3.396);",
         r"\draw[line width=0.65pt] (-12.82,3.396) -- (-0.34,3.396);"]
    o.append(vtext([("八方層積", {"font": r"\Large"})], 7.4, 11.9, 5.2, 5.0))
    o.append(vtext([("十二方層積", {"font": r"\Large"})], -1.55, 11.9, 5.2, -2.4))

    def polygon_stack(n, center_x, label_side):
        out = []
        y, unit = 10.70, 0.12
        for k in range(1, 6):
            radius = unit * k
            cy = y - radius
            width = 2 * radius * k
            for j in range(k):
                px = center_x - width / 2 + radius + 2 * radius * j
                pts = regular(n, radius, center=(px, cy))
                out.append(r"\draw[line width=0.65pt] " + path(pts) + ";")
                if k >= 2:
                    for x, yv in pts:
                        out.append(f"\\draw[line width=0.22pt] ({px:.4f},{cy:.4f}) -- ({x:.5f},{yv:.5f});")
                if k >= 3:
                    out.append(dot(px, cy, "0.45pt"))
            label_x = center_x + label_side * (width / 2 + 0.30)
            out.append(vlab(label_x, cy, cn_num(k), r"\scriptsize", "inner sep=0pt"))
            y = cy - radius - 0.22
        return "\n".join(out)

    o.append(DRAW_RIGHT)
    o.append(polygon_stack(8, 4.10, -1))
    o.append(DRAW_END)
    o.append(DRAW_LEFT)
    o.append(polygon_stack(12, -4.85, 1))
    o.append(DRAW_END)
    o.append(vtext([
        ('今有八方、十二方，各以半徑一為本形，累之五層，層數如其形數，緫積各幾何。', {"tag": "問"}),
        ('八方，二百二十五乗開方八；十二方，六百七十五。', {"tag": "答曰"}),
        ('以五加一乗五，半之得十五，自乗，得二百二十五。各以本積乗之，得八方、十二方之緫積。', {"tag": "術曰"}),
    ], 7.4, 4.2, -11.9, 0.0, rules=(4.75, -12.32)))
    o.append(vtext([
        ('〔八方本積開方八，十二方本積三。〕', {"tag": "註"}),
        ('〔第一層，半徑一者一；第二層，半徑二者二；第三層，半徑三者三；第四、第五，準此。層數如其形數，形積如半徑之冪，故各層之積為本積乗層數之立方，是正方嵐峯積也。〕', {"tag": "註"}),
        ('〔正方嵐峯積者，一立方、二立方、三立方相併之積也。五層之數，一、八、二十七、六十四、百二十五，併得二百二十五。〕', {"tag": "註"}),
        ('〔若闕初二層，則自三始，猶尖垜之變平垜。以五層全積減初二層積九，即得。〕', {"tag": "註"}),
    ], -1.55, 4.2, -11.9, -8.3, rules=(4.75, -12.32)))
    o.append(r"\end{tikzpicture}")
    return "\n".join(o)


def page7(g):
    P = g["P"]
    names = "aLdpmqcgfeb"
    o = [r"\newpage\noindent\begin{tikzpicture}[x=1cm,y=1cm]",
         r"\draw[line width=0.65pt] (0.34,1.108) -- (12.82,1.108);",
         r"\draw[line width=0.65pt] (-12.82,1.108) -- (-0.34,1.108);"]
    o.append(DRAW_FULL)
    o.append(r"\begin{scope}[shift={(-0.2,6.8)}, scale=1.22]")
    for k, (x, y) in P.items():
        o.append(f"\\coordinate ({k}) at ({x},{y});")
    o.append(r"\fill[pattern=north east lines] (b) -- (e) -- (f) -- (g) -- cycle;")
    o.append(r"\draw[line width=1.2pt] " + path(g["outline"]) + ";")
    o.append(r"\draw[line width=0.8pt] (a) -- (d) (a) -- (c) (d) -- (m) -- (c) (b) -- (g);")
    o.append(r"\draw[zhu, line width=0.6pt, densely dashed] (-4.9,1.2) -- (6.1,1.2);")
    o.append(r"\draw[line width=0.5pt] (2.0,1.0) -- (2.2,1.0) -- (2.2,1.2);")
    for k in names:
        o.append(dot(*P[k], "1.7pt"))
    for x, y, s in [(6.35, 1.2, "衡"), (3.8, 1.45, "甲"), (3.4, -0.85, "乙"), (1.72, 0.3, "丙"),
                    (2.42, 0.82, "矩"), (4.55, 0.3, "右臂"), (-2.95, 0.35, "左臂"), (-1.37, -2.3, "左脚"),
                    (1.17, -2.45, "右脚"), (-1.15, 0.65, "中田"), (0.85, -0.35, "引繩")]:
        o.append(vlab(x, y, s, r"\scriptsize"))
    o.append(vlab(0.75, -2.05, "凹", r"\tiny", "inner sep=0pt"))
    o.append(vlab(-5.0, 0.4, "凸", r"\tiny", "inner sep=0pt"))
    cx, cy = g["center"]
    r = g["radius"]
    o.append(f"\\draw[line width=1.0pt, fill=white] ({cx:.3f},{cy:.3f}) circle ({r:.3f});")
    o.append(f"\\draw[line width=0.45pt] ({cx:.3f},{cy:.3f}) circle ({r * 0.82:.3f});")
    o.append(vlab(cx, cy, "井", r"\small", "inner sep=0pt"))
    o.append(r"\end{scope}")
    o.append(DRAW_END)
    o.append(vtext([
        ('今有凹凸田，中有圓井，徑一步。以古率三求之，實田幾何。', {"tag": "問"}),
        ('二十六步三分六厘。', {"tag": "答曰"}),
        ('立表引繩，分右臂、左臂、左右脚、中田。右臂以甲、乙相併，半之，與丙相乗。左臂、左右脚、中田，各以三斜求積。併之得繩圍積。半井徑自乗，三因得井積。以井積減繩圍積，餘為實田。', {"tag": "術曰"}),
        ('〔繩圍積二十七步一分一厘，井積七分五厘。〕', {"tag": "註"}),
    ], 7.4, 1.0, -11.9, -8.3, rules=(1.55, -12.32)))
    o.append(plate("立表引繩 繩圍容井", "七"))
    o.append(r"\end{tikzpicture}")
    return "\n".join(o)


def page8(g):
    o = [r"\newpage\noindent\begin{tikzpicture}[x=1cm,y=1cm]", plate("商功 方錐層積", "八"),
         r"\draw[line width=0.65pt] (0.34,3.396) -- (12.82,3.396);",
         r"\draw[line width=0.65pt] (-12.82,3.396) -- (-0.34,3.396);"]
    o.append(vtext([("方錐本體", {"font": r"\Large"})], 7.4, 11.9, 5.2, 5.0))
    o.append(vtext([("方錐層積", {"font": r"\Large"})], -1.55, 11.9, 5.2, -2.4))

    def pyramid(cx, cy, r, shaded=False):
        out = []
        t = (cx, cy + 1.35 * r)
        l, rr = (cx - 1.20 * r, cy - 0.45 * r), (cx + 1.20 * r, cy - 0.45 * r)
        f, q = (cx, cy - 0.95 * r), (cx, cy + 0.05 * r)
        center = (cx, cy - 0.45 * r)
        if shaded:
            out.append(r"\fill[pattern=north east lines] " + path([t, f, rr]) + ";")
            out.append(r"\fill[pattern=north east lines] " + path([t, l, f]) + ";")
        for a, z in ((t, l), (t, f), (t, rr), (l, f), (f, rr)):
            out.append(f"\\draw[line width=0.7pt] ({a[0]:.4f},{a[1]:.4f}) -- ({z[0]:.4f},{z[1]:.4f});")
        for a, z in ((t, q), (l, q), (q, rr)):
            out.append(f"\\draw[line width=0.45pt, densely dashed] ({a[0]:.4f},{a[1]:.4f}) -- ({z[0]:.4f},{z[1]:.4f});")
        out.append(f"\\draw[zhu, line width=0.5pt, densely dashed] ({t[0]:.4f},{t[1]:.4f}) -- ({center[0]:.4f},{center[1]:.4f});")
        for x, y in (t, l, rr, f):
            out.append(dot(x, y, "0.65pt"))
        return "\n".join(out)

    o.append(DRAW_RIGHT)
    o.append(pyramid(4.10, 8.30, 1.45, True))
    o.append(DRAW_END)
    o.append(DRAW_LEFT)
    y, unit = 10.65, 0.10
    for k in range(1, 6):
        r = unit * k
        cy = y - 1.35 * r
        width = 2.40 * r * k
        for j in range(k):
            cx = -4.85 - width / 2 + 1.20 * r + 2.40 * r * j
            o.append(pyramid(cx, cy, r))
        o.append(vlab(-4.85 + width / 2 + 0.30, cy, cn_num(k), r"\scriptsize", "inner sep=0pt"))
        y = cy - 1.35 * r - 0.22
    o.append(DRAW_END)

    o.append(vtext([
        ('今有方錐，下方一，高一，累之五層，層數如其體數，全見冪幾何。', {"tag": "問"}),
        ('二百二十五加二百二十五乗開方五。', {"tag": "答曰"}),
        ('半下方為句，高為股，句股各自乗，併而開方，得斜高。四面各以斜高乗下方，半之，併之；加下方自乗，得本積。以二百二十五乗本積，得全見冪。', {"tag": "術曰"}),
    ], 7.4, 4.2, -11.9, 0.0, rules=(4.75, -12.32)))
    o.append(vtext([
        ('〔斜高開方五之半。四面併得開方五，加下方自乗一，為本積。〕', {"tag": "註"}),
        ('〔第一層，下方一高一者一；第二層，下方二高二者二；第三層，下方三高三者三；第四、第五，準此。層數如其體數，見冪如邊之冪，故各層之見冪為本積乗層數之立方，亦正方嵐峯積也。〕', {"tag": "註"}),
        ('〔若闕初二層，以二百十六乗本積，得二百十六加二百十六乗開方五。〕', {"tag": "註"}),
    ], -1.55, 4.2, -11.9, -8.3, rules=(4.75, -12.32)))
    o.append(r"\end{tikzpicture}")
    return "\n".join(o)


def page9(g):
    o = [r"\newpage\noindent\begin{tikzpicture}[x=1cm,y=1cm]", plate("火體山 圓錐層積", "九"),
         r"\draw[line width=0.65pt] (0.34,3.396) -- (12.82,3.396);",
         r"\draw[line width=0.65pt] (-12.82,3.396) -- (-0.34,3.396);"]
    o.append(vtext([("圓錐五層", {"font": r"\Large"})], 7.4, 11.9, 5.2, 5.0))
    o.append(vtext([("正方嵐峯", {"font": r"\Large"})], -1.55, 11.9, 5.2, -2.4))

    o.append(DRAW_RIGHT)
    cx, base_y, apex_y, half = 4.10, 6.25, 10.95, 2.60
    o.append(f"\\draw[line width=1.1pt] ({cx - half:.3f},{base_y:.3f}) -- ({cx:.3f},{apex_y:.3f}) -- ({cx + half:.3f},{base_y:.3f});")
    o.append(f"\\draw[line width=0.8pt] ({cx - half:.3f},{base_y:.3f}) -- ({cx + half:.3f},{base_y:.3f});")
    for i in range(1, 5):
        y = base_y + i * (apex_y - base_y) / 5
        w = half * (1 - i / 5)
        o.append(f"\\draw[zhu, line width=0.55pt] ({cx - w:.3f},{y:.3f}) -- ({cx + w:.3f},{y:.3f});")
        o.append(vlab(cx + w + 0.35, y, cn_num(i), r"\scriptsize", "inner sep=0pt"))
    o.append(vlab(cx + 0.35, base_y, "五", r"\scriptsize", "inner sep=0pt"))
    o.append(f"\\draw[line width=0.8pt] ({cx:.3f},{apex_y:.3f}) ellipse (0.55 and 0.18);")
    o.append(f"\\draw[zhu, line width=0.5pt, densely dashed] ({cx:.3f},{apex_y - 0.1:.3f}) -- ({cx:.3f},{base_y:.3f});")
    o.append(DRAW_END)

    o.append(DRAW_LEFT)
    cx, cy = -4.85, 8.35
    for k in range(1, 6):
        radius = 0.43 * k
        o.append(f"\\draw[line width=0.65pt] ({cx:.3f},{cy:.3f}) circle ({radius:.3f});")
        o.append(vlab(cx + radius / 1.42, cy + radius / 1.42, cn_num(k), r"\tiny", "inner sep=0pt"))
    for i in range(12):
        theta = 2 * math.pi * i / 12
        o.append(f"\\draw[zhu, line width=0.4pt] ({cx:.3f},{cy:.3f}) -- ({cx + 2.15 * math.cos(theta):.4f},{cy + 2.15 * math.sin(theta):.4f});")
    o.append(dot(cx, cy, "1.0pt"))
    o.append(DRAW_END)

    o.append(vtext([
        ('今有火體山，其狀如圓錐，以五層擬之，各層之數幾何。', {"tag": "問"}),
        ('一、八、二十七、六十四、百二十五，併得二百二十五。', {"tag": "答曰"}),
        ('各層本數如正方嵐峯積。每層各置本圓，以本圓之積率本層之數。山形有過不足，則以等高之界所測之積更之。', {"tag": "術曰"}),
    ], 7.4, 4.2, -11.9, 0.0, rules=(4.75, -12.32)))
    o.append(vtext([
        ('〔火體山者，火山之灰及石漿，自火口四積，下緩上銳，其狀如圓錐。〕', {"tag": "註"}),
        ('〔每層本圓，其半徑遞減。第一層半徑一，第二層二，第三層三，第四層四，第五層五。本圓積與層積相比，以損益本層之數。〕', {"tag": "註"}),
    ], -1.55, 4.2, -11.9, -8.3, rules=(4.75, -12.32)))
    o.append(r"\end{tikzpicture}")
    return "\n".join(o)


def contour_drawing(cx, cy, radius, sectors, detailed=False, radial=contour_radius):
    out = []
    step = 2 * math.pi / sectors
    for i in range(sectors):
        t0, t1 = i * step, (i + 1) * step
        r0 = radius * radial(1.0, t0)
        r1 = radius * radial(1.0, t1)
        p0 = (cx + radius * math.cos(t0), cy + radius * math.sin(t0))
        p1 = (cx + radius * math.cos(t1), cy + radius * math.sin(t1))
        q0 = (cx + r0 * math.cos(t0), cy + r0 * math.sin(t0))
        q1 = (cx + r1 * math.cos(t1), cy + r1 * math.sin(t1))
        over = (r0 + r1) / 2 >= radius
        color = "ink!65" if over else "qing!50"
        out.append(f"\\fill[{color}] " + path([p0, q0, q1, p1]) + ";")
        if detailed or i % max(1, sectors // 16) == 0:
            out.append(f"\\draw[zhu, line width=0.35pt] ({cx:.4f},{cy:.4f}) -- ({q0[0]:.4f},{q0[1]:.4f});")
    points = []
    for i in range(120):
        theta = 2 * math.pi * i / 120
        r = radius * radial(1.0, theta)
        points.append((cx + r * math.cos(theta), cy + r * math.sin(theta)))
    out.append(r"\draw[line width=0.85pt] " + path(points) + ";")
    out.append(f"\\draw[zhu, line width=0.55pt, densely dashed] ({cx:.4f},{cy:.4f}) circle ({radius:.4f});")
    return "\n".join(out)


def page10(g):
    o = [r"\newpage\noindent\begin{tikzpicture}[x=1cm,y=1cm]", plate("火體山 等高截積", "十"),
         r"\draw[line width=0.65pt] (0.34,3.396) -- (12.82,3.396);",
         r"\draw[line width=0.65pt] (-12.82,3.396) -- (-0.34,3.396);"]
    o.append(vtext([("等高本圓", {"font": r"\Large"})], 7.4, 11.9, 5.2, 5.0))
    o.append(vtext([("扇分漸密", {"font": r"\Large"})], -1.55, 11.9, 5.2, -2.4))
    o.append(DRAW_RIGHT)
    o.append(contour_drawing(4.10, 8.25, 2.20, 48, True))
    o.append(vlab(6.25, 8.25, "黑", r"\small", "fill=white, inner sep=0.5pt"))
    o.append(vlab(1.95, 8.25, "青", r"\small", "text=qing, fill=white, inner sep=0.5pt"))
    o.append(DRAW_END)
    o.append(DRAW_LEFT)
    for cx, sectors in zip((-7.70, -5.75, -3.80, -2.00), (4, 8, 12, 16)):
        o.append(contour_drawing(cx, 8.30, 0.72, sectors))
        o.append(caption(cx, radial_bottom(8.30, 0.72, contour_radius) - 0.15, cn_num(sectors) + "扇"))
    o.append(DRAW_END)

    o.append(vtext([
        ('今有火體山，等高之界不盡圓，以五層求之，山積幾何。', {"tag": "問"}),
        (f"{cn_measure(g['exact_volume'])}。", {"tag": "答曰"}),
        ('以等高之界圍本層，與本圓相較。均分圓周為若干弧分，各引半徑，成諸扇。每扇以中半徑乗其弧，半之得積。併諸扇積，得本層實積。以本圓積與實積之比，正本層之數。五層相併，得山積。', {"tag": "術曰"}),
    ], 7.4, 4.2, -11.9, 0.0, rules=(4.75, -12.32)))
    o.append(vtext([
        ('〔界內不足者青，界外過者黑。〕', {"tag": "註"}),
        ('〔析之愈密，則所差漸微。四扇、八扇、十二扇、十六扇，其差以次減。〕', {"tag": "註"}),
        ('〔諸扇細積，以密率相推，不專依割圜八線表，故所得或密於表。〕', {"tag": "註"}),
    ], -1.55, 4.2, -11.9, -8.3, rules=(4.75, -12.32)))
    o.append(r"\end{tikzpicture}")
    return "\n".join(o)


def page11(g):
    field = g["field"]
    P = field["P"]
    names = "aLdpmqcgfeb"
    o = [r"\newpage\noindent\begin{tikzpicture}[x=1cm,y=1cm]",
         r"\draw[line width=0.65pt] (0.34,1.108) -- (12.82,1.108);",
         r"\draw[line width=0.65pt] (-12.82,1.108) -- (-0.34,1.108);"]
    o.append(DRAW_FULL)
    o.append(r"\begin{scope}[shift={(-0.2,6.8)}, scale=1.22]")
    for k, (x, y) in P.items():
        o.append(f"\\coordinate ({k}) at ({x},{y});")
    o.append(r"\fill[zhu!10] (b) -- (e) -- (f) -- (g) -- cycle;")
    o.append(r"\fill[pattern=north east lines, pattern color=zhu] (b) -- (e) -- (f) -- (g) -- cycle;")
    o.append(r"\draw[line width=1.2pt] " + path(field["outline"]) + ";")
    o.append(r"\draw[line width=0.8pt] (a) -- (d) (a) -- (c) (d) -- (m) -- (c) (b) -- (g);")
    o.append(r"\draw[zhu, line width=0.6pt, densely dashed] (-4.9,1.2) -- (6.1,1.2);")
    for k in names:
        o.append(dot(*P[k], "1.5pt"))
    for x, y, s in [(6.35, 1.2, "衡"), (3.8, 1.45, "甲"), (3.4, -0.85, "乙"), (1.72, 0.3, "丙"),
                    (4.55, 0.3, "右臂"), (-2.95, 0.35, "左臂"), (-1.37, -2.3, "左脚"),
                    (1.17, -2.45, "右脚"), (-1.15, 0.65, "中田"), (0.85, -0.35, "引繩")]:
        o.append(vlab(x, y, s, r"\scriptsize"))
    cx, cy = field["center"]
    r = field["radius"]
    o.append(f"\\draw[line width=1.0pt, fill=ink!85] ({cx:.3f},{cy:.3f}) circle ({r:.3f});")
    o.append(vlab(cx, cy, "負井", r"\small", "text=white, inner sep=0pt"))
    o.append(vlab(-2.8, 0.9, "正", r"\small", "text=zhu, inner sep=0pt"))
    o.append(r"\end{scope}")
    o.append(DRAW_END)
    o.append(vtext([
        ('今有凹凸田，中有圓井，以正負求之，實田幾何。', {"tag": "問"}),
        ('二十六步三分六厘。', {"tag": "答曰"}),
        ('右臂以甲、乙相併，半之，與丙相乗。左臂、左右脚、中田，各以三斜求積，併為正積。半井徑自乗，三因得井積，入之為負。正負相併，得實田。', {"tag": "術曰"}),
    ], 7.4, 1.0, -11.9, 0.0, rules=(1.55, -12.32)))
    o.append(vtext([
        ('〔諸分田積皆為正，圓井積為負，非有負田，乃所減之數也。〕', {"tag": "註"}),
        ('〔正積二十七步一分一厘，負積七分五厘。〕', {"tag": "註"}),
    ], -1.55, 1.0, -11.9, -8.3, rules=(1.55, -12.32)))
    o.append(plate("正負 繩圍容井", "十一"))
    o.append(r"\end{tikzpicture}")
    return "\n".join(o)


def page12(g):
    o = [r"\newpage\noindent\begin{tikzpicture}[x=1cm,y=1cm]", plate("火體山 火口正負", "十二"),
         r"\draw[line width=0.65pt] (0.34,3.396) -- (12.82,3.396);",
         r"\draw[line width=0.65pt] (-12.82,3.396) -- (-0.34,3.396);"]
    o.append(vtext([("火口倒錐", {"font": r"\Large"})], 7.4, 11.9, 5.2, 5.0))
    o.append(vtext([("內外別率", {"font": r"\Large"})], -1.55, 11.9, 5.2, -2.4))
    o.append(DRAW_LEFT)
    o.append(contour_drawing(-6.35, 8.35, 1.55, 24))
    o.append(contour_drawing(-2.90, 8.35, 1.15, 24, radial=crater_radius))
    top = min(radial_bottom(8.35, 1.55, contour_radius), radial_bottom(8.35, 1.15, crater_radius)) - 0.15
    o.append(caption(-6.35, top, "山外線"))
    o.append(caption(-2.90, top, "火口內線"))
    o.append(DRAW_END)

    o.append(DRAW_RIGHT)
    cx, base_y, apex_y, half = 4.10, 6.25, 10.95, 2.60
    o.append(f"\\draw[line width=1.1pt] ({cx - half:.3f},{base_y:.3f}) -- ({cx:.3f},{apex_y:.3f}) -- ({cx + half:.3f},{base_y:.3f});")
    o.append(f"\\draw[line width=0.8pt] ({cx - half:.3f},{base_y:.3f}) -- ({cx + half:.3f},{base_y:.3f});")
    for i in range(1, 5):
        y = base_y + i * (apex_y - base_y) / 5
        w = half * (1 - i / 5)
        o.append(f"\\draw[zhu, line width=0.55pt] ({cx - w:.3f},{y:.3f}) -- ({cx + w:.3f},{y:.3f});")
    rim_y, bottom_y, rim_half = 10.05, 8.85, 0.48
    crater = [(cx - rim_half, rim_y), (cx + rim_half, rim_y), (cx, bottom_y)]
    o.append(r"\fill[ink!85] " + path(crater) + ";")
    o.append(f"\\draw[line width=0.85pt] ({cx - rim_half:.3f},{rim_y:.3f}) -- ({cx:.3f},{bottom_y:.3f}) -- ({cx + rim_half:.3f},{rim_y:.3f});")
    o.append(f"\\draw[zhu, line width=0.5pt, densely dashed] ({cx - rim_half:.3f},{rim_y:.3f}) -- ({cx:.3f},{apex_y:.3f}) -- ({cx + rim_half:.3f},{rim_y:.3f});")
    o.append(vlab(cx, 9.65, "負", r"\small", "text=white, inner sep=0pt"))
    o.append(vlab(6.05, 7.25, "正", r"\small", "text=zhu, inner sep=0pt"))
    o.append(DRAW_END)

    o.append(vtext([
        ('今有火體山，頂有火口如倒錐，以正負求之，實山積幾何。', {"tag": "問"}),
        (f"{cn_measure(g['net'])}。", {"tag": "答曰"}),
        ('以正負入諸層，山層為正，火口層為負。火口闕初二層，三、四、五之立方相併得二百十六。別以火口等高之界，逐扇求積，與本圓相較，以過不足損益之。以二百十六乗之，得負積。以五層山積減火口負積，餘為實山積。', {"tag": "術曰"}),
    ], 7.4, 4.2, -11.9, 0.0, rules=(4.75, -12.32)))
    o.append(vtext([
        ('〔火口如倒錐，初一、初二兩層不存，故為圓亭。其負層自三始，是正方嵐峯截積也。〕', {"tag": "註"}),
        ('〔山之外線與火口之內線，各自為率，不相假借。〕', {"tag": "註"}),
    ], -1.55, 4.2, -11.9, -8.3, rules=(4.75, -12.32)))
    o.append(r"\end{tikzpicture}")
    return "\n".join(o)


def page13(g):
    o = [r"\newpage\noindent\begin{tikzpicture}[x=1cm,y=1cm]", plate("火體山 正方嵐峰更落一積", "十三"),
         r"\draw[line width=0.65pt] (0.34,3.396) -- (12.82,3.396);",
         r"\draw[line width=0.65pt] (-12.82,3.396) -- (-0.34,3.396);"]
    o.append(vtext([("遞增群峰", {"font": r"\Large"})], 7.4, 11.9, 5.2, 5.0))
    o.append(vtext([("等高中率", {"font": r"\Large"})], -1.55, 11.9, 5.2, -2.4))

    o.append(DRAW_LEFT)
    cx, cy = -4.85, 8.35
    for j in range(1, 6):
        pts = []
        for i in range(120):
            theta = 2 * math.pi * i / 120
            r = ridge_radius(1.60, theta, j)
            pts.append((cx + r * math.cos(theta), cy + r * math.sin(theta)))
        o.append(r"\draw[black!45, line width=0.4pt] " + path(pts) + ";")
    pts = []
    for i in range(120):
        theta = 2 * math.pi * i / 120
        r = ridge_radius(1.60, theta, 3)
        pts.append((cx + r * math.cos(theta), cy + r * math.sin(theta)))
    o.append(r"\draw[zhu, line width=1.0pt] " + path(pts) + ";")
    for r in (0.55, 1.10, 1.65):
        o.append(f"\\draw[zhu, line width=0.35pt, densely dashed] ({cx:.3f},{cy:.3f}) circle ({r:.3f});")
    o.append(vlab(cx, 6.05, "中率", r"\scriptsize", "text=zhu, inner sep=0pt"))
    o.append(DRAW_END)

    o.append(DRAW_RIGHT)
    for j in range(1, 6):
        cx, base_y = 0.90 + (j - 1) * 1.35, 6.75
        height, half = 0.65 + j * 0.40, 0.53
        apex = base_y + height
        o.append(f"\\draw[line width=0.85pt] ({cx - half:.3f},{base_y:.3f}) -- ({cx:.3f},{apex:.3f}) -- ({cx + half:.3f},{base_y:.3f}) -- cycle;")
        for level in (1, 2):
            y = base_y + level * height / 3
            w = half * (1 - level / 3)
            o.append(f"\\draw[zhu, line width=0.4pt] ({cx - w:.3f},{y:.3f}) -- ({cx + w:.3f},{y:.3f});")
        o.append(vlab(cx, 6.25, cn_num(j), r"\scriptsize", "inner sep=0pt"))
    o.append(DRAW_END)

    o.append(vtext([
        ('今有群峰相連，其高沿界漸增。以正方嵐峯積二百二十五為本，更落一積及併筭各幾何。', {"tag": "問"}),
        ('更落一積三百七十一。併筭九萬二千五百七十二步三分二厘三毫。', {"tag": "答曰"}),
        ('置五，自乗得二十五，三因得七十五；六乗五得三十；加一得一百六。以三角垜積三十五乗之，十除，得正方嵐峰更落一積。均諸山等高之界為中率，以同心圓求其積，乗三百七十一與二百二十五，得併筭。', {"tag": "術曰"}),
    ], 7.4, 4.2, -11.9, 0.0, rules=(4.75, -12.32)))
    o.append(vtext([
        ('〔各山先以正方嵐峯積二百二十五為本，三角垜積相併得七十。較本數七十多三百一，乃遞增所增，以次分補各山。〕', {"tag": "註"}),
        ('〔逐山各求其積而併之，得九萬二千六百五十八步九分四厘八毫。差八十六步六分二厘五毫，不及全積千分之一。山形隨高微變，故中率不能盡合。〕', {"tag": "註"}),
    ], -1.55, 4.2, -11.9, -8.3, rules=(4.75, -12.32)))
    o.append(r"\end{tikzpicture}")
    return "\n".join(o)


def page14(g):
    o = [r"\newpage\noindent\begin{tikzpicture}[x=1cm,y=1cm]", plate("立表引繩 弧田過不足", "十四"),
         r"\draw[line width=0.65pt] (0.34,3.396) -- (12.82,3.396);",
         r"\draw[line width=0.65pt] (-12.82,3.396) -- (-0.34,3.396);"]
    o.append(vtext([("增徑移心", {"font": r"\Large"})], 7.4, 11.9, 5.2, 5.0))
    o.append(vtext([("旋向過不足", {"font": r"\Large"})], -1.55, 11.9, 5.2, -2.4))
    points = g["points"]

    def draw_curve(cx, cy, scale):
        out = []
        pts = [(cx + scale * x, cy + scale * y) for x, y in points]
        out.append(r"\draw[line width=0.9pt] " + path(pts) + ";")
        return "\n".join(out)

    def draw_arc(cx, cy, scale, item, which, color):
        center, radius = item["center"], item[which]
        if radius <= EPS:
            return ""
        ox, oy = cx + scale * center[0], cy + scale * center[1]
        angles = []
        for x, y in (points[0], points[-1]):
            angles.append(math.atan2(y - center[1], x - center[0]))
        start, end = angles
        if end < start:
            end += 2 * math.pi
        pts = []
        for i in range(101):
            theta = start + (end - start) * i / 100
            pts.append((ox + scale * radius * math.cos(theta),
                        oy + scale * radius * math.sin(theta)))
        return r"\draw[" + color + ", line width=0.75pt] " + path(pts) + ";"

    o.append(DRAW_RIGHT)
    for cx, cy, index, label in ((1.20, 9.25, 0, "初"), (4.65, 9.25, 3, "增徑"),
                                  (1.20, 6.45, 5, "旋向"), (4.65, 6.45, 16, "密")):
        item = g["history"][index]
        o.append(draw_curve(cx, cy, 1.20))
        o.append(draw_arc(cx, cy, 1.20, item, "inner", "qing"))
        o.append(draw_arc(cx, cy, 1.20, item, "outer", "ink"))
        o.append(dot(cx + 1.20 * item["center"][0], cy + 1.20 * item["center"][1], "0.8pt"))
        o.append(vlab(cx, cy - 1.25, label, r"\scriptsize", "inner sep=0pt"))
    o.append(DRAW_END)

    o.append(DRAW_LEFT)
    last = g["last"]
    o.append(draw_curve(-4.85, 8.20, 2.20))
    o.append(draw_arc(-4.85, 8.20, 2.20, last, "inner", "qing"))
    o.append(draw_arc(-4.85, 8.20, 2.20, last, "outer", "ink"))
    o.append(vlab(-7.35, 8.55, "內", r"\small", "text=qing, inner sep=0pt"))
    o.append(vlab(-2.35, 8.55, "外", r"\small", "inner sep=0pt"))
    o.append(DRAW_END)

    o.append(vtext([
        ('今有弧田，其界不正圓，以內外二弧挾之，積幾何。', {"tag": "問"}),
        (f"{cn_measure((g['last']['inner_area'] + g['last']['outer_area']) / 2)}。", {"tag": "答曰"}),
        ('先以近弧為本，稍稍增其半徑，令外弧常過，內弧常不足。乃引其心，上下移之，使弧與界之距漸近。左右各視正負，過者減，不足者增，偏者旋其徑，所向以差小為準。每轉必以八線表求弦矢。至外內差積不及所限而止，以內外二弧之積取中數，為密。', {"tag": "術曰"}),
    ], 7.4, 4.2, -11.9, 0.0, rules=(4.75, -12.32)))
    o.append(vtext([
        ('〔左右之正負不得相掩。表無其度分，以比例補之。〕', {"tag": "註"}),
        (f"〔初差{cn_measure(g['first']['difference'])}，終差{cn_measure(g['last']['difference'])}，約減三之一。外內各不相掩。〕", {"tag": "註"}),
    ], -1.55, 4.2, -11.9, -8.3, rules=(4.75, -12.32)))
    o.append(r"\end{tikzpicture}")
    return "\n".join(o)


def page20(g):
    o = [r"\newpage\noindent\begin{tikzpicture}[x=1cm,y=1cm]", plate("積角 旋花南草驗密", "二十"),
         r"\draw[line width=0.65pt] (0.34,3.396) -- (12.82,3.396);",
         r"\draw[line width=0.65pt] (-12.82,3.396) -- (-0.34,3.396);"]
    o.append(vtext([("內外容方", {"font": r"\Large"})], 7.4, 11.9, 5.2, 5.0))
    o.append(vtext([("句股復析", {"font": r"\Large"})], -1.55, 11.9, 5.2, -2.4))
    cap_top = min(min(y for _, y in regular(n, 1.30 / g["values"][n]["apothem"], center=(0, 8.30)))
                  for n in (5, 10, 20, 40)) - 0.15
    for cx, sides in ((2.10, 5), (6.10, 10), (-6.55, 20), (-2.95, 40)):
        o.append(DRAW_RIGHT if cx > 0 else DRAW_LEFT)
        item = g["values"][sides]
        radius = 1.30
        outer_radius = radius / item["apothem"]
        o.append(f"\\draw[zhu, line width=0.5pt, densely dashed] ({cx:.3f},8.30) circle ({radius:.3f});")
        o.append(r"\draw[line width=0.65pt] " + path(regular(sides, outer_radius, center=(cx, 8.30))) + ";")
        o.append(r"\draw[line width=0.85pt] " + path(regular(sides, radius, center=(cx, 8.30))) + ";")
        o.append(caption(cx, cap_top, cn_num(sides) + "方"))
        o.append(DRAW_END)
    o.append(DRAW_RIGHT)
    o.append(vlab(1.55, 10.75, "內", r"\small", "inner sep=0pt"))
    o.append(vlab(2.65, 10.75, "外", r"\small", "inner sep=0pt"))
    o.append(DRAW_END)

    o.append(vtext([
        ('今有圓，半徑一，內容五方、十方、二十方、四十方，外切亦然。以驗密率，內外積各幾何。', {"tag": "問"}),
        (f"四十方內積{cn_measure(g['values'][40]['inner'])}，外積{cn_measure(g['values'][40]['outer'])}，密率{cn_measure(MILU).replace('步', '又')}在內外之間。", {"tag": "答曰"}),
        ('以句股半弦復析其弧。內方不足，外方有過，圓積常在內外之間。每復析其弧，差約四除。', {"tag": "術曰"}),
    ], 7.4, 4.2, -11.9, 0.0, rules=(4.75, -12.32)))
    o.append(vtext([
        ('〔五方、十方本積以開方得之，已見第二板。〕', {"tag": "註"}),
        (f"〔五方內外差{cn_measure(g['values'][5]['span'])}，十方差{cn_measure(g['values'][10]['span'])}，二十方差{cn_measure(g['values'][20]['span'])}，四十方差{cn_measure(g['values'][40]['span'])}。〕", {"tag": "註"}),
        ('〔此以內外過不足驗密率，非以方為圓也。析之愈密，則所限愈狹。〕', {"tag": "註"}),
    ], -1.55, 4.2, -11.9, -8.3, rules=(4.75, -12.32)))
    o.append(r"\end{tikzpicture}")
    return "\n".join(o)


def page18(g):
    o = [r"\newpage\noindent\begin{tikzpicture}[x=1cm,y=1cm]", plate("火體山 過不足析分", "十八"),
         r"\draw[line width=0.65pt] (0.34,3.396) -- (12.82,3.396);",
         r"\draw[line width=0.65pt] (-12.82,3.396) -- (-0.34,3.396);"]
    o.append(vtext([("青黑別積", {"font": r"\Large"})], 7.4, 11.9, 5.2, 5.0))
    o.append(vtext([("疎密析分", {"font": r"\Large"})], -1.55, 11.9, 5.2, -2.4))

    def edges_drawing(cx, cy, radius, edges):
        for a, b in zip(edges, edges[1:]):
            r0, r1 = uneven_radius(radius, a), uneven_radius(radius, b)
            p0 = (cx + radius * math.cos(a), cy + radius * math.sin(a))
            p1 = (cx + radius * math.cos(b), cy + radius * math.sin(b))
            q0 = (cx + r0 * math.cos(a), cy + r0 * math.sin(a))
            q1 = (cx + r1 * math.cos(b), cy + r1 * math.sin(b))
            color = "ink!65" if (r0 + r1) / 2 >= radius else "qing!50"
            o.append(r"\fill[" + color + "] " + path([p0, q0, q1, p1]) + ";")
            o.append(f"\\draw[zhu, line width=0.4pt] ({cx:.4f},{cy:.4f}) -- ({q0[0]:.4f},{q0[1]:.4f});")
        points = []
        for i in range(240):
            theta = 2 * math.pi * i / 240
            r = uneven_radius(radius, theta)
            points.append((cx + r * math.cos(theta), cy + r * math.sin(theta)))
        o.append(r"\draw[line width=0.85pt] " + path(points) + ";")
        o.append(f"\\draw[zhu, line width=0.5pt, densely dashed] ({cx:.4f},{cy:.4f}) circle ({radius:.4f});")

    o.append(DRAW_RIGHT)
    edges_drawing(4.10, 8.30, 2.20, g["uniform"])
    o.append(caption(4.10, radial_bottom(8.30, 2.20, uneven_radius) - 0.12, "均分"))
    o.append(vlab(5.95, 9.45, "黑", r"\small", "fill=white, inner sep=0.5pt"))
    o.append(vlab(3.25, 7.65, "青", r"\small", "text=qing, fill=white, inner sep=0.5pt"))
    o.append(DRAW_END)
    o.append(DRAW_LEFT)
    edges_drawing(-4.85, 8.30, 2.20, g["adaptive"])
    o.append(caption(-4.85, radial_bottom(8.30, 2.20, uneven_radius) - 0.12, "疎密"))
    o.append(DRAW_END)

    o.append(vtext([
        ('今有火體山，等高之界一曲甚急。以本圓為中，界外黑，界內青。不更求全圓，惟求青黑之積，各幾何。', {"tag": "問"}),
        (f"黑積{cn_measure(g['positive'])}，青積{cn_measure(g['negative'])}，相減得{cn_measure(cn_round(g['positive']) - cn_round(g['negative']))}。", {"tag": "答曰"}),
        ('逐扇以中半徑求積，與本圓扇相減。黑為正，青為負，相併得過不足。界之曲急處加密，緩處從疏。', {"tag": "術曰"}),
    ], 7.4, 4.2, -11.9, 0.0, rules=(4.75, -12.32)))
    o.append(vtext([
        (f"〔均十二扇，較差{cn_measure(g['uniform_error'])}。疎密十二扇，較差{cn_measure(g['adaptive_error'])}。扇數相同，而差約為均分{cn_int(round(g['uniform_error'] / g['adaptive_error']))}分之一。〕", {"tag": "註"}),
        ('〔青黑各從正負，先別其積而後相併，不可使過不足相掩。〕', {"tag": "註"}),
    ], -1.55, 4.2, -11.9, -8.3, rules=(4.75, -12.32)))
    o.append(r"\end{tikzpicture}")
    return "\n".join(o)


def page19(g):
    o = [r"\newpage\noindent\begin{tikzpicture}[x=1cm,y=1cm]", plate("火體山 層扇較差", "十九"),
         r"\draw[line width=0.65pt] (0.34,3.396) -- (12.82,3.396);",
         r"\draw[line width=0.65pt] (-12.82,3.396) -- (-0.34,3.396);"]
    o.append(vtext([("析層縱差", {"font": r"\Large"})], 7.4, 11.9, 5.2, 5.0))
    o.append(vtext([("析扇橫差", {"font": r"\Large"})], -1.55, 11.9, 5.2, -2.4))
    o.append(DRAW_RIGHT)
    cx, base_y, apex_y, half = 4.10, 6.15, 11.05, 2.55
    o.append(f"\\draw[line width=1.0pt] ({cx - half:.3f},{base_y:.3f}) -- ({cx:.3f},{apex_y:.3f}) -- ({cx + half:.3f},{base_y:.3f}) -- cycle;")
    for k in range(1, 10):
        y = base_y + (apex_y - base_y) * k / 10
        w = half * (1 - k / 10)
        o.append(f"\\draw[zhu, line width=0.5pt] ({cx - w:.4f},{y:.4f}) -- ({cx + w:.4f},{y:.4f});")
    o.append(vlab(cx + 2.75, 8.55, "十層", r"\scriptsize", "inner sep=0pt"))
    o.append(DRAW_END)
    o.append(DRAW_LEFT)
    o.append(contour_drawing(-4.85, 8.30, 2.20, 12, radial=uneven_radius))
    o.append(vlab(-4.85 - 2.75, 8.30, "十二扇", r"\scriptsize", "inner sep=0pt"))
    o.append(DRAW_END)

    o.append(vtext([
        ('今有火體山，析層析扇以求其積。欲知縱橫二差所自，山積幾何。', {"tag": "問"}),
        (f"二十層二十四扇，得{cn_measure(g['combined'][(20, 24)])}。", {"tag": "答曰"}),
        ('以十層十二扇為本。縱則扇積已密而專析層，橫則層積已密而專析扇。各置其差，無問正負，差大者先密之。', {"tag": "術曰"}),
    ], 7.4, 4.2, -11.9, 0.0, rules=(4.75, -12.32)))
    o.append(vtext([
        (f"〔十層縱差{cn_measure(g['vertical'][10], 5)}，二十層縱差{cn_measure(g['vertical'][20], 5)}，約四除。十二扇橫差{cn_measure(g['horizontal'][12], 5)}，二十四扇橫差不及一絲。〕", {"tag": "註"}),
        ('〔此山橫差大於縱差，故先密其扇，後薄其層。若山形相反，則隨其所差而先後之。〕', {"tag": "註"}),
        ('〔層扇合筭，二差正負或相掩，不得以合差之小為盡密。〕', {"tag": "註"}),
    ], -1.55, 4.2, -11.9, -8.3, rules=(4.75, -12.32)))
    o.append(r"\end{tikzpicture}")
    return "\n".join(o)


def page16(g):
    o = [r"\newpage\noindent\begin{tikzpicture}[x=1cm,y=1cm]", plate("立表引繩 繩圍弧田", "十六"),
         r"\draw[line width=0.65pt] (0.34,3.396) -- (12.82,3.396);",
         r"\draw[line width=0.65pt] (-12.82,3.396) -- (-0.34,3.396);"]
    o.append(vtext([("凸凹正負", {"font": r"\Large"})], 7.4, 11.9, 5.2, 5.0))
    o.append(vtext([("弧田密率", {"font": r"\Large"})], -1.55, 11.9, 5.2, -2.4))
    left, right = g["arcs"]
    boundary = [(-4.0, -2.0), (4.0, -2.0), (4.0, 2.0)]
    boundary += list(reversed(right["points"][:-1]))
    boundary += list(reversed(left["points"][:-1]))
    o.append(DRAW_RIGHT)
    o.append(r"\begin{scope}[shift={(4.0,7.25)}, scale=0.95]")
    o.append(r"\fill[zhu!10] " + path(boundary) + ";")
    o.append(r"\draw[line width=1.0pt] " + path(boundary) + ";")
    o.append(r"\draw[zhu, line width=0.55pt, densely dashed] (-4,2) -- (4,2);")
    o.append(r"\draw[zhu, line width=0.5pt, densely dashed] (-4,-2) -- (-4,2) (4,-2) -- (4,2);")
    o.append(r"\fill[ink!85] (2,-0.5) circle (0.5);")
    o.append(vlab(2, -0.5, "負井", r"\small", "text=white, inner sep=0pt"))
    o.append(vlab(-2.0, 2.95, "凸弧為正", r"\scriptsize", "text=zhu, inner sep=0pt"))
    o.append(vlab(2.0, 1.10, "凹弧為負", r"\scriptsize", "inner sep=0pt"))
    o.append(vlab(0.0, -1.35, "直界三十二", r"\scriptsize", "inner sep=0pt"))
    o.append(r"\end{scope}")
    o.append(DRAW_END)

    o.append(DRAW_LEFT)
    cx, cy, scale = -3.15, 8.15, 1.35
    center = left["center"]
    ox, oy = cx + scale * center[0], cy + scale * center[1]
    pts = [(cx + scale * x, cy + scale * y) for x, y in left["points"]]
    o.append(r"\draw[line width=0.9pt] " + path(pts) + ";")
    for radius, color in ((math.sqrt(8) - g["allowance"], "qing"),
                          (math.sqrt(8) + g["allowance"], "ink")):
        arc = []
        for i in range(101):
            theta = math.radians(135 - 90 * i / 100)
            arc.append((ox + scale * radius * math.cos(theta), oy + scale * radius * math.sin(theta)))
        o.append(r"\draw[" + color + ", line width=0.65pt] " + path(arc) + ";")
    o.append(f"\\draw[zhu, line width=0.5pt, densely dashed] ({pts[0][0]:.4f},{pts[0][1]:.4f}) -- ({pts[-1][0]:.4f},{pts[-1][1]:.4f});")
    o.append(vlab(-7.25, 10.15, "內", r"\small", "text=qing, inner sep=0pt"))
    o.append(vlab(-2.50, 10.15, "外", r"\small", "inner sep=0pt"))
    o.append(DRAW_END)

    o.append(vtext([
        ('今有田廣八，縱四，上界二弧，左凸右凹，弦各四。其中有圓井，徑一。實田幾何。', {"tag": "問"}),
        (f"{cn_measure(g['net'])}。", {"tag": "答曰"}),
        ('直界以方田得三十二。凸弧為正，凹弧為負，各以增徑、移心、旋向作內外二弧，至差不及五分乃止，取中數，以加減田積。半井徑自乗，以密率乗之，得井積。以減田積，得實田。', {"tag": "術曰"}),
    ], 7.4, 4.2, -11.9, 0.0, rules=(4.75, -12.32)))
    o.append(vtext([
        ('〔二弧之積適等，正負相消，曲界之田仍三十二，非無弧積也。〕', {"tag": "註"}),
        (f"〔井積{cn_measure(g['well'])}。復以古率三求之，得{cn_measure(g['old_net'])}。二率較差{cn_measure(g['difference'])}。〕", {"tag": "註"}),
        ('〔凡凸者加之，凹者減之，各從其正負，不得先併二弧而掩其形。〕', {"tag": "註"}),
    ], -1.55, 4.2, -11.9, -8.3, rules=(4.75, -12.32)))
    o.append(r"\end{tikzpicture}")
    return "\n".join(o)


def page17(g):
    o = [r"\newpage\noindent\begin{tikzpicture}[x=1cm,y=1cm]", plate("商功 方錐析層", "十七"),
         r"\draw[line width=0.65pt] (0.34,3.396) -- (12.82,3.396);",
         r"\draw[line width=0.65pt] (-12.82,3.396) -- (-0.34,3.396);"]
    o.append(vtext([("薄層內外", {"font": r"\Large"})], 7.4, 11.9, 5.2, 5.0))
    o.append(vtext([("見冪別求", {"font": r"\Large"})], -1.55, 11.9, 5.2, -2.4))
    o.append(DRAW_RIGHT)
    cx, top, base, half = 4.10, 11.05, 6.30, 2.35
    layers, thickness = 5, (top - base) / 5
    for k in range(1, layers + 1):
        y0, y1 = top - (k - 1) * thickness, top - k * thickness
        w = half * k / layers
        o.append(f"\\draw[line width=0.8pt] ({cx - w:.4f},{y0:.4f}) -- ({cx - w:.4f},{y1:.4f}) -- ({cx + w:.4f},{y1:.4f}) -- ({cx + w:.4f},{y0:.4f});")
        if k == 1:
            o.append(f"\\draw[line width=0.8pt] ({cx - w:.4f},{y0:.4f}) -- ({cx + w:.4f},{y0:.4f});")
    o.append(f"\\draw[zhu, line width=0.8pt] ({cx:.3f},{top:.3f}) -- ({cx + half:.3f},{base:.3f});")
    o.append(f"\\draw[zhu, line width=0.8pt] ({cx:.3f},{top:.3f}) -- ({cx - half:.3f},{base:.3f});")
    o.append(vlab(cx + 2.65, 8.55, "斜高", r"\scriptsize", "text=zhu, inner sep=0pt"))
    o.append(DRAW_END)
    o.append(DRAW_LEFT)
    for x, layers in zip((-7.55, -5.75, -3.95, -2.15), (5, 10, 20, 40)):
        item = g["values"][layers]
        base_y, scale = 6.45, 8.0
        o.append(f"\\fill[qing!45] ({x - 0.48:.3f},{base_y:.3f}) rectangle ({x - 0.10:.3f},{base_y + scale * item['inner']:.3f});")
        o.append(f"\\draw[line width=0.75pt] ({x + 0.10:.3f},{base_y:.3f}) rectangle ({x + 0.48:.3f},{base_y + scale * item['outer']:.3f});")
        o.append(f"\\draw[zhu, line width=0.55pt] ({x - 0.60:.3f},{base_y + scale * g['exact']:.3f}) -- ({x + 0.60:.3f},{base_y + scale * g['exact']:.3f});")
        o.append(caption(x, base_y - 0.15, cn_num(layers) + "層"))
    o.append(vlab(-7.80, 10.75, "內", r"\small", "text=qing, inner sep=0pt"))
    o.append(vlab(-7.10, 10.75, "外", r"\small", "inner sep=0pt"))
    o.append(DRAW_END)

    o.append(vtext([
        ('今有方錐，下方一，高一。析為五、十、二十、四十層，外層以下方為廣，內層以上方為廣。積及全見冪各幾何。', {"tag": "問"}),
        ('積三分之一。全見冪一加開方五。', {"tag": "答曰"}),
        ('內外相減，差為層數分之一。實積常在內外之間，取內外中數，層倍則差約四除，得三分之一。見冪不可與體積同求，以半下方為句，高為股，求得斜高。四面各以斜高乗下方，半之，併之，加下冪一，得全見冪。', {"tag": "術曰"}),
    ], 7.4, 4.2, -11.9, 0.0, rules=(4.75, -12.32)))
    o.append(vtext([
        ('〔五層差五分一，十層差十分一，二十、四十準此。五層內積二十五分之六，外積二十五分之十一。〕', {"tag": "註"}),
        ('〔若併諸層橫直之面，五層得三又五分二，四十層得三又二十分一，析之愈密終近三，不近開方五。〕', {"tag": "註"}),
        ('〔斜高開方五之半，四面併得開方五。〕', {"tag": "註"}),
    ], -1.55, 4.2, -11.9, -8.3, rules=(4.75, -12.32)))
    o.append(r"\end{tikzpicture}")
    return "\n".join(o)


def page15(g):
    o = [r"\newpage\noindent\begin{tikzpicture}[x=1cm,y=1cm]", plate("土體山 圓亭析層", "十五"),
         r"\draw[line width=0.65pt] (0.34,3.396) -- (12.82,3.396);",
         r"\draw[line width=0.65pt] (-12.82,3.396) -- (-0.34,3.396);"]
    o.append(vtext([("圓亭薄層", {"font": r"\Large"})], 7.4, 11.9, 5.2, 5.0))
    o.append(vtext([("循界圓截", {"font": r"\Large"})], -1.55, 11.9, 5.2, -2.4))
    o.append(DRAW_RIGHT)
    cx, base_y, top_y = 4.10, 6.15, 10.95
    lower_half, upper_half = 2.55, 0.85
    outline = [(cx - lower_half, base_y), (cx + lower_half, base_y),
               (cx + upper_half, top_y), (cx - upper_half, top_y)]
    o.append(r"\draw[line width=1.0pt] " + path(outline) + ";")
    for k in range(1, 10):
        y = base_y + (top_y - base_y) * k / 10
        half = lower_half - (lower_half - upper_half) * k / 10
        o.append(f"\\draw[zhu, line width=0.5pt] ({cx - half:.4f},{y:.4f}) -- ({cx + half:.4f},{y:.4f});")
    o.append(f"\\draw[zhu, line width=0.5pt, densely dashed] ({cx:.3f},{base_y:.3f}) -- ({cx:.3f},{top_y:.3f});")
    o.append(vlab(cx + 2.75, base_y, "下徑六", r"\scriptsize", "inner sep=0pt"))
    o.append(vlab(cx + 1.35, top_y, "上徑二", r"\scriptsize", "inner sep=0pt"))
    o.append(vlab(cx + 0.35, 8.55, "高二", r"\scriptsize", "inner sep=0pt"))
    o.append(DRAW_END)
    o.append(DRAW_LEFT)
    o.append(contour_drawing(-6.25, 8.35, 1.65, 24, radial=soil_radius))
    o.append(contour_drawing(-2.90, 8.35, 1.15, 24, radial=soil_radius))
    top = min(radial_bottom(8.35, 1.65, soil_radius), radial_bottom(8.35, 1.15, soil_radius)) - 0.15
    o.append(caption(-6.25, top, "下層之界"))
    o.append(caption(-2.90, top, "上層之界"))
    o.append(DRAW_END)

    o.append(vtext([
        ('今有土體山如圓亭，下徑六，上徑二，高二，積幾何。', {"tag": "問"}),
        (f"{cn_measure(g['exact'])}。", {"tag": "答曰"}),
        ('析為薄層，各以層數除高為厚。逐點量其半徑，自乗，以密率乗之，得圓截積。以本層之厚乗之，併諸層為山積。山界不盡圓，則逐層循等高之界，均分四十八扇，各以中半徑求扇積，以代本圓。', {"tag": "術曰"}),
    ], 7.4, 4.2, -11.9, 0.0, rules=(4.75, -12.32)))
    o.append(vtext([
        ('〔密率以一百三十六兆三千八十一億二千一百五十七萬一百十七為法，四百二十八兆二千二百四十五億九千三百三十四萬九千三百四為實。〕', {"tag": "註"}),
        (f"〔析為五、十、二十、四十層。四十層得{cn_measure(g['approximations'][40])}，差{cn_measure(g['errors'][3])}。〕", {"tag": "註"}),
        ('〔五、十、二十、四十層之較差，以次約四除。層愈薄，則圓截積愈近於實。〕', {"tag": "註"}),
    ], -1.55, 4.2, -11.9, -8.3, rules=(4.75, -12.32)))
    o.append(r"\end{tikzpicture}")
    return "\n".join(o)


FRONT_MATTER = [
    ("緫設 名數率法", "緫一", [
        ("自乗之積也。面積亦稱冪。", {"tag": "冪"}),
        ("實為本數，法為齊實之數。實如法而一，得所求。", {"tag": "法實"}),
        ("步下曰分、厘、毫、絲、忽、微，皆以十退。", {"tag": "位數"}),
        ("周三徑一。半徑自乗，三因，得圓積。", {"tag": "古率"}),
        ("以一百三十六兆三千八十一億二千一百五十七萬一百十七為法，四百二十八兆二千二百四十五億九千三百三十四萬九千三百四為實。", {"tag": "密率"}),
    ], [
        ("所加為正，所減為負，非別有負田負積。", {"tag": "正負"}),
        ("外積有過，內積不足，實積在內外之間。", {"tag": "過不足"}),
        ("內外二積相併，半之，得中數。", {"tag": "中數"}),
        ("朱為引繩、句股及諸分線。", {"tag": "朱墨"}),
        ("青為不足，黑為過足。正負圖則朱為正，黑為負。", {"tag": "青黑"}),
    ]),
    ("緫設 田積弧積", "緫二", [
        ("徑半之，自乗，得中田。四分徑為小田之邊，八小田為其積。", {"tag": "半方"}),
        ("徑三除為邊，七田相併，圓率二十八比九。", {"tag": "三分名古率"}),
        ("立半徑一為冪。置五開方，倍之加十，復開方，乗冪，五因八除。", {"tag": "南草花積"}),
        ("置五開方，倍之以減十，復開方，乗冪，五因四除。", {"tag": "旋花積"}),
        ("開方三，以二除，得倍積之實。置七虛一，以六乗之。", {"tag": "六倍積"}),
    ], [
        ("小斜冪乗大斜冪。別置小大冪相併，減中斜冪，半之，自乗，以減前積，四約之，開方。", {"tag": "三斜求積"}),
        ("折矩以立衡，甲乙平行，丙為直距。甲乙相併，半之，乗丙，得右臂積。", {"tag": "折矩"}),
        ("句股各自乗，相併，開方為弦。", {"tag": "句股"}),
        ("弧兩端相引為弦，弦至弧之中距為矢。", {"tag": "弦矢"}),
        ("中半徑乗其弧，半之，得扇積。", {"tag": "扇積"}),
        ("表有正弦、餘弦。表無其度分，以比例補之。", {"tag": "八線表"}),
        ("內外二弧相挾，差積至所限而止，取中數。增徑、移心、旋向，左右各視正負。", {"tag": "弧田過不足"}),
    ]),
    ("緫設 堆垜體積", "緫三", [
        ("自一起，逐層增一。併上下層，以層數乗之，半之，得積。", {"tag": "尖垜"}),
        ("始項非一，逐層增減如一。亦併上下層，以層數乗之，半之。", {"tag": "平垜"}),
        ("上九下二，凡八層。每併得十一，八因，半之，得四十四。", {"tag": "梯垜"}),
        ("一立方、二立方、三立方相併，至若干層。層數加一乗層數，半之，自乗，得積。", {"tag": "正方嵐峯積"}),
        ("初若干層不存，以全積減所闕積。", {"tag": "截積"}),
    ], [
        ("下方自乗，乗高，三而一。", {"tag": "方錐"}),
        ("半徑自乗，以密率及高乗之，三而一。", {"tag": "圓錐"}),
        ("上下半徑各自乗，又相乗，三項相併，以密率及高乗之，三而一。", {"tag": "圓亭"}),
        ("半徑自乗，以密率乗之，得圓積。乗層厚，得圓截積。", {"tag": "圓截積"}),
        ("體外諸面之積。方錐四面，各以斜高乗下方，半之，加下冪為全見冪。層面之積不可代斜面。", {"tag": "見冪"}),
        ("半下方為句，高為股，句股各自乗，相併，開方。", {"tag": "斜高"}),
    ]),
    ("緫設 等高諸術", "緫四", [
        ("山體同高之周界，逐層循之以求實積。", {"tag": "等高之界"}),
        ("每層以其半徑所立之圓，為損益之本。", {"tag": "本圓"}),
        ("本圓積與實界積相比，以正本層之數。", {"tag": "比例損益"}),
        ("均諸山等高之界為中率，以同心圓求積。山形隨高而變，則逐山別筭較差。", {"tag": "中率"}),
        ("三角垜積者，層數與加一加二相連乗，六除。別置三乗層冪，加六乗層數，又加一，以三角垜積乗之，十除。", {"tag": "正方嵐峰更落一積"}),
    ], [
        ("以層數除高為厚，逐點量半徑，求圓截積，各乗其厚而併之。", {"tag": "析層"}),
        ("扇積已密，專析層以求其差，是為縱差。", {"tag": "縱差"}),
        ("層積已密，專析扇以求其差，是為橫差。二差正負或相掩，當各置而較之。", {"tag": "橫差"}),
        ("界之曲急處加密，緩處從疏。惟求青黑之積，不更求全圓。", {"tag": "疎密析分"}),
        ("內方不足，外方有過。以句股復析其弧，密率常在內外之間。", {"tag": "內外容方"}),
    ]),
]


CONTENTS = [
    ("序", "序"),
    ("緫設名數率法", "緫一"),
    ("緫設田積弧積", "緫二"),
    ("緫設堆垜體積", "緫三"),
    ("緫設等高諸術", "緫四"),
    ("田分", "一"),
    ("積角三", "二"),
    ("立表引繩置凹凸立衡", "三"),
    ("高足杯積", "四"),
    ("堆垜梯垜", "五"),
    ("積角八方十二方層積", "六"),
    ("立表引繩繩圍容井", "七"),
    ("商功方錐層積", "八"),
    ("火體山圓錐層積", "九"),
    ("火體山等高截積", "十"),
    ("正負繩圍容井", "十一"),
    ("火體山火口正負", "十二"),
    ("火體山正方嵐峰更落一積", "十三"),
    ("立表引繩弧田過不足", "十四"),
    ("土體山圓亭析層", "十五"),
    ("立表引繩繩圍弧田", "十六"),
    ("商功方錐析層", "十七"),
    ("火體山過不足析分", "十八"),
    ("火體山層扇較差", "十九"),
    ("積角旋花南草驗密", "二十"),
]


def cover_page():
    o = [r"\noindent\begin{tikzpicture}[x=1cm,y=1cm]",
         r"\draw[line width=1.4pt] (-13.0,-9.0) rectangle (13.0,9.0);",
         r"\draw[line width=0.5pt] (-12.82,-8.82) rectangle (12.82,8.82);"]
    o.append(vlab(6.40, 0.0, "堆象圖說", r"\fontsize{44pt}{44pt}\selectfont", "inner sep=0pt"))
    o.append(r"\end{tikzpicture}")
    return "\n".join(o)


def contents_page():
    o = [r"\newpage\noindent\begin{tikzpicture}[x=1cm,y=1cm]", plate("目錄", "")]
    for i, (title, folio) in enumerate(CONTENTS[:13]):
        x = 12.20 - i * 0.85
        o.append(vlab(x, 4.50, title, r"\fontsize{10pt}{10pt}\selectfont", "inner sep=0pt"))
        o.append(vlab(x, 1.30, folio, r"\fontsize{8pt}{8pt}\selectfont", "inner sep=0pt"))
    for i, (title, folio) in enumerate(CONTENTS[13:]):
        x = -1.00 - i * 0.95
        o.append(vlab(x, 4.50, title, r"\fontsize{10pt}{10pt}\selectfont", "inner sep=0pt"))
        o.append(vlab(x, 1.30, folio, r"\fontsize{8pt}{8pt}\selectfont", "inner sep=0pt"))
    o.append(r"\end{tikzpicture}")
    return "\n".join(o)


def preface_page():
    o = [r"\newpage\noindent\begin{tikzpicture}[x=1cm,y=1cm]", plate("序", "")]
    style = dict(cell=0.90, colsep=1.60, body_font=r"\fontsize{18pt}{18pt}\selectfont")
    o.append(vtext([("數不自發。", {}), ("得象而顯。", {})], 7.4, 5.5, -5.5, 0.0, **style))
    o.append(vtext([("圖說以成之。", {}), ("堆推分合以得之。", {})], -1.55, 5.5, -5.5, -8.3, **style))
    o.append(r"\end{tikzpicture}")
    return "\n".join(o)


def front_pages():
    pages = [cover_page(), contents_page(), preface_page()]
    for title, folio, right, left in FRONT_MATTER:
        start = r"\newpage\noindent\begin{tikzpicture}[x=1cm,y=1cm]"
        o = [start, plate(title, folio)]
        o.append(vtext(right, 7.4, 11.6, -11.9, 0.0, rules=(11.9, -12.32)))
        o.append(vtext(left, -1.55, 11.6, -11.9, -8.3, rules=(11.9, -12.32)))
        o.append(r"\end{tikzpicture}")
        pages.append("\n".join(o))
    return "\n".join(pages)


def build_tex():
    RECORDS.clear()
    check_harwon()
    g1, g2, g3, g4 = compute_p1(), compute_p2(), compute_p3(), compute_p4()
    g5, g6, g7 = compute_p5(), compute_p6(), compute_p7(g3)
    g8, g9, g10 = compute_p8(), compute_p9(), compute_p10()
    g11, g12 = compute_p11(g7), compute_p12(g10)
    g13, g14 = compute_p13(), compute_p14()
    g15, g16, g17 = compute_p15(), compute_p16(), compute_p17()
    g18, g19, g20 = compute_p18(), compute_p19(), compute_p20()
    pages = (front_pages() + page1(g1) + page2(g2) + page3(g3) + page4(g4)
             + page5(g5) + page6(g6) + page7(g7) + page8(g8) + page9(g9) + page10(g10)
             + page11(g11) + page12(g12) + page13(g13) + page14(g14)
             + page15(g15) + page16(g16) + page17(g17) + page18(g18) + page19(g19) + page20(g20))
    return PREAMBLE + pages + "\n\\end{document}\n"


def main():
    here = Path(__file__).resolve().parent
    tex_path = here / "quadrature_plates.tex"
    tex_path.write_text(build_tex(), encoding="utf-8")
    print(f"검산 {sum(r[3] is not None for r in RECORDS)}건 전부 통과 → {tex_path.name}")
    engine = shutil.which("xelatex") or shutil.which("lualatex")
    if not engine:
        print("xelatex/lualatex 없음: PDF 생략")
        return
    for _ in range(2):
        r = subprocess.run([engine, "-interaction=nonstopmode", "-halt-on-error", tex_path.name],
                           cwd=here, capture_output=True, text=True)
        if r.returncode != 0:
            print(r.stdout[-3000:])
            raise SystemExit("TeX 컴파일 실패")
    print(f"{tex_path.with_suffix('.pdf').name} 생성 ({Path(engine).name})")


if __name__ == "__main__":
    main()
