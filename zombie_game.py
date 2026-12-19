import pygame
import random
from PIL import Image

pygame.init()

# ---------- Window ----------
WIDTH = 900
HEIGHT = 600
screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.SCALED, vsync=1)
pygame.display.set_caption("30 DAYS: SURVIVAL")
clock = pygame.time.Clock()
font = pygame.font.SysFont("arial", 28)
big_font = pygame.font.SysFont("arial", 70)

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
# ---------- Images ----------
PLAYER_SIZE = 64
ZOMBIE_SIZE = 72

player_img = pygame.image.load("images/player.png").convert_alpha()
player_img = pygame.transform.scale(player_img, (PLAYER_SIZE, PLAYER_SIZE))

PLAYER_HEIGHT = 100
PLAYER_W = 40
PLAYER_H = PLAYER_HEIGHT
player_frames = load_gif_frames("images/player_walk.gif", PLAYER_HEIGHT)

zombie_img = pygame.image.load("images/zombie.png").convert_alpha()
zombie_img = pygame.transform.scale(zombie_img, (ZOMBIE_SIZE, ZOMBIE_SIZE))
background = pygame.image.load("images/background.png").convert()
background = pygame.transform.scale(background, (WORLD_W, WORLD_H))
ICON = 36
heart_icon = pygame.transform.smoothscale(pygame.image.load("images/heart.png").convert_alpha(), (ICON, ICON))
food_icon = pygame.transform.smoothscale(pygame.image.load("images/food.png").convert_alpha(), (ICON, ICON))
water_icon = pygame.transform.smoothscale(pygame.image.load("images/water.png").convert_alpha(), (ICON, ICON))
medkit_icon = pygame.transform.smoothscale(pygame.image.load("images/medkit.png").convert_alpha(), (ICON, ICON))

item_icons = {"food": food_icon, "water": water_icon, "medkit": medkit_icon}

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
    # [x, y, hp, dir_x, dir_y, wander_timer, speed_multiplier]
    return [x, y, ZOMBIE_HP, 0, 0, random.uniform(0.5, 3), random.uniform(0.7, 1.2)]

def spawn_zombies():
    zombies.clear()
    while len(zombies) < 14:
        x = random.randint(0, WORLD_W - SIZE)
        y = random.randint(0, WORLD_H - SIZE)
        # Keep zombies away from where the player starts
        if (abs(x - WORLD_W / 2) > 500 or abs(y - WORLD_H / 2) > 400) and not blocked(x, y):
            zombies.append(make_zombie(x, y))


def spawn_item():
    kind = random.choice(["food", "water", "medkit"])
    while True:
        rect = pygame.Rect(random.randint(0, WORLD_W - ICON), random.randint(0, WORLD_H - ICON), ICON, ICON)
        if rect.collidelist(obstacles) == -1:
            break
    items.append({"rect": rect, "type": kind})


def draw_bar(x, y, value, color, label):
    pygame.draw.rect(screen, (50, 50, 50), (x, y, 200, 25))
    pygame.draw.rect(screen, color, (x, y, max(0, value) * 2, 25))
    text = font.render(f"{label}: {int(value)}", True, (230, 230, 230))
    screen.blit(text, (x + 210, y - 3))

spawn_obstacles()
spawn_zombies()
for i in range(20):
    spawn_item()
    
# ---------- Menu ----------
start_button = pygame.Rect(350, 300, 200, 60)
quit_button = pygame.Rect(350, 380, 200, 60)

dark = pygame.Surface((WIDTH, HEIGHT))
dark.set_alpha(170)
dark.fill((0, 0, 0))


def draw_button(rect, label):
    mouse = pygame.mouse.get_pos()
    if rect.collidepoint(mouse):
        color = (95, 143, 90)
    else:
        color = (50, 60, 52)
    pygame.draw.rect(screen, color, rect, border_radius=8)
    pygame.draw.rect(screen, (200, 200, 200), rect, 2, border_radius=8)
    text = font.render(label, True, (240, 240, 240))
    screen.blit(text, text.get_rect(center=rect.center))

def draw_stat(x, y, icon, value, color):
    if value < 25:
        color = (220, 50, 50)
    screen.blit(icon, (x, y))
    text = font.render(f"{int(value)}%", True, color)
    screen.blit(text, (x + ICON + 10, y + 2))
