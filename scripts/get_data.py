"""Download the VERDICT-SV videos into data/ and check them against the labels (idempotent).

    python scripts/get_data.py                        # download from Google Drive, extract, verify
    python scripts/get_data.py --zip VERDICT-SV_videos.zip   # use a zip you already downloaded
    python scripts/get_data.py --verify-only          # only check the videos already in data/

The zip holds the 61 clips of configs/datasets/streetview.yaml (H.264 re-encode of the
original AVI, same resolution and frame count, no audio):

    data/streetview_subset/videos/MOVI*.mp4        45 clips with in-scope signs
    data/streetview_nosign/nosign_clips/MOVI*.mp4  16 clips without, kept for chain continuity

Verification checks every file against data/streetview_videos.sha256, then reads fps and
frame count of each clip (OpenCV) and builds the chain index the scorer uses, so a missing
or truncated clip fails here rather than in an experiment. The labels are already in git
(labels/streetview_v3/annotations/). Downloading needs `pip install gdown`.
"""
from __future__ import annotations

import argparse
import hashlib
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from verdict.utils.config import project_paths  # noqa: E402

DRIVE_ID = "1-1Sk1WxJRUDF76F7WyKS9q_2bxMMA8pc"  # Google Drive file ID of VERDICT-SV_videos.zip
SHA_FILE = ROOT / "data" / "streetview_videos.sha256"
CONFIG = ROOT / "configs" / "datasets" / "streetview.yaml"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def expected() -> dict[str, str]:
    """relative path -> sha256, from the checksum file."""
    out = {}
    for line in SHA_FILE.read_text(encoding="utf-8").splitlines():
        if line.strip():
            digest, rel = line.split(maxsplit=1)
            out[rel.strip()] = digest
    return out


def download(file_id: str, dest: Path) -> Path:
    if file_id.startswith("TODO"):
        sys.exit("No Drive file ID yet: pass --id <file id>, or download the zip by hand and pass --zip.")
    try:
        import gdown
    except ImportError:
        sys.exit("pip install gdown  (or download the zip by hand and pass --zip)")
    dest.parent.mkdir(parents=True, exist_ok=True)
    gdown.download(id=file_id, output=str(dest), quiet=False, resume=True)
    return dest


def extract(zip_path: Path, data: Path, want: dict[str, str]) -> None:
    with zipfile.ZipFile(zip_path) as z:
        names = set(z.namelist())
        missing = sorted(set(want) - names)
        if missing:
            sys.exit(f"{zip_path} lacks {len(missing)} clips, e.g. {missing[:3]}")
        for rel in sorted(want):
            out = data / rel
            if out.exists() and out.stat().st_size == z.getinfo(rel).file_size:
                continue
            print("extract", rel)
            z.extract(rel, data)


def verify(data: Path, want: dict[str, str]) -> bool:
    bad = []
    for rel, digest in sorted(want.items()):
        p = data / rel
        if not p.exists():
            bad.append(f"missing  {rel}")
        elif sha256(p) != digest:
            bad.append(f"checksum {rel}")
    for b in bad:
        print(b)
    if bad:
        return False
    print(f"{len(want)} videos match {SHA_FILE.name}")

    from verdict.eval.streetview import build_index, load_config, probe_videos
    cfg = load_config(str(CONFIG))
    meta = probe_videos(cfg, root=str(data.parent))
    index, chains = build_index(cfg, meta)
    for chain, seconds in chains.items():
        print(f"{chain}: {sum(1 for c in index.values() if c.chain == chain)} clips, {seconds / 60:.1f} min")
    return True


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--id", default=DRIVE_ID, help="Google Drive file ID of the zip")
    ap.add_argument("--zip", type=Path, help="local zip; skips the download")
    ap.add_argument("--verify-only", action="store_true")
    ap.add_argument("--keep-zip", action="store_true", help="keep the downloaded zip after extraction")
    a = ap.parse_args()

    data = project_paths()["data"]
    want = expected()
    if not a.verify_only:
        zip_path = a.zip or download(a.id, data / "VERDICT-SV_videos.zip")
        extract(zip_path, data, want)
        if a.zip is None and not a.keep_zip:
            zip_path.unlink()
    sys.exit(0 if verify(data, want) else 1)


if __name__ == "__main__":
    main()
