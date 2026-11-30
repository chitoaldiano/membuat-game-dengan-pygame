"""
Pesawat Tempur: Galaxy Defense
Game pesawat tempur 2D dengan latar belakang luar angkasa paralaks,
musuh yang bisa ditembak mati, dan rintangan meteor jatuh.

Kontrol:
- Panah / WASD : Gerakkan pesawat
- Spasi / Klik : Tembak laser
- P / Esc      : Pause
- R / Enter    : Mulai ulang saat Game Over
"""

import array
import math
import os
import random
import sys
import pygame

# --- Konstanta Layar & Warna ---
WIDTH, HEIGHT = 800, 650
FPS = 60
HIGHSCORE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "highscore.txt")

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
CYAN = (0, 235, 255)
YELLOW = (255, 225, 80)
ORANGE = (255, 130, 40)
RED = (255, 70, 85)
GREEN = (80, 240, 140)
PURPLE = (180, 90, 255)


def make_sound(freq_start, freq_end, duration=0.15, volume=0.2, wave="square"):
    """Membuat efek suara sederhana secara prosedural tanpa file eksternal."""
    try:
        sample_rate = 22050
        n_samples = int(sample_rate * duration)
        buf = array.array("h")
        phase = 0.0
        for i in range(n_samples):
            t = i / n_samples
            freq = freq_start + (freq_end - freq_start) * t
            phase += 2.0 * math.pi * freq / sample_rate
            env = (1.0 - t) ** 1.5
            if wave == "square":
                val = 1.0 if math.sin(phase) >= 0 else -1.0
            elif wave == "noise":
                val = random.uniform(-1.0, 1.0)
            else:
                val = math.sin(phase)
            sample = int(max(-1.0, min(1.0, val * env * volume)) * 32767)
            buf.append(sample)
        return pygame.mixer.Sound(buffer=buf)
    except Exception:
        return None


def load_highscore():
    try:
        with open(HIGHSCORE_FILE, "r", encoding="utf-8") as f:
            return int(f.read().strip() or 0)
    except Exception:
        return 0


def save_highscore(score):
    try:
        with open(HIGHSCORE_FILE, "w", encoding="utf-8") as f:
            f.write(str(score))
    except Exception:
        pass


