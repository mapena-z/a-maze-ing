import random
from collections import deque

NORTH = 1
EAST = 2
SOUTH = 4
WEST = 8
ALL_WALLS = NORTH | EAST | SOUTH | WEST
LETTERS = {NORTH: "N", EAST: "E", SOUTH: "S", WEST: "W"}

DIRECTIONS: dict[int, tuple[int, int, int]] = {
    EAST: (1, 0, WEST),
    NORTH: (0, -1, SOUTH),
    SOUTH: (0, 1, NORTH),
    WEST: (-1, 0, EAST),
}

PATTERN_42 = [
    "X.X.XXX",
    "X.X...X",
    "XXX.XXX",
    "..X.X..",
    "..X.XXX",
]


class MazeGenerator:
    """Generate mazes stored as a grid of 4-bit wall numbers.
    Each cell holds a number from 0 to 15. Each bit is a wall:
    1 = North, 2 = East, 4 = South, 8 = West (1 = wall closed).
    The grid is indexed as grid[y][x].
    """

    def __init__(
        self, width: int, height: int, seed: int | None = None
    ) -> None:
        """Create a maze where every cell has all its walls closed.
        Args:
            width: Number of columns.
            height: Number of rows.
            seed: Seed of the random generator. The same seed gives the
                same maze. If None, the result is different each time.
        """
        self.width = width
        self.height = height
        self.rng = random.Random(seed)
        self.grid = self._create_grid()
        self.blocked: set[tuple[int, int]] = set()

    def _create_grid(self) -> list[list[int]]:
        """Build a grid where every cell has all four walls.
        Returns:
            A list of height rows, each one with width cells set to 15.
        """
        return [
            [ALL_WALLS for _ in range(self.width)]
            for _ in range(self.height)
        ]

    def in_bounds(self, x: int, y: int) -> bool:
        """Check if a cell is inside the maze.
        Args:
            x: Column of the cell.
            y: Row of the cell.
        Returns:
            True if (x, y) is inside the grid, False otherwise.
        """
        return 0 <= x < self.width and 0 <= y < self.height

    def open_wall(self, x: int, y: int, direction: int) -> None:
        """Open the wall between a cell and its neighbour.
        The wall is removed in both cells, so the data stays coherent.
        Args:
            x: Column of the cell.
            y: Row of the cell.
            direction: NORTH, EAST, SOUTH or WEST.
        Raises:
            ValueError: If the cell or its neighbour is outside the maze.
        """
        dx, dy, opposite = DIRECTIONS[direction]
        nx = x + dx
        ny = y + dy
        if not self.in_bounds(x, y) or not self.in_bounds(nx, ny):
            raise ValueError(
                f"Cannot open wall from ({x}, {y}) to ({nx}, {ny})"
            )
        self.grid[y][x] &= ~direction
        self.grid[ny][nx] &= ~opposite

    def block_42(self, keep: list[tuple[int, int]]) -> bool:
        """Block the cells that draw the "42" in the centre of the maze.
        The blocked cells stay fully closed and generate() ignores them.
        Args:
            keep: Cells that must stay free (entry and exit).
        Returns:
            True if the pattern was placed. False if the maze is too small
            or the pattern would cover one of the cells in keep.
        """
        rows = len(PATTERN_42)
        cols = len(PATTERN_42[0])
        if self.width < cols + 2 or self.height < rows + 2:
            return False
        off_x = (self.width - cols) // 2
        off_y = (self.height - rows) // 2
        cells = {
            (off_x + c, off_y + r)
            for r, line in enumerate(PATTERN_42)
            for c, char in enumerate(line)
            if char == "X"
        }
        if any(cell in cells for cell in keep):
            return False
        self.blocked = cells
        return True

    def _free_neighbours(
            self, x: int, y: int, visited: set[tuple[int, int]]
    ) -> list[tuple[int, int, int]]:
        """List the neighbours of a cell that can still be visited.
        Args:
            x: Column of the cell.
            y: Row of the cell.
            visited: Cells already visited.
        Returns:
            A list of (direction, nx, ny) for each free neighbour.
        """
        result: list[tuple[int, int, int]] = []
        for direction, (dx, dy, _) in DIRECTIONS.items():
            nx = x + dx
            ny = y + dy
            if not self.in_bounds(nx, ny):
                continue
            if (nx, ny) in visited or (nx, ny) in self.blocked:
                continue
            result.append((direction, nx, ny))
        return result

    def generate(self, start: tuple[int, int] = (0, 0)) -> None:
        """Generate a perfect maze with the recursive backtracker.
        The grid is reset first, so it can be called several times.
        Args:
            start: Cell where the generation begins.
        Raises:
            ValueError: If the start cell is blocked or outside the maze.
        """
        if not self.in_bounds(*start) or start in self.blocked:
            raise ValueError(f"Invalid start cell: {start}")
        self.grid = self._create_grid()
        visited = {start}
        stack = [start]
        while stack:
            x, y = stack[-1]
            options = self._free_neighbours(x, y, visited)
            if options:
                direction, nx, ny = self.rng.choice(options)
                self.open_wall(x, y, direction)
                visited.add((nx, ny))
                stack.append((nx, ny))
            else:
                stack.pop()

    def _open_count(self, x: int, y: int) -> int:
        """Count the open sides of a cell.
        Args:
            x: Column of the cell.
            y: Row of the cell.
        Returns:
            A number from 0 to 4.
        """
        return sum(
            1 for direction in DIRECTIONS if not self.grid[y][x] & direction
        )

    def _close_wall(self, x: int, y: int, direction: int) -> None:
        """Close again the wall between a cell and its neighbour.
        Args:
            x: Column of the cell.
            y: Row of the cell.
            direction: NORTH, EAST, SOUTH or WEST.
        """
        dx, dy, opposite = DIRECTIONS[direction]
        self.grid[y][x] |= direction
        self.grid[y + dy][x + dx] |= opposite

    def _is_open_block(self, bx: int, by: int) -> bool:
        """Check if a 3x3 block of cells has no walls inside.
        Args:
            bx: Column of the top-left cell of the block.
            by: Row of the top-left cell of the block.
        Returns:
            True if all the walls inside the block are open.
        """
        for y in range(by, by + 3):
            for x in range(bx, bx + 3):
                if x < bx + 2 and self.grid[y][x] & EAST:
                    return False
                if y < by + 2 and self.grid[y][x] & SOUTH:
                    return False
        return True

    def _makes_open_area(self, x: int, y: int) -> bool:
        """Check if a cell belongs to a 3x3 block with no inner walls.
        Args:
            x: Column of the cell.
            y: Row of the cell.
        Returns:
            True if any 3x3 block containing the cell is fully open.
        """
        for by in range(max(0, y - 2), min(y, self.height - 3) + 1):
            for bx in range(max(0, x - 2), min(x, self.width - 3) + 1):
                if self._is_open_block(bx, by):
                    return True
        return False

    def _open_one_wall(self, x: int, y: int) -> None:
        """Open one wall of a dead end, keeping the corridors thin.
        Walls towards other dead ends are tried first. A wall is not
        opened if it would create a 3x3 open area.
        Args:
            x: Column of the dead end.
            y: Row of the dead end.
        """
        options: list[tuple[int, int, int]] = []
        for direction, (dx, dy, _) in DIRECTIONS.items():
            nx = x + dx
            ny = y + dy
            if not self.grid[y][x] & direction:
                continue
            if not self.in_bounds(nx, ny) or (nx, ny) in self.blocked:
                continue
            options.append((direction, nx, ny))
        self.rng.shuffle(options)
        options.sort(key=lambda o: self._open_count(o[1], o[2]) != 1)
        for direction, nx, ny in options:
            self.open_wall(x, y, direction)
            too_open = self._makes_open_area(x, y) or self._makes_open_area(
                nx, ny
            )
            if not too_open:
                return
            self._close_wall(x, y, direction)

    def braid(self) -> None:
        """Remove the dead ends to turn a perfect maze into one with loops.
        Every wall opened between two cells that were already connected
        creates a loop. Call it after generate().
        """
        cells = [
            (x, y)
            for y in range(self.height)
            for x in range(self.width)
            if (x, y) not in self.blocked
        ]
        self.rng.shuffle(cells)
        for x, y in cells:
            if self._open_count(x, y) == 1:
                self._open_one_wall(x, y)

    def solve(
        self, entry: tuple[int, int], exit_cell: tuple[int, int]
    ) -> str:
        """Find the shortest path between two cells with a BFS.
        Args:
            entry: Cell where the path starts.
            exit_cell: Cell where the path ends.
        Returns:
            The path as a string of N, E, S and W letters.
        Raises:
            ValueError: If there is no path between the two cells.
        """
        came_from: dict[
            tuple[int, int], tuple[tuple[int, int], int] | None
        ] = {entry: None}
        queue = deque([entry])
        while queue:
            x, y = queue.popleft()
            if (x, y) == exit_cell:
                break
            for direction, (dx, dy, _) in DIRECTIONS.items():
                if self.grid[y][x] & direction:
                    continue
                nxt = (x + dx, y + dy)
                if nxt in came_from:
                    continue
                came_from[nxt] = ((x, y), direction)
                queue.append(nxt)
        if exit_cell not in came_from:
            raise ValueError("No path between entry and exit")
        path: list[str] = []
        cell = exit_cell
        step = came_from[cell]
        while step is not None:
            cell, direction = step
            path.append(LETTERS[direction])
            step = came_from[cell]
        path.reverse()
        return "".join(path)
