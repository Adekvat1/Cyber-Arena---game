import pygame
import sys
import random
import math
import json
import os

SAVE_FILE = "savedata.json"

def load_save():
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if "total_kills" in data and "total_score" not in data:
                    data["total_score"] = data["total_kills"]
                    del data["total_kills"]
                return {
                    "total_score": data.get("total_score", 0),
                    "total_playtime_seconds": data.get("total_playtime_seconds", 0),
                    "total_deaths": data.get("total_deaths", 0),
                    "sessions_played": data.get("sessions_played", 0),
                    "best_session_score": data.get("best_session_score", 0),
                    "music_volume": data.get("music_volume", 0.6),
                    "shoot_volume": data.get("shoot_volume", 0.2),
                    "death_volume": data.get("death_volume", 0.2),
                    "fullscreen": data.get("fullscreen", False),
                    "upgrade_level": data.get("upgrade_level", 0),
                    "total_money": data.get("total_money", 0)
                }
        except (json.JSONDecodeError, ValueError):
            print("Файл сохранения повреждён. Создаём новый.")
    return {
        "total_score": 0,
        "total_playtime_seconds": 0,
        "total_deaths": 0,
        "sessions_played": 0,
        "best_session_score": 0,
        "music_volume": 0.6,
        "shoot_volume": 0.2,
        "death_volume": 0.2,
        "fullscreen": False
    }

def save_stats(stats):
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(stats, f, indent=4, ensure_ascii=False)
    except Exception as e:
        print(f"Ошибка сохранения: {e}")

pygame.init()
WIDTH, HEIGHT = 1280, 720
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Cyber - Arena")

# ШРИФТЫ
font = pygame.font.SysFont(None, 36)
big_font = pygame.font.SysFont(None, 64)
game_over_font = pygame.font.SysFont(None, 48)

# ЗВУКИ
pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
pygame.mixer.set_num_channels(32)

try:
    death_sound = pygame.mixer.Sound("death_sound.mp3")
    shoot_sound = pygame.mixer.Sound("shoot_sound.mp3")
    death_laser_sound = pygame.mixer.Sound("death_laser_sound.mp3")
    death_sound.set_volume(0.2)
    shoot_sound.set_volume(0.2)
    death_laser_sound.set_volume(0.6)
except pygame.error as e:
    print(f"⚠️ Не удалось загрузить звук: {e}")
    death_sound = None
    shoot_sound = None
    death_laser_sound = None

try:
    pygame.mixer.music.load("music.wav")
    pygame.mixer.music.set_volume(0.6)
    pygame.mixer.music.play(-1)
except pygame.error as e:
    print(f"⚠️ Не удалось загрузить музыку: {e}")

# ЦВЕТА
BACKGROUND = (20, 20, 35)
PLAYER_COLOR = (100, 200, 255)
RAY_COLOR = (100, 255, 200)
TEXT_COLOR = (220, 220, 255)
BUTTON_COLOR = (80, 180, 255)
BUTTON_HOVER = (120, 220, 255)
FLOOR_COLOR = (40, 40, 60)

def get_enemy_color(enemy):
    if enemy['type'] == 'basic':
        return (255, 80, 80)
    elif enemy['type'] == 'armored':
        return (100, 100, 200)
    elif enemy['type'] == 'runner':
        return (255, 255, 255)
    return (200, 200, 200)

# ГЛОБАЛЬНЫЕ ПЕРЕМЕННЫЕ
player_size = 30
player_speed = 6
player_x = 0
player_y = 0
enemies = []
spawn_timer = 0
session_score = 0
money = 0
start_time = 0
last_shot_time = 0
ray_flash = None
laser_trails = []
menu_enemies = []
menu_spawn_timer = 0
fullscreen = False
music_volume = 0.6
shoot_volume = 0.2
death_volume = 0.2
laser_warning = None
active_death_laser = None
last_laser_time = 0
state = "main_menu"
money = 0
shot_cooldown_ms = 900
player_damage = 1.0
upgrade_level = 0

