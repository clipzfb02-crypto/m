"""Check a copy of the Pine Script v6 documentation mirrors against the snapshot the KB cites (CR-7 / X14).

Why. KB documents and agent 09 cite the Pine v6 manual by `path:line` in two third-party markdown mirrors that sat in
the session scratchpad ($SP/docsrc/), not in the repository. The mirror text is TradingView's documentation, so it is
not copied here. This script and pine_docs_mirror_manifest.txt (same folder) record exactly which snapshot was read:
repository URL, commit, and the git blob SHA-1 of every file. Anyone holding a copy (a git clone, a zip download or
the old scratchpad) can check which files are byte-identical to the cited snapshot, so a `path:line` citation into a
matching file still resolves to the same text.

Snapshots (read 2026-11 to 2026-12; manifest written 2026-12-17 from the scratchpad clones, working trees clean):
  J  github.com/jabez4jc/pinescriptv6       commit 9f3fc6065b737a90da7ecb63b0653af91aa15988 (2026-11-10)
  M  github.com/mmmy/pine-script-doc-v6     commit 57c7376cdf6dfcb691a7e233caf20acdf9fb2e23 (2025-10-16)
M is still the public HEAD, so `git clone https://github.com/mmmy/pine-script-doc-v6 && git -C pine-script-doc-v6
checkout 57c7376cdf6dfcb691a7e233caf20acdf9fb2e23` regenerates it exactly. J's public history was replaced by a single
commit 3998987812424737e0733df8effc7299acde2f06 (2026-12-10, "Initial commit"); 9f3fc60 can no longer be fetched.
`git clone https://github.com/jabez4jc/pinescriptv6` gives 118 of the snapshot's 134 files byte-identical; the
manifest marks the 16 that differ, and its header lists the cited line ranges they affect.

Run:  python3 -I pine_docs_mirror_check.py J_DIR M_DIR      (either may be "-" to skip it)
Output: per mirror, files matching / differing / missing against the manifest, and the differing paths.
"""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MANIFEST = os.path.join(HERE, "pine_docs_mirror_manifest.txt")


def blob_sha1(path):
    """git's blob id: SHA-1 of b'blob <size>\\0' + content (what `git hash-object` prints)."""
    data = open(path, "rb").read()
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def load_manifest():
    files = {"J": {}, "M": {}}
    for line in open(MANIFEST, encoding="utf-8"):
        if not line.strip() or line.startswith("#"):
            continue
        mirror, sha, path = line.rstrip("\n").split("  ", 2)[:3]
        files[mirror][path.split("  ")[0]] = sha
    return files


def check(tag, root, expected):
    same, diff, missing = [], [], []
    for path, sha in sorted(expected.items()):
        p = os.path.join(root, path)
        if not os.path.isfile(p):
            missing.append(path)
        elif blob_sha1(p) == sha:
            same.append(path)
        else:
            diff.append(path)
    print(f"{tag} {os.path.basename(os.path.normpath(root))}: {len(expected)} manifest files; "
          f"identical {len(same)}, different {len(diff)}, missing {len(missing)}")
    for path in diff:
        print(f"  different: {path}")
    for path in missing:
        print(f"  missing:   {path}")


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    files = load_manifest()
    for tag, root in zip(("J", "M"), sys.argv[1:]):
        if root != "-":
            check(tag, root, files[tag])


if __name__ == "__main__":
    main()