class SpaceBackground:
    """Latar belakang luar angkasa dengan gradasi, nebula, planet, dan bintang paralaks."""

    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.sky_surface = self._create_gradient_sky()
        self.nebula_blobs = self._create_nebula_blobs()
        self.planet = self._create_planet()
        self.planet_y = 90.0

        # 3 lapisan bintang untuk efek kedalaman (paralaks)
        self.star_layers = []
        layer_configs = [
            (55, 0.4, 1, (130, 150, 200)),
            (40, 1.1, 2, (190, 215, 255)),
            (20, 2.2, 3, (255, 250, 220)),
        ]
        for count, speed, size, color in layer_configs:
            stars = []
            for _ in range(count):
                stars.append({
                    "x": random.uniform(0, width),
                    "y": random.uniform(0, height),
                    "speed": speed,
                    "size": size,
                    "color": color,
                    "twinkle": random.uniform(0, math.tau),
                })
            self.star_layers.append(stars)

    def _create_gradient_sky(self):
        surf = pygame.Surface((self.width, self.height))
        top = (7, 10, 28)
        mid = (16, 20, 56)
        bottom = (32, 16, 62)
        for y in range(self.height):
            t = y / self.height
            if t < 0.55:
                k = t / 0.55
                c = [int(top[i] + (mid[i] - top[i]) * k) for i in range(3)]
            else:
                k = (t - 0.55) / 0.45
                c = [int(mid[i] + (bottom[i] - mid[i]) * k) for i in range(3)]
            pygame.draw.line(surf, c, (0, y), (self.width, y))
        return surf

    def _create_nebula_blobs(self):
        blobs = []
        colors = [
            (70, 40, 150, 26),
            (20, 110, 160, 22),
            (150, 40, 110, 20),
            (30, 140, 130, 18),
        ]
        for _ in range(6):
            radius = random.randint(120, 220)
            col = random.choice(colors)
            blob_surf = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
            for r in range(radius, 10, -14):
                alpha = int(col[3] * (1 - r / radius) * 1.4)
                pygame.draw.circle(blob_surf, (col[0], col[1], col[2], alpha), (radius, radius), r)
            blobs.append({
                "surf": blob_surf,
                "x": random.uniform(-60, self.width - radius),
                "y": random.uniform(-radius, self.height),
                "speed": random.uniform(0.15, 0.35),
                "size": radius * 2,
            })
        return blobs

    def _create_planet(self):
        r = 56
        surf = pygame.Surface((r * 2 + 40, r * 2 + 40), pygame.SRCALPHA)
        cx, cy = r + 20, r + 20
        # Atmospheric glow
        for gr in range(r + 18, r, -2):
            alpha = int(28 * (1 - (gr - r) / 18))
            pygame.draw.circle(surf, (90, 160, 255, alpha), (cx, cy), gr)
        # Planet body
        pygame.draw.circle(surf, (46, 78, 136), (cx, cy), r)
        pygame.draw.circle(surf, (68, 112, 180), (cx - 10, cy - 10), r - 8)
        # Shadow crescent
        pygame.draw.circle(surf, (18, 28, 58, 180), (cx + 16, cy + 12), r - 4)
        # Ring
        ring_rect = pygame.Rect(cx - r - 18, cy - 12, (r + 18) * 2, 24)
        pygame.draw.ellipse(surf, (150, 195, 255, 110), ring_rect, 3)
        return surf

    def update(self, dt):
        for blob in self.nebula_blobs:
            blob["y"] += blob["speed"] * 60 * dt
            if blob["y"] > self.height + 40:
                blob["y"] = -blob["size"]
                blob["x"] = random.uniform(-60, self.width - 80)

        self.planet_y += 8 * dt
        if self.planet_y > self.height + 160:
            self.planet_y = -180

        for layer in self.star_layers:
            for s in layer:
                s["y"] += s["speed"] * 60 * dt
                s["twinkle"] += 3.5 * dt
                if s["y"] > self.height + 4:
                    s["y"] = -4
                    s["x"] = random.uniform(0, self.width)

    def draw(self, screen):
        screen.blit(self.sky_surface, (0, 0))
        for blob in self.nebula_blobs:
            screen.blit(blob["surf"], (int(blob["x"]), int(blob["y"])))
        screen.blit(self.planet, (self.width - 190, int(self.planet_y)))

        for layer in self.star_layers:
            for s in layer:
                tw = 0.65 + 0.35 * math.sin(s["twinkle"])
                c = tuple(int(ch * tw) for ch in s["color"])
                pygame.draw.circle(screen, c, (int(s["x"]), int(s["y"])), s["size"])


class Bullet(pygame.sprite.Sprite):
    """Peluru laser dari pesawat pemain atau musuh."""

    def __init__(self, x, y, vx=0, vy=-680, color=CYAN, is_enemy=False):
        super().__init__()
        self.is_enemy = is_enemy
        self.vx = vx
        self.vy = vy
        self.x = float(x)
        self.y = float(y)

        w, h = (8, 16) if is_enemy else (8, 22)
        self.image = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(self.image, (*color, 110), (0, 0, w, h), border_radius=4)
        pygame.draw.rect(self.image, WHITE, (2, 3, w - 4, h - 6), border_radius=2)
        self.rect = self.image.get_rect(center=(int(x), int(y)))

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.rect.center = (int(self.x), int(self.y))
        if self.y < -40 or self.y > HEIGHT + 40 or self.x < -40 or self.x > WIDTH + 40:
            self.kill()


class Particle:
    """Partikel ledakan dan percikan api."""

    def __init__(self, x, y, color, speed_min=40, speed_max=220, life=0.45, size=4):
        angle = random.uniform(0, math.tau)
        speed = random.uniform(speed_min, speed_max)
        self.x = float(x)
        self.y = float(y)
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed
        self.color = color
        self.life = life
        self.max_life = life
        self.size = random.randint(max(2, size - 1), size + 2)

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vx *= 0.96
        self.vy *= 0.96
        self.life -= dt
        return self.life > 0

    def draw(self, screen):
        ratio = max(0.0, self.life / self.max_life)
        r = max(1, int(self.size * ratio))
        alpha = int(255 * ratio)
        surf = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
        pygame.draw.circle(surf, (*self.color, alpha), (r, r), r)
        screen.blit(surf, (int(self.x - r), int(self.y - r)))


