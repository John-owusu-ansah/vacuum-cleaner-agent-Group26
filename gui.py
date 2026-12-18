"""AURA-26 // Minimalistic Autonomous Vacuum Agent Studio.

A refined, presentation-grade desktop interface for the Group 26 Table-Driven
Vacuum Cleaner Simulation. Built with Python's standard `tkinter` library
(zero external dependencies) and 100% compatible with `src.vacuum_env.VacuumEnv`
and `src.agent.TableDrivenAgent`.

Key Refinements:
- Restrained, high-contrast "Obsidian & Slate" design system.
- Smooth, non-blocking 60 FPS animation loop with eased motion & zero flicker.
- Minimalistic geometric bot design (AURA-01) with subtle active indicator.
- Clean responsive layout using grid geometry manager & consistent typography.
- Preserves all existing features: Start/Pause/Resume, Step Once, Reset,
  Randomize Dirt, interactive tile toggling, live telemetry, progress bar,
  speed control, and color-coded execution stream.
"""

from __future__ import annotations

import math
import random
import tkinter as tk
from typing import Callable, Dict, List, Optional, Tuple

from src.agent import TableDrivenAgent
from src.vacuum_env import VacuumEnv


# ==============================================================================
# DESIGN SYSTEM — MINIMALISTIC "OBSIDIAN & SLATE" PALETTE
# ==============================================================================
PALETTE = {
    # Surfaces
    "bg_app": "#090D16",          # Deep matte obsidian
    "bg_surface": "#0F1623",      # Primary elevated surface
    "bg_surface_alt": "#151E2E",  # Secondary card / button surface
    "bg_inset": "#0B101B",        # Recessed well (arena & stream log)

    # Hairline Borders
    "border": "#1E293B",
    "border_strong": "#334155",
    "border_focus": "#38BDF8",

    # Typography
    "text_primary": "#F1F5F9",
    "text_secondary": "#94A3B8",
    "text_muted": "#64748B",

    # Semantic Accents (restrained, high contrast)
    "accent": "#38BDF8",          # Calm sky-cyan for active agent & focus
    "accent_hover": "#0EA5E9",
    "accent_muted": "#0C2D42",
    "success": "#10B981",         # Emerald for clean tiles & +rewards
    "success_bg": "#063529",
    "warning": "#F59E0B",         # Amber for dirty tiles & paused state
    "warning_bg": "#3A2308",
    "danger": "#F43F5E",          # Soft rose for step penalties

    # Arena Tile States
    "tile_clean": "#111927",
    "tile_clean_hover": "#162133",
    "tile_dirty": "#211912",
    "tile_dirty_hover": "#2B2016",
}

FONT_SANS = "Segoe UI"
FONT_MONO = "Consolas"

TILE_SIZE = 180
TILE_GAP = 16
ARENA_PADDING = 28


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def ease_out_quart(t: float) -> float:
    return 1.0 - pow(1.0 - t, 4)


def hex_to_rgb(hx: str) -> Tuple[int, int, int]:
    hx = hx.lstrip("#")
    return int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16)


def blend_hex(c1: str, c2: str, t: float) -> str:
    """Smoothly interpolate between two hex colors."""
    t = max(0.0, min(1.0, t))
    r1, g1, b1 = hex_to_rgb(c1)
    r2, g2, b2 = hex_to_rgb(c2)
    return f"#{int(lerp(r1, r2, t)):02x}{int(lerp(g1, g2, t)):02x}{int(lerp(b1, b2, t)):02x}"


def rounded_rect_points(x1: float, y1: float, x2: float, y2: float, r: float) -> List[float]:
    return [
        x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
        x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
        x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
    ]


