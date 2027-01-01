"""Is this copy running as a Microsoft Store (MSIX) package, and where does it keep its files then?

The Store build is the same exe as the GitHub zip, put in an MSIX package. Windows gives a packaged app an identity
(its package family name), which is how the app tells the two apart at run time: no build flag is needed.

Inside a package, Windows quietly redirects the app's writes to %APPDATA% into a private folder of the package
(%LOCALAPPDATA%\\Packages\\<family name>\\LocalCache\\Roaming). The app itself doesn't notice, but File Explorer and
Notepad run outside the package and would look in the real %APPDATA%, where the files aren't. So a packaged copy
uses that private folder directly (writes inside the package's own folder are never redirected): the paths the app
shows and opens are then the real ones.
"""
from __future__ import annotations

import functools
import os
import sys
from pathlib import Path
from typing import Optional

_ERROR_INSUFFICIENT_BUFFER = 122  # "there is a package; here's the buffer size you need"


@functools.lru_cache(maxsize=1)
def package_family_name() -> Optional[str]:
    """The package family name when running from an MSIX package (the Store build), else None."""
    if not sys.platform.startswith("win"):
        return None
    try:
        import ctypes
        from ctypes import wintypes

        k32 = ctypes.windll.kernel32
        length = wintypes.UINT(0)
        # not packaged: APPMODEL_ERROR_NO_PACKAGE (15700)
        if k32.GetCurrentPackageFamilyName(ctypes.byref(length), None) != _ERROR_INSUFFICIENT_BUFFER:
            return None
        buf = ctypes.create_unicode_buffer(length.value)
        if k32.GetCurrentPackageFamilyName(ctypes.byref(length), buf) != 0:
            return None
        return buf.value or None
    except Exception:  # noqa: BLE001  (old Windows without the API, or no ctypes)
        return None


def is_packaged() -> bool:
    """True in the Microsoft Store build."""
    return package_family_name() is not None


def roaming_dir() -> Optional[Path]:
    """Where a packaged copy's %APPDATA% really is (see the module docstring); None when not packaged."""
    pfn = package_family_name()
    if not pfn:
        return None
    local = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    return Path(local) / "Packages" / pfn / "LocalCache" / "Roaming"