global_stats = load_save()

# Применяем сохранённые настройки
music_volume = global_stats["music_volume"]
shoot_volume = global_stats["shoot_volume"]
death_volume = global_stats["death_volume"]
fullscreen = global_stats["fullscreen"]

if shoot_sound:
    shoot_sound.set_volume(shoot_volume)
if death_sound:
    death_sound.set_volume(death_volume)
pygame.mixer.music.set_volume(music_volume)

if fullscreen:
    screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.FULLSCREEN)

# -------------------------------------- ПЕРЕЗАПУСК ПРОЦЕССА ИГРЫ ВНИМАНИЕ!!!!!!
def reset_game():
    global player_x, player_y, enemies, spawn_timer, money, upgrade_level, shot_cooldown_ms, session_score, player_damage, start_time, last_shot_time, ray_flash, laser_trails, menu_enemies
    player_x = WIDTH // 2 - player_size // 2
    player_y = HEIGHT // 2 - player_size // 2
    enemies = []
    spawn_timer = 0
    session_score = 0
    start_time = pygame.time.get_ticks()
    last_shot_time = 0
    shot_cooldown_ms = 900
    player_damage = 1.0
    ray_flash = None
    laser_trails = []
    menu_enemies = []
    money = 0
    upgrade_level = 0

reset_game()

# ------------------------------------------------------------ ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
def spawn_enemy(enemy_type="basic"):
    side = random.choice(['top', 'bottom', 'left', 'right'])
    if side == 'top':
        x = random.randint(0, WIDTH)
        y = -30
    elif side == 'bottom':
        x = random.randint(0, WIDTH)
        y = HEIGHT
    elif side == 'left':
        x = -30
        y = random.randint(0, HEIGHT)
    else:
        x = WIDTH
        y = random.randint(0, HEIGHT)
    if enemy_type == "basic":
        return {'x': x, 'y': y, 'size': 100, 'speed': 2, 'type': 'basic', 'hp': 2, 'score_value': 10}
    elif enemy_type == "armored":
        return {'x': x, 'y': y, 'size': 80, 'speed': 1, 'type': 'armored', 'hp': 3, 'score_value': 15}
    elif enemy_type == "runner":
        return {'x': x, 'y': y, 'size': 40, 'speed': 7, 'type': 'runner', 'hp': 1, 'score_value': 15}
    elif enemy_type == "basic+":
        return {'x': x, 'y': y, 'size': 90, 'speed': 2.5, 'type': 'basic+', 'hp': 3, 'score_value': 20}
    elif enemy_type == "armored+":
        return {'x': x, 'y': y, 'size': 80, 'speed': 1.5, 'type': 'armored+', 'hp': 4, 'score_value': 25}
    elif enemy_type == "runner+":
        return {'x': x, 'y': y, 'size': 40, 'speed': 7.5, 'type': 'runner+', 'hp': 2, 'score_value': 35}
    else:
        print(f"⚠️ Неизвестный тип врага: {enemy_type}")
        return {'x': 0, 'y': 0, 'size': 50, 'speed': 1, 'type': 'basic', 'hp': 1, 'score_value': 0}

def spawn_menu_enemy():
    x = random.randint(0, WIDTH - 100)
    y = random.randint(0, HEIGHT - 100)
    dx = random.choice([-2, 2])
    dy = random.choice([-2, 2])
    return {
        'x': x,
        'y': y,
        'size': 100,
        'type': 'basic',
        'speed_x': dx,
        'speed_y': dy,
        'score_value': 0
    }

def check_collision(x1, y1, size1, x2, y2, size2):
    return (x1 < x2 + size2 and x1 + size1 > x2 and
            y1 < y2 + size2 and y1 + size1 > y2)

def toggle_fullscreen():
    global fullscreen, screen
    fullscreen = not fullscreen
    global_stats["fullscreen"] = fullscreen
    if fullscreen:
        screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.FULLSCREEN)
    else:
        screen = pygame.display.set_mode((WIDTH, HEIGHT))
    save_stats(global_stats)