class SmoothButton(tk.Canvas):
    """Minimalistic rounded button with interpolated hover transition & press feedback."""

    def __init__(
        self,
        parent: tk.Widget,
        text: str,
        command: Callable[[], None],
        width: int = 132,
        height: int = 36,
        radius: int = 8,
        bg_color: str = PALETTE["bg_surface_alt"],
        hover_color: str = "#1E293B",
        border_color: str = PALETTE["border_strong"],
        fg_color: str = PALETTE["text_primary"],
        parent_bg: str = PALETTE["bg_surface"],
        font: Tuple[str, int, str] = (FONT_SANS, 9, "bold"),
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

        self._hover_t = 0.0
        self._target_hover = 0.0
        self._pressed = False
        self._animating = False

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)
        self._draw()

    def set_text(self, text: str) -> None:
        if self.text != text:
            self.text = text
            self._draw()

    def set_variant(self, bg_color: str, hover_color: str, border_color: str, fg_color: str) -> None:
        self.bg_color = bg_color
        self.hover_color = hover_color
        self.border_color = border_color
        self.fg_color = fg_color
        self._draw()

    def _animate(self) -> None:
        diff = self._target_hover - self._hover_t
        if abs(diff) < 0.04:
            self._hover_t = self._target_hover
            self._animating = False
            self._draw()
            return
        self._hover_t += diff * 0.28
        self._draw()
        self.after(16, self._animate)

    def _start_anim(self) -> None:
        if not self._animating:
            self._animating = True
            self._animate()

    def _draw(self) -> None:
        self.delete("all")
        fill = blend_hex(self.bg_color, self.hover_color, self._hover_t)
        outline = blend_hex(self.border_color, PALETTE["accent"], self._hover_t * 0.35)
        dy = 1 if self._pressed else 0
        pts = rounded_rect_points(1, 1 + dy, self.w - 1, self.h - 1, self.r)
        self.create_polygon(pts, smooth=True, fill=fill, outline=outline, width=1)
        self.create_text(
            self.w / 2,
            self.h / 2 + dy,
            text=self.text,
            fill=self.fg_color,
            font=self.font,
        )

    def _on_enter(self, _event: tk.Event) -> None:
        self._target_hover = 1.0
        self._start_anim()

    def _on_leave(self, _event: tk.Event) -> None:
        self._target_hover = 0.0
        self._pressed = False
        self._start_anim()

    def _on_press(self, _event: tk.Event) -> None:
        self._pressed = True
        self._draw()

    def _on_release(self, event: tk.Event) -> None:
        was_pressed = self._pressed
        self._pressed = False
        self._draw()
        if was_pressed and 0 <= event.x <= self.w and 0 <= event.y <= self.h:
            self.command()


