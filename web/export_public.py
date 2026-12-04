"""Export the public Clip Desk site and verified downloads for static hosting."""
from hashlib import sha256
from pathlib import Path

from app import PUBLIC_HEADERS, SOURCE, STATIC, WORKER, downloads, gta6, home, security


def main():
    work = Path(__file__).resolve().parents[1]
    target = work / "public-dist"
    if target.resolve() != target:
        raise SystemExit("The export directory must be inside the checkout.")
    pages = {
        "index.html": home().body,
        "downloads/index.html": downloads().body,
        "gta6/index.html": gta6().body,
        "security/index.html": security().body,
    }
    public = {
        **pages,
        "clipdesk.css": (STATIC / "clipdesk.css").read_bytes(),
        "preview.webp": (STATIC / "preview.webp").read_bytes(),
        "_headers": ("/*\n" + "".join(f"  {name}: {value}\n" for name, value in PUBLIC_HEADERS.items())).encode(),
    }
    for label, asset in (("worker", WORKER), ("source", SOURCE)):
        payload = asset.read_bytes()
        digest = sha256(payload).hexdigest()
        expected = asset.with_suffix(".sha256").read_text(encoding="ascii").split()
        if len(expected) != 2 or expected[0] != digest or expected[1] != asset.name:
            raise SystemExit(f"The verified download is missing or invalid: {asset.name}")
        public[f"downloads/{label}.zip"] = payload
        public[f"downloads/{label}.sha256"] = f"{digest}  {label}.zip\n".encode("ascii")
    if target.exists():
        for item in target.rglob("*"):
            if item.is_symlink() or (item.is_file() and item.relative_to(target).as_posix() not in public):
                raise SystemExit("The export directory contains an unexpected file.")
    for relative, content in public.items():
        file = target / relative
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(content)
    print(f"Exported {len(public)} public files with pinned download checksums.")


if __name__ == "__main__":
    main()
