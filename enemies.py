"""Enemy state machines, damage defenses, summons, and flying parrots."""
from __future__ import annotations

import math
from typing import TYPE_CHECKING

from constants import CELL_H, CELL_W, COLS, GRID_W, GRID_X, GRID_Y, ROWS, ZOMBIES
from models import CombatEffect, Explosion, Parrot, Sun, Tombstone, Zombie

if TYPE_CHECKING:
    from game import Game


def receive_damage(z: Zombie, amount: int, slow=0.0, source="area", direction=1) -> bool:
    if z.hp <= 0:
        return False
    if z.air_duration and source in ("spikes", "mine", "punch"):
        return False
    frontal = direction == -z.direction
    if z.kind == "excavator" and not z.arm_lost and source in ("pea", "ice") and frontal:
        z.flash = 0.15
        return False
    if z.kind == "barrel" and z.shield_hp > 0:
        if source in ("pea", "ice", "boomerang") and frontal:
            absorbed = min(z.shield_hp, amount)
            z.shield_hp -= absorbed
            amount -= absorbed
        elif source not in ("pea", "ice", "boomerang"):
            z.shield_hp = max(0, z.shield_hp-amount)
    if source == "spikes" and z.kind == "bull":
        z.charge_stopped = True
    z.hp -= amount
    z.flash = 0.16
    if slow and amount > 0:
        z.slow_timer = max(z.slow_timer, slow)
        if z.kind == "explorer":
            z.torch_lit = False
        if z.kind == "prospector" and not z.ability_used:
            z.fuse_lit = False
    return amount > 0


def spawn(game: Game, kind: str, row: int, x: float, group=False):
    if len(game.zombies) >= 70:
        return None
    z = Zombie(kind, row, x, ZOMBIES[kind].hp)
    z.ability_timer = {"ra": 3, "captain": 5, "cannon": 7, "tombraiser": 8}.get(kind, 0)
    game.zombies.append(z)
    if group and kind == "camel":
        for slot in (1, 2):
            member = spawn(game, kind, row, x+slot*75)
            if member:
                member.group_slot = slot
    return z


def launch_imp(game: Game, owner: Zombie, target_x: float):
    z = spawn(game, "fast", owner.row, owner.rect.centerx)
    if z:
        if owner.kind == "bull":
            z.visual_kind = "bull_rider"
        z.air_duration = 1.2
        z.air_start_x = z.x
        # Count columns from the left, starting at 1: never land before column 3.
        z.air_target_x = max(GRID_X+2*CELL_W, min(GRID_X+GRID_W-100, target_x))
    return z


def closest_plant(game: Game, z: Zombie):
    candidates = [p for p in game.plants.values() if p.row == z.row and p.spec.mechanic != "spikes" and p.action != "jump"]
    if z.direction < 0:
        candidates = [p for p in candidates if p.rect.centerx <= z.rect.centerx+15]
        return max(candidates, key=lambda p: p.rect.centerx) if candidates else None
    candidates = [p for p in candidates if p.rect.centerx >= z.rect.centerx-15]
    return min(candidates, key=lambda p: p.rect.centerx) if candidates else None


