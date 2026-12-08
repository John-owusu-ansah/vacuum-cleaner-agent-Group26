"""Modern Dark-Theme Visual Dashboard for the Vacuum Cleaner Agent Simulation (tkinter)."""

import tkinter as tk
from typing import List, Tuple
from src.vacuum_env import VacuumEnv
from src.agent import TableDrivenAgent

# Modern Slate & Emerald Color Palette
BG_DARK = "#0f172a"        # Deep slate background
CARD_BG = "#1e293b"        # Elevated card container
BORDER_SUBTLE = "#334155"  # Muted border
TEXT_PRIMARY = "#f8fafc"   # Crisp off-white
TEXT_MUTED = "#94a3b8"     # Secondary slate text

TILE_CLEAN = "#1e293b"     # Clean floor tile
TILE_CLEAN_HOVER = "#263349"
TILE_DIRTY = "#451a03"     # Rich amber-brown dirty tile
DIRT_PARTICLE = "#f59e0b"  # Bright amber dust specks

ACCENT_BLUE = "#38bdf8"    # Bot glow ring
BOT_CORE = "#0284c7"       # Bot body
BOT_VISOR = "#e0f2fe"      # Bot LED visor
ACCENT_GREEN = "#10b981"   # Success / Clean badge
ACCENT_RED = "#ef4444"     # Dirty badge
BTN_PRIMARY = "#2563eb"
BTN_PRIMARY_HOVER = "#1d4ed8"
BTN_SECONDARY = "#334155"
BTN_SECONDARY_HOVER = "#475569"

CELL_SIZE = 155
TILE_GAP = 12
PADDING = 20


