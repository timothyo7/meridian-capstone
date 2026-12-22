"""Check that the Census API key is not in anything Git holds or would commit.

Searches for the exact CENSUS_API_KEY value in:
  - every file Git would commit (tracked, or untracked and not ignored),
    including the staged copy
  - every commit reachable from any ref or reflog: file contents, file names
    and commit messages, plus annotated tag messages

Prints file names and commit or tag IDs only, never the key.
Exit status: 0 not found, 1 found, 2 the check could not run.
"""

import os
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]


def git(*args, stdin=None):
    result = subprocess.run(
        ["git", "-C", str(ROOT), *args], input=stdin, capture_output=True
    )
    if result.returncode != 0:
        print(f"git {args[0]} failed. Check not completed.")
        sys.exit(2)
    return result.stdout


def nul_list(output):
    return [item for item in output.split(b"\0") if item]


def read_objects(ids):
    """Yield (id, type, content) for each Git object ID."""
    if not ids:
        return
    output = git("cat-file", "--batch", stdin=b"".join(i + b"\n" for i in ids))
    position = 0
    for object_id in ids:
        end = output.index(b"\n", position)
        _, kind, size = output[position:end].split()
        start = end + 1
        yield object_id, kind, output[start : start + int(size)]
        position = start + int(size) + 1


def main():
    load_dotenv(ROOT / ".env")
    value = os.getenv("CENSUS_API_KEY")
    if not value:
        print("CENSUS_API_KEY is not set in .env. Check not completed.")
        sys.exit(2)
    key = value.encode()

    def show(name):
        return name.replace(key, b"[KEY]").decode(errors="replace")

    file_hits = set()

    # Files on disk that Git tracks or would add.
    files = set(nul_list(git("ls-files", "-z", "--cached", "--others", "--exclude-standard")))
    for name in files:
        path = ROOT / os.fsdecode(name)
        if path.is_symlink():
            content = os.fsencode(os.readlink(path))
        elif path.is_file():
            content = path.read_bytes()
        else:
            content = b""
        if key in name or key in content:
            file_hits.add(name)

    # Staged copies, which can differ from the files on disk.
    staged = {}
    for entry in nul_list(git("ls-files", "-z", "--stage")):
        meta, name = entry.split(b"\t", 1)
        mode, object_id, _ = meta.split()
        if mode != b"160000":  # skip submodule links
            staged.setdefault(object_id, set()).add(name)
    for object_id, _, content in read_objects(list(staged)):
        if key in content:
            file_hits.update(staged[object_id])

    # History: file contents and names per commit, then commit messages.
    commits = git("rev-list", "--all", "--reflog").split()
    in_commit = {}  # blob ID -> {(commit, file name)}
    history_hits = set()  # (commit or tag ID, file name or description)
    for commit in commits:
        for entry in nul_list(git("ls-tree", "-r", "-z", "--full-tree", commit.decode())):
            meta, name = entry.split(b"\t", 1)
            _, kind, object_id = meta.split()
            if key in name:
                history_hits.add((commit, name))
            if kind == b"blob":
                in_commit.setdefault(object_id, set()).add((commit, name))
    for object_id, _, content in read_objects(list(in_commit)):
        if key in content:
            history_hits.update(in_commit[object_id])
    for commit, _, content in read_objects(commits):
        if key in content:
            history_hits.add((commit, b"(commit message or header)"))

    tags = []
    for line in git("for-each-ref", "--format=%(objecttype) %(objectname)", "refs/tags").splitlines():
        kind, object_id = line.split()
        if kind == b"tag":
            tags.append(object_id)
    for tag, _, content in read_objects(tags):
        if key in content:
            history_hits.add((tag, b"(tag message)"))

    print(f"Searched {len(files)} files and {len(commits)} commits.")
    for name in sorted(file_hits):
        print(f"FOUND in file: {show(name)}")
    for object_id, name in sorted(history_hits):
        print(f"FOUND in history: {object_id.decode()} {show(name)}")
    if file_hits or history_hits:
        sys.exit(1)
    print("Key not found.")


if __name__ == "__main__":
    main()
