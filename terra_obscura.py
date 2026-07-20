#!/usr/bin/env python3
"""
Terra Obscura — Seed Phase
A procedurally-generated fantasy world in your terminal.

Seed: Determines everything — terrain, biomes, creatures, history.
Change the seed, change the world.
"""

import random
import math
import sys
from datetime import datetime

# ──────────────────────────────────────────────
# World Constants
# ──────────────────────────────────────────────
WORLD_WIDTH = 80
WORLD_HEIGHT = 30
DEFAULT_SEED = 42


# ──────────────────────────────────────────────
# Noise Functions (seeded pseudo-Perlin)
# ──────────────────────────────────────────────

class Noise:
    """A simple layered noise generator using seeded random."""

    def __init__(self, seed: int, octaves: int = 4):
        self.seed = seed
        self.octaves = octaves
        self._gradients: dict[tuple[int, int], float] = {}

    def _grad(self, x: int, y: int) -> float:
        key = (x, y)
        if key not in self._gradients:
            r = random.Random(self.seed ^ (x << 16) ^ y)
            self._gradients[key] = r.uniform(-1, 1)
        return self._gradients[key]

    def _smooth(self, t: float) -> float:
        return t * t * (3 - 2 * t)

    def _sample(self, x: float, y: float) -> float:
        ix, iy = int(math.floor(x)), int(math.floor(y))
        fx, fy = x - ix, y - iy
        sx, sy = self._smooth(fx), self._smooth(fy)
        n00 = self._grad(ix, iy)
        n10 = self._grad(ix + 1, iy)
        n01 = self._grad(ix, iy + 1)
        n11 = self._grad(ix + 1, iy + 1)
        nx0 = n00 + (n10 - n00) * sx
        nx1 = n01 + (n11 - n01) * sx
        return nx0 + (nx1 - nx0) * sy

    def value(self, x: float, y: float) -> float:
        amp, freq, val = 1.0, 1.0, 0.0
        for _ in range(self.octaves):
            val += self._sample(x * freq, y * freq) * amp
            amp *= 0.5
            freq *= 2.0
        return val


# ──────────────────────────────────────────────
# Terrain Types
# ──────────────────────────────────────────────

TERRAIN_CHARS = {
    'deep_water':  '≈',  # Deep ocean
    'shallow':     '~',  # Coastal shallows
    'sand':        '▒',  # Beach / desert edge
    'grassland':   '·',  # Plains
    'forest':      '♠',  # Woodland
    'hills':       '░',  # Rolling hills
    'mountain':    '▲',  # Low mountains
    'peak':        '△',  # High peaks
    'snow':        '█',  # Snow-capped
}

TERRAIN_COLORS = {
    'deep_water':  '\033[34m',   # Blue
    'shallow':     '\033[36m',   # Cyan
    'sand':        '\033[33m',   # Yellow
    'grassland':   '\033[32m',   # Green
    'forest':      '\033[38;5;28m',  # Dark green
    'hills':       '\033[38;5;94m',  # Brown
    'mountain':    '\033[38;5;95m',  # Grey-brown
    'peak':        '\033[37m',   # White
    'snow':        '\033[38;5;255m', # Bright white
}

RESET = '\033[0m'


def classify_terrain(elevation: float, moisture: float) -> str:
    """Classify tile based on elevation and moisture."""
    if elevation < -0.3:
        return 'deep_water'
    elif elevation < -0.05:
        return 'shallow'
    elif elevation < 0.05:
        return 'sand' if moisture < 0 else 'grassland'
    elif elevation < 0.25:
        if moisture > 0.1:
            return 'forest'
        return 'grassland'
    elif elevation < 0.4:
        return 'hills'
    elif elevation < 0.55:
        return 'mountain'
    elif elevation < 0.7:
        return 'peak'
    else:
        return 'snow'


# ──────────────────────────────────────────────
# World Generation
# ──────────────────────────────────────────────

