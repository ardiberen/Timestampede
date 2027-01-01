"""Lay out the Microsoft Store (MSIX) package from the built app folder. Run by release.yml; packing is done there
with the Windows SDK's makepri and makeappx.

    python .github/scripts/make_msix.py <app folder> <layout folder> <pri folder> --app-version 0.14.0

<layout folder> gets a copy of the app folder plus AppxManifest.xml and Assets\\ (the logos, made from
assets/icon.png). <pri folder> gets only the Assets, for makepri to index (so it doesn't index the whole app).
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import sys
from pathlib import Path
from xml.sax.saxutils import quoteattr

ROOT = Path(__file__).resolve().parents[2]
ICON = ROOT / "assets" / "icon.png"
ICON_SMALL = ROOT / "assets" / "icon-small.png"  # the simpler drawing, for 32 px and below
SMALL_MAX = 32
EXE = "Timestampede.exe"
DISPLAY_NAME = "Timestampede"
DESCRIPTION = "Makes timestamp lists for long YouTube streams, like call-in and debate shows."

# The app's Store identity, from Partner Center (Product management -> Product identity). Not secret: it's in every
# installed copy's manifest. It must match Partner Center exactly, or the upload is refused.
IDENTITY_NAME = "Ardiberen.Timestampede"
IDENTITY_PUBLISHER = "CN=D52EE124-07B4-48F9-89A1-F7A04FD1FF8D"
PUBLISHER_DISPLAY_NAME = "Ardiberen"
MIN_WINDOWS, MAX_TESTED = "10.0.17763.0", "10.0.26100.0"

# logo name -> (width, height, share of the height the icon fills, scales to make)
LOGOS = {
    "Square150x150Logo": (150, 150, 0.66, (100, 125, 150, 200)),
    "Wide310x150Logo": (310, 150, 0.66, (100, 125, 150, 200)),
    "Square44x44Logo": (44, 44, 0.84, (100, 125, 150, 200, 400)),
    "StoreLogo": (50, 50, 1.0, (100, 125, 150, 200, 400)),
}
# taskbar, Start and title-bar sizes of Square44x44Logo; "unplated" ones are drawn without a colored plate
TARGET_SIZES = (16, 20, 24, 30, 32, 36, 40, 48, 60, 64, 72, 80, 96, 256)

NAME_RE = re.compile(r"^[A-Za-z0-9.-]{3,50}$")


def msix_version(app_version: str) -> str:
    """0.x.y (version.py) -> 1.x.y.0. The Store wants the last part 0; the 1 in front keeps every Store version
    above the 0.x.y of the GitHub zips."""
    parts = app_version.strip().split(".")
    if len(parts) != 3 or not all(p.isdigit() for p in parts):
        raise ValueError(f"version.py's version should look like 0.13.0, not {app_version!r}")
    major, minor, patch = (int(p) for p in parts)
    if major != 0:
        raise ValueError(f"version {app_version} no longer starts with 0: decide how it maps to the Store's 1.x.y.0 "
                         "numbering (Store versions may never go down) and update msix_version()")
    if minor > 65535 or patch > 65535:
        raise ValueError(f"version {app_version} has a part over 65535, which MSIX doesn't allow")
    return f"1.{minor}.{patch}.0"


def check_identity(name: str, publisher: str, publisher_name: str) -> list[str]:
    problems = []
    if not NAME_RE.match(name or ""):
        problems.append(f"Identity Name {name!r} must be 3-50 letters, digits, dots or dashes")
    if not (publisher or "").startswith("CN="):
        problems.append(f"Identity Publisher {publisher!r} must start with CN=")
    if not (publisher_name or "").strip():
        problems.append("Publisher display name is empty")
    return problems


def manifest(version: str, name: str, publisher: str, publisher_name: str) -> str:
    a = quoteattr
    return f"""<?xml version="1.0" encoding="utf-8"?>
