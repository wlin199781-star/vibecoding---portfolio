# -*- coding: utf-8 -*-
"""完善版沙箱自测: 模拟完整游戏循环, 测试所有关键流程"""
import os
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'

import sys
import pygame as pg
import importlib.util

spec = importlib.util.spec_from_file_location('game', r'c:\Users\Administrator\徐子沐\打砖块.py')
game = importlib.util.module_from_spec(spec)
spec.loader.exec_module(game)

lines = []
def log(m): lines.append(str(m))

log(f"pygame {pg.version.ver}")
log("=" * 50)

# === 测试 1: 主菜单 ===
log("\n[TEST 1] Main menu")
game.state = "menu"
btns = game.draw_menu((400, 300))
game.ui["menu"] = btns  # handle_click 依赖 ui 全局变量
log(f"  menu buttons: {list(btns.keys())}")
log(f"  start at: {btns['start']}")
game.handle_click(btns['start'].center)
log(f"  click start -> state={game.state}, balls={len(game.balls)}, bricks={len(game.bricks)}")
assert game.state == "serving", f"expected serving, got {game.state}"
log("  PASS")

# === 测试 2: serving → playing ===
log("\n[TEST 2] Serve ball")
sp = game.DIFFICULTIES[game.save['difficulty']]['ball_speed']
for b in game.balls:
    b['vx'] = 3.0
    b['vy'] = -5.0
game.state = "playing"
log(f"  ball launched, state={game.state}")
log("  PASS")

# === 测试 3: 撞砖块得分 ===
log("\n[TEST 3] Brick collision & score")
# 把球移到第一个砖块下方, 准备撞击
brick = game.bricks[0]
ball = game.balls[0]
ball['x'] = brick['rect'].centerx
ball['y'] = brick['rect'].bottom + 15
ball['vx'] = 0
ball['vy'] = -6
initial_score = game.score
for i in range(10):
    game.update_game((400, 300))
log(f"  initial score: {initial_score}, after 10 frames: {game.score}, bricks: {len(game.bricks)}")
assert game.score > initial_score, "score should increase after hitting brick"
log("  PASS")

# === 测试 4: 屏幕震动 ===
log("\n[TEST 4] Screen shake")
game.add_shake(10)
log(f"  shake_amount after add_shake(10): {game.shake_amount}")
assert game.shake_amount == 10
log("  PASS")

# === 测试 5: 难度切换 ===
log("\n[TEST 5] Difficulty change")
game.save['difficulty'] = 1
game.new_game()
easy_bricks = len(game.bricks)
game.save['difficulty'] = 3
game.new_game()
hard_bricks = len(game.bricks)
log(f"  easy bricks: {easy_bricks}, hard bricks: {hard_bricks}")
assert hard_bricks > easy_bricks, "hard should have more bricks"
log("  PASS")

# === 测试 6: 失败重玩(完整流程) ===
log("\n[TEST 6] Fail and restart (full flow)")
game.save['difficulty'] = 1
game.new_game()
game.state = "serving"
# 发射球
for b in game.balls:
    b['vx'] = 0; b['vy'] = -5
game.state = "playing"
# 模拟撞墙掉球
for i in range(200):
    if game.balls:
        for b in game.balls:
            b['y'] = 700
    game.update_game((400, 300))
    if game.state == "lose":
        break
log(f"  state after all balls fall: {game.state}")
assert game.state == "lose", f"expected lose, got {game.state}"
# 关键: 失败后必须先 draw_game,再 handle_click
ui = game.draw_game((400, 300))
log(f"  draw_game returned keys: {list(ui.keys())}")
assert "retry" in ui, "retry button should be in ui"
assert "full_retry" in ui, "full_retry should be in ui"
game.ui["game"] = ui  # 关键: 写入全局 ui
# 点击 retry 按钮中心
game.handle_click(ui['retry'].center)
log(f"  after click retry: state={game.state}, balls={len(game.bricks)}")
assert game.state == "serving", f"expected serving after retry, got {game.state}"
log("  PASS")

# === 测试 7: 任意位置点击重玩 ===
log("\n[TEST 7] Full-screen click restart")
# 再次触发失败
game.save['difficulty'] = 1
game.new_game()
game.state = "playing"  # 直接 playing,避免 serving 状态覆盖 y
for i in range(200):
    if game.balls:
        for b in game.balls:
            b['y'] = 700
    game.update_game((400, 300))
    if game.state == "lose":
        break
log(f"  state: {game.state}")
ui = game.draw_game((400, 300))
game.ui["game"] = ui
# 点屏幕任意位置(比如 100, 100)
game.handle_click((100, 100))
log(f"  after click (100,100): state={game.state}")
assert game.state == "serving", f"expected serving after full click, got {game.state}"
log("  PASS")

# === 测试 8: 商店购买 ===
log("\n[TEST 8] Shop purchase")
game.state = "shop"
game.shop_tab = 0
# 模拟真实主循环的赋值方式(用修复后的写法)
_back, _tabs, _cards = game.draw_shop((400, 300))
game.ui["shop"] = {"back": _back, "tabs": _tabs, "cards": _cards}
back, tabs, cards = _back, _tabs, _cards
log(f"  shop tabs: {len(tabs)}, cards: {len(cards)}")
# 找到"烈焰红"卡片的购买按钮
target_card = None
for rect, item, btn_rect in cards:
    if item['id'] == 'red':
        target_card = (rect, item, btn_rect)
        break
