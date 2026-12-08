#!/usr/bin/env python3
"""Hidden terminal input helper to stage an OpenAI API key into ignored build/private/.

Never echoes, prints, logs, or hashes the key contents. Sets 0700 directory and
0600 file permissions.
"""
import argparse
import getpass
import os
from pathlib import Path
import sys


DEFAULT_KEY_FILE = (
    Path(__file__).resolve().parents[4] / "build/private/m4-openai-key"
    if len(Path(__file__).resolve().parents) >= 5 and (Path(__file__).resolve().parents[4] / ".git").exists()
    else Path(__file__).resolve().parents[1] / "build/private/m4-openai-key"
)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--key-file", type=Path, default=DEFAULT_KEY_FILE)
    args = p.parse_args()
    key_file = args.key_file.resolve()
    parent = key_file.parent
    parent.mkdir(parents=True, exist_ok=True)
    os.chmod(parent, 0o700)

    raw = getpass.getpass("Enter OpenAI API key (hidden, never echoed): ").strip()
    if not raw or "\n" in raw or "\r" in raw or any(ord(c) < 33 or ord(c) > 126 for c in raw):
        print("Error: expected a single-line non-empty ASCII API key.", file=sys.stderr)
        sys.exit(1)

    tmp = key_file.with_suffix(".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="ascii") as f:
            f.write(raw + "\n")
    except Exception:
        if tmp.exists():
            tmp.unlink()
        raise
    os.chmod(tmp, 0o600)
    os.replace(tmp, key_file)
    os.chmod(key_file, 0o600)
    st = key_file.stat()
    print(f"Staged key at {key_file} (mode={oct(st.st_mode & 0o777)}, bytes={st.st_size}; contents hidden).")


if __name__ == "__main__":
    main()
