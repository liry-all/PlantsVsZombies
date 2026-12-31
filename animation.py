"""Playback of pre-baked character frames; no Android files needed at runtime."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

import pygame


@dataclass
class ZombieClip:
    frames: tuple[pygame.Surface, ...]
    anchor: tuple[int, int]
    stride: float
    duration: float


class ZombieAnimations:
    def __init__(self, root: Path):
        self.root = root
        self._clips: dict[tuple[str, tuple[int, int], str, str], ZombieClip | None] = {}

    def clip(self, kind: str, size: tuple[int, int], action: str, variant: str = "whole") -> ZombieClip | None:
        key = (kind, size, action, variant)
        if key in self._clips:
            return self._clips[key]
        self._clips[key] = None
        folder = self.root / f"zombie_{kind}"
        try:
            metadata = json.loads((folder / "animation.json").read_text(encoding="utf-8"))
            equipment = next((suffix for suffix in ("_damaged", "_heavy", "_bare", "_hump", "_tail", "_unlit", "_empty")
                              if variant.endswith(suffix)), "")
            info = metadata["clips"].get(action+equipment, metadata["clips"][action])
            width, height = metadata["frame_size"]
            columns, count = metadata["columns"], info["count"]
            if not (0 < width <= 512 and 0 < height <= 512 and 0 < count <= 300 and 0 < columns <= 16):
                return None
            if info["duration"] <= 0 or metadata["stride"] <= 0:
                return None
            suffix = "" if variant == "whole" else variant[5:] if variant.startswith("whole_") else f"_{variant}"
            sheet = pygame.image.load(str(folder / f"{action}{suffix}.png")).convert_alpha()
            if sheet.get_size() != (width*columns, height*math.ceil(count/columns)):
                return None
            reference_width, reference_height = metadata["reference_size"]
            scale = min(size[0]/reference_width, size[1]/reference_height)
            frame_size = (max(1, round(width*scale)), max(1, round(height*scale)))
            frames = tuple(pygame.transform.smoothscale(sheet.subsurface(
                pygame.Rect((index % columns)*width, (index // columns)*height, width, height)), frame_size)
                for index in range(count))
            anchor = tuple(round(value*scale) for value in metadata["anchor"])
            clip = ZombieClip(frames, anchor, metadata["stride"]*scale, info["duration"])
            self._clips[key] = clip
            return clip
        except (OSError, ValueError, KeyError, TypeError, ZeroDivisionError, pygame.error):
            # Keep the existing single-frame/fallback renderer available.
            return None

    def pose(self, kind: str, size: tuple[int, int], distance: float, elapsed: float,
             attacking: bool, phase: float = 0.0, variant: str = "whole",
             equipment: str = "", action: str = "", direction: int = -1):
        action = action or ("eat" if attacking else "walk")
        variant += equipment
        clip = self.clip(kind, size, action, variant)
        if clip is None and action not in ("walk", "eat"):
            action = "eat" if attacking else "walk"
            clip = self.clip(kind, size, action, variant)
        if clip is None:
            return None
        progress = elapsed/clip.duration if attacking or action not in ("walk", "run") else distance/clip.stride + phase
        index = int((progress % 1.0)*len(clip.frames))
        image, anchor = clip.frames[index], clip.anchor
        if direction > 0:
            image = pygame.transform.flip(image, True, False)
            anchor = (image.get_width()-anchor[0], anchor[1])
        return image, anchor

    def draw(self, target: pygame.Surface, kind: str, size: tuple[int, int],
             foot: tuple[int, int], distance: float, elapsed: float,
             attacking: bool, phase: float = 0.0, damage_stage: int = 0,
             equipment: str = "", action: str = "", direction: int = -1) -> bool:
        variant = ("whole", "no_arm", "headless")[damage_stage]
        pose = self.pose(kind, size, distance, elapsed, attacking, phase, variant, equipment, action, direction)
        if pose is None:
            return False
        image, anchor = pose
        target.blit(image, (foot[0]-anchor[0], foot[1]-anchor[1]))
        return True

    def detach(self, kind: str, size: tuple[int, int], foot: tuple[int, int],
               distance: float, elapsed: float, attacking: bool, phase: float, part: str,
               equipment: str = "", direction: int = -1):
        pose = self.pose(kind, size, distance, elapsed, attacking, phase, part, equipment, direction=direction)
        if pose is None:
            return None
        image, anchor = pose
        bounds = image.get_bounding_rect()
        if not bounds.width or not bounds.height:
            return None
        center = (foot[0]-anchor[0]+bounds.centerx, foot[1]-anchor[1]+bounds.centery)
        return image.subsurface(bounds).copy(), center
