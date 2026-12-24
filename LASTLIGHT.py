import pygame
import random
import math 
import json
from PIL import Image

from pygame._sdl2.video import Window

pygame.init()

# ---------- Window ----------
WIDTH = 1366
HEIGHT = 768

screen = pygame.display.set_mode(
    (WIDTH, HEIGHT),
    pygame.SCALED | pygame.RESIZABLE,
    vsync=1
)
pygame.display.toggle_fullscreen()   # start in fullscreen

pygame.display.set_caption("LASTLIGHT")
clock = pygame.time.Clock()
font = pygame.font.SysFont("arial", 28)
big_font = pygame.font.SysFont("arial", 70)

day_title_font = pygame.font.SysFont("arial", 25, bold=True)
day_small_font = pygame.font.SysFont("arial", 13)

# ---------- LASTLIGHT Static Startup Image ----------
loading_image = pygame.image.load("images/loading_screen.png").convert()
loading_image = pygame.transform.smoothscale(loading_image, (WIDTH, HEIGHT))

screen.blit(loading_image, (0, 0))
pygame.display.flip()

def load_gif_frames(path, height):
    gif = Image.open(path)
    frames = []
    for i in range(gif.n_frames):
        gif.seek(i)
        frame = gif.convert("RGBA")
        img = pygame.image.frombytes(frame.tobytes(), frame.size, "RGBA").convert_alpha()
        width = int(img.get_width() * height / img.get_height())
        img = pygame.transform.smoothscale(img, (width, height))
        frames.append(img)
    return frames

# ---------- World (much bigger than the window) ----------
WORLD_W = 2700
WORLD_H = 1800

# ---------- Settings (speeds are pixels per second) ----------
PLAYER_SPEED = 450
ZOMBIE_SPEED = 300
CHASE_RANGE = 450        # zombies only chase you when you are this close
DAY_LENGTH = 10          # seconds per day
SIZE = 40
# loader function


# ---------- Sprite Sheet Loader ----------

def load_sprite_frames(sheet, frame_boxes, target_height):
    """
    Extract individual character frames from a sprite sheet.

    frame_boxes contains the x, y, width and height
    of each individual character image.
    """

    frames = []

    for x, y, width, height in frame_boxes:

        # Extract one character from the sprite sheet.
        frame = sheet.subsurface(
            (x, y, width, height)
        ).copy()

        # Maintain the original proportions.
        new_width = int(
            frame.get_width() * target_height / frame.get_height()
        )

        # Resize the character for the game.
        frame = pygame.transform.smoothscale(
            frame,
            (new_width, target_height)
        )

        frames.append(frame)

    return frames

# ---------- Images ----------
PLAYER_SIZE = 64
ZOMBIE_SIZE = 72

player_img = pygame.image.load("images/player.png").convert_alpha()
player_img = pygame.transform.scale(player_img, (PLAYER_SIZE, PLAYER_SIZE))


PLAYER_HEIGHT = 100

# Keep the original collision dimensions.
PLAYER_W = 40
PLAYER_H = PLAYER_HEIGHT

# Load the new transparent character sprite sheet.
player_sheet = pygame.image.load(
    "images/player_spritesheet.png"
).convert_alpha()

# Front-facing walking frames (moving down).
front_frames = load_sprite_frames(
    player_sheet,
    [
        (41, 234, 108, 165),
        (176, 239, 109, 160),
        (313, 238, 105, 161)
    ],
    PLAYER_HEIGHT
)

# Back-facing walking frames (moving up).
back_frames = load_sprite_frames(
    player_sheet,
    [
        (452, 237, 101, 171),
        (585, 238, 99, 171),
        (708, 239, 101, 169)
    ],
    PLAYER_HEIGHT
)

# Side-facing walking frames (moving horizontally).
side_frames = load_sprite_frames(
    player_sheet,
    [
        (875, 232, 99, 165),
        (988, 235, 102, 165),
        (1100, 239, 97, 165)
    ],
    PLAYER_HEIGHT
)

# Keep all movement animations together.
player_animations = {
    "down": front_frames,
    "up": back_frames,
    "left": side_frames,
    "right": side_frames
}

# Initial animation direction.
player_direction = "down"
player_frame = 0.0
player_animation_speed = 8

# How many pixels the character bounces while walking in each direction
bounce_height = {"up": 0, "down": 5, "left": 5, "right": 5}

# ---------- Zombie sprite sheet ----------
ZOMBIE_HEIGHT = 95
ZOMBIE_ANIM_SPEED = 7      # walking animation speed
ZOMBIE_RUN_SPEED = 12      # running animation speed (when chasing)

zombie_sheet = pygame.image.load("images/zombie_spritesheet.png").convert_alpha()

# y position and height of each animation row on the sheet
zombie_rows = {
    "down_walk": (11, 93),
    "down_run": (110, 84),
    "up_walk": (196, 97),
    "up_run": (295, 91),
    "left_walk": (388, 85),
    "left_run": (476, 83),
    "right_walk": (562, 88),
    "right_run": (655, 85)
}

# x position and width of the 7 frame columns (the same for every row)
zombie_cols = [(144, 73), (266, 79), (387, 78), (507, 87), (624, 89), (752, 90), (883, 81)]


def load_zombie_row(row_name):
    y, h = zombie_rows[row_name]
    frames = []
    for x, w in zombie_cols:
        # Cut out one frame (with a tiny margin so nothing is clipped)
        cell = zombie_sheet.subsurface((x - 3, y - 1, w + 6, h + 2)).copy()

        # Trim away the empty space so only the zombie is left
        cell = cell.subsurface(cell.get_bounding_rect()).copy()

        # Resize every frame by the same amount so the size never jumps
        scale = ZOMBIE_HEIGHT / 97
        new_size = (int(cell.get_width() * scale), int(cell.get_height() * scale))
        frames.append(pygame.transform.smoothscale(cell, new_size))
    return frames


zombie_walk = {
    "down": load_zombie_row("down_walk"),
    "up": load_zombie_row("up_walk"),
    "left": load_zombie_row("left_walk"),
    "right": load_zombie_row("right_walk")
}

