# -*- coding: utf-8 -*-
"""打砖块游戏 - 完整版
功能:
- 开始页面 / 设置(难度/音量/震动) / 商店(球/挡板皮肤/道具) / 退出
- 砖块积分(后排分数更高) / 破碎粒子动画 / 屏幕震动
- 多个挡板&球的皮肤、可叠加道具
"""
import pygame as pg
import random
import math
import struct

# === 初始化 ===
pg.init()
try:
    pg.mixer.init()
except Exception:
    pass
SCREEN_W, SCREEN_H = 800, 600
screen = pg.display.set_mode((SCREEN_W, SCREEN_H))
pg.display.set_caption("打砖块游戏")
clock = pg.time.Clock()

# === 颜色 ===
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GRAY = (120, 120, 130)
DARK = (18, 22, 32)
PANEL = (45, 55, 80)
PANEL_HOVER = (70, 85, 120)
PANEL_ACTIVE = (90, 140, 220)
GREEN = (80, 220, 120)
RED = (235, 80, 80)
BLUE = (80, 150, 255)
YELLOW = (250, 220, 80)
ORANGE = (250, 160, 70)
PURPLE = (200, 100, 230)
CYAN = (80, 220, 220)
PINK = (255, 130, 200)
ROW_COLORS = [RED, ORANGE, YELLOW, GREEN, CYAN, BLUE, PURPLE]

# === 字体(支持中文) ===
def _mkfont(size, bold=False):
    for name in ("microsoftyaheiui", "microsoftyahei", "simhei", "simsun", "arialunicodems", "arial"):
        try:
            f = pg.font.SysFont(name, size, bold=bold)
            t = f.render("测", True, WHITE)
            if t.get_width() > 2:
                return f
        except Exception:
            continue
    return pg.font.Font(None, size)

font_huge = _mkfont(64, True)
font_big  = _mkfont(36, True)
font_med  = _mkfont(22)
font_small= _mkfont(18)
font_tiny = _mkfont(14)

# === 存档 ===
save = {
    "coins": 300,
    "owned_balls": ["default"],
    "owned_paddles": ["default"],
    "selected_ball": "default",
    "selected_paddle": "default",
    "props": {"extra_life": 0, "wide_paddle": 0, "slow_ball": 0, "multi_ball": 0},
    "difficulty": 1,
    "volume": 60,
    "vibration": True,
    "high_score": 0,
}

# === 商品数据 ===
BALL_SKINS = [
    {"id": "default", "name": "经典白", "price": 0,    "color": (255, 255, 255), "rainbow": False},
    {"id": "red",     "name": "烈焰红", "price": 100,  "color": (255,  90,  90), "rainbow": False},
    {"id": "blue",    "name": "深海蓝", "price": 150,  "color": ( 90, 160, 255), "rainbow": False},
    {"id": "gold",    "name": "土豪金", "price": 400,  "color": (255, 215,   0), "rainbow": False},
    {"id": "rainbow", "name": "彩虹球", "price": 1500, "color": None,             "rainbow": True},
]
PADDLE_SKINS = [
    {"id": "default", "name": "经典白", "price": 0,    "color": (255, 255, 255)},
    {"id": "red",     "name": "烈焰红", "price": 100,  "color": (255,  90,  90)},
    {"id": "blue",    "name": "深海蓝", "price": 150,  "color": ( 90, 160, 255)},
    {"id": "gold",    "name": "土豪金", "price": 400,  "color": (255, 215,   0)},
]
PROPS_LIST = [
    {"id": "extra_life",  "name": "额外生命", "price": 200, "icon": "❤", "desc": "开局多1条命,堆叠生效"},
    {"id": "wide_paddle", "name": "宽挡板",   "price": 180, "icon": "▭", "desc": "本局挡板宽度 +50%"},
    {"id": "slow_ball",   "name": "减速球",   "price": 180, "icon": "◐", "desc": "本局球速 x0.7"},
    {"id": "multi_ball",  "name": "三球齐发", "price": 500, "icon": "✪", "desc": "本局同时3球出击"},
]
DIFFICULTIES = {
    1: {"name": "简单", "rows": 4,  "cols": 9,  "ball_speed": 5.0, "color": ( 80, 200, 120)},
    2: {"name": "中等", "rows": 5,  "cols": 11, "ball_speed": 6.5, "color": (250, 200,  90)},
    3: {"name": "困难", "rows": 7,  "cols": 13, "ball_speed": 8.5, "color": (235,  90,  90)},
}

# === 音效(程序化生成短音) ===
sounds = {}
def make_tone(freq, dur):
    try:
        sr = 22050
        n = int(sr * dur)
        data = bytearray()
        for i in range(n):
            t = i / sr
            env = min(1.0, t * 200, (dur - t) * 200, 1.0)
            v = int(15000 * env * math.sin(2 * math.pi * freq * t))
            data += struct.pack('<h', v)
        return pg.mixer.Sound(buffer=bytes(data))
    except Exception:
        return None

