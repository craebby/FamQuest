"""Holt die Tiere fürs Begleiter-Tier aus dem Pack „Cozy Pixel Animals“ (CC0) ins Frontend.

    cd backend && uv run python ../scripts/pixel_animals.py ../CozyPixelAnimals

Je Tier entsteht ein kompaktes Sheet `frontend/src/pages/companion/pixel/<art>.png` (und für
Baby und Kind `<art>-young.png`, wo das Pack ein Jungtier hat): nur die Animationen, die FamQuest
nutzt (keine Kampf-, Verletzt- oder Tod-Animationen), 6 Spalten × (7 Animationen × 4 Richtungen).
Dazu `animals.json` mit Bildgröße und Pivot je Sheet.
"""

import json
import sys
from pathlib import Path

from PIL import Image

# Art in FamQuest → (Tier im Pack, Jungtier im Pack oder None)
ANIMALS = {
    "cat": ("Orange Cat", "Kitten"),
    "dog": ("Corgi", None),
    "fox": ("Fox", None),
    "horse": ("Horse", None),  # Das Pony wirkte als Fohlen fremd
    "snow_leopard": ("Snow Leopard", None),
    "giraffe": ("Giraffe", None),
    "turtle": ("Turtle", None),
    "shark": ("Shark", None),
    "dolphin": ("Dolphin", None),
    "panda": ("Panda", None),
    "rabbit": ("Bunny", None),
    "penguin": ("Penguin", "Penguin Chick"),
    "koala": ("Koala", None),
    "red_panda": ("Red Panda", None),
    "hedgehog": ("Hedgehog", None),
    "otter": ("Sea Otter", None),
    "capybara": ("Capybara", None),
    "axolotl": ("Axolotl", None),
    "duck": ("Duck", "Duckling"),
    "pig": ("Pig", "Piglet"),
    "elephant": ("Elephant", "Baby Elephant"),
    "deer": ("Deer", "Fawn"),
    "sheep": ("Sheep", "Lamb"),
    "polar_bear": ("Polar Bear", None),
    "lion": ("Lion", None),
    "tiger": ("Tiger", None),
    "narwhal": ("Narwhal", None),
    "owl": ("Owl", None),
    "hamster": ("Hamster", None),
    "alpaca": ("Alpaca", None),
}
# Animationen im Pack (Index) in der Reihenfolge des kompakten Sheets.
KEEP = {"idle": 0, "walk": 1, "run": 2, "sit": 3, "sleep": 4, "eat": 5, "happy": 9}
COLUMNS = 6
DIRECTIONS = 4

OUT = Path(__file__).resolve().parents[1] / "frontend/src/pages/companion/pixel"


def compact(pack: Path, animal: dict, target: Path) -> dict:
    frame = animal["frame"]
    sheet = Image.open(pack / animal["sheet"]).convert("RGBA")
    out = Image.new("RGBA", (COLUMNS * frame, len(KEEP) * DIRECTIONS * frame))
    for new_index, old_index in enumerate(KEEP.values()):
        for direction in range(DIRECTIONS):
            row = sheet.crop(
                (
                    0,
                    (old_index * DIRECTIONS + direction) * frame,
                    COLUMNS * frame,
                    (old_index * DIRECTIONS + direction + 1) * frame,
                )
            )
            out.paste(row, (0, (new_index * DIRECTIONS + direction) * frame))
    out.save(target, optimize=True)
    return {"frame": frame, "pivot": animal["pivot"]}


def main(pack: Path) -> None:
    meta = json.loads((pack / "animals.json").read_text())
    by_name = {animal["name"]: animal for animal in meta["animals"]}
    OUT.mkdir(parents=True, exist_ok=True)
    result: dict[str, dict] = {}
    for key, (name, young) in ANIMALS.items():
        entry = {"adult": compact(pack, by_name[name], OUT / f"{key}.png")}
        if young:
            entry["young"] = compact(pack, by_name[young], OUT / f"{key}-young.png")
        result[key] = entry
    timings = {anim["name"].lower(): anim for anim in meta["animations"]}
    (OUT / "animals.json").write_text(
        json.dumps(
            {
                "columns": COLUMNS,
                "directions": ["down", "left", "right", "up"],
                "animations": {
                    name: {"row": index, "frames": timings[name]["frames"], "ms": timings[name]["ms"]}
                    for index, name in enumerate(KEEP)
                },
                "animals": result,
            },
            indent=1,
        )
        + "\n"
    )
    print(f"{len(result)} Tiere nach {OUT}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
