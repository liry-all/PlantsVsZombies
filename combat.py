"""Plant abilities and projectiles, independent of menu and HUD layout."""
from __future__ import annotations

import math
from typing import TYPE_CHECKING

import pygame

from constants import CELL_H, CELL_W, COLS, GRID_X, GRID_Y, GRID_W, ROWS
from models import CombatEffect, Explosion, Plant, Projectile, Sun, Tombstone, Zombie
from enemies import receive_damage

if TYPE_CHECKING:
    from game import Game


def damage(zombie: Zombie, amount: int, slow: float = 0, source="area", direction=1) -> None:
    receive_damage(zombie, amount, slow, source, direction)


def hit(target, amount, slow=0, source="area", direction=1):
    if isinstance(target, Zombie):
        damage(target, amount, slow, source, direction)
    elif target.hp > 0:
        target.hp -= amount
        if isinstance(target, Tombstone):
            target.flash = 0.16


def predicted_speed(target):
    if not isinstance(target, Zombie):
        return 0
    return 0 if target.attacking or target.action or target.air_duration else -target.direction*target.move_speed*(0.5 if target.slow_timer > 0 else 1)


def cleanup_tombs(game):
    game.tombstones = {cell: tomb for cell, tomb in game.tombstones.items() if tomb.hp > 0}


def forward_targets(game: Game, plant: Plant, rows=None):
    rows = (plant.row,) if rows is None else rows
    return sorted((z for z in game.zombies+game.parrots if z.hp > 0 and z.row in rows
                   and z.rect.right >= plant.rect.right and z.x <= GRID_X+GRID_W+60),
                  key=lambda z: z.x)


def fire_pea(game: Game, plant: Plant, row: int, direction: int = 1):
    icy = plant.spec.mechanic == "ice"
    fire = plant.spec.mechanic == "firepea"
    game.projectiles.append(Projectile(
        row, plant.rect.right, GRID_Y+row*CELL_H+46, plant.spec.damage,
        kind="ice" if icy else "firepea" if fire else "reverse_pea" if direction < 0 else "pea",
        color=(140, 225, 255) if icy else (255, 120, 45) if fire else (150, 235, 95),
        slow_duration=plant.spec.slow_duration, direction=direction))
    plant.attack_flash = 0.2


def bomb(game: Game, plant: Plant):
    radius = plant.spec.splash
    left, right = max(0, plant.col-radius), min(COLS, plant.col+radius+1)
    top, bottom = max(0, plant.row-radius), min(ROWS, plant.row+radius+1)
    blast = pygame.Rect(GRID_X+left*CELL_W, GRID_Y+top*CELL_H,
                        (right-left)*CELL_W, (bottom-top)*CELL_H)
    for zombie in game.zombies+game.parrots:
        if top <= zombie.row < bottom and blast.left <= zombie.rect.centerx < blast.right:
            hit(zombie, plant.spec.damage)
    for cell, tomb in list(game.tombstones.items()):
        if blast.colliderect(tomb.rect):
            hit(tomb, plant.spec.damage)
            if tomb.hp <= 0:
                game.tombstones.pop(cell, None)
    game.explosions.append(Explosion(blast))
    game.plants.pop((plant.row, plant.col), None)


