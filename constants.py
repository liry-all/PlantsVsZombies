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
TOMBSTONE_HP = 180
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

# Additional cards represented by the plant1/plant2 resources shipped with the
# supplied APK.  They use the same compact PlantSpec model as the first 18
# cards.  Several plants share a mechanic intentionally: this keeps every card
# playable while allowing their visuals and balance to be refined independently.
def _extra(name, cost, cooldown, hp, damage=0, shoot_interval=0.0,
           mechanic="block", splash=0, slow_duration=0.0, produce_interval=0.0,
           color=(95, 180, 95), short="+"):
    return PlantSpec(name, cost, cooldown, hp, damage=damage,
                     shoot_interval=shoot_interval, splash=splash,
                     slow_duration=slow_duration, produce_interval=produce_interval,
                     color=color, short=short,
                     description=f"{name}（APK 资源接入卡）", mechanic=mechanic)


_EXTENDED_PLANTS = {
    # plant1 cards
    "cactus": _extra("仙人掌", 125, 6.0, 120, 24, 1.35, "pea", color=(82, 175, 95), short="刺"),
    "citron": _extra("柠檬", 200, 8.0, 140, 90, 2.8, "pea", color=(210, 205, 70), short="柠"),
    "coconutcannon": _extra("椰子加农炮", 400, 12.0, 180, 240, 5.0, "bomb", 1, color=(150, 105, 60), short="炮"),
    "garlic": _extra("大蒜", 50, 8.0, 260, color=(235, 235, 205), short="蒜"),
    "grapeshot": _extra("葡萄炸弹", 150, 18.0, 90, 150, mechanic="bomb", splash=1, color=(125, 65, 170), short="葡"),
    "gravebuster": _extra("墓碑吞噬者", 75, 10.0, 120, mechanic="gravebuster", color=(120, 85, 145), short="墓"),
    "jalapeno": _extra("火爆辣椒", 125, 18.0, 80, 220, mechanic="rowbomb", color=(235, 70, 40), short="辣"),
    "kernalpult": _extra("玉米投手", 100, 5.0, 125, 35, 2.2, "lob", color=(235, 195, 65), short="玉"),
    "primalpeashooter": _extra("原始豌豆射手", 175, 6.0, 150, 42, 1.5, "pea", color=(60, 165, 80), short="原"),
    "primalpotatomine": _extra("原始土豆地雷", 50, 14.0, 125, 520, mechanic="mine", color=(180, 130, 75), short="原"),
    "primalwallnut": _extra("原始坚果", 75, 14.0, 700, mechanic="block", color=(150, 95, 55), short="原"),
    "splitpea": _extra("分裂豌豆", 125, 6.0, 120, 20, 1.4, "split", color=(95, 190, 80), short="分"),
    "starfruit": _extra("杨桃", 125, 6.0, 120, 18, 1.55, "star", color=(235, 190, 50), short="星"),
    "torchwood": _extra("火炬木", 175, 8.0, 320, mechanic="block", color=(165, 100, 55), short="炬"),
    "spikerock": _extra("地刺王", 250, 8.0, 220, 34, 0.65, "spikes", color=(95, 125, 65), short="王"),
    "electricblueberry": _extra("电能蓝莓", 150, 8.0, 110, 120, 2.4, "lightning", color=(100, 150, 235), short="电"),
    "pumpkin": _extra("南瓜头", 125, 10.0, 520, mechanic="block", color=(220, 125, 45), short="南"),
    "vamporcini": _extra("吸血菇", 150, 7.0, 110, 28, 1.25, "fume", color=(145, 75, 150), short="吸"),
    "turnip": _extra("芜菁", 50, 7.0, 100, 22, 1.6, "pea", color=(170, 110, 205), short="芜"),
    "springbean": _extra("弹簧豆", 50, 8.0, 120, 80, 1.8, "punch", color=(80, 170, 145), short="弹"),
    "toadstool": _extra("蟾蜍菇", 125, 7.0, 115, 30, 1.4, "fume", color=(120, 100, 160), short="蟾"),
    "thymewarp": _extra("时空草", 75, 12.0, 100, mechanic="slowrow", slow_duration=3, color=(120, 190, 190), short="时"),
    "winterrambutan": _extra("冰荔枝", 175, 8.0, 125, 50, 2.0, "winter", splash=1, slow_duration=4, color=(120, 205, 235), short="冰"),
    "wintersweet": _extra("冬美人", 150, 7.0, 120, 30, 1.35, "ice", slow_duration=4, color=(125, 210, 235), short="冬"),
    "wizardthorns": _extra("巫师荆棘", 175, 7.0, 130, 32, 1.5, "pea", color=(120, 90, 175), short="巫"),
    "agave": _extra("龙舌兰", 125, 6.0, 140, 35, 1.5, "fire", color=(100, 180, 105), short="龙"),
    "akee": _extra("阿开木", 150, 7.0, 120, 26, 1.5, "split", color=(210, 125, 55), short="阿"),
    "bamboo": _extra("竹笋", 100, 6.0, 150, 30, 0.65, "punch", color=(85, 165, 90), short="竹"),
    "peapod": _extra("豌豆荚", 125, 7.0, 150, 24, 1.15, "gatling", color=(70, 175, 85), short="荚"),
    # plant2 cards
    "acorn": _extra("橡果", 100, 6.0, 130, 28, 1.5, "pea", color=(150, 105, 60), short="橡"),
    "applemortar": _extra("苹果迫击炮", 200, 8.0, 140, 75, 2.6, "lob", color=(215, 70, 65), short="苹"),
    "banana": _extra("香蕉", 125, 8.0, 100, 180, mechanic="bomb", splash=1, color=(245, 215, 75), short="蕉"),
    "bitpeashooter": _extra("小喷豆", 75, 5.0, 110, 18, 1.0, "pea", color=(80, 180, 100), short="小"),
    "blowver": _extra("三叶草", 75, 10.0, 100, 90, mechanic="rowbomb", color=(80, 190, 100), short="风"),
    "bowlingbulb": _extra("保龄球茎", 175, 7.0, 130, 55, 1.8, "lob", color=(95, 175, 95), short="球"),
    "bramble": _extra("荆棘", 125, 7.0, 180, 28, 0.7, "spikes", color=(100, 150, 80), short="棘"),
    "buttercup": _extra("黄油花", 100, 7.0, 120, 24, 0.7, "punch", color=(245, 215, 80), short="黄"),
    "caulipower": _extra("花椰菜", 150, 8.0, 130, 55, 2.4, "fume", color=(215, 235, 200), short="椰"),
    "chardguard": _extra("甜菜护卫", 100, 8.0, 420, mechanic="block", color=(175, 75, 100), short="卫"),
    "chomper": _extra("大嘴花", 150, 7.0, 180, 180, 2.2, "punch", color=(110, 180, 95), short="咬"),
    "cobcannon": _extra("玉米加农炮", 500, 14.0, 220, 300, mechanic="bomb", splash=2, color=(235, 195, 75), short="炮"),
    "dandelion": _extra("蒲公英", 125, 6.0, 115, 20, 1.3, "star", color=(235, 220, 105), short="蒲"),
    "electriccurrant": _extra("电击醋栗", 150, 7.0, 125, 38, 1.3, "lightning", color=(155, 130, 235), short="醋"),
    "firepeashooter": _extra("火焰豌豆射手", 175, 6.0, 125, 34, 1.4, "firepea", color=(235, 100, 50), short="焰"),
    "fumeshroom": _extra("烟雾菇", 125, 7.0, 110, 38, 1.3, "fume", color=(150, 105, 180), short="烟"),
    "gatlingpea": _extra("机枪豌豆", 350, 9.0, 125, 18, 1.35, "gatling", color=(65, 160, 75), short="机"),
    "ghostpepper": _extra("鬼椒", 125, 8.0, 90, 180, mechanic="bomb", splash=1, color=(170, 85, 210), short="鬼"),
    "guacodile": _extra("鳄梨", 125, 7.0, 150, 32, 1.4, "pea", color=(100, 180, 95), short="鳄"),
    "hocuscrocus": _extra("魔术菇", 150, 8.0, 115, 60, 2.0, "fume", color=(120, 95, 180), short="魔"),
    "homingthistle": _extra("追踪蓟", 175, 7.0, 120, 35, 1.4, "pea", color=(95, 170, 115), short="追"),
    "hurrikale": _extra("寒风草", 100, 10.0, 100, 45, mechanic="slowrow", slow_duration=4, color=(110, 195, 225), short="风"),
    "hypnoshroom": _extra("迷惑菇", 125, 9.0, 110, 45, 1.5, "punch", color=(185, 120, 190), short="惑"),
    "infinut": _extra("无限坚果", 125, 12.0, 500, mechanic="block", color=(155, 110, 70), short="无"),
    "laserbean": _extra("激光豆", 200, 8.0, 120, 45, 1.8, "rowbeam", color=(100, 220, 180), short="激"),
    "lemon": _extra("柠檬", 200, 8.0, 140, 90, 2.8, "pea", color=(220, 205, 70), short="柠"),
    "magnifying_grass": _extra("放大草", 50, 5.0, 100, 120, 2.0, "pea", color=(90, 210, 120), short="放"),
    "magnetshroom": _extra("磁力菇", 100, 8.0, 110, 40, 1.7, "lightning", color=(155, 105, 180), short="磁"),
    "peanut": _extra("花生", 150, 7.0, 180, 24, 1.3, "split", color=(185, 130, 75), short="花"),
    "pepperpult": _extra("辣椒投手", 125, 6.0, 125, 50, 2.2, "lob", color=(235, 90, 50), short="椒"),
    "primalrafflesia": _extra("原始拉菲草", 125, 8.0, 130, 35, 1.6, "fume", color=(115, 170, 95), short="原"),
    "primalsunflower": _extra("原始向日葵", 75, 6.0, 120, produce_interval=5.5, mechanic="sun", color=(240, 190, 55), short="原"),
    "puffshroom": _extra("小喷菇", 0, 5.0, 90, 20, 1.2, "pea", color=(170, 125, 180), short="喷"),
    "shadowshroom": _extra("暗影菇", 100, 7.0, 110, 42, 1.4, "fume", color=(90, 75, 135), short="暗"),
    "shrinkingviolet": _extra("缩小紫罗兰", 100, 10.0, 100, 35, mechanic="slowrow", slow_duration=5, color=(165, 105, 200), short="缩"),
    "sunbean": _extra("阳光豆", 50, 7.0, 100, produce_interval=6.5, mechanic="sun", color=(235, 200, 65), short="豆"),
    "sunshroom": _extra("阳光菇", 25, 6.0, 100, produce_interval=6.0, mechanic="sun", color=(215, 175, 65), short="菇"),
    "sweetpotato": _extra("甜薯", 100, 9.0, 360, mechanic="block", color=(205, 125, 95), short="薯"),
    "tanglekelp": _extra("缠绕海藻", 100, 8.0, 100, 180, mechanic="squash", color=(65, 155, 130), short="藻"),
    "turkeypult": _extra("火鸡投手", 200, 8.0, 130, 70, 2.4, "lob", color=(190, 95, 65), short="鸡"),
    "whitemelon": _extra("白瓜投手", 400, 10.0, 145, 95, 3.0, "winter", splash=1, slow_duration=4, color=(205, 235, 190), short="白"),
    "witchhazel": _extra("女巫榛果", 150, 8.0, 115, 45, 1.8, "pea", color=(135, 100, 180), short="巫"),
}
PLANTS.update(_EXTENDED_PLANTS)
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
    "gargantuar": ZombieSpec("巨人僵尸", 1100, 12, 300, 2.0, (135, 145, 120), 80, ability="giant", size=(100, 100), sprite_size=(155, 170), description="挥锤重击植物，半血后向左侧第三列投掷一只小鬼。"),
    "captain": ZombieSpec("海盗船长", 240, 18, 24, 1.1, (130, 115, 140), 30, ability="parrot", description="派鹦鹉飞向植物，鹦鹉可被攻击拦截。"),
    "cannon": ZombieSpec("海盗加农炮", 420, 10, 32, 1.4, (100, 120, 135), 40, ability="cannon", size=(92, 72), sprite_size=(130, 110), description="进入草坪后依次向左侧第三、四、五列发射小鬼。"),
    "prospector": ZombieSpec("淘金僵尸", 190, 20, 22, 1.0, (180, 130, 85), 25, ability="dynamite", description="引爆炸药跃到后排，再向右进攻；寒冰可熄灭引信。"),
    "camel": ZombieSpec("骆驼僵尸", 260, 18, 20, 1.15, (180, 155, 90), 22, ability="camel", armor=110, description="三只举牌僵尸成组出现，木牌破坏后露出身体。"),
    "bull": ZombieSpec("公牛骑士", 500, 30, 90, 1.3, (150, 120, 85), 45, ability="bull", size=(105, 72), sprite_size=(150, 120), description="受伤后冲锋并向左侧第三列抛出骑手，地刺可阻止冲锋。"),
    "tombraiser": ZombieSpec("墓碑召唤者", 350, 12, 30, 1.25, (90, 100, 115), 30, ability="tomb", description="定期在空格召出墓碑，阻挡直射；可用铲子清除。"),
}

