import hashlib
from pathlib import Path

source = Path(r"C:\Users\anumoh\Documents\Coding\ProTrack\protrack.db")
digest = hashlib.sha256()
with source.open("rb") as handle:
    for chunk in iter(lambda: handle.read(1024 * 1024), b""):
        digest.update(chunk)
uploads = Path(r"C:\Users\anumoh\Documents\Coding\ProTrack\uploads")
files = []
if uploads.exists():
    files = [path for path in uploads.rglob("*") if path.is_file()]
print("SOURCE_SHA256", digest.hexdigest())
print("SOURCE_SIZE", source.stat().st_size)
print("UPLOAD_FILES", len(files))
print("UPLOAD_BYTES", sum(path.stat().st_size for path in files))
