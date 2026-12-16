import math
import random

from PIL import Image, ImageDraw, ImageFont

W, H, GROUND = 600, 150, 130            # canvas size and the y of the ground line
DINO_X = 40
BG, FG, LIGHT = (247, 247, 247), (83, 83, 83), (215, 215, 215)
V_JUMP, GRAVITY, FAST_FALL = 11.0, 0.85, 2.2
START_SPEED, MAX_SPEED = 6.0, 13.0
RESTART_DELAY = 15                      # ticks before a crashed game can be restarted
TICKS_PER_SECOND = 30


def _font(size):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:                   # very old Pillow
        return ImageFont.load_default()


FONT_BIG, FONT_SMALL = _font(22), _font(13)


class Game:
    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.hi = 0
        self.reset()

    # ------------------------------------------------------------- state
    def reset(self):
        self.h = 0.0                    # height above the ground
        self.vy = 0.0
        self.duck_held = False
        self.obstacles = []
        self.distance = 0.0
        self.speed = START_SPEED
        self.tick = 0
        self.started = False
        self.over = False
        self.over_ticks = 0
        self.gap_ticks = 34 + self.rng.random() * 26

    @property
    def score(self):
        return int(self.distance / 12)

    @property
    def ducking(self):
        return self.duck_held and self.h == 0

    # ------------------------------------------------------------ inputs
    def press_jump(self):
        if self.over:
            if self.over_ticks >= RESTART_DELAY:
                hi = self.hi
                self.reset()
                self.hi = hi
                self.started = True
            return
        self.started = True
        if self.h == 0 and self.vy == 0:
            self.vy = V_JUMP

    def set_duck(self, on):
        self.duck_held = on

    # -------------------------------------------------------- simulation
    def _spawn(self):
        if self.score > 300 and self.rng.random() < 0.3:
            y_top = self.rng.choice([112, 86, 48])           # low, mid (duck), high (ignore)
            self.obstacles.append({"kind": "bird", "x": W, "y": y_top, "w": 28, "h": 16})
        else:
            kind = self.rng.choice(["small", "large", "double", "triple"])
            n = {"small": 1, "large": 1, "double": 2, "triple": 3}[kind]
            h = 44 if kind == "large" else 30
            w = 22 if kind == "large" else 14 * n + 4 * (n - 1)
            self.obstacles.append({"kind": "cactus", "x": W, "y": GROUND - h, "w": w, "h": h, "n": n})
        self.gap_ticks = 34 + self.rng.random() * 26

    def _hitbox(self):
        height, width = (22, 28) if self.ducking else (40, 20)
        top = GROUND - height - self.h
        return (DINO_X + 3, top + 3, DINO_X + width - 3, top + height - 3)

    def step(self):
        if not self.started:
            return
        if self.over:
            self.over_ticks += 1
            return
        self.tick += 1
        self.speed = min(MAX_SPEED, START_SPEED + self.distance / 3500)
        self.distance += self.speed

        if self.h > 0 or self.vy > 0:
            self.h += self.vy
            self.vy -= GRAVITY + (FAST_FALL if self.duck_held else 0)
            if self.h <= 0:
                self.h, self.vy = 0.0, 0.0

        for o in self.obstacles:
            o["x"] -= self.speed
        self.obstacles = [o for o in self.obstacles if o["x"] + o["w"] > -10]
        last = self.obstacles[-1] if self.obstacles else None
        if last is None or W - (last["x"] + last["w"]) >= self.speed * self.gap_ticks:
            self._spawn()

        dx0, dy0, dx1, dy1 = self._hitbox()
        for o in self.obstacles:
            if (dx0 < o["x"] + o["w"] - 2 and dx1 > o["x"] + 2
                    and dy0 < o["y"] + o["h"] - 2 and dy1 > o["y"] + 2):
                self.over = True
                self.hi = max(self.hi, self.score)
                return

    # --------------------------------------------------------- drawing
    def render(self):
        img = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(img)

        for i, (cx, cy) in enumerate([(80, 30), (300, 50), (480, 22)]):
            x = (cx - self.distance * 0.12 * (1 + i * 0.2)) % (W + 120) - 60
            d.rounded_rectangle((x, cy, x + 46, cy + 12), 6, fill=LIGHT)

        d.line((0, GROUND + 1, W, GROUND + 1), fill=FG)
        for i in range(40):                                 # scrolling pebbles under the line
            px = (i * 53 - int(self.distance)) % W
            d.rectangle((px, GROUND + 5 + (i * 7) % 12, px + 2 + i % 3, GROUND + 6 + (i * 7) % 12), fill=LIGHT)

        for o in self.obstacles:
            self._draw_obstacle(d, o)
        self._draw_dino(d)

        hud = f"HI {self.hi:05d}  {self.score:05d}"
        d.text((W - 10 - d.textlength(hud, font=FONT_SMALL), 8), hud, fill=FG, font=FONT_SMALL)

        if not self.started:
            self._center(d, "Press SPACE or tap to start", 62, FONT_SMALL)
        elif self.over:
            self._center(d, "G A M E   O V E R", 52, FONT_BIG)
            self._center(d, "SPACE / tap to restart", 82, FONT_SMALL)
        return img

    @staticmethod
    def _center(d, text, y, font):
        d.text(((W - d.textlength(text, font=font)) / 2, y), text, fill=FG, font=font)

    def _draw_dino(self, d):
        x, ducking = DINO_X, self.ducking
        height = 22 if ducking else 40
        y = GROUND - height - self.h
        if ducking:
            d.rectangle((x, y + 5, x + 22, y + 16), fill=FG)               # body
            d.rectangle((x + 18, y, x + 30, y + 11), fill=FG)              # head
            d.rectangle((x + 25, y + 3, x + 27, y + 5), fill=BG)           # eye
            d.rectangle((x - 5, y + 7, x, y + 11), fill=FG)                # tail
        else:
            d.rectangle((x + 4, y + 14, x + 18, y + 34), fill=FG)          # body
            d.rectangle((x + 10, y, x + 22, y + 14), fill=FG)              # head
            d.rectangle((x + 17, y + 3, x + 19, y + 5), fill=BG)           # eye
            d.rectangle((x - 2, y + 18, x + 5, y + 24), fill=FG)           # tail
            d.rectangle((x + 16, y + 20, x + 20, y + 23), fill=FG)         # arm
        if self.over:
            d.rectangle((x + 17, y + 3, x + 19, y + 5), fill=BG)
        step = (self.tick // 4) % 2 if (self.h == 0 and self.started and not self.over) else 0
        lift = (0, 3) if step == 0 else (3, 0)
        d.rectangle((x + 5, y + height - 6 + lift[0], x + 9, y + height), fill=FG)
        d.rectangle((x + 13, y + height - 6 + lift[1], x + 17, y + height), fill=FG)

    def _draw_obstacle(self, d, o):
        x, y, w, h = int(o["x"]), int(o["y"]), o["w"], o["h"]
        if o["kind"] == "bird":
            d.rectangle((x + 4, y + 6, x + 24, y + 12), fill=FG)            # body
            d.rectangle((x, y + 8, x + 6, y + 10), fill=FG)                 # beak
            wing_up = (self.tick // 6) % 2 == 0
            if wing_up:
                d.polygon([(x + 10, y + 6), (x + 18, y + 6), (x + 14, y)], fill=FG)
            else:
                d.polygon([(x + 10, y + 12), (x + 18, y + 12), (x + 14, y + 16)], fill=FG)
            return
        step = w // o["n"] if o["n"] > 1 else w
        for i in range(o["n"]):
            cx = x + i * (14 + 4) + (w // 2 if o["n"] == 1 else 7)
            d.rectangle((cx - 3, y, cx + 3, y + h), fill=FG)                # trunk
            d.rectangle((cx - 7, y + 10, cx - 3, y + 14), fill=FG)          # left arm
            d.rectangle((cx - 7, y + 6, cx - 5, y + 14), fill=FG)
            d.rectangle((cx + 3, y + 14, cx + 7, y + 18), fill=FG)          # right arm
            d.rectangle((cx + 5, y + 10, cx + 7, y + 18), fill=FG)


class PixelBot:
    """Plays by looking at the frame only: dark pixels in boxes ahead of the dinosaur."""
    LEAD = 11                  # start jumping when the obstacle is this many ticks away
    FRONT = 62                 # right edge of the standing dinosaur
    LOW = (108, 129)           # y-range of the 'ground band'  -> jump
    MID = (78, 104)            # y-range of the 'bird band'    -> duck

    def __init__(self):
        self.reset()

    def reset(self):
        self.prev_edge = None
        self.speed = START_SPEED
        self.ducking = False

    @staticmethod
    def _first_dark(mask, x0, y0, y1, x1=W):
        box = mask.crop((x0, y0, x1, y1)).getbbox()
        return None if box is None else x0 + box[0]

    def act(self, frame):
        """Return (jump, duck) for this frame."""
        mask = frame.convert("L").point(lambda p: 255 if p < 128 else 0)

        low = self._first_dark(mask, 72, *self.LOW)
        if low is not None and self.prev_edge is not None and 0 < self.prev_edge - low <= 25:
            self.speed = 0.8 * self.speed + 0.2 * (self.prev_edge - low)    # measure speed from pixels
        self.prev_edge = low

        if low is not None and low - self.FRONT <= self.speed * self.LEAD:
            self.ducking = False
            return True, False

        start = 40 if self.ducking else 64
        mid = self._first_dark(mask, start, *self.MID, x1=int(self.FRONT + self.speed * 14))
        self.ducking = mid is not None and (low is None or low > mid + 10)
        return False, self.ducking