# Additional independent zombie bodies available in the first resource bank.
# They intentionally share the base walker state machine until their bespoke
# world abilities are implemented; each still has its own extracted artwork,
# stats and card in the bestiary.
_EXTRA_ZOMBIES = {
    "lostcity": ZombieSpec("失落之城僵尸", 180, 22, 22, 1.1, (150, 125, 95), 18),
    "lostcity_imp": ZombieSpec("失落之城小鬼", 95, 34, 14, 0.8, (190, 145, 90), 12),
    "lostcity_flag": ZombieSpec("失落之城旗帜僵尸", 200, 25, 22, 1.1, (170, 120, 95), 20),
    "pirate": ZombieSpec("海盗僵尸", 190, 22, 22, 1.05, (125, 120, 145), 18),
    "seagull": ZombieSpec("海鸥僵尸", 115, 30, 18, 0.9, (145, 155, 175), 15),
    "swashbuckler": ZombieSpec("海盗剑客", 260, 25, 34, 0.85, (125, 105, 145), 28),
    "catapult": ZombieSpec("投石车僵尸", 460, 9, 35, 1.5, (105, 110, 125), 42, ability="catapult", size=(94, 76), sprite_size=(135, 112)),
    "farmer": ZombieSpec("农夫僵尸", 210, 20, 22, 1.1, (165, 135, 80), 22),
    "poncho": ZombieSpec("斗篷僵尸", 260, 18, 25, 1.1, (180, 125, 75), 24, armor=90),
    "steam": ZombieSpec("蒸汽僵尸", 300, 15, 28, 1.2, (105, 120, 125), 28, armor=120),
    "steam_imp": ZombieSpec("蒸汽小鬼", 110, 35, 16, 0.8, (155, 135, 115), 14),
    "steam_flag": ZombieSpec("蒸汽旗帜僵尸", 220, 22, 23, 1.1, (110, 130, 135), 22),
    "speedster": ZombieSpec("极速僵尸", 120, 42, 18, 0.75, (185, 120, 90), 16),
    "icebear": ZombieSpec("冰原巨兽", 700, 10, 38, 1.35, (125, 165, 185), 55, armor=240, size=(86, 90), sprite_size=(130, 145)),
    "yeti": ZombieSpec("雪人僵尸", 520, 14, 32, 1.2, (150, 175, 185), 45, armor=120, size=(82, 86), sprite_size=(125, 140)),
    "fairy": ZombieSpec("童话僵尸", 180, 24, 22, 1.0, (170, 125, 165), 20),
    "fairy_imp": ZombieSpec("童话小鬼", 100, 38, 15, 0.75, (190, 130, 155), 14),
    "witch": ZombieSpec("女巫僵尸", 260, 17, 26, 1.15, (115, 90, 150), 30, ability="witch"),
    "necromancer": ZombieSpec("南瓜召唤者", 360, 14, 28, 1.2, (145, 90, 105), 35, ability="tomb", armor=100),
    "snowball": ZombieSpec("雪球推手", 300, 14, 28, 1.2, (130, 170, 195), 30, armor=100),
    "bumpercar": ZombieSpec("碰碰车僵尸", 420, 25, 55, 1.4, (115, 115, 125), 38, armor=180, size=(92, 76), sprite_size=(135, 112)),
    "piano": ZombieSpec("钢琴僵尸", 260, 13, 28, 1.25, (105, 90, 110), 26, armor=80, size=(82, 76), sprite_size=(125, 108)),
    "schoolbus": ZombieSpec("校车僵尸", 580, 10, 45, 1.5, (175, 155, 65), 50, armor=260, size=(110, 82), sprite_size=(155, 125)),
    "van": ZombieSpec("厢式车僵尸", 500, 13, 38, 1.35, (100, 105, 120), 42, armor=180, size=(108, 82), sprite_size=(150, 120)),
    "slimes": ZombieSpec("黏液僵尸", 230, 19, 24, 1.0, (90, 175, 120), 22),
    "chicken": ZombieSpec("鸡群僵尸", 105, 40, 15, 0.7, (190, 165, 120), 13),
    "urchinpitcher": ZombieSpec("海胆投手", 280, 16, 30, 1.2, (95, 150, 160), 28, ability="urchin"),
    "bug": ZombieSpec("甲虫僵尸", 130, 35, 18, 0.8, (100, 145, 85), 15),
    "guide": ZombieSpec("向导僵尸", 220, 20, 23, 1.0, (145, 125, 95), 22),
    "lostpilot": ZombieSpec("失落飞行员", 190, 24, 22, 1.0, (135, 145, 155), 24),
    "relichunter": ZombieSpec("遗迹猎人", 330, 19, 30, 1.0, (150, 115, 80), 32, armor=100),
    "yearmonster": ZombieSpec("年兽僵尸", 900, 13, 80, 1.8, (160, 95, 75), 70, armor=260, size=(104, 100), sprite_size=(155, 170)),
}
ZOMBIES.update(_EXTRA_ZOMBIES)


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
    LevelSpec("雾中小径", 4, 7, 2.35, 250, 5.5, ("normal", "fast", "cone", "ra", "explorer", "pharaoh", "barrel", "excavator", "tombraiser", "lostcity", "pirate", "farmer", "speedster")),
    LevelSpec("铁桶来袭", 5, 10, 2.0, 350, 5.0, ("flag", "cone", "tank", "fast", "ra", "explorer", "pharaoh", "barrel", "excavator", "captain", "prospector", "camel", "cannon", "gargantuar", "bull", "tombraiser", "lostcity", "lostcity_imp", "lostcity_flag", "pirate", "seagull", "swashbuckler", "catapult", "farmer", "poncho", "steam", "steam_imp", "steam_flag", "speedster", "icebear", "yeti", "fairy", "fairy_imp", "witch", "necromancer", "snowball", "bumpercar", "piano", "schoolbus", "van", "slimes", "chicken", "urchinpitcher", "bug", "guide", "lostpilot", "relichunter", "yearmonster", "normal")),
)