def random_point_on_edge(exclude_edge=None):
    edges = ['top', 'bottom', 'left', 'right']
    if exclude_edge:
        edges = [e for e in edges if e != exclude_edge]
    edge = random.choice(edges)
    if edge == 'top':
        return (random.randint(0, WIDTH), 0)
    elif edge == 'bottom':
        return (random.randint(0, WIDTH), HEIGHT)
    elif edge == 'left':
        return (0, random.randint(0, HEIGHT))
    else:
        return (WIDTH, random.randint(0, HEIGHT))

def ray_hits_enemy(ray_start, ray_end, enemy):
    ex = enemy['x'] + enemy['size'] / 2
    ey = enemy['y'] + enemy['size'] / 2
    x0, y0 = ray_start
    x1, y1 = ray_end
    dx = x1 - x0
    dy = y1 - y0
    if abs(dx) < 1e-6 and abs(dy) < 1e-6:
        return False
    t = ((ex - x0) * dx + (ey - y0) * dy) / (dx*dx + dy*dy)
    if t < 0 or t > 1:
        return False
    closest_x = x0 + t * dx
    closest_y = y0 + t * dy
    dist = math.hypot(closest_x - ex, closest_y - ey)
    return dist <= enemy['size'] / 2

def line_intersects_rect(line_start, line_end, rect):
    x, y, w, h = rect
    rect_lines = [
        ((x, y), (x + w, y)),
        ((x + w, y), (x + w, y + h)),
        ((x + w, y + h), (x, y + h)),
        ((x, y + h), (x, y))
    ]
    for r_start, r_end in rect_lines:
        if lines_intersect(line_start, line_end, r_start, r_end):
            return True
    cx, cy = x + w/2, y + h/2
    if point_distance_to_segment((cx, cy), line_start, line_end) < 2:
        return True
    return False

def lines_intersect(a1, a2, b1, b2):
    def ccw(A, B, C):
        return (C[1] - A[1]) * (B[0] - A[0]) > (B[1] - A[1]) * (C[0] - A[0])
    return ccw(a1, b1, b2) != ccw(a2, b1, b2) and ccw(a1, a2, b1) != ccw(a1, a2, b2)

def point_distance_to_segment(p, a, b):
    ap = (p[0] - a[0], p[1] - a[1])
    ab = (b[0] - a[0], b[1] - a[1])
    ab2 = ab[0]**2 + ab[1]**2
    if ab2 == 0:
        return math.hypot(ap[0], ap[1])
    t = max(0, min(1, (ap[0]*ab[0] + ap[1]*ab[1]) / ab2))
    proj = (a[0] + t*ab[0], a[1] + t*ab[1])
    return math.hypot(p[0] - proj[0], p[1] - proj[1])

def format_time(seconds):
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    if hours > 0:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    else:
        return f"{minutes}:{secs:02d}"

# ОСНОВНОЙ ЦИКЛ
clock = pygame.time.Clock()
running = True

