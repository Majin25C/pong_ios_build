"""Pong in Python + Kivy. Drag a finger (or the mouse) left/right to move your paddle.

Run on desktop:  pip install kivy   then   python main.py
Keep this file named main.py (Kivy and Buildozer both look for that name).
"""
import math
import random

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle
from kivy.uix.label import Label
from kivy.uix.widget import Widget
from kivy.utils import platform

# The game logic runs in a fixed virtual space (480 x 640, y pointing down)
# and is scaled to fit whatever screen it is on.
W, H = 480, 640
PADDLE_W, PADDLE_H, BALL = 90, 12, 10
WIN_SCORE = 7
CPU_SPEED = 4.2  # lower = easier computer opponent

BG = (0.95, 0.945, 0.925, 1)
INK = (0.11, 0.105, 0.10, 1)
DIM = (0.54, 0.525, 0.49, 1)
YOU = (0.12, 0.37, 0.75, 1)
CPU = (0.77, 0.27, 0.18, 1)


class PongGame(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.state = "ready"  # ready, play, over
        self.msg = ""
        self.you = 0
        self.cpu = 0
        self.px = self.cx = W / 2  # x positions: your paddle (p), computer paddle (c)
        self.bx = self.by = 0.0
        self.vx = self.vy = 0.0
        self.keys = set()

        self.start_label = self._make_label(INK)
        self.cpu_label = self._make_label(CPU)
        self.you_label = self._make_label(YOU)
        self.msg_label = self._make_label(INK)

        Window.clearcolor = BG
        Window.bind(on_key_down=self._key_down, on_key_up=self._key_up)
        Clock.schedule_interval(self.update, 1 / 60)

    # ---------- helpers ----------
    def _make_label(self, color):
        label = Label(color=color, bold=True, size_hint=(None, None))
        self.add_widget(label)
        return label

    def _scale(self):
        s = min(self.width / W, self.height / H)
        ox = self.x + (self.width - W * s) / 2
        oy = self.y + (self.height - H * s) / 2
        return s, ox, oy

    def _place(self, label, text, size, vx, vy, s, ox, oy):
        """Show text centered on virtual point (vx, vy)."""
        label.text = text
        label.font_size = size * s
        label.texture_update()
        label.size = label.texture_size
        label.center = (ox + vx * s, oy + (H - vy) * s)

    # ---------- game flow ----------
    def serve(self, direction):
        angle = random.uniform(-0.4, 0.4)
        speed = 5.2
        self.bx, self.by = W / 2, H / 2
        self.vx = speed * math.sin(angle)
        self.vy = speed * math.cos(angle) * direction

    def new_game(self):
        self.you = self.cpu = 0
        self.px = self.cx = W / 2
        self.msg = ""
        self.serve(1)
        self.state = "play"

    def bounce(self, paddle_x, paddle_y, direction):
        close_x = abs(self.bx - paddle_x) < PADDLE_W / 2 + BALL / 2
        close_y = abs(self.by - paddle_y) < PADDLE_H / 2 + BALL / 2
        if close_x and close_y and self.vy * direction < 0:
            offset = (self.bx - paddle_x) / (PADDLE_W / 2)
            speed = min(math.hypot(self.vx, self.vy) * 1.05, 12)
            self.vx = speed * offset * 0.75
            self.vy = direction * math.sqrt(max(speed * speed - self.vx ** 2, 4))

    def step(self, f):
        """Advance one frame. f scales movement if the frame rate wobbles."""
        if 276 in self.keys:  # left arrow
            self.px -= 8 * f
        if 275 in self.keys:  # right arrow
            self.px += 8 * f
        self.px = max(PADDLE_W / 2, min(W - PADDLE_W / 2, self.px))

        chase = (self.bx - self.cx) * 0.9
        self.cx += max(-CPU_SPEED * f, min(CPU_SPEED * f, chase))
        self.cx = max(PADDLE_W / 2, min(W - PADDLE_W / 2, self.cx))

        self.bx += self.vx * f
        self.by += self.vy * f
        if self.bx < BALL / 2:
            self.bx, self.vx = BALL / 2, -self.vx
        if self.bx > W - BALL / 2:
            self.bx, self.vx = W - BALL / 2, -self.vx

        self.bounce(self.px, H - 30, -1)  # you (bottom)
        self.bounce(self.cx, 30, 1)       # computer (top)

        if self.by < 0:
            self.you += 1
            if self.you >= WIN_SCORE:
                self.finish("You win! Tap to play again.")
            else:
                self.serve(-1)
        elif self.by > H:
            self.cpu += 1
            if self.cpu >= WIN_SCORE:
                self.finish("Computer wins. Tap to retry.")
            else:
                self.serve(1)

    def finish(self, message):
        self.state = "over"
        self.msg = message

    # ---------- input ----------
    def _move_paddle(self, touch):
        s, ox, _ = self._scale()
        self.px = (touch.x - ox) / s

    def on_touch_down(self, touch):
        if self.state != "play":
            self.new_game()
        self._move_paddle(touch)
        return True

    def on_touch_move(self, touch):
        self._move_paddle(touch)
        return True

    def _key_down(self, window, key, scancode, codepoint, modifier):
        self.keys.add(key)
        if self.state != "play" and key in (32, 13):  # space or enter
            self.new_game()

    def _key_up(self, window, key, *args):
        self.keys.discard(key)

    # ---------- loop and drawing ----------
    def update(self, dt):
        if self.state == "play":
            self.step(dt * 60)
        self.draw()

    def draw(self):
        s, ox, oy = self._scale()

        def rect(x, y, w, h):
            Rectangle(pos=(ox + (x - w / 2) * s, oy + (H - y - h / 2) * s),
                      size=(w * s, h * s))

        self.canvas.before.clear()
        with self.canvas.before:
            Color(*BG)
            Rectangle(pos=self.pos, size=self.size)
            Color(*DIM)
            if self.state != "ready":
                # dashed center line (hidden until the game starts)
                for i in range(22):
                    rect(4 + i * 22 + 5, H / 2, 10, 3)  # 10 wide dash, 12 gap
            # solid tracks that the paddles slide along
            rect(W / 2, 30, W, 2)
            rect(W / 2, H - 30, W, 2)
            # solid walls on the left and right edges of the playfield
            rect(1.5, H / 2, 3, H)
            rect(W - 1.5, H / 2, 3, H)
            Color(*CPU)
            rect(self.cx, 30, PADDLE_W, PADDLE_H)
            Color(*YOU)
            rect(self.px, H - 30, PADDLE_W, PADDLE_H)
            if self.state == "play":
                Color(*INK)
                rect(self.bx, self.by, BALL, BALL)

        # Scores stay hidden until the game starts.
        show_scores = self.state != "ready"
        self.cpu_label.opacity = self.you_label.opacity = 1 if show_scores else 0
        self.start_label.opacity = 1 if self.state == "ready" else 0
        self.msg_label.opacity = 1 if self.state == "over" else 0

        if show_scores:
            self._place(self.cpu_label, str(self.cpu), 56, W / 2, H / 2 - 50, s, ox, oy)
            self._place(self.you_label, str(self.you), 56, W / 2, H / 2 + 50, s, ox, oy)
        if self.state == "ready":
            self._place(self.start_label, "Tap to start", 60, W / 2, H / 2, s, ox, oy)
        if self.state == "over":
            self._place(self.msg_label, self.msg, 26, W / 2, H / 2 - 120, s, ox, oy)


class PongApp(App):
    title = "Pong"

    def build(self):
        if platform in ("win", "linux", "macosx"):
            Window.size = (360, 640)  # phone-shaped window for desktop testing
        return PongGame()


if __name__ == "__main__":
    PongApp().run()
