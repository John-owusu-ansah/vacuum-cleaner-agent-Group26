"""AURA-26 // Autonomous Vacuum Telemetry & Control Studio.

A ground-up visual redesign for the Group 26 Table-Driven Vacuum Cleaner Simulation.
Built exclusively with Python's standard `tkinter` library (zero external dependencies)
and 100% compatible with `src.vacuum_env.VacuumEnv` and `src.agent.TableDrivenAgent`.
"""

from __future__ import annotations

import math
import tkinter as tk
from typing import Dict, List, Optional, Tuple

from src.agent import TableDrivenAgent
from src.vacuum_env import VacuumEnv


# ==============================================================================
# DESIGN SYSTEM — "OBSIDIAN & AURORA" TELEMETRY PALETTE
# ==============================================================================
THEME = {
    "bg_canvas": "#070B14",       # Deep obsidian-navy backdrop
    "bg_panel": "#0E1525",        # Elevated console surface
    "bg_card": "#131C31",         # Interactive card surface
    "bg_card_hover": "#192540",   # Hover elevation
    "bg_inset": "#090E1A",        # Recessed terminal / log well
    "border": "#1E2D4A",          # Subtle structural hairline
    "border_bright": "#2E4775",   # Active focus hairline

    "text_primary": "#F1F5F9",    # High-contrast alabaster
    "text_secondary": "#94A3B8",  # Muted cool slate
    "text_dim": "#475569",        # Subtle metadata

    # Tile States
    "tile_clean": "#111A2E",
    "tile_clean_hover": "#17233D",
    "tile_clean_edge": "#1E3154",
    "tile_dirty": "#271710",
    "tile_dirty_hover": "#341E14",
    "tile_dirty_edge": "#D97706",

    # Accents & Telemetry
    "cyan": "#22D3EE",            # Primary brand / active sensor
    "cyan_deep": "#0891B2",
    "cyan_glow": "#164E63",
    "emerald": "#10B981",         # Clean / positive reward
    "emerald_bg": "#064E3B",
    "amber": "#F59E0B",           # Dirt / warning
    "amber_glow": "#78350F",
    "rose": "#F43F5E",            # Negative reward / alert
    "violet": "#8B5CF6",          # Action accent

    # Controls
    "btn_primary": "#0284C7",
    "btn_primary_hover": "#0369A1",
    "btn_secondary": "#1E293B",
    "btn_secondary_hover": "#334155",
    "btn_danger": "#3F1D2E",
    "btn_danger_hover": "#5B253F",
}

CELL_SIZE = 176
TILE_GAP = 16
ARENA_PAD = 26


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def ease_out_cubic(t: float) -> float:
    return 1.0 - pow(1.0 - t, 3)


class RoundedButton(tk.Canvas):
    """Custom anti-aliased pill/rounded button with smooth hover & click feedback."""

    def __init__(
        self,
        parent: tk.Widget,
        text: str,
        command,
        width: int = 148,
        height: int = 38,
        radius: int = 10,
        bg_color: str = THEME["btn_secondary"],
        hover_color: str = THEME["btn_secondary_hover"],
        border_color: str = THEME["border_bright"],
        fg_color: str = THEME["text_primary"],
        font: Tuple[str, int, str] = ("Segoe UI", 9, "bold"),
        parent_bg: str = THEME["bg_panel"],
    ) -> None:
        super().__init__(
            parent,
            width=width,
            height=height,
            bg=parent_bg,
            highlightthickness=0,
            cursor="hand2",
        )
        self.text = text
        self.command = command
        self.w = width
        self.h = height
        self.r = radius
        self.bg_color = bg_color
        self.hover_color = hover_color
        self.border_color = border_color
        self.fg_color = fg_color
        self.font = font
        self._hovered = False
        self._pressed = False

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)
        self._render()

    def set_text(self, new_text: str) -> None:
        self.text = new_text
        self._render()

    def set_palette(self, bg_color: str, hover_color: str, border_color: Optional[str] = None) -> None:
        self.bg_color = bg_color
        self.hover_color = hover_color
        if border_color:
            self.border_color = border_color
        self._render()

    def _round_poly(self, x1: float, y1: float, x2: float, y2: float, r: float) -> List[float]:
        return [
            x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
            x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
            x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
        ]

    def _render(self) -> None:
        self.delete("all")
        fill = self.hover_color if self._hovered else self.bg_color
        offset_y = 1 if self._pressed else 0
        pts = self._round_poly(1, 1 + offset_y, self.w - 1, self.h - 1, self.r)
        self.create_polygon(pts, smooth=True, fill=fill, outline=self.border_color, width=1)
        self.create_text(
            self.w / 2,
            self.h / 2 + offset_y,
            text=self.text,
            fill=self.fg_color,
            font=self.font,
        )

    def _on_enter(self, _event: tk.Event) -> None:
        self._hovered = True
        self._render()

    def _on_leave(self, _event: tk.Event) -> None:
        self._hovered = False
        self._pressed = False
        self._render()

    def _on_press(self, _event: tk.Event) -> None:
        self._pressed = True
        self._render()

    def _on_release(self, event: tk.Event) -> None:
        was_pressed = self._pressed
        self._pressed = False
        self._render()
        if was_pressed and 0 <= event.x <= self.w and 0 <= event.y <= self.h and self.command:
            self.command()


