from __future__ import annotations

import sys
from pathlib import Path


def _load_cli():
    try:
        from chip_p2p.cli import main

        return main
    except ModuleNotFoundError:
        for ancestor in Path(__file__).resolve().parents:
            source = ancestor / "src"
            if (source / "chip_p2p").is_dir():
                sys.path.insert(0, str(source))
                from chip_p2p.cli import main

                return main
        raise SystemExit(
            "chip-p2p Python package is not installed. Install the companion tool with "
            "'python -m pip install -e <chip-p2p-tool>'."
        )


if __name__ == "__main__":
    raise SystemExit(_load_cli()(sys.argv[1:]))