def init_sounds():
    for n, f, d in [("hit", 440, 0.04), ("brick", 700, 0.06), ("lose", 150, 0.4),
                    ("win", 880, 0.5), ("buy", 1200, 0.1), ("click", 1000, 0.03)]:
        sounds[n] = make_tone(f, d)

def apply_volume():
    v = save["volume"] / 100
    for s in sounds.values():
        if s:
            try: s.set_volume(v)
            except Exception: pass

def play_sound(name):
    if sounds.get(name):
        try: sounds[name].play()
        except Exception: pass

init_sounds()
apply_volume()

# === 全局状态 ===
state = "menu"   # menu / settings / shop / serving / playing / win / lose / paused
bricks = []
balls = []
paddle = pg.Rect(0, 0, 110, 15)
particles = []
score = 0
lives = 1
shake_amount = 0.0
shop_tab = 0
volume_dragging = False
ui = {}           # 当前帧的点击区域,各 draw 函数填充

def get_ball_skin():
    for s in BALL_SKINS:
        if s["id"] == save["selected_ball"]:
            return s
    return BALL_SKINS[0]

def get_paddle_skin():
    for s in PADDLE_SKINS:
        if s["id"] == save["selected_paddle"]:
            return s
    return PADDLE_SKINS[0]

def add_shake(amount):
    global shake_amount
    if save["vibration"]:
        shake_amount = max(shake_amount, amount)

def reset_save():
    save["coins"] = 300
    save["owned_balls"] = ["default"]
    save["owned_paddles"] = ["default"]
    save["selected_ball"] = "default"
    save["selected_paddle"] = "default"
    save["props"] = {"extra_life": 0, "wide_paddle": 0, "slow_ball": 0, "multi_ball": 0}
    save["difficulty"] = 1
    save["volume"] = 60
    save["vibration"] = True
    save["high_score"] = 0
    apply_volume()

# === 砖块 ===
def build_bricks():
    diff = DIFFICULTIES[save["difficulty"]]
    rows, cols = diff["rows"], diff["cols"]
    bw, bh = 65, 22
    gap = 4
    total_w = cols * bw + (cols - 1) * gap
    ox = (SCREEN_W - total_w) // 2
    oy = 60
    bricks.clear()
    for r in range(rows):
        for c in range(cols):
            x = ox + c * (bw + gap)
            y = oy + r * (bh + gap)
            score_val = (rows - r) * 10   # 越靠后(行号越小)分数越高
            color = ROW_COLORS[r % len(ROW_COLORS)]
            bricks.append({
                "rect": pg.Rect(x, y, bw, bh),
                "color": color,
                "row": r,
                "score": score_val,
            })

# === 粒子(破碎动画) ===
def spawn_particles(x, y, color, count=14):
    for _ in range(count):
        ang = random.uniform(0, 2 * math.pi)
        sp = random.uniform(1.5, 5)
        particles.append({
            "x": float(x), "y": float(y),
            "vx": math.cos(ang) * sp,
            "vy": math.sin(ang) * sp - 1.5,
            "color": color,
            "life": 0,
            "max_life": random.randint(20, 40),
            "size": random.uniform(2.5, 5.5),
        })

def update_particles():
    for p in particles:
        p["x"] += p["vx"]; p["y"] += p["vy"]
        p["vx"] *= 0.96; p["vy"] *= 0.96
        p["vy"] += 0.25; p["life"] += 1
    particles[:] = [p for p in particles if p["life"] < p["max_life"]]

def draw_particles(surf):
    for p in particles:
        t = p["life"] / p["max_life"]
        size = max(0.5, p["size"] * (1 - t))
        c = tuple(max(0, int(v * (1 - t * 0.6))) for v in p["color"])
        pg.draw.circle(surf, c, (int(p["x"]), int(p["y"])), max(1, int(size)))

