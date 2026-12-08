"""Entry point for running the Grid-Based Vacuum Cleaner Simulation (John + Bernard)."""

from src.vacuum_env import VacuumEnv
from src.agent import TableDrivenAgent


def run_simulation(max_steps: int = 20) -> None:
    initial_dirt = {
        (0, 0): True,
        (0, 1): True,
        (1, 0): True,
        (1, 1): True,
    }
    env = VacuumEnv(rows=2, cols=2, initial_dirt=initial_dirt, start_pos=(0, 0))
    agent = TableDrivenAgent()

    print("=== Initial Environment ===")
    print(env.render())
    print()

    for step_num in range(1, max_steps + 1):
        percept = env.get_percept()
        action = agent.act(percept)
        next_percept, reward, done = env.step(action)

        print(f"Step {step_num:02d} | Percept: {percept} -> Action: {action} | Reward: {reward:+d} | Score: {env.score}")
        print(env.render())
        print()

        if done or action == "NOOP":
            break

    print(f"Simulation finished in {env.steps} steps. Final Score: {env.score} | All Clean: {env.is_all_clean()}")


if __name__ == "__main__":
    run_simulation()