class World:
    """A living world map."""

    Name = "Terra Obscura"

    def __init__(self, seed: int, width: int, height: int):
        self.seed = seed
        self.width = width
        self.height = height
        self.elevation_noise = Noise(seed, octaves=5)
        self.moisture_noise = Noise(seed ^ 0xDEAD, octaves=3)
        self.grid: list[list[str]] = []
        self.terrain_grid: list[list[str]] = []
        self._generate()

    def _generate(self):
        for y in range(self.height):
            row_terrain = []
            row_chars = []
            for x in range(self.width):
                nx = x / self.width * 4 + (self.seed & 0xFF) * 0.01
                ny = y / self.height * 4 + ((self.seed >> 8) & 0xFF) * 0.01
                elev = self.elevation_noise.value(nx, ny)
                moist = self.moisture_noise.value(nx + 20, ny + 20)
                terrain = classify_terrain(elev, moist)
                row_terrain.append(terrain)
                row_chars.append(TERRAIN_CHARS[terrain])
            self.terrain_grid.append(row_terrain)
            self.grid.append(row_chars)

    def display(self) -> str:
        """Render as a color terminal string."""
        lines = []
        for y, row in enumerate(self.terrain_grid):
            line = ''
            for x, terrain in enumerate(row):
                color = TERRAIN_COLORS.get(terrain, '')
                line += color + TERRAIN_CHARS[terrain] + RESET
            lines.append(line)

        header = [
            f"  ╔{'═' * self.width}╗",
            f"  ║{' ' * self.width}║",
        ]

        stats = f"Seed: {self.seed} | {self.width}x{self.height}"
        title = f"  {World.Name}"
        border = f"  ╚{'═' * self.width}╝"

        out = []
        out.append('')
        out.append(f"\033[38;5;220m{title}\033[0m")
        out.append(f"\033[38;5;245m{stats}\033[0m")
        out.append(f"\033[38;5;245m{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\033[0m")
        out.append('')
        out.append(header[0])
        for line in lines:
            out.append('  ║' + line + '║')
        out.append(border)
        out.append('')
        return '\n'.join(out)

    def describe(self) -> str:
        """Generate a natural language description of the world."""
        rng = random.Random(self.seed)
        terrains = [t for row in self.terrain_grid for t in row]
        counts = {t: terrains.count(t) for t in set(terrains)}
        total = self.width * self.height
        land_pct = (counts.get('grassland', 0) + counts.get('forest', 0) +
                    counts.get('hills', 0) + counts.get('mountain', 0) +
                    counts.get('peak', 0) + counts.get('snow', 0)) / total * 100
        water_pct = (counts.get('deep_water', 0) + counts.get('shallow', 0)) / total * 100

        adj = rng.choice(["ancient", "misty", "forgotten", "sundered", "verdant",
                          "iron-bound", "hollow", "star-fallen", "dusk-wreathed"])
        noun = rng.choice(["Realm", "Dominion", "March", "Expanse", "Hinterland",
                           "Wild", "Threshold", "Reach"])

        name = f"{adj.title()} {noun}"

        forest_pct = counts.get('forest', 0) / total * 100
        mountain_pct = (counts.get('mountain', 0) + counts.get('peak', 0) + counts.get('snow', 0)) / total * 100

        desc = f"A {adj} land of {land_pct:.0f}% land and {water_pct:.0f}% water."
        if forest_pct > 20:
            desc += f" Vast woodlands cover {forest_pct:.0f}% of the realm."
        if mountain_pct > 15:
            desc += f" Towering peaks pierce {mountain_pct:.0f}% of the skyline."
        if water_pct > 50:
            desc += " The sea rules here."

        return f"\033[38;5;220mThe {name}\033[0m\n{desc}"



# ──────────────────────────────────────────────
# Biome System (added Month 2)
# Each tile gets a named biome beyond just terrain.
# ──────────────────────────────────────────────

BIOMES = {
    'tropical_rainforest': ('🌴', '[38;5;22m'),
    'temperate_forest':    ('🌲', '[38;5;28m'),
    'boreal_forest':       ('🌲', '[38;5;23m'),
    'savanna':             ('🌾', '[38;5;142m'),
    'grassland':           ('🌱', '[38;5;106m'),
    'shrubland':           ('🌿', '[38;5;100m'),
    'desert':              ('🏜', '[38;5;214m'),
    'tundra':              ('❄', '[38;5;188m'),
    'taiga':               ('🌲', '[38;5;59m'),
    'wetland':             ('🌊', '[38;5;30m'),
    'ocean':               ('🌊', '[38;5;27m'),
    'reef':                ('🐠', '[38;5;198m'),
    'mountain_tundra':     ('🏔', '[38;5;95m'),
    'glacier':             ('🏔', '[38;5;255m'),
    'river':               ('💧', '[38;5;39m'),
}

# ──────────────────────────────────────────────
# Biome System (added Month 2)
# Each tile gets a named biome beyond just terrain.
# ──────────────────────────────────────────────

BIOMES = {
    'tropical_rainforest': ('🌴', '[38;5;22m'),
    'temperate_forest':    ('🌲', '[38;5;28m'),
    'boreal_forest':       ('🌲', '[38;5;23m'),
    'savanna':             ('🌾', '[38;5;142m'),
    'grassland':           ('🌱', '[38;5;106m'),
    'shrubland':           ('🌿', '[38;5;100m'),
    'desert':              ('🏜', '[38;5;214m'),
    'tundra':              ('❄', '[38;5;188m'),
    'taiga':               ('🌲', '[38;5;59m'),
    'wetland':             ('🌊', '[38;5;30m'),
    'ocean':               ('🌊', '[38;5;27m'),
    'reef':                ('🐠', '[38;5;198m'),
    'mountain_tundra':     ('🏔', '[38;5;95m'),
    'glacier':             ('🏔', '[38;5;255m'),
    'river':               ('💧', '[38;5;39m'),
}
# ──────────────────────────────────────────────
# Entry Point
# ──────────────────────────────────────────────

def main():
    seed = DEFAULT_SEED
    if len(sys.argv) > 1:
        try:
            seed = int(sys.argv[1])
        except ValueError:
            seed = hash(sys.argv[1]) & 0x7FFFFFFF

    world = World(seed, WORLD_WIDTH, WORLD_HEIGHT)
    print(world.display())
    print(world.describe())
    print()

    rng = random.Random(seed)
    weird_name = rng.choice([
        "The Sleeper stirs beneath the Spire.",
        "No cartographer has returned from the eastern mists.",
        "They say the mountains sing at the dark of the moon.",
        "A tower of black glass rises where no city stood.",
        "The rivers run backward once every century.",
        "Something ancient was unearthed beneath the western hills.",
    ])
    print(f"\033[38;5;245m  ⚜ {weird_name}\033[0m")
    print()


if __name__ == '__main__':
    main()