class VacuumStudioApp:
    """Refined, presentation-grade studio for the Table-Driven Vacuum Cleaner Agent."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("AURA-26  —  Autonomous Vacuum Agent Studio")
        self.root.configure(bg=PALETTE["bg_app"])
        self.root.minsize(860, 610)

        # Core simulation state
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

        # Animation state (smooth 60 FPS interpolation)
        self.anim_bx, self.anim_by = self._cell_center((0, 0))
        self.start_bx, self.start_by = self.anim_bx, self.anim_by
        self.target_bx, self.target_by = self.anim_bx, self.anim_by
        self.move_progress = 1.0
        self.pulse_phase = 0.0
        self.suck_ripple = 0.0
        self.suck_origin: Optional[Tuple[float, float]] = None
        self.prog_display = 0.0
        self.prog_target = 0.0
        self.floating_badges: List[Dict] = []
        self._loop_job: Optional[str] = None

        self._build_layout()
        self._sync_telemetry("IDLE", 0)
        self._animate_frame()

    # --------------------------------------------------------------------------
    # GEOMETRY
    # --------------------------------------------------------------------------
    def _tile_bounds(self, r: int, c: int) -> Tuple[float, float, float, float]:
        x1 = ARENA_PADDING + c * (TILE_SIZE + TILE_GAP)
        y1 = ARENA_PADDING + r * (TILE_SIZE + TILE_GAP)
        return x1, y1, x1 + TILE_SIZE, y1 + TILE_SIZE

    def _cell_center(self, pos: Tuple[int, int]) -> Tuple[float, float]:
        x1, y1, x2, y2 = self._tile_bounds(pos[0], pos[1])
        return (x1 + x2) / 2.0, (y1 + y2) / 2.0 + 6.0

    # --------------------------------------------------------------------------
    # LAYOUT CONSTRUCTION
    # --------------------------------------------------------------------------
    def _build_layout(self) -> None:
        self.root.grid_columnconfigure(0, weight=1)
        self.root.grid_rowconfigure(1, weight=1)

        # ── 1. HEADER BAR ─────────────────────────────────────────────────────
        header = tk.Frame(self.root, bg=PALETTE["bg_surface"], height=64)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)
        header.grid_columnconfigure(1, weight=1)

        brand_wrap = tk.Frame(header, bg=PALETTE["bg_surface"])
        brand_wrap.grid(row=0, column=0, padx=28, pady=14, sticky="w")

        # Minimal geometric emblem
        emblem = tk.Canvas(brand_wrap, width=30, height=30, bg=PALETTE["bg_surface"], highlightthickness=0)
        emblem.pack(side=tk.LEFT, padx=(0, 12))
        emblem.create_polygon(
            rounded_rect_points(2, 2, 28, 28, 8),
            smooth=True,
            fill=PALETTE["accent_muted"],
            outline=PALETTE["accent"],
            width=1.2,
        )
        emblem.create_oval(10, 10, 20, 20, fill=PALETTE["accent"], outline="")

        title_stack = tk.Frame(brand_wrap, bg=PALETTE["bg_surface"])
        title_stack.pack(side=tk.LEFT)
        tk.Label(
            title_stack,
            text="AURA-26",
            font=(FONT_SANS, 12, "bold"),
            fg=PALETTE["text_primary"],
            bg=PALETTE["bg_surface"],
        ).pack(anchor="w")
        tk.Label(
            title_stack,
            text="Table-Driven Vacuum Agent  ·  Group 26",
            font=(FONT_SANS, 8),
            fg=PALETTE["text_secondary"],
            bg=PALETTE["bg_surface"],
        ).pack(anchor="w")

        # Live status pill
        self.state_label = "STANDBY"
        self.state_color = PALETTE["accent"]
        self.status_pill = tk.Canvas(header, width=152, height=28, bg=PALETTE["bg_surface"], highlightthickness=0)
        self.status_pill.grid(row=0, column=2, padx=28, pady=18, sticky="e")
        self._draw_status_pill()

        tk.Frame(self.root, bg=PALETTE["border"], height=1).grid(row=0, column=0, sticky="sew")

        # ── 2. MAIN WORKSPACE ─────────────────────────────────────────────────
        workspace = tk.Frame(self.root, bg=PALETTE["bg_app"], padx=28, pady=24)
        workspace.grid(row=1, column=0, sticky="nsew")
        workspace.grid_columnconfigure(0, weight=1)
        workspace.grid_columnconfigure(1, weight=0)
        workspace.grid_rowconfigure(0, weight=1)

        # Left: Environment Arena Card
        arena_card = tk.Frame(
            workspace,
            bg=PALETTE["bg_surface"],
            highlightbackground=PALETTE["border"],
            highlightthickness=1,
        )
        arena_card.grid(row=0, column=0, sticky="nsew", padx=(0, 20))
        arena_card.grid_columnconfigure(0, weight=1)
        arena_card.grid_rowconfigure(1, weight=1)

        arena_top = tk.Frame(arena_card, bg=PALETTE["bg_surface"], padx=18, pady=12)
        arena_top.grid(row=0, column=0, sticky="ew")
        tk.Label(
            arena_top,
            text="ENVIRONMENT GRID",
            font=(FONT_SANS, 8, "bold"),
            fg=PALETTE["text_secondary"],
            bg=PALETTE["bg_surface"],
        ).pack(side=tk.LEFT)
        tk.Label(
            arena_top,
            text="Click any tile to toggle dirt",
            font=(FONT_SANS, 8),
            fg=PALETTE["text_muted"],
            bg=PALETTE["bg_surface"],
        ).pack(side=tk.RIGHT)

        canvas_w = self.env.cols * TILE_SIZE + (self.env.cols - 1) * TILE_GAP + ARENA_PADDING * 2
        canvas_h = self.env.rows * TILE_SIZE + (self.env.rows - 1) * TILE_GAP + ARENA_PADDING * 2

        arena_inner = tk.Frame(arena_card, bg=PALETTE["bg_surface"], padx=14, pady=0)
        arena_inner.grid(row=1, column=0, sticky="nsew", pady=(0, 14))
        arena_inner.grid_columnconfigure(0, weight=1)
        arena_inner.grid_rowconfigure(0, weight=1)

        self.canvas = tk.Canvas(
            arena_inner,
            width=canvas_w,
            height=canvas_h,
            bg=PALETTE["bg_inset"],
            highlightthickness=1,
            highlightbackground=PALETTE["border"],
            cursor="hand2",
        )
        self.canvas.grid(row=0, column=0)
        self.canvas.bind("<Button-1>", self._on_canvas_click)
        self.canvas.bind("<Motion>", self._on_canvas_hover)
        self.canvas.bind("<Leave>", self._on_canvas_leave)

        # Right: Minimal Telemetry Sidebar
        sidebar = tk.Frame(workspace, bg=PALETTE["bg_app"], width=320)
        sidebar.grid(row=0, column=1, sticky="ns")
        sidebar.grid_propagate(False)
        sidebar.grid_columnconfigure(0, weight=1)
        sidebar.grid_rowconfigure(3, weight=1)

        # KPI Strip (Steps / Score / Clean %)
        kpi_strip = tk.Frame(sidebar, bg=PALETTE["bg_app"])
        kpi_strip.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        for i in range(3):
            kpi_strip.grid_columnconfigure(i, weight=1)

        self.step_var = tk.StringVar(value="00")
        self.score_var = tk.StringVar(value="0")
        self.clean_var = tk.StringVar(value="0%")

        self._build_kpi(kpi_strip, "STEPS", self.step_var, PALETTE["text_primary"]).grid(
            row=0, column=0, sticky="ew", padx=(0, 6)
        )
        self._build_kpi(kpi_strip, "SCORE", self.score_var, PALETTE["success"]).grid(
            row=0, column=1, sticky="ew", padx=3
        )
        self._build_kpi(kpi_strip, "CLEAN", self.clean_var, PALETTE["accent"]).grid(
            row=0, column=2, sticky="ew", padx=(6, 0)
        )

        # Cleanliness Progress Card
        prog_card = tk.Frame(
            sidebar,
            bg=PALETTE["bg_surface"],
            highlightbackground=PALETTE["border"],
            highlightthickness=1,
            padx=14,
            pady=12,
        )
        prog_card.grid(row=1, column=0, sticky="ew", pady=(0, 12))

        prog_hdr = tk.Frame(prog_card, bg=PALETTE["bg_surface"])
        prog_hdr.pack(fill=tk.X, pady=(0, 8))
        tk.Label(
            prog_hdr,
            text="COVERAGE",
            font=(FONT_SANS, 8, "bold"),
            fg=PALETTE["text_secondary"],
            bg=PALETTE["bg_surface"],
        ).pack(side=tk.LEFT)
        self.clean_count_var = tk.StringVar(value="0 / 4 clean")
        tk.Label(
            prog_hdr,
            textvariable=self.clean_count_var,
            font=(FONT_MONO, 8),
            fg=PALETTE["text_muted"],
            bg=PALETTE["bg_surface"],
        ).pack(side=tk.RIGHT)

        self.prog_canvas = tk.Canvas(prog_card, height=6, bg=PALETTE["bg_inset"], highlightthickness=0)
        self.prog_canvas.pack(fill=tk.X)

        # Sensor & Action Inspector Card
        inspector = tk.Frame(
            sidebar,
            bg=PALETTE["bg_surface"],
            highlightbackground=PALETTE["border"],
            highlightthickness=1,
            padx=14,
            pady=12,
        )
        inspector.grid(row=2, column=0, sticky="ew", pady=(0, 12))

        tk.Label(
            inspector,
            text="CURRENT PERCEPT",
            font=(FONT_SANS, 8, "bold"),
            fg=PALETTE["text_secondary"],
            bg=PALETTE["bg_surface"],
        ).pack(anchor="w")
        self.percept_var = tk.StringVar(value="((0, 0), 'DIRTY')")
        tk.Label(
            inspector,
            textvariable=self.percept_var,
            font=(FONT_MONO, 10, "bold"),
            fg=PALETTE["text_primary"],
            bg=PALETTE["bg_surface"],
        ).pack(anchor="w", pady=(3, 10))

        tk.Frame(inspector, bg=PALETTE["border"], height=1).pack(fill=tk.X, pady=(0, 10))

        act_row = tk.Frame(inspector, bg=PALETTE["bg_surface"])
        act_row.pack(fill=tk.X)

        act_left = tk.Frame(act_row, bg=PALETTE["bg_surface"])
        act_left.pack(side=tk.LEFT)
        tk.Label(
            act_left,
            text="ACTION",
            font=(FONT_SANS, 8, "bold"),
            fg=PALETTE["text_secondary"],
            bg=PALETTE["bg_surface"],
        ).pack(anchor="w")
        self.action_var = tk.StringVar(value="IDLE")
        tk.Label(
            act_left,
            textvariable=self.action_var,
            font=(FONT_MONO, 11, "bold"),
            fg=PALETTE["accent"],
            bg=PALETTE["bg_surface"],
        ).pack(anchor="w", pady=(2, 0))

        act_right = tk.Frame(act_row, bg=PALETTE["bg_surface"])
        act_right.pack(side=tk.RIGHT)
        tk.Label(
            act_right,
            text="REWARD",
            font=(FONT_SANS, 8, "bold"),
            fg=PALETTE["text_secondary"],
            bg=PALETTE["bg_surface"],
        ).pack(anchor="e")
        self.reward_var = tk.StringVar(value="0")
        self.reward_lbl = tk.Label(
            act_right,
            textvariable=self.reward_var,
            font=(FONT_MONO, 11, "bold"),
            fg=PALETTE["text_secondary"],
            bg=PALETTE["bg_surface"],
        )
        self.reward_lbl.pack(anchor="e", pady=(2, 0))

        # Decision Stream Log Card
        log_card = tk.Frame(
            sidebar,
            bg=PALETTE["bg_surface"],
            highlightbackground=PALETTE["border"],
            highlightthickness=1,
            padx=12,
            pady=10,
        )
        log_card.grid(row=3, column=0, sticky="nsew")
        log_card.grid_columnconfigure(0, weight=1)
        log_card.grid_rowconfigure(1, weight=1)

        log_hdr = tk.Frame(log_card, bg=PALETTE["bg_surface"])
        log_hdr.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        tk.Label(
            log_hdr,
            text="EXECUTION LOG",
            font=(FONT_SANS, 8, "bold"),
            fg=PALETTE["text_secondary"],
            bg=PALETTE["bg_surface"],
        ).pack(side=tk.LEFT)
        tk.Label(
            log_hdr,
            text="lookup_table.py",
            font=(FONT_MONO, 7),
            fg=PALETTE["text_muted"],
            bg=PALETTE["bg_surface"],
        ).pack(side=tk.RIGHT)

        self.log_text = tk.Text(
            log_card,
            height=7,
            bg=PALETTE["bg_inset"],
            fg=PALETTE["text_primary"],
            font=(FONT_MONO, 8),
            relief=tk.FLAT,
            padx=10,
            pady=8,
            state=tk.DISABLED,
            spacing1=2,
            spacing3=2,
        )
        self.log_text.grid(row=1, column=0, sticky="nsew")
        self.log_text.tag_configure("dim", foreground=PALETTE["text_muted"])
        self.log_text.tag_configure("suck", foreground=PALETTE["success"])
        self.log_text.tag_configure("move", foreground=PALETTE["accent"])
        self.log_text.tag_configure("noop", foreground=PALETTE["warning"])
        self.log_text.tag_configure("meta", foreground=PALETTE["text_secondary"])

        # ── 3. CONTROL DOCK ───────────────────────────────────────────────────
        tk.Frame(self.root, bg=PALETTE["border"], height=1).grid(row=2, column=0, sticky="new")
        dock = tk.Frame(self.root, bg=PALETTE["bg_surface"], padx=28, pady=14)
        dock.grid(row=2, column=0, sticky="ew")

        self.start_btn = SmoothButton(
            dock,
            text="▶  Start Agent",
            command=self.toggle_run,
            width=138,
            height=36,
            bg_color=PALETTE["accent_muted"],
            hover_color="#103E5A",
            border_color=PALETTE["accent"],
            fg_color=PALETTE["text_primary"],
        )
        self.start_btn.pack(side=tk.LEFT, padx=(0, 8))

        SmoothButton(dock, text="Step Once", command=self.step_once, width=108, height=36).pack(
            side=tk.LEFT, padx=(0, 8)
        )
        SmoothButton(dock, text="Reset", command=self.reset, width=88, height=36).pack(
            side=tk.LEFT, padx=(0, 8)
        )
        SmoothButton(
            dock,
            text="Randomize Dirt",
            command=self.randomize_dirt,
            width=126,
            height=36,
        ).pack(side=tk.LEFT)

        speed_wrap = tk.Frame(dock, bg=PALETTE["bg_surface"])
        speed_wrap.pack(side=tk.RIGHT)
        tk.Label(
            speed_wrap,
            text="SPEED",
            font=(FONT_SANS, 8, "bold"),
            fg=PALETTE["text_secondary"],
            bg=PALETTE["bg_surface"],
        ).pack(side=tk.LEFT, padx=(0, 8))

        self.speed_scale = tk.Scale(
            speed_wrap,
            from_=150,
            to=1200,
            orient=tk.HORIZONTAL,
            showvalue=False,
            length=110,
            sliderlength=14,
            bg=PALETTE["bg_surface"],
            fg=PALETTE["text_primary"],
            troughcolor=PALETTE["bg_inset"],
            highlightthickness=0,
            bd=0,
            activebackground=PALETTE["accent"],
        )
        self.speed_scale.set(700)
        self.speed_scale.pack(side=tk.LEFT)

    def _build_kpi(self, parent: tk.Widget, label: str, var: tk.StringVar, color: str) -> tk.Frame:
        card = tk.Frame(
            parent,
            bg=PALETTE["bg_surface"],
            highlightbackground=PALETTE["border"],
            highlightthickness=1,
            padx=12,
            pady=10,
        )
        tk.Label(
            card, text=label, font=(FONT_SANS, 7, "bold"), fg=PALETTE["text_secondary"], bg=PALETTE["bg_surface"]
        ).pack(anchor="w")
        tk.Label(
            card, textvariable=var, font=(FONT_SANS, 16, "bold"), fg=color, bg=PALETTE["bg_surface"]
        ).pack(anchor="w", pady=(2, 0))
        return card

    def _draw_status_pill(self) -> None:
        c = self.status_pill
        c.delete("all")
        c.create_polygon(
            rounded_rect_points(1, 1, 151, 27, 13),
            smooth=True,
            fill=PALETTE["bg_inset"],
            outline=PALETTE["border_strong"],
            width=1,
        )
        c.create_oval(14, 10, 22, 18, fill=self.state_color, outline="")
        c.create_text(82, 14, text=self.state_label, font=(FONT_SANS, 8, "bold"), fill=PALETTE["text_primary"])

    # --------------------------------------------------------------------------
    # INTERACTIONS
    # --------------------------------------------------------------------------
    def _cell_at(self, x: int, y: int) -> Optional[Tuple[int, int]]:
        for r in range(self.env.rows):
            for c in range(self.env.cols):
                x1, y1, x2, y2 = self._tile_bounds(r, c)
                if x1 <= x <= x2 and y1 <= y <= y2:
                    return (r, c)
        return None

    def _on_canvas_hover(self, event: tk.Event) -> None:
        self.hovered_cell = self._cell_at(event.x, event.y)

    def _on_canvas_leave(self, _event: tk.Event) -> None:
        self.hovered_cell = None

    def _on_canvas_click(self, event: tk.Event) -> None:
        cell = self._cell_at(event.x, event.y)
        if cell is not None:
            self.env.grid[cell] = not self.env.grid[cell]
            self.percept_var.set(str(self.env.get_percept()))
            self._update_clean_metrics()

    # --------------------------------------------------------------------------
    # SIMULATION LOGIC
    # --------------------------------------------------------------------------
    def _log(self, prefix: str, message: str, tag: str) -> None:
        self.log_text.configure(state=tk.NORMAL)
        self.log_text.insert(tk.END, prefix, "dim")
        self.log_text.insert(tk.END, message + "\n", tag)
        self.log_text.see(tk.END)
        self.log_text.configure(state=tk.DISABLED)

    def _update_clean_metrics(self) -> None:
        total = self.env.rows * self.env.cols
        clean = sum(1 for dirty in self.env.grid.values() if not dirty)
        self.prog_target = (clean / total) if total else 1.0
        self.clean_var.set(f"{int(round(self.prog_target * 100))}%")
        self.clean_count_var.set(f"{clean} / {total} clean")

    def _sync_telemetry(self, action_text: str, reward: int) -> None:
        self.step_var.set(f"{self.step_count:02d}")
        self.score_var.set(f"{self.env.score:+d}" if self.env.score != 0 else "0")
        self.percept_var.set(str(self.env.get_percept()))
        self.action_var.set(action_text)

        if reward > 0:
            self.reward_var.set(f"+{reward}")
            self.reward_lbl.configure(fg=PALETTE["success"])
        elif reward < 0:
            self.reward_var.set(f"{reward}")
            self.reward_lbl.configure(fg=PALETTE["danger"])
        else:
            self.reward_var.set("0")
            self.reward_lbl.configure(fg=PALETTE["text_secondary"])

        self._update_clean_metrics()

    def _cancel_loop(self) -> None:
        if self._loop_job is not None:
            self.root.after_cancel(self._loop_job)
            self._loop_job = None

    def step_once(self) -> bool:
        if self.step_count >= self.max_steps:
            self.running = False
            self._cancel_loop()
            self.state_label = "MAX STEPS"
            self.state_color = PALETTE["warning"]
            self._draw_status_pill()
            self.start_btn.set_text("▶  Start Agent")
            return False

        self.step_count += 1
        percept = self.env.get_percept()
        action = self.agent.act(percept)
        _, reward, done = self.env.step(action)

        # Smooth glide interpolation
        self.start_bx, self.start_by = self.anim_bx, self.anim_by
        self.target_bx, self.target_by = self._cell_center(self.env.agent_pos)
        self.move_progress = 0.0

        if not self.trail or self.trail[-1] != self.env.agent_pos:
            self.trail.append(self.env.agent_pos)

        # Subtle ripple & reward popup
        if action == "SUCK":
            self.suck_ripple = 0.01
            self.suck_origin = (self.target_bx, self.target_by)

        badge_color = PALETTE["success"] if reward > 0 else (PALETTE["danger"] if reward < 0 else PALETTE["text_muted"])
        badge_txt = f"+{reward}" if reward > 0 else str(reward)
        self.floating_badges.append(
            {"x": self.target_bx + 30, "y": self.target_by - 26, "text": badge_txt, "color": badge_color, "life": 1.0}
        )

        tag = "suck" if action == "SUCK" else ("noop" if action == "NOOP" else "move")
        self._log(f"{self.step_count:02d}  ", f"{percept[0]} {percept[1]:<5} → {action}", tag)
        self._sync_telemetry(action, reward)

        if done or action == "NOOP":
            self.running = False
            self._cancel_loop()
            self.start_btn.set_text("▶  Start Agent")
            if self.env.is_all_clean():
                self.state_label = "COMPLETE"
                self.state_color = PALETTE["success"]
                self._log("──  ", f"All tiles clean ({self.env.steps} steps)", "suck")
            else:
                self.state_label = "HALTED"
                self.state_color = PALETTE["warning"]
                self._log("──  ", "Halted on unmapped / NOOP state", "noop")
            self._draw_status_pill()
            return False

        return True

    def _loop(self) -> None:
        self._loop_job = None
        if self.running and self.step_once():
            delay = max(160, 1350 - self.speed_scale.get())
            self._loop_job = self.root.after(delay, self._loop)

    def toggle_run(self) -> None:
        if self.running:
            self.running = False
            self._cancel_loop()
            self.state_label = "PAUSED"
            self.state_color = PALETTE["warning"]
            self._draw_status_pill()
            self.start_btn.set_text("▶  Resume")
        else:
            self.running = True
            self.state_label = "RUNNING"
            self.state_color = PALETTE["accent"]
            self._draw_status_pill()
            self.start_btn.set_text("⏸  Pause")
            self._loop()

    def reset(self, custom_dirt: Optional[Dict[Tuple[int, int], bool]] = None) -> None:
        self.running = False
        self._cancel_loop()
        self.step_count = 0
        self.trail = [(0, 0)]
        self.floating_badges.clear()
        self.suck_ripple = 0.0

        dirt = custom_dirt if custom_dirt is not None else self.initial_dirt
        self.env = VacuumEnv(rows=2, cols=2, initial_dirt=dirt, start_pos=(0, 0))
        self.agent.reset()

        self.anim_bx, self.anim_by = self._cell_center((0, 0))
        self.start_bx, self.start_by = self.anim_bx, self.anim_by
        self.target_bx, self.target_by = self.anim_bx, self.anim_by
        self.move_progress = 1.0

        self.state_label = "STANDBY"
        self.state_color = PALETTE["accent"]
        self._draw_status_pill()
        self.start_btn.set_text("▶  Start Agent")

        self.log_text.configure(state=tk.NORMAL)
        self.log_text.delete("1.0", tk.END)
        self.log_text.configure(state=tk.DISABLED)

        self._sync_telemetry("IDLE", 0)

    def randomize_dirt(self) -> None:
        rand_dirt = {(r, c): random.choice([True, False]) for r in range(2) for c in range(2)}
        if not any(rand_dirt.values()):
            rand_dirt[(0, 0)] = True
        self.reset(custom_dirt=rand_dirt)
        self._log("··  ", "Randomized tile dirt layout", "meta")

    # --------------------------------------------------------------------------
    # 60 FPS RENDER LOOP
    # --------------------------------------------------------------------------
    def _animate_frame(self) -> None:
        self.pulse_phase = (self.pulse_phase + 0.065) % (2 * math.pi)

        if self.move_progress < 1.0:
            self.move_progress = min(1.0, self.move_progress + 0.12)
            eased = ease_out_quart(self.move_progress)
            self.anim_bx = lerp(self.start_bx, self.target_bx, eased)
            self.anim_by = lerp(self.start_by, self.target_by, eased)

        if 0.0 < self.suck_ripple < 1.0:
            self.suck_ripple = min(1.0, self.suck_ripple + 0.065)
        elif self.suck_ripple >= 1.0:
            self.suck_ripple = 0.0

        # Smooth coverage progress bar interpolation
        if abs(self.prog_target - self.prog_display) > 0.004:
            self.prog_display = lerp(self.prog_display, self.prog_target, 0.18)
        else:
            self.prog_display = self.prog_target

        for badge in self.floating_badges:
            badge["y"] -= 0.7
            badge["life"] -= 0.028
        self.floating_badges = [b for b in self.floating_badges if b["life"] > 0]

        self._render_progress()
        self._render_arena()
        self.root.after(16, self._animate_frame)

    def _render_progress(self) -> None:
        pc = self.prog_canvas
        w = pc.winfo_width()
        if w < 10:
            return
        pc.delete("all")
        pc.create_polygon(rounded_rect_points(0, 0, w, 6, 3), smooth=True, fill=PALETTE["bg_inset"], outline="")
        if self.prog_display > 0.01:
            fw = max(6.0, w * self.prog_display)
            color = PALETTE["success"] if self.prog_display >= 0.999 else PALETTE["accent"]
            pc.create_polygon(rounded_rect_points(0, 0, fw, 6, 3), smooth=True, fill=color, outline="")

    def _render_arena(self) -> None:
        c = self.canvas
        c.delete("all")

        # Draw grid tiles
        for r in range(self.env.rows):
            for col in range(self.env.cols):
                x1, y1, x2, y2 = self._tile_bounds(r, col)
                is_dirty = self.env.grid[(r, col)]
                is_hover = self.hovered_cell == (r, col)

                if is_dirty:
                    fill = PALETTE["tile_dirty_hover"] if is_hover else PALETTE["tile_dirty"]
                    edge = PALETTE["warning"] if is_hover else "#5C3A10"
                else:
                    fill = PALETTE["tile_clean_hover"] if is_hover else PALETTE["tile_clean"]
                    edge = PALETTE["accent"] if is_hover else PALETTE["border"]

                c.create_polygon(
                    rounded_rect_points(x1, y1, x2, y2, 16),
                    smooth=True,
                    fill=fill,
                    outline=edge,
                    width=1.5 if is_hover else 1.0,
                )

                # Coordinate label
                c.create_text(
                    x1 + 16,
                    y1 + 16,
                    anchor="nw",
                    text=f"({r}, {col})",
                    font=(FONT_MONO, 8, "bold"),
                    fill=PALETTE["text_muted"],
                )

                # Subtle status dot + text
                dot_color = PALETTE["warning"] if is_dirty else PALETTE["success"]
                status_txt = "DIRTY" if is_dirty else "CLEAN"
                c.create_oval(x2 - 58, y1 + 17, x2 - 52, y1 + 23, fill=dot_color, outline="")
                c.create_text(
                    x2 - 16,
                    y1 + 20,
                    anchor="e",
                    text=status_txt,
                    font=(FONT_SANS, 7, "bold"),
                    fill=dot_color,
                )

                # Minimalist dirt markers
                cx, cy = (x1 + x2) / 2.0, (y1 + y2) / 2.0 + 6.0
                if is_dirty:
                    specks = [(-28, 16, 4), (26, 20, 4.5), (-18, -16, 3), (30, -12, 3.5), (4, 30, 3.5)]
                    for idx, (dx, dy, rad) in enumerate(specks):
                        drift = math.sin(self.pulse_phase + idx * 1.1) * 1.4
                        c.create_oval(
                            cx + dx - rad,
                            cy + dy + drift - rad,
                            cx + dx + rad,
                            cy + dy + drift + rad,
                            fill=PALETTE["warning"],
                            outline="",
                        )

        # Subtle navigation path trail
        if len(self.trail) > 1:
            pts: List[float] = []
            for pos in self.trail:
                pts.extend(self._cell_center(pos))
            pts.extend([self.anim_bx, self.anim_by])
            c.create_line(*pts, fill="#1E4B63", width=2, dash=(4, 5), capstyle=tk.ROUND)

        # Clean ripple effect on SUCK
        if self.suck_ripple > 0.0 and self.suck_origin is not None:
            sx, sy = self.suck_origin
            rad = 26 + ease_out_quart(self.suck_ripple) * 48
            ring_color = blend_hex(PALETTE["success"], PALETTE["bg_inset"], self.suck_ripple)
            c.create_oval(sx - rad, sy - rad, sx + rad, sy + rad, outline=ring_color, width=2)

        # Minimalistic Bot Sprite (AURA-01)
        bx, by = self.anim_bx, self.anim_by
        halo_r = 36 + math.sin(self.pulse_phase) * 2.0
        halo_color = blend_hex("#153A52", "#20597A", (math.sin(self.pulse_phase) + 1) * 0.5)

        c.create_oval(bx - halo_r, by - halo_r, bx + halo_r, by + halo_r, outline=halo_color, width=1.2)
        c.create_oval(bx - 28, by - 25, bx + 28, by + 31, fill="#06090F", outline="")  # Soft shadow
        c.create_oval(bx - 28, by - 28, bx + 28, by + 28, fill="#182234", outline=PALETTE["accent"], width=1.8)
        c.create_oval(bx - 21, by - 21, bx + 21, by + 21, fill="#0D1422", outline=PALETTE["border_strong"], width=1)

        # Minimal optical visor bar
        c.create_polygon(
            rounded_rect_points(bx - 12, by - 6, bx + 12, by + 1, 3.5),
            smooth=True,
            fill=PALETTE["accent"],
            outline="",
        )
        c.create_text(bx, by + 12, text="01", font=(FONT_MONO, 7, "bold"), fill=PALETTE["text_secondary"])

        # Floating reward popups
        for b in self.floating_badges:
            c.create_text(b["x"], b["y"], text=b["text"], font=(FONT_MONO, 10, "bold"), fill=b["color"])


if __name__ == "__main__":
    root = tk.Tk()
    app = VacuumStudioApp(root)
    root.mainloop()
