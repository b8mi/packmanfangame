from collections import deque
from pathlib import Path
import json
import math
import random

import pygame

pygame.init()

WIDTH = 1000
HEIGHT = 800
TILE = 30
MAZE_X = (WIDTH - 21 * TILE) // 2
MAZE_Y = 145
FPS = 60

BG = (7, 12, 29)
PANEL = (12, 22, 48)
WALL = (17, 44, 91)
WALL_EDGE = (42, 133, 235)
DOT = (181, 220, 255)
YELLOW = (255, 220, 55)
WHITE = (242, 247, 255)
MUTED = (139, 164, 205)
BLUE = (44, 116, 255)
GREEN = (77, 230, 170)
RED = (255, 76, 105)

MAZE = [
    "#####################",
    "#.........#.........#",
    "#.###.###.#.###.###.#",
    "#.#...#...#...#...#.#",
    "#.#.###.#####.###.#.#",
    "#...................#",
    "#.###.#.#####.#.###.#",
    "#...#.#...#...#.#...#",
    "###.#.###.#.###.#.###",
    "#...#...........#...#",
    "###.#.###...###.#.###",
    "#...#.#.......#.#...#",
    "#.###.#.#####.#.###.#",
    "#.....#...#...#.....#",
    "#.#######.#.#######.#",
    "#.........#.........#",
    "#.###.###.#.###.###.#",
    "#.........#.........#",
    "#####################",
]

GRID_W = len(MAZE[0])
GRID_H = len(MAZE)
FLOOR = [
    (x, y)
    for y, row in enumerate(MAZE)
    for x, cell in enumerate(row)
    if cell != "#"
]
POWER_CELLS = {(1, 1), (19, 1), (1, 17), (19, 17)}
PLAYER_START = (9, 17)
GHOST_STARTS = [(9, 9), (10, 9), (11, 9), (10, 10)]
GHOST_COLORS = [
    (255, 77, 103),
    (255, 153, 68),
    (65, 220, 235),
    (190, 111, 255),
]
FRUIT_POS = (10, 5)
DIRS = [(1, 0), (-1, 0), (0, 1), (0, -1)]
ZERO = (0, 0)

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Maze Rush")
clock = pygame.time.Clock()

font = pygame.font.SysFont("consolas", 22, bold=True)
small = pygame.font.SysFont("consolas", 15, bold=True)
large = pygame.font.SysFont("consolas", 68, bold=True)
medium = pygame.font.SysFont("consolas", 30, bold=True)

data_path = Path(__file__).with_name("highscore.json")


def load_best():
    try:
        data = json.loads(data_path.read_text(encoding="utf-8"))
        return max(0, int(data.get("best", 0)))
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        return 0


best = load_best()
score = 0
lives = 3
level = 1
state = "menu"
pellets = set()
powers = set()
player = None
ghosts = []
power_time = 0.0
power_combo = 0
invuln = 0.0
fruit = None
fruit_timer = 9.0
fruit_life = 0.0
level_flash = 0.0
anim = 0.0


def add_score(points):
    global score, best
    score += points
    if score > best:
        best = score
        save_best()


def can_step(cell, direction):
    return is_open((cell[0] + direction[0], cell[1] + direction[1]))


def check_collisions():
    global lives, state, power_combo

    px, py = tile_pos(player)

    for ghost in ghosts:
        if ghost["wait"] > 0:
            continue

        gx, gy = tile_pos(ghost)
        if math.hypot(px - gx, py - gy) >= 0.62:
            continue

        if power_time > 0:
            points = 200 * (2 ** min(power_combo, 3))
            power_combo += 1
            add_score(points)
            ghost["cell"] = ghost["home"]
            ghost["dir"] = ZERO
            ghost["prog"] = 0.0
            ghost["wait"] = 1.2
        elif invuln <= 0:
            lives -= 1
            if lives <= 0:
                state = "over"
            else:
                reset_after_hit()
            return


def choose_ghost_dir(ghost, index):
    if power_time > 0:
        options = [d for d in DIRS if can_step(ghost["cell"], d)]
        reverse = (-ghost["dir"][0], -ghost["dir"][1])
        alternatives = [d for d in options if d != reverse]
        if alternatives:
            options = alternatives
        return random.choice(options) if options else ZERO

    return find_path_dir(ghost["cell"], ghost_target(index), ghost["dir"])


def collect_at(cell):
    global power_time, power_combo, fruit, fruit_timer, fruit_life
    global level, level_flash

    if cell in pellets:
        pellets.remove(cell)
        add_score(10)

    if cell in powers:
        powers.remove(cell)
        add_score(50)
        power_time = 8.0
        power_combo = 0

    if fruit == cell:
        fruit = None
        fruit_timer = 14.0
        fruit_life = 0.0
        add_score(150)

    if not pellets and not powers:
        level += 1
        make_level()
        level_flash = 1.8
        return True

    return False


