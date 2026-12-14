import random, pygame, os, math

os.chdir(os.path.dirname(os.path.abspath(__file__)))

pygame.init()
screen = pygame.display.set_mode((1440, 720))
pygame.display.set_caption("Zombie Survival")
clock = pygame.time.Clock()
font = pygame.font.SysFont("Arial", 28)
big_font = pygame.font.SysFont("Arial", 60)
pygame.mouse.set_visible(True)


# Constants
PLAYER_SPEED = 15
BULLET_SPEED = 50
PLAYER_HEALTH = 100
SCORE = 0
ZOMBIE_SPAWN_INTERVAL = 1
SPAWN_RATE_MULTIPLIER = 1.5
INITIAL_ZOMBIES = 5
BASE_MAX_ZOMBIES = 20
ZOMBIES_PER_LEVEL = 20

#Lists
bullets = []
zombies = []
heart = None

player_model = pygame.transform.scale_by(pygame.image.load("survivor-idle_rifle_0.png"), 1/3)
zombie_model = pygame.transform.scale_by(pygame.image.load("zombie_rest_position.png"), 1/3)
crosshair = pygame.transform.scale_by(pygame.image.load("crosshair.png"), 1/10)
bullet_model = pygame.transform.scale_by(pygame.image.load("bullet.png"), 1/10)
heart_model = pygame.transform.scale_by(pygame.image.load("heart.jpg"), 1/10)


player_pos = pygame.Vector2(screen.get_width() / 2, screen.get_height() / 2)
crosshair_pos = pygame.Vector2(pygame.mouse.get_pos())
player_health = PLAYER_HEALTH
shoot_cooldown = 0
spawn_timer = 0
player_angle = 0
level = 1
max_zombies = BASE_MAX_ZOMBIES
zombies_spawned = 0
waiting_for_start = False
next_level = 2
game_started = False
start_button = pygame.Rect(0, 0, 220, 70)
start_button.center = (screen.get_width() / 2, screen.get_height() / 2 + 100)
menu_button = pygame.Rect(0, 0, 220, 70)
menu_button.center = (screen.get_width() / 2, screen.get_height() / 2 + 100)


def direction_to_angle(direction, base_angle=0):
    return math.degrees(math.atan2(-direction.y, direction.x)) + base_angle


def rotate_and_position(surface, angle, position):
    rotated_surface = pygame.transform.rotate(surface, angle)
    return rotated_surface, rotated_surface.get_rect(topleft=position)


# Spawn zombies
def spawn_zombie():
    while True:
        side = random.randint(0, 3)
        zombie_width = zombie_model.get_width()
        zombie_height = zombie_model.get_height()

        if side == 0:
            pos = (random.randint(-zombie_width, screen.get_width()),-zombie_height,)
        elif side == 1:
            pos = (random.randint(-zombie_width, screen.get_width()),screen.get_height(),)
        elif side == 2:
            pos = (-zombie_width,random.randint(-zombie_height, screen.get_height()),)
        else:
            pos = (screen.get_width(),random.randint(-zombie_height, screen.get_height()),)

        if pygame.Vector2(pos).distance_to(player_pos) > 200:
            return {
                "pos": pygame.Vector2(pos),
                "speed": random.uniform(1.0, 1.8) * (1.1 ** (level - 1)),
                "angle": 0,
                "rect": zombie_model.get_rect(topleft=pos),}


def menu_screen():
    screen.fill("black")
    title = big_font.render("Zombie Survival", True, "white")
    screen.blit(
        title,
        title.get_rect(center=(screen.get_width() / 2, screen.get_height() / 2 - 80)),
    )
    pygame.draw.rect(screen, "white", start_button)
    button_text = font.render("START", True, "black")
    screen.blit(
        button_text,
        button_text.get_rect(center=start_button.center),
    )


def game_over_screen():
    pygame.mouse.set_visible(True)
    overlay = pygame.Surface((screen.get_width(), screen.get_height()))
    overlay.fill("black")
    screen.blit(overlay, overlay.get_rect(center=(screen.get_width() / 2, screen.get_height() / 2)))
    pygame.draw.rect(screen, "white", menu_button)
    title = big_font.render("GAME OVER", True, "red")
    screen.blit(title, title.get_rect(center=(screen.get_width() / 2, screen.get_height() / 2 - 70)))
    final_score = font.render(f"Final Score: {SCORE}", True, "white")
    screen.blit(final_score, final_score.get_rect(center=(screen.get_width() / 2, screen.get_height() / 2)))
    menu_text = font.render("MAIN MENU", True, "black")
    screen.blit(menu_text, menu_text.get_rect(center=menu_button.center))


