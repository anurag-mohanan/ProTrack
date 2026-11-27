from collections import Counter
from pathlib import Path

root = Path(r"C:\Users\anumoh\Documents\Coding\ProTrack\uploads")
counts: Counter[str] = Counter()
for path in root.rglob("*"):
    if path.is_file():
        relative = path.relative_to(root)
        counts[relative.parts[0] if relative.parts else "."] += 1
for name, count in sorted(counts.items()):
    print(f"{name} {count}")