def draw_ghost(ghost, index, now):
    tx, ty = tile_pos(ghost)
    cx = int(MAZE_X + (tx + 0.5) * TILE)
    cy = int(MAZE_Y + (ty + 0.5) * TILE)
    radius = 11

    color = GHOST_COLORS[index]
    if power_time > 0:
        color = BLUE
        if power_time < 2.0 and int(now * 8) % 2 == 0:
            color = WHITE

    pygame.draw.circle(screen, color, (cx, cy - 3), radius)
    pygame.draw.rect(screen, color, (cx - radius, cy - 3, radius * 2, 14))
    for i in range(3):
        px = cx - radius + 4 + i * 7
        pygame.draw.circle(screen, color, (px, cy + 10), 4)

    dx, dy = ghost["dir"]
    ox = int(dx * 2)
    oy = int(dy * 2)
    for ex in (cx - 4, cx + 4):
        pygame.draw.circle(screen, WHITE, (ex, cy - 4), 4)
        pygame.draw.circle(screen, (25, 43, 80), (ex + ox, cy - 4 + oy), 2)


def draw_menu():
    now = pygame.time.get_ticks() / 1000
    draw_scene(now)
    draw_overlay(
        "MAZE RUSH",
        "A neon maze chase",
        [
            "Collect every dot. Avoid the hunters.",
            "Power orbs let you turn the tables.",
            "ARROWS / WASD  MOVE     ESC  PAUSE",
            "ENTER  START",
            f"PERSONAL BEST  {best:06d}",
        ],
    )


