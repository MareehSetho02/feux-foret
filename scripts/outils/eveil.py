"""Empêche la mise en veille de Windows pendant une tâche longue (SetThreadExecutionState).

    from scripts.outils.eveil import garder_eveille
    with garder_eveille():
        ...  # préparation, recette, captures

    python -m scripts.outils.eveil -- python -m scripts.app.preparer   # n'importe quelle commande

Sans effet hors de Windows. L'écran peut s'éteindre ; seul le système reste éveillé.
"""
from __future__ import annotations

import contextlib
import subprocess
import sys

ES_CONTINUOUS = 0x80000000
ES_SYSTEM_REQUIRED = 0x00000001


@contextlib.contextmanager
def garder_eveille():
    noyau = None
    if sys.platform == "win32":
        import ctypes

        noyau = ctypes.windll.kernel32
        noyau.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)
    try:
        yield
    finally:
        if noyau is not None:
            noyau.SetThreadExecutionState(ES_CONTINUOUS)


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args[:1] == ["--"]:
        args = args[1:]
    if not args:
        print("Usage : python -m scripts.outils.eveil -- <commande>")
        return 2
    with garder_eveille():
        return subprocess.run(args).returncode


if __name__ == "__main__":
    from scripts.config import console_utf8

    console_utf8()
    sys.exit(main())
