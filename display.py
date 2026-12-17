#!/usr/bin/env python3
"""Terminal rendering of the maze with ANSI colours."""

from maze_generator import DIRECTIONS, LETTERS, MazeGenerator

RESET = "\033[0m"
WALL_COLOURS = [37, 33, 32, 36, 35, 34]
PATTERN_COLOURS = [93, 91, 92, 94, 95, 97]
KIND_COLOURS: dict[str, int] = {
    "42": 93,
    "path": 96,
    "entry": 95,
    "exit": 91,
}
STEPS: dict[str, int] = {
    letter: direction for direction, letter in LETTERS.items()
}


def build_canvas(
    maze: MazeGenerator,
    entry: tuple[int, int],
    exit_cell: tuple[int, int],
    path: str | None,
) -> list[list[str]]:
    """Draw the maze on a grid of (2*height+1) x (2*width+1) squares.
    Each cell is at (2*x+1, 2*y+1); the squares between two cells are the
    wall (or the opening) that separates them.
    Args:
        maze: The generated maze.
        entry: Entry cell (x, y).
        exit_cell: Exit cell (x, y).
        path: Shortest path as N, E, S, W letters, or None to hide it.
    Returns:
        A grid of labels: wall, open, 42, path, entry or exit.
    """
    canvas = [
        ["wall"] * (2 * maze.width + 1) for _ in range(2 * maze.height + 1)
    ]
    for y in range(maze.height):
        for x in range(maze.width):
            canvas[2 * y + 1][2 * x + 1] = "open"
            if not maze.grid[y][x] & 2 and x + 1 < maze.width:
                canvas[2 * y + 1][2 * x + 2] = "open"
            if not maze.grid[y][x] & 4 and y + 1 < maze.height:
                canvas[2 * y + 2][2 * x + 1] = "open"
    for x, y in maze.blocked:
        for cy in range(2 * y, 2 * y + 3):
            for cx in range(2 * x, 2 * x + 3):
                canvas[cy][cx] = "42"
    if path:
        x, y = entry
        for letter in path:
            dx, dy, _ = DIRECTIONS[STEPS[letter]]
            canvas[2 * y + 1][2 * x + 1] = "path"
            canvas[2 * y + 1 + dy][2 * x + 1 + dx] = "path"
            x += dx
            y += dy
        canvas[2 * y + 1][2 * x + 1] = "path"
    canvas[2 * entry[1] + 1][2 * entry[0] + 1] = "entry"
    canvas[2 * exit_cell[1] + 1][2 * exit_cell[0] + 1] = "exit"
    return canvas


def draw(
    canvas: list[list[str]], wall_colour: int, pattern_colour: int
) -> None:
    """Print the canvas in the terminal.
    Args:
        canvas: Grid returned by build_canvas.
        wall_colour: ANSI colour code used for the walls.
        pattern_colour: ANSI colour code used for the "42" pattern.
    """
    for row in canvas:
        line = ""
        for kind in row:
            if kind == "open":
                line += "  "
                continue
            if kind == "wall":
                code = wall_colour
            elif kind == "42":
                code = pattern_colour
            else:
                code = KIND_COLOURS[kind]
            line += f"\033[{code}m██{RESET}"
        print(line)