class ModernVacuumGUI:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Vacuum Cleaner Agent — Group 26 Live Dashboard")
        self.root.configure(bg=BG_DARK)
        self.root.resizable(False, False)

        self.running = False
        self.step_count = 0
        self.max_steps = 30
        self.trail: List[Tuple[int, int]] = [(0, 0)]

        self.initial_dirt = {
            (0, 0): True,
            (0, 1): True,
            (1, 0): True,
            (1, 1): True,
        }
        self.env = VacuumEnv(rows=2, cols=2, initial_dirt=self.initial_dirt, start_pos=(0, 0))
        self.agent = TableDrivenAgent()

        self._build_ui()
        self.draw_grid()

    def _build_ui(self) -> None:
        # Header Section
        header = tk.Frame(self.root, bg=BG_DARK, padx=24, pady=16)
        header.pack(fill=tk.X)

        title_row = tk.Frame(header, bg=BG_DARK)
        title_row.pack(fill=tk.X)
        tk.Label(
            title_row,
            text="AUTONOMOUS VACUUM AGENT",
            font=("Segoe UI", 14, "bold"),
            fg=TEXT_PRIMARY,
            bg=BG_DARK,
        ).pack(side=tk.LEFT)

        tk.Label(
            title_row,
            text="GROUP 26",
            font=("Segoe UI", 9, "bold"),
            fg=ACCENT_BLUE,
            bg="#0c4a6e",
            padx=8,
            pady=2,
        ).pack(side=tk.RIGHT)

        tk.Label(
            header,
            text="Table-Driven Rational Agent Simulation  •  Click any tile to toggle dirt",
            font=("Segoe UI", 9),
            fg=TEXT_MUTED,
            bg=BG_DARK,
        ).pack(anchor="w", pady=(2, 0))

        # Main Body (Grid on Left, Telemetry Panel on Right)
        body = tk.Frame(self.root, bg=BG_DARK, padx=24)
        body.pack(fill=tk.BOTH)

        # Left: Grid Arena Card
        arena_card = tk.Frame(
            body, bg=CARD_BG, highlightbackground=BORDER_SUBTLE, highlightthickness=1, padx=8, pady=8
        )
        arena_card.pack(side=tk.LEFT, padx=(0, 16))

        canvas_w = self.env.cols * CELL_SIZE + (self.env.cols - 1) * TILE_GAP + PADDING * 2
        canvas_h = self.env.rows * CELL_SIZE + (self.env.rows - 1) * TILE_GAP + PADDING * 2

        self.canvas = tk.Canvas(
            arena_card, width=canvas_w, height=canvas_h, bg=CARD_BG, highlightthickness=0, cursor="hand2"
        )
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self.on_canvas_click)

        # Right: Live Telemetry & Action Log
        sidebar = tk.Frame(body, bg=BG_DARK, width=250)
        sidebar.pack(side=tk.RIGHT, fill=tk.Y)
        sidebar.pack_propagate(False)

        # Metric Cards Row
        metrics_row = tk.Frame(sidebar, bg=BG_DARK)
        metrics_row.pack(fill=tk.X, pady=(0, 10))

        self.step_var = tk.StringVar(value="0")
        self.score_var = tk.StringVar(value="0")
        self._make_stat_card(metrics_row, "STEPS", self.step_var, ACCENT_BLUE).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6)
        )
        self._make_stat_card(metrics_row, "SCORE", self.score_var, ACCENT_GREEN).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(6, 0)
        )

        # Current Percept / Action Card
        status_card = tk.Frame(
            sidebar, bg=CARD_BG, highlightbackground=BORDER_SUBTLE, highlightthickness=1, padx=12, pady=10
        )
        status_card.pack(fill=tk.X, pady=(0, 10))

        tk.Label(
            status_card, text="CURRENT PERCEPT", font=("Segoe UI", 8, "bold"), fg=TEXT_MUTED, bg=CARD_BG
        ).pack(anchor="w")
        self.percept_var = tk.StringVar(value="((0, 0), 'DIRTY')")
        tk.Label(
            status_card, textvariable=self.percept_var, font=("Consolas", 10, "bold"), fg=TEXT_PRIMARY, bg=CARD_BG
        ).pack(anchor="w", pady=(2, 8))

        tk.Label(
            status_card, text="LAST ACTION", font=("Segoe UI", 8, "bold"), fg=TEXT_MUTED, bg=CARD_BG
        ).pack(anchor="w")
        self.action_var = tk.StringVar(value="IDLE")
        tk.Label(
            status_card, textvariable=self.action_var, font=("Consolas", 11, "bold"), fg=ACCENT_BLUE, bg=CARD_BG
        ).pack(anchor="w", pady=(2, 0))

        # Action History Log
        log_card = tk.Frame(
            sidebar, bg=CARD_BG, highlightbackground=BORDER_SUBTLE, highlightthickness=1, padx=10, pady=8
        )
        log_card.pack(fill=tk.BOTH, expand=True)

        tk.Label(
            log_card, text="EXECUTION LOG", font=("Segoe UI", 8, "bold"), fg=TEXT_MUTED, bg=CARD_BG
        ).pack(anchor="w", pady=(0, 4))

        self.log_text = tk.Text(
            log_card,
            height=9,
            bg="#0b1120",
            fg=TEXT_PRIMARY,
            font=("Consolas", 8),
            relief=tk.FLAT,
            padx=6,
            pady=6,
            state=tk.DISABLED,
        )
        self.log_text.pack(fill=tk.BOTH, expand=True)

        # Controls Footer
        footer = tk.Frame(self.root, bg=BG_DARK, padx=24, pady=16)
        footer.pack(fill=tk.X)

        self.start_btn = self._make_button(footer, "▶  Start Simulation", BTN_PRIMARY, BTN_PRIMARY_HOVER, self.toggle_run)
        self.start_btn.pack(side=tk.LEFT, padx=(0, 8))

        self._make_button(footer, "⏭  Step Once", BTN_SECONDARY, BTN_SECONDARY_HOVER, self.step_once).pack(
            side=tk.LEFT, padx=8
        )
        self._make_button(footer, "↺  Reset", BTN_SECONDARY, BTN_SECONDARY_HOVER, self.reset).pack(
            side=tk.LEFT, padx=8
        )

        # Speed Slider
        speed_frame = tk.Frame(footer, bg=BG_DARK)
        speed_frame.pack(side=tk.RIGHT)
        tk.Label(speed_frame, text="Speed", font=("Segoe UI", 9), fg=TEXT_MUTED, bg=BG_DARK).pack(side=tk.LEFT, padx=(0, 6))
        self.speed_scale = tk.Scale(
            speed_frame,
            from_=150,
            to=1200,
            orient=tk.HORIZONTAL,
            showvalue=False,
            length=100,
            bg=BG_DARK,
            fg=TEXT_PRIMARY,
            troughcolor=CARD_BG,
            highlightthickness=0,
            activebackground=ACCENT_BLUE,
        )
        self.speed_scale.set(650)
        self.speed_scale.pack(side=tk.LEFT)

    def _make_stat_card(self, parent: tk.Widget, label: str, var: tk.StringVar, color: str) -> tk.Frame:
        card = tk.Frame(parent, bg=CARD_BG, highlightbackground=BORDER_SUBTLE, highlightthickness=1, padx=12, pady=8)
        tk.Label(card, text=label, font=("Segoe UI", 8, "bold"), fg=TEXT_MUTED, bg=CARD_BG).pack(anchor="w")
        tk.Label(card, textvariable=var, font=("Segoe UI", 16, "bold"), fg=color, bg=CARD_BG).pack(anchor="w")
        return card

    def _make_button(
        self, parent: tk.Widget, text: str, bg: str, hover_bg: str, command
    ) -> tk.Button:
        btn = tk.Button(
            parent,
            text=text,
            font=("Segoe UI", 9, "bold"),
            fg=TEXT_PRIMARY,
            bg=bg,
            activebackground=hover_bg,
            activeforeground=TEXT_PRIMARY,
            relief=tk.FLAT,
            padx=14,
            pady=7,
            cursor="hand2",
            command=command,
        )
        btn.bind("<Enter>", lambda _: btn.configure(bg=hover_bg))
        btn.bind("<Leave>", lambda _: btn.configure(bg=bg))
        return btn

    def _round_rect(self, x1: float, y1: float, x2: float, y2: float, r: int = 16, **kwargs) -> int:
        points = [
            x1 + r, y1,
            x2 - r, y1,
            x2, y1,
            x2, y1 + r,
            x2, y2 - r,
            x2, y2,
            x2 - r, y2,
            x1 + r, y2,
            x1, y2,
            x1, y2 - r,
            x1, y1 + r,
            x1, y1,
        ]
        return self.canvas.create_polygon(points, smooth=True, **kwargs)

    def draw_grid(self) -> None:
        self.canvas.delete("all")
        centers = {}

        for r in range(self.env.rows):
            for c in range(self.env.cols):
                x1 = PADDING + c * (CELL_SIZE + TILE_GAP)
                y1 = PADDING + r * (CELL_SIZE + TILE_GAP)
                x2 = x1 + CELL_SIZE
                y2 = y1 + CELL_SIZE
                centers[(r, c)] = ((x1 + x2) / 2, (y1 + y2) / 2)

                is_dirty = self.env.grid[(r, c)]
                fill = TILE_DIRTY if is_dirty else TILE_CLEAN
                outline = DIRT_PARTICLE if is_dirty else BORDER_SUBTLE

                self._round_rect(x1, y1, x2, y2, r=18, fill=fill, outline=outline, width=2)

                # Coordinate pill top-left
                self.canvas.create_text(
                    x1 + 14, y1 + 14, anchor="nw", text=f"({r}, {c})", font=("Consolas", 9, "bold"), fill=TEXT_MUTED
                )

                # Status badge top-right
                badge_text = "DIRTY" if is_dirty else "CLEAN"
                badge_color = DIRT_PARTICLE if is_dirty else ACCENT_GREEN
                self.canvas.create_text(
                    x2 - 14, y1 + 14, anchor="ne", text=badge_text, font=("Segoe UI", 8, "bold"), fill=badge_color
                )

                # Stylized dirt specks if dirty
                if is_dirty:
                    offsets = [(-26, 20), (24, 26), (-18, -14), (28, -10), (0, 32)]
                    cx, cy = centers[(r, c)]
                    for dx, dy in offsets:
                        self.canvas.create_oval(
                            cx + dx - 4, cy + dy - 4, cx + dx + 4, cy + dy + 4, fill=DIRT_PARTICLE, outline=""
                        )

        # Draw subtle path trail between visited cells
        if len(self.trail) > 1:
            coords = []
            for pos in self.trail:
                coords.extend(centers[pos])
            self.canvas.create_line(*coords, fill="#38bdf8", width=2, dash=(4, 4))

        # Draw Modern Vacuum Bot
        bx, by = centers[self.env.agent_pos]
        by += 6
        # Outer sensor glow ring
        self.canvas.create_oval(bx - 36, by - 36, bx + 36, by + 36, outline=ACCENT_BLUE, width=2)
        # Main chassis
        self.canvas.create_oval(bx - 29, by - 29, bx + 29, by + 29, fill=BOT_CORE, outline="#0f172a", width=2)
        # Glowing LED Visor bar
        self._round_rect(bx - 16, by - 8, bx + 16, by + 2, r=6, fill=BOT_VISOR, outline="")
        self.canvas.create_text(bx, by + 15, text="VAC-01", font=("Segoe UI", 7, "bold"), fill=TEXT_PRIMARY)

    def _append_log(self, line: str) -> None:
        self.log_text.configure(state=tk.NORMAL)
        self.log_text.insert(tk.END, line + "\n")
        self.log_text.see(tk.END)
        self.log_text.configure(state=tk.DISABLED)

    def on_canvas_click(self, event: tk.Event) -> None:
        for r in range(self.env.rows):
            for c in range(self.env.cols):
                x1 = PADDING + c * (CELL_SIZE + TILE_GAP)
                y1 = PADDING + r * (CELL_SIZE + TILE_GAP)
                if x1 <= event.x <= x1 + CELL_SIZE and y1 <= event.y <= y1 + CELL_SIZE:
                    self.env.grid[(r, c)] = not self.env.grid[(r, c)]
                    self.percept_var.set(str(self.env.get_percept()))
                    self.draw_grid()
                    return

    def step_once(self) -> bool:
        if self.step_count >= self.max_steps:
            self.action_var.set("MAX STEPS")
            self.running = False
            self.start_btn.configure(text="▶  Start Simulation")
            return False

        self.step_count += 1
        percept = self.env.get_percept()
        action = self.agent.act(percept)
        next_percept, reward, done = self.env.step(action)

        if not self.trail or self.trail[-1] != self.env.agent_pos:
            self.trail.append(self.env.agent_pos)

        self.step_var.set(str(self.step_count))
        self.score_var.set(f"{self.env.score:+d}" if self.env.score != 0 else "0")
        self.percept_var.set(str(next_percept))
        self.action_var.set(f"{action} ({reward:+d})")
        self._append_log(f"#{self.step_count:02d} {percept[0]} {percept[1]} -> {action}")

        self.draw_grid()

        if done or action == "NOOP":
            self.running = False
            self.start_btn.configure(text="▶  Start Simulation")
            status = "COMPLETE ✓" if self.env.is_all_clean() else "STOPPED (NOOP)"
            self.action_var.set(status)
            self._append_log(f"--- {status} | Score: {self.env.score} ---")
            return False
        return True

    def _loop(self) -> None:
        if self.running and self.step_once():
            # Invert slider so right = faster
            delay = 1350 - self.speed_scale.get()
            self.root.after(delay, self._loop)

    def toggle_run(self) -> None:
        if self.running:
            self.running = False
            self.start_btn.configure(text="▶  Resume")
        else:
            self.running = True
            self.start_btn.configure(text="⏸  Pause")
            self._loop()

    def reset(self) -> None:
        self.running = False
        self.start_btn.configure(text="▶  Start Simulation")
        self.step_count = 0
        self.trail = [(0, 0)]
        self.env = VacuumEnv(rows=2, cols=2, initial_dirt=self.initial_dirt, start_pos=(0, 0))
        self.agent.reset()

        self.step_var.set("0")
        self.score_var.set("0")
        self.percept_var.set(str(self.env.get_percept()))
        self.action_var.set("IDLE")

        self.log_text.configure(state=tk.NORMAL)
        self.log_text.delete("1.0", tk.END)
        self.log_text.configure(state=tk.DISABLED)

        self.draw_grid()


if __name__ == "__main__":
    root = tk.Tk()
    app = ModernVacuumGUI(root)
    root.mainloop()
