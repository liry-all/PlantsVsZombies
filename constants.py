from __future__ import annotations

from dataclasses import dataclass

WIDTH, HEIGHT = 1280, 720
FPS = 60
ROWS, COLS = 5, 9
GRID_X, GRID_Y = 255, 150
CELL_W, CELL_H = 100, 92
GRID_W, GRID_H = COLS * CELL_W, ROWS * CELL_H
TOP_H = 122
SUN_COLOR = (255, 213, 74)
SUN_SIZE = 64
ZOMBIE_ARM_THRESHOLD = 0.30
ZOMBIE_HEAD_THRESHOLD = 0.10
MAX_CARDS = 8
BG = (25, 35, 43)


@dataclass(frozen=True)
class PlantSpec:
    name: str
    cost: int
    cooldown: float
    hp: int
    damage: int = 0
    shoot_interval: float = 0.0
    produce_interval: float = 0.0
    splash: int = 0
    color: tuple[int, int, int] = (90, 180, 90)
    short: str = ""
    description: str = ""
    mechanic: str = "block"
    slow_duration: float = 0.0
    arming_time: float = 0.0


PLANTS = {
    "sunflower": PlantSpec("向日葵", 50, 6.0, 100, produce_interval=7.0, color=(245, 195, 55), short="日", description="每 7 秒生产一个阳光，每个阳光价值 100。", mechanic="sun"),
    "peashooter": PlantSpec("豌豆射手", 100, 4.0, 120, damage=20, shoot_interval=1.35, color=(80, 190, 95), short="射", description="向本行前方发射豌豆，单发伤害 20。", mechanic="pea"),
    "wallnut": PlantSpec("坚果", 50, 12.0, 420, color=(173, 112, 61), short="防", description="420 点生命，阻挡并吸引僵尸啃咬。"),
    "cherry": PlantSpec("樱桃炸弹", 150, 18.0, 80, damage=120, splash=1, color=(225, 70, 75), short="爆", description="种下 1 秒后对周围 3×3 格造成 120 点伤害。", mechanic="bomb"),
    "repeater": PlantSpec("双发射手", 200, 5.0, 120, damage=20, shoot_interval=1.5, short="双", description="每轮先后发射两颗豌豆，每颗伤害 20。", mechanic="double"),
    "tallnut": PlantSpec("高坚果", 125, 16.0, 900, color=(155, 104, 62), short="高", description="900 点生命，比坚果更能承受攻击。"),
    "snowpea": PlantSpec("寒冰射手", 175, 5.0, 120, damage=20, shoot_interval=1.5, color=(100, 200, 245), short="冰", description="冰豌豆造成 20 点伤害，减速 50%，持续 4 秒。", mechanic="ice", slow_duration=4),
    "potatomine": PlantSpec("土豆地雷", 25, 14.0, 100, damage=400, color=(175, 135, 85), short="雷", description="准备 8 秒后武装；接触触发本行近距离爆炸。", mechanic="mine", arming_time=8),
    "spikeweed": PlantSpec("地刺", 100, 7.0, 120, damage=18, shoot_interval=0.8, color=(100, 135, 55), short="刺", description="不阻挡、不被普通啃咬；持续伤害踩过的敌人。", mechanic="spikes"),
    "threepeater": PlantSpec("三线射手", 300, 7.0, 120, damage=20, shoot_interval=1.6, short="三", description="同时向本行和上下相邻行发射豌豆。", mechanic="three"),
    "cabbagepult": PlantSpec("卷心菜投手", 100, 5.0, 120, damage=40, shoot_interval=2.4, short="投", description="抛出卷心菜攻击本行目标，单次伤害 40。", mechanic="lob"),
    "bonkchoy": PlantSpec("菜问", 150, 6.0, 160, damage=18, shoot_interval=0.38, short="拳", description="连续挥拳，攻击本行前后近距离的敌人。", mechanic="punch"),
    "snapdragon": PlantSpec("火龙草", 150, 7.0, 150, damage=32, shoot_interval=1.1, color=(240, 140, 45), short="火", description="对前方两格、覆盖三行的区域喷火。", mechanic="fire"),
    "bloomerang": PlantSpec("回旋镖射手", 175, 6.0, 120, damage=20, shoot_interval=2.6, color=(180, 105, 210), short="镖", description="回旋镖穿透本行敌人，往返各命中一次。", mechanic="boomerang"),
    "melonpult": PlantSpec("西瓜投手", 300, 8.0, 140, damage=80, shoot_interval=3.0, short="瓜", description="抛射西瓜，目标伤害 80，周围敌人受到一半伤害。", mechanic="melon", splash=1),
    "wintermelon": PlantSpec("冰西瓜", 450, 10.0, 140, damage=80, shoot_interval=3.2, color=(100, 190, 235), short="寒", description="西瓜范围伤害，命中的敌人减速 4 秒。", mechanic="winter", splash=1, slow_duration=4),
    "lightningreed": PlantSpec("闪电芦苇", 125, 6.0, 100, damage=22, shoot_interval=1.2, color=(170, 175, 245), short="电", description="攻击前方邻近三行目标，向附近敌人连锁，最多 3 只。", mechanic="lightning"),
    "squash": PlantSpec("窝瓜", 50, 15.0, 150, damage=500, color=(125, 180, 80), short="砸", description="发现本行附近敌人后跃起，落地砸击并消失。", mechanic="squash"),
}
PLANT_ORDER = tuple(PLANTS)
DEFAULT_DECK = ("sunflower", "peashooter", "wallnut", "cherry", "snowpea", "potatomine", "spikeweed", "repeater")