class FloatingText:
    """Teks skor melayang saat musuh dihancurkan."""

    def __init__(self, x, y, text, color=YELLOW):
        self.x = float(x)
        self.y = float(y)
        self.text = text
        self.color = color
        self.life = 0.75

    def update(self, dt):
        self.y -= 45 * dt
        self.life -= dt
        return self.life > 0

    def draw(self, screen, font):
        alpha = int(255 * max(0.0, self.life / 0.75))
        surf = font.render(self.text, True, self.color)
        surf.set_alpha(alpha)
        screen.blit(surf, (int(self.x - surf.get_width() // 2), int(self.y)))


class Player(pygame.sprite.Sprite):
    """Pesawat tempur milik pemain."""

    def __init__(self, x, y):
        super().__init__()
        self.x = float(x)
        self.y = float(y)
        self.speed = 370.0
        self.hp = 5
        self.max_hp = 5
        self.shield = False
        self.rapid_timer = 0.0
        self.invuln_timer = 0.0
        self.shoot_cooldown = 0.0
        self.bank = 0.0  # Efek miring kiri/kanan

        self.base_image = self._build_jet_surface()
        self.image = self.base_image.copy()
        self.rect = self.image.get_rect(center=(int(x), int(y)))
        self.hitbox = pygame.Rect(0, 0, 34, 42)
        self.hitbox.center = self.rect.center

    def _build_jet_surface(self):
        surf = pygame.Surface((64, 68), pygame.SRCALPHA)
        # Sayap utama
        pygame.draw.polygon(surf, (45, 130, 210), [(32, 12), (4, 52), (24, 46), (40, 46), (60, 52)])
        # Aksen sayap
        pygame.draw.polygon(surf, (0, 210, 255), [(32, 18), (12, 48), (24, 45), (40, 45), (52, 48)])
        # Badan pesawat
        pygame.draw.polygon(surf, (215, 232, 248), [(32, 2), (22, 24), (20, 52), (32, 58), (44, 52), (42, 24)])
        # Kokpit kaca
        pygame.draw.ellipse(surf, (20, 45, 80), (26, 15, 12, 20))
        pygame.draw.ellipse(surf, (110, 230, 255), (28, 17, 6, 12))
        # Ujung senjata di sayap
        pygame.draw.rect(surf, (255, 180, 60), (8, 38, 4, 12), border_radius=2)
        pygame.draw.rect(surf, (255, 180, 60), (52, 38, 4, 12), border_radius=2)
        return surf

    def update(self, dt, keys):
        dx = (keys[pygame.K_RIGHT] or keys[pygame.K_d]) - (keys[pygame.K_LEFT] or keys[pygame.K_a])
        dy = (keys[pygame.K_DOWN] or keys[pygame.K_s]) - (keys[pygame.K_UP] or keys[pygame.K_w])

        if dx != 0 and dy != 0:
            inv = 1 / math.sqrt(2)
            dx *= inv
            dy *= inv

        self.x += dx * self.speed * dt
        self.y += dy * self.speed * dt
        self.x = max(32, min(WIDTH - 32, self.x))
        self.y = max(45, min(HEIGHT - 40, self.y))

        # Efek miring halus
        target_bank = -dx * 12
        self.bank += (target_bank - self.bank) * min(1.0, 12 * dt)
        self.image = pygame.transform.rotate(self.base_image, self.bank)
        self.rect = self.image.get_rect(center=(int(self.x), int(self.y)))
        self.hitbox.center = self.rect.center

        if self.invuln_timer > 0:
            self.invuln_timer = max(0.0, self.invuln_timer - dt)
        if self.rapid_timer > 0:
            self.rapid_timer = max(0.0, self.rapid_timer - dt)
        if self.shoot_cooldown > 0:
            self.shoot_cooldown = max(0.0, self.shoot_cooldown - dt)

    def can_shoot(self):
        return self.shoot_cooldown <= 0

    def shoot(self, bullets_group, sound=None):
        if self.rapid_timer > 0:
            self.shoot_cooldown = 0.11
            bullets_group.add(Bullet(self.x - 16, self.y - 10, vx=-55, vy=-720, color=YELLOW))
            bullets_group.add(Bullet(self.x, self.y - 26, vx=0, vy=-750, color=CYAN))
            bullets_group.add(Bullet(self.x + 16, self.y - 10, vx=55, vy=-720, color=YELLOW))
        else:
            self.shoot_cooldown = 0.17
            bullets_group.add(Bullet(self.x - 16, self.y - 12, vx=0, vy=-700, color=CYAN))
            bullets_group.add(Bullet(self.x + 16, self.y - 12, vx=0, vy=-700, color=CYAN))
        if sound:
            sound.play()

    def draw(self, screen, time_now):
        # Kedip saat kebal sementara
        if self.invuln_timer > 0 and int(time_now * 16) % 2 == 0:
            return

        # Api pendorong (afterburner)
        flame_len = random.randint(10, 20)
        for offset_x in (-6, 6):
            pts = [
                (int(self.x + offset_x - 3), int(self.y + 24)),
                (int(self.x + offset_x + 3), int(self.y + 24)),
                (int(self.x + offset_x), int(self.y + 24 + flame_len)),
            ]
            pygame.draw.polygon(screen, ORANGE, pts)
            pygame.draw.circle(screen, YELLOW, (int(self.x + offset_x), int(self.y + 25)), 3)

        screen.blit(self.image, self.rect)

        if self.shield:
            pulse = 38 + int(3 * math.sin(time_now * 6))
            shield_surf = pygame.Surface((pulse * 2 + 6, pulse * 2 + 6), pygame.SRCALPHA)
            pygame.draw.circle(shield_surf, (0, 235, 255, 55), (pulse + 3, pulse + 3), pulse)
            pygame.draw.circle(shield_surf, (120, 250, 255, 190), (pulse + 3, pulse + 3), pulse, 2)
            screen.blit(shield_surf, (int(self.x - pulse - 3), int(self.y - pulse - 3)))


class Enemy(pygame.sprite.Sprite):
    """Pesawat musuh yang bisa ditembak mati."""

    def __init__(self, kind="scout", wave=1):
        super().__init__()
        self.kind = kind
        self.x = float(random.randint(45, WIDTH - 45))
        self.y = float(random.randint(-90, -35))
        self.hit_flash = 0.0
        self.shoot_timer = random.uniform(0.9, 2.2)

        if kind == "heavy":
            self.max_hp = 3 + wave // 3
            self.hp = self.max_hp
            self.vy = random.uniform(75, 105) + wave * 3
            self.vx = random.choice([-45, 45])
            self.score_value = 250
            self.base_image = self._build_heavy_surface()
        else:
            self.max_hp = 1 + wave // 5
            self.hp = self.max_hp
            self.vy = random.uniform(135, 195) + wave * 6
            self.vx = random.uniform(-65, 65)
            self.score_value = 100
            self.base_image = self._build_scout_surface()

        self.image = self.base_image.copy()
        self.rect = self.image.get_rect(center=(int(self.x), int(self.y)))

    def _build_scout_surface(self):
        surf = pygame.Surface((48, 48), pygame.SRCALPHA)
        pygame.draw.polygon(surf, (210, 45, 70), [(24, 44), (4, 12), (24, 20), (44, 12)])
        pygame.draw.polygon(surf, (255, 105, 85), [(24, 38), (14, 14), (34, 14)])
        pygame.draw.ellipse(surf, (255, 220, 120), (20, 20, 8, 12))
        return surf

    def _build_heavy_surface(self):
        surf = pygame.Surface((68, 60), pygame.SRCALPHA)
        pygame.draw.polygon(surf, (130, 50, 175), [(34, 56), (4, 18), (18, 6), (50, 6), (64, 18)])
        pygame.draw.polygon(surf, (185, 85, 235), [(34, 48), (16, 16), (52, 16)])
        pygame.draw.ellipse(surf, (255, 100, 120), (27, 22, 14, 16))
        return surf

    def take_damage(self, dmg=1):
        self.hp -= dmg
        self.hit_flash = 0.1
        return self.hp <= 0

    def update(self, dt, enemy_bullets):
        self.x += self.vx * dt
        self.y += self.vy * dt

        if self.x < 35 or self.x > WIDTH - 35:
            self.vx *= -1
            self.x = max(35, min(WIDTH - 35, self.x))

        self.rect.center = (int(self.x), int(self.y))

        if self.hit_flash > 0:
            self.hit_flash = max(0.0, self.hit_flash - dt)
            flash_surf = self.base_image.copy()
            flash_surf.fill((255, 255, 255, 160), special_flags=pygame.BLEND_RGBA_ADD)
            self.image = flash_surf
        else:
            self.image = self.base_image

        self.shoot_timer -= dt
        if self.shoot_timer <= 0 and 20 < self.y < HEIGHT - 180:
            self.shoot_timer = random.uniform(1.4, 2.8) if self.kind == "scout" else random.uniform(1.1, 2.0)
            enemy_bullets.add(Bullet(self.x, self.y + 22, vx=0, vy=330, color=RED, is_enemy=True))

        if self.y > HEIGHT + 70:
            self.kill()

    def draw_hp_bar(self, screen):
        if self.max_hp > 1 and self.hp < self.max_hp:
            bar_w = 40
            bar_x = int(self.x - bar_w // 2)
            bar_y = int(self.rect.top - 8)
            pygame.draw.rect(screen, (60, 20, 30), (bar_x, bar_y, bar_w, 5))
            fill_w = int(bar_w * (self.hp / self.max_hp))
            pygame.draw.rect(screen, GREEN, (bar_x, bar_y, fill_w, 5))


class Meteor(pygame.sprite.Sprite):
    """Rintangan meteor jatuh yang berputar dan harus dihindari (atau ditembak hancur)."""

    def __init__(self, wave=1):
        super().__init__()
        self.radius = random.randint(20, 36)
        self.hp = 2 if self.radius < 28 else 4
        self.x = float(random.randint(self.radius + 10, WIDTH - self.radius - 10))
        self.y = float(random.randint(-120, -40))
        self.vy = random.uniform(170, 270) + wave * 8
        self.vx = random.uniform(-70, 70)
        self.angle = random.uniform(0, 360)
        self.rot_speed = random.uniform(-130, 130)
        self.score_value = 80 if self.radius < 28 else 150

        self.base_image = self._build_meteor_surface(self.radius)
        self.image = self.base_image.copy()
        self.rect = self.image.get_rect(center=(int(self.x), int(self.y)))

    def _build_meteor_surface(self, r):
        size = r * 2 + 10
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        cx, cy = size // 2, size // 2
        pts = []
        num_pts = 11
        for i in range(num_pts):
            ang = (i / num_pts) * math.tau
            dist = r * random.uniform(0.76, 1.04)
            pts.append((cx + math.cos(ang) * dist, cy + math.sin(ang) * dist))
        pygame.draw.polygon(surf, (110, 92, 84), pts)
        pygame.draw.polygon(surf, (150, 128, 116), pts, 2)
        # Kawah meteor
        for _ in range(3):
            cr = random.randint(3, max(4, r // 4))
            ox = random.randint(-r // 3, r // 3)
            oy = random.randint(-r // 3, r // 3)
            pygame.draw.circle(surf, (75, 62, 58), (cx + ox, cy + oy), cr)
        return surf

    def take_damage(self, dmg=1):
        self.hp -= dmg
        return self.hp <= 0

    def update(self, dt, particles):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.angle = (self.angle + self.rot_speed * dt) % 360
        self.image = pygame.transform.rotate(self.base_image, self.angle)
        self.rect = self.image.get_rect(center=(int(self.x), int(self.y)))

        # Jejak api meteor jatuh
        if random.random() < 0.45:
            particles.append(
                Particle(
                    self.x + random.uniform(-self.radius * 0.4, self.radius * 0.4),
                    self.y - self.radius * 0.6,
                    random.choice([ORANGE, YELLOW, RED]),
                    speed_min=15,
                    speed_max=50,
                    life=0.25,
                    size=3,
                )
            )

        if self.y > HEIGHT + 80 or self.x < -80 or self.x > WIDTH + 80:
            self.kill()


class PowerUp(pygame.sprite.Sprite):
    """Bonus yang jatuh untuk membantu pemain (Heal, Shield, Rapid Fire)."""

    def __init__(self, x, y):
        super().__init__()
        self.kind = random.choice(["heal", "shield", "rapid"])
        self.x = float(x)
        self.y = float(y)
        self.vy = 120.0

        color_map = {"heal": GREEN, "shield": CYAN, "rapid": YELLOW}
        label_map = {"heal": "+", "shield": "S", "rapid": "W"}
        col = color_map[self.kind]

        self.image = pygame.Surface((30, 30), pygame.SRCALPHA)
        pygame.draw.circle(self.image, (*col, 70), (15, 15), 15)
        pygame.draw.circle(self.image, col, (15, 15), 11, 2)
        font = pygame.font.SysFont("arial", 16, bold=True)
        txt = font.render(label_map[self.kind], True, WHITE)
        self.image.blit(txt, (15 - txt.get_width() // 2, 15 - txt.get_height() // 2))
        self.rect = self.image.get_rect(center=(int(x), int(y)))

    def update(self, dt):
        self.y += self.vy * dt
        self.rect.center = (int(self.x), int(self.y))
        if self.y > HEIGHT + 40:
            self.kill()


def spawn_explosion(particles, x, y, color=ORANGE, count=22):
    for _ in range(count):
        c = random.choice([color, YELLOW, WHITE, RED])
        particles.append(Particle(x, y, c, speed_min=50, speed_max=260, life=0.5, size=5))


def draw_hud(screen, player, score, highscore, wave, font, small_font):
    # Panel atas transparan
    hud_bg = pygame.Surface((WIDTH, 52), pygame.SRCALPHA)
    hud_bg.fill((8, 12, 30, 150))
    screen.blit(hud_bg, (0, 0))

    score_txt = font.render(f"SKOR: {score}", True, WHITE)
    hi_txt = small_font.render(f"TERTINGGI: {highscore}", True, YELLOW)
    wave_txt = font.render(f"WAVE {wave}", True, CYAN)

    screen.blit(score_txt, (18, 13))
    screen.blit(hi_txt, (200, 17))
    screen.blit(wave_txt, (WIDTH // 2 - wave_txt.get_width() // 2, 13))

    # Bar HP pesawat
    hp_label = small_font.render("HP:", True, WHITE)
    screen.blit(hp_label, (WIDTH - 195, 16))
    for i in range(player.max_hp):
        col = GREEN if i < player.hp else (60, 65, 90)
        pygame.draw.rect(screen, col, (WIDTH - 155 + i * 28, 16, 22, 18), border_radius=4)

    if player.rapid_timer > 0:
        r_txt = small_font.render(f"TRIPLE LASER: {player.rapid_timer:.1f}s", True, YELLOW)
        screen.blit(r_txt, (18, 58))


def draw_center_overlay(screen, title, subtitle, hint, title_font, font, small_font):
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((5, 8, 22, 165))
    screen.blit(overlay, (0, 0))

    t_surf = title_font.render(title, True, CYAN)
    s_surf = font.render(subtitle, True, WHITE)
    h_surf = small_font.render(hint, True, YELLOW)

    screen.blit(t_surf, (WIDTH // 2 - t_surf.get_width() // 2, HEIGHT // 2 - 90))
    screen.blit(s_surf, (WIDTH // 2 - s_surf.get_width() // 2, HEIGHT // 2 - 15))
    screen.blit(h_surf, (WIDTH // 2 - h_surf.get_width() // 2, HEIGHT // 2 + 45))


def main():
    pygame.init()
    try:
        pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
    except Exception:
        pass

    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Pesawat Tempur: Galaxy Defense")
    clock = pygame.time.Clock()

    title_font = pygame.font.SysFont("segoeui", 42, bold=True)
    font = pygame.font.SysFont("segoeui", 22, bold=True)
    small_font = pygame.font.SysFont("segoeui", 17, bold=True)

    snd_laser = make_sound(880, 320, 0.08, 0.12, "square")
    snd_boom = make_sound(180, 45, 0.22, 0.22, "noise")
    snd_hit = make_sound(240, 90, 0.14, 0.2, "square")
    snd_power = make_sound(440, 880, 0.18, 0.16, "sine")

    bg = SpaceBackground(WIDTH, HEIGHT)
    highscore = load_highscore()

    def reset_game():
        player = Player(WIDTH // 2, HEIGHT - 85)
        player_bullets = pygame.sprite.Group()
        enemy_bullets = pygame.sprite.Group()
        enemies = pygame.sprite.Group()
        meteors = pygame.sprite.Group()
        powerups = pygame.sprite.Group()
        particles = []
        floating_texts = []
        return {
            "player": player,
            "player_bullets": player_bullets,
            "enemy_bullets": enemy_bullets,
            "enemies": enemies,
            "meteors": meteors,
            "powerups": powerups,
            "particles": particles,
            "floating_texts": floating_texts,
            "score": 0,
            "wave": 1,
            "enemy_timer": 0.6,
            "meteor_timer": 1.1,
            "shake": 0.0,
        }

    state = "MENU"  # MENU, PLAYING, PAUSED, GAMEOVER
    g = reset_game()
    time_now = 0.0

    running = True
    while running:
        dt = min(0.05, clock.tick(FPS) / 1000.0)
        time_now += dt

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if state == "MENU" and event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    g = reset_game()
                    state = "PLAYING"
                elif state == "PLAYING" and event.key in (pygame.K_p, pygame.K_ESCAPE):
                    state = "PAUSED"
                elif state == "PAUSED" and event.key in (pygame.K_p, pygame.K_ESCAPE):
                    state = "PLAYING"
                elif state == "GAMEOVER" and event.key in (pygame.K_r, pygame.K_RETURN, pygame.K_SPACE):
                    g = reset_game()
                    state = "PLAYING"

        bg.update(dt)

        if state == "PLAYING":
            keys = pygame.key.get_pressed()
            mouse_down = pygame.mouse.get_pressed()[0]
            player = g["player"]
            player.update(dt, keys)

            if (keys[pygame.K_SPACE] or keys[pygame.K_z] or mouse_down) and player.can_shoot():
                player.shoot(g["player_bullets"], snd_laser)

            # Naikkan wave tiap kelipatan skor
            g["wave"] = 1 + g["score"] // 1200

            # Spawn musuh
            g["enemy_timer"] -= dt
            if g["enemy_timer"] <= 0:
                g["enemy_timer"] = max(0.38, 1.35 - g["wave"] * 0.08)
                kind = "heavy" if (g["wave"] >= 2 and random.random() < 0.25) else "scout"
                g["enemies"].add(Enemy(kind=kind, wave=g["wave"]))

            # Spawn meteor jatuh
            g["meteor_timer"] -= dt
            if g["meteor_timer"] <= 0:
                g["meteor_timer"] = max(0.45, 1.6 - g["wave"] * 0.09)
                g["meteors"].add(Meteor(wave=g["wave"]))

            # Update semua objek
            g["player_bullets"].update(dt)
            g["enemy_bullets"].update(dt)
            g["enemies"].update(dt, g["enemy_bullets"])
            g["meteors"].update(dt, g["particles"])
            g["powerups"].update(dt)

            g["particles"] = [p for p in g["particles"] if p.update(dt)]
            g["floating_texts"] = [ft for ft in g["floating_texts"] if ft.update(dt)]

            # Peluru pemain mengenai musuh -> musuh mati
            hits = pygame.sprite.groupcollide(g["enemies"], g["player_bullets"], False, True)
            for enemy, bullets in hits.items():
                if enemy.take_damage(len(bullets)):
                    enemy.kill()
                    g["score"] += enemy.score_value
                    g["floating_texts"].append(FloatingText(enemy.x, enemy.y, f"+{enemy.score_value}"))
                    spawn_explosion(g["particles"], enemy.x, enemy.y, ORANGE, 26)
                    if snd_boom:
                        snd_boom.play()
                    if random.random() < 0.16:
                        g["powerups"].add(PowerUp(enemy.x, enemy.y))

            # Peluru pemain mengenai meteor -> bisa hancur juga
            m_hits = pygame.sprite.groupcollide(g["meteors"], g["player_bullets"], False, True)
            for meteor, bullets in m_hits.items():
                for b in bullets:
                    g["particles"].append(Particle(b.x, b.y, YELLOW, 20, 90, 0.25, 3))
                if meteor.take_damage(len(bullets)):
                    meteor.kill()
                    g["score"] += meteor.score_value
                    g["floating_texts"].append(FloatingText(meteor.x, meteor.y, f"+{meteor.score_value}", ORANGE))
                    spawn_explosion(g["particles"], meteor.x, meteor.y, RED, 20)
                    if snd_boom:
                        snd_boom.play()

            # Cek tabrakan pemain dengan musuh, peluru musuh, atau meteor
            def damage_player():
                nonlocal highscore
                if player.invuln_timer > 0:
                    return
                if player.shield:
                    player.shield = False
                    player.invuln_timer = 1.0
                    spawn_explosion(g["particles"], player.x, player.y, CYAN, 18)
                    if snd_hit:
                        snd_hit.play()
                    return
                player.hp -= 1
                player.invuln_timer = 1.4
                g["shake"] = 0.25
                spawn_explosion(g["particles"], player.x, player.y, RED, 20)
                if snd_hit:
                    snd_hit.play()
                if player.hp <= 0:
                    if g["score"] >= highscore:
                        highscore = g["score"]
                        save_highscore(highscore)
                    return "GAMEOVER"
                return None

            for eb in list(g["enemy_bullets"]):
                if player.hitbox.colliderect(eb.rect):
                    eb.kill()
                    if damage_player() == "GAMEOVER":
                        state = "GAMEOVER"

            for enemy in list(g["enemies"]):
                if player.hitbox.colliderect(enemy.rect.inflate(-10, -10)):
                    enemy.kill()
                    spawn_explosion(g["particles"], enemy.x, enemy.y, ORANGE, 20)
                    if damage_player() == "GAMEOVER":
                        state = "GAMEOVER"

            for meteor in list(g["meteors"]):
                dist = math.hypot(player.x - meteor.x, player.y - meteor.y)
                if dist < meteor.radius + 16:
                    meteor.kill()
                    spawn_explosion(g["particles"], meteor.x, meteor.y, RED, 24)
                    if damage_player() == "GAMEOVER":
                        state = "GAMEOVER"

            # Ambil Power-Up
            for pu in list(g["powerups"]):
                if player.hitbox.colliderect(pu.rect):
                    if pu.kind == "heal":
                        player.hp = min(player.max_hp, player.hp + 1)
                        g["floating_texts"].append(FloatingText(player.x, player.y - 20, "+1 HP", GREEN))
                    elif pu.kind == "shield":
                        player.shield = True
                        g["floating_texts"].append(FloatingText(player.x, player.y - 20, "SHIELD!", CYAN))
                    elif pu.kind == "rapid":
                        player.rapid_timer = 7.0
                        g["floating_texts"].append(FloatingText(player.x, player.y - 20, "TRIPLE LASER!", YELLOW))
                    if snd_power:
                        snd_power.play()
                    pu.kill()

            if g["score"] > highscore:
                highscore = g["score"]

            if g["shake"] > 0:
                g["shake"] = max(0.0, g["shake"] - dt)

        # --- Gambar semua ke layar ---
        bg.draw(screen)

        g["powerups"].draw(screen)
        g["player_bullets"].draw(screen)
        g["enemy_bullets"].draw(screen)
        g["meteors"].draw(screen)
        g["enemies"].draw(screen)
        for enemy in g["enemies"]:
            enemy.draw_hp_bar(screen)

        if state != "GAMEOVER":
            g["player"].draw(screen, time_now)

        for p in g["particles"]:
            p.draw(screen)
        for ft in g["floating_texts"]:
            ft.draw(screen, small_font)

        draw_hud(screen, g["player"], g["score"], highscore, g["wave"], font, small_font)

        if state == "MENU":
            draw_center_overlay(
                screen,
                "PESAWAT TEMPUR",
                "Tembak musuh & hindari hujan meteor jatuh!",
                "Tekan SPASI atau ENTER untuk mulai  |  WASD/Panah: Gerak  |  Spasi: Tembak",
                title_font,
                font,
                small_font,
            )
        elif state == "PAUSED":
            draw_center_overlay(
                screen,
                "PAUSE",
                "Permainan dijeda",
                "Tekan P atau ESC untuk melanjutkan",
                title_font,
                font,
                small_font,
            )
        elif state == "GAMEOVER":
            draw_center_overlay(
                screen,
                "GAME OVER",
                f"Skor Akhir: {g['score']}   |   Skor Tertinggi: {highscore}",
                "Tekan R, ENTER, atau SPASI untuk main lagi",
                title_font,
                font,
                small_font,
            )

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