def start_level(level_number):
    global level, max_zombies, zombies_spawned, spawn_timer
    global waiting_for_start, heart

    level = level_number
    max_zombies = BASE_MAX_ZOMBIES + (level - 1) * ZOMBIES_PER_LEVEL
    zombies.clear()
    zombies_spawned = 0
    spawn_timer = 0
    waiting_for_start = False
    heart = health_spawn() if level % 2 == 0 else None

    for _ in range(INITIAL_ZOMBIES):
        zombies.append(spawn_zombie())
        zombies_spawned += 1


def reset_to_menu():
    global player_health, SCORE, level, max_zombies, zombies_spawned
    global waiting_for_start, next_level, game_started, game_over
    global spawn_timer, shoot_cooldown, player_angle, heart

    game_started = False
    game_over = False
    player_health = PLAYER_HEALTH
    SCORE = 0
    level = 1
    max_zombies = BASE_MAX_ZOMBIES
    zombies_spawned = 0
    waiting_for_start = False
    next_level = 2
    spawn_timer = 0
    shoot_cooldown = 0
    player_angle = 0
    heart = None
    player_pos.update(screen.get_width() / 2, screen.get_height() / 2)
    crosshair_pos.update(pygame.mouse.get_pos())
    bullets.clear()
    zombies.clear()
    pygame.mouse.set_visible(True)


def get_spawn_interval():
    return ZOMBIE_SPAWN_INTERVAL / (
        SPAWN_RATE_MULTIPLIER ** (level - 1)
    )


def health_spawn():
    heart_pos = pygame.Vector2(
        random.randint(10, screen.get_width() - heart_model.get_width() - 10),
        random.randint(10, screen.get_height() - heart_model.get_height() - 10),
    )
    return {
        "pos": heart_pos,
        "rect": heart_model.get_rect(topleft=heart_pos),
    }


