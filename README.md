# Grid-Based Vacuum Cleaner Agent Simulation

A Python implementation of a table-driven rational agent operating inside a 2D grid vacuum environment.

## Team Members & Responsibilities
- **John (Owusu-Ansah John Nana Kwaku Bonsu)** — Team Lead, Integration & Testing
- **Elnathan** — Environment Design & Boundary Testing (`src/vacuum_env.py`, `tests/test_env.py`)
- **Bella** — Percept-Sequence Lookup Table (`src/lookup_table.py`)
- **Nathan** — Table-Driven Agent Logic (`src/agent.py`)
- **Ebenezer** — Simulation Runner & Documentation (`main.py`, `docs/`, `README.md`)

## Project Structure
```text
vacuum-cleaner-agent/
├── src/
│   ├── __init__.py
│   ├── vacuum_env.py
│   ├── lookup_table.py
│   └── agent.py
├── tests/
│   ├── __init__.py
│   ├── test_env.py
│   └── test_agent.py
├── docs/
│   └── architecture.md
├── main.py
├── README.md
└── .gitignore
```

## How to Run
Run the simulation:
```bash
python main.py
```

Run the unit test suite:
```bash
python -m unittest discover -s tests
```