zombie_run = {
    "down": load_zombie_row("down_run"),
    "up": load_zombie_row("up_run"),
    "left": load_zombie_row("left_run"),
    "right": load_zombie_row("right_run")
}

# ---------- Zombie Hitbox ----------
def get_zombie_hitbox(z):
    frames = zombie_run[z[7]] if ((player_x - z[0]) ** 2 + (player_y - z[1]) ** 2) ** 0.5 < CHASE_RANGE else zombie_walk[z[7]]

    img = frames[int(z[8]) % len(frames)]

    hitbox = pygame.Rect(
        int(z[0] + SIZE // 2 - img.get_width() // 2),
        int(z[1] + SIZE - img.get_height()),
        img.get_width(),
        img.get_height()
    )

    return hitbox


zombie_img = pygame.image.load("images/zombie.png").convert_alpha()
zombie_img = pygame.transform.scale(zombie_img, (ZOMBIE_SIZE, ZOMBIE_SIZE))

background = pygame.image.load("images/background.png").convert()
background = pygame.transform.scale(background, (WORLD_W, WORLD_H))

logo = pygame.image.load("images/logo.png").convert_alpha()
logo_w = 600
logo_h = int(logo.get_height() * logo_w / logo.get_width())
logo = pygame.transform.smoothscale(logo, (logo_w, logo_h))

tagline = pygame.image.load("images/tagline.png").convert_alpha()
tagline = tagline.subsurface((10, 195, 2150, 320)).copy()
tagline_w = 560
tagline_h = int(tagline.get_height() * tagline_w / tagline.get_width())
tagline = pygame.transform.smoothscale(tagline, (tagline_w, tagline_h))

buttons_sheet = pygame.image.load("images/buttons.png").convert_alpha()
BTN_W = 300

start_img = buttons_sheet.subsurface((508, 34, 1159, 346)).copy()
quit_img = buttons_sheet.subsurface((508, 402, 1159, 322)).copy()

start_img = pygame.transform.smoothscale(start_img, (BTN_W, int(start_img.get_height() * BTN_W / start_img.get_width())))
quit_img = pygame.transform.smoothscale(quit_img, (BTN_W, int(quit_img.get_height() * BTN_W / quit_img.get_width())))

info_sheet = pygame.image.load("images/info.png").convert_alpha()

controls_img = info_sheet.subsurface((40, 118, 2105, 260)).copy()
credit_img = info_sheet.subsurface((495, 405, 1160, 215)).copy()

controls_img = pygame.transform.smoothscale(controls_img, (440, int(controls_img.get_height() * 440 / controls_img.get_width())))
credit_img = pygame.transform.smoothscale(credit_img, (230, int(credit_img.get_height() * 230 / credit_img.get_width())))

# Brighter red versions for when the mouse is over a button
start_hover = start_img.copy()
start_hover.fill((60, 20, 20), special_flags=pygame.BLEND_RGB_ADD)
quit_hover = quit_img.copy()
quit_hover.fill((60, 20, 20), special_flags=pygame.BLEND_RGB_ADD)

menu_frames = load_gif_frames("images/menu_bg.gif", HEIGHT)

ICON = 36
heart_icon = pygame.transform.smoothscale(pygame.image.load("images/heart.png").convert_alpha(), (ICON, ICON))
food_icon = pygame.transform.smoothscale(pygame.image.load("images/food.png").convert_alpha(), (ICON, ICON))
water_icon = pygame.transform.smoothscale(pygame.image.load("images/water.png").convert_alpha(), (ICON, ICON))
medkit_icon = pygame.transform.smoothscale(pygame.image.load("images/medkit.png").convert_alpha(), (ICON, ICON))

ammo_icon = pygame.transform.smoothscale(pygame.image.load("images/ammo.png").convert_alpha(), (ICON, ICON))

item_icons = {"food": food_icon, "water": water_icon, "medkit": medkit_icon, "ammo": ammo_icon}

# You Lost screen, fitted to the window without stretching
lost_img = pygame.image.load("images/you_lost.png").convert_alpha()
lost_img = pygame.transform.smoothscale(lost_img, lost_img.get_rect().fit(screen.get_rect()).size)

def load_skin(path):
    try:
        return pygame.image.load(path).convert_alpha()
    except FileNotFoundError:
        return None


obstacle_skins = {
    "crate": load_skin("images/obstacle_crate.png"),
    "wrecked_car": load_skin("images/obstacle_wrecked_car.png"),
    "wall": load_skin("images/obstacle_wall.png"),
    "pillar": load_skin("images/obstacle_pillar.png")
}

ATTACK_RANGE = 90        # how close a zombie must be to get hit
ATTACK_COOLDOWN = 0.5    # seconds between attacks
ZOMBIE_HP = 3            # hits needed to kill a zombie
FLAME_LENGTH = 170       # how far the flame reaches
FLAME_HEIGHT = 80        # how wide it is at the far end
FLAME_DAMAGE = 2.0       # damage per second (zombies have 3 hp)
FUEL_DRAIN = 25          # fuel used per second
FUEL_REGEN = 8           # fuel regained per second
# ---------- Player ----------
player_x = WORLD_W / 2
player_y = WORLD_H / 2
health = 100
hunger = 100
thirst = 100

# ---------- Weapon Shop ----------
coins = 0

weapons = {
    "Pistol": {
        "price": 0,
        "damage": 1,
        "ammo": 60,
        "magazine": 12,
        "fire_rate": 0.35,
        "pellets": 1,
        "spread": 0,
        "range": 650,
        "reload_time": 1.2
    },

    "Shotgun": {
        "price": 150,
        "damage": 1,
        "ammo": 24,
        "magazine": 6,
        "fire_rate": 0.8,
        "pellets": 6,
        "spread": 12,
        "range": 350,
        "reload_time": 1.8
    },

    "Assault Rifle": {
        "price": 300,
        "damage": 1,
        "ammo": 120,
        "magazine": 30,
        "fire_rate": 0.10,
        "pellets": 1,
        "spread": 3,
        "range": 700,
        "reload_time": 1.6
    },

    "Sniper Rifle": {
        "price": 450,
        "damage": 3,
        "ammo": 15,
        "magazine": 5,
        "fire_rate": 1.2,
        "pellets": 1,
        "spread": 0,
        "range": 1100,
        "reload_time": 2.2
    }
}

owned_weapons = ["Pistol"]
equipped_weapon = "Pistol"

SAVE_FILE = "save.json"

def save_game():
    data = {"coins": coins, "owned_weapons": owned_weapons, "equipped_weapon": equipped_weapon}
    with open(SAVE_FILE, "w") as f:
        json.dump(data, f)

# Load the last save, if there is one
try:
    with open(SAVE_FILE) as f:
        data = json.load(f)
    coins = data["coins"]
    owned_weapons = data["owned_weapons"]
    equipped_weapon = data["equipped_weapon"]
except (FileNotFoundError, ValueError, KeyError):
    pass   # first run or damaged file: keep the defaults

# ---------- Weapon Ammunition ----------
weapon_ammo = {}

for weapon_name, weapon_data in weapons.items():
    total_ammo = weapon_data["ammo"]
    magazine_size = weapon_data["magazine"]

    weapon_ammo[weapon_name] = {
        "magazine": min(total_ammo, magazine_size),
        "reserve": max(0, total_ammo - magazine_size)
    }

gun_cooldown = 0
reload_timer = 0
is_reloading = False


# ---------- Weapon Muzzle Flash Images ----------
weapon_flash_images = {
    "Pistol": pygame.transform.smoothscale(
        pygame.image.load("images/effects/pistol_flash.png").convert_alpha(),
        (65, 65)
    ),

    "Assault Rifle": pygame.transform.smoothscale(
        pygame.image.load("images/effects/assault_flash.png").convert_alpha(),
        (75, 75)
    ),

    "Shotgun": pygame.transform.smoothscale(
        pygame.image.load("images/effects/shotgun_flash.png").convert_alpha(),
        (85, 85)
    ),

    "Sniper Rifle": pygame.transform.smoothscale(
        pygame.image.load("images/effects/sniper_flash.png").convert_alpha(),
        (90, 90)
    )
}

muzzle_flash = None

# ---------- Game state ----------
day = 1
day_timer = 0
spawn_timer = 0
game_over = False
won = False
state = "menu"          # "menu" or "playing"
attack_timer = 0
flame_fuel = 100.0
flame_locked = False
flaming = False
player_frame = 0.0
player_facing_left = False

# ---------- Zombies and items and obstacles ----------
zombies = []     # each zombie is [x, y]
items = []       # each item is {"rect": Rect, "type": "food"}

obstacles = []
obstacle_kinds = []
obstacle_images = []

# kind: (min width, max width, min height, max height)
OBSTACLE_TYPES = {
    "crate": (40, 70, 40, 70),
    "wrecked_car": (110, 150, 55, 75),
    "wall": (130, 200, 30, 45),
    "pillar": (30, 45, 100, 160)
}

OBSTACLE_COLORS = {
    "crate": (120, 90, 50),
    "wrecked_car": (85, 55, 50),
    "wall": (95, 95, 100),
    "pillar": (110, 110, 105)
}

def blocked(x, y, w=SIZE, h=SIZE):
    rect = pygame.Rect(int(x), int(y), w, h)
    return rect.collidelist(obstacles) != -1

def spawn_obstacles():
    obstacles.clear()
    obstacle_kinds.clear()
    obstacle_images.clear()
    start_area = pygame.Rect(WORLD_W // 2 - 250, WORLD_H // 2 - 250, 500, 500)
    tries = 0
    while len(obstacles) < 22 and tries < 5000:
        tries += 1
        kind = random.choice(list(OBSTACLE_TYPES.keys()))
        min_w, max_w, min_h, max_h = OBSTACLE_TYPES[kind]
        w = random.randint(min_w, max_w)
        h = random.randint(min_h, max_h)
        rect = pygame.Rect(random.randint(0, WORLD_W - w), random.randint(0, WORLD_H - h), w, h)
        if rect.colliderect(start_area):
            continue
        if rect.inflate(160, 160).collidelist(obstacles) != -1:
            continue
        obstacles.append(rect)
        obstacle_kinds.append(kind)
        skin = obstacle_skins[kind]
        if skin is not None:
            skin = pygame.transform.smoothscale(skin, (w, h))
        obstacle_images.append(skin)

def make_zombie(x, y):
    # [x, y, hp, dir_x, dir_y, wander_timer, speed_multiplier, facing, anim_frame]
    return [x, y, ZOMBIE_HP, 0, 0, random.uniform(0.5, 3), random.uniform(0.7, 1.2), "down", random.uniform(0, 3)]

def spawn_zombies():
    zombies.clear()
    while len(zombies) < 14:
        x = random.randint(0, WORLD_W - SIZE)
        y = random.randint(0, WORLD_H - SIZE)
        # Keep zombies away from where the player starts
        if (abs(x - WORLD_W / 2) > 500 or abs(y - WORLD_H / 2) > 400) and not blocked(x, y):
            zombies.append(make_zombie(x, y))


def spawn_item():
    kind = random.choice(["food", "water", "medkit", "ammo"])
    while True:
        rect = pygame.Rect(random.randint(0, WORLD_W - ICON), random.randint(0, WORLD_H - ICON), ICON, ICON)
        if rect.collidelist(obstacles) == -1:
            break
    items.append({"rect": rect, "type": kind})

# ---------- Initial World Setup ----------
spawn_obstacles()
spawn_zombies()

for i in range(20):
    spawn_item()


def draw_bar(x, y, value, color, label):
    pygame.draw.rect(screen, (50, 50, 50), (x, y, 200, 25))
    pygame.draw.rect(screen, color, (x, y, max(0, value) * 2, 25))
    text = font.render(f"{label}: {int(value)}", True, (230, 230, 230))
    screen.blit(text, (x + 210, y - 3))


# ---------- Gun Shooting ----------

# ---------- Gun Shooting ----------
def shoot_weapon():
    global gun_cooldown, coins, muzzle_flash

    weapon = weapons[equipped_weapon]
    ammo = weapon_ammo[equipped_weapon]

    if gun_cooldown > 0 or is_reloading:
        return

    if ammo["magazine"] <= 0:
        return

    # Aim in the direction the player is facing
    directions = {
        "up": (0, -1),
        "down": (0, 1),
        "left": (-1, 0),
        "right": (1, 0)
    }

    dx, dy = directions[player_direction]
    angle = math.atan2(dy, dx)

    # Player center
    start_x = player_x + PLAYER_W / 2
    start_y = player_y + PLAYER_H / 2

    # ---------- Aim Assist ----------
    facing = angle
    nearest = weapon["range"]

    for z in zombies:
        zx = z[0] + SIZE / 2
        zy = z[1] + SIZE / 2
        target = math.atan2(zy - start_y, zx - start_x)
        distance = math.hypot(zx - start_x, zy - start_y)

        # How far the zombie is from where you are facing
        difference = (target - facing + math.pi) % (2 * math.pi) - math.pi

        if abs(difference) <= math.radians(30) and distance < nearest:
            nearest = distance
            angle = target

    # Create muzzle flash
    muzzle_flash = {
        "image": weapon_flash_images[equipped_weapon],
        "x": start_x + math.cos(angle) * 38,
        "y": start_y + math.sin(angle) * 38,
        "angle": angle,
        "timer": 0.10
    }

    ammo["magazine"] -= 1
    gun_cooldown = weapon["fire_rate"]

    # Fire weapon
    for i in range(weapon["pellets"]):
        spread_angle = math.radians(
            random.uniform(-weapon["spread"], weapon["spread"])
        )

        shot_angle = angle + spread_angle

        end_x = start_x + math.cos(shot_angle) * weapon["range"]
        end_y = start_y + math.sin(shot_angle) * weapon["range"]

        best_zombie = None
        best_distance = weapon["range"]

        vx = end_x - start_x
        vy = end_y - start_y
        length_squared = vx * vx + vy * vy

        for z in zombies:
            zx = z[0] + SIZE / 2
            zy = z[1] + SIZE / 2

            t = max(0, min(1, (
                (zx - start_x) * vx + (zy - start_y) * vy
            ) / length_squared))

            closest_x = start_x + t * vx
            closest_y = start_y + t * vy

            hit_distance = math.hypot(
                zx - closest_x,
                zy - closest_y
            )

            distance_to_zombie = math.hypot(
                zx - start_x,
                zy - start_y
            )

            if (
                hit_distance < 25
                and distance_to_zombie < best_distance
                and distance_to_zombie <= weapon["range"]
            ):
                best_zombie = z
                best_distance = distance_to_zombie

        if best_zombie is not None:
            best_zombie[2] -= weapon["damage"]

            if best_zombie[2] <= 0:
                coins += 5
                zombies.remove(best_zombie)

                zombies.append(make_zombie(
                    random.randint(0, WORLD_W - SIZE),
                    random.randint(0, WORLD_H - SIZE)
                ))



# ---------- Weapon Reloading ----------
def start_reload():
    global is_reloading, reload_timer

    ammo = weapon_ammo[equipped_weapon]
    weapon = weapons[equipped_weapon]

    if is_reloading:
        return

    if ammo["magazine"] >= weapon["magazine"]:
        return

    if ammo["reserve"] <= 0:
        return

    is_reloading = True
    reload_timer = weapon["reload_time"]

# ---------- Menu ----------
start_button = start_img.get_rect(center=(WIDTH // 2, 350))
quit_button = quit_img.get_rect(center=(WIDTH // 2, 455))


# ---------- Pause and Shop Buttons ----------
resume_button = pygame.Rect(WIDTH // 2 - 150, 250, 300, 55)
shop_button = pygame.Rect(WIDTH // 2 - 150, 325, 300, 55)
pause_quit_button = pygame.Rect(WIDTH // 2 - 150, 400, 300, 55)

back_button = pygame.Rect(WIDTH // 2 - 150, 620, 300, 55)

shop_weapon_buttons = {}

for index, weapon_name in enumerate(weapons):
    shop_weapon_buttons[weapon_name] = pygame.Rect(
        WIDTH // 2 - 200,
        180 + index * 95,
        400,
        65
    )

menu_frame = 0
menu_timer = 0.0

menu_dark = pygame.Surface((WIDTH, HEIGHT))
menu_dark.set_alpha(80)
menu_dark.fill((0, 0, 0))

dark = pygame.Surface((WIDTH, HEIGHT))
dark.set_alpha(170)
dark.fill((0, 0, 0))

# ---------- Main menu effects ----------
blood_drops = []
blood_timer = 0.0


def draw_glass_button(rect, label):
    hovered = rect.collidepoint(pygame.mouse.get_pos())

    # Blur whatever is behind the button
    area = screen.subsurface(rect).copy()
    small = pygame.transform.smoothscale(area, (max(1, rect.w // 8), max(1, rect.h // 8)))
    glass = pygame.transform.smoothscale(small, rect.size)

    # Frosted tint and a shine on the top half
    tint = pygame.Surface(rect.size, pygame.SRCALPHA)
    tint.fill((255, 255, 255, 55 if hovered else 28))
    glass.blit(tint, (0, 0))
    shine = pygame.Surface((rect.w, rect.h // 2), pygame.SRCALPHA)
    shine.fill((255, 255, 255, 40 if hovered else 20))
    glass.blit(shine, (0, 0))

    # Cut the rounded corners with a mask
    glass = glass.convert_alpha()
    mask = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(mask, (255, 255, 255, 255), (0, 0, rect.w, rect.h), border_radius=18)
    glass.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    screen.blit(glass, rect)

    # Border and text
    border_color = (230, 70, 70) if hovered else (210, 210, 220)
    pygame.draw.rect(screen, border_color, rect, 2, border_radius=18)
    text = font.render(label, True, (255, 255, 255))
    screen.blit(text, text.get_rect(center=rect.center))

def draw_image_button(rect, img, img_hover):
    if rect.collidepoint(pygame.mouse.get_pos()):
        screen.blit(img_hover, rect)
    else:
        screen.blit(img, rect)

def draw_stat(x, y, icon, value, color):
    if value < 25:
        color = (220, 50, 50)
    screen.blit(icon, (x, y))
    text = font.render(f"{int(value)}%", True, color)
    screen.blit(text, (x + ICON + 10, y + 2))


def draw_day_panel(day):
    panel = pygame.Surface((300, 112), pygame.SRCALPHA)

    # Dark glass background
    pygame.draw.rect(
        panel,
        (12, 14, 17, 220),
        (0, 0, 300, 112),
        border_radius=12
    )

    # Gold border
    pygame.draw.rect(
        panel,
        (197, 155, 56, 230),
        (0, 0, 300, 112),
        2,
        border_radius=12
    )

    # Panel heading
    heading_font = pygame.font.SysFont("arial", 16, bold=True)
    heading = heading_font.render(
        "SURVIVAL STATUS",
        True,
        (190, 190, 190)
    )
    panel.blit(heading, (15, 10))

    # Current day
    day_font = pygame.font.SysFont("arial", 30, bold=True)
    day_text = day_font.render(
        f"DAY {day:02d}",
        True,
        (230, 190, 95)
    )
    panel.blit(day_text, (15, 32))

    total_text = font.render("/ 30", True, (220, 220, 220))
    panel.blit(total_text, (145, 39))

    # Progress bar
    progress = day / 30

    pygame.draw.rect(
        panel,
        (55, 55, 55),
        (15, 77, 270, 9),
        border_radius=5
    )

    pygame.draw.rect(
        panel,
        (197, 155, 56),
        (15, 77, int(270 * progress), 9),
        border_radius=5
    )

    # Remaining days
    remaining = 30 - day
    remaining_font = pygame.font.SysFont("arial", 14)

    remaining_text = remaining_font.render(
        f"{remaining} DAYS REMAINING",
        True,
        (190, 190, 190)
    )
    panel.blit(remaining_text, (15, 91))

    screen.blit(panel, (20, 270))


# ---------- Game loop ----------

is_fullscreen = True
running = True
while running:
    # Time since the last frame, in seconds
    dt = clock.tick(60) / 1000
    if dt > 0.05:
        dt = 0.05

    # 1. Events
    for event in pygame.event.get():
        
        if event.type == pygame.QUIT:
            running = False

        # F11: Toggle fullscreen/windowed mode
        if event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
            pygame.display.toggle_fullscreen()
            is_fullscreen = not is_fullscreen

            if not is_fullscreen:
                window = Window.from_display_module()
                window.size = (1100, 620)
                window.position = (100, 60)

                # Pause and resume
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:

            if state == "playing":
                state = "paused"

            elif state == "paused":
                state = "playing"

            elif state == "shop":
                state = "paused"
        
        # Press R to restart after winning or dying, or reload while playing
        if event.type == pygame.KEYDOWN and event.key == pygame.K_r:

            if game_over or won:
                player_x = WORLD_W / 2      
                player_y = WORLD_H / 2      
                health = 100
                hunger = 100
                thirst = 100
                day = 1
                day_timer = 0
                spawn_timer = 0
                attack_timer = 0
                flame_fuel = 100.0
                flame_locked = False
                game_over = False
                won = False

                # Refill every gun
                for weapon_name, weapon_data in weapons.items():
                    weapon_ammo[weapon_name] = {
                        "magazine": min(weapon_data["ammo"], weapon_data["magazine"]),
                        "reserve": max(0, weapon_data["ammo"] - weapon_data["magazine"])
                    }

                # Cancel any reload or shot in progress
                gun_cooldown = 0
                reload_timer = 0
                is_reloading = False
                muzzle_flash = None
                player_direction = "down"

                spawn_zombies()
                items.clear()

                for i in range(20):
                    spawn_item()

            elif state == "playing":
                start_reload()
        if state == "menu":
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if start_button.collidepoint(event.pos):
                       state = "playing"
                if quit_button.collidepoint(event.pos):
                       running = False
            if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
                   state = "playing" 

            

   
                # ---------- Pause Menu Controls ----------
        if state == "paused" and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:

            if resume_button.collidepoint(event.pos):
                state = "playing"

            elif shop_button.collidepoint(event.pos):
                state = "shop"

            elif pause_quit_button.collidepoint(event.pos):
                state = "menu"

        # ---------- Shop Controls ----------
        if state == "shop" and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:

            if back_button.collidepoint(event.pos):
                state = "paused"

            for weapon_name, rect in shop_weapon_buttons.items():

                if rect.collidepoint(event.pos):
                    old_weapon = equipped_weapon

                    if weapon_name not in owned_weapons:

                        price = weapons[weapon_name]["price"]

                        if coins >= price:
                            coins -= price
                            owned_weapons.append(weapon_name)
                            equipped_weapon = weapon_name

                    else:
                        equipped_weapon = weapon_name

                    # Cancel the reload if the gun changed
                    if equipped_weapon != old_weapon:
                        is_reloading = False
                        reload_timer = 0
                    save_game() 

    if state == "menu":
        menu_timer += dt
        if menu_timer >= 0.22:
            menu_timer = 0
            menu_frame = (menu_frame + 1) % len(menu_frames)
        frame = menu_frames[menu_frame]
        screen.blit(frame, ((WIDTH - frame.get_width()) // 2, 0))
        screen.blit(menu_dark, (0, 0))

        # Title in blood red
        logo_rect = logo.get_rect(center=(WIDTH // 2, 130))
        screen.blit(logo, logo_rect)

        # Blood drops falling from the title
        blood_timer -= dt
        if blood_timer <= 0:
            blood_timer = random.uniform(0.15, 0.5)
            blood_drops.append([
                random.randint(logo_rect.left + 60, logo_rect.right - 60),
                logo_rect.bottom - 35,
                0.0,
                random.randint(4, 8)
            ])
        for d in blood_drops[:]:
            d[2] += 600 * dt
            d[1] += d[2] * dt
            if d[1] > HEIGHT:
                blood_drops.remove(d)
                continue
            drop_x = int(d[0])
            drop_y = int(d[1])
            r = d[3]
            pygame.draw.circle(screen, (150, 10, 10), (drop_x, drop_y), r)
            pygame.draw.polygon(screen, (150, 10, 10), [(drop_x - r, drop_y), (drop_x + r, drop_y), (drop_x, drop_y - r * 3)])

        screen.blit(tagline, tagline.get_rect(center=(WIDTH // 2, 250)))

        draw_image_button(start_button, start_img, start_hover)
        draw_image_button(quit_button, quit_img, quit_hover)

        screen.blit(controls_img, controls_img.get_rect(center=(WIDTH // 2, 522)))
        screen.blit(credit_img, credit_img.get_rect(center=(WIDTH // 2, 572)))

        pygame.display.flip()
        continue
    if state == "playing" and not game_over and not won:

        # Update weapon firing cooldown
        gun_cooldown = max(0, gun_cooldown - dt)

                # ---------- Muzzle Flash Timer ----------
        if muzzle_flash is not None:
            muzzle_flash["timer"] -= dt

            if muzzle_flash["timer"] <= 0:
                muzzle_flash = None
                

        # ---------- Reload Progress ----------
        if is_reloading:
            reload_timer -= dt

            if reload_timer <= 0:
                ammo = weapon_ammo[equipped_weapon]
                magazine_size = weapons[equipped_weapon]["magazine"]

                needed = magazine_size - ammo["magazine"]
                transferred = min(needed, ammo["reserve"])

                ammo["magazine"] += transferred
                ammo["reserve"] -= transferred

                is_reloading = False
                reload_timer = 0

        # ---------- Keyboard Shooting (Hold J) ----------
        keys = pygame.key.get_pressed()

        if keys[pygame.K_j] and not is_reloading:
            shoot_weapon()

        move_x = 0
        move_y = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            move_x -= 1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            move_x += 1
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            move_y -= 1
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            move_y += 1


        # ---------- Directional Player Animation ----------

        # Only update animation while the game is active.
        if move_x != 0 or move_y != 0:

            # Determine the main direction of movement.
            if abs(move_x) >= abs(move_y):

                if move_x < 0:
                    player_direction = "left"
                    player_facing_left = True

                else:
                    player_direction = "right"
                    player_facing_left = False

            else:

                if move_y < 0:
                    player_direction = "up"
                else:
                    player_direction = "down"

            # Advance the walking animation.
            player_frame += player_animation_speed * dt

        else:
            # Stop on the first frame when standing still.
            player_frame = 0


        # Moving diagonally should not be faster
        if move_x != 0 and move_y != 0:
            move_x *= 0.7071
            move_y *= 0.7071
        new_x = player_x + move_x * PLAYER_SPEED * dt
        new_x = max(0, min(WORLD_W - PLAYER_W, new_x))
        if not blocked(new_x, player_y, PLAYER_W, PLAYER_H):
            player_x = new_x

        new_y = player_y + move_y * PLAYER_SPEED * dt
        new_y = max(0, min(WORLD_H - PLAYER_H, new_y))
        if not blocked(player_x, new_y, PLAYER_W, PLAYER_H):
            player_y = new_y

        player_rect = pygame.Rect(int(player_x), int(player_y), PLAYER_W, PLAYER_H)

        # 3. Zombies chase the player
        for z in zombies:
            dx = player_x - z[0]
            dy = player_y - z[1]
            distance = (dx ** 2 + dy ** 2) ** 0.5
            speed = ZOMBIE_SPEED * z[6]

            if 1 < distance < CHASE_RANGE:
                # Chase the player
                move_dx = dx / distance
                move_dy = dy / distance
                step = speed
            else:
                # Stand or wander
                z[5] -= dt
                if z[5] <= 0:
                    z[5] = random.uniform(1.5, 4)
                    if random.randint(1, 100) <= 40:
                        z[3] = 0
                        z[4] = 0
                    else:
                        z[3] = random.choice([-1, 0, 1])
                        z[4] = random.choice([-1, 0, 1])
                move_dx = z[3]
                move_dy = z[4]
                step = speed * 0.35

            # Push away from other zombies so they don't stack
            for other in zombies:
                if other is not z:
                    ox = z[0] - other[0]
                    oy = z[1] - other[1]
                    d = (ox ** 2 + oy ** 2) ** 0.5
                    if 0 < d < SIZE:
                        move_dx += ox / d * 0.8
                        move_dy += oy / d * 0.8

            old_zx = z[0]
            old_zy = z[1]

            new_zx = z[0] + move_dx * step * dt
            new_zx = max(0, min(WORLD_W - SIZE, new_zx))
            if not blocked(new_zx, z[1]):
                z[0] = new_zx

            new_zy = z[1] + move_dy * step * dt
            new_zy = max(0, min(WORLD_H - SIZE, new_zy))
            if not blocked(z[0], new_zy):
                z[1] = new_zy

            # Face the way the zombie actually moved, and animate while it moves
            moved_x = z[0] - old_zx
            moved_y = z[1] - old_zy
            if abs(moved_x) > 0.01 or abs(moved_y) > 0.01:
                if abs(moved_x) >= abs(moved_y):
                    z[7] = "left" if moved_x < 0 else "right"
                else:
                    z[7] = "up" if moved_y < 0 else "down"
                if 1 < distance < CHASE_RANGE:
                    z[8] += ZOMBIE_RUN_SPEED * dt
                else:
                    z[8] += ZOMBIE_ANIM_SPEED * dt
            else:
                z[8] = 0

            zombie_rect = get_zombie_hitbox(z)

            if zombie_rect.colliderect(player_rect):
                health -= 6 * dt

        # 3b. Flamethrower (hold Space)
        # The flame points the way the player is facing
        if player_direction == "left":
            aim_x, aim_y = -1, 0
        elif player_direction == "right":
            aim_x, aim_y = 1, 0
        elif player_direction == "up":
            aim_x, aim_y = 0, -1
        else:
            aim_x, aim_y = 0, 1

        # Where the flame starts (just in front of the player)
        sx = player_x + PLAYER_W / 2 + aim_x * 25
        sy = player_y + PLAYER_H / 2 + aim_y * 35

        flaming = keys[pygame.K_SPACE] and flame_fuel > 0 and not flame_locked
        if flaming:
            flame_fuel -= FUEL_DRAIN * dt
            if flame_fuel <= 0:
                flame_fuel = 0
                flame_locked = True

            # The hit area is long in the direction the flame points
            if aim_x != 0:
                flame_rect = pygame.Rect(0, 0, FLAME_LENGTH, FLAME_HEIGHT)
                flame_rect.centery = int(sy)
                if aim_x > 0:
                    flame_rect.left = int(sx)
                else:
                    flame_rect.right = int(sx)
            else:
                flame_rect = pygame.Rect(0, 0, FLAME_HEIGHT, FLAME_LENGTH)
                flame_rect.centerx = int(sx)
                if aim_y > 0:
                    flame_rect.top = int(sy)
                else:
                    flame_rect.bottom = int(sy)

            for z in zombies[:]:
                zombie_rect = get_zombie_hitbox(z)

                if zombie_rect.colliderect(flame_rect):
                    z[2] -= FLAME_DAMAGE * dt
                    if z[2] <= 0:
                        coins += 5
                        zombies.remove(z)
                        zombies.append(make_zombie(
                            random.randint(0, WORLD_W - SIZE),
                            random.randint(0, WORLD_H - SIZE)
                        ))
        else:
            flame_fuel = min(100, flame_fuel + FUEL_REGEN * dt)
            if flame_locked and flame_fuel >= 30:
                flame_locked = False

        # 4. Pick up items
        for item in items[:]:
            if player_rect.colliderect(item["rect"]):
                if item["type"] == "food":
                    hunger = min(100, hunger + 30)
                elif item["type"] == "water":
                    thirst = min(100, thirst + 30)
                elif item["type"] == "ammo":
                    weapon_ammo[equipped_weapon]["reserve"] += weapons[equipped_weapon]["magazine"]
                else:
                    health = min(100, health + 30)
                items.remove(item)

        # New items appear every 5 seconds
        spawn_timer += dt
        if spawn_timer >= 5 and len(items) < 25:
            spawn_item()
            spawn_timer = 0

        # 5. Hunger and thirst fall over time
        hunger -= 0.6 * dt
        thirst -= 0.9 * dt
        if hunger <= 0 or thirst <= 0:
            hunger = max(0, hunger)
            thirst = max(0, thirst)
            health -= 3 * dt

        # 6. Day counter
        day_timer += dt
        if day_timer >= DAY_LENGTH:
            day_timer = 0
            day += 1
            coins += 25
            save_game()
            if day > 30:
                day = 30
                won = True

        # 7. Death check
        if health <= 0:
            health = 0
            game_over = True
    # ---------- Camera: follows the player ----------
    camera_x = int(player_x - WIDTH / 2 + PLAYER_W / 2)
    camera_y = int(player_y - HEIGHT / 2 + PLAYER_H / 2)
    camera_x = max(0, min(WORLD_W - WIDTH, camera_x))
    camera_y = max(0, min(WORLD_H - HEIGHT, camera_y))
    # ---------- Drawing ----------

    screen.blit(background, (0, 0), (camera_x, camera_y, WIDTH, HEIGHT))

    for i in range(len(obstacles)):
        r = obstacles[i].move(-camera_x, -camera_y)
        if not r.colliderect(screen.get_rect()):
            continue
        if obstacle_images[i] is not None:
            screen.blit(obstacle_images[i], r)
        else:
            pygame.draw.rect(screen, OBSTACLE_COLORS[obstacle_kinds[i]], r)
            pygame.draw.rect(screen, (20, 20, 20), r, 3)

    # Items
    for item in items:
        screen.blit(item_icons[item["type"]], (item["rect"].x - camera_x, item["rect"].y - camera_y))

    # Zombies
    for z in zombies:
        chasing = ((player_x - z[0]) ** 2 + (player_y - z[1]) ** 2) ** 0.5 < CHASE_RANGE
        if chasing:
            frames = zombie_run[z[7]]
        else:
            frames = zombie_walk[z[7]]
        zimg = frames[int(z[8]) % len(frames)]

        zx = int(z[0]) - camera_x + SIZE // 2 - zimg.get_width() // 2
        zy = int(z[1]) - camera_y + SIZE - zimg.get_height()

        # Skip zombies that are off the screen
        if zx < -120 or zx > WIDTH or zy < -120 or zy > HEIGHT:
            continue
        screen.blit(zimg, (zx, zy))

    # Flame
    if flaming and not game_over and not won:
        for i in range(30):
            t = random.random()
            along = t * FLAME_LENGTH
            side = random.uniform(-t * FLAME_HEIGHT / 2, t * FLAME_HEIGHT / 2)
            fx = sx + aim_x * along + aim_y * side
            fy = sy + aim_y * along + aim_x * side
            radius = int(5 + t * 14)
            color = random.choice([(255, 210, 60), (255, 130, 30), (220, 60, 20)])
            pygame.draw.circle(screen, color, (int(fx) - camera_x, int(fy) - camera_y), radius)

    # ---------- Draw Animated Player ----------

    # Get the animation frames for the current direction.
    current_frames = player_animations[player_direction]

    # Select the current animation frame.
    frame_index = int(player_frame) % len(current_frames)
    img = current_frames[frame_index]

    # Flip the side-facing character when moving right.
    if player_direction == "right":
        img = pygame.transform.flip(img, True, False)

    # Calculate the character's screen position.
    # This must happen for ALL directions.
    draw_x = (
        int(player_x)
        - camera_x
        + PLAYER_W // 2
        - img.get_width() // 2
    )

    # Small bounce while walking so each step is visible
    bounce = int(abs(math.sin(player_frame * 2 * math.pi / 3)) * bounce_height[player_direction])

    draw_y = int(player_y) - camera_y - bounce

    # Draw the character on the screen.
    screen.blit(img, (draw_x, draw_y))

    # ---------- Draw Weapon Muzzle Flash ----------
    if muzzle_flash is not None:
        flash_image = muzzle_flash["image"]

        flash_angle = -math.degrees(muzzle_flash["angle"]) + 90

        # Extra turn for the pistol image only
        if equipped_weapon in ["Pistol", "Assault Rifle", "Shotgun", "Sniper Rifle"]:
            flash_angle -= 90

        rotated_flash = pygame.transform.rotate(
            flash_image,
            flash_angle
        )

        flash_rect = rotated_flash.get_rect(
            center=(
                int(muzzle_flash["x"] - camera_x),
                int(muzzle_flash["y"] - camera_y)
            )
        )

        screen.blit(rotated_flash, flash_rect)
            # ---------- Health, Hunger and Thirst HUD ----------
    draw_stat(20, 20, heart_icon, health, (60, 180, 60))
    draw_stat(20, 65, food_icon, hunger, (230, 160, 40))
    draw_stat(20, 110, water_icon, thirst, (60, 140, 230))

    # ---------- Fuel Display ----------
    fuel_color = (220, 50, 50) if flame_locked else (255, 150, 40)
    fuel_text = font.render(f"Fuel: {int(flame_fuel)}%", True, fuel_color)
    screen.blit(fuel_text, (20, 155))

        # ---------- Transparent Survival Status Card ----------
    card_x = 18
    card_y = 268
    card_w = 200
    card_h = 115

    # Transparent card background
    day_card = pygame.Surface(
        (card_w, card_h),
        pygame.SRCALPHA
    )
    day_card.fill((8, 10, 12, 105))

    # Gold rounded border
    pygame.draw.rect(
        day_card,
        (197, 155, 56, 220),
        (0, 0, card_w, card_h),
        2,
        border_radius=13
    )

    screen.blit(day_card, (card_x, card_y))

    # Small heading
    status_text = day_small_font.render(
        "SURVIVAL STATUS",
        True,
        (205, 205, 205)
    )
    screen.blit(status_text, (card_x + 14, card_y + 10))

    # Current day
    day_text = day_title_font.render(
        f"DAY {day:02d}",
        True,
        (230, 190, 85)
    )
    screen.blit(day_text, (card_x + 14, card_y + 32))

    # Total days
    total_text = day_title_font.render(
        "/ 30",
        True,
        (225, 225, 225)
    )
    screen.blit(total_text, (card_x + 145, card_y + 32))

    # Progress bar background
    bar_x = card_x + 14
    bar_y = card_y + 77
    bar_w = card_w - 28
    bar_h = 8

    pygame.draw.rect(
        screen,
        (65, 65, 65),
        (bar_x, bar_y, bar_w, bar_h),
        border_radius=5
    )

    # Progress bar fill
    progress = min(day / 30, 1)

    pygame.draw.rect(
        screen,
        (197, 155, 56),
        (bar_x, bar_y, int(bar_w * progress), bar_h),
        border_radius=5
    )

    # Days remaining
    remaining_text = day_small_font.render(
        f"{30 - day} DAYS REMAINING",
        True,
        (190, 190, 190)
    )
    screen.blit(
        remaining_text,
        (card_x + 14, card_y + 91)
    )

    # ---------- Weapon Ammo Display ----------
    current_ammo = weapon_ammo[equipped_weapon]

    ammo_text = font.render(
        f"{equipped_weapon}: {current_ammo['magazine']} / {current_ammo['reserve']}",
        True,
        (255, 220, 100)
    )

    screen.blit(ammo_text, (20, 200))

    # ---------- Reloading Indicator ----------
    if is_reloading:
        reload_text = font.render(
            "RELOADING...",
            True,
            (255, 180, 50)
        )
        screen.blit(reload_text, (20, 235))
    # mini map

    map_w = 180
    map_h = int(map_w * WORLD_H / WORLD_W)
    map_x = WIDTH - map_w - 15
    map_y = HEIGHT - map_h - 15
    scale = map_w / WORLD_W
    pygame.draw.rect(screen, (10, 12, 11), (map_x, map_y, map_w, map_h))
    pygame.draw.rect(screen, (120, 120, 120), (map_x, map_y, map_w, map_h), 2)
    for ob in obstacles:
        pygame.draw.rect(screen, (90, 90, 90), (map_x + int(ob.x * scale), map_y + int(ob.y * scale), max(2, int(ob.w * scale)), max(2, int(ob.h * scale))))
    for z in zombies:
        pygame.draw.circle(screen, (200, 50, 50), (map_x + int(z[0] * scale), map_y + int(z[1] * scale)), 3)
    pygame.draw.circle(screen, (95, 200, 90), (map_x + int(player_x * scale), map_y + int(player_y * scale)), 4)

    if game_over:
        screen.blit(dark, (0, 0))
        screen.blit(lost_img, lost_img.get_rect(center=(WIDTH // 2, HEIGHT // 2)))


    if won:
        win_text = big_font.render("YOU SURVIVED!", True, (95, 180, 90))
        screen.blit(win_text, win_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 40)))
        hint = font.render("Press R to play again", True, (230, 230, 230))
        screen.blit(hint, hint.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 40)))

    # ---------- Pause Menu ----------
    if state == "paused":

        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 210))
        screen.blit(overlay, (0, 0))

        title = big_font.render("PAUSED", True, (255, 255, 255))
        screen.blit(title, title.get_rect(center=(WIDTH // 2, 150)))

        draw_glass_button(resume_button, "RESUME")
        draw_glass_button(shop_button, "WEAPON SHOP")
        draw_glass_button(pause_quit_button, "MAIN MENU")

        coin_text = font.render(f"Coins: {coins}", True, (255, 210, 60))
        screen.blit(coin_text, (WIDTH // 2 - 65, 490))

    # ---------- Weapon Shop ----------
    elif state == "shop":

        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 230))
        screen.blit(overlay, (0, 0))

        title = big_font.render("WEAPON SHOP", True, (255, 255, 255))
        screen.blit(title, title.get_rect(center=(WIDTH // 2, 90)))

        coin_text = font.render(f"Your Coins: {coins}", True, (255, 210, 60))
        screen.blit(coin_text, coin_text.get_rect(center=(WIDTH // 2, 140)))

        for weapon_name, rect in shop_weapon_buttons.items():

            if weapon_name in owned_weapons:
                status = "EQUIPPED" if equipped_weapon == weapon_name else "OWNED"
                label = f"{weapon_name} - {status}"
            else:
                label = f"{weapon_name} - {weapons[weapon_name]['price']} COINS"

            draw_glass_button(rect, label)

        draw_glass_button(back_button, "BACK")

    pygame.display.flip()

pygame.quit()
save_game()