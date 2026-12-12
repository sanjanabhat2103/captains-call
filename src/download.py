"""Downloads and extracts Cricsheet men's T20 data for configured leagues, validates ZIPs and generates a download manifest."""

import argparse
import json
import shutil
import sys
import urllib.request
import zipfile
from datetime import datetime, timezone

from config import LEAGUES, RAW_DIR, ZIP_DIR, url_for

CHUNK = 1024 * 256


def download(url: str, dest) -> None:
    """Downloads url to dest, displaying progress."""
    tmp = dest.with_suffix(".part")
    req = urllib.request.Request(url, headers={"User-Agent": "captains-call/0.1"})
    with urllib.request.urlopen(req, timeout=60) as resp, open(tmp, "wb") as f:
        total = int(resp.headers.get("Content-Length", 0))
        done = 0
        while chunk := resp.read(CHUNK):
            f.write(chunk)
            done += len(chunk)
            if total:
                print(f"\r    {done / 1e6:6.1f} / {total / 1e6:.1f} MB", end="", flush=True)
    print()
    tmp.replace(dest)


def extract(zip_path, out_dir) -> int:
    """Checks the zip, unzips it fresh and returns the number of match files."""
    with zipfile.ZipFile(zip_path) as zf:
        bad = zf.testzip()
        if bad is not None:
            raise zipfile.BadZipFile(f"corrupted file inside zip: {bad}")
        if out_dir.exists():
            shutil.rmtree(out_dir)
        zf.extractall(out_dir)
    return sum(1 for _ in out_dir.glob("*.json"))


def main() -> None:
    parser = argparse.ArgumentParser(description="Download Cricsheet T20 data.")
    parser.add_argument("leagues", nargs="*", help="league codes (default: all)")
    parser.add_argument("--force", action="store_true", help="re-download existing zips")
    args = parser.parse_args()

    codes = args.leagues or list(LEAGUES)
    unknown = [c for c in codes if c not in LEAGUES]
    if unknown:
        sys.exit(f"Unknown league code(s): {unknown}. Known: {list(LEAGUES)}")

    ZIP_DIR.mkdir(parents=True, exist_ok=True)
    manifest_path = RAW_DIR / "manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}

    failed = []
    for code in codes:
        name, _ = LEAGUES[code]
        zip_path = ZIP_DIR / f"{code}.zip"
        print(f"[{code}] {name}")
        try:
            if zip_path.exists() and not args.force:
                print("    zip already downloaded, skipping (use --force to refresh)")
            else:
                download(url_for(code), zip_path)
            n = extract(zip_path, RAW_DIR / code)
            print(f"    {n} matches")
            manifest[code] = {
                "name": name,
                "url": url_for(code),
                "matches": n,
                "downloaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            }
        except Exception as e:
            print(f"    FAILED: {e}")
            failed.append(code)

    manifest_path.write_text(json.dumps(manifest, indent=2))

    total = sum(v["matches"] for v in manifest.values())
    print(f"\nDone. {total} matches across {len(manifest)} leagues.")
    print(f"Manifest: {manifest_path}")
    if failed:
        print(f"Failed: {failed}. Re-run with just those codes to retry.")
        sys.exit(1)


if __name__ == "__main__":
    main()