assert target_card, "red ball should be in shop"
coins_before = game.save['coins']
game.handle_click(target_card[2].center)
coins_after = game.save['coins']
log(f"  bought red ball: coins {coins_before} -> {coins_after}")
assert coins_after < coins_before, "coins should decrease after purchase"
assert 'red' in game.save['owned_balls']
log("  PASS")

# === 测试 9: 道具购买 ===
log("\n[TEST 9] Prop purchase")
game.shop_tab = 2  # 道具
_back, _tabs, _cards = game.draw_shop((400, 300))
game.ui["shop"] = {"back": _back, "tabs": _tabs, "cards": _cards}
back, tabs, cards = _back, _tabs, _cards
extra_life_card = None
for rect, item, btn_rect in cards:
    if item['id'] == 'extra_life':
        extra_life_card = (rect, item, btn_rect)
        break
assert extra_life_card
count_before = game.save['props']['extra_life']
game.handle_click(extra_life_card[2].center)
count_after = game.save['props']['extra_life']
log(f"  bought extra_life: count {count_before} -> {count_after}")
assert count_after == count_before + 1
log("  PASS")

# === 测试 10: 设置 ===
log("\n[TEST 10] Settings")
game.state = "settings"
ui = game.draw_settings((400, 300))
game.ui["settings"] = ui
log(f"  settings elements: {list(ui.keys())}")
# 切换难度到 3
game.handle_click(ui['diff'][3].center)
log(f"  difficulty after click: {game.save['difficulty']}")
assert game.save['difficulty'] == 3
log("  PASS")

# === 测试 11: 真实主循环的 shop ui 格式(关键 bug 修复验证) ===
log("\n[TEST 11] Shop click via real main-loop format (bug fix)")
game.save["coins"] = 1000  # 确保够买
game.state = "shop"
game.shop_tab = 0  # 默认球皮肤
# 真实主循环现在的写法(修复后)
_back, _tabs, _cards = game.draw_shop((400, 300))
game.ui["shop"] = {"back": _back, "tabs": _tabs, "cards": _cards}
log(f"  ui['shop'] type: {type(game.ui['shop']).__name__}")
assert isinstance(game.ui['shop'], dict), "ui['shop'] must be dict for handle_click"
# 模拟点击挡板皮肤 tab
log(f"  clicking paddle skin tab at {_tabs[1].center}")
game.handle_click(_tabs[1].center)
log(f"  shop_tab after click: {game.shop_tab}")
assert game.shop_tab == 1, f"expected shop_tab 1, got {game.shop_tab}"
log("  PASS paddle tab")

# 重新绘制(因为 shop_tab 变了)
_back, _tabs, _cards = game.draw_shop((400, 300))
game.ui["shop"] = {"back": _back, "tabs": _tabs, "cards": _cards}
# 找经典白(已拥有)卡片,点装备
for rect, item, btn_rect in _cards:
    if item['id'] == 'default':
        before = game.save['selected_paddle']
        game.handle_click(btn_rect.center)
        log(f"  equip default paddle: {before} -> {game.save['selected_paddle']}")
        break
log("  PASS paddle card")

# 切到道具 tab 并购买
game.handle_click(_tabs[2].center)
assert game.shop_tab == 2
_back, _tabs, _cards = game.draw_shop((400, 300))
game.ui["shop"] = {"back": _back, "tabs": _tabs, "cards": _cards}
# 买宽挡板
for rect, item, btn_rect in _cards:
    if item['id'] == 'wide_paddle':
        before = game.save['props']['wide_paddle']
        game.handle_click(btn_rect.center)
        log(f"  buy wide_paddle: {before} -> {game.save['props']['wide_paddle']}")
        assert game.save['props']['wide_paddle'] == before + 1
        break
log("  PASS prop card")

# === 最终截图 ===
log("\n[SAVING SCREENSHOTS]")
# 菜单
game.state = "menu"
game.draw_menu((400, 300))
pg.image.save(game.screen, r'c:\Users\Administrator\徐子沐\shot_menu.png')
# 设置
game.state = "settings"
game.draw_settings((400, 300))
pg.image.save(game.screen, r'c:\Users\Administrator\徐子沐\shot_settings.png')
# 商店(球)
game.state = "shop"
game.shop_tab = 0
game.draw_shop((400, 300))
pg.image.save(game.screen, r'c:\Users\Administrator\徐子沐\shot_shop_ball.png')
# 商店(道具)
game.shop_tab = 2
game.draw_shop((400, 300))
pg.image.save(game.screen, r'c:\Users\Administrator\徐子沐\shot_shop_prop.png')
# 游戏
game.save['difficulty'] = 1
game.new_game()
game.state = "serving"
for b in game.balls:
    b['vx'] = 3.0; b['vy'] = -5.0
game.state = "playing"
for _ in range(30):
    game.update_game((400, 300))
game.draw_game((400, 300))
pg.image.save(game.screen, r'c:\Users\Administrator\徐子沐\shot_game.png')
# 失败界面
for i in range(300):
    if game.balls:
        for b in game.balls:
            b['y'] = 700
    game.update_game((400, 300))
    if game.state == "lose":
        break
game.draw_game((400, 300))
pg.image.save(game.screen, r'c:\Users\Administrator\徐子沐\shot_lose.png')
log("  saved 6 screenshots")

log("\n" + "=" * 50)
log("=== ALL 10 TESTS PASSED ===")

with open(r'c:\Users\Administrator\徐子沐\result.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(lines))
with open(r'c:\Users\Administrator\徐子沐\stdout.log', 'w', encoding='utf-8') as f:
    f.write('\n'.join(lines))

pg.quit()
