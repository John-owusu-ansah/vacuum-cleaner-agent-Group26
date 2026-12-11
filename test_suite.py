"""
test_suite.py  --  Phase 4: Testing, Evaluation & Limitations (Elnathan)

Runs the table-driven vacuum agent through normal scenarios and through
deliberate failure experiments, then saves CSV tables and charts to results/.

Interface assumed (locked with John):
  VacuumEnvironment(rows, cols, start_pos, dirt_grid, partial)
  env.reset(start_pos=..., dirt_grid=...)
  env.get_percept() -> ((row, col), dirt_tuple)           # partial=False
                    -> ((row, col), "Clean"/"Dirty")      # partial=True
  env.step(action)  -> (percept, reward, done) OR (percept, reward, done, info)
  env.get_metrics() -> {"clean_percentage", "steps", "score", "is_all_clean"}
  Actions: "UP", "DOWN", "LEFT", "RIGHT", "SUCK", "NOOP"
  dirt_grid: flat tuple of "Clean"/"Dirty", row-major.

SWAP-IN POINTS (search for "SWAP"):
  1. Real environment  -> drop vacuum_env.py next to this file (auto-detected).
  2. Real table        -> set build_table to Bella's generator.
  3. Real agent        -> set AgentClass to Nathan's TableDrivenVacuumAgent.
Until then, built-in stand-ins are used so everything runs today.

Run:  python test_suite.py
"""

import csv
import os
import random
import time
import tracemalloc
from itertools import product

MOVES = ("UP", "DOWN", "LEFT", "RIGHT")
ALL_ACTIONS = MOVES + ("SUCK", "NOOP")
# Nathan's agent says "NO_OP"; John's environment only accepts "NOOP".
ACTION_ALIASES = {"NO_OP": "NOOP"}
BUILD_4X4 = True      # 4x4 table = 1,048,576 entries: ~15-60 s and ~1 GB RAM
RESULTS_DIR = "results"
DEFAULT_MAX_STEPS = 50


# ---------------------------------------------------------------------------
# 1. ENVIRONMENT  (SWAP: real one is used automatically if vacuum_env.py exists)
# ---------------------------------------------------------------------------
try:
    from vacuum_env import VacuumEnvironment
    USING_REAL_ENV = True
except ImportError:
    USING_REAL_ENV = False

    class VacuumEnvironment:
        """Stand-in that mimics John's interface. Deterministic."""

        def __init__(self, rows=2, cols=2, start_pos=(0, 0), dirt_grid=None,
                     partial=False, max_steps=DEFAULT_MAX_STEPS):
            self.rows, self.cols = rows, cols
            self.partial = partial
            self.max_steps = max_steps
            self.reset(start_pos, dirt_grid)

        def reset(self, start_pos=(0, 0), dirt_grid=None):
            self.pos = tuple(start_pos)
            n = self.rows * self.cols
            self.dirt = list(dirt_grid) if dirt_grid is not None else ["Dirty"] * n
            self.steps = 0
            self.score = 0.0
            return self.get_percept()

        def get_percept(self):
            r, c = self.pos
            if self.partial:
                return (self.pos, self.dirt[r * self.cols + c])
            return (self.pos, tuple(self.dirt))

        def get_metrics(self):
            n = len(self.dirt)
            clean = sum(1 for d in self.dirt if d == "Clean")
            return {"clean_percentage": 100.0 * clean / n, "steps": self.steps,
                    "score": self.score, "is_all_clean": clean == n}

        def step(self, action):
            r, c = self.pos
            reward = -1.0                                  # step penalty
            if action == "UP":
                r = max(0, r - 1)
            elif action == "DOWN":
                r = min(self.rows - 1, r + 1)
            elif action == "LEFT":
                c = max(0, c - 1)
            elif action == "RIGHT":
                c = min(self.cols - 1, c + 1)
            elif action == "SUCK":
                i = r * self.cols + c
                if self.dirt[i] == "Dirty":
                    self.dirt[i] = "Clean"
                    reward += 10.0
            self.pos = (r, c)
            self.steps += 1
            self.score += reward
            metrics = self.get_metrics()
            done = metrics["is_all_clean"] or self.steps >= self.max_steps
            return self.get_percept(), reward, done, metrics