def draw_overlay(title, subtitle, lines):
    shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    shade.fill((3, 7, 20, 205))
    screen.blit(shade, (0, 0))

    draw_text(title, large, YELLOW, WIDTH // 2, 285, True)
    draw_text(subtitle, medium, WHITE, WIDTH // 2, 350, True)

    y = 425
    for line in lines:
        draw_text(line, font, MUTED, WIDTH // 2, y, True)
        y += 38


def draw_player(now):
    if invuln > 0 and int(now * 12) % 2 == 0:
        return

    tx, ty = tile_pos(player)
    cx = int(MAZE_X + (tx + 0.5) * TILE)
    cy = int(MAZE_Y + (ty + 0.5) * TILE)
    radius = 12
    pygame.draw.circle(screen, YELLOW, (cx, cy), radius)

    dx, dy = player["dir"]
    angle = math.atan2(dy, dx) if player["dir"] != ZERO else 0.0
    mouth = 0.12 + 0.24 * abs(math.sin(now * 10))
    p1 = (cx + math.cos(angle - mouth) * radius, cy + math.sin(angle - mouth) * radius)
    p2 = (cx + math.cos(angle + mouth) * radius, cy + math.sin(angle + mouth) * radius)
    pygame.draw.polygon(screen, BG, [(cx, cy), p1, p2])


def draw_scene(now):
    screen.fill(BG)

    draw_text("SCORE", small, MUTED, MAZE_X, 28)
    draw_text(f"{score:06d}", font, WHITE, MAZE_X, 49)
    draw_text("BEST", small, MUTED, WIDTH // 2, 28, True)
    draw_text(f"{best:06d}", font, WHITE, WIDTH // 2, 49, True)
    draw_text(f"LEVEL {level}", font, GREEN, MAZE_X + GRID_W * TILE, 49)

    frame = pygame.Rect(MAZE_X - 9, MAZE_Y - 9, GRID_W * TILE + 18, GRID_H * TILE + 18)
    pygame.draw.rect(screen, PANEL, frame, border_radius=15)
    pygame.draw.rect(screen, (27, 61, 111), frame, 2, border_radius=15)

    for y, row in enumerate(MAZE):
        for x, cell in enumerate(row):
            px = MAZE_X + x * TILE
            py = MAZE_Y + y * TILE

            if cell == "#":
                rect = pygame.Rect(px + 3, py + 3, TILE - 6, TILE - 6)
                pygame.draw.rect(screen, WALL, rect, border_radius=7)
                pygame.draw.rect(screen, WALL_EDGE, rect, 1, border_radius=7)

    for x, y in pellets:
        cx = MAZE_X + x * TILE + TILE // 2
        cy = MAZE_Y + y * TILE + TILE // 2
        pygame.draw.circle(screen, DOT, (cx, cy), 3)

    pulse = 6 + int(2 * (0.5 + 0.5 * math.sin(now * 6)))
    for x, y in powers:
        cx = MAZE_X + x * TILE + TILE // 2
        cy = MAZE_Y + y * TILE + TILE // 2
        pygame.draw.circle(screen, (255, 244, 190), (cx, cy), pulse)
        pygame.draw.circle(screen, WHITE, (cx, cy), max(2, pulse - 3))

    if fruit is not None:
        fx = MAZE_X + fruit[0] * TILE + TILE // 2
        fy = MAZE_Y + fruit[1] * TILE + TILE // 2
        pygame.draw.circle(screen, RED, (fx, fy), 9)
        pygame.draw.ellipse(screen, GREEN, (fx + 1, fy - 12, 9, 5))

    for index, ghost in enumerate(ghosts):
        if ghost["wait"] <= 0:
            draw_ghost(ghost, index, now)

    draw_player(now)

    draw_text("LIVES", small, MUTED, MAZE_X, 735)
    for i in range(lives):
        pygame.draw.circle(screen, YELLOW, (MAZE_X + 82 + i * 25, 744), 8)

    draw_text("MOVE: ARROWS / WASD", small, MUTED, WIDTH // 2, 744, True)
    draw_text("PAUSE: ESC", small, MUTED, MAZE_X + GRID_W * TILE, 735, False)


def draw_text(value, face, color, x, y, center=False):
    image = face.render(str(value), True, color)
    rect = image.get_rect()
    if center:
        rect.center = (x, y)
    else:
        rect.topleft = (x, y)
    screen.blit(image, rect)


def find_path_dir(start, target, previous):
    target = nearest_open(target)
    queue = deque([(start, ZERO)])
    seen = {start}

    while queue:
        cell, first = queue.popleft()
        if cell == target:
            if first != ZERO:
                return first
            options = [d for d in DIRS if can_step(cell, d)]
            return random.choice(options) if options else ZERO

        directions = DIRS[:]
        random.shuffle(directions)

        if cell == start and previous != ZERO:
            reverse = (-previous[0], -previous[1])
            alternatives = [d for d in directions if d != reverse and can_step(cell, d)]
            if alternatives:
                directions = alternatives

        for direction in directions:
            nxt = (cell[0] + direction[0], cell[1] + direction[1])
            if is_open(nxt) and nxt not in seen:
                seen.add(nxt)
                queue.append((nxt, direction if first == ZERO else first))

    options = [d for d in DIRS if can_step(start, d)]
    return random.choice(options) if options else ZERO


def ghost_target(index):
    px, py = player["cell"]
    pdx, pdy = player["dir"]

    if index == 0:
        return player["cell"]
    if index == 1:
        return px + pdx * 4, py + pdy * 4
    if index == 2:
        rx, ry = ghosts[0]["cell"]
        return px + (px - rx) * 2, py + (py - ry) * 2

    if abs(ghosts[index]["cell"][0] - px) + abs(ghosts[index]["cell"][1] - py) > 7:
        return player["cell"]
    return (19, 17)


def is_open(cell):
    x, y = cell
    return 0 <= x < GRID_W and 0 <= y < GRID_H and MAZE[y][x] != "#"


def make_level():
    global pellets, powers, fruit, fruit_timer, fruit_life
    pellets = set(FLOOR) - POWER_CELLS - {PLAYER_START}
    powers = set(POWER_CELLS)
    fruit = None
    fruit_timer = 9.0
    fruit_life = 0.0
    reset_actors()


def make_mover(cell, direction=ZERO, wait=0.0):
    return {
        "cell": cell,
        "dir": direction,
        "next": direction,
        "prog": 0.0,
        "wait": wait,
        "home": cell,
    }


def move_ghost(ghost, index, dt):
    if ghost["wait"] > 0:
        ghost["wait"] = max(0.0, ghost["wait"] - dt)
        return

    if ghost["prog"] <= 0.0001:
        ghost["prog"] = 0.0
        ghost["dir"] = choose_ghost_dir(ghost, index)
        if not can_step(ghost["cell"], ghost["dir"]):
            ghost["dir"] = ZERO

    if ghost["dir"] == ZERO:
        return

    base = 3.55 + min(level - 1, 5) * 0.2
    speed = 2.65 if power_time > 0 else base
    ghost["prog"] += speed * dt

    while ghost["prog"] >= 1.0:
        ghost["cell"] = (
            ghost["cell"][0] + ghost["dir"][0],
            ghost["cell"][1] + ghost["dir"][1],
        )
        ghost["prog"] -= 1.0
        if not can_step(ghost["cell"], ghost["dir"]):
            ghost["dir"] = ZERO
            ghost["prog"] = 0.0
            break


def move_player(dt):
    if player["prog"] <= 0.0001:
        player["prog"] = 0.0
        if player["next"] != ZERO and can_step(player["cell"], player["next"]):
            player["dir"] = player["next"]
        if not can_step(player["cell"], player["dir"]):
            player["dir"] = ZERO

    if player["dir"] == ZERO:
        return False

    speed = 5.0 + min(level - 1, 4) * 0.25
    player["prog"] += speed * dt

    while player["prog"] >= 1.0:
        player["cell"] = (
            player["cell"][0] + player["dir"][0],
            player["cell"][1] + player["dir"][1],
        )
        player["prog"] -= 1.0

        if collect_at(player["cell"]):
            return True

        if player["next"] != ZERO and can_step(player["cell"], player["next"]):
            player["dir"] = player["next"]
        elif not can_step(player["cell"], player["dir"]):
            player["dir"] = ZERO
            player["prog"] = 0.0
            break

    return False


def nearest_open(target):
    return min(FLOOR, key=lambda p: abs(p[0] - target[0]) + abs(p[1] - target[1]))


def reset_actors():
    global player, ghosts, power_time, power_combo, invuln
    player = make_mover(PLAYER_START, (-1, 0))
    ghosts = [
        make_mover(cell, ZERO, i * 0.75)
        for i, cell in enumerate(GHOST_STARTS)
    ]
    power_time = 0.0
    power_combo = 0
    invuln = 1.2


def reset_after_hit():
    reset_actors()


def save_best():
    try:
        data_path.write_text(json.dumps({"best": best}, indent=2), encoding="utf-8")
    except OSError:
        pass


def start_game():
    global score, lives, level, state, level_flash
    score = 0
    lives = 3
    level = 1
    level_flash = 0.0
    make_level()
    state = "playing"


def tile_pos(mover):
    x, y = mover["cell"]
    dx, dy = mover["dir"]
    return x + dx * mover["prog"], y + dy * mover["prog"]


def update_fruit(dt):
    global fruit, fruit_timer, fruit_life

    if fruit is None:
        fruit_timer -= dt
        if fruit_timer <= 0:
            fruit = FRUIT_POS
            fruit_life = 7.0
    else:
        fruit_life -= dt
        if fruit_life <= 0:
            fruit = None
            fruit_timer = 13.0


def main():
    global state, anim, power_time, invuln, level_flash

    make_level()
    running = True
    directions = {
        pygame.K_LEFT: (-1, 0),
        pygame.K_a: (-1, 0),
        pygame.K_RIGHT: (1, 0),
        pygame.K_d: (1, 0),
        pygame.K_UP: (0, -1),
        pygame.K_w: (0, -1),
        pygame.K_DOWN: (0, 1),
        pygame.K_s: (0, 1),
    }

    while running:
        dt = min(clock.tick(FPS) / 1000.0, 0.05)
        now = pygame.time.get_ticks() / 1000

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            if event.type == pygame.KEYDOWN:
                if state == "menu":
                    if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        start_game()
                elif state == "playing":
                    if event.key == pygame.K_ESCAPE:
                        state = "paused"
                    elif event.key in directions:
                        player["next"] = directions[event.key]
                elif state == "paused":
                    if event.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE):
                        state = "playing"
                    elif event.key == pygame.K_q:
                        state = "menu"
                elif state == "over":
                    if event.key in (pygame.K_r, pygame.K_RETURN, pygame.K_SPACE):
                        start_game()
                    elif event.key == pygame.K_ESCAPE:
                        state = "menu"

        if state == "playing":
            anim += dt
            invuln = max(0.0, invuln - dt)
            power_time = max(0.0, power_time - dt)
            level_flash = max(0.0, level_flash - dt)

            level_changed = move_player(dt)
            if not level_changed:
                for index, ghost in enumerate(ghosts):
                    move_ghost(ghost, index, dt)
                update_fruit(dt)
                check_collisions()

        draw_scene(now)

        if state == "menu":
            draw_overlay(
                "MAZE RUSH",
                "A neon maze chase",
                [
                    "Collect every dot. Avoid the hunters.",
                    "Power orbs let you turn the tables.",
                    "ARROWS / WASD  MOVE     ESC  PAUSE",
                    "ENTER  START",
                    f"PERSONAL BEST  {best:06d}",
                ],
            )
        elif state == "paused":
            draw_overlay("PAUSED", "Take a breather", ["ENTER / SPACE  RESUME", "Q  MAIN MENU"])
        elif state == "over":
            draw_overlay(
                "GAME OVER",
                f"FINAL SCORE  {score:06d}",
                ["R / ENTER  PLAY AGAIN", "ESC  MAIN MENU", f"PERSONAL BEST  {best:06d}"],
            )
        elif level_flash > 0:
            draw_text(f"LEVEL {level}", medium, GREEN, WIDTH // 2, MAZE_Y + GRID_H * TILE // 2, True)

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
