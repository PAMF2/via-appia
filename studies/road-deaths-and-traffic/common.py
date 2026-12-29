"""Download helper. Files are kept in ./data."""
from http.client import HTTPException
import json
from pathlib import Path
import tempfile
import time
import urllib.request
import zipfile

DATA = Path(__file__).parent / "data"


def fetch(name, url):
    DATA.mkdir(exist_ok=True)
    path = DATA / name
    if path.exists():
        return path

    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (first check; Tokens4Humanity)"})
    # An interrupted transfer must not look like a completed download on the next run.
    with tempfile.TemporaryDirectory(dir=DATA) as temp:
        incoming = Path(temp) / name
        try:
            with urllib.request.urlopen(request, timeout=600) as answer, incoming.open("wb") as out:
                size = answer.headers.get("Content-Length")
                while block := answer.read(1 << 20):
                    out.write(block)
                if size is not None and out.tell() != int(size):
                    raise ValueError("Incomplete download")
            if path.suffix in {".zip", ".xlsx"} and not zipfile.is_zipfile(incoming):
                raise ValueError("Expected a ZIP archive or Excel workbook")
            if path.suffix == ".json":
                json.loads(incoming.read_text(encoding="utf-8"))
        except (OSError, HTTPException, ValueError) as exc:
            raise OSError(f"Could not fetch {name} from {url}. Retry or place the source file at {path}.") from exc
        incoming.replace(path)
    time.sleep(3)
    return path