def update_plants(game: Game, dt: float):
    for plant in list(game.plants.values()):
        plant.age += dt
        plant.timer -= dt
        plant.attack_flash = max(0.0, plant.attack_flash-dt)
        spec, mechanic = plant.spec, plant.spec.mechanic
        if plant.burst_remaining:
            plant.burst_timer -= dt
            if plant.burst_timer <= 0:
                fire_pea(game, plant, plant.row)
                plant.burst_remaining -= 1
                plant.burst_timer = 0.16
        if mechanic == "sun":
            if plant.timer <= -spec.produce_interval:
                game.suns.append(Sun(plant.rect.centerx, plant.rect.bottom-5, target_y=plant.rect.bottom+24))
                plant.timer = 0
        elif mechanic == "bomb":
            if plant.age >= 1:
                bomb(game, plant)
        elif mechanic == "squash" and plant.action == "jump":
            plant.action_time += dt
            if plant.action_time >= 0.65:
                for z in game.zombies:
                    if z.row == plant.row and not z.air_duration and abs(z.rect.centerx-plant.target_x) <= 80:
                        damage(z, spec.damage, source="squash")
                rect = pygame.Rect(plant.target_x-80, GRID_Y+plant.row*CELL_H, 160, CELL_H)
                game.explosions.append(Explosion(rect, duration=0.35))
                game.plants.pop((plant.row, plant.col), None)
        elif plant.timer <= 0:
            targets = []
            if mechanic in ("pea", "ice", "firepea", "double", "three"):
                rows = range(max(0, plant.row-1), min(ROWS, plant.row+2)) if mechanic == "three" else (plant.row,)
                tomb_ahead = any(t.row in rows and t.rect.left >= plant.rect.right for t in game.tombstones.values())
                if forward_targets(game, plant, rows) or tomb_ahead:
                    for row in rows:
                        fire_pea(game, plant, row)
                    if mechanic == "double":
                        plant.burst_remaining, plant.burst_timer = 1, 0.16
                    plant.timer = spec.shoot_interval
            elif mechanic == "split":
                ahead = forward_targets(game, plant)
                behind = [z for z in game.zombies if z.hp > 0 and z.row == plant.row
                          and z.rect.centerx < plant.rect.left]
                if ahead or behind:
                    if ahead:
                        fire_pea(game, plant, plant.row)
                    if behind:
                        fire_pea(game, plant, plant.row, direction=-1)
                    plant.timer = spec.shoot_interval
            elif mechanic == "star":
                star_rows = range(max(0, plant.row-2), min(ROWS, plant.row+3))
                if forward_targets(game, plant, star_rows):
                    for row in star_rows:
                        fire_pea(game, plant, row)
                    plant.timer = spec.shoot_interval
            elif mechanic == "gatling":
                if forward_targets(game, plant):
                    fire_pea(game, plant, plant.row)
                    plant.burst_remaining, plant.burst_timer = 2, 0.14
                    plant.timer = spec.shoot_interval
            elif mechanic in ("lob", "melon", "winter"):
                targets = forward_targets(game, plant)
                if targets:
                    target = targets[0]
                    travel = 0.85
                    speed = predicted_speed(target)
                    colors = {"lob": (145, 215, 80), "melon": (55, 160, 65), "winter": (130, 215, 250)}
                    game.projectiles.append(Projectile(
                        plant.row, plant.rect.centerx, plant.rect.top+12, spec.damage,
                        splash=spec.splash, color=colors[mechanic], kind=mechanic,
                        duration=travel, target_x=target.rect.centerx-speed*travel,
                        target_y=target.rect.centery, target_uid=target.uid,
                        slow_duration=spec.slow_duration))
                    plant.attack_flash, plant.timer = 0.3, spec.shoot_interval
            elif mechanic == "boomerang":
                if forward_targets(game, plant):
                    game.projectiles.append(Projectile(plant.row, plant.rect.right, plant.rect.centery,
                                                       spec.damage, kind="boomerang", color=(210, 155, 240)))
                    plant.attack_flash, plant.timer = 0.25, spec.shoot_interval
            elif mechanic == "spikes":
                targets = [z for z in game.zombies if z.hp > 0 and z.row == plant.row
                           and not z.air_duration and plant.rect.left-10 <= z.rect.centerx <= plant.rect.right+10]
                for z in targets:
                    damage(z, spec.damage, source="spikes")
                if targets:
                    plant.attack_flash, plant.timer = 0.22, spec.shoot_interval
                    game.combat_effects.append(CombatEffect("spikes", [plant.rect.midbottom]))
            elif mechanic == "mine" and plant.age >= spec.arming_time:
                targets = [z for z in game.zombies if z.hp > 0 and z.row == plant.row
                           and not z.air_duration and plant.rect.inflate(16, 0).colliderect(z.rect)]
                if targets:
                    for z in game.zombies:
                        if z.row == plant.row and abs(z.rect.centerx-plant.rect.centerx) <= CELL_W*0.85:
                            damage(z, spec.damage, source="mine")
                    game.explosions.append(Explosion(pygame.Rect(plant.rect.centerx-85,
                                                                  GRID_Y+plant.row*CELL_H, 170, CELL_H)))
                    game.plants.pop((plant.row, plant.col), None)
            elif mechanic == "punch":
                targets = [z for z in game.zombies if z.hp > 0 and z.row == plant.row
                           and not z.air_duration and -75 <= z.rect.centerx-plant.rect.centerx <= 145]
                if targets:
                    target = min(targets, key=lambda z: abs(z.rect.centerx-plant.rect.centerx))
                    damage(target, spec.damage, source="punch")
                    game.combat_effects.append(CombatEffect("punch", [plant.rect.center, target.rect.center], duration=0.18))
                    plant.attack_flash, plant.timer = 0.18, spec.shoot_interval
            elif mechanic == "fire":
                rows = range(max(0, plant.row-1), min(ROWS, plant.row+2))
                left, right = plant.rect.centerx, plant.rect.centerx+CELL_W*2
                targets = [z for z in game.zombies+game.parrots if z.hp > 0 and z.row in rows
                           and z.rect.right >= left and z.rect.left <= right]
                if targets:
                    for z in targets:
                        hit(z, spec.damage)
                    top, bottom = GRID_Y+min(rows)*CELL_H, GRID_Y+(max(rows)+1)*CELL_H
                    game.combat_effects.append(CombatEffect("fire", [(left, top), (min(right, GRID_X+GRID_W), bottom)], duration=0.4))
                    plant.attack_flash, plant.timer = 0.35, spec.shoot_interval
            elif mechanic == "fume":
                targets = [z for z in game.zombies+game.parrots if z.hp > 0 and abs(z.row-plant.row) <= 1
                           and plant.rect.left-20 <= z.rect.centerx <= plant.rect.right+CELL_W*1.4]
                if targets:
                    for z in targets:
                        hit(z, spec.damage)
                    game.combat_effects.append(CombatEffect("fume", [plant.rect.center], duration=0.35))
                    plant.attack_flash, plant.timer = 0.25, spec.shoot_interval
            elif mechanic == "rowbeam":
                targets = [z for z in game.zombies+game.parrots if z.hp > 0 and z.row == plant.row]
                if targets:
                    for z in targets:
                        hit(z, spec.damage)
                    game.combat_effects.append(CombatEffect("fire", [(plant.rect.left, plant.rect.top),
                                                                       (GRID_X+GRID_W, plant.rect.bottom)], duration=0.28))
                    plant.attack_flash, plant.timer = 0.3, spec.shoot_interval
            elif mechanic == "rowbomb":
                targets = [z for z in game.zombies+game.parrots if z.hp > 0 and z.row == plant.row]
                if targets:
                    for z in targets:
                        hit(z, spec.damage)
                    blast = pygame.Rect(GRID_X, GRID_Y+plant.row*CELL_H, GRID_W, CELL_H)
                    game.explosions.append(Explosion(blast, duration=0.55))
                    game.plants.pop((plant.row, plant.col), None)
            elif mechanic == "slowrow":
                targets = [z for z in game.zombies+game.parrots if z.hp > 0 and z.row == plant.row]
                if targets:
                    for z in targets:
                        hit(z, spec.damage, spec.slow_duration)
                    game.combat_effects.append(CombatEffect("ice_splash", [(GRID_X+GRID_W//2, GRID_Y+plant.row*CELL_H+CELL_H//2)], duration=0.45))
                    plant.timer = spec.shoot_interval or 5.0
            elif mechanic == "gravebuster":
                tombs = [t for t in game.tombstones.values() if t.row == plant.row]
                if tombs:
                    target = min(tombs, key=lambda t: abs(t.col-plant.col))
                    target.hp = 0
                    cleanup_tombs(game)
                    game.explosions.append(Explosion(target.rect, duration=0.3))
                    game.plants.pop((plant.row, plant.col), None)
            elif mechanic == "lightning":
                targets = forward_targets(game, plant, range(max(0, plant.row-1), min(ROWS, plant.row+2)))
                if targets:
                    first = min(targets, key=lambda z: math.dist(plant.rect.center, z.rect.center))
                    chain = [first]
                    for _ in range(2):
                        last = chain[-1]
                        nearby = [z for z in game.zombies+game.parrots if z.hp > 0 and z not in chain
                                  and abs(z.row-last.row) <= 1 and math.dist(z.rect.center, last.rect.center) <= CELL_W*1.8]
                        if not nearby:
                            break
                        chain.append(min(nearby, key=lambda z: math.dist(z.rect.center, last.rect.center)))
                    for z in chain:
                        hit(z, spec.damage)
                    game.combat_effects.append(CombatEffect("lightning", [plant.rect.center]+[z.rect.center for z in chain]))
                    plant.attack_flash, plant.timer = 0.25, spec.shoot_interval
            elif mechanic == "squash":
                targets = [z for z in game.zombies if z.hp > 0 and z.row == plant.row
                           and not z.air_duration and abs(z.rect.centerx-plant.rect.centerx) <= CELL_W*1.5]
                if targets:
                    target = min(targets, key=lambda z: abs(z.rect.centerx-plant.rect.centerx))
                    speed = predicted_speed(target)
                    plant.action, plant.action_time = "jump", 0
                    plant.target_x = target.rect.centerx-speed*0.65


def land_projectile(game: Game, projectile: Projectile):
    targets = game.zombies+game.parrots+list(game.tombstones.values())
    candidates = [z for z in targets if z.hp > 0 and z.row == projectile.row
                  and abs(z.rect.centerx-projectile.target_x) <= 55]
    primary = next((z for z in candidates if z.uid == projectile.target_uid), None)
    if primary is None and candidates:
        primary = min(candidates, key=lambda z: abs(z.rect.centerx-projectile.target_x))
    if primary:
        hit(primary, projectile.damage, projectile.slow_duration, source="lob")
    if projectile.splash:
        for z in targets:
            if z is not primary and z.hp > 0 and abs(z.row-projectile.row) <= 1 and abs(z.rect.centerx-projectile.target_x) <= CELL_W*1.15:
                hit(z, projectile.damage//2, projectile.slow_duration)
    cleanup_tombs(game)
    game.combat_effects.append(CombatEffect("ice_splash" if projectile.slow_duration else "splash",
                                           [(projectile.target_x, projectile.target_y)], duration=0.35))


def update_projectiles(game: Game, dt: float):
    for projectile in list(game.projectiles):
        projectile.age += dt
        if projectile.kind in ("lob", "melon", "winter"):
            t = min(1.0, projectile.age/projectile.duration)
            projectile.x = projectile.start_x+(projectile.target_x-projectile.start_x)*t
            projectile.y = projectile.start_y+(projectile.target_y-projectile.start_y)*t-math.sin(t*math.pi)*125
            if t >= 1:
                land_projectile(game, projectile)
                game.projectiles.remove(projectile)
            continue
        old_x = projectile.x
        direction = -1 if projectile.returning else projectile.direction
        projectile.x += projectile.speed*dt*direction
        limit = GRID_X+GRID_W+45
        if projectile.kind == "boomerang":
            projectile.x = max(projectile.start_x, projectile.x) if projectile.returning else min(limit, projectile.x)
        # Sweep actual elevated rectangles so flying units can be intercepted,
        # without allowing ground-level peas to hit high airborne imps.
        hits = []
        for target in game.zombies+game.parrots+list(game.tombstones.values()):
            rect = target.hit_rect if isinstance(target, Zombie) else target.rect
            if (target.hp > 0 and target.row == projectile.row and target.uid not in projectile.hit_ids
                    and rect.top-8 <= projectile.y <= rect.bottom+8
                    and min(old_x, projectile.x)-8 <= rect.right
                    and max(old_x, projectile.x)+8 >= rect.left):
                hits.append((target, rect))
        hits.sort(key=lambda pair: pair[1].left if direction > 0 else -pair[1].right)
        if projectile.kind == "boomerang":
            for target, _ in hits:
                hit(target, projectile.damage, source="boomerang", direction=direction)
                projectile.hit_ids.add(target.uid)
            if not projectile.returning and projectile.x >= limit:
                projectile.returning = True
                projectile.hit_ids.clear()
            elif projectile.returning and projectile.x <= projectile.start_x:
                game.projectiles.remove(projectile)
        elif hits:
            primary = hits[0][0]
            hit(primary, projectile.damage, projectile.slow_duration, projectile.kind, direction)
            if projectile.splash:
                for z in game.zombies+game.parrots:
                    if z is not primary and abs(z.row-primary.row) <= 1 and abs(z.rect.centerx-primary.rect.centerx) < CELL_W*1.2:
                        hit(z, projectile.damage//2, projectile.slow_duration)
            game.projectiles.remove(projectile)
        elif projectile.x > limit+80 or projectile.x < GRID_X-80 or projectile.age > 10:
            game.projectiles.remove(projectile)
    cleanup_tombs(game)
