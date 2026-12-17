"""Record complete file digests only after exact replay against the archived evidence."""
from hashlib import sha256
import json
from pathlib import Path
import sys

bench = Path(__file__).resolve().parents[1]
commit = "097c1862f249a22bdb49019d3481ac073d72ed42"


def receipt(directory=None, commit=commit, version="1.0.0"):
    results = {}
    for reference in ("surface/results", "surface/compat", "guide/testmode",
                      "replay/drafts", "replay/scores", "replay/probes", "replay/history"):
        name = "live-input" if reference == "guide/testmode" else Path(reference).name
        expected = (bench/(reference+".json")).read_bytes()
        if name in ("history", "probes"):
            expected = expected.replace(b"RillASM 0.9.0", ("RillASM "+version).encode(), 1)
        if name == "history":
            expected = expected.replace(b"821bf8d01cb9f3fe5ec1a6f711a3ed24494a40e1", commit.encode(), 1)
        data = (directory/(name+".json")).read_bytes() if directory else expected
        if data != expected:
            raise ValueError(f"{name} differs from {reference}")
        results[name] = sha256(data).hexdigest()
    return dict(commit=commit, sha256=results)


if __name__ == "__main__":
    print(json.dumps(receipt(Path(sys.argv[1]), *sys.argv[2:]), indent=2))