# ---------- Game loop ----------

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

        # Press R to restart after winning or dying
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
                spawn_zombies()
                items.clear()
                for i in range(20):
                    spawn_item()
        if state == "menu":
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if start_button.collidepoint(event.pos):
                       state = "playing"
                if quit_button.collidepoint(event.pos):
                       running = False
            if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
                   state = "playing"
    if state == "menu":
        screen.blit(background, (0, 0), (0, 0, WIDTH, HEIGHT))
        screen.blit(dark, (0, 0))

        title = big_font.render("30 DAYS: SURVIVAL", True, (200, 40, 40))
        screen.blit(title, title.get_rect(center=(WIDTH // 2, 180)))
        sub = font.render("Survive the zombie apocalypse for 30 days", True, (220, 220, 220))
        screen.blit(sub, sub.get_rect(center=(WIDTH // 2, 240)))

        draw_button(start_button, "START")
        draw_button(quit_button, "QUIT")

        controls = font.render("WASD / Arrows: move    Space: attack", True, (170, 170, 170))
        screen.blit(controls, controls.get_rect(center=(WIDTH // 2, 520)))

        pygame.display.flip()
        continue
    if not game_over and not won:
        # 2. Player movement
        keys = pygame.key.get_pressed()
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

        # Walking animation
        if move_x != 0 or move_y != 0:
            player_frame += 6 * dt
        else:
            player_frame = 0

        if move_x < 0:
            player_facing_left = True
        elif move_x > 0:
            player_facing_left = False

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

            new_zx = z[0] + move_dx * step * dt
            new_zx = max(0, min(WORLD_W - SIZE, new_zx))
            if not blocked(new_zx, z[1]):
                z[0] = new_zx

            new_zy = z[1] + move_dy * step * dt
            new_zy = max(0, min(WORLD_H - SIZE, new_zy))
            if not blocked(z[0], new_zy):
                z[1] = new_zy

            zombie_rect = pygame.Rect(int(z[0]), int(z[1]), SIZE, SIZE)
            if zombie_rect.colliderect(player_rect):
                health -= 6 * dt

        # 3b. Flamethrower (hold Space)
        flaming = keys[pygame.K_SPACE] and flame_fuel > 0 and not flame_locked
        if flaming:
            flame_fuel -= FUEL_DRAIN * dt
            if flame_fuel <= 0:
                flame_fuel = 0
                flame_locked = True

            flame_y = player_y + PLAYER_H // 2 - FLAME_HEIGHT // 2
            if player_facing_left:
                flame_rect = pygame.Rect(player_x - FLAME_LENGTH, flame_y, FLAME_LENGTH, FLAME_HEIGHT)
            else:
                flame_rect = pygame.Rect(player_x + PLAYER_W, flame_y, FLAME_LENGTH, FLAME_HEIGHT)

            for z in zombies[:]:
                zombie_rect = pygame.Rect(int(z[0]), int(z[1]), SIZE, SIZE)
                if zombie_rect.colliderect(flame_rect):
                    z[2] -= FLAME_DAMAGE * dt
                    if z[2] <= 0:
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
        screen.blit(zombie_img, (int(z[0]) - camera_x, int(z[1]) - camera_y))

    # Flame
    if flaming and not game_over and not won:
        direction = -1 if player_facing_left else 1
        start_x = player_x if player_facing_left else player_x + PLAYER_W
        center_y = player_y + PLAYER_H // 2
        for i in range(30):
            t = random.random()
            fx = start_x + direction * t * FLAME_LENGTH
            spread = t * FLAME_HEIGHT / 2
            fy = center_y + random.uniform(-spread, spread)
            radius = int(5 + t * 14)
            color = random.choice([(255, 210, 60), (255, 130, 30), (220, 60, 20)])
            pygame.draw.circle(screen, color, (int(fx) - camera_x, int(fy) - camera_y), radius)

    # Player
    img = player_frames[int(player_frame) % len(player_frames)]
    if player_facing_left:
        img = pygame.transform.flip(img, True, False)
    draw_x = int(player_x) - camera_x + PLAYER_W // 2 - img.get_width() // 2
    draw_y = int(player_y) - camera_y
    screen.blit(img, (draw_x, draw_y))

    draw_stat(20, 20, heart_icon, health, (60, 180, 60))
    draw_stat(20, 65, food_icon, hunger, (230, 160, 40))
    draw_stat(20, 110, water_icon, thirst, (60, 140, 230))
    if flame_locked:
        fuel_color = (220, 50, 50)
    else:
        fuel_color = (255, 150, 40)
    fuel_text = font.render(f"Fuel: {int(flame_fuel)}%", True, fuel_color)
    screen.blit(fuel_text, (20, 155))
    day_text = font.render(f"Day {day} / 30", True, (230, 230, 230))
    screen.blit(day_text, (730, 17))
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
        dead_text = big_font.render("YOU DIED", True, (200, 40, 40))
        screen.blit(dead_text, (300, 240))
        hint = font.render("Press R to restart", True, (230, 230, 230))
        screen.blit(hint, (350, 330))

    if won:
        win_text = big_font.render("YOU SURVIVED!", True, (95, 180, 90))
        screen.blit(win_text, (180, 240))
        hint = font.render("Press R to play again", True, (230, 230, 230))
        screen.blit(hint, (340, 330))

    pygame.display.flip()

pygame.quit()