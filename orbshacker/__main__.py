"""Entry point for `python -m orbshacker` and `python orbshacker`."""

import sys
from pathlib import Path

if not __package__:
    _root = str(Path(__file__).resolve().parents[1])
    if _root not in sys.path:
        sys.path.insert(0, _root)

if "--timer-mode" in sys.argv:
    from orbshacker.timer import run_timer
    run_timer()
else:
    from orbshacker.main import main
    main()
