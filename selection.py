"""Opening seed selection screen: all plants, up to eight cards per battle."""
from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from constants import DEFAULT_DECK, LEVELS, MAX_CARDS, PLANT_ORDER, PLANTS

if TYPE_CHECKING:
    from game import Game


class SeedSelection:
    def __init__(self, deck=DEFAULT_DECK):
        self.selected = list(deck)
        self.focus = self.selected[0] if self.selected else PLANT_ORDER[0]
        self.page = 0
        self.page_size = 18

    @property
    def page_count(self):
        return max(1, (len(PLANT_ORDER) + self.page_size - 1) // self.page_size)

    def visible_plants(self):
        start = self.page * self.page_size
        return PLANT_ORDER[start:start + self.page_size]

    @staticmethod
    def card_rect(index):
        return pygame.Rect(36+(index % 6)*148, 145+(index//6)*145, 138, 133)

    @staticmethod
    def slot_rect(index):
        return pygame.Rect(36+index*115, 625, 105, 72)

    @staticmethod
    def start_rect():
        return pygame.Rect(995, 625, 244, 72)

    def handle_click(self, game: Game, pos):
        if pygame.Rect(1110, 25, 130, 44).collidepoint(pos):
            game.state = "levels"
            return
        if pygame.Rect(755, 25, 150, 44).collidepoint(pos):
            self.selected = list(DEFAULT_DECK)
            game.show_toast("已载入推荐阵容；点击植物可移除或添加")
            return
        if pygame.Rect(920, 25, 150, 44).collidepoint(pos):
            self.selected.clear()
            game.show_toast("已清空，请选择 1～8 张植物卡牌")
            return
        if pygame.Rect(575, 25, 72, 44).collidepoint(pos):
            self.page = max(0, self.page - 1)
            return
        if pygame.Rect(655, 25, 72, 44).collidepoint(pos):
            self.page = min(self.page_count - 1, self.page + 1)
            return
        if self.start_rect().collidepoint(pos):
            game.start_battle()
            return
        for index, kind in enumerate(self.visible_plants()):
            if self.card_rect(index).collidepoint(pos):
                self.focus = kind
                if kind in self.selected:
                    self.selected.remove(kind)
                elif len(self.selected) < MAX_CARDS:
                    self.selected.append(kind)
                else:
                    game.show_toast("最多携带 8 张卡牌，请先移除一张")
                return
        for index in range(len(self.selected)):
            if self.slot_rect(index).collidepoint(pos):
                self.focus = self.selected.pop(index)
                return

    def draw(self, game: Game):
        screen = game.screen
        game.text("选择出战植物", (36, 23), 36, (167, 230, 142), bold=True)
        game.text(f"{LEVELS[game.level_index].name} · 已选 {len(self.selected)}/{MAX_CARDS} 张", (355, 35), 23)
        for rect, label in ((pygame.Rect(755, 25, 150, 44), "推荐阵容"),
                            (pygame.Rect(920, 25, 150, 44), "清空"),
                            (pygame.Rect(1110, 25, 130, 44), "返回")):
            game.button(rect, label)
        game.text("点击卡牌添加或移除；下方顺序对应战斗快捷键 1～8。最多带 8 张，可少带。", (36, 91), 20, (185, 204, 194))
        hovered = next((kind for i, kind in enumerate(self.visible_plants())
                        if self.card_rect(i).collidepoint(game.last_mouse)), None)
        game.button(pygame.Rect(575, 25, 72, 44), "上一页", self.page == 0)
        game.button(pygame.Rect(655, 25, 72, 44), "下一页", self.page >= self.page_count - 1)
        game.text(f"{self.page + 1}/{self.page_count}", (651, 47), 16, (210, 230, 195), center=True)
        for index, kind in enumerate(self.visible_plants()):
            rect = self.card_rect(index)
            chosen = kind in self.selected
            pygame.draw.rect(screen, (63, 98, 67) if chosen else (40, 63, 60), rect, border_radius=10)
            pygame.draw.rect(screen, (202, 235, 139) if chosen else (95, 128, 114), rect,
                             3 if chosen or hovered == kind else 1, border_radius=10)
            game.assets.draw_thumbnail(screen, f"plant_{kind}", pygame.Rect(rect.x+28, rect.y+8, 82, 78))
            game.text(PLANTS[kind].name, (rect.centerx, rect.y+98), 18, center=True, bold=True)
            game.text(f"{PLANTS[kind].cost} 阳光", (rect.centerx, rect.y+121), 16, (255, 216, 103), center=True)
            if chosen:
                pygame.draw.circle(screen, (212, 235, 148), (rect.x+17, rect.y+18), 13)
                game.text(str(self.selected.index(kind)+1), (rect.x+17, rect.y+18), 16, (30, 60, 36), center=True, bold=True)

        detail = hovered or self.focus
        panel = pygame.Rect(942, 145, 298, 423)
        pygame.draw.rect(screen, (35, 56, 53), panel, border_radius=12)
        game.text(PLANTS[detail].name, (1091, 174), 28, (202, 236, 169), center=True, bold=True)
        game.assets.draw_thumbnail(screen, f"plant_{detail}", pygame.Rect(1006, 205, 170, 146))
        spec = PLANTS[detail]
        game.text(f"阳光 {spec.cost}   冷却 {spec.cooldown:g} 秒", (960, 365), 20, (255, 216, 103))
        game.text(f"生命 {spec.hp}", (960, 396), 20)
        # CJK text wraps by measured glyph width, never splits into tofu or
        # overflows the side panel on narrow words/long plant descriptions.
        line, y = "", 436
        from game import font
        for char in spec.description:
            if font(19).size(line+char)[0] > 259:
                game.text(line, (960, y), 19, (210, 225, 213))
                line, y = char, y+29
            else:
                line += char
        if line:
            game.text(line, (960, y), 19, (210, 225, 213))

        game.text("出战卡槽 · 点击下方卡牌也可移除", (36, 589), 20, (185, 204, 194))
        for index in range(MAX_CARDS):
            rect = self.slot_rect(index)
            pygame.draw.rect(screen, (40, 62, 56), rect, border_radius=8)
            pygame.draw.rect(screen, (110, 151, 112), rect, 1, border_radius=8)
            if index < len(self.selected):
                kind = self.selected[index]
                game.assets.draw_thumbnail(screen, f"plant_{kind}", pygame.Rect(rect.x+26, rect.y+3, 55, 44))
                game.text(PLANTS[kind].name, (rect.centerx, rect.bottom-14), 16, center=True)
                game.text(str(index+1), (rect.x+6, rect.y+4), 17, (220, 232, 180))
            else:
                game.text(str(index+1), rect.center, 23, (99, 132, 115), center=True)
        game.button(self.start_rect(), "开始战斗", bool(self.selected))
        if game.toast_timer > 0:
            game.text(game.toast_text, (620, 606), 18, (255, 219, 125), center=True)
