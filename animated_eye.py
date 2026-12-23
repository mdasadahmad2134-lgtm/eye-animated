"""A small, code-text animated eye inspired by the supplied reference video."""

import math
import random
import tkinter as tk
import time


BACKGROUND = "#030407"
GLYPHS = "01XYZabcdeFGHJKMNPQRTUVxyz{}[]<>/\\|+=-*"
FRAME_MS = 33
CYCLE_SECONDS = 12.0


def mix_color(start, end, amount):
    """Blend two #rrggbb colors."""
    amount = max(0.0, min(1.0, amount))
    start_rgb = tuple(int(start[index:index + 2], 16) for index in (1, 3, 5))
    end_rgb = tuple(int(end[index:index + 2], 16) for index in (1, 3, 5))
    rgb = tuple(round(a + (b - a) * amount) for a, b in zip(start_rgb, end_rgb))
    return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"


class AnimatedEye:
    def __init__(self, root):
        self.root = root
        self.root.title("Eye -> Space")
        self.root.configure(background=BACKGROUND)
        self.root.geometry("960x600")
        self.root.minsize(540, 360)

        self.canvas = tk.Canvas(
            root,
            background=BACKGROUND,
            highlightthickness=0,
            cursor="none",
        )
        self.canvas.pack(fill="both", expand=True)
        self.started_at = time.monotonic()
        self.paused_at = None
        self.pause_total = 0.0
        self.stars = []
        self.rows = []
        self.rng = random.Random(1948)

        self.canvas.bind("<Configure>", self.on_resize)
        self.root.bind("<space>", self.toggle_pause)
        self.root.bind("<Escape>", lambda _event: self.root.destroy())
        self.animate()

    def on_resize(self, _event):
        self.create_stars()
        self.create_code_rows()

    def create_stars(self):
        width = max(1, self.canvas.winfo_width())
        height = max(1, self.canvas.winfo_height())
        self.stars = []
        for _ in range(max(35, width * height // 9000)):
            self.stars.append(
                (
                    self.rng.uniform(0, width),
                    self.rng.uniform(0, height),
                    self.rng.choice((1, 1, 1, 2)),
                    self.rng.uniform(0.4, 1.0),
                    self.rng.uniform(0, math.tau),
                )
            )

    def create_code_rows(self):
        width = max(1, self.canvas.winfo_width())
        height = max(1, self.canvas.winfo_height())
        cell_width = 8
        columns = max(1, width // cell_width)
        self.rows = []
        for row in range(height // 14 + 1):
            text = "".join(self.rng.choice(GLYPHS) for _ in range(columns))
            self.rows.append((row * 14 + 8, text))

    def toggle_pause(self, _event):
        now = time.monotonic()
        if self.paused_at is None:
            self.paused_at = now
        else:
            self.pause_total += now - self.paused_at
            self.paused_at = None
        return "break"

    def elapsed(self):
        now = self.paused_at if self.paused_at is not None else time.monotonic()
        return now - self.started_at - self.pause_total

    @staticmethod
    def smoothstep(value):
        value = max(0.0, min(1.0, value))
        return value * value * (3.0 - 2.0 * value)

    def animation_state(self, elapsed):
        phase = elapsed % CYCLE_SECONDS
        opening = self.smoothstep(phase / 1.8)
        closing = self.smoothstep((phase - 8.7) / 0.75)
        openness = opening * (1.0 - closing)

        if 5.2 <= phase <= 8.6:
            zoom = 1.0 + 1.25 * self.smoothstep((phase - 5.2) / 3.4)
        elif phase > 8.6:
            zoom = 2.25 * (1.0 - closing) + 0.34 * closing
        else:
            zoom = 0.42 + 0.58 * self.smoothstep((phase - 0.6) / 2.8)

        blink = 1.0
        for blink_at in (3.9, 7.1):
            distance = abs(phase - blink_at)
            if distance < 0.16:
                blink = min(blink, 0.12 + 0.88 * self.smoothstep(distance / 0.16))
        return openness * blink, zoom

    def eye_color(self, x, y, center_x, center_y, half_width, half_height, iris_radius):
        if half_width < 1 or half_height < 1:
            return None

        dx = (x - center_x) / half_width
        if abs(dx) >= 1:
            return None
        edge = math.sin(math.pi * (dx + 1) / 2)
        if abs(y - center_y) > half_height * edge:
            return None

        iris_distance = math.hypot(x - center_x, (y - center_y) * 1.35)
        if iris_distance < iris_radius * 0.34:
            return "#170f18"
        if iris_distance < iris_radius:
            glow = 1.0 - iris_distance / iris_radius
            return mix_color("#49231c", "#e7a24d", glow * 0.84)
        return mix_color("#657275", "#f0eee3", max(0.0, 1.0 - abs(dx)) * 0.65)

    def draw_eye(self, width, height, openness, zoom, elapsed):
        if openness < 0.025:
            return

        center_x = width * 0.5
        center_y = height * 0.49
        half_width = width * 0.35
        half_height = height * 0.29 * max(0.035, openness)
        iris_radius = min(width, height) * 0.19 * zoom
        iris_radius = min(iris_radius, min(width, height) * 0.44)
        pupil_radius = iris_radius * 0.37

        points = []
        for index in range(41):
            x = center_x - half_width + (2 * half_width * index / 40)
            dx = (x - center_x) / half_width
            y = center_y - half_height * math.sin(math.pi * (dx + 1) / 2)
            points.extend((x, y))
        for index in range(40, -1, -1):
            x = center_x - half_width + (2 * half_width * index / 40)
            dx = (x - center_x) / half_width
            y = center_y + half_height * math.sin(math.pi * (dx + 1) / 2)
            points.extend((x, y))

        self.canvas.create_polygon(
            points,
            smooth=True,
            splinesteps=12,
            fill="#a16b3a",
            outline="#d28d4d",
            width=max(1, width // 500),
            tags="frame",
        )
        self.canvas.create_oval(
            center_x - half_width * 0.91,
            center_y - half_height * 0.68,
            center_x + half_width * 0.91,
            center_y + half_height * 0.68,
            fill="#c5cbc0",
            outline="",
            tags="frame",
        )

        drift_x = math.sin(elapsed * 0.55) * width * 0.018
        drift_y = math.sin(elapsed * 0.8) * height * 0.012
        iris_x = center_x + drift_x
        iris_y = center_y + drift_y
        self.canvas.create_oval(
            iris_x - iris_radius,
            iris_y - iris_radius,
            iris_x + iris_radius,
            iris_y + iris_radius,
            fill="#9d5428",
            outline="#d89046",
            width=max(1, width // 550),
            tags="frame",
        )
        for ring in range(1, 7):
            radius = iris_radius * (0.18 + ring * 0.115)
            self.canvas.create_oval(
                iris_x - radius,
                iris_y - radius,
                iris_x + radius,
                iris_y + radius,
                outline=mix_color("#51251b", "#e9ae61", ring / 8),
                width=1,
                tags="frame",
            )

        for ray in range(48):
            angle = ray * math.tau / 48
            inner = iris_radius * 0.43
            outer = iris_radius * (0.72 + 0.26 * (0.5 + 0.5 * math.sin(ray * 7.3)))
            color = "#d79450" if ray % 3 else "#f2c17a"
            self.canvas.create_line(
                iris_x + math.cos(angle) * inner,
                iris_y + math.sin(angle) * inner,
                iris_x + math.cos(angle) * outer,
                iris_y + math.sin(angle) * outer,
                fill=color,
                width=1,
                tags="frame",
            )

        self.canvas.create_oval(
            iris_x - pupil_radius,
            iris_y - pupil_radius,
            iris_x + pupil_radius,
            iris_y + pupil_radius,
            fill="#030305",
            outline="#20151a",
            width=2,
            tags="frame",
        )
        self.canvas.create_oval(
            iris_x - pupil_radius * 0.56,
            iris_y - pupil_radius * 0.62,
            iris_x - pupil_radius * 0.2,
            iris_y - pupil_radius * 0.26,
            fill="#fff5df",
            outline="",
            tags="frame",
        )

    def draw_code(self, width, height, center_x, center_y, half_width, half_height, iris_radius):
        for row_index, (y, text) in enumerate(self.rows):
            if y > height:
                continue
            segment_size = 7
            for start in range(0, len(text), segment_size):
                segment = text[start:start + segment_size]
                x = start * 8 + 4
                middle_x = x + len(segment) * 4
                color = self.eye_color(
                    middle_x,
                    y,
                    center_x,
                    center_y,
                    half_width,
                    half_height,
                    iris_radius,
                )
                if color is None:
                    color = "#174b2d" if row_index % 3 else "#238343"
                elif color == "#170f18":
                    color = "#a94e71" if (start + row_index) % 4 == 0 else "#43283c"
                self.canvas.create_text(
                    x,
                    y,
                    text=segment,
                    anchor="w",
                    fill=color,
                    font=("Courier", 10),
                    tags="frame",
                )

    def animate(self):
        self.canvas.delete("frame")
        width = max(1, self.canvas.winfo_width())
        height = max(1, self.canvas.winfo_height())
        elapsed = self.elapsed()
        openness, zoom = self.animation_state(elapsed)
        center_x = width * 0.5
        center_y = height * 0.49
        half_width = width * 0.35
        half_height = height * 0.29 * max(0.035, openness)
        iris_radius = min(min(width, height) * 0.19 * zoom, min(width, height) * 0.44)

        for x, y, radius, brightness, twinkle in self.stars:
            level = int(95 + 135 * (0.5 + 0.5 * math.sin(elapsed * 1.7 + twinkle)) * brightness)
            color = f"#{level:02x}{level:02x}{min(255, level + 18):02x}"
            self.canvas.create_oval(
                x - radius,
                y - radius,
                x + radius,
                y + radius,
                fill=color,
                outline="",
                tags="frame",
            )

        self.draw_eye(width, height, openness, zoom, elapsed)
        self.draw_code(width, height, center_x, center_y, half_width, half_height, iris_radius)
        if self.paused_at is not None:
            self.canvas.create_text(
                width - 18,
                height - 14,
                text="PAUSED",
                anchor="se",
                fill="#8f9bb4",
                font=("Courier", 9),
                tags="frame",
            )
        self.root.after(FRAME_MS, self.animate)


def main():
    root = tk.Tk()
    AnimatedEye(root)
    root.mainloop()


if __name__ == "__main__":
    main()
