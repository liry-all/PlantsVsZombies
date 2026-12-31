from __future__ import annotations

import math
import random
from functools import lru_cache
from pathlib import Path

import pygame

from assets import AssetBank, blit_rooted
from constants import BG, CELL_H, CELL_W, COLS, DEFAULT_DECK, GRID_H, GRID_X, GRID_Y, GRID_W, HEIGHT, LEVELS, MAX_CARDS, PLANT_ORDER, PLANTS, ROWS, SUN_COLOR, TOP_H, WIDTH, ZOMBIES, ZOMBIE_ARM_THRESHOLD, ZOMBIE_HEAD_THRESHOLD
from constants import TOMBSTONE_HP
from models import CombatEffect, Explosion, FallingPart, Plant, Projectile, Sun, Zombie
from combat import update_plants, update_projectiles
from selection import SeedSelection
from enemies import spawn, update_enemies, closest_plant
from bestiary import Bestiary


def _font_candidates(bold: bool) -> tuple[Path, ...]:
    """Prefer actual CJK font files so Windows never silently falls back to Arial."""
    project_fonts = Path(__file__).resolve().parent / "assets" / "fonts"
    windows_fonts = Path(r"C:\Windows\Fonts")
    names = (
        ("msyhbd.ttc", "simhei.ttf", "Dengb.ttf", "NotoSansSC-VF.ttf")
        if bold
        else ("msyh.ttc", "simhei.ttf", "Deng.ttf", "NotoSansSC-VF.ttf")
    )
    return tuple(path for name in names for path in (project_fonts / name, windows_fonts / name) if path.exists())


@lru_cache(maxsize=64)
def font(size: int, bold: bool = False) -> pygame.font.Font:
    for path in _font_candidates(bold):
        try:
            return pygame.font.Font(str(path), size)
        except (pygame.error, OSError):
            continue
    # The explicit file lookup above handles normal Windows installations.
    # SysFont is retained for Linux/macOS where a CJK font may be registered by name.
    for name in ("microsoftyahei", "noto sans cjk sc", "simhei", "wenquanyi zen hei"):
        try:
            path = pygame.font.match_font(name, bold=bold)
            if path:
                return pygame.font.Font(path, size)
        except (pygame.error, OSError):
            continue
    return pygame.font.Font(None, size)


