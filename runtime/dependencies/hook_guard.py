"""Embedded in the trusted declaration. Runs with Python isolated mode."""
import hashlib
import json
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve(strict=True)
operation = sys.argv[2]
pins = json.loads(sys.argv[3])
for name, expected in pins.items():
    path = root / name
    if path.resolve() != path or (path.exists() and not path.is_file()):
        sys.exit(f"Wellcut: unexpected path: {name}")
    content = path.read_bytes() if path.exists() else None
    actual = hashlib.sha256(content).hexdigest() if content is not None else None
    if actual != expected:
        sys.exit(f"Wellcut: {name} has changed. Review the file, update and approve the revised hooks.")
    if name == '.harness/hook.py':
        hook_code = content
script = root / '.harness/hook.py'
sys.argv = [str(script), operation]
exec(compile(hook_code, str(script), 'exec'), {'__name__': '__main__', '__file__': str(script)})