@dataclass(frozen=True)
class ZombieSpec:
    name: str
    hp: int
    speed: float
    damage: int
    attack_interval: float
    color: tuple[int, int, int]
    reward: int
    ability: str = ""
    armor: int = 0
    size: tuple[int, int] = (66, 72)
    sprite_size: tuple[int, int] = (90, 110)
    description: str = ""


ZOMBIES = {
    "normal": ZombieSpec("普通", 150, 22, 20, 1.1, (120, 130, 130), 15),
    "tank": ZombieSpec("铁桶僵尸", 350, 12, 30, 1.25, (90, 100, 115), 25, armor=200, description="铁桶护甲会逐步破损，破甲后露出普通头部。"),
    "fast": ZombieSpec("快速", 90, 38, 14, 0.8, (195, 145, 90), 12),
    "cone": ZombieSpec("路障僵尸", 280, 20, 20, 1.1, (215, 140, 65), 20, armor=130, description="路障提供额外防护，破损后掉落。"),
    "flag": ZombieSpec("旗帜僵尸", 170, 25, 20, 1.1, (175, 115, 95), 18, description="携旗前进，带领新一波进攻。"),
    "ra": ZombieSpec("太阳神僵尸", 200, 18, 20, 1.2, (215, 180, 65), 25, ability="sun_steal", description="吸走附近掉落阳光；消灭后返还。"),
    "explorer": ZombieSpec("探险家僵尸", 210, 22, 24, 1.0, (190, 145, 85), 25, ability="torch", description="火把烧毁接触的植物，寒冰命中可熄灭火把。"),
    "pharaoh": ZombieSpec("法老僵尸", 600, 12, 28, 1.2, (195, 165, 80), 40, ability="sarcophagus", armor=400, description="石棺破坏后加速前进，需持续输出。"),
    "barrel": ZombieSpec("滚桶僵尸", 300, 17, 30, 1.3, (145, 105, 75), 30, ability="barrel", description="推桶阻挡伤害；桶被打破后释放两只小鬼。"),
    "excavator": ZombieSpec("铲子僵尸", 250, 20, 25, 1.2, (175, 150, 95), 28, ability="shovel", description="铲子挡住正面豌豆，投手、火焰和背后攻击可克制。"),
    "gargantuar": ZombieSpec("巨人僵尸", 1100, 12, 300, 2.0, (135, 145, 120), 80, ability="giant", size=(100, 100), sprite_size=(155, 170), description="挥锤重击植物，半血后向后排投掷一只小鬼。"),
    "captain": ZombieSpec("海盗船长", 240, 18, 24, 1.1, (130, 115, 140), 30, ability="parrot", description="派鹦鹉飞向植物，鹦鹉可被攻击拦截。"),
    "cannon": ZombieSpec("海盗加农炮", 420, 10, 32, 1.4, (100, 120, 135), 40, ability="cannon", size=(92, 72), sprite_size=(130, 110), description="进入草坪后定期向中后排发射小鬼。"),
    "prospector": ZombieSpec("淘金僵尸", 190, 20, 22, 1.0, (180, 130, 85), 25, ability="dynamite", description="引爆炸药跃到后排，再向右进攻；寒冰可熄灭引信。"),
    "camel": ZombieSpec("骆驼僵尸", 260, 18, 20, 1.15, (180, 155, 90), 22, ability="camel", armor=110, description="三只举牌僵尸成组出现，木牌破坏后露出身体。"),
    "bull": ZombieSpec("公牛骑士", 500, 30, 90, 1.3, (150, 120, 85), 45, ability="bull", size=(105, 72), sprite_size=(150, 120), description="受伤后冲锋并抛出骑手，地刺可阻止冲锋。"),
    "tombraiser": ZombieSpec("墓碑召唤者", 350, 12, 30, 1.25, (90, 100, 115), 30, ability="tomb", description="定期在空格召出墓碑，阻挡直射；可用铲子清除。"),
}


@dataclass(frozen=True)
class LevelSpec:
    name: str
    waves: int
    wave_size: int
    spawn_interval: float
    starting_sun: int
    sun_interval: float
    zombie_mix: tuple[str, ...]


LEVELS = (
    LevelSpec("晨光草坪", 3, 5, 2.8, 150, 6.0, ("normal", "flag", "cone", "camel", "normal")),
    LevelSpec("雾中小径", 4, 7, 2.35, 250, 5.5, ("normal", "fast", "cone", "ra", "explorer", "pharaoh", "barrel", "excavator", "tombraiser")),
    LevelSpec("铁桶来袭", 5, 9, 2.0, 350, 5.0, ("flag", "cone", "tank", "fast", "ra", "explorer", "pharaoh", "barrel", "excavator", "captain", "prospector", "camel", "cannon", "gargantuar", "bull", "tombraiser", "normal")),
)