class Game:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("草坪守卫 · 横向塔防原型")
        self.window = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
        # 所有布局使用固定的逻辑分辨率，最后一步缩放到可调整大小的窗口。
        self.screen = pygame.Surface((WIDTH, HEIGHT))
        self.assets = AssetBank()
        self.clock = pygame.time.Clock()
        self.running = True
        self.state = "menu"
        self.level_index = 0
        self.muted = True
        self.deck = tuple(DEFAULT_DECK)
        self.seed_selection = SeedSelection(self.deck)
        self.bestiary = Bestiary()
        self.reset_level()
        self.toast_text = ""
        self.toast_timer = 0.0
        self.last_mouse = (0, 0)

    def reset_level(self) -> None:
        level = LEVELS[self.level_index]
        self.sun = level.starting_sun
        self.plants: dict[tuple[int, int], Plant] = {}
        self.zombies: list[Zombie] = []
        self.parrots = []
        self.tombstones = {}
        self.projectiles: list[Projectile] = []
        self.suns: list[Sun] = []
        self.explosions: list[Explosion] = []
        self.combat_effects: list[CombatEffect] = []
        self.falling_parts: list[FallingPart] = []
        self.cooldowns = {k: 0.0 for k in PLANT_ORDER}
        self.selected: str | None = None
        self.shovel = False
        self.paused = False
        self.result = ""
        self.time = 0.0
        self.next_spawn = 2.0
        self.spawned_in_wave = 0
        self.wave = 0
        self.wave_gap = 3.0
        self.next_sun = 2.5
        self.rng = random.Random(300 + self.level_index)

    def show_toast(self, text: str) -> None:
        self.toast_text, self.toast_timer = text, 2.0

    def set_level(self, index: int) -> None:
        self.level_index = max(0, min(len(LEVELS) - 1, index))
        self.reset_level()
        self.seed_selection = SeedSelection(self.deck)
        self.state = "seed_select"
        self.toast_timer = 0

    def start_battle(self) -> bool:
        selected = self.seed_selection.selected
        if not 1 <= len(selected) <= MAX_CARDS:
            self.show_toast("请选择 1～8 张植物卡牌")
            return False
        if len(set(selected)) != len(selected) or any(kind not in PLANTS for kind in selected):
            self.show_toast("阵容包含重复或无效卡牌，请重新选择")
            return False
        self.deck = tuple(selected)
        self.reset_level()
        self.state = "playing"
        self.toast_timer = 0
        return True

    def run(self) -> None:
        while self.running:
            dt = min(self.clock.tick(60) / 1000.0, 0.05)
            if self.state != "playing" or self.paused:
                self.toast_timer = max(0.0, self.toast_timer-dt)
            self.handle_events()
            if self.state == "playing" and not self.paused:
                self.update(dt)
            self.draw()
        pygame.quit()

    def handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                self.handle_key(event.key)
            elif event.type == pygame.MOUSEMOTION:
                self.last_mouse = self.logical_pos(event.pos)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                logical = self.logical_pos(event.pos)
                self.last_mouse = logical
                self.handle_click(logical)

    def logical_pos(self, pos: tuple[int, int]) -> tuple[int, int]:
        """把可缩放窗口中的鼠标坐标换算回 1280×720 逻辑画布。"""
        ww, wh = self.window.get_size()
        if ww <= 0 or wh <= 0:
            return pos
        return (int(pos[0] * WIDTH / ww), int(pos[1] * HEIGHT / wh))

    def handle_key(self, key: int) -> None:
        if key == pygame.K_ESCAPE:
            self.state = "menu"
            self.paused = False
        elif self.state == "seed_select" and key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.start_battle()
        elif self.state == "playing":
            if key == pygame.K_p:
                self.paused = not self.paused
            elif key == pygame.K_r:
                self.reset_level()
            elif self.paused:
                return
            elif key == pygame.K_s:
                self.selected, self.shovel = None, True
            elif pygame.K_1 <= key <= pygame.K_8:
                idx = key - pygame.K_1
                if idx < len(self.deck):
                    self.select_card(self.deck[idx])

    def select_card(self, kind: str) -> None:
        if kind not in self.deck:
            return
        self.selected, self.shovel = kind, False
        if self.cooldowns[kind] > 0:
            self.show_toast(f"{PLANTS[kind].name} 冷却中")
        elif self.sun < PLANTS[kind].cost:
            self.show_toast("阳光不足")

    def handle_click(self, pos: tuple[int, int]) -> None:
        x, y = pos
        if self.state == "seed_select":
            self.seed_selection.handle_click(self, pos)
            return
        if self.state == "bestiary":
            self.bestiary.handle_click(self, pos)
            return
        if self.state == "menu":
            if pygame.Rect(470, 250, 340, 62).collidepoint(pos):
                self.set_level(0)
            elif pygame.Rect(470, 330, 340, 62).collidepoint(pos):
                self.state = "levels"
            elif pygame.Rect(470, 410, 340, 62).collidepoint(pos):
                self.state = "settings"
            elif pygame.Rect(470, 490, 340, 62).collidepoint(pos):
                self.running = False
            elif pygame.Rect(950, 535, 230, 54).collidepoint(pos):
                self.state = "bestiary"
            return
        if self.state == "levels":
            for i in range(3):
                if pygame.Rect(350, 200 + i * 100, 580, 72).collidepoint(pos):
                    self.set_level(i)
                    return
            if pygame.Rect(30, 30, 120, 44).collidepoint(pos):
                self.state = "menu"
            return
        if self.state == "settings":
            if pygame.Rect(480, 290, 320, 62).collidepoint(pos):
                self.muted = not self.muted
            elif pygame.Rect(30, 30, 120, 44).collidepoint(pos):
                self.state = "menu"
            return
        if self.state == "result":
            if pygame.Rect(390, 400, 240, 60).collidepoint(pos):
                self.reset_level()
                self.state = "playing"
            elif pygame.Rect(650, 400, 240, 60).collidepoint(pos):
                self.state = "menu"
            elif pygame.Rect(520, 480, 240, 54).collidepoint(pos):
                self.set_level(self.level_index)
            return
        if self.state != "playing":
            return
        if pygame.Rect(1135, 22, 110, 40).collidepoint(pos):
            self.paused = not self.paused
            return
        if pygame.Rect(1015, 22, 105, 40).collidepoint(pos):
            self.reset_level()
            return
        if self.paused:
            return
        if y < TOP_H:
            if pygame.Rect(175, 21, 78, 75).collidepoint(pos):
                self.selected, self.shovel = None, True
                return
            for i, kind in enumerate(self.deck):
                rect = self.card_rect(i)
                if rect.collidepoint(pos):
                    self.select_card(kind)
                    return
        # 阳光在草坪上方飘落，优先于格子点击判定，避免阳光落在格子内时无法收集。
        for i, sun in enumerate(self.suns):
            if sun.rect.collidepoint(pos):
                self.sun += sun.value
                self.suns.pop(i)
                self.show_toast(f"收集阳光 +{sun.value}")
                return
        cell = self.cell_at(pos)
        if cell is None:
            if self.selected and y >= TOP_H:
                self.show_toast("请点击草坪内的空格子")
            return
        row, col = cell
        if self.shovel:
            if (row, col) in self.plants:
                del self.plants[(row, col)]
                self.show_toast("已铲除植物")
            elif (row, col) in self.tombstones:
                del self.tombstones[row, col]
                self.show_toast("已清除墓碑")
            else:
                self.show_toast("这里没有植物或墓碑")
            return
        if self.selected is None:
            return
        kind = self.selected
        if kind not in self.deck:
            self.selected = None
            self.show_toast("这张卡牌没有加入本局阵容")
            return
        if (row, col) in self.plants:
            self.show_toast("这个格子已有植物")
        elif (row, col) in self.tombstones:
            self.show_toast("墓碑占据此格，请先用铲子清除")
        elif self.cooldowns[kind] > 0:
            self.show_toast(f"{PLANTS[kind].name} 冷却中")
        elif self.sun < PLANTS[kind].cost:
            self.show_toast("阳光不足")
        else:
            self.sun -= PLANTS[kind].cost
            self.plants[(row, col)] = Plant(kind, row, col, PLANTS[kind].hp)
            self.cooldowns[kind] = PLANTS[kind].cooldown
            self.selected = None
            self.show_toast(f"种下 {PLANTS[kind].name}")

    def card_rect(self, index: int) -> pygame.Rect:
        return pygame.Rect(265 + index * 90, 14, 84, 96)

    def cell_at(self, pos: tuple[int, int]) -> tuple[int, int] | None:
        x, y = pos
        if GRID_X <= x < GRID_X + GRID_W and GRID_Y <= y < GRID_Y + GRID_H:
            return ((y - GRID_Y) // CELL_H, (x - GRID_X) // CELL_W)
        return None

    def update(self, dt: float) -> None:
        self.time += dt
        self.toast_timer = max(0.0, self.toast_timer-dt)
        for kind in self.cooldowns:
            self.cooldowns[kind] = max(0.0, self.cooldowns[kind] - dt)
        for tomb in self.tombstones.values():
            tomb.flash = max(0.0, tomb.flash-dt)
        for explosion in self.explosions:
            explosion.age += dt
        self.explosions = [effect for effect in self.explosions if effect.age < effect.duration]
        for effect in self.combat_effects:
            effect.age += dt
        self.combat_effects = [effect for effect in self.combat_effects if effect.age < effect.duration]
        self.update_falling_parts(dt)
        self.spawn_logic(dt)
        self.sun_logic(dt)
        self.plant_logic(dt)
        self.projectile_logic(dt)
        self.zombie_logic(dt)
        if self.state == "playing" and self.wave >= LEVELS[self.level_index].waves and not self.zombies and not self.parrots and not self.projectiles and not self.falling_parts:
            self.state, self.result = "result", "胜利"

    def spawn_logic(self, dt: float) -> None:
        level = LEVELS[self.level_index]
        if self.wave >= level.waves:
            return
        if self.spawned_in_wave < level.wave_size and self.time >= self.next_spawn:
            index = self.wave*level.wave_size+self.spawned_in_wave
            kind = level.zombie_mix[index % len(level.zombie_mix)]
            row = self.rng.randrange(ROWS)
            spawn(self, kind, row, GRID_X+GRID_W+35, group=True)
            self.spawned_in_wave += 1
            self.next_spawn = self.time + level.spawn_interval
        elif self.spawned_in_wave >= level.wave_size and self.time >= self.next_spawn:
            self.wave += 1
            self.spawned_in_wave = 0
            self.next_spawn = self.time + self.wave_gap

    def sun_logic(self, dt: float) -> None:
        level = LEVELS[self.level_index]
        self.next_sun -= dt
        if self.next_sun <= 0:
            x = GRID_X + self.rng.randint(0, GRID_W - 1)
            self.suns.append(Sun(x, -20, target_y=GRID_Y + self.rng.randint(0, GRID_H - 20)))
            self.next_sun = level.sun_interval
        for sun in self.suns:
            sun.age += dt
            sun.y += (sun.target_y - sun.y) * min(1.0, dt * 2.4)

    def plant_logic(self, dt: float) -> None:
        update_plants(self, dt)

    def projectile_logic(self, dt: float) -> None:
        update_projectiles(self, dt)

    def zombie_logic(self, dt: float) -> None:
        update_enemies(self, dt)

    def update_zombie_damage(self, zombie: Zombie) -> None:
        if zombie.spec.armor and zombie.armor_hp <= 0 and not zombie.armor_lost:
            image = self.assets.thumbnail(f"equipment_{zombie.kind}", (65, 72))
            if image:
                self.falling_parts.append(FallingPart(image, "armor", zombie.rect.centerx, zombie.rect.top,
                                                      ground_y=zombie.rect.bottom))
            zombie.armor_lost = True
        if not zombie.arm_lost and zombie.hp <= zombie.spec.hp * ZOMBIE_ARM_THRESHOLD:
            self.drop_zombie_part(zombie, "arm")
            zombie.arm_lost = True
        if not zombie.head_lost and zombie.hp < zombie.spec.hp * ZOMBIE_HEAD_THRESHOLD:
            self.drop_zombie_part(zombie, "head")
            zombie.head_lost = True

    def drop_zombie_part(self, zombie: Zombie, part: str) -> None:
        if zombie.kind == "bull" and zombie.ability_used:
            return
        rect = zombie.rect
        detached = self.assets.zombie_animations.detach(
            zombie.visual_kind or zombie.kind, zombie.spec.sprite_size, (rect.centerx, rect.bottom-round(zombie.altitude)),
            zombie.walk_distance, zombie.animation_time, zombie.attacking,
            zombie.row * 0.173, part, zombie.equipment_variant, zombie.direction)
        if detached is None:
            if self.assets.zombie_animations.clip(zombie.kind, zombie.spec.sprite_size, "walk") is not None:
                return  # Machines and animals have no detachable humanoid part.
            image = pygame.Surface((28, 30) if part == "head" else (12, 28), pygame.SRCALPHA)
            pygame.draw.ellipse(image, zombie.spec.color, image.get_rect().inflate(-2, -2))
            center = (rect.centerx, rect.top+8 if part == "head" else rect.centery+4)
        else:
            image, center = detached
        self.falling_parts.append(FallingPart(
            image, part, *center, ground_y=rect.bottom,
            vx=-32.0 if part == "head" else 22.0,
            vy=-95.0 if part == "head" else -45.0,
            spin=-160.0 if part == "head" else 210.0))

    def update_falling_parts(self, dt: float) -> None:
        for part in self.falling_parts:
            part.age += dt
            if part.landed:
                part.x += part.vx * dt
                part.vx *= max(0.0, 1.0-dt*8)
                continue
            part.vy += 420 * dt
            part.x += part.vx * dt
            part.y += part.vy * dt
            part.angle += part.spin * dt
            angle = math.radians(part.angle)
            half_height = (abs(math.sin(angle))*part.image.get_width() + abs(math.cos(angle))*part.image.get_height()) / 2
            if part.vy >= 0 and part.y+half_height >= part.ground_y:
                part.y = part.ground_y-half_height
                part.landed = True
        self.falling_parts = [part for part in self.falling_parts if part.age < part.duration]

    def closest_plant(self, zombie: Zombie) -> Plant | None:
        return closest_plant(self, zombie)

    def draw(self) -> None:
        self.screen.fill(BG)
        if self.state == "menu":
            self.draw_menu()
        elif self.state == "levels":
            self.draw_levels()
        elif self.state == "settings":
            self.draw_settings()
        elif self.state == "seed_select":
            self.seed_selection.draw(self)
        elif self.state == "bestiary":
            self.bestiary.draw(self)
        else:
            self.draw_playfield()
            if self.state == "result":
                self.draw_result()
        scaled = pygame.transform.smoothscale(self.screen, self.window.get_size())
        self.window.blit(scaled, (0, 0))
        pygame.display.flip()

    def text(self, value: str, pos: tuple[int, int], size: int = 24, color=(240, 245, 238), center=False, bold=False) -> None:
        surf = font(size, bold).render(value, True, color)
        rect = surf.get_rect(center=pos) if center else surf.get_rect(topleft=pos)
        self.screen.blit(surf, rect)

    def button(self, rect: pygame.Rect, label: str, active=False) -> None:
        pygame.draw.rect(self.screen, (75, 137, 91) if active else (48, 82, 65), rect, border_radius=10)
        pygame.draw.rect(self.screen, (150, 205, 135), rect, 2, border_radius=10)
        self.text(label, rect.center, 27, center=True, bold=True)

    def draw_menu(self) -> None:
        self.text("草坪守卫", (WIDTH // 2, 120), 64, (155, 227, 127), center=True, bold=True)
        sprite_count = self.assets.runtime_sprite_count
        icon_count = self.assets.ui_icon_count
        asset_hint = (
            f"已载入 {sprite_count} 个单帧角色和 {icon_count} 个 HUD 图标 · 图集不会直接显示"
            if sprite_count
            else "角色使用原创占位美术 · 图集不会直接显示"
        )
        self.text(asset_hint, (WIDTH // 2, 180), 20, (180, 194, 187), center=True)
        for rect, label in zip((pygame.Rect(470, 250, 340, 62), pygame.Rect(470, 330, 340, 62), pygame.Rect(470, 410, 340, 62), pygame.Rect(470, 490, 340, 62)), ("开始游戏", "关卡选择", "设置", "退出")):
            self.button(rect, label)
        self.text("鼠标选择卡牌并点击草坪种植 · P 暂停 · S 铲子", (WIDTH // 2, 620), 18, (160, 174, 170), center=True)
        self.button(pygame.Rect(950, 535, 230, 54), "僵尸图鉴 · 17 种")

    def draw_levels(self) -> None:
        self.button(pygame.Rect(30, 30, 120, 44), "返回")
        self.text("选择关卡", (WIDTH // 2, 100), 46, (155, 227, 127), center=True, bold=True)
        for i, level in enumerate(LEVELS):
            rect = pygame.Rect(350, 200 + i * 100, 580, 72)
            self.button(rect, f"{i + 1}. {level.name}    {level.waves} 波 · 每波 {level.wave_size} 组")
        self.text("骆驼以三只一组出现；部分特殊僵尸会召唤援军。", (640, 555), 20, center=True)

    def draw_settings(self) -> None:
        self.button(pygame.Rect(30, 30, 120, 44), "返回")
        self.text("设置", (WIDTH // 2, 100), 46, (155, 227, 127), center=True, bold=True)
        self.button(pygame.Rect(480, 290, 320, 62), f"音效：{'关闭' if self.muted else '开启'}")
        self.text("运行时读取 assets/runtime 中的单帧角色和 HUD 图标，缺失时回退到占位图形。", (WIDTH // 2, 410), 20, (180, 194, 187), center=True)

    def draw_playfield(self) -> None:
        pygame.draw.rect(self.screen, (43, 74, 49), (GRID_X - 12, GRID_Y - 10, GRID_W + 24, GRID_H + 20), border_radius=12)
        self.assets.draw_background(self.screen, pygame.Rect(GRID_X, GRID_Y, GRID_W, GRID_H), alpha=38)
        for row in range(ROWS):
            for col in range(COLS):
                rect = pygame.Rect(GRID_X + col * CELL_W, GRID_Y + row * CELL_H, CELL_W, CELL_H)
                color = (111, 174, 76) if (row + col) % 2 == 0 else (103, 164, 72)
                pygame.draw.rect(self.screen, color, rect, border_radius=5)
                pygame.draw.rect(self.screen, (84, 145, 66), rect, 1, border_radius=5)
        cell = self.cell_at(self.last_mouse)
        if cell and self.state == "playing":
            row, col = cell
            rect = pygame.Rect(GRID_X + col * CELL_W, GRID_Y + row * CELL_H, CELL_W, CELL_H)
            valid = self.selected and (row, col) not in self.plants and (row, col) not in self.tombstones and self.sun >= PLANTS[self.selected].cost and self.cooldowns[self.selected] <= 0
            pygame.draw.rect(self.screen, (160, 235, 125) if valid else (235, 100, 90), rect, 4, border_radius=5)
            if self.selected:
                preview_rect = rect.inflate(-20, -12)
                if not self.assets.draw_thumbnail(self.screen, f"plant_{self.selected}", preview_rect, alpha=120):
                    preview = pygame.Surface((CELL_W, CELL_H), pygame.SRCALPHA)
                    pygame.draw.circle(preview, (*PLANTS[self.selected].color, 115), (CELL_W // 2, CELL_H // 2), 25)
                    self.screen.blit(preview, rect.topleft)
        for tomb in self.tombstones.values():
            self.draw_tombstone(tomb)
        for plant in self.plants.values():
            self.draw_plant(plant)
        for zombie in self.zombies:
            self.draw_zombie(zombie)
        for bird in self.parrots:
            foot = (round(bird.x), round(bird.y)+22)
            self.assets.zombie_animations.draw(self.screen, "parrot", (58, 50), foot,
                                               bird.age*70, bird.age, bird.returning,
                                               direction=1 if bird.returning else -1)
            if bird.carrying:
                self.assets.draw_thumbnail(self.screen, f"plant_{bird.carrying}", pygame.Rect(bird.x-17, bird.y+14, 34, 34))
            pygame.draw.rect(self.screen, (245, 190, 85), (bird.x-22, bird.y-30, round(44*max(0, bird.hp)/60), 4))
        for projectile in self.projectiles:
            self.draw_projectile(projectile)
        for effect in self.combat_effects:
            self.draw_combat_effect(effect)
        for part in self.falling_parts:
            image = pygame.transform.rotozoom(part.image, part.angle, 1.0)
            image.set_alpha(round(255 * min(1.0, max(0.0, (part.duration-part.age)/0.45))))
            if part.landed:
                rect = image.get_rect(midbottom=(round(part.x), round(part.ground_y)))
            else:
                rect = image.get_rect(center=(round(part.x), round(part.y)))
            self.screen.blit(image, rect)
        for explosion in self.explosions:
            progress = explosion.age / explosion.duration
            effect = pygame.Surface(explosion.rect.size, pygame.SRCALPHA)
            effect.fill((255, 143, 35, int(100 * (1.0 - progress))))
            pygame.draw.rect(effect, (255, 224, 105, int(240 * (1.0 - progress))), effect.get_rect(), 4)
            ring = effect.get_rect().inflate(-int(effect.get_width() * (1.0 - progress) * 0.7),
                                             -int(effect.get_height() * (1.0 - progress) * 0.7))
            pygame.draw.ellipse(effect, (255, 240, 145, int(255 * (1.0 - progress))), ring, 6)
            self.screen.blit(effect, explosion.rect.topleft)
        for sun in self.suns:
            self.draw_sun(sun)
        # Arcing shots and jumping plants may rise above the lawn; the HUD
        # always stays on top so its card labels and controls remain legible.
        self.draw_topbar()
        if self.paused:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 130))
            self.screen.blit(overlay, (0, 0))
            self.text("已暂停", (WIDTH // 2, HEIGHT // 2 - 30), 54, center=True, bold=True)
            self.text("点击右上角继续，或按 P", (WIDTH // 2, HEIGHT // 2 + 30), 22, (210, 220, 210), center=True)
        if self.toast_timer > 0:
            rect = pygame.Rect(WIDTH // 2 - 180, HEIGHT - 58, 360, 38)
            pygame.draw.rect(self.screen, (34, 42, 40), rect, border_radius=12)
            self.text(self.toast_text, rect.center, 19, center=True)

    def draw_topbar(self) -> None:
        pygame.draw.rect(self.screen, (30, 48, 53), (0, 0, WIDTH, TOP_H))
        pygame.draw.rect(self.screen, (40, 62, 63), (18, 18, 135, 82), border_radius=10)
        if not self.assets.draw_thumbnail(self.screen, "sun_icon", pygame.Rect(27, 38, 40, 40), alpha=255):
            pygame.draw.circle(self.screen, SUN_COLOR, (47, 58), 20)
        self.text(str(self.sun), (75, 43), 28, SUN_COLOR, bold=True)
        self.text("阳光", (75, 72), 16, (210, 215, 190))
        for i, kind in enumerate(self.deck):
            rect = self.card_rect(i)
            selected = self.selected == kind and not self.shovel
            pygame.draw.rect(self.screen, (80, 113, 76) if selected else (56, 77, 72), rect, border_radius=8)
            pygame.draw.rect(self.screen, (207, 235, 152) if selected else (112, 143, 114), rect, 3 if selected else 1, border_radius=8)
            asset_key = f"plant_{kind}"
            if not self.assets.draw_thumbnail(self.screen, asset_key, pygame.Rect(rect.centerx - 25, rect.top + 5, 50, 46), alpha=255):
                pygame.draw.circle(self.screen, PLANTS[kind].color, (rect.centerx, rect.top + 28), 18)
                self.text(PLANTS[kind].short, (rect.centerx, rect.top + 29), 17, (30, 40, 30), center=True, bold=True)
            self.text(PLANTS[kind].name, (rect.centerx, rect.top+65), 14, center=True)
            self.text(str(PLANTS[kind].cost), (rect.left + 6, rect.bottom - 22), 16, SUN_COLOR)
            self.text(str(i+1), (rect.right-16, rect.bottom-22), 15, (182, 205, 180))
            if self.sun < PLANTS[kind].cost and self.cooldowns[kind] <= 0:
                self.text("不足", (rect.centerx, rect.top+29), 17, (255, 190, 155), center=True, bold=True)
            if self.cooldowns[kind] > 0:
                ratio = self.cooldowns[kind] / PLANTS[kind].cooldown
                overlay = pygame.Surface((rect.width, int(rect.height * ratio)), pygame.SRCALPHA)
                overlay.fill((15, 20, 25, 155))
                self.screen.blit(overlay, (rect.left, rect.bottom - overlay.get_height()))
                self.text(f"{self.cooldowns[kind]:.1f}", rect.center, 18, (255, 255, 255), center=True, bold=True)
        shovel_rect = pygame.Rect(175, 21, 78, 75)
        self.button(shovel_rect, "", self.shovel)
        if not self.assets.draw_thumbnail(self.screen, "shovel_icon", pygame.Rect(185, 29, 58, 58), alpha=255):
            self.text("铲", shovel_rect.center, 27, center=True, bold=True)
        level = LEVELS[self.level_index]
        self.text(f"{level.name}  波次 {min(self.wave + 1, level.waves)}/{level.waves}", (1015, 75), 16, (210, 220, 210))
        progress = min(1.0, (self.wave + self.spawned_in_wave / max(1, level.wave_size)) / level.waves)
        pygame.draw.rect(self.screen, (70, 88, 87), (1015, 101, 230, 10), border_radius=5)
        pygame.draw.rect(self.screen, (151, 215, 105), (1015, 101, int(230 * progress), 10), border_radius=5)
        self.button(pygame.Rect(1015, 22, 105, 40), "重开")
        pause_rect = pygame.Rect(1135, 22, 110, 40)
        self.button(pause_rect, "", self.paused)
        self.assets.draw_thumbnail(self.screen, "pause_icon", pygame.Rect(1141, 27, 30, 30), alpha=255)
        self.text("继续" if self.paused else "暂停", (1178, 31), 18, center=False, bold=True)

    def draw_tombstone(self, tomb) -> None:
        rect = tomb.rect
        destination = pygame.Rect(0, 0, rect.width+12, rect.height+12)
        destination.midbottom = rect.midbottom
        pygame.draw.ellipse(self.screen, (64, 102, 48), (rect.left-2, rect.bottom-11, rect.width+4, 14))
        image = self.assets.thumbnail(f"tombstone_{tomb.damage_stage}", destination.size)
        if image is None:
            pygame.draw.rect(self.screen, (100, 109, 113), rect, border_radius=21)
            pygame.draw.rect(self.screen, (62, 70, 74), rect, 3, border_radius=21)
            self.text("墓", rect.center, 26, (190, 200, 190), center=True)
        else:
            if tomb.flash > 0:
                image = image.copy()
                image.fill((90, 75, 55, 0), special_flags=pygame.BLEND_RGB_ADD)
            self.screen.blit(image, destination)
        ratio = max(0.0, min(1.0, tomb.hp/TOMBSTONE_HP))
        pygame.draw.rect(self.screen, (61, 63, 45), (rect.left, destination.top-6, rect.width, 4))
        pygame.draw.rect(self.screen, (230, 180, 85), (rect.left, destination.top-6, round(rect.width*ratio), 4))

    def draw_plant(self, plant: Plant) -> None:
        rect = plant.rect
        spec = plant.spec
        pygame.draw.ellipse(self.screen, (52, 105, 51), (rect.left - 4, rect.bottom - 14, rect.width + 8, 20))
        if plant.kind == "tallnut":
            rect = pygame.Rect(rect.left, rect.bottom-108, rect.width, 108)
        if plant.action == "jump":
            t = min(1.0, plant.action_time/0.65)
            rect = rect.move(round((plant.target_x-plant.rect.centerx)*t), -round(math.sin(math.pi*t)*145))
        image = self.assets.plant_frame(plant.kind, rect.size, plant.blink)
        if plant.kind == "potatomine" and plant.age < spec.arming_time:
            image = self.assets.thumbnail("mine_unarmed", rect.size) or image
        drawn_asset = image is not None
        if image is None:
            image = pygame.Surface(rect.size, pygame.SRCALPHA)
        rect = image.get_rect()
        if not drawn_asset and plant.kind == "sunflower":
            pygame.draw.circle(image, spec.color, rect.center, 27)
            for angle in range(0, 360, 45):
                rad = math.radians(angle)
                pygame.draw.circle(image, (255, 224, 88), (int(rect.centerx + math.cos(rad) * 28), int(rect.centery + math.sin(rad) * 28)), 10)
            pygame.draw.circle(image, (120, 80, 40), rect.center, 12)
        elif not drawn_asset and plant.kind == "wallnut":
            pygame.draw.ellipse(image, spec.color, rect.inflate(-18, -4))
        elif not drawn_asset and plant.kind == "cherry":
            pygame.draw.circle(image, spec.color, (rect.centerx - 13, rect.centery + 2), 18)
            pygame.draw.circle(image, spec.color, (rect.centerx + 13, rect.centery + 2), 18)
            pygame.draw.line(image, (60, 100, 48), (rect.centerx, rect.centery - 12), (rect.centerx + 5, rect.top), 5)
        elif not drawn_asset:
            pygame.draw.circle(image, spec.color, (rect.centerx - 13, rect.centery), 20)
            pygame.draw.circle(image, (120, 225, 105), (rect.centerx - 23, rect.centery - 17), 13)
            pygame.draw.rect(image, spec.color, (rect.centerx - 4, rect.centery - 5, 31, 12), border_radius=6)
            pygame.draw.circle(image, (50, 90, 50), (rect.centerx + 29, rect.centery + 1), 8)
        if not drawn_asset:
            eye_offsets = {"sunflower": ((-5, -2), (5, -2)),
                           "peashooter": ((-17, -9), (-7, -9)),
                           "wallnut": ((-10, -8), (10, -8)),
                           "cherry": ((-18, 0), (-8, 0), (8, 0), (18, 0))}
            for dx, dy in eye_offsets.get(plant.kind, ((-10, -8), (10, -8))):
                height = max(1, round(7 * (1.0 - plant.blink)))
                eye = pygame.Rect(0, 0, 5, height)
                eye.center = (rect.centerx + dx, rect.centery + dy)
                pygame.draw.ellipse(image, (35, 28, 24), eye)
        # Plant age advances only during play, so pausing freezes the sway.
        # Distinct profiles and grid phases avoid identical synchronized poses.
        amplitude, speed = {"sunflower": (5.0, 2.6), "peashooter": (3.5, 2.3),
                            "wallnut": (2.0, 1.8), "cherry": (4.0, 3.2),
                            "tallnut": (1.5, 1.7), "spikeweed": (0.8, 2.0),
                            "potatomine": (1.0, 2.0)}.get(plant.kind, (3.5, 2.4))
        phase = plant.row * 1.73 + plant.col * 0.91
        angle = amplitude * math.sin(plant.age * speed + phase) * min(1.0, plant.age * 4.0)
        if plant.attack_flash > 0:
            angle += math.sin(plant.attack_flash*30)*3
        rect = plant.rect
        if plant.kind == "tallnut":
            rect = pygame.Rect(rect.left, rect.bottom-108, rect.width, 108)
        if plant.action == "jump":
            t = min(1.0, plant.action_time/0.65)
            rect = rect.move(round((plant.target_x-plant.rect.centerx)*t), -round(math.sin(math.pi*t)*145))
        blit_rooted(self.screen, image, rect, angle)
        if plant.kind == "potatomine":
            armed = plant.age >= spec.arming_time
            pygame.draw.circle(self.screen, (255, 65, 55) if armed else (245, 204, 90),
                               (rect.centerx, rect.top+5), 4)
            if not armed:
                self.text(f"{max(0, math.ceil(spec.arming_time-plant.age))}s", (rect.centerx, rect.bottom+9), 16,
                          (255, 240, 170), center=True)
        hp_ratio = max(0.0, plant.hp / spec.hp)
        pygame.draw.rect(self.screen, (50, 55, 48), (rect.left + 4, rect.top - 7, rect.width - 8, 5))
        pygame.draw.rect(self.screen, (90, 210, 105), (rect.left + 4, rect.top - 7, int((rect.width - 8) * hp_ratio), 5))

    def draw_zombie(self, zombie: Zombie) -> None:
        rect = zombie.rect
        color = (240, 240, 230) if zombie.flash > 0 else zombie.spec.color
        pygame.draw.ellipse(self.screen, (45, 55, 43), (rect.left - 5, rect.bottom - 10, rect.width + 10, 15))
        visual_kind = zombie.visual_kind or zombie.kind
        asset_key = visual_kind if zombie.visual_kind else f"zombie_{visual_kind}"
        # The extracted PAM canvas is taller than the collision box. Give the
        # real sprite a little vertical room so it reads as a full character
        # while keeping the 66x72 gameplay hit box unchanged.
        sprite_rect = pygame.Rect(0, 0, *zombie.spec.sprite_size)
        sprite_rect.midbottom = (rect.centerx, rect.bottom-round(zombie.altitude))
        action = "smash" if zombie.action == "smash" else "ability" if zombie.action else ""
        if zombie.kind == "bull" and not action and not zombie.attacking and zombie.move_speed > zombie.spec.speed:
            action = "run"
        drawn_asset = self.assets.zombie_animations.draw(
            self.screen, visual_kind, sprite_rect.size, sprite_rect.midbottom,
            zombie.walk_distance, zombie.animation_time, zombie.attacking, phase=zombie.row * 0.173,
            damage_stage=zombie.damage_stage, equipment=zombie.equipment_variant, action=action, direction=zombie.direction)
        if not drawn_asset and zombie.damage_stage == 0:
            drawn_asset = self.assets.draw_thumbnail(self.screen, asset_key, sprite_rect, alpha=255)
        if not drawn_asset:
            step = 0.0 if zombie.attacking else math.sin(zombie.walk_distance * math.tau / 38)
            # Match opposite arms and legs even with missing image resources.
            for side in (-1, 1):
                hip = (rect.centerx + side * 10, rect.bottom - 20)
                foot = (rect.centerx + side * 10 + round(side * step * 7), rect.bottom)
                pygame.draw.line(self.screen, color, hip, foot, 7)
                if not (zombie.arm_lost and side == 1):
                    shoulder = (rect.centerx + side * 14, rect.top + 28)
                    hand = (shoulder[0] - 14 + round(-side * step * 8), rect.top + 48)
                    pygame.draw.line(self.screen, color, shoulder, hand, 6)
            pygame.draw.rect(self.screen, color, (rect.left + 10, rect.top + 19, 46, 46), border_radius=12)
            if not zombie.head_lost:
                pygame.draw.circle(self.screen, color, (rect.centerx, rect.top + 18), 20)
                pygame.draw.circle(self.screen, (30, 35, 30), (rect.centerx - 7, rect.top + 15), 4)
                pygame.draw.circle(self.screen, (30, 35, 30), (rect.centerx + 7, rect.top + 15), 4)
                if zombie.kind == "tank":
                    pygame.draw.rect(self.screen, (65, 75, 85), (rect.left + 5, rect.top + 1, 56, 13), border_radius=5)
        elif zombie.flash > 0:
            pygame.draw.rect(self.screen, (255, 255, 255), rect.inflate(-4, -4), 3, border_radius=8)
        if zombie.slow_timer > 0:
            pygame.draw.ellipse(self.screen, (125, 220, 255), (rect.left-5, rect.bottom-9, rect.width+10, 15), 3)
            self.text("冰", (rect.centerx, rect.top-22), 15, (155, 230, 255), center=True)
        ratio = max(0.0, zombie.hp / zombie.spec.hp)
        pygame.draw.rect(self.screen, (50, 50, 45), (rect.left, rect.top - 8, rect.width, 5))
        pygame.draw.rect(self.screen, (220, 85, 70), (rect.left, rect.top - 8, int(rect.width * ratio), 5))
        if zombie.spec.armor and zombie.armor_hp > 0:
            pygame.draw.rect(self.screen, (235, 195, 90), (rect.left, rect.top-13, round(rect.width*zombie.armor_hp/zombie.spec.armor), 3))
        if zombie.stored_sun:
            self.text(f"阳光 {zombie.stored_sun}", (rect.centerx, rect.top-30), 16, SUN_COLOR, center=True)
        if zombie.action:
            self.text({"throw": "投掷！", "smash": "重击！", "fire": "发射！", "power": "施法", "release": "放飞"}.get(zombie.action, ""),
                      (rect.centerx, rect.top-28), 17, (255, 225, 155), center=True)

    def draw_projectile(self, projectile: Projectile) -> None:
        center = (round(projectile.x), round(projectile.y))
        if projectile.kind == "boomerang":
            angle = projectile.age*16
            points = [(center[0]+math.cos(angle+i*math.tau/3)*15,
                       center[1]+math.sin(angle+i*math.tau/3)*15) for i in range(3)]
            pygame.draw.polygon(self.screen, projectile.color, points, 5)
        elif projectile.kind in ("melon", "winter"):
            rect = pygame.Rect(center[0]-15, center[1]-12, 30, 24)
            pygame.draw.ellipse(self.screen, projectile.color, rect)
            for offset in (-6, 2, 9):
                pygame.draw.line(self.screen, (40, 105, 65) if projectile.kind == "melon" else (65, 150, 190),
                                 (center[0]+offset, center[1]-9), (center[0]+offset-3, center[1]+9), 2)
        else:
            radius = 11 if projectile.kind == "lob" else 8
            pygame.draw.circle(self.screen, projectile.color, center, radius)
            pygame.draw.circle(self.screen, (235, 255, 210), (center[0]-2, center[1]-3), 3)
            if projectile.kind == "ice":
                pygame.draw.line(self.screen, (160, 235, 255), (center[0]-17, center[1]), (center[0]-9, center[1]), 3)

    def draw_combat_effect(self, effect: CombatEffect) -> None:
        progress = effect.age/effect.duration
        if effect.kind == "sun_steal":
            pygame.draw.line(self.screen, SUN_COLOR, effect.points[0], effect.points[1], 3)
            point = pygame.Vector2(effect.points[0]).lerp(effect.points[1], progress)
            pygame.draw.circle(self.screen, SUN_COLOR, (round(point.x), round(point.y)), 10)
        elif effect.kind in ("burn", "wood_break"):
            x, y = effect.points[0]
            for i in range(8):
                angle = i*math.tau/8
                pos = (round(x+math.cos(angle)*progress*50), round(y+math.sin(angle)*progress*45))
                pygame.draw.circle(self.screen, (255, 155, 45) if effect.kind == "burn" else (130, 85, 50), pos, max(1, round(8*(1-progress))))
        elif effect.kind == "lightning":
            for index, (start, end) in enumerate(zip(effect.points, effect.points[1:])):
                mid = ((start[0]+end[0])/2+math.sin(self.time*41+index)*9,
                       (start[1]+end[1])/2+math.cos(self.time*37+index)*13)
                pygame.draw.lines(self.screen, (135, 165, 250), False, [start, mid, end], 7)
                pygame.draw.lines(self.screen, (230, 245, 255), False, [start, mid, end], 2)
        elif effect.kind == "fire":
            (left, top), (right, bottom) = effect.points
            flame = pygame.Surface((max(1, round(right-left)), max(1, round(bottom-top))), pygame.SRCALPHA)
            for lane in range(round((bottom-top)/CELL_H)):
                y = lane*CELL_H+CELL_H//2
                pygame.draw.polygon(flame, (255, 120, 30, round(180*(1-progress))),
                                    [(0, y-20), (flame.get_width(), y-36),
                                     (flame.get_width()-15, y+30), (0, y+20)])
                pygame.draw.line(flame, (255, 225, 100, round(235*(1-progress))),
                                 (0, y), (flame.get_width()-20, y), 12)
            self.screen.blit(flame, (left, top))
        elif effect.kind == "punch":
            start, end = effect.points
            pygame.draw.line(self.screen, (235, 245, 170), start, end, 5)
            pygame.draw.circle(self.screen, (255, 230, 140), end, round(10+progress*12), 3)
        elif effect.kind == "spikes":
            x, y = effect.points[0]
            for offset in (-24, 0, 24):
                pygame.draw.line(self.screen, (240, 235, 165), (x+offset, y), (x+offset, y-20), 3)
        elif effect.kind == "fume":
            center = effect.points[0]
            for radius in (18, 34, 50):
                pygame.draw.circle(self.screen, (190, 135, 225), center,
                                   max(1, round(radius * (0.55 + progress))), 3)
        else:
            center = effect.points[0]
            color = (155, 225, 255) if effect.kind == "ice_splash" else (210, 240, 120)
            pygame.draw.circle(self.screen, color, center, max(1, round(15+progress*48)), 3)

    def draw_sun(self, sun: Sun) -> None:
        if self.assets.draw_thumbnail(self.screen, "sun_icon", sun.rect, alpha=255):
            return
        radius = sun.rect.width // 2
        center = (int(sun.x), int(sun.y))
        pygame.draw.circle(self.screen, (255, 235, 115), center, int(radius * 0.77))
        pygame.draw.circle(self.screen, (245, 180, 45), center, int(radius * 0.64), 3)
        for angle in range(0, 360, 45):
            rad = math.radians(angle)
            pygame.draw.line(self.screen, (255, 224, 88), (int(sun.x + math.cos(rad) * radius * 0.77), int(sun.y + math.sin(rad) * radius * 0.77)), (int(sun.x + math.cos(rad) * radius), int(sun.y + math.sin(rad) * radius)), 4)

    def draw_result(self) -> None:
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((5, 10, 12, 190))
        self.screen.blit(overlay, (0, 0))
        color = (160, 235, 130) if self.result == "胜利" else (238, 120, 100)
        self.text(self.result, (WIDTH // 2, 240), 70, color, center=True, bold=True)
        self.text("草坪守住了！" if self.result == "胜利" else "有僵尸突破了防线。", (WIDTH // 2, 320), 24, center=True)
        self.button(pygame.Rect(390, 400, 240, 60), "重新挑战")
        self.button(pygame.Rect(650, 400, 240, 60), "返回菜单")
        self.button(pygame.Rect(520, 480, 240, 54), "重新选卡")
