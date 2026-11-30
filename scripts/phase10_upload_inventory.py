"""Classify upload folders without printing file names or moving files."""

from collections import Counter
from pathlib import Path

root = Path(r"C:\Users\anumoh\Documents\Coding\ProTrack\uploads")
counts: Counter[str] = Counter()
size = 0
files = 0
if root.is_dir():
    for path in root.rglob("*"):
        if path.is_file():
            files += 1
            size += path.stat().st_size
            relative = path.relative_to(root)
            counts[relative.parts[0] if relative.parts else "."] += 1
print("FILES", files)
print("BYTES", size)
for name, count in sorted(counts.items()):
    print(f"FOLDER {name} {count}")
