"""Optional image assets exported from the supplied PvZ2 data directory.

The game remains playable when this directory is absent.  Images are loaded
only from converted PNG files; the original APK/RSB/SMF files are never read
at runtime.
"""

from __future__ import annotations

from pathlib import Path

import pygame

from animation import ZombieAnimations
from constants import PLANT_ORDER, ZOMBIES


def blit_rooted(target: pygame.Surface, image: pygame.Surface, rect: pygame.Rect, angle: float) -> pygame.Rect:
    """Rotate a sprite around its visible bottom center, keeping the root fixed."""
    bounds = image.get_bounding_rect(min_alpha=16)
    if not bounds.width or not bounds.height:
        return target.blit(image, rect)
    pivot = pygame.Vector2(bounds.midbottom)
    anchor = pygame.Vector2(rect.topleft) + pivot
    # Pygame's screen Y axis points down, hence the negative vector angle.
    offset = (pygame.Vector2(image.get_rect().center) - pivot).rotate(-angle)
    rotated = pygame.transform.rotozoom(image, angle, 1.0)
    destination = rotated.get_rect(center=(round(anchor.x + offset.x), round(anchor.y + offset.y)))
    return target.blit(rotated, destination)


class AssetBank:
    """Load only sprite-sized runtime images.

    The files exported by PopStudio under ``ATLASES`` are texture sheets.  A
    sheet contains many unrelated animation parts and must never be drawn as a
    plant or zombie.  Runtime assets therefore live in the separate
    ``assets/runtime`` directory and are rejected when they look like a sheet.
    """

    def __init__(self) -> None:
        project_assets = Path(__file__).resolve().parent / "assets"
        self.root = project_assets / "pvz2_extracted"
        runtime = project_assets / "runtime"
        self.zombie_animations = ZombieAnimations(runtime / "animations")
        self.paths = {
            "background": self.root / "backgrounds" / "egypt.rsb" / "ATLASES" / "DELAYLOAD_BACKGROUND_EGYPT_COMPRESSED_1200_00.PNG",
            # These paths are intentionally separate from ATLASES/*.PNG. An
            # atlas is a sheet of animation pieces, not a drawable character.
            # They become active only after a single frame has been cut out.
            "plant_sunflower": runtime / "plant_sunflower.png",
            "plant_peashooter": runtime / "plant_peashooter.png",
            "plant_wallnut": runtime / "plant_wallnut.png",
            "plant_cherry": runtime / "plant_cherry.png",
            "zombie_normal": runtime / "zombie_normal.png",
            "zombie_tank": runtime / "zombie_tank.png",
            "zombie_fast": runtime / "zombie_fast.png",
            # HUD images are also cropped from uicommon's atlas. They are
            # kept as individual files for the same reason as characters.
            "sun_icon": runtime / "sun_icon.png",
            "shovel_icon": runtime / "shovel_icon.png",
            "pause_icon": runtime / "pause_icon.png",
            "card_back": runtime / "card_back.png",
        }
        self.paths.update({f"plant_{kind}": runtime / f"plant_{kind}.png" for kind in PLANT_ORDER})
        self.paths.update({f"zombie_{kind}": runtime / f"zombie_{kind}.png" for kind in ZOMBIES})
        self.paths.update({kind: runtime / f"zombie_{kind}.png" for kind in ("parrot", "barrel_object", "bull_rider")})
        self.paths.update({f"equipment_{kind}": runtime / f"zombie_{kind}_equipment.png"
                           for kind in ("cone", "tank", "pharaoh", "camel")})
        self.paths.update({f"tombstone_{stage}": runtime / f"tombstone_{stage}.png" for stage in range(5)})
        self.paths.update({f"blink_{kind}": runtime / f"plant_{kind}_blink.png" for kind in PLANT_ORDER})
        self.paths["mine_unarmed"] = runtime / "plant_potatomine_unarmed.png"
        self._images: dict[str, pygame.Surface | None] = {}
        self._thumbs: dict[tuple[str, tuple[int, int]], pygame.Surface | None] = {}
        self._alpha_thumbs: dict[tuple[str, tuple[int, int], int], pygame.Surface | None] = {}
        self._backgrounds: dict[tuple[tuple[int, int], int], pygame.Surface | None] = {}
        self._blink_frames: dict[tuple[str, tuple[int, int], int], pygame.Surface] = {}

    @property
    def available(self) -> bool:
        return any(path.exists() for path in self.paths.values())

    @property
    def runtime_sprite_count(self) -> int:
        """Number of sprite-sized replacement images ready for gameplay."""
        return sum(self.load(f"plant_{kind}") is not None for kind in PLANT_ORDER) + sum(
            self.load(f"zombie_{kind}") is not None for kind in ZOMBIES)

    @property
    def ui_icon_count(self) -> int:
        """Number of cropped HUD icons ready for the interface."""
        return sum(self.load(key) is not None for key in ("sun_icon", "shovel_icon", "pause_icon", "card_back"))

    def load(self, key: str) -> pygame.Surface | None:
        if key not in self._images:
            path = self.paths.get(key)
            if path is None or not path.exists():
                self._images[key] = None
            else:
                try:
                    image = pygame.image.load(str(path)).convert_alpha()
                    # A mistakenly copied atlas used to make the whole sheet
                    # appear inside one grid cell.  Reject large sheets at the
                    # asset boundary so that the drawing code falls back to a
                    # clean placeholder instead.
                    if key != "background" and (image.get_width() > 512 or image.get_height() > 512):
                        self._images[key] = None
                    else:
                        self._images[key] = image
                except (pygame.error, OSError):
                    self._images[key] = None
        return self._images[key]

    def thumbnail(self, key: str, size: tuple[int, int]) -> pygame.Surface | None:
        cache_key = (key, size)
        if cache_key in self._thumbs:
            return self._thumbs[cache_key]
        source = self.load(key)
        if source is None:
            self._thumbs[cache_key] = None
            return None
        # Runtime files are already single frames. Keep their aspect ratio and
        # letterbox into the requested rectangle; never crop an atlas here.
        scale = min(size[0] / source.get_width(), size[1] / source.get_height())
        draw_size = (max(1, int(source.get_width() * scale)), max(1, int(source.get_height() * scale)))
        sprite = pygame.transform.smoothscale(source, draw_size)
        result = pygame.Surface(size, pygame.SRCALPHA)
        result.blit(sprite, ((size[0] - draw_size[0]) // 2, (size[1] - draw_size[1]) // 2))
        self._thumbs[cache_key] = result
        return result

    def plant_frame(self, kind: str, size: tuple[int, int], blink: float) -> pygame.Surface | None:
        opened = self.thumbnail(f"plant_{kind}", size)
        stage = round(max(0.0, min(1.0, blink)) * 4)
        if opened is None or stage == 0:
            return opened
        closed = self.thumbnail(f"blink_{kind}", size)
        if closed is None:
            return opened
        if stage == 4:
            return closed
        key = (kind, size, stage)
        if key not in self._blink_frames:
            # Blend matching full-body frames before root rotation, keeping
            # eye positions attached to the face without editing cached art.
            frame = opened.copy()
            overlay = closed.copy()
            overlay.set_alpha(round(stage * 255 / 4))
            frame.blit(overlay, (0, 0))
            self._blink_frames[key] = frame
        return self._blink_frames[key]

    def draw_thumbnail(self, target: pygame.Surface, key: str, rect: pygame.Rect, alpha: int = 255) -> bool:
        cache_key = (key, rect.size, alpha)
        image = self._alpha_thumbs.get(cache_key)
        if cache_key not in self._alpha_thumbs:
            image = self.thumbnail(key, rect.size)
            if image is not None and alpha != 255:
                image = image.copy()
                image.set_alpha(alpha)
            self._alpha_thumbs[cache_key] = image
        if image is None:
            return False
        target.blit(image, rect)
        return True

    def draw_background(self, target: pygame.Surface, rect: pygame.Rect, alpha: int = 48) -> bool:
        cache_key = (rect.size, alpha)
        scaled = self._backgrounds.get(cache_key)
        if cache_key not in self._backgrounds:
            image = self.load("background")
            if image is not None:
                scaled = pygame.transform.smoothscale(image, rect.size)
                scaled.set_alpha(alpha)
            self._backgrounds[cache_key] = scaled
        if scaled is None:
            return False
        target.blit(scaled, rect.topleft)
        return True
