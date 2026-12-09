# Maze Rush

A neon arcade maze game developed using Python and Pygame. Navigate through the maze, collect all dots, escape four hunters, and use power orbs to fight back.

## Features

- Keyboard-controlled, smooth grid-based movement
- Four hunters with unique chasing behaviors
- Power orbs that temporarily make enemies vulnerable
- Bonus fruit and score combos for additional points
- Progressive levels with increasing difficulty
- Three lives per game
- Automatic local high-score storage
- Neon-style graphics rendered directly with Pygame
- No external image or sound assets needed

## Requirements

- Python 3.9+
- Pygame

## Getting Started

Install the required dependencies:

```bash
python -m pip install -r requirements.txt
```

Launch the game:

```bash
python main.py
```

## Keyboard Controls

| Action | Key |
|---|---|
| Movement | Arrow keys or WASD |
| Start / Resume | Enter or Space |
| Pause game | Esc |
| Return to menu while paused | Q |
| Restart after game over | R |

## High Score

Your personal best is stored locally in `highscore.json`. The game automatically creates this file, and it is excluded from Git.

## Project Structure

```text
MazeRush/
├── main.py
├── README.md
├── requirements.txt
└── .gitignore
```