# === 新游戏(消耗部分道具) ===
def new_game():
    global score, lives
    diff = DIFFICULTIES[save["difficulty"]]

    # 挡板
    pw = 110
    if save["props"]["wide_paddle"] > 0:
        save["props"]["wide_paddle"] -= 1
        pw = int(pw * 1.5)
    paddle.x = SCREEN_W // 2 - pw // 2
    paddle.y = 540
    paddle.w = pw
    paddle.h = 15

    # 球速
    speed = diff["ball_speed"]
    if save["props"]["slow_ball"] > 0:
        save["props"]["slow_ball"] -= 1
        speed *= 0.7

    balls.clear()
    if save["props"]["multi_ball"] > 0:
        save["props"]["multi_ball"] -= 1
        n = 3
    else:
        n = 1

    # 球停在挡板上
    spacing = min(28, max(20, paddle.w // max(1, n)))
    start_x = paddle.centerx - spacing * (n - 1) / 2
    for i in range(n):
        balls.append({
            "x": float(start_x + i * spacing),
            "y": float(paddle.top - 10),
            "vx": 0.0, "vy": 0.0,
        })

    build_bricks()
    particles.clear()
    score = 0
    lives = 1 + save["props"]["extra_life"]
    if save["props"]["extra_life"] > 0:
        save["props"]["extra_life"] = 0
    play_sound("click")

# === 通用绘制 ===
def draw_text(text, fnt, color, x, y, center=True, surface=None):
    s = fnt.render(text, True, color)
    surf = surface if surface is not None else screen
    if center:
        surf.blit(s, (x - s.get_width() // 2, y - s.get_height() // 2))
    else:
        surf.blit(s, (x, y))
    return s

def draw_button(rect, text, hover=False, active=False, color=None, disabled=False, font=None, surface=None):
    surf = surface if surface is not None else screen
    if disabled:
        bg = (50, 50, 60)
    elif active:
        bg = color if color else PANEL_ACTIVE
    elif hover:
        bg = color if color else PANEL_HOVER
    else:
        bg = color if color else PANEL
    pg.draw.rect(surf, bg, rect, border_radius=10)
    bc = (150, 200, 255) if active else (WHITE if not disabled else (80, 80, 80))
    pg.draw.rect(surf, bc, rect, 2, border_radius=10)
    f = font if font else font_med
    tc = WHITE if not disabled else (130, 130, 130)
    t = f.render(text, True, tc)
    surf.blit(t, (rect.centerx - t.get_width() // 2, rect.centery - t.get_height() // 2))

def draw_panel(rect, color=(30, 40, 60), alpha=220):
    s = pg.Surface(rect.size, pg.SRCALPHA)
    s.fill(color + (alpha,))
    screen.blit(s, rect.topleft)
    pg.draw.rect(screen, (90, 110, 150), rect, 2, border_radius=12)

# === 主菜单 ===
def draw_menu(mp):
    # 渐变背景
    for y in range(SCREEN_H):
        t = y / SCREEN_H
        c = (int(15 + 25 * t), int(20 + 30 * t), int(40 + 50 * t))
        pg.draw.line(screen, c, (0, y), (SCREEN_W, y))

    # 飘动装饰球
    ts = pg.time.get_ticks() / 1000
    for i in range(18):
        x = (i * 67 + ts * 30 + math.sin(ts + i) * 20) % SCREEN_W
        y = (i * 43 + math.sin(ts * 0.7 + i * 1.3) * 80 + SCREEN_H * 0.5) % SCREEN_H
        c = ROW_COLORS[i % len(ROW_COLORS)]
        pg.draw.circle(screen, c, (int(x), int(y)), 4)

    draw_text("打 砖 块", font_huge, WHITE, SCREEN_W // 2, 90)
    draw_text("BREAKOUT", font_med, CYAN, SCREEN_W // 2, 160)

    bw, bh = 260, 58
    cx = SCREEN_W // 2
    btn_data = [
        ("开始游戏", 240, "start"),
        ("设  置",  315, "settings"),
        ("商  店",  390, "shop"),
        ("退出游戏", 465, "quit"),
    ]
    rects = {}
    for text, y, key in btn_data:
        r = pg.Rect(cx - bw // 2, y, bw, bh)
        hov = r.collidepoint(mp)
        draw_button(r, text, hover=hov)
        rects[key] = r

    # 货币 & 最高分
    c_txt = font_med.render(f"💰 {save['coins']}", True, YELLOW)
    screen.blit(c_txt, (SCREEN_W - c_txt.get_width() - 20, 20))
    if save["high_score"] > 0:
        h_txt = font_small.render(f"最高分: {save['high_score']}", True, WHITE)
        screen.blit(h_txt, (20, 20))
    # 底部快捷键提示
    tip = font_tiny.render("提示: 游戏中按 R 重玩 · ESC 暂停/回菜单", True, GRAY)
    screen.blit(tip, (SCREEN_W // 2 - tip.get_width() // 2, SCREEN_H - 30))
    return rects

# === 设置 ===
def draw_settings(mp):
    screen.fill(DARK)
    draw_text("设置", font_big, WHITE, SCREEN_W // 2, 50)

    back = pg.Rect(30, 30, 80, 40)
    draw_button(back, "返回", hover=back.collidepoint(mp))

    panel = pg.Rect(80, 100, SCREEN_W - 160, SCREEN_H - 180)
    draw_panel(panel)

    elems = {"back": back, "slider": None, "test_btn": None, "vib": None,
             "diff": {}, "reset": None}

    y = 140
    # 难度
    draw_text("难度", font_med, WHITE, 110, y)
    for k in [1, 2, 3]:
        rect = pg.Rect(180 + (k - 1) * 100, y - 18, 90, 36)
        active = save["difficulty"] == k
        hov = rect.collidepoint(mp)
        draw_button(rect, DIFFICULTIES[k]["name"], hover=hov, active=active,
                    color=DIFFICULTIES[k]["color"])
        elems["diff"][k] = rect
    d = DIFFICULTIES[save["difficulty"]]
    desc = font_small.render(f"{d['rows']}行 x {d['cols']}列, 球速 {d['ball_speed']}", True, GRAY)
    screen.blit(desc, (180, y + 30))

    y += 95
    # 音量
    draw_text("音量", font_med, WHITE, 110, y)
    slider = pg.Rect(180, y - 10, 350, 20)
    elems["slider"] = slider
    pg.draw.rect(screen, PANEL, slider, border_radius=10)
    ratio = save["volume"] / 100
    fill = pg.Rect(180, y - 10, int(350 * ratio), 20)
    pg.draw.rect(screen, CYAN, fill, border_radius=10)
    knob_x = int(180 + 350 * ratio)
    pg.draw.circle(screen, WHITE, (knob_x, y), 10)
    pg.draw.circle(screen, DARK, (knob_x, y), 5)
    val_txt = font_small.render(f"{save['volume']}%", True, WHITE)
    screen.blit(val_txt, (550, y - 12))
    test_btn = pg.Rect(640, y - 18, 80, 36)
    elems["test_btn"] = test_btn
    draw_button(test_btn, "测试", hover=test_btn.collidepoint(mp))

    y += 85
    # 震动
    draw_text("震动", font_med, WHITE, 110, y)
    vib = pg.Rect(180, y - 20, 100, 40)
    elems["vib"] = vib
    on = save["vibration"]
    draw_button(vib, "开启" if on else "关闭", active=on, color=GREEN if on else PANEL)

    y += 85
    # 重置
    reset = pg.Rect(SCREEN_W // 2 - 80, y, 160, 40)
    elems["reset"] = reset
    draw_button(reset, "重置存档", hover=reset.collidepoint(mp), color=(180, 80, 80))

    return elems

# === 商店 ===
def draw_shop(mp):
    screen.fill(DARK)
    draw_text("商店", font_big, WHITE, SCREEN_W // 2, 50)

    back = pg.Rect(30, 30, 80, 40)
    draw_button(back, "返回", hover=back.collidepoint(mp))

    c_txt = font_med.render(f"💰 {save['coins']}", True, YELLOW)
    screen.blit(c_txt, (SCREEN_W - c_txt.get_width() - 20, 30))

    tabs = ["球皮肤", "挡板皮肤", "道具"]
    tab_rects = []
    for i, t in enumerate(tabs):
        rect = pg.Rect(150 + i * 170, 90, 160, 40)
        active = shop_tab == i
        hov = rect.collidepoint(mp)
        draw_button(rect, t, hover=hov, active=active)
        tab_rects.append(rect)

    if shop_tab == 0:
        items, kind = BALL_SKINS, "ball"
    elif shop_tab == 1:
        items, kind = PADDLE_SKINS, "paddle"
    else:
        items, kind = PROPS_LIST, "prop"

    cards = []
    cols = 4
    card_w, card_h = 160, 200
    gap_x, gap_y = 20, 20
    total_w = cols * card_w + (cols - 1) * gap_x
    start_x = (SCREEN_W - total_w) // 2
    start_y = 160

    for i, item in enumerate(items[:8]):
        r0 = i // cols
        c0 = i % cols
        x = start_x + c0 * (card_w + gap_x)
        y = start_y + r0 * (card_h + gap_y)
        rect = pg.Rect(x, y, card_w, card_h)

        # 卡片背景
        s = pg.Surface(rect.size, pg.SRCALPHA)
        s.fill((40, 50, 75, 220))
        screen.blit(s, rect.topleft)
        pg.draw.rect(screen, (100, 120, 160), rect, 2, border_radius=10)

        cx, cy = rect.centerx, y + 55
        if kind == "ball":
            if item.get("rainbow"):
                t = pg.time.get_ticks() / 200
                col = (int(128 + 127 * math.sin(t)),
                       int(128 + 127 * math.sin(t + 2)),
                       int(128 + 127 * math.sin(t + 4)))
            else:
                col = item["color"]
            pg.draw.circle(screen, col, (cx, cy), 22)
            pg.draw.circle(screen, (255, 255, 255), (cx - 6, cy - 6), 6)
        elif kind == "paddle":
            pg.draw.rect(screen, item["color"], (cx - 55, cy - 10, 110, 20), border_radius=6)
            pg.draw.rect(screen, WHITE, (cx - 55, cy - 10, 110, 20), 2, border_radius=6)
        else:
            # 道具图标: 直接绘制形状,避免字体不支持 Unicode 符号
            ic_cx, ic_cy = cx, cy - 5
            if item["id"] == "extra_life":
                # 红心
                pg.draw.circle(screen, RED, (ic_cx - 8, ic_cy - 2), 10)
                pg.draw.circle(screen, RED, (ic_cx + 8, ic_cy - 2), 10)
                pts = [(ic_cx - 16, ic_cy + 2), (ic_cx + 16, ic_cy + 2), (ic_cx, ic_cy + 18)]
                pg.draw.polygon(screen, RED, pts)
            elif item["id"] == "wide_paddle":
                # 长方形
                pg.draw.rect(screen, CYAN, (ic_cx - 30, ic_cy - 5, 60, 14), border_radius=4)
                pg.draw.rect(screen, WHITE, (ic_cx - 30, ic_cy - 5, 60, 14), 2, border_radius=4)
            elif item["id"] == "slow_ball":
                # 半圆 + 圆
                pg.draw.circle(screen, BLUE, (ic_cx, ic_cy), 16)
                pg.draw.circle(screen, DARK, (ic_cx + 4, ic_cy - 2), 14)
            elif item["id"] == "multi_ball":
                # 3 个球
                pg.draw.circle(screen, YELLOW, (ic_cx - 14, ic_cy), 9)
                pg.draw.circle(screen, ORANGE, (ic_cx, ic_cy - 6), 9)
                pg.draw.circle(screen, GREEN, (ic_cx + 14, ic_cy), 9)

        # 名称
        n_txt = font_med.render(item["name"], True, WHITE)
        screen.blit(n_txt, (cx - n_txt.get_width() // 2, y + 100))

        # 道具描述
        if kind == "prop":
            d_txt = font_tiny.render(item["desc"], True, GRAY)
            screen.blit(d_txt, (cx - d_txt.get_width() // 2, y + 125))
            count = save["props"].get(item["id"], 0)
            owned_txt = font_small.render(f"已拥有: {count}", True, YELLOW)
            screen.blit(owned_txt, (cx - owned_txt.get_width() // 2, y + 145))

        # 按钮
        btn_rect = pg.Rect(rect.x + 10, rect.bottom - 38, rect.w - 20, 32)
        hov = btn_rect.collidepoint(mp)

        if kind in ("ball", "paddle"):
            owned_key = "owned_balls" if kind == "ball" else "owned_paddles"
            if item["id"] in save[owned_key]:
                if save["selected_" + kind] == item["id"]:
                    txt, col = "使用中", GREEN
                else:
                    txt, col = "装备", BLUE
            else:
                if save["coins"] >= item["price"]:
                    txt, col = f"购买 {item['price']}", PANEL_HOVER
                else:
                    txt, col = f"{item['price']} 金币", (60, 40, 40)
        else:
            count = save["props"].get(item["id"], 0)
            if save["coins"] >= item["price"]:
                txt, col = f"购买 {item['price']}", PANEL_HOVER
            else:
                txt, col = f"{item['price']} 金币", (60, 40, 40)

        draw_button(btn_rect, txt, hover=hov, color=col)
        cards.append((rect, item, btn_rect))

    return back, tab_rects, cards

# === 游戏 ===
def draw_game(mp):
    global shake_amount
    gs = pg.Surface((SCREEN_W, SCREEN_H))
    gs.fill(DARK)

    # 顶栏
    pg.draw.rect(gs, (25, 30, 45), (0, 0, SCREEN_W, 40))
    s_txt = font_med.render(f"分数: {score}", True, WHITE)
    gs.blit(s_txt, (15, 7))
    c_txt = font_med.render(f"💰 {save['coins']}", True, YELLOW)
    gs.blit(c_txt, (170, 7))
    l_txt = font_med.render(f"生命: {'❤' * lives}", True, RED)
    gs.blit(l_txt, (330, 7))
    d_txt = font_small.render(
        f"难度: {DIFFICULTIES[save['difficulty']]['name']}", True, GRAY)
    gs.blit(d_txt, (460, 11))

    # 顶部菜单按钮
    menu_btn = pg.Rect(SCREEN_W - 80, 5, 70, 30)
    draw_button(menu_btn, "菜单", hover=menu_btn.collidepoint(mp))

    # 砖块
    for b in bricks:
        pg.draw.rect(gs, b["color"], b["rect"])
        pg.draw.rect(gs, (0, 0, 0), b["rect"], 1)
        hl = pg.Rect(b["rect"].x + 2, b["rect"].y + 2, b["rect"].w - 4, 3)
        hl_col = tuple(min(255, c + 50) for c in b["color"])
        pg.draw.rect(gs, hl_col, hl)

    draw_particles(gs)

    # 挡板
    ps = get_paddle_skin()
    pg.draw.rect(gs, ps["color"], paddle, border_radius=6)
    pg.draw.rect(gs, WHITE, paddle, 2, border_radius=6)

    # 球
    bs = get_ball_skin()
    for ball in balls:
        if bs.get("rainbow"):
            t = pg.time.get_ticks() / 200
            col = (int(128 + 127 * math.sin(t)),
                   int(128 + 127 * math.sin(t + 2)),
                   int(128 + 127 * math.sin(t + 4)))
        else:
            col = bs["color"]
        pg.draw.circle(gs, col, (int(ball["x"]), int(ball["y"])), 10)
        pg.draw.circle(gs, (255, 255, 255), (int(ball["x"]) - 3, int(ball["y"]) - 3), 3)

    if state == "serving":
        tip = font_small.render("点击鼠标 / 空格 发射 · ESC 暂停 · 移动鼠标控制挡板", True, WHITE)
        gs.blit(tip, (SCREEN_W // 2 - tip.get_width() // 2, 50))

    rects = {"menu_btn": menu_btn}

    if state == "paused":
        ov = pg.Surface((SCREEN_W, SCREEN_H), pg.SRCALPHA)
        ov.fill((0, 0, 0, 180))
        gs.blit(ov, (0, 0))
        draw_text("已暂停", font_huge, WHITE, SCREEN_W // 2, SCREEN_H // 2 - 80, surface=gs)
        cont = pg.Rect(SCREEN_W // 2 - 100, SCREEN_H // 2 - 20, 200, 50)
        draw_button(cont, "继续", hover=cont.collidepoint(mp), surface=gs)
        menu = pg.Rect(SCREEN_W // 2 - 100, SCREEN_H // 2 + 50, 200, 50)
        draw_button(menu, "返回菜单", hover=menu.collidepoint(mp), surface=gs)
        rects["cont"] = cont
        rects["menu"] = menu
    elif state in ("win", "lose"):
        ov = pg.Surface((SCREEN_W, SCREEN_H), pg.SRCALPHA)
        ov.fill((0, 0, 0, 180))
        gs.blit(ov, (0, 0))
        if state == "win":
            reward = max(10, score // 5)
            draw_text(f"胜利! +{score} 分", font_big, GREEN, SCREEN_W // 2, SCREEN_H // 2 - 110, surface=gs)
            draw_text(f"奖励 +{reward} 金币", font_med, YELLOW, SCREEN_W // 2, SCREEN_H // 2 - 70, surface=gs)
        else:
            reward = max(5, score // 10)
            draw_text(f"失败! 得分: {score}", font_big, RED, SCREEN_W // 2, SCREEN_H // 2 - 110, surface=gs)
            draw_text(f"安慰奖 +{reward} 金币", font_med, YELLOW, SCREEN_W // 2, SCREEN_H // 2 - 70, surface=gs)
        # 操作提示
        hint_txt = font_small.render("按 [R] 重玩 · 按 [ESC] 回菜单 · 点击屏幕重玩", True, WHITE)
        gs.blit(hint_txt, (SCREEN_W // 2 - hint_txt.get_width() // 2, SCREEN_H // 2 - 35))
        retry = pg.Rect(SCREEN_W // 2 - 100, SCREEN_H // 2 + 5, 200, 50)
        draw_button(retry, "再玩一次", hover=retry.collidepoint(mp), surface=gs)
        menu = pg.Rect(SCREEN_W // 2 - 100, SCREEN_H // 2 + 70, 200, 50)
        draw_button(menu, "返回菜单", hover=menu.collidepoint(mp), surface=gs)
        rects["retry"] = retry
        rects["menu"] = menu
        rects["full_retry"] = pg.Rect(0, 0, SCREEN_W, SCREEN_H)  # 任意位置点击=重玩

    # 屏幕震动
    sx, sy = 0, 0
    if shake_amount > 0.5:
        sx = random.randint(-int(shake_amount), int(shake_amount))
        sy = random.randint(-int(shake_amount), int(shake_amount))
        shake_amount *= 0.85
    else:
        shake_amount = 0
    screen.blit(gs, (sx, sy))
    return rects

# === 游戏逻辑更新 ===
def update_game(mp):
    global score, lives, state
    if state == "playing":
        mx, _ = mp
        paddle.centerx = max(paddle.w // 2, min(SCREEN_W - paddle.w // 2, mx))

        for ball in balls[:]:
            ball["x"] += ball["vx"]
            ball["y"] += ball["vy"]

            # 墙
            if ball["x"] - 10 < 0:
                ball["x"] = 10
                ball["vx"] = abs(ball["vx"])
                play_sound("hit"); add_shake(3)
            elif ball["x"] + 10 > SCREEN_W:
                ball["x"] = SCREEN_W - 10
                ball["vx"] = -abs(ball["vx"])
                play_sound("hit"); add_shake(3)
            if ball["y"] - 10 < 40:
                ball["y"] = 50
                ball["vy"] = abs(ball["vy"])
                play_sound("hit"); add_shake(3)

            ball_rect = pg.Rect(int(ball["x"]) - 10, int(ball["y"]) - 10, 20, 20)

            # 挡板
            if ball_rect.colliderect(paddle) and ball["vy"] > 0:
                ball["y"] = paddle.top - 10
                offset = (ball["x"] - paddle.centerx) / (paddle.w / 2)
                offset = max(-1, min(1, offset))
                sp = math.hypot(ball["vx"], ball["vy"])
                ball["vx"] = offset * sp
                ball["vy"] = -abs(sp)
                if abs(ball["vx"]) < 0.5:
                    ball["vx"] = 0.5 if ball["vx"] >= 0 else -0.5
                play_sound("hit"); add_shake(4)

            # 砖块
            for brick in bricks[:]:
                if ball_rect.colliderect(brick["rect"]):
                    dx = ball["x"] - brick["rect"].centerx
                    dy = ball["y"] - brick["rect"].centery
                    if abs(dx) / (brick["rect"].w / 2) > abs(dy) / (brick["rect"].h / 2):
                        ball["vx"] = -ball["vx"]
                    else:
                        ball["vy"] = -ball["vy"]
                    spawn_particles(brick["rect"].centerx, brick["rect"].centery,
                                    brick["color"], 14)
                    score += brick["score"]
                    save["coins"] += max(1, brick["score"] // 20)
                    bricks.remove(brick)
                    play_sound("brick"); add_shake(5)
                    break

            if ball["y"] - 10 > SCREEN_H:
                balls.remove(ball)

        if not balls:
            lives -= 1
            if lives > 0:
                sp = DIFFICULTIES[save["difficulty"]]["ball_speed"]
                ang = -math.pi / 2
                balls.append({
                    "x": float(paddle.centerx),
                    "y": float(paddle.top - 10),
                    "vx": math.cos(ang) * sp,
                    "vy": math.sin(ang) * sp,
                })
                play_sound("click")
            else:
                state = "lose"
                play_sound("lose"); add_shake(15)
                save["coins"] += max(5, score // 10)
                if score > save["high_score"]:
                    save["high_score"] = score

        if not bricks:
            state = "win"
            play_sound("win")
            save["coins"] += max(10, score // 5)
            if score > save["high_score"]:
                save["high_score"] = score

        update_particles()

    elif state == "serving":
        # 球跟随挡板
        if balls:
            n = len(balls)
            spacing = min(28, max(20, paddle.w // max(1, n)))
            start_x = paddle.centerx - spacing * (n - 1) / 2
            for i, b in enumerate(balls):
                b["x"] = start_x + i * spacing
                b["y"] = paddle.top - 10

# === 点击处理 ===
def handle_click(pos):
    global state, shop_tab, volume_dragging

    if state == "menu":
        btns = ui.get("menu", {})
        if btns.get("start") and btns["start"].collidepoint(pos):
            new_game(); state = "serving"; play_sound("click")
        elif btns.get("settings") and btns["settings"].collidepoint(pos):
            state = "settings"; play_sound("click")
        elif btns.get("shop") and btns["shop"].collidepoint(pos):
            state = "shop"; play_sound("click")
        elif btns.get("quit") and btns["quit"].collidepoint(pos):
            play_sound("click"); pg.time.wait(120)
            global running; running = False

    elif state == "serving":
        # 发射球
        sp = DIFFICULTIES[save["difficulty"]]["ball_speed"]
        for b in balls:
            ang = -math.pi / 2 + random.uniform(-0.3, 0.3)
            b["vx"] = math.cos(ang) * sp
            b["vy"] = math.sin(ang) * sp
        state = "playing"; play_sound("click")

    elif state == "settings":
        el = ui.get("settings", {})
        if el.get("back") and el["back"].collidepoint(pos):
            state = "menu"; play_sound("click")
        elif el.get("slider") and el["slider"].collidepoint(pos):
            volume_dragging = True
            mx = pos[0]
            ratio = max(0, min(1, (mx - 180) / 350))
            save["volume"] = int(ratio * 100)
            apply_volume()
        elif el.get("test_btn") and el["test_btn"].collidepoint(pos):
            play_sound("brick")
        elif el.get("vib") and el["vib"].collidepoint(pos):
            save["vibration"] = not save["vibration"]; play_sound("click")
        elif el.get("reset") and el["reset"].collidepoint(pos):
            reset_save(); play_sound("click")
        else:
            for k, rect in el.get("diff", {}).items():
                if rect.collidepoint(pos):
                    save["difficulty"] = k; play_sound("click")
                    break

    elif state == "shop":
        sh = ui.get("shop", {})
        if sh.get("back") and sh["back"].collidepoint(pos):
            state = "menu"; play_sound("click")
        else:
            for i, rect in enumerate(sh.get("tabs", [])):
                if rect.collidepoint(pos):
                    shop_tab = i; play_sound("click")
                    return
            for card_rect, item, btn_rect in sh.get("cards", []):
                if btn_rect.collidepoint(pos):
                    if shop_tab == 0:
                        if item["id"] in save["owned_balls"]:
                            save["selected_ball"] = item["id"]; play_sound("buy")
                        elif save["coins"] >= item["price"]:
                            save["coins"] -= item["price"]
                            save["owned_balls"].append(item["id"])
                            save["selected_ball"] = item["id"]
                            play_sound("buy")
                    elif shop_tab == 1:
                        if item["id"] in save["owned_paddles"]:
                            save["selected_paddle"] = item["id"]; play_sound("buy")
                        elif save["coins"] >= item["price"]:
                            save["coins"] -= item["price"]
                            save["owned_paddles"].append(item["id"])
                            save["selected_paddle"] = item["id"]
                            play_sound("buy")
                    else:
                        if save["coins"] >= item["price"]:
                            save["coins"] -= item["price"]
                            save["props"][item["id"]] = save["props"].get(item["id"], 0) + 1
                            play_sound("buy")
                    break

    elif state == "paused":
        g = ui.get("game", {})
        if g.get("cont") and g["cont"].collidepoint(pos):
            state = "playing"; play_sound("click")
        elif g.get("menu") and g["menu"].collidepoint(pos):
            state = "menu"; play_sound("click")
        elif g.get("menu_btn") and g["menu_btn"].collidepoint(pos):
            state = "menu"; play_sound("click")

    elif state in ("win", "lose"):
        g = ui.get("game", {})
        if g.get("menu") and g["menu"].collidepoint(pos):
            state = "menu"; play_sound("click")
        elif g.get("retry") and g["retry"].collidepoint(pos):
            new_game(); state = "serving"; play_sound("click")
        elif g.get("full_retry"):
            # 任意位置点击 = 重玩(更宽容)
            new_game(); state = "serving"; play_sound("click")
        elif g.get("menu_btn") and g["menu_btn"].collidepoint(pos):
            state = "menu"; play_sound("click")

    elif state in ("serving", "playing"):
        g = ui.get("game", {})
        if g.get("menu_btn") and g["menu_btn"].collidepoint(pos):
            state = "menu"; play_sound("click")

# === 主循环 ===
if __name__ == "__main__":
    running = True
    while running:
        mp = pg.mouse.get_pos()

        for event in pg.event.get():
            if event.type == pg.QUIT:
                running = False
            elif event.type == pg.KEYDOWN:
                if event.key == pg.K_ESCAPE:
                    if state == "playing":
                        state = "paused"
                    elif state == "paused":
                        state = "playing"
                    elif state in ("win", "lose", "serving"):
                        state = "menu"
                elif event.key == pg.K_r:
                    if state in ("menu", "win", "lose"):
                        new_game(); state = "serving"; play_sound("click")
                    elif state == "serving":
                        sp = DIFFICULTIES[save["difficulty"]]["ball_speed"]
                        for b in balls:
                            ang = -math.pi / 2 + random.uniform(-0.3, 0.3)
                            b["vx"] = math.cos(ang) * sp
                            b["vy"] = math.sin(ang) * sp
                        state = "playing"; play_sound("click")
                elif event.key in (pg.K_SPACE, pg.K_RETURN):
                    if state == "serving":
                        sp = DIFFICULTIES[save["difficulty"]]["ball_speed"]
                        for b in balls:
                            ang = -math.pi / 2 + random.uniform(-0.3, 0.3)
                            b["vx"] = math.cos(ang) * sp
                            b["vy"] = math.sin(ang) * sp
                        state = "playing"; play_sound("click")
                    elif state in ("win", "lose"):
                        new_game(); state = "serving"; play_sound("click")
            elif event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
                handle_click(event.pos)
            elif event.type == pg.MOUSEBUTTONUP:
                volume_dragging = False

        # 拖动音量滑块
        if state == "settings" and volume_dragging and pg.mouse.get_pressed()[0]:
            mx = mp[0]
            ratio = max(0, min(1, (mx - 180) / 350))
            new_vol = int(ratio * 100)
            if new_vol != save["volume"]:
                save["volume"] = new_vol
                apply_volume()

        # 绘制
        if state == "menu":
            ui["menu"] = draw_menu(mp)
        elif state == "settings":
            ui["settings"] = draw_settings(mp)
        elif state == "shop":
            _back, _tabs, _cards = draw_shop(mp)
            ui["shop"] = {"back": _back, "tabs": _tabs, "cards": _cards}
        elif state in ("serving", "playing", "paused", "win", "lose"):
            ui["game"] = draw_game(mp)
            update_game(mp)

        pg.display.flip()
        clock.tick(60)

    pg.quit()
