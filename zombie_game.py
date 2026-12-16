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
PLAYER_SPEED = 400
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
player_frames = load_gif_frames("images/player_walk.gif", PLAYER_HEIGHT)

zombie_img = pygame.image.load("images/zombie.png").convert_alpha()
zombie_img = pygame.transform.scale(zombie_img, (ZOMBIE_SIZE, ZOMBIE_SIZE))
background = pygame.image.load("images/background.png").convert()
background = pygame.transform.scale(background, (WORLD_W, WORLD_H))

ATTACK_RANGE = 90        # how close a zombie must be to get hit
ATTACK_COOLDOWN = 0.5    # seconds between attacks
ZOMBIE_HP = 3            # hits needed to kill a zombie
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
player_frame = 0.0
player_facing_left = False

# ---------- Zombies and items ----------
zombies = []     # each zombie is [x, y]
items = []       # each item is {"rect": Rect, "type": "food"}


def spawn_zombies():
    zombies.clear()
    while len(zombies) < 14:
        x = random.randint(0, WORLD_W - SIZE)
        y = random.randint(0, WORLD_H - SIZE)
        # Keep zombies away from where the player starts
        if abs(x - WORLD_W / 2) > 500 or abs(y - WORLD_H / 2) > 400:
            zombies.append([x, y, ZOMBIE_HP])


def spawn_item():
    kind = random.choice(["food", "water", "medkit"])
    rect = pygame.Rect(random.randint(0, WORLD_W - 25), random.randint(0, WORLD_H - 25), 25, 25)
    items.append({"rect": rect, "type": kind})


def draw_bar(x, y, value, color, label):
    pygame.draw.rect(screen, (50, 50, 50), (x, y, 200, 25))
    pygame.draw.rect(screen, color, (x, y, max(0, value) * 2, 25))
    text = font.render(f"{label}: {int(value)}", True, (230, 230, 230))
    screen.blit(text, (x + 210, y - 3))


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

        player_x += move_x * PLAYER_SPEED * dt
        player_y += move_y * PLAYER_SPEED * dt

        # Keep the player inside the window
        player_x = max(0, min(WORLD_W - SIZE, player_x))
        player_y = max(0, min(WORLD_H - SIZE, player_y))

        player_rect = pygame.Rect(int(player_x), int(player_y), SIZE, SIZE)

        # 3. Zombies chase the player
        for z in zombies:
            dx = player_x - z[0]
            dy = player_y - z[1]
            distance = (dx ** 2 + dy ** 2) ** 0.5

            if 1 < distance < CHASE_RANGE:
                z[0] += dx / distance * ZOMBIE_SPEED * dt
                z[1] += dy / distance * ZOMBIE_SPEED * dt

            zombie_rect = pygame.Rect(int(z[0]), int(z[1]), SIZE, SIZE)
            if zombie_rect.colliderect(player_rect):
                health -= 6 * dt

        # 3b. Attack with Space

        attack_timer -= dt
        if keys[pygame.K_SPACE] and attack_timer <= 0:
            attack_timer = ATTACK_COOLDOWN
            for z in zombies[:]:
                dx = player_x - z[0]
                dy = player_y - z[1]
                if (dx ** 2 + dy ** 2) ** 0.5 < ATTACK_RANGE:
                    z[2] -= 1
                    if z[2] <= 0:
                        zombies.remove(z)
                        # A new zombie appears far away
                        zombies.append([
                            random.randint(0, WORLD_W - SIZE),
                            random.randint(0, WORLD_H - SIZE),
                            ZOMBIE_HP
                        ])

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
    camera_x = int(player_x - WIDTH / 2 + SIZE / 2)
    camera_y = int(player_y - HEIGHT / 2 + SIZE / 2)
    camera_x = max(0, min(WORLD_W - WIDTH, camera_x))
    camera_y = max(0, min(WORLD_H - HEIGHT, camera_y))
    # ---------- Drawing ----------

    screen.blit(background, (0, 0), (camera_x, camera_y, WIDTH, HEIGHT))

    
    # Items
    colors = {"food": (230, 160, 40), "water": (60, 140, 230), "medkit": (240, 240, 240)}
    for item in items:
        pygame.draw.rect(screen, colors[item["type"]], item["rect"].move(-camera_x, -camera_y))

    # Zombies
    for z in zombies:
        screen.blit(zombie_img, (int(z[0]) - camera_x, int(z[1]) - camera_y))

    # Attack circle
    if attack_timer > 0:
        pygame.draw.circle(
            screen, (200, 200, 200),
            (int(player_x) - camera_x + SIZE // 2, int(player_y) - camera_y + SIZE // 2),
            ATTACK_RANGE, 2
        )

    # Player
    img = player_frames[int(player_frame) % len(player_frames)]
    if player_facing_left:
        img = pygame.transform.flip(img, True, False)
    draw_x = int(player_x) - camera_x + SIZE // 2 - img.get_width() // 2
    draw_y = int(player_y) - camera_y + SIZE - img.get_height()
    screen.blit(img, (draw_x, draw_y))

    draw_bar(20, 20, health, (60, 180, 60), "Health")
    draw_bar(20, 55, hunger, (230, 160, 40), "Hunger")
    draw_bar(20, 90, thirst, (60, 140, 230), "Thirst")
# mini map

    map_w = 180
    map_h = int(map_w * WORLD_H / WORLD_W)
    map_x = WIDTH - map_w - 15
    map_y = HEIGHT - map_h - 15
    scale = map_w / WORLD_W
    pygame.draw.rect(screen, (10, 12, 11), (map_x, map_y, map_w, map_h))
    pygame.draw.rect(screen, (120, 120, 120), (map_x, map_y, map_w, map_h), 2)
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