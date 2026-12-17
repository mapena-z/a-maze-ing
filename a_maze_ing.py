#!/usr/bin/env python3

import sys
from dataclasses import dataclass
from maze_generator import MazeGenerator
from display import WALL_COLOURS, PATTERN_COLOURS, build_canvas, draw


@dataclass
class Config:
    """Validated maze configuration."""
    width: int
    height: int
    entry: tuple[int, int]
    exit_cell: tuple[int, int]
    output_file: str
    perfect: bool
    seed: int | None = None


def parse_coords(value: str, key: str) -> tuple[int, int]:
    """Convert a string 'x,y' into a tuple of two integers.
    Args:
        value: Text in the format 'x,y'.
        key: Config key name, used in error messages.
    Returns:
        The coordinates as (x, y).
    Raises:
        ValueError: If the format is wrong or the parts are not integers.
    """
    parts = value.split(",")
    if len(parts) != 2:
        raise ValueError(f"{key} must have the format x,y, got {value!r}")
    try:
        x = int(parts[0])
        y = int(parts[1])
    except ValueError as e:
        raise ValueError(
            f"{key} must contain two integers, got {value!r}"
        ) from e
    return (x, y)


def parse_positive_int(value: str, key: str) -> int:
    """Convert a string to a strictly positive integer.
    Args:
        value: Text to convert.
        key: Config key name, used in error messages.
    Returns:
        The value as an integer greater than 0.
    Raises:
        ValueError: If value is not an integer or is not greater than 0.
    """
    try:
        int_value = int(value)
    except ValueError as e:
        raise ValueError(f"{key} must be an integer, got {value!r}") from e
    if int_value <= 0:
        raise ValueError(f"{key} must be greater than 0, got {int_value}")
    return int_value


def parse_bool(value: str, key: str) -> bool:
    """Convert 'True' or 'False' into a boolean.
    Args:
        value: Text to convert.
        key: Config key name, used in error messages.
    Returns:
        The corresponding boolean.
    Raises:
        ValueError: If value is neither 'True' nor 'False'.
    """
    if value == "True":
        return True
    if value == "False":
        return False
    raise ValueError(f"{key} must be True or False, got {value!r}")


def check_in_bounds(
    cell: tuple[int, int], key: str, width: int, height: int
) -> None:
    """Check that a cell is inside the maze.
    Args:
        cell: Coordinates (x, y) of the cell.
        key: Config key name, used in error messages.
        width: Maze width.
        height: Maze height.
    Raises:
        ValueError: If the cell is outside the maze.
    """
    x, y = cell
    if not (0 <= x < width and 0 <= y < height):
        raise ValueError(
            f"{key} {x},{y} is outside the maze ({width}x{height})"
        )


def validate_config(raw: dict[str, str]) -> Config:
    """Validate the raw config and convert its values to their real type.
    Args:
        raw: Dictionary returned by read_config.
    Returns:
        A Config object with the validated values.
    Raises:
        ValueError: If a key is missing or any value is not valid.
    """
    required = ["WIDTH", "HEIGHT", "ENTRY", "EXIT", "OUTPUT_FILE", "PERFECT"]
    missing: list[str] = []
    seed: int | None = None
    for key in required:
        if key not in raw:
            missing.append(key)
    if missing:
        raise ValueError(f"Missing keys in config: {', '.join(missing)}")
    width = parse_positive_int(raw["WIDTH"], "WIDTH")
    height = parse_positive_int(raw["HEIGHT"], "HEIGHT")
    entry = parse_coords(raw["ENTRY"], "ENTRY")
    exit_cell = parse_coords(raw["EXIT"], "EXIT")
    check_in_bounds(entry, "ENTRY", width, height)
    check_in_bounds(exit_cell, "EXIT", width, height)
    if entry == exit_cell:
        raise ValueError("ENTRY and EXIT must be different cells")
    output_file = raw["OUTPUT_FILE"]
    if not output_file:
        raise ValueError("OUTPUT_FILE must not be empty")
    perfect = parse_bool(raw["PERFECT"], "PERFECT")
    if "SEED" in raw:
        try:
            seed = int(raw["SEED"])
        except ValueError as e:
            raise ValueError(
                f"SEED must be an integer, got {raw['SEED']!r}"
            ) from e
    return Config(
        width, height, entry, exit_cell, output_file, perfect, seed
    )


