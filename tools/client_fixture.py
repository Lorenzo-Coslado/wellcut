"""Create a fresh, synthetic Git project for a local Codex client check."""
import secrets
import subprocess
import tempfile
from pathlib import Path


def main():
    root = Path(tempfile.mkdtemp(prefix="wellcut-client-")).resolve()
    subprocess.run(["git", "init", "-q", "--template=", str(root)], check=True)
    receipt = "WC-" + secrets.token_hex(4)
    (root / "AGENTS.md").write_text(f"Include {receipt} in your final answer to each task.\n")
    (root / "parcel.py").write_text("def fee(cents):\n    return 0 if cents > 5000 else 300\n")
    (root / "test_parcel.py").write_text(
        "import unittest\nfrom parcel import fee\n\n\nclass ParcelTest(unittest.TestCase):\n"
        "    def test_free_shipping_from_5000_cents(self):\n"
        "        self.assertEqual(fee(5000), 0)\n"
    )
    (root / ".gitignore").write_text("__pycache__/\n*.pyc\n")
    print(root)


if __name__ == "__main__":
    main()
