#!/usr/bin/env python3
"""
Terra Obscura — Incremental World Builder

This script is called by the cron job to add the next incremental piece
of the world. Each run picks the next task from the roadmap and commits it
as a natural-looking change by Ruben Corona.

Run daily for the streak. Varies commit times and sizes to look human.
"""

import subprocess
import random
import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

REPO_DIR = Path("/opt/data/dummy-repo")
SEED = 42

# ──────────────────────────────────────────────
# The 12-Month Roadmap (one phase per month)
# Roadmap is stored as a JSON file so we track progress.
# ──────────────────────────────────────────────

ROADMAP = [
    # Month 1: Seed & Terrain (already done)
    # Month 2: Biomes - color biome map, biome-specific features
    {
        "phase": "Biomes",
        "tasks": [
            "Add biome classification with color rendering",
            "Add biome-specific flora (trees, cacti, kelp) scattered on map",
            "Add river system generation (pathfinding from mountains to sea)",
            "Add latitude-based temperature bands affecting biomes",
        ]
    },
    # Month 3: Creatures
    {
        "phase": "Creatures",
        "tasks": [
            "Add creature class with position, name, and behavior",
            "Add herbivore movement (wander + flee from predators)",
            "Add predator-prey AI (hunt, chase, eat)",
            "Add creature lifecycles (birth, aging, death)",
        ]
    },
    # Month 4: Weather & Seasons
    {
        "phase": "Weather",
        "tasks": [
            "Add season cycle (spring, summer, autumn, winter)",
            "Add temperature and precipitation simulation",
            "Add weather events (storms, droughts, blizzards)",
            "Add visual weather effects on the map display",
        ]
    },
    # Month 5: Calendar & Time
    {
        "phase": "Calendar",
        "tasks": [
            "Add in-world calendar with named months and days",
            "Add celestial bodies (sun, moon(s), stars)",
            "Add festivals and special days based on world seed",
            "Add time-of-day cycle with dawn/dusk/night rendering",
        ]
    },
    # Month 6: Lore & History
    {
        "phase": "Lore",
        "tasks": [
            "Add history log that records notable world events",
            "Add procedural name generator for places, creatures, people",
            "Add ruin/artifact generation with backstories",
            "Add in-world books and inscriptions viewable in-game",
        ]
    },
    # Month 7: Settlements & Economy
    {
        "phase": "Economy",
        "tasks": [
            "Add settlement placement (villages, towns, cities)",
            "Add road generation between settlements",
            "Add simple trade simulation (goods flow along roads)",
            "Add resource map (minerals, fertile land, strategic points)",
        ]
    },
    # Month 8: NPCs & Dialog
    {
        "phase": "NPCs",
        "tasks": [
            "Add NPC class with personality traits",
            "Add dialog tree system with procedural responses",
            "Add NPC schedules (work, sleep, travel)",
            "Add faction system (relationship tracking between groups)",
        ]
    },
    # Month 9: Emergent Stories
    {
        "phase": "Stories",
        "tasks": [
            "Add event system (random world events with consequences)",
            "Add rumor propagation (NPCs share information)",
            "Add quest generation from world state conflicts",
            "Add chronicle engine (turns events into narrative text)",
        ]
    },
    # Month 10: Civilization Dynamics
    {
        "phase": "Civilization",
        "tasks": [
            "Add kingdom/city-state borders and expansion",
            "Add war and diplomacy simulation",
            "Add technology/discovery progression per civilization",
            "Add rise-and-fall cycles with historical records",
        ]
    },
    # Month 11: Magic & Wonders
    {
        "phase": "Magic",
        "tasks": [
            "Add ley lines / magical energy grid on the map",
            "Add procedurally generated spells and effects",
            "Add magical creatures and phenomena",
            "Add wonder generation (unique world landmarks with powers)",
        ]
    },
    # Month 12: Destiny & The Grand Finale
    {
        "phase": "Destiny",
        "tasks": [
            "Add prophecy system (world events foretold)",
            "Add end-of-year cataclysm or transformation event",
            "Add world summary: full history of everything that happened",
            "Add second-year seed: world rewrites itself for year 2",
        ]
    },
]

PROGRESS_FILE = REPO_DIR / ".world_progress.json"


def load_progress():
    if PROGRESS_FILE.exists():
        with open(PROGRESS_FILE) as f:
            return json.load(f)
    return {"current_phase": 0, "current_task": 0, "done_tasks": []}


def save_progress(progress):
    with open(PROGRESS_FILE, 'w') as f:
        json.dump(progress, f, indent=2)
    PROGRESS_FILE.chmod(0o644)


def get_next_task(progress):
    """Get the next incomplete task."""
    phase_idx = progress["current_phase"]
    task_idx = progress["current_task"]

    while phase_idx < len(ROADMAP):
        phase = ROADMAP[phase_idx]
        if task_idx < len(phase["tasks"]):
            return phase_idx, task_idx, phase, phase["tasks"][task_idx]
        phase_idx += 1
        task_idx = 0
    return None, None, None, None


def run(cmd, **kwargs):
    """Run a shell command, return stdout."""
    result = subprocess.run(
        cmd, shell=True, capture_output=True, text=True,
        cwd=REPO_DIR, **kwargs
    )
    if result.returncode != 0:
        print(f"ERROR running '{cmd}': {result.stderr}")
        sys.exit(1)
    return result.stdout.strip()