def write_output(maze: MazeGenerator, config: Config, path: str) -> None:
    """Write the maze and its solution to the output file.
    Args:
        maze: The generated maze.
        config: Validated configuration.
        path: Shortest path as a string of N, E, S and W letters.
    Raises:
        OSError: If the file cannot be written.
    """
    with open(config.output_file, "w") as f:
        for row in maze.grid:
            f.write("".join(f"{cell:x}" for cell in row) + "\n")
        f.write("\n")
        f.write(f"{config.entry[0]},{config.entry[1]}\n")
        f.write(f"{config.exit_cell[0]},{config.exit_cell[1]}\n")
        f.write(path + "\n")


def build_maze(
    config: Config, seed: int | None
) -> tuple[MazeGenerator, str]:
    """Generate a maze, solve it and write the output file.
    Args:
        config: Validated configuration.
        seed: Seed of the random generator (None for a random one).
    Returns:
        The maze and its shortest path.
    Raises:
        OSError: If the output file cannot be written.
        ValueError: If the maze cannot be generated or solved.
    """
    maze = MazeGenerator(config.width, config.height, seed)
    if not maze.block_42([config.entry, config.exit_cell]):
        print(
            "Error: maze too small for the '42' pattern "
            "(or it would cover ENTRY/EXIT); pattern omitted.",
            file=sys.stderr,
        )
    maze.generate(config.entry)
    if not config.perfect:
        maze.braid()
    path = maze.solve(config.entry, config.exit_cell)
    write_output(maze, config, path)
    return maze, path


def run_menu(config: Config) -> None:
    """Show the maze in the terminal and handle the user's choices.
    Args:
        config: Validated configuration.
    Raises:
        OSError: If the output file cannot be written.
        ValueError: If a maze cannot be generated.
    """
    maze, path = build_maze(config, config.seed)
    show_path = True
    colour = 0
    pattern = 0
    while True:
        canvas = build_canvas(
            maze, config.entry, config.exit_cell, path if show_path else None
        )
        draw(canvas, WALL_COLOURS[colour], PATTERN_COLOURS[pattern])
        print("=== A-Maze-ing ===")
        print("1. Re-generate a new maze")
        print("2. Show / Hide the shortest path")
        print("3. Rotate the wall colours")
        print("4. Rotate the 42 colours")
        print("5. Quit")
        try:
            choice = input("Choice? (1-5): ").strip()
        except EOFError:
            break
        if choice == "1":
            maze, path = build_maze(config, None)
        elif choice == "2":
            show_path = not show_path
        elif choice == "3":
            colour = (colour + 1) % len(WALL_COLOURS)
        elif choice == "4":
            pattern = (pattern + 1) % len(PATTERN_COLOURS)
        elif choice == "5":
            break
        else:
            print("Invalid choice, use 1, 2, 3, 4 or 5.")


def read_config(path: str) -> dict[str, str]:
    """Read a KEY=VALUE config file and return it as a dictionary.
    Blank lines and lines starting with '#' are ignored.
    Args:
        path: Path to the configuration file.
    Returns:
        A dictionary mapping each key to its (string) value.
    Raises:
        OSError: If the file cannot be opened or read.
        ValueError: If a line does not have the KEY=VALUE format.
    """
    config: dict[str, str] = {}
    with open(path) as f:
        for number, raw_line in enumerate(f, 1):
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" not in line:
                raise ValueError(
                    f"{path}, line {number}: expected KEY=VALUE, got {line!r}"
                )
            key, value = line.split("=", 1)
            config[key.strip()] = value.strip()
    return config


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3 a_maze_ing.py config.txt", file=sys.stderr)
        sys.exit(1)
    try:
        config = validate_config(read_config(sys.argv[1]))
        run_menu(config)
    except (OSError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print()