<Package xmlns="http://schemas.microsoft.com/appx/manifest/foundation/windows10"
         xmlns:uap="http://schemas.microsoft.com/appx/manifest/uap/windows10"
         xmlns:rescap="http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities"
         IgnorableNamespaces="uap rescap">
  <Identity Name={a(name)} Publisher={a(publisher)} Version={a(version)} ProcessorArchitecture="x64" />
  <Properties>
    <DisplayName>{DISPLAY_NAME}</DisplayName>
    <PublisherDisplayName>{_text(publisher_name)}</PublisherDisplayName>
    <Logo>Assets\\StoreLogo.png</Logo>
  </Properties>
  <Dependencies>
    <TargetDeviceFamily Name="Windows.Desktop" MinVersion="{MIN_WINDOWS}" MaxVersionTested="{MAX_TESTED}" />
  </Dependencies>
  <Resources>
    <Resource Language="en-us" />
  </Resources>
  <Applications>
    <Application Id="Timestampede" Executable="{EXE}" EntryPoint="Windows.FullTrustApplication">
      <uap:VisualElements DisplayName="{DISPLAY_NAME}" Description={a(DESCRIPTION)} BackgroundColor="transparent"
                          Square150x150Logo="Assets\\Square150x150Logo.png"
                          Square44x44Logo="Assets\\Square44x44Logo.png">
        <uap:DefaultTile Wide310x150Logo="Assets\\Wide310x150Logo.png" />
      </uap:VisualElements>
    </Application>
  </Applications>
  <Capabilities>
    <Capability Name="internetClient" />
    <rescap:Capability Name="runFullTrust" />
  </Capabilities>
</Package>
"""


def _text(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _tile(icon, width: int, height: int, share: float):
    from PIL import Image

    canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    side = max(1, round(min(width, height) * share))
    canvas.alpha_composite(icon.resize((side, side), Image.LANCZOS), ((width - side) // 2, (height - side) // 2))
    return canvas


def make_logos(out: Path) -> list[str]:
    """Writes the logos into `out` (the Assets folder); returns their file names."""
    from PIL import Image

    out.mkdir(parents=True, exist_ok=True)
    icon = Image.open(ICON).convert("RGBA")
    small_icon = Image.open(ICON_SMALL).convert("RGBA")
    names = []

    def save(img, name):
        img.save(out / name)
        names.append(name)

    for logo, (w, h, share, scales) in LOGOS.items():
        save(_tile(icon, w, h, share), f"{logo}.png")  # unqualified file: the fallback
        for s in scales:
            save(_tile(icon, round(w * s / 100), round(h * s / 100), share), f"{logo}.scale-{s}.png")
    for size in TARGET_SIZES:
        src = small_icon if size <= SMALL_MAX else icon
        save(_tile(src, size, size, LOGOS["Square44x44Logo"][2]), f"Square44x44Logo.targetsize-{size}.png")
        for alt in ("unplated", "lightunplated"):
            save(_tile(src, size, size, 1.0), f"Square44x44Logo.targetsize-{size}_altform-{alt}.png")
    return names


def build(app: Path, layout: Path, pri: Path, version: str, name: str, publisher: str, publisher_name: str) -> None:
    if not (app / EXE).is_file():
        raise SystemExit(f"{app / EXE} not found: build the app first")
    for d in (layout, pri):
        if d.exists():
            shutil.rmtree(d)
    shutil.copytree(app, layout)
    make_logos(layout / "Assets")
    shutil.copytree(layout / "Assets", pri / "Assets")
    (layout / "AppxManifest.xml").write_text(manifest(version, name, publisher, publisher_name), encoding="utf-8")


def main(argv: list[str]) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("app", type=Path)
    ap.add_argument("layout", type=Path)
    ap.add_argument("pri", type=Path)
    ap.add_argument("--app-version", required=True)
    args = ap.parse_args(argv)

    name, publisher, publisher_name = IDENTITY_NAME, IDENTITY_PUBLISHER, PUBLISHER_DISPLAY_NAME
    problems = check_identity(name, publisher, publisher_name)
    if problems:
        raise SystemExit("\n".join(problems))
    version = msix_version(args.app_version)
    build(args.app, args.layout, args.pri, version, name, publisher, publisher_name)
    summary = f"version {version}, identity {name}, publisher {publisher}"
    print(f"MSIX layout ready: {args.layout} ({summary})")
    if os.environ.get("GITHUB_ENV"):  # for the packing step in release.yml
        with open(os.environ["GITHUB_ENV"], "a", encoding="utf-8") as fh:
            fh.write(f"MSIX_VERSION={version}\nMSIX_IDENTITY_SUMMARY={summary}\n")


if __name__ == "__main__":
    main(sys.argv[1:])