class VacuumStudioApp:
    """Redesigned modern telemetry & control studio for the Vacuum Cleaner Agent."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("AURA-26  //  Autonomous Vacuum Control Studio")
        self.root.configure(bg=THEME["bg_canvas"])
        self.root.resizable(False, False)

        # Simulation State
        self.running = False
        self.step_count = 0
        self.max_steps = 30
        self.trail: List[Tuple[int, int]] = [(0, 0)]
        self.hovered_cell: Optional[Tuple[int, int]] = None

        self.initial_dirt: Dict[Tuple[int, int], bool] = {
            (0, 0): True,
            (0, 1): True,
            (1, 0): True,
            (1, 1): True,
        }
        self.env = VacuumEnv(rows=2, cols=2, initial_dirt=self.initial_dirt, start_pos=(0, 0))
        self.agent = TableDrivenAgent()

        # Animation State (60 FPS smooth interpolation & particle effects)
        self.anim_bx, self.anim_by = self._cell_center((0, 0))
        self.start_bx, self.start_by = self.anim_bx, self.anim_by
        self.target_bx, self.target_by = self.anim_bx, self.anim_by
        self.move_progress = 1.0
        self.pulse_phase = 0.0
        self.suck_ripple = 0.0
        self.suck_origin: Optional[Tuple[float, float]] = None
        self.floating_badges: List[Dict] = []

        self._build_layout()
        self._sync_telemetry("READY", 0)
        self._animate_frame()

    # --------------------------------------------------------------------------
    # GEOMETRY HELPERS
    # --------------------------------------------------------------------------
    def _tile_bounds(self, r: int, c: int) -> Tuple[float, float, float, float]:
        x1 = ARENA_PAD + c * (CELL_SIZE + TILE_GAP)
        y1 = ARENA_PAD + r * (CELL_SIZE + TILE_GAP)
        return x1, y1, x1 + CELL_SIZE, y1 + CELL_SIZE

    def _cell_center(self, pos: Tuple[int, int]) -> Tuple[float, float]:
        x1, y1, x2, y2 = self._tile_bounds(pos[0], pos[1])
        return (x1 + x2) / 2.0, (y1 + y2) / 2.0 + 8.0

    def _round_rect(
        self, canvas: tk.Canvas, x1: float, y1: float, x2: float, y2: float, r: float = 18, **kwargs
    ) -> int:
        pts = [
            x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
            x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
            x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
        ]
        return canvas.create_polygon(pts, smooth=True, **kwargs)

    # --------------------------------------------------------------------------
    # UI CONSTRUCTION
    # --------------------------------------------------------------------------
    def _build_layout(self) -> None:
        # 1. TOP COMMAND BAR
        topbar = tk.Frame(self.root, bg=THEME["bg_panel"], height=64)
        topbar.pack(fill=tk.X)
        topbar.pack_propagate(False)

        tk.Frame(self.root, bg=THEME["border"], height=1).pack(fill=tk.X)

        brand_left = tk.Frame(topbar, bg=THEME["bg_panel"])
        brand_left.pack(side=tk.LEFT, padx=24)

        # Emblem badge
        emblem = tk.Canvas(brand_left, width=32, height=32, bg=THEME["bg_panel"], highlightthickness=0)
        emblem.pack(side=tk.LEFT, padx=(0, 12))
        self._round_rect(emblem, 2, 2, 30, 30, r=9, fill=THEME["cyan_glow"], outline=THEME["cyan"], width=1.5)
        emblem.create_oval(10, 10, 22, 22, fill=THEME["cyan"], outline="")

        title_stack = tk.Frame(brand_left, bg=THEME["bg_panel"])
        title_stack.pack(side=tk.LEFT)
        tk.Label(
            title_stack,
            text="AURA-26  //  VACUUM STUDIO",
            font=("Segoe UI", 12, "bold"),
            fg=THEME["text_primary"],
            bg=THEME["bg_panel"],
        ).pack(anchor="w")
        tk.Label(
            title_stack,
            text="Table-Driven Rational Agent  •  Deterministic 2×2 Grid World",
            font=("Segoe UI", 8),
            fg=THEME["text_secondary"],
            bg=THEME["bg_panel"],
        ).pack(anchor="w")

        # Live Status Pill on right of topbar
        brand_right = tk.Frame(topbar, bg=THEME["bg_panel"])
        brand_right.pack(side=tk.RIGHT, padx=24)

        self.status_pill_canvas = tk.Canvas(brand_right, width=168, height=30, bg=THEME["bg_panel"], highlightthickness=0)
        self.status_pill_canvas.pack()
        self.state_label = "STANDBY"
        self.state_color = THEME["cyan"]
        self._draw_status_pill()

        # 2. MAIN WORKSPACE (Left Arena + Right Telemetry Console)
        workspace = tk.Frame(self.root, bg=THEME["bg_canvas"], padx=24, pady=20)
        workspace.pack(fill=tk.BOTH)

        # Left Arena Container
        arena_shell = tk.Frame(
            workspace,
            bg=THEME["bg_panel"],
            highlightbackground=THEME["border"],
            highlightthickness=1,
            padx=6,
            pady=6,
        )
        arena_shell.pack(side=tk.LEFT, padx=(0, 20))

        arena_header = tk.Frame(arena_shell, bg=THEME["bg_panel"], padx=14, pady=8)
        arena_header.pack(fill=tk.X)
        tk.Label(
            arena_header,
            text="ENVIRONMENT ARENA",
            font=("Segoe UI", 8, "bold"),
            fg=THEME["text_secondary"],
            bg=THEME["bg_panel"],
        ).pack(side=tk.LEFT)
        tk.Label(
            arena_header,
            text="Click any tile to toggle dirt",
            font=("Segoe UI", 8),
            fg=THEME["cyan"],
            bg=THEME["bg_panel"],
        ).pack(side=tk.RIGHT)

        canvas_w = self.env.cols * CELL_SIZE + (self.env.cols - 1) * TILE_GAP + ARENA_PAD * 2
        canvas_h = self.env.rows * CELL_SIZE + (self.env.rows - 1) * TILE_GAP + ARENA_PAD * 2

        self.canvas = tk.Canvas(
            arena_shell,
            width=canvas_w,
            height=canvas_h,
            bg=THEME["bg_inset"],
            highlightthickness=1,
            highlightbackground=THEME["border"],
            cursor="hand2",
        )
        self.canvas.pack(padx=8, pady=(0, 8))
        self.canvas.bind("<Button-1>", self._on_canvas_click)
        self.canvas.bind("<Motion>", self._on_canvas_hover)
        self.canvas.bind("<Leave>", self._on_canvas_leave)

        # Right Telemetry Console
        console = tk.Frame(workspace, bg=THEME["bg_canvas"], width=300)
        console.pack(side=tk.RIGHT, fill=tk.Y)
        console.pack_propagate(False)

        # KPI Row (Steps, Score, Cleanliness %)
        kpi_row = tk.Frame(console, bg=THEME["bg_canvas"])
        kpi_row.pack(fill=tk.X, pady=(0, 12))

        self.step_var = tk.StringVar(value="00")
        self.score_var = tk.StringVar(value="0")
        self.clean_var = tk.StringVar(value="0%")

        self._build_kpi_card(kpi_row, "STEPS", self.step_var, THEME["cyan"]).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6)
        )
        self._build_kpi_card(kpi_row, "SCORE", self.score_var, THEME["emerald"]).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=4
        )
        self._build_kpi_card(kpi_row, "CLEAN", self.clean_var, THEME["amber"]).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(6, 0)
        )

        # Cleanliness Progress Bar Card
        prog_card = tk.Frame(
            console,
            bg=THEME["bg_panel"],
            highlightbackground=THEME["border"],
            highlightthickness=1,
            padx=14,
            pady=10,
        )
        prog_card.pack(fill=tk.X, pady=(0, 12))

        prog_top = tk.Frame(prog_card, bg=THEME["bg_panel"])
        prog_top.pack(fill=tk.X, pady=(0, 6))
        tk.Label(
            prog_top, text="ROOM SANITATION PROGRESS", font=("Segoe UI", 8, "bold"), fg=THEME["text_secondary"], bg=THEME["bg_panel"]
        ).pack(side=tk.LEFT)
        self.clean_count_var = tk.StringVar(value="0 / 4 TILES")
        tk.Label(
            prog_top, textvariable=self.clean_count_var, font=("Consolas", 8, "bold"), fg=THEME["emerald"], bg=THEME["bg_panel"]
        ).pack(side=tk.RIGHT)

        self.prog_canvas = tk.Canvas(prog_card, height=8, bg=THEME["bg_inset"], highlightthickness=0)
        self.prog_canvas.pack(fill=tk.X)

        # Sensor & Decision Inspector Card
        sensor_card = tk.Frame(
            console,
            bg=THEME["bg_panel"],
            highlightbackground=THEME["border"],
            highlightthickness=1,
            padx=14,
            pady=12,
        )
        sensor_card.pack(fill=tk.X, pady=(0, 12))

        tk.Label(
            sensor_card, text="ACTIVE SENSOR PERCEPT", font=("Segoe UI", 8, "bold"), fg=THEME["text_secondary"], bg=THEME["bg_panel"]
        ).pack(anchor="w")
        self.percept_var = tk.StringVar(value="((0, 0), 'DIRTY')")
        tk.Label(
            sensor_card, textvariable=self.percept_var, font=("Consolas", 11, "bold"), fg=THEME["text_primary"], bg=THEME["bg_panel"]
        ).pack(anchor="w", pady=(2, 10))

        tk.Frame(sensor_card, bg=THEME["border"], height=1).pack(fill=tk.X, pady=(0, 10))

        action_row = tk.Frame(sensor_card, bg=THEME["bg_panel"])
        action_row.pack(fill=tk.X)

        left_act = tk.Frame(action_row, bg=THEME["bg_panel"])
        left_act.pack(side=tk.LEFT)
        tk.Label(
            left_act, text="DISPATCHED ACTION", font=("Segoe UI", 8, "bold"), fg=THEME["text_secondary"], bg=THEME["bg_panel"]
        ).pack(anchor="w")
        self.action_var = tk.StringVar(value="IDLE")
        tk.Label(
            left_act, textvariable=self.action_var, font=("Consolas", 12, "bold"), fg=THEME["cyan"], bg=THEME["bg_panel"]
        ).pack(anchor="w", pady=(2, 0))

        right_act = tk.Frame(action_row, bg=THEME["bg_panel"])
        right_act.pack(side=tk.RIGHT)
        tk.Label(
            right_act, text="STEP DELTA", font=("Segoe UI", 8, "bold"), fg=THEME["text_secondary"], bg=THEME["bg_panel"]
        ).pack(anchor="e")
        self.reward_var = tk.StringVar(value="0")
        self.reward_lbl = tk.Label(
            right_act, textvariable=self.reward_var, font=("Consolas", 12, "bold"), fg=THEME["text_secondary"], bg=THEME["bg_panel"]
        )
        self.reward_lbl.pack(anchor="e", pady=(2, 0))

        # Execution Stream Log
        log_card = tk.Frame(
            console,
            bg=THEME["bg_panel"],
            highlightbackground=THEME["border"],
            highlightthickness=1,
            padx=12,
            pady=10,
        )
        log_card.pack(fill=tk.BOTH, expand=True)

        log_hdr = tk.Frame(log_card, bg=THEME["bg_panel"])
        log_hdr.pack(fill=tk.X, pady=(0, 6))
        tk.Label(
            log_hdr, text="PERCEPT-ACTION STREAM", font=("Segoe UI", 8, "bold"), fg=THEME["text_secondary"], bg=THEME["bg_panel"]
        ).pack(side=tk.LEFT)
        tk.Label(
            log_hdr, text="LOOKUP TABLE", font=("Consolas", 7, "bold"), fg=THEME["violet"], bg=THEME["bg_panel"]
        ).pack(side=tk.RIGHT)

        self.log_text = tk.Text(
            log_card,
            height=9,
            bg=THEME["bg_inset"],
            fg=THEME["text_primary"],
            font=("Consolas", 8),
            relief=tk.FLAT,
            padx=8,
            pady=8,
            state=tk.DISABLED,
        )
        self.log_text.pack(fill=tk.BOTH, expand=True)
        self.log_text.tag_configure("step", foreground=THEME["text_secondary"])
        self.log_text.tag_configure("suck", foreground=THEME["emerald"])
        self.log_text.tag_configure("move", foreground=THEME["cyan"])
        self.log_text.tag_configure("noop", foreground=THEME["amber"])
        self.log_text.tag_configure("done", foreground=THEME["violet"])

        # 3. BOTTOM CONTROL DOCK
        tk.Frame(self.root, bg=THEME["border"], height=1).pack(fill=tk.X)
        dock = tk.Frame(self.root, bg=THEME["bg_panel"], padx=24, pady=14)
        dock.pack(fill=tk.X)

        self.start_btn = RoundedButton(
            dock,
            text="▶  Start Agent",
            command=self.toggle_run,
            width=145,
            height=38,
            bg_color=THEME["btn_primary"],
            hover_color=THEME["btn_primary_hover"],
            border_color=THEME["cyan"],
        )
        self.start_btn.pack(side=tk.LEFT, padx=(0, 10))

        RoundedButton(
            dock,
            text="⏭  Step Once",
            command=self.step_once,
            width=125,
            height=38,
        ).pack(side=tk.LEFT, padx=(0, 10))

        RoundedButton(
            dock,
            text="↺  Reset",
            command=self.reset,
            width=105,
            height=38,
        ).pack(side=tk.LEFT, padx=(0, 10))

        RoundedButton(
            dock,
            text="✦  Randomize Dirt",
            command=self.randomize_dirt,
            width=145,
            height=38,
            bg_color=THEME["btn_danger"],
            hover_color=THEME["btn_danger_hover"],
            border_color=THEME["amber"],
        ).pack(side=tk.LEFT)

        # Speed Control on Right
        speed_box = tk.Frame(dock, bg=THEME["bg_panel"])
        speed_box.pack(side=tk.RIGHT)
        tk.Label(
            speed_box, text="CYCLE SPEED", font=("Segoe UI", 8, "bold"), fg=THEME["text_secondary"], bg=THEME["bg_panel"]
        ).pack(side=tk.LEFT, padx=(0, 8))

        self.speed_scale = tk.Scale(
            speed_box,
            from_=150,
            to=1200,
            orient=tk.HORIZONTAL,
            showvalue=False,
            length=110,
            bg=THEME["bg_panel"],
            fg=THEME["text_primary"],
            troughcolor=THEME["bg_inset"],
            highlightthickness=0,
            activebackground=THEME["cyan"],
        )
        self.speed_scale.set(700)
        self.speed_scale.pack(side=tk.LEFT)

    def _build_kpi_card(self, parent: tk.Widget, title: str, var: tk.StringVar, accent: str) -> tk.Frame:
        card = tk.Frame(
            parent,
            bg=THEME["bg_panel"],
            highlightbackground=THEME["border"],
            highlightthickness=1,
            padx=10,
            pady=8,
        )
        tk.Label(card, text=title, font=("Segoe UI", 7, "bold"), fg=THEME["text_secondary"], bg=THEME["bg_panel"]).pack(
            anchor="w"
        )
        tk.Label(card, textvariable=var, font=("Segoe UI", 15, "bold"), fg=accent, bg=THEME["bg_panel"]).pack(anchor="w")
        return card

    def _draw_status_pill(self) -> None:
        c = self.status_pill_canvas
        c.delete("all")
        self._round_rect(c, 1, 1, 167, 29, r=14, fill=THEME["bg_card"], outline=self.state_color, width=1.2)
        c.create_oval(14, 11, 22, 19, fill=self.state_color, outline="")
        c.create_text(92, 15, text=self.state_label, font=("Segoe UI", 8, "bold"), fill=self.state_color)

    def _update_progress_bar(self) -> None:
        total = self.env.rows * self.env.cols
        clean_tiles = sum(1 for dirty in self.env.grid.values() if not dirty)
        pct = int(round((clean_tiles / total) * 100)) if total else 100

        self.clean_var.set(f"{pct}%")
        self.clean_count_var.set(f"{clean_tiles} / {total} TILES")

        self.prog_canvas.update_idletasks()
        w = max(self.prog_canvas.winfo_width(), 260)
        self.prog_canvas.delete("all")
        self._round_rect(self.prog_canvas, 0, 0, w, 8, r=4, fill=THEME["bg_inset"], outline="")
        if clean_tiles > 0:
            fill_w = max(12, int((clean_tiles / total) * w))
            bar_color = THEME["emerald"] if clean_tiles == total else THEME["cyan"]
            self._round_rect(self.prog_canvas, 0, 0, fill_w, 8, r=4, fill=bar_color, outline="")

    # --------------------------------------------------------------------------
    # INTERACTIVE EVENTS
    # --------------------------------------------------------------------------
    def _cell_at_pixel(self, x: int, y: int) -> Optional[Tuple[int, int]]:
        for r in range(self.env.rows):
            for c in range(self.env.cols):
                x1, y1, x2, y2 = self._tile_bounds(r, c)
                if x1 <= x <= x2 and y1 <= y <= y2:
                    return (r, c)
        return None

    def _on_canvas_hover(self, event: tk.Event) -> None:
        self.hovered_cell = self._cell_at_pixel(event.x, event.y)

    def _on_canvas_leave(self, _event: tk.Event) -> None:
        self.hovered_cell = None

    def _on_canvas_click(self, event: tk.Event) -> None:
        cell = self._cell_at_pixel(event.x, event.y)
        if cell is not None:
            self.env.grid[cell] = not self.env.grid[cell]
            self.percept_var.set(str(self.env.get_percept()))
            self._update_progress_bar()

    # --------------------------------------------------------------------------
    # SIMULATION CONTROL & STEP LOGIC
    # --------------------------------------------------------------------------
    def _append_log(self, prefix: str, body: str, tag: str) -> None:
        self.log_text.configure(state=tk.NORMAL)
        self.log_text.insert(tk.END, prefix, "step")
        self.log_text.insert(tk.END, body + "\n", tag)
        self.log_text.see(tk.END)
        self.log_text.configure(state=tk.DISABLED)

    def _sync_telemetry(self, action_text: str, reward: int) -> None:
        self.step_var.set(f"{self.step_count:02d}")
        self.score_var.set(f"{self.env.score:+d}" if self.env.score != 0 else "0")
        self.percept_var.set(str(self.env.get_percept()))
        self.action_var.set(action_text)

        if reward > 0:
            self.reward_var.set(f"+{reward}")
            self.reward_lbl.configure(fg=THEME["emerald"])
        elif reward < 0:
            self.reward_var.set(f"{reward}")
            self.reward_lbl.configure(fg=THEME["rose"])
        else:
            self.reward_var.set("0")
            self.reward_lbl.configure(fg=THEME["text_secondary"])

        self._update_progress_bar()

    def step_once(self) -> bool:
        if self.step_count >= self.max_steps:
            self.running = False
            self.state_label = "MAX STEPS"
            self.state_color = THEME["amber"]
            self._draw_status_pill()
            self.start_btn.set_text("▶  Start Agent")
            return False

        self.step_count += 1
        percept = self.env.get_percept()
        action = self.agent.act(percept)
        _, reward, done = self.env.step(action)

        # Trigger smooth movement interpolation
        self.start_bx, self.start_by = self.anim_bx, self.anim_by
        self.target_bx, self.target_by = self._cell_center(self.env.agent_pos)
        self.move_progress = 0.0

        if not self.trail or self.trail[-1] != self.env.agent_pos:
            self.trail.append(self.env.agent_pos)

        # Trigger SUCK shockwave & floating score badge
        if action == "SUCK":
            self.suck_ripple = 0.01
            self.suck_origin = (self.target_bx, self.target_by)

        badge_color = THEME["emerald"] if reward > 0 else (THEME["rose"] if reward < 0 else THEME["text_secondary"])
        badge_text = f"+{reward}" if reward > 0 else str(reward)
        self.floating_badges.append(
            {"x": self.target_bx + 26, "y": self.target_by - 28, "text": badge_text, "color": badge_color, "life": 1.0}
        )

        # Log stream entry
        tag = "suck" if action == "SUCK" else ("noop" if action == "NOOP" else "move")
        self._append_log(f"[{self.step_count:02d}] ", f"{percept[0]} {percept[1]:<5} → {action}", tag)
        self._sync_telemetry(action, reward)

        if done or action == "NOOP":
            self.running = False
            self.start_btn.set_text("▶  Start Agent")
            if self.env.is_all_clean():
                self.state_label = "ALL CLEAN ✓"
                self.state_color = THEME["emerald"]
                self._append_log("─── ", f"ROOM CLEANED IN {self.env.steps} STEPS", "done")
            else:
                self.state_label = "HALTED (NOOP)"
                self.state_color = THEME["amber"]
                self._append_log("─── ", "STOPPED ON UNMAPPED / NOOP STATE", "noop")
            self._draw_status_pill()
            return False

        return True

    def _loop(self) -> None:
        if self.running and self.step_once():
            delay = 1350 - self.speed_scale.get()
            self.root.after(delay, self._loop)

    def toggle_run(self) -> None:
        if self.running:
            self.running = False
            self.state_label = "PAUSED"
            self.state_color = THEME["amber"]
            self._draw_status_pill()
            self.start_btn.set_text("▶  Resume")
        else:
            self.running = True
            self.state_label = "ACTIVE RUN"
            self.state_color = THEME["cyan"]
            self._draw_status_pill()
            self.start_btn.set_text("⏸  Pause")
            self._loop()

    def reset(self, custom_dirt: Optional[Dict[Tuple[int, int], bool]] = None) -> None:
        self.running = False
        self.step_count = 0
        self.trail = [(0, 0)]
        self.floating_badges.clear()
        self.suck_ripple = 0.0

        dirt_map = custom_dirt if custom_dirt is not None else self.initial_dirt
        self.env = VacuumEnv(rows=2, cols=2, initial_dirt=dirt_map, start_pos=(0, 0))
        self.agent.reset()

        self.anim_bx, self.anim_by = self._cell_center((0, 0))
        self.start_bx, self.start_by = self.anim_bx, self.anim_by
        self.target_bx, self.target_by = self.anim_bx, self.anim_by
        self.move_progress = 1.0

        self.state_label = "STANDBY"
        self.state_color = THEME["cyan"]
        self._draw_status_pill()
        self.start_btn.set_text("▶  Start Agent")

        self.log_text.configure(state=tk.NORMAL)
        self.log_text.delete("1.0", tk.END)
        self.log_text.configure(state=tk.DISABLED)

        self._sync_telemetry("IDLE", 0)

    def randomize_dirt(self) -> None:
        import random
        rand_dirt = {(r, c): random.choice([True, False]) for r in range(2) for c in range(2)}
        if not any(rand_dirt.values()):
            rand_dirt[(0, 0)] = True
        self.reset(custom_dirt=rand_dirt)
        self._append_log("SYS ", "Generated randomized dirt layout", "done")

    # --------------------------------------------------------------------------
    # 60 FPS RENDER & ANIMATION LOOP
    # --------------------------------------------------------------------------
    def _animate_frame(self) -> None:
        self.pulse_phase = (self.pulse_phase + 0.09) % (2 * math.pi)

        if self.move_progress < 1.0:
            self.move_progress = min(1.0, self.move_progress + 0.14)
            eased = ease_out_cubic(self.move_progress)
            self.anim_bx = lerp(self.start_bx, self.target_bx, eased)
            self.anim_by = lerp(self.start_by, self.target_by, eased)

        if 0.0 < self.suck_ripple < 1.0:
            self.suck_ripple = min(1.0, self.suck_ripple + 0.07)
        elif self.suck_ripple >= 1.0:
            self.suck_ripple = 0.0

        for badge in self.floating_badges:
            badge["y"] -= 0.75
            badge["life"] -= 0.03
        self.floating_badges = [b for b in self.floating_badges if b["life"] > 0]

        self._render_arena()
        self.root.after(16, self._animate_frame)

    def _render_arena(self) -> None:
        c = self.canvas
        c.delete("all")

        # Subtle background tech grid lines
        w = int(c["width"])
        h = int(c["height"])
        for gx in range(0, w, 24):
            c.create_line(gx, 0, gx, h, fill="#0D1424", width=1)
        for gy in range(0, h, 24):
            c.create_line(0, gy, w, gy, fill="#0D1424", width=1)

        # Render Floor Tiles
        for r in range(self.env.rows):
            for col in range(self.env.cols):
                x1, y1, x2, y2 = self._tile_bounds(r, col)
                is_dirty = self.env.grid[(r, col)]
                is_hover = self.hovered_cell == (r, col)

                if is_dirty:
                    fill = THEME["tile_dirty_hover"] if is_hover else THEME["tile_dirty"]
                    edge = THEME["amber"] if is_hover else THEME["tile_dirty_edge"]
                else:
                    fill = THEME["tile_clean_hover"] if is_hover else THEME["tile_clean"]
                    edge = THEME["cyan"] if is_hover else THEME["tile_clean_edge"]

                self._round_rect(c, x1, y1, x2, y2, r=20, fill=fill, outline=edge, width=2 if is_hover else 1.5)

                # Top header strip inside tile
                c.create_text(
                    x1 + 16, y1 + 16, anchor="nw", text=f"TILE ({r},{col})", font=("Consolas", 8, "bold"), fill=THEME["text_secondary"]
                )

                pill_bg = THEME["amber_glow"] if is_dirty else THEME["emerald_bg"]
                pill_fg = THEME["amber"] if is_dirty else THEME["emerald"]
                pill_txt = "DIRTY" if is_dirty else "CLEAN"
                self._round_rect(c, x2 - 64, y1 + 11, x2 - 12, y1 + 29, r=8, fill=pill_bg, outline="")
                c.create_text(x2 - 38, y1 + 20, text=pill_txt, font=("Segoe UI", 7, "bold"), fill=pill_fg)

                # Ambient floating dust cluster on dirty tiles
                cx, cy = (x1 + x2) / 2.0, (y1 + y2) / 2.0 + 8.0
                if is_dirty:
                    specks = [(-32, 18, 4.5), (30, 22, 5.0), (-24, -18, 3.5), (34, -14, 4.0), (4, 34, 4.0), (-8, 24, 3.0)]
                    for idx, (dx, dy, rad) in enumerate(specks):
                        bob = math.sin(self.pulse_phase + idx) * 2.2
                        c.create_oval(
                            cx + dx - rad,
                            cy + dy + bob - rad,
                            cx + dx + rad,
                            cy + dy + bob + rad,
                            fill=THEME["amber"],
                            outline="",
                        )
                else:
                    # Subtle clean floor reticle
                    c.create_oval(cx - 18, cy - 18, cx + 18, cy + 18, outline="#192847", width=1.2)

        # Navigation Trail
        if len(self.trail) > 1:
            pts: List[float] = []
            for pos in self.trail:
                pts.extend(self._cell_center(pos))
            pts.extend([self.anim_bx, self.anim_by])
            c.create_line(*pts, fill=THEME["cyan_deep"], width=2.5, dash=(5, 5), capstyle=tk.ROUND)

        # SUCK Vacuum Pulse Shockwave
        if self.suck_ripple > 0.0 and self.suck_origin is not None:
            sx, sy = self.suck_origin
            rad = 24 + self.suck_ripple * 56
            c.create_oval(sx - rad, sy - rad, sx + rad, sy + rad, outline=THEME["emerald"], width=2.5)

        # Render Autonomous Vacuum Bot (Multi-layered Chassis)
        bx, by = self.anim_bx, self.anim_by
        pulse_r = 40 + math.sin(self.pulse_phase) * 3.0

        # Outer LIDAR sensor halo
        c.create_oval(bx - pulse_r, by - pulse_r, bx + pulse_r, by + pulse_r, outline=THEME["cyan"], width=1.5)
        # Drop shadow
        c.create_oval(bx - 31, by - 27, bx + 31, by + 35, fill="#04070D", outline="")
        # Outer metallic bumper ring
        c.create_oval(bx - 31, by - 31, bx + 31, by + 31, fill="#1E293B", outline=THEME["cyan"], width=2)
        # Inner core chassis
        c.create_oval(bx - 24, by - 24, bx + 24, by + 24, fill="#0F172A", outline="#334155", width=1)
        # Glowing Cyan Optical Visor
        self._round_rect(c, bx - 15, by - 9, bx + 15, by + 1, r=5, fill=THEME["cyan"], outline="")
        c.create_line(bx - 10, by - 4, bx + 10, by - 4, fill="#ECFEFF", width=1.5)
        # Chassis ID badge
        c.create_text(bx, by + 13, text="AURA-01", font=("Consolas", 7, "bold"), fill=THEME["text_primary"])

        # Floating Reward Popups (+10 / -1)
        for b in self.floating_badges:
            c.create_text(b["x"], b["y"], text=b["text"], font=("Consolas", 11, "bold"), fill=b["color"])


if __name__ == "__main__":
    root = tk.Tk()
    app = VacuumStudioApp(root)
    root.mainloop()