def release_sun(game: Game, z: Zombie):
    count, remainder = divmod(z.stored_sun, 100)
    for index in range(count):
        x = z.rect.centerx+(index % 3-1)*24
        game.suns.append(Sun(x, z.rect.centery, target_y=z.rect.bottom+12+(index//3)*12))
    game.sun += remainder
    z.stored_sun = 0


def perform_action(game: Game, z: Zombie):
    action = z.action
    z.action, z.action_time = "", 0
    if action == "throw":
        launch_imp(game, z, GRID_X+CELL_W*2.4)
        z.ability_used = True
    elif action == "smash" and z.target_cell:
        plant = game.plants.get(z.target_cell)
        if plant:
            plant.hp -= z.spec.damage
            game.explosions.append(Explosion(plant.rect.inflate(26, 20), duration=0.3))
            if plant.hp <= 0:
                game.plants.pop(z.target_cell, None)
        z.attack_timer = z.spec.attack_interval
    elif action == "fire":
        launch_imp(game, z, GRID_X+CELL_W*(2.2+z.summon_count % 3))
        z.summon_count += 1
        z.ability_timer = 11


def abilities(game: Game, z: Zombie, dt: float):
    if z.kind == "ra" and not z.head_lost and z.ability_timer <= 0:
        nearby = [s for s in game.suns if abs(s.x-z.rect.centerx) < 420 and s.y >= GRID_Y-20]
        if nearby:
            sun = min(nearby, key=lambda s: math.dist((s.x, s.y), z.rect.center))
            z.stored_sun += sun.value
            game.suns.remove(sun)
            game.combat_effects.append(CombatEffect("sun_steal", [(sun.x, sun.y), z.rect.center], duration=0.6))
            z.action, z.action_time, z.ability_timer = "power", 0.5, 4
    elif z.kind == "barrel" and z.shield_hp <= 0 and not z.ability_used:
        z.ability_used = True
        for row in (max(0, z.row-1), min(ROWS-1, z.row+1)):
            spawn(game, "fast", row, z.x-18)
        game.combat_effects.append(CombatEffect("wood_break", [z.rect.center], duration=0.5))
    elif z.kind in ("gargantuar", "bull") and not z.ability_used and z.hp <= z.spec.hp*(0.5 if z.kind == "gargantuar" else 0.65):
        z.action, z.action_time = "throw", 0.65
    elif z.kind == "prospector" and not z.ability_used and z.fuse_lit and z.age >= 6:
        z.ability_used = True
        z.air_duration, z.air_time = 1.35, 0
        z.air_start_x, z.air_target_x = z.x, GRID_X+20
        game.combat_effects.append(CombatEffect("wood_break", [z.rect.center]))
    elif z.kind == "captain" and not z.head_lost and not z.ability_used and z.ability_timer <= 0:
        plants = [p for p in game.plants.values() if p.action != "jump"]
        if plants:
            same_lane = [p for p in plants if p.row == z.row]
            target = min(same_lane or plants, key=lambda p: p.col)
            game.parrots.append(Parrot(z.uid, z.row, z.rect.centerx, z.rect.centery, target.row, target.col))
            z.ability_used, z.action, z.action_time, z.ability_timer = True, "release", 0.45, 12
    elif z.kind == "cannon" and z.ability_timer <= 0 and z.x < GRID_X+GRID_W-60 and z.summon_count < 3:
        z.action, z.action_time = "fire", 0.7
    elif z.kind == "tombraiser" and not z.head_lost and z.ability_timer <= 0:
        choices = [(z.row, col) for col in range(3, COLS-1)
                   if (z.row, col) not in game.plants and (z.row, col) not in game.tombstones
                   and GRID_X+col*CELL_W < z.x-40]
        if choices and len(game.tombstones) < 6:
            row, col = game.rng.choice(choices)
            game.tombstones[row, col] = Tombstone(row, col)
            z.action, z.action_time = "power", 0.7
        z.ability_timer = 12


def update_parrots(game: Game, dt: float):
    owners = {z.uid: z for z in game.zombies if z.hp > 0}
    for bird in list(game.parrots):
        owner = owners.get(bird.owner_uid)
        if bird.hp <= 0 or owner is None:
            carried = bird.carried_plant
            if carried:
                cell = (carried.row, carried.col)
                if cell not in game.plants and cell not in game.tombstones:
                    game.plants[cell] = carried
                else:
                    game.sun += carried.spec.cost//2
            if owner:
                owner.ability_used, owner.ability_timer = False, 6
            game.parrots.remove(bird)
            continue
        bird.age += dt
        target = game.plants.get((bird.target_row, bird.target_col))
        if bird.returning:
            tx, ty = owner.rect.center
        elif target and target.action != "jump":
            tx, ty = target.rect.center
        else:
            bird.returning = True
            tx, ty = owner.rect.center
        distance = math.dist((bird.x, bird.y), (tx, ty))
        step = min(distance, 105*dt)
        if distance > 0:
            bird.x += (tx-bird.x)/distance*step
            bird.y += (ty-bird.y)/distance*step
        bird.row = max(0, min(ROWS-1, int((bird.y-GRID_Y)/CELL_H)))
        if distance <= max(10, step):
            if bird.returning:
                owner.ability_used, owner.ability_timer = False, 12
                game.parrots.remove(bird)
            elif target:
                bird.carrying, bird.carried_plant = target.kind, target
                game.plants.pop((target.row, target.col), None)
                bird.returning = True


def update_enemies(game: Game, dt: float):
    for z in list(game.zombies):
        game.update_zombie_damage(z)
        if z.hp <= 0:
            release_sun(game, z)
            game.sun += z.spec.reward
            game.zombies.remove(z)
            continue
        z.age += dt
        z.flash = max(0, z.flash-dt)
        action_dt = dt-min(dt, z.slow_timer)*0.5
        z.slow_timer = max(0, z.slow_timer-dt)
        z.ability_timer -= action_dt
        if z.air_duration:
            z.air_time = min(z.air_duration, z.air_time+dt)
            z.x = z.air_start_x+(z.air_target_x-z.air_start_x)*(z.air_time/z.air_duration)
            z.attacking = False
            if z.air_time >= z.air_duration:
                z.air_duration, z.air_time = 0, 0
                if z.kind == "prospector":
                    z.direction = 1
            continue
        if z.action:
            z.action_time -= action_dt
            z.animation_time += action_dt
            if z.action_time <= 0:
                perform_action(game, z)
            continue
        abilities(game, z, action_dt)
        if z.action or z.air_duration:
            z.animation_time = 0
            continue
        target = closest_plant(game, z)
        front_offset = 35 if z.kind == "barrel" and z.shield_hp > 0 else 0
        touching = bool(target and (target.rect.right >= z.x-5-front_offset if z.direction < 0 else target.rect.left <= z.rect.right+5))
        if touching != z.attacking:
            z.animation_time = 0
        z.attacking = touching
        if touching:
            z.animation_time += action_dt
            z.attack_timer -= action_dt
            if z.attack_timer <= 0:
                if z.kind == "gargantuar":
                    z.target_cell = (target.row, target.col)
                    z.action, z.action_time = "smash", 0.55
                    z.animation_time = 0
                else:
                    if z.kind == "explorer" and z.torch_lit:
                        target.hp = 0
                        game.combat_effects.append(CombatEffect("burn", [target.rect.center], duration=0.45))
                    else:
                        target.hp -= z.spec.damage
                    z.attack_timer = z.spec.attack_interval
                    if target.hp <= 0:
                        game.plants.pop((target.row, target.col), None)
        else:
            stationary = z.kind == "cannon" and z.summon_count < 3 and z.x <= GRID_X+GRID_W-120
            distance = 0 if stationary else z.move_speed*action_dt
            z.x += z.direction*distance
            z.walk_distance += distance
            z.animation_time = 0
        if z.direction < 0 and z.x < GRID_X-45:
            game.state, game.result = "result", "失败"
        elif z.direction > 0 and z.x > GRID_X+GRID_W+80:
            game.zombies.remove(z)
    update_parrots(game, dt)