def make_env(rows=2, cols=2, partial=False, max_steps=DEFAULT_MAX_STEPS):
    """Build an environment; tolerate a constructor without max_steps."""
    try:
        return VacuumEnvironment(rows=rows, cols=cols, partial=partial,
                                 max_steps=max_steps)
    except TypeError:
        return VacuumEnvironment(rows=rows, cols=cols, partial=partial)


def unpack_step(out):
    """step() may return 3 or 4 values (John's message was ambiguous)."""
    if len(out) == 4:
        return out
    if len(out) == 3:
        percept, reward, done = out
        return percept, reward, done, {}
    raise ValueError(f"step() returned {len(out)} values; expected 3 or 4")


# ---------------------------------------------------------------------------
# 2. TABLE + AGENT  (SWAP: replace with Bella's generator / Nathan's agent)
# ---------------------------------------------------------------------------
def _choose_action(rows, cols, pos, dirt):
    """Rule: clean here if dirty, else head for the nearest dirty tile."""
    r, c = pos
    if dirt[r * cols + c] == "Dirty":
        return "SUCK"
    dirty = [(i // cols, i % cols) for i, s in enumerate(dirt) if s == "Dirty"]
    if not dirty:
        return "NOOP"
    tr, tc = min(dirty, key=lambda t: abs(t[0] - r) + abs(t[1] - c))
    if tr < r:
        return "UP"
    if tr > r:
        return "DOWN"
    if tc < c:
        return "LEFT"
    return "RIGHT"


def build_reference_table(rows, cols):
    """Full state table: every (position, dirt pattern) -> action."""
    n = rows * cols
    table = {}
    for pos in product(range(rows), range(cols)):
        for dirt in product(("Clean", "Dirty"), repeat=n):
            table[(pos, dirt)] = _choose_action(rows, cols, pos, dirt)
    return table


class ReferenceTableAgent:
    """Stand-in with the required methods. Counts table misses."""

    def __init__(self, lookup_table, default_action="NOOP", strict=False):
        self.table = lookup_table
        self.default_action = default_action
        self.strict = strict
        self.percept = None
        self.misses = 0

    def reset(self):
        self.percept = None
        self.misses = 0

    def perceive(self, percept):
        self.percept = percept

    def decide_action(self):
        if self.percept in self.table:
            return self.table[self.percept]
        self.misses += 1
        if self.strict:
            raise KeyError(f"No table entry for percept {self.percept}")
        return self.default_action


class RandomAgent:
    """Baseline: picks any action uniformly."""

    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.misses = 0

    def reset(self):
        pass

    def perceive(self, percept):
        pass

    def decide_action(self):
        return self.rng.choice(ALL_ACTIONS)


# SWAP: point these at the real code when it exists, e.g.
#   from table_generator import <Bella's function> as build_table
#   from agent import TableDrivenVacuumAgent as AgentClass
try:
    from table_generator import generate_lookup_table as build_table   # Bella
    USING_REAL_TABLE = True
except ImportError:
    build_table = build_reference_table
    USING_REAL_TABLE = False
try:
    from agent import TableDrivenVacuumAgent as AgentClass
    USING_REAL_AGENT = True
except ImportError:
    AgentClass = ReferenceTableAgent
    USING_REAL_AGENT = False


# ---------------------------------------------------------------------------
# 3. FAILURE WRAPPER (non-determinism lives here; base env stays deterministic)
# ---------------------------------------------------------------------------
class UnreliableEnv:
    """Wraps an env: SUCK can fail, moves can slip into a random direction.

    A failed SUCK is replaced with "NOOP" (the robot does nothing that step).
    """

    def __init__(self, env, suck_fail_prob=0.0, slip_prob=0.0, seed=None):
        self._env = env
        self.suck_fail_prob = suck_fail_prob
        self.slip_prob = slip_prob
        self.rng = random.Random(seed)

    def step(self, action):
        if action == "SUCK" and self.rng.random() < self.suck_fail_prob:
            action = "NOOP"
        elif action in MOVES and self.rng.random() < self.slip_prob:
            action = self.rng.choice([m for m in MOVES if m != action])
        return self._env.step(action)

    def __getattr__(self, name):          # reset, get_percept, get_metrics...
        return getattr(self._env, name)


# ---------------------------------------------------------------------------
# 4. HARNESS
# ---------------------------------------------------------------------------
def all_states(rows, cols):
    """Every (start_pos, dirt_grid) pair: n * 2^n of them."""
    n = rows * cols
    for pos in product(range(rows), range(cols)):
        for dirt in product(("Clean", "Dirty"), repeat=n):
            yield pos, dirt


def run_episode(agent, env, start_pos, dirt, max_steps=DEFAULT_MAX_STEPS):
    if hasattr(agent, "reset"):
        agent.reset()                 # clear percept history + miss counter
    env.reset(start_pos=start_pos, dirt_grid=dirt)
    percept = env.get_percept()
    if not env.get_metrics()["is_all_clean"]:
        for _ in range(max_steps):
            agent.perceive(percept)
            action = ACTION_ALIASES.get(agent.decide_action(), agent.decide_action())
            percept, _, done, _ = unpack_step(env.step(action))
            if done:
                break
    m = env.get_metrics()
    misses = getattr(agent, "table_misses", getattr(agent, "misses", 0))
    return {"success": bool(m["is_all_clean"]), "steps": m["steps"],
            "score": m["score"], "clean_percentage": m["clean_percentage"],
            "misses": misses}


def aggregate(results):
    n = len(results)
    return {
        "episodes": n,
        "success_rate_%": round(100.0 * sum(r["success"] for r in results) / n, 1),
        "avg_steps": round(sum(r["steps"] for r in results) / n, 2),
        "avg_score": round(sum(r["score"] for r in results) / n, 2),
        "avg_clean_%": round(sum(r["clean_percentage"] for r in results) / n, 1),
        "total_misses": sum(r["misses"] for r in results),
    }


def run_batch(agent, env, states, max_steps=DEFAULT_MAX_STEPS):
    return aggregate([run_episode(agent, env, p, d, max_steps) for p, d in states])


# ---------------------------------------------------------------------------
# 5. EXPERIMENTS  (each returns a list of dict rows)
# ---------------------------------------------------------------------------
def exp_baseline(rows, cols, max_steps, random_trials=5):
    table = build_table(rows, cols)
    states = list(all_states(rows, cols))
    env = make_env(rows, cols, max_steps=max_steps)
    out = []

    agent = AgentClass(table)
    out.append({"agent": "table-driven", **run_batch(agent, env, states, max_steps)})

    rand_results = []
    for t in range(random_trials):
        rnd = RandomAgent(seed=t)
        rand_results += [run_episode(rnd, env, p, d, max_steps) for p, d in states]
    out.append({"agent": "random", **aggregate(rand_results)})
    return out


def exp_scenarios(rows, cols, max_steps):
    n = rows * cols
    table = build_table(rows, cols)
    env = make_env(rows, cols, max_steps=max_steps)
    all_dirty = ("Dirty",) * n
    all_clean = ("Clean",) * n
    far = [("Clean",) * (n - 1) + ("Dirty",)][0]
    two = ("Dirty",) + ("Clean",) * (n - 2) + ("Dirty",)
    corners = sorted({(0, 0), (0, cols - 1), (rows - 1, 0), (rows - 1, cols - 1)})

    scenarios = [("all dirty, start (0,0)", (0, 0), all_dirty),
                 ("already clean", (0, 0), all_clean),
                 ("one dirty tile (far corner)", (0, 0), far),
                 ("two dirty tiles (opposite corners)", (0, 0), two)]
    scenarios += [(f"all dirty, corner start {c}", c, all_dirty) for c in corners]

    out = []
    for name, pos, dirt in scenarios:
        r = run_episode(AgentClass(table), env, pos, dirt, max_steps)
        out.append({"scenario": name, "success": r["success"], "steps": r["steps"],
                    "score": r["score"], "clean_%": r["clean_percentage"]})
    return out


def exp_unmapped(rows, cols, max_steps, fractions=(0, 0.1, 0.25, 0.5, 0.75, 0.9)):
    full = build_table(rows, cols)
    states = list(all_states(rows, cols))
    env = make_env(rows, cols, max_steps=max_steps)
    out = []
    for frac in fractions:
        rng = random.Random(42)
        keys = list(full)
        removed = set(rng.sample(keys, int(frac * len(keys))))
        table = {k: v for k, v in full.items() if k not in removed}
        agent = AgentClass(table)
        res = run_batch(agent, env, states, max_steps)
        out.append({"entries_removed_%": int(frac * 100), "table_size": len(table),
                    **res})
    return out


def exp_partial(rows, cols, max_steps):
    """Agent keeps its full-state table but only receives the local percept."""
    table = build_table(rows, cols)
    states = list(all_states(rows, cols))
    out = []
    for partial in (False, True):
        env = make_env(rows, cols, partial=partial, max_steps=max_steps)
        agent = AgentClass(table)
        res = run_batch(agent, env, states, max_steps)
        out.append({"percept_mode": "local-only" if partial else "full grid", **res})
    return out


def exp_nondeterminism(rows, cols, max_steps, trials=5,
                       suck_fails=(0.0, 0.1, 0.3, 0.5), slips=(0.0, 0.1, 0.3)):
    table = build_table(rows, cols)
    states = list(all_states(rows, cols))
    out = []
    for sf in suck_fails:
        for sl in slips:
            results = []
            for t in range(trials):
                env = UnreliableEnv(make_env(rows, cols, max_steps=max_steps),
                                    suck_fail_prob=sf, slip_prob=sl, seed=t)
                agent = AgentClass(table)
                results += [run_episode(agent, env, p, d, max_steps) for p, d in states]
            out.append({"suck_fail_prob": sf, "slip_prob": sl, **aggregate(results)})
    return out


def exp_state_explosion(sizes=((2, 2), (3, 3), (4, 4)), formula_only=((5, 5), (6, 6))):
    """Build tables of growing size and time them.

    Memory is traced only for the small tables: tracing the 4x4 build (over a
    million entries) is very slow and needs several GB of RAM.
    Set BUILD_4X4 = False at the top of the file to skip the 4x4 build.
    """
    out = []
    for r, c in sizes:
        if (r, c) == (4, 4) and not BUILD_4X4:
            formula_only = ((4, 4),) + tuple(formula_only)
            continue
        trace = r * c <= 9
        if trace:
            tracemalloc.start()
        t0 = time.perf_counter()
        table = build_table(r, c)
        elapsed = time.perf_counter() - t0
        mem = "n/a"
        if trace:
            mem = round(tracemalloc.get_traced_memory()[1] / 1e6, 2)
            tracemalloc.stop()
        out.append({"grid": f"{r}x{c}", "states": len(table),
                    "formula": f"{r*c} x 2^{r*c}", "build_time_s": round(elapsed, 3),
                    "peak_memory_MB": mem, "built": True})
        del table
    for r, c in formula_only:
        n = r * c
        out.append({"grid": f"{r}x{c}", "states": n * 2 ** n,
                    "formula": f"{n} x 2^{n}", "build_time_s": "n/a",
                    "peak_memory_MB": "n/a", "built": False})
    return out


def exp_sequence_table(rows, cols, max_horizon=8):
    """Size of a percept-SEQUENCE table: sum of P^t for t=1..h."""
    p = rows * cols * 2 ** (rows * cols)       # distinct full-grid percepts
    return [{"horizon": h, "entries": sum(p ** t for t in range(1, h + 1))}
            for h in range(1, max_horizon + 1)]


# ---------------------------------------------------------------------------
# 6. OUTPUT: print, CSV, charts
# ---------------------------------------------------------------------------
def show(title, rows_):
    print(f"\n=== {title} ===")
    if not rows_:
        return
    keys = list(rows_[0])
    widths = [max(len(str(k)), *(len(str(r[k])) for r in rows_)) for k in keys]
    print("  ".join(str(k).ljust(w) for k, w in zip(keys, widths)))
    for r in rows_:
        print("  ".join(str(r[k]).ljust(w) for k, w in zip(keys, widths)))


def save_csv(name, rows_):
    os.makedirs(RESULTS_DIR, exist_ok=True)
    with open(os.path.join(RESULTS_DIR, name), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows_[0]))
        w.writeheader()
        w.writerows(rows_)


def make_charts(data):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("\n(matplotlib not installed: skipping charts. pip install matplotlib)")
        return
    os.makedirs(RESULTS_DIR, exist_ok=True)

    def save(fig, name):
        fig.tight_layout()
        fig.savefig(os.path.join(RESULTS_DIR, name), dpi=150)
        plt.close(fig)

    b = data["baseline_2x2"]
    fig, ax = plt.subplots(figsize=(5, 4))
    ax.bar([r["agent"] for r in b], [r["avg_steps"] for r in b], color=["#2a7", "#c55"])
    ax.set_ylabel("Average steps per episode")
    ax.set_title("Steps to finish: table-driven vs random (2x2)")
    save(fig, "chart_baseline_steps.png")

    u = data["unmapped_2x2"]
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot([r["entries_removed_%"] for r in u], [r["success_rate_%"] for r in u], marker="o")
    ax.set_xlabel("Table entries removed (%)")
    ax.set_ylabel("Success rate (%)")
    ax.set_title("Effect of missing table entries (2x2)")
    save(fig, "chart_unmapped.png")

    nd = [r for r in data["nondeterminism_2x2"] if r["slip_prob"] == 0.0]
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot([r["suck_fail_prob"] for r in nd], [r["avg_steps"] for r in nd], marker="o")
    ax.set_xlabel("Probability SUCK fails")
    ax.set_ylabel("Average steps per episode")
    ax.set_title("Cost of a failing SUCK action (2x2)")
    save(fig, "chart_nondeterminism.png")

    s = data["state_explosion"]
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar([r["grid"] for r in s], [r["states"] for r in s], color="#47a")
    ax.set_yscale("log")
    ax.set_ylabel("Table entries (log scale)")
    ax.set_title("State-space explosion with grid size")
    save(fig, "chart_state_explosion.png")
    print(f"\nCharts saved in {RESULTS_DIR}/")


# ---------------------------------------------------------------------------
# 7. MAIN
# ---------------------------------------------------------------------------
def main():
    print(f"Environment: {'REAL vacuum_env.py' if USING_REAL_ENV else 'built-in stand-in'}")
    print(f"Table: {'REAL table_generator.py' if USING_REAL_TABLE else 'stand-in reference table'}")
    print(f"Agent class: {AgentClass.__name__} ({'REAL agent.py' if USING_REAL_AGENT else 'stand-in'})")

    data = {}
    for rows, cols, steps in ((2, 2, 50), (3, 3, 100)):
        tag = f"{rows}x{cols}"
        data[f"baseline_{tag}"] = exp_baseline(rows, cols, steps)
        data[f"scenarios_{tag}"] = exp_scenarios(rows, cols, steps)
        if (rows, cols) == (2, 2):
            data["unmapped_2x2"] = exp_unmapped(rows, cols, steps)
            data["partial_2x2"] = exp_partial(rows, cols, steps)
            data["nondeterminism_2x2"] = exp_nondeterminism(rows, cols, steps)
        else:
            data["partial_3x3"] = exp_partial(rows, cols, steps)

    data["state_explosion"] = exp_state_explosion()
    data["sequence_table_2x2"] = exp_sequence_table(2, 2)

    for name, rows_ in data.items():
        show(name, rows_)
        save_csv(f"{name}.csv", rows_)
    make_charts(data)
    print(f"\nCSV tables saved in {RESULTS_DIR}/")


if __name__ == "__main__":
    main()