running = True
game_over = False
while running:
    # poll for events
    # pygame.QUIT event means the user clicked X to close your window
    dt = clock.tick(120) / 1000
    shoot_cooldown -= dt
    spawn_timer += dt
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif game_over:
            if (
                event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 1
                and menu_button.collidepoint(event.pos)
            ):
                reset_to_menu()
        elif not game_started:
            if (
                event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 1
                and start_button.collidepoint(event.pos)
            ):
                game_started = True
                pygame.mouse.set_visible(False)
                start_level(level)
        elif waiting_for_start:
            if (
                event.type == pygame.KEYDOWN
                and event.key in (pygame.K_RETURN, pygame.K_SPACE)
            ):
                start_level(next_level)
            elif (
                event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 1
                and start_button.collidepoint(event.pos)
            ):
                start_level(next_level)

    if not game_started:
        menu_screen()
        pygame.display.flip()
        clock.tick(60)
        continue

    if waiting_for_start:
        screen.fill("black")
        title = big_font.render(f"Next Level: {next_level}", True, "white")
        screen.blit(
            title,
            title.get_rect(center=(screen.get_width() / 2, screen.get_height() / 2 - 80)),
        )
        instructions = font.render(
            "Press ENTER, SPACE, or click START",
            True,
            "white",
        )
        screen.blit(
            instructions,
            instructions.get_rect(
                center=(screen.get_width() / 2, screen.get_height() / 2)
            ),
        )
        pygame.draw.rect(screen, "white", start_button)
        button_text = font.render("START", True, "black")
        screen.blit(
            button_text,
            button_text.get_rect(center=start_button.center),
        )
        pygame.display.flip()
        clock.tick(120)
        continue

    if game_over:
        game_over_screen()
        pygame.display.flip()
        clock.tick(120)
        continue

    crosshair_pos.update(pygame.mouse.get_pos())

    keys = pygame.key.get_pressed()
    mouse_buttons = pygame.mouse.get_pressed()
    player_direction = pygame.Vector2()
    if keys[pygame.K_w]:
        player_direction.y -= 1
    if keys[pygame.K_s]:
        player_direction.y += 1
    if keys[pygame.K_a]:
        player_direction.x -= 1
    if keys[pygame.K_d]:
        player_direction.x += 1
    if player_direction.length_squared() > 0:
        player_angle = direction_to_angle(player_direction)
        player_pos += player_direction.normalize() * PLAYER_SPEED

    # fill the screen with a color to wipe away anything from last frame
    screen.fill("white")

    # HUD
    health_text = font.render(f"Health: {player_health:.2f}", True, "red")
    score_text = font.render(f"Score: {SCORE}", True, "black")
    level_text = font.render(f"Level: {level}", True, "black")
    zombie_count_text = font.render(
        f"Zombies: {zombies_spawned}/{max_zombies}",
        True,
        "black",
    )

    # Rendering objects
    player_surface, player_rect = rotate_and_position(
        player_model, player_angle, player_pos
    )
    screen.blit(player_surface, player_rect)
    for zombie in zombies:
        zombie_surface, _ = rotate_and_position(
            zombie_model, zombie["angle"], zombie["pos"]
        )
        screen.blit(zombie_surface, zombie["pos"])
    screen.blit(crosshair, crosshair.get_rect(center=pygame.mouse.get_pos()))
    for bullet in bullets:
        screen.blit(
            pygame.transform.rotate(bullet_model, bullet["angle"]),
            bullet["pos"],
        )
    if heart is not None:
        screen.blit(heart_model, heart["pos"])
    screen.blit(health_text, (10, 10))
    screen.blit(score_text, (10, 50))
    screen.blit(level_text, (10, 90))
    screen.blit(zombie_count_text, (10, 130))

    if (
        (keys[pygame.K_SPACE] or mouse_buttons[0])
        and shoot_cooldown <= 0
    ):
        shoot_cooldown = 0.075
        aim = crosshair_pos - player_pos
        if aim.length_squared() > 0:
            aim = aim.normalize()
        else:
            aim = pygame.Vector2(0, -1)
        bullets.append({
            "pos": player_pos.copy(),
            "vel": aim * BULLET_SPEED,
            "rect": bullet_model.get_rect(topleft=player_pos),
            "angle": direction_to_angle(aim, -90),
        })
    
    # Update the position of bullets
    for bullet in bullets:
        bullet["pos"] += bullet["vel"]
        _, bullet["rect"] = rotate_and_position(
            bullet_model, bullet["angle"], bullet["pos"]
        )

        if not(0 <= bullet["pos"].x <= screen.get_width() and 0 <= bullet["pos"].y <= screen.get_height()):
            bullets.remove(bullet)
        
    if (
        spawn_timer >= get_spawn_interval()
        and zombies_spawned < max_zombies
    ):
        zombies.append(spawn_zombie())
        zombies_spawned += 1
        spawn_timer = 0

    # Move zombies
    for zombie in zombies:
        direction = player_pos - zombie["pos"]
        if direction.length_squared() > 0:
            direction = direction.normalize()
            zombie["angle"] = direction_to_angle(direction)
        zombie["pos"] += direction * zombie["speed"]
        _, zombie["rect"] = rotate_and_position(
            zombie_model, zombie["angle"], zombie["pos"]
        )
        
        # Collision detection of zombies with player
        if player_rect.colliderect(zombie["rect"]):
            player_health -= 0.1
            if player_health <= 0:
                game_over = True
            continue

    if heart is not None and player_rect.colliderect(heart["rect"]):
        player_health = min(PLAYER_HEALTH, player_health + 25)
        heart = None
    
    # Collision detection of bullets with zombies
    for bullet in bullets:
        for zombie in zombies:
            if bullet["rect"].colliderect(zombie["rect"]):
                bullets.remove(bullet)
                zombies.remove(zombie)
                SCORE += 10
                break

    if zombies_spawned >= max_zombies and not zombies:
        waiting_for_start = True
        next_level = level + 1

    # Game over screen
    if game_over == True:
        game_over_screen()

    # flip() the display to put your work on screen
    pygame.display.flip()

    clock.tick(120)  # limits FPS to 60

pygame.quit()