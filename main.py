"""Entry point for running the Grid-Based Vacuum Cleaner Simulation (John + Bernard).

Usage:
    python main.py                  # Standard fast run
    python main.py --live           # Real-time terminal animation (0.8s per step)
    python main.py --interactive    # Step-by-step sandbox (press Enter or drop dirt mid-run)
"""

import argparse
import os
import time
from src.vacuum_env import VacuumEnv
from src.agent import TableDrivenAgent


def clear_screen() -> None:
    os.system("cls" if os.name == "nt" else "clear")


def run_simulation(mode: str = "fast", delay: float = 0.8, max_steps: int = 20) -> None:
    initial_dirt = {
        (0, 0): True,
        (0, 1): True,
        (1, 0): True,
        (1, 1): True,
    }
    env = VacuumEnv(rows=2, cols=2, initial_dirt=initial_dirt, start_pos=(0, 0))
    agent = TableDrivenAgent()

    if mode in ("live", "interactive"):
        clear_screen()

    print("=== Initial Environment ===")
    print(env.render())
    print()

    if mode == "live":
        time.sleep(delay)
    elif mode == "interactive":
        input("Press [Enter] to start...")

    for step_num in range(1, max_steps + 1):
        percept = env.get_percept()
        action = agent.act(percept)
        _, reward, done = env.step(action)

        if mode in ("live", "interactive"):
            clear_screen()

        print(f"Step {step_num:02d} | Percept: {percept} -> Action: {action} | Reward: {reward:+d} | Score: {env.score}")
        print("-" * 55)
        print(env.render())
        print("-" * 55)

        if done or action == "NOOP":
            break

        if mode == "live":
            time.sleep(delay)
        elif mode == "interactive":
            cmd = input("Press [Enter] for next step, or type 'r c' (e.g. '0 1') to drop dirt: ").strip()
            if cmd:
                try:
                    r, c = map(int, cmd.split())
                    if (r, c) in env.grid:
                        env.grid[(r, c)] = True
                        print(f"Dropped dirt at ({r}, {c})!")
                    else:
                        print(f"Coordinates ({r}, {c}) out of bounds.")
                except ValueError:
                    print("Invalid input. Expected two integers like '0 1'.")

    print(f"Simulation finished in {env.steps} steps. Final Score: {env.score} | All Clean: {env.is_all_clean()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Grid-Based Vacuum Cleaner Simulation")
    parser.add_argument("--live", action="store_true", help="Animate steps in real time")
    parser.add_argument("--interactive", action="store_true", help="Step manually and drop dirt on the fly")
    parser.add_argument("--delay", type=float, default=0.8, help="Seconds between steps in --live mode")
    args = parser.parse_args()

    selected_mode = "interactive" if args.interactive else ("live" if args.live else "fast")
    run_simulation(mode=selected_mode, delay=args.delay)
