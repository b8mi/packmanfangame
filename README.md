# Maze Rush

Maze Rush is a neon-styled arcade maze game built with Python and Pygame. Collect every dot, dodge four hunters, and grab power orbs to turn the chase around.

## Features

- Smooth grid-based movement with keyboard controls
- Four enemies with different chase behaviors
- Power orbs that make enemies vulnerable
- Bonus fruit, score combos, and extra points
- Multiple levels with increasing difficulty
- Three lives per run
- Locally saved personal best
- Neon arcade visuals drawn with Pygame
- No external image or audio assets required

## Requirements

- Python 3.9 or newer
- Pygame

## Installation

```bash
python -m pip install -r requirements.txt
```

## Run

```bash
python main.py
```

## Controls

| Key | Action |
|---|---|
| Arrow keys / WASD | Move |
| Enter / Space | Start or resume |
| Esc | Pause |
| Q | Return to the main menu while paused |
| R | Restart after game over |

## Project structure

```text
MazeRush/
├── main.py
├── README.md
├── requirements.txt
└── .gitignore
```

Your personal best is saved locally in `highscore.json` when you play. That file is created automatically and is excluded from Git.
