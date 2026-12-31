"""Mouse-driven roster gallery using the same runtime sprites as battle."""
import pygame

from constants import ZOMBIES


COUNTERS = {
    "normal": "基础敌人，用射手配合坚果即可阻挡。",
    "fast": "体型小、移速快，提前布置防线。",
    "cone": "用持续输出击破路障。", "tank": "高护甲，推荐双发、西瓜与地雷。",
    "flag": "速度略快，注意波次到来的时间。",
    "ra": "及时点击阳光；消灭它会掉回被偷的阳光。",
    "explorer": "寒冰射手或冰西瓜可熄灭火把。",
    "pharaoh": "破棺后加速，后方补充坚果和地雷。",
    "barrel": "范围攻击、投射攻击和地刺可破桶。",
    "excavator": "使用投手、火龙草、闪电或回程回旋镖。",
    "gargantuar": "重击有蓄力；注意投向后排的小鬼。",
    "captain": "射手可拦截鹦鹉；击落后可救回被搬走的植物。",
    "cannon": "优先集火；最多发射三次小鬼后开始前进。",
    "prospector": "起跳前用寒冰熄灭引信；落地后向右进攻。",
    "camel": "三只成组出现，适合使用穿透和范围攻击。",
    "bull": "地刺可阻止冲锋；留意投向后排的骑手。",
    "tombraiser": "铲子可直接清除墓碑，直射也能击碎。",
}


class Bestiary:
    def __init__(self):
        self.selected = "normal"

    @staticmethod
    def card(index):
        return pygame.Rect(40+(index % 6)*200, 115+(index//6)*128, 188, 116)

    def handle_click(self, game, pos):
        if pygame.Rect(30, 25, 120, 44).collidepoint(pos):
            game.state = "menu"
            return
        for index, kind in enumerate(ZOMBIES):
            if self.card(index).collidepoint(pos):
                self.selected = kind
                return

    def draw(self, game):
        game.button(pygame.Rect(30, 25, 120, 44), "返回")
        game.text("僵尸图鉴 · 17 种", (640, 50), 34, (180, 230, 155), center=True, bold=True)
        for index, (kind, spec) in enumerate(ZOMBIES.items()):
            rect = self.card(index)
            game.button(rect, "", kind == self.selected)
            game.assets.draw_thumbnail(game.screen, f"zombie_{kind}", pygame.Rect(rect.left+8, rect.top+4, 75, 100))
            game.text(spec.name, (rect.left+87, rect.top+24), 16)
            game.text(f"生命 {spec.hp}", (rect.left+87, rect.top+54), 15, (240, 205, 155))
            game.text(f"速度 {spec.speed:g}", (rect.left+87, rect.top+77), 15, (185, 200, 190))
        spec = ZOMBIES[self.selected]
        pygame.draw.rect(game.screen, (43, 64, 61), (40, 520, 1188, 155), border_radius=14)
        game.assets.draw_thumbnail(game.screen, f"zombie_{self.selected}", pygame.Rect(55, 530, 135, 130))
        game.text(spec.name, (215, 535), 28, (230, 235, 170), bold=True)
        game.text(spec.description or COUNTERS[self.selected], (215, 580), 22)
        game.text(COUNTERS[self.selected], (215, 623), 20, (170, 215, 195))