while running:
    current_time = pygame.time.get_ticks()
    mouse_pos = pygame.mouse.get_pos()
    mouse_pressed = False

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                mouse_pressed = True

    if state == "playing":
        # УПРАВЛЕНИЕ
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            player_x -= player_speed
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            player_x += player_speed
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            player_y -= player_speed
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            player_y += player_speed
        if keys[pygame.K_SPACE]:
            next_cost = int(100 * (1.5 ** upgrade_level))
            if money >= next_cost:
                money -= next_cost
                upgrade_level += 1
                shot_cooldown_ms = max(100, 1000 - upgrade_level * 100)
                player_damage = 1.0 + upgrade_level * 0.2
                global_stats["upgrade_level"] = upgrade_level
                save_stats(global_stats)
        player_x = max(0, min(WIDTH - player_size, player_x))
        player_y = max(0, min(HEIGHT - player_size, player_y))

        # ВЫСТРЕЛ
        if mouse_pressed:
            if current_time - last_shot_time >= shot_cooldown_ms:
                px = player_x + player_size / 2
                py = player_y + player_size / 2
                mx, my = mouse_pos
                angle = math.atan2(my - py, mx - px)
                end_x = px + math.cos(angle) * 2000
                end_y = py + math.sin(angle) * 2000
                ray_flash = ((px, py), (end_x, end_y), 10)
                laser_trails.append({
                    'start': (px, py),
                    'end': (end_x, end_y),
                    'creation_time': current_time,
                    'duration': 1000
                })
                if shoot_sound:
                    shoot_sound.play()
                enemies_sorted = sorted(
                    enemies,
                    key=lambda e: math.hypot(
                        (e['x'] + e['size']/2) - px,
                        (e['y'] + e['size']/2) - py
                    )
                )
                for enemy in enemies_sorted:
                    if ray_hits_enemy((px, py), (end_x, end_y), enemy):
                        enemy['hp'] -= player_damage
                        if enemy['hp'] <= 0:
                            score_to_add = enemy.get('score_value', 10)
                            session_score += score_to_add
                            money += score_to_add
                            enemies.remove(enemy)
                            if death_sound:
                                death_sound.play()
                last_shot_time = current_time

        # СМЕРТЕЛЬНЫЕ ЛАЗЕРЫ
        current_time_ms = pygame.time.get_ticks()
        if current_time_ms - last_laser_time >= 6000:
            p1 = random_point_on_edge()
            if p1[0] == 0: edge1 = 'left'
            elif p1[0] == WIDTH: edge1 = 'right'
            elif p1[1] == 0: edge1 = 'top'
            else: edge1 = 'bottom'
            p2 = random_point_on_edge(exclude_edge=edge1)
            laser_warning = {
                'start': p1,
                'end': p2,
                'start_time': current_time_ms
            }
            active_death_laser = None
            last_laser_time = current_time_ms

        if laser_warning and current_time_ms - laser_warning['start_time'] >= 1200:
            active_death_laser = {
                'start': laser_warning['start'],
                'end': laser_warning['end'],
                'activation_time': current_time_ms
            }
            laser_warning = None

        if active_death_laser:
            if line_intersects_rect(
                active_death_laser['start'],
                active_death_laser['end'],
                (player_x, player_y, player_size, player_size)
            ):
                global_stats["total_deaths"] += 1
                global_stats["total_score"] += session_score
                global_stats["total_playtime_seconds"] += (current_time_ms - start_time) // 1000
                global_stats["sessions_played"] += 1
                if session_score > global_stats["best_session_score"]:
                    global_stats["best_session_score"] = session_score
                save_stats(global_stats)
                state = "game_over"
                final_score = session_score
                final_time = (current_time_ms - start_time) // 1000
                active_death_laser = None

        if active_death_laser:
            if current_time_ms - active_death_laser['activation_time'] > 200:
                active_death_laser = None
                death_laser_sound.play()

        # СПАВН ВРАГОВ
        spawn_timer += 1

        if upgrade_level == 0:
            available_types = ["basic"]
            spawn_interval = 120
        elif upgrade_level == 1:
            available_types = ["basic", "armored"]
            spawn_interval = 100
        elif upgrade_level == 2:
            available_types = ["armored", "runner"]
            spawn_interval = 80
        elif upgrade_level >= 3:
            available_types = ["basic+", "runner+", "basic", "armored+"]
            spawn_interval = 80
        else:
            available_types = ["basic"]
            spawn_interval = 120

        if spawn_timer >= spawn_interval:
            etype = random.choice(available_types)
            enemies.append(spawn_enemy(etype))
            spawn_timer = 0

        # ДВИЖЕНИЕ ВРАГОВ
        px = player_x + player_size / 2
        py = player_y + player_size / 2
        for enemy in enemies[:]:
            ex = enemy['x'] + enemy['size']/2
            ey = enemy['y'] + enemy['size']/2
            dx = px - ex
            dy = py - ey
            dist = max(math.hypot(dx, dy), 0.1)
            enemy['x'] += dx / dist * enemy['speed']
            enemy['y'] += dy / dist * enemy['speed']
            if check_collision(player_x, player_y, player_size, enemy['x'], enemy['y'], enemy['size']):
                global_stats["total_deaths"] += 1
                global_stats["total_score"] += session_score
                global_stats["total_playtime_seconds"] += (current_time - start_time) // 1000
                global_stats["sessions_played"] += 1
                if session_score > global_stats["best_session_score"]:
                    global_stats["best_session_score"] = session_score
                save_stats(global_stats)
                state = "game_over"
                final_score = session_score
                final_time = (current_time - start_time) // 1000

        # ОБНОВЛЕНИЕ ЭФФЕКТОВ
        if ray_flash:
            ray_flash = (ray_flash[0], ray_flash[1], ray_flash[2] - 1)
            if ray_flash[2] <= 0:
                ray_flash = None
        laser_trails = [trail for trail in laser_trails if current_time - trail['creation_time'] < trail['duration']]

        # РЕНДЕР ИГРЫ
        screen.fill(BACKGROUND)
        pygame.draw.rect(screen, FLOOR_COLOR, (0, 0, WIDTH, HEIGHT))
        if laser_trails:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            for trail in laser_trails:
                age = current_time - trail['creation_time']
                alpha = int(200 * (1 - age / trail['duration']))
                trail_color = (177, 99, 255, alpha)
                pygame.draw.line(overlay, trail_color, trail['start'], trail['end'], 12)
            screen.blit(overlay, (0, 0))
        if ray_flash:
            start, end, _ = ray_flash
            pygame.draw.line(screen, RAY_COLOR, start, end, 4)
        pygame.draw.rect(screen, PLAYER_COLOR, (player_x, player_y, player_size, player_size))
        for enemy in enemies:
            color = get_enemy_color(enemy)
            pygame.draw.rect(screen, color, (enemy['x'], enemy['y'], enemy['size'], enemy['size']))

        # UI
        elapsed_seconds = (current_time - start_time) // 1000
        kill_text = font.render(f"Очки: {session_score}", True, TEXT_COLOR)
        time_text = font.render(f"Время: {format_time(elapsed_seconds)}", True, TEXT_COLOR)
        money_text = font.render(f"Монеты: {money}", True, TEXT_COLOR)
        help_text = font.render(f"Чтобы увеличить уровень нажмите Space", True, TEXT_COLOR)
        screen.blit(kill_text, (20, 20))
        screen.blit(time_text, (20, 60))
        screen.blit(money_text, (20, 100))
        screen.blit(help_text, (20, 140))


        next_cost = int(100 * (1.5 ** upgrade_level))
        upgrade_info = [
            f"lvl:{upgrade_level}",
            f"Rld: {shot_cooldown_ms} мс",
            f"Dmg: {player_damage:.1f}", # 1234567
            f"Nlvl: {next_cost}"
        ]
        panel_x = WIDTH - 160
        panel_y = HEIGHT // 2 - 80
        for i, line in enumerate(upgrade_info):
            txt = font.render(line, True, TEXT_COLOR)
            screen.blit(txt, (panel_x, panel_y + i * 40))

        # ОТРИСОВКА ЛАЗЕРОВ
        if laser_warning:
            age = current_time_ms - laser_warning['start_time']
            alpha = int(150 + 105 * math.sin(age / 200))
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            pygame.draw.line(overlay, (0, 255, 0, alpha), laser_warning['start'], laser_warning['end'], 8)
            screen.blit(overlay, (0, 0))
        if active_death_laser:
            pygame.draw.line(screen, (255, 50, 50), active_death_laser['start'], active_death_laser['end'], 15)

    elif state == "main_menu":
        screen.fill((15, 15, 30))

        # СИМУЛЯЦИЯ В МЕНЮ
        menu_spawn_timer += 1
        if menu_spawn_timer >= 180:
            if len(menu_enemies) < 5:
                menu_enemies.append(spawn_menu_enemy())
            menu_spawn_timer = 0

        for enemy in menu_enemies[:]:
            enemy['x'] += enemy['speed_x']
            enemy['y'] += enemy['speed_y']
            if enemy['x'] <= 0 or enemy['x'] + enemy['size'] >= WIDTH:
                enemy['speed_x'] *= -1
            if enemy['y'] <= 0 or enemy['y'] + enemy['size'] >= HEIGHT:
                enemy['speed_y'] *= -1
            for other in menu_enemies:
                if enemy is not other and check_collision(enemy['x'], enemy['y'], enemy['size'],
                                                          other['x'], other['y'], other['size']):
                    enemy['speed_x'] *= -1
                    enemy['speed_y'] *= -1
                    other['speed_x'] *= -1
                    other['speed_y'] *= -1

        for enemy in menu_enemies:
            color = get_enemy_color(enemy)
            pygame.draw.rect(screen, color, (enemy['x'], enemy['y'], enemy['size'], enemy['size']))

        # ИНТЕРФЕЙС МЕНЮ
        title = big_font.render("CYBER - ARENA", True, (100, 255, 255))
        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, HEIGHT // 2 - 150))
        play_btn = pygame.Rect(WIDTH // 2 - 120, HEIGHT // 2 - 20, 240, 50)
        settings_btn = pygame.Rect(WIDTH // 2 - 120, HEIGHT // 2 + 50, 240, 50)
        help_btn = pygame.Rect(WIDTH // 2 - 120, HEIGHT // 2 + 120, 240, 50)
        for btn, text in [(play_btn, "Играть"), (settings_btn, "Настройки"), (help_btn, "Справка")]:
            hover = btn.collidepoint(mouse_pos)
            color = BUTTON_HOVER if hover else BUTTON_COLOR
            pygame.draw.rect(screen, color, btn, border_radius=12)
            txt = font.render(text, True, (20, 20, 30))
            screen.blit(txt, (btn.centerx - txt.get_width() // 2, btn.centery - txt.get_height() // 2))
        if mouse_pressed:
            if play_btn.collidepoint(mouse_pos):
                state = "playing"
                reset_game()
            elif settings_btn.collidepoint(mouse_pos):
                state = "settings"
            elif help_btn.collidepoint(mouse_pos):
                state = "help"

    elif state == "settings":
        screen.fill((20, 20, 40))
        title = big_font.render("НАСТРОЙКИ", True, (100, 255, 255))
        screen.blit(title, (WIDTH//2 - title.get_width()//2, 100))
        y = 200

        music_text = font.render(f"Музыка: {int(music_volume * 100)}%", True, TEXT_COLOR)
        screen.blit(music_text, (WIDTH//2 - music_text.get_width()//2, y))
        dec_music = pygame.Rect(WIDTH//2 - 150, y, 40, 40)
        inc_music = pygame.Rect(WIDTH//2 + 110, y, 40, 40)
        pygame.draw.rect(screen, BUTTON_COLOR, dec_music)
        pygame.draw.rect(screen, BUTTON_COLOR, inc_music)
        screen.blit(font.render("-", True, (20,20,30)), (dec_music.centerx - 8, dec_music.centery - 12))
        screen.blit(font.render("+", True, (20,20,30)), (inc_music.centerx - 8, inc_music.centery - 12))
        y += 60

        shoot_text = font.render(f"Выстрел: {int(shoot_volume * 100)}%", True, TEXT_COLOR)
        screen.blit(shoot_text, (WIDTH//2 - shoot_text.get_width()//2, y))
        dec_shoot = pygame.Rect(WIDTH//2 - 150, y, 40, 40)
        inc_shoot = pygame.Rect(WIDTH//2 + 110, y, 40, 40)
        pygame.draw.rect(screen, BUTTON_COLOR, dec_shoot)
        pygame.draw.rect(screen, BUTTON_COLOR, inc_shoot)
        screen.blit(font.render("-", True, (20,20,30)), (dec_shoot.centerx - 8, dec_shoot.centery - 12))
        screen.blit(font.render("+", True, (20,20,30)), (inc_shoot.centerx - 8, inc_shoot.centery - 12))
        y += 60

        death_text = font.render(f"Смерть: {int(death_volume * 100)}%", True, TEXT_COLOR)
        screen.blit(death_text, (WIDTH//2 - death_text.get_width()//2, y))
        dec_death = pygame.Rect(WIDTH//2 - 150, y, 40, 40)
        inc_death = pygame.Rect(WIDTH//2 + 110, y, 40, 40)
        pygame.draw.rect(screen, BUTTON_COLOR, dec_death)
        pygame.draw.rect(screen, BUTTON_COLOR, inc_death)
        screen.blit(font.render("-", True, (20,20,30)), (dec_death.centerx - 8, dec_death.centery - 12))
        screen.blit(font.render("+", True, (20,20,30)), (inc_death.centerx - 8, inc_death.centery - 12))
        y += 60

        fs_text = font.render("Полноэкранный режим", True, TEXT_COLOR)
        screen.blit(fs_text, (WIDTH//2 - fs_text.get_width()//2, y))
        fs_btn = pygame.Rect(WIDTH//2 - 100, y + 40, 200, 50)
        fs_label = "ВКЛ" if fullscreen else "ВЫКЛ"
        pygame.draw.rect(screen, BUTTON_HOVER if fullscreen else BUTTON_COLOR, fs_btn)
        screen.blit(font.render(fs_label, True, (20,20,30)), (fs_btn.centerx - 20, fs_btn.centery - 15))
        y += 120

        back_btn = pygame.Rect(WIDTH//2 - 100, y, 200, 50)
        hover = back_btn.collidepoint(mouse_pos)
        pygame.draw.rect(screen, BUTTON_HOVER if hover else BUTTON_COLOR, back_btn, border_radius=10)
        back_text = font.render("Назад", True, (20,20,30))
        screen.blit(back_text, (back_btn.centerx - back_text.get_width()//2, back_btn.centery - back_text.get_height()//2))

        if mouse_pressed:
            if inc_music.collidepoint(mouse_pos) and music_volume < 1.0:
                music_volume = round(music_volume + 0.1, 1)
                pygame.mixer.music.set_volume(music_volume)
                global_stats["music_volume"] = music_volume
                save_stats(global_stats)
            elif dec_music.collidepoint(mouse_pos) and music_volume > 0.0:
                music_volume = round(music_volume - 0.1, 1)
                pygame.mixer.music.set_volume(music_volume)
                global_stats["music_volume"] = music_volume
                save_stats(global_stats)
            if inc_shoot.collidepoint(mouse_pos) and shoot_volume < 1.0:
                shoot_volume = round(shoot_volume + 0.1, 1)
                if shoot_sound:
                    shoot_sound.set_volume(shoot_volume)
                global_stats["shoot_volume"] = shoot_volume
                save_stats(global_stats)
            elif dec_shoot.collidepoint(mouse_pos) and shoot_volume > 0.0:
                shoot_volume = round(shoot_volume - 0.1, 1)
                if shoot_sound:
                    shoot_sound.set_volume(shoot_volume)
                global_stats["shoot_volume"] = shoot_volume
                save_stats(global_stats)
            if inc_death.collidepoint(mouse_pos) and death_volume < 1.0:
                death_volume = round(death_volume + 0.1, 1)
                if death_sound:
                    death_sound.set_volume(death_volume)
                global_stats["death_volume"] = death_volume
                save_stats(global_stats)
            elif dec_death.collidepoint(mouse_pos) and death_volume > 0.0:
                death_volume = round(death_volume - 0.1, 1)
                if death_sound:
                    death_sound.set_volume(death_volume)
                global_stats["death_volume"] = death_volume
                save_stats(global_stats)
            if fs_btn.collidepoint(mouse_pos):
                toggle_fullscreen()
            if back_btn.collidepoint(mouse_pos):
                state = "main_menu"

    elif state == "help":
        screen.fill((20, 25, 50))
        title = big_font.render("СПРАВКА", True, (100, 255, 255))
        screen.blit(title, (WIDTH//2 - title.get_width()//2, 80))
        lines = [
            "Управление:",
            "• WASD / стрелки — движение",
            "• ЛКМ — выстрел",
            "",
            "Связь со мной:",
            "• Сайт: https://adekvat1.github.io/server/",
            "• YouTube: @Adekvat_2008",
            "• Telegram: https://t.me/GniloyKartofel2025",
            "• Почта: kerelchickphone@gmail.com"
        ]
        y = 180
        for line in lines:
            txt = font.render(line, True, TEXT_COLOR)
            screen.blit(txt, (WIDTH//2 - txt.get_width()//2, y))
            y += 40
        back_btn = pygame.Rect(WIDTH//2 - 100, HEIGHT - 100, 200, 50)
        hover = back_btn.collidepoint(mouse_pos)
        pygame.draw.rect(screen, BUTTON_HOVER if hover else BUTTON_COLOR, back_btn, border_radius=10)
        back_text = font.render("Назад", True, (20,20,30))
        screen.blit(back_text, (back_btn.centerx - back_text.get_width()//2, back_btn.centery - back_text.get_height()//2))
        if mouse_pressed and back_btn.collidepoint(mouse_pos):
            state = "main_menu"

    elif state == "game_over":
        screen.fill((10, 10, 20))
        over_text = big_font.render("ИГРА ОКОНЧЕНА", True, (255, 100, 100))
        score_text = game_over_font.render(f"Очков: {final_score}", True, TEXT_COLOR)
        time_text = game_over_font.render(f"Время: {format_time(final_time)}", True, TEXT_COLOR)
        total_text = font.render(f"Всего: {global_stats['total_score']} очков, {global_stats['total_deaths']} смертей", True, TEXT_COLOR)
        best_text = font.render(f"Рекорд: {global_stats['best_session_score']}", True, TEXT_COLOR)
        y_offset = HEIGHT // 2 - 120
        screen.blit(over_text, (WIDTH//2 - over_text.get_width()//2, y_offset))
        y_offset += over_text.get_height() + 10
        screen.blit(score_text, (WIDTH//2 - score_text.get_width()//2, y_offset))
        y_offset += score_text.get_height() + 5
        screen.blit(time_text, (WIDTH//2 - time_text.get_width()//2, y_offset))
        y_offset += time_text.get_height() + 5
        screen.blit(total_text, (WIDTH//2 - total_text.get_width()//2, y_offset))
        y_offset += total_text.get_height() + 5
        screen.blit(best_text, (WIDTH//2 - best_text.get_width()//2, y_offset))

        restart_btn = pygame.Rect(WIDTH // 2 - 100, HEIGHT // 2 + 90, 200, 50)
        menu_btn = pygame.Rect(WIDTH // 2 - 100, HEIGHT // 2 + 150, 200, 50)
        for btn, text in [(restart_btn, "Заново"), (menu_btn, "В меню")]:
            hover = btn.collidepoint(mouse_pos)
            color = BUTTON_HOVER if hover else BUTTON_COLOR
            pygame.draw.rect(screen, color, btn, border_radius=10)
            txt = font.render(text, True, (20, 20, 30))
            screen.blit(txt, (btn.centerx - txt.get_width()//2, btn.centery - txt.get_height()//2))
        if mouse_pressed:
            if restart_btn.collidepoint(mouse_pos):
                state = "playing"
                reset_game()
            elif menu_btn.collidepoint(mouse_pos):
                state = "main_menu"

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
sys.exit()