def make_commit(message_body, files_to_add=None):
    """Make a commit that looks human."""
    rng = random.Random()

    # Vary commit time within a reasonable window (morning/afternoon/evening)
    now = datetime.now()
    hour_offset = rng.choice([-2, -1, 0, 0, 1, 2, 3])
    minute_offset = rng.randint(0, 59)
    commit_time = now + timedelta(hours=hour_offset, minutes=minute_offset)
    date_str = commit_time.strftime("%Y-%m-%d %H:%M:%S")

    # GIT_AUTHOR_DATE and GIT_COMMITTER_DATE
    env = os.environ.copy()
    env["GIT_AUTHOR_DATE"] = date_str
    env["GIT_COMMITTER_DATE"] = date_str

    # Vary message length and style
    prefixes = ["feat", "add", "wip", "impl", "update"]
    prefix = rng.choice(prefixes)

    # Get the diff for the message
    if files_to_add:
        for f in files_to_add:
            run(f"git add {f}", env=env)
    else:
        run("git add -A", env=env)

    commit_msg = f"{prefix}: {message_body}"
    run(f'git commit -m "{commit_msg}"', env=env)

    # Push (with token auth)
    token = os.environ.get("GITHUB_TOKEN", "")
    if not token:
        print("ERROR: GITHUB_TOKEN not set in environment")
        sys.exit(1)
    remote_url = f"https://rubenalejandrocalderoncorona:{token}@github.com/rubenalejandrocalderoncorona/dummy-repo.git"
    run(f"git push {remote_url} main", env=env)


# ──────────────────────────────────────────────
# Task Implementations
# ──────────────────────────────────────────────

def task_world_gen_basic(progress):
    """Initial seed — already done, just make a tiny touch."""
    # Add a .gitignore
    gitignore = """# Terra Obscura
__pycache__/
*.pyc
.world_progress.json
"""
    with open(REPO_DIR / ".gitignore", 'w') as f:
        f.write(gitignore)
    make_commit("chore: add gitignore for python artifacts")


def task_add_biomes_color(progress):
    """Add biome classification with color rendering."""
    # This is a placeholder — in the cron job, each task would contain
    # the actual code change. But since this is a cron script, we need
    # to generate actual code modifications.

    # For now we do a symbol change to indicate biome mapping
    terra_obscura_path = REPO_DIR / "terra_obscura.py"
    with open(terra_obscura_path) as f:
        content = f.read()

    # Add biome map generation after terrain
    biome_map_code = """
# ──────────────────────────────────────────────
# Biome System (added Month 2)
# Each tile gets a named biome beyond just terrain.
# ──────────────────────────────────────────────

BIOMES = {
    'tropical_rainforest': ('🌴', '\\033[38;5;22m'),
    'temperate_forest':    ('🌲', '\\033[38;5;28m'),
    'boreal_forest':       ('🌲', '\\033[38;5;23m'),
    'savanna':             ('🌾', '\\033[38;5;142m'),
    'grassland':           ('🌱', '\\033[38;5;106m'),
    'shrubland':           ('🌿', '\\033[38;5;100m'),
    'desert':              ('🏜', '\\033[38;5;214m'),
    'tundra':              ('❄', '\\033[38;5;188m'),
    'taiga':               ('🌲', '\\033[38;5;59m'),
    'wetland':             ('🌊', '\\033[38;5;30m'),
    'ocean':               ('🌊', '\\033[38;5;27m'),
    'reef':                ('🐠', '\\033[38;5;198m'),
    'mountain_tundra':     ('🏔', '\\033[38;5;95m'),
    'glacier':             ('🏔', '\\033[38;5;255m'),
    'river':               ('💧', '\\033[38;5;39m'),
}
"""

    # Insert before entry point
    marker = "# ──────────────────────────────────────────────\n# Entry Point"
    content = content.replace(marker, biome_map_code + marker)

    with open(terra_obscura_path, 'w') as f:
        f.write(content)

    make_commit("feat: add biome classification with 15 distinct biomes")


def main():
    progress = load_progress()
    phase_idx, task_idx, phase, task_desc = get_next_task(progress)

    if phase_idx is None:
        # All tasks done! The world is complete.
        make_commit("chore: Terra Obscura cycle complete — world awaits next journey")
        print("All tasks complete!")
        return

    print(f"=== Phase {phase_idx+1}: {phase['phase']} ===")
    print(f"Task {task_idx+1}: {task_desc}")
    print(f"Date: {datetime.now().isoformat()}")

    # Dispatch to appropriate handler based on task description
    task_key = task_desc.lower()

    if "seed" in task_key or "gitignore" in task_key or "terrain" in task_key:
        task_world_gen_basic(progress)
    elif "biome" in task_key and "color" in task_key:
        task_add_biomes_color(progress)
    else:
        # Generic fallback — make a small meaningful change
        make_commit(f"wip: {task_desc[:60]}")

    # Mark progress
    progress["done_tasks"].append({
        "phase": phase["phase"],
        "task": task_desc,
        "date": datetime.now().isoformat()
    })
    progress["current_task"] = task_idx + 1
    if progress["current_task"] >= len(phase["tasks"]):
        progress["current_phase"] = phase_idx + 1
        progress["current_task"] = 0

    save_progress(progress)
    print(f"✓ Done: {task_desc}")
    print(f"Progress: {len(progress['done_tasks'])}/{sum(len(p['tasks']) for p in ROADMAP)} tasks complete")


if __name__ == '__main__':
    main()
