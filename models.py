from __future__ import annotations

from dataclasses import dataclass, field
from itertools import count

import pygame

from constants import CELL_H, CELL_W, GRID_X, GRID_Y, PLANTS, SUN_SIZE, TOMBSTONE_HP, ZOMBIES

_zombie_ids = count(1)


@dataclass
class Plant:
    kind: str
    row: int
    col: int
    hp: int
    timer: float = 0.0
    age: float = 0.0
    burst_remaining: int = 0
    burst_timer: float = 0.0
    attack_flash: float = 0.0
    action: str = "idle"
    action_time: float = 0.0
    target_x: float = 0.0

    @property
    def spec(self):
        return PLANTS[self.kind]

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(GRID_X + self.col * CELL_W + 13, GRID_Y + self.row * CELL_H + 10, CELL_W - 26, CELL_H - 20)

    @property
    def blink(self) -> float:
        """Brief close/hold/open motion driven by simulation time, not wall time."""
        seed = ((self.row * 37 + self.col * 19 + tuple(PLANTS).index(self.kind) * 11) % 101) / 100.0
        first = 0.22 + seed * 0.25 if self.kind == "cherry" else 1.2 + seed * 1.7
        if self.age < first:
            return 0.0
        elapsed = (self.age - first) % (3.0 + seed * 2.2)
        if elapsed < 0.06:
            return elapsed / 0.06
        if elapsed < 0.12:
            return 1.0
        if elapsed < 0.22:
            return (0.22 - elapsed) / 0.10
        return 0.0


@dataclass
class Zombie:
    kind: str
    row: int
    x: float
    hp: int
    attack_timer: float = 0.0
    flash: float = 0.0
    walk_distance: float = 0.0
    animation_time: float = 0.0
    attacking: bool = False
    arm_lost: bool = False
    head_lost: bool = False
    slow_timer: float = 0.0
    age: float = 0.0
    ability_timer: float = 0.0
    ability_used: bool = False
    stored_sun: int = 0
    armor_lost: bool = False
    shield_hp: int = 180
    torch_lit: bool = True
    fuse_lit: bool = True
    direction: int = -1
    action: str = ""
    action_time: float = 0.0
    air_time: float = 0.0
    air_duration: float = 0.0
    air_start_x: float = 0.0
    air_target_x: float = 0.0
    group_slot: int = 0
    summon_count: int = 0
    charge_stopped: bool = False
    target_cell: tuple[int, int] | None = None
    visual_kind: str = ""
    uid: int = field(default_factory=lambda: next(_zombie_ids), init=False)

    @property
    def damage_stage(self) -> int:
        return 2 if self.head_lost else 1 if self.arm_lost else 0

    @property
    def spec(self):
        return ZOMBIES[self.kind]

    @property
    def rect(self) -> pygame.Rect:
        width, height = self.spec.size
        return pygame.Rect(int(self.x), 162 + self.row * CELL_H + 72-height, width, height)

    @property
    def armor_hp(self) -> float:
        return max(0, self.hp-(self.spec.hp-self.spec.armor)) if self.spec.armor else 0

    @property
    def equipment_variant(self) -> str:
        if self.kind in ("cone", "tank"):
            ratio = self.armor_hp/self.spec.armor
            return "_bare" if ratio <= 0 else "_heavy" if ratio <= 0.34 else "_damaged" if ratio <= 0.67 else ""
        if self.kind in ("pharaoh", "camel") and self.armor_hp <= 0:
            return "_bare"
        if self.kind == "camel":
            return ("", "_hump", "_tail")[self.group_slot % 3]
        if self.kind in ("explorer", "prospector") and not (self.torch_lit if self.kind == "explorer" else self.fuse_lit):
            return "_unlit"
        if self.kind == "excavator" and self.arm_lost:
            return "_bare"
        if self.kind == "barrel" and self.shield_hp <= 0:
            return "_bare"
        if self.kind in ("gargantuar", "bull", "captain") and self.ability_used:
            return "_empty"
        return ""

    @property
    def altitude(self) -> float:
        import math
        return math.sin(min(1, self.air_time/self.air_duration)*math.pi)*145 if self.air_duration else 0

    @property
    def move_speed(self) -> float:
        if self.kind == "pharaoh" and self.armor_hp <= 0:
            return self.spec.speed*2.2
        if self.kind == "bull" and not self.charge_stopped and self.hp <= self.spec.hp*0.8:
            return self.spec.speed*1.8
        return self.spec.speed

    @property
    def hit_rect(self) -> pygame.Rect:
        rect = self.rect.move(0, -round(self.altitude))
        if self.kind == "barrel" and self.shield_hp > 0:
            return rect.union(rect.move(-35, 0))
        return rect


@dataclass
class Tombstone:
    row: int
    col: int
    hp: int = TOMBSTONE_HP
    flash: float = 0.0
    uid: int = field(default_factory=lambda: next(_zombie_ids), init=False)

    @property
    def damage_stage(self) -> int:
        return max(0, min(4, int((TOMBSTONE_HP-self.hp)*5/TOMBSTONE_HP)))

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(GRID_X+self.col*CELL_W+16, GRID_Y+self.row*CELL_H+22, CELL_W-32, CELL_H-22)


@dataclass
class Parrot:
    owner_uid: int
    row: int
    x: float
    y: float
    target_row: int
    target_col: int
    hp: int = 60
    age: float = 0.0
    returning: bool = False
    carrying: str = ""
    carried_plant: Plant | None = None
    uid: int = field(default_factory=lambda: next(_zombie_ids), init=False)

    @property
    def rect(self):
        return pygame.Rect(round(self.x)-25, round(self.y)-24, 50, 48)


@dataclass
class Projectile:
    row: int
    x: float
    y: float
    damage: int
    splash: int = 0
    color: tuple[int, int, int] = (100, 225, 100)
    kind: str = "pea"
    speed: float = 430.0
    slow_duration: float = 0.0
    age: float = 0.0
    duration: float = 0.85
    start_x: float = 0.0
    start_y: float = 0.0
    target_x: float = 0.0
    target_y: float = 0.0
    target_uid: int = 0
    returning: bool = False
    hit_ids: set[int] = field(default_factory=set)
    direction: int = 1

    def __post_init__(self):
        self.start_x, self.start_y = self.x, self.y


@dataclass
class Explosion:
    rect: pygame.Rect
    age: float = 0.0
    duration: float = 0.45


@dataclass
class CombatEffect:
    kind: str
    points: list[tuple[float, float]]
    age: float = 0.0
    duration: float = 0.3


@dataclass
class FallingPart:
    image: pygame.Surface
    part: str
    x: float
    y: float
    ground_y: float
    vx: float = -30.0
    vy: float = -75.0
    angle: float = 0.0
    spin: float = -170.0
    age: float = 0.0
    duration: float = 1.6
    landed: bool = False


@dataclass
class Sun:
    x: float
    y: float
    value: int = 100
    age: float = 0.0
    target_y: float = 0.0

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x) - SUN_SIZE // 2, int(self.y) - SUN_SIZE // 2, SUN_SIZE, SUN_SIZE)
