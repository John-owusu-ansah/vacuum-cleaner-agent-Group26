"""Real-Time Visual GUI for the Vacuum Cleaner Simulation using built-in tkinter."""

import tkinter as tk
from src.vacuum_env import VacuumEnv
from src.agent import TableDrivenAgent

CELL_SIZE = 130
PADDING = 20


class VacuumGUI:
    def __init__(self, root: tk.Tk, delay_ms: int = 800) -> None:
        self.root = root
        self.root.title("Vacuum Cleaner Agent — Live Simulation")
        self.delay_ms = delay_ms
        self.running = False
        self.step_count = 0
        self.max_steps = 25

        self.initial_dirt = {
            (0, 0): True,
            (0, 1): True,
            (1, 0): True,
            (1, 1): True,
        }
        self.env = VacuumEnv(rows=2, cols=2, initial_dirt=self.initial_dirt, start_pos=(0, 0))
        self.agent = TableDrivenAgent()

        canvas_w = self.env.cols * CELL_SIZE + PADDING * 2
        canvas_h = self.env.rows * CELL_SIZE + PADDING * 2

        self.status_var = tk.StringVar(value="Ready — Click Start or click any tile to toggle dirt")
        tk.Label(root, textvariable=self.status_var, font=("Segoe UI", 11, "bold"), pady=8).pack()

        self.canvas = tk.Canvas(root, width=canvas_w, height=canvas_h, bg="#f4f4f4", highlightthickness=0)
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self.on_canvas_click)

        btn_frame = tk.Frame(root, pady=10)
        btn_frame.pack()
        tk.Button(btn_frame, text="Start / Resume", width=14, command=self.start).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Step Once", width=12, command=self.step_once).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Reset", width=10, command=self.reset).pack(side=tk.LEFT, padx=5)

        self.draw_grid()

    def draw_grid(self) -> None:
        self.canvas.delete("all")
        for r in range(self.env.rows):
            for c in range(self.env.cols):
                x1 = PADDING + c * CELL_SIZE
                y1 = PADDING + r * CELL_SIZE
                x2 = x1 + CELL_SIZE
                y2 = y1 + CELL_SIZE

                is_dirty = self.env.grid[(r, c)]
                fill_color = "#d2b48c" if is_dirty else "#ffffff"
                self.canvas.create_rectangle(x1, y1, x2, y2, fill=fill_color, outline="#333333", width=2)

                label = f"({r},{c}) {'DIRTY' if is_dirty else 'CLEAN'}"
                self.canvas.create_text(x1 + 10, y1 + 14, anchor="nw", text=label, font=("Segoe UI", 9))

                if (r, c) == self.env.agent_pos:
                    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2 + 8
                    radius = 32
                    self.canvas.create_oval(
                        cx - radius, cy - radius, cx + radius, cy + radius,
                        fill="#2563eb", outline="#1e3a8a", width=3
                    )
                    self.canvas.create_text(cx, cy, text="BOT", fill="white", font=("Segoe UI", 11, "bold"))

    def on_canvas_click(self, event: tk.Event) -> None:
        c = (event.x - PADDING) // CELL_SIZE
        r = (event.y - PADDING) // CELL_SIZE
        if (r, c) in self.env.grid:
            self.env.grid[(r, c)] = not self.env.grid[(r, c)]
            self.draw_grid()

    def step_once(self) -> bool:
        if self.step_count >= self.max_steps:
            self.status_var.set(f"Max steps reached | Score: {self.env.score}")
            self.running = False
            return False

        self.step_count += 1
        percept = self.env.get_percept()
        action = self.agent.act(percept)
        _, reward, done = self.env.step(action)
        self.draw_grid()

        self.status_var.set(
            f"Step {self.step_count:02d} | Percept: {percept} -> {action} | Score: {self.env.score}"
        )

        if done or action == "NOOP":
            self.running = False
            self.status_var.set(
                f"Done in {self.env.steps} steps | Score: {self.env.score} | All Clean: {self.env.is_all_clean()}"
            )
            return False
        return True

    def _loop(self) -> None:
        if self.running and self.step_once():
            self.root.after(self.delay_ms, self._loop)

    def start(self) -> None:
        if not self.running:
            self.running = True
            self._loop()

    def reset(self) -> None:
        self.running = False
        self.step_count = 0
        self.env = VacuumEnv(rows=2, cols=2, initial_dirt=self.initial_dirt, start_pos=(0, 0))
        self.agent.reset()
        self.status_var.set("Reset — Click Start or click any tile to toggle dirt")
        self.draw_grid()


if __name__ == "__main__":
    root = tk.Tk()
    app = VacuumGUI(root)
    root.mainloop()
