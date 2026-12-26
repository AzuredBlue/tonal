#!/usr/bin/env python3
"""Material icons in the color of the wallpaper, on top of the icons in use now, such as Papirus.

Makes one small icon theme that draws folders, files, drives, messages and power buttons. It takes everything else from
those icons, which stay as they are. KDE colors them itself, so nothing has to run when the wallpaper changes.
"""
import argparse
import configparser
import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

# The symbols are Google's Material icons (Apache-2.0), on a 24px grid.
SYMBOLS = {
    # The last two are Dolphin, in the taskbar and the menu.
    "folder inode-directory folder-open org.kde.dolphin system-file-manager": "",
    "folder-documents": "M14 2H6c-1.1 0-1.99.9-1.99 2L4 20c0 1.1.89 2 1.99 2H18c1.1 0 2-.9 2-2V8l-6-6zm2 16H8v-2h8v2zm0-4H8v-2h8v2zm-3-5V3.5L18.5 9H13z",
    "folder-download folder-downloads": "M19 9h-4V3H9v6H5l7 7 7-7zM5 18v2h14v-2H5z",
    "folder-music folder-sound": "M12 3v10.55c-.59-.34-1.27-.55-2-.55-2.21 0-4 1.79-4 4s1.79 4 4 4 4-1.79 4-4V7h4V3h-6z",
    "folder-pictures folder-picture folder-images folder-image": "M21 19V5c0-1.1-.9-2-2-2H5c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2zM8.5 13.5l2.5 3.01L14.5 12l4.5 6H5l3.5-4.5z",
    "folder-videos folder-video": "M17 10.5V7c0-.55-.45-1-1-1H4c-.55 0-1 .45-1 1v10c0 .55.45 1 1 1h12c.55 0 1-.45 1-1v-3.5l4 4v-11l-4 4z",
    "user-home folder-home": "M10 20v-6h4v6h5v-8h3L12 3 2 12h3v8z",
    "user-desktop folder-desktop": "M21 2H3c-1.1 0-2 .9-2 2v12c0 1.1.9 2 2 2h7v2H8v2h8v-2h-2v-2h7c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2zm0 14H3V4h18v12z",
    "folder-publicshare folder-public": "M16 11c1.66 0 2.99-1.34 2.99-3S17.66 5 16 5c-1.66 0-3 1.34-3 3s1.34 3 3 3zm-8 0c1.66 0 2.99-1.34 2.99-3S9.66 5 8 5C6.34 5 5 6.34 5 8s1.34 3 3 3zm0 2c-2.33 0-7 1.17-7 3.5V19h14v-2.5c0-2.33-4.67-3.5-7-3.5zm8 0c-.29 0-.62.02-.97.05 1.16.84 1.97 1.97 1.97 3.45V19h6v-2.5c0-2.33-4.67-3.5-7-3.5z",
    "folder-templates": "M11.99 18.54l-7.37-5.73L3 14.07l9 7 9-7-1.63-1.27-7.38 5.74zM12 16l7.36-5.73L21 9l-9-7-9 7 1.63 1.27L12 16z",
    "folder-projects folder-development folder-script": "M9.4 16.6L4.8 12l4.6-4.6L8 6l-6 6 6 6 1.4-1.4zm5.2 0l4.6-4.6-4.6-4.6L16 6l6 6-6 6-1.4-1.4z",
    "folder-favorites": "M12 17.27L18.18 21l-1.64-7.03L22 9.24l-7.19-.61L12 2 9.19 8.63 2 9.24l5.46 4.73L5.82 21z",
}

# The other icons use Material Symbols, the files in material/symbols.
# The buttons of the logout and lock screens, each on a shape of its own: number of waves, their depth and symbol.
POWER = {
    "system-shutdown system-shutdown-update": (12, 0.12, "power_settings_new"),
    "system-reboot system-reboot-update": (9, 0.14, "restart_alt"),
    "system-suspend system-suspend-uninhibited": (4, 0.22, "bedtime"),
    "system-suspend-inhibited": (4, 0.22, "bedtime_off"),
    "system-suspend-hibernate system-hibernate": (6, 0.16, "mode_cool"),
    "system-log-out": (5, 0.14, "logout"),
    "system-lock-screen": (7, 0.14, "lock"),
    "system-switch-user": (8, 0.14, "group"),
    "dialog-cancel": (0, 0, "close"),
}
# The signs in message boxes: number of waves, their depth, large and small symbol, and color.
MESSAGES = {
    "dialog-information": (0, 0, "info_i", "info", "Accent"),
    "dialog-question": (8, 0.14, "question_mark", "question_mark", "Accent"),
    "dialog-warning": (3, 0.2, "priority_high", "warning", "NeutralText"),
    "dialog-error": (12, 0.12, "priority_high", "error", "NegativeText"),
}
# File types by the group that the system puts them in, and what else goes on the same tile.
FILES = {
    "text-x-generic text-x-generic-template": "notes",
    "x-office-document": "article",
    "x-office-spreadsheet application-vnd.sqlite3": "table_chart",
    "x-office-presentation": "slideshow",
    "x-office-calendar": "calendar_month",
    "x-office-address-book": "contacts",
    "application-pdf": "picture_as_pdf",
    "image-x-generic": "image",
    "audio-x-generic": "music_note",
    "video-x-generic": "movie",
    "font-x-generic": "font_download",
    "package-x-generic application-vnd.android.package-archive": "folder_zip",
    "application-x-executable": "deployed_code",
    "text-x-script": "code",
    "text-html": "html",
    "media-optical": "album",
    "application-octet-stream application-x-zerosize application-x-trash": "draft",
}
# The system names no group for most code. Nearly all text/x-... types are code, except these.
PROSE = "authors changelog copying credits install log markdown microdvd mpsub nfo readme ssa subviewer tex texinfo"
CODE = "application-json application-xml application-yaml application-toml text-xml text-css text-javascript text-rust"
# KDE also uses these for longer names that are missing here, such as "drive-harddisk-usb". So no "phone", which would
# replace "phone-battery-low".
DRIVES = {
    "drive-harddisk drive-harddisk-root drive-partition": "hard_drive",
    "drive-removable-media drive-removable-media-usb drive-removable-media-usb-pendrive": "usb",
    "drive-optical media-optical media-optical-audio media-optical-data media-optical-dvd media-optical-video": "album",
    "network-workgroup network-server": "lan",
    "user-trash user-trash-full": "delete",
}
PARTS = ("folders", "power", "files", "drives", "messages")
# The colors that Dolphin offers for a folder. KDE would show the plain folder for any "folder-..." missing here.
COLORS = {
    "red": "#e5584f", "orange": "#ee8a3a", "yellow": "#e3b92f", "green": "#58ab5c", "cyan": "#35b0b8", "blue": "#4f8fea",
    "violet": "#9a6be0", "magenta": "#d95fa8", "brown": "#a5795c", "grey": "#8d9199", "black": "#4a4d55",
}

# Some of the text color sets the folders apart from the tile of a selected file: darker than the accent in dark
# mode and lighter in light mode.
# KDE replaces this style sheet with the color scheme. Other programs, such as GTK apps, use the colors written here.
SVG = """<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64">
 <style id="current-color-scheme" type="text/css">.ColorScheme-Accent{{color:#8f7fd6}}.ColorScheme-HighlightedText{{color:#1f1540}}</style>
 <path class="ColorScheme-Accent" fill="currentColor" d="{back}"/>
 <path class="ColorScheme-HighlightedText" fill="currentColor" fill-opacity="0.35" d="{back}"/>
 <path fill-opacity="0.3" d="{back}"/>
 <rect class="ColorScheme-Accent" fill="currentColor" x="4" y="20" width="56" height="36" rx="8"/>
 <rect class="ColorScheme-HighlightedText" fill="currentColor" fill-opacity="0.35" x="4" y="20" width="56" height="36" rx="8"/>
 <path class="ColorScheme-HighlightedText" fill="currentColor" transform="{place}" d="{symbol}"/>
</svg>
"""
STYLE = (
    '<style id="current-color-scheme" type="text/css">.ColorScheme-Accent{color:#8f7fd6}.ColorScheme-HighlightedText{color:#1f1540}'
    ".ColorScheme-Background{color:#ffffff}.ColorScheme-Text{color:#808080}.ColorScheme-NeutralText{color:#c26a1c}.ColorScheme-NegativeText{color:#d0405a}</style>"
)
# The panel's "Peek at Desktop" button. Without it, KDE would show the desktop folder there.
SYMBOLIC = """<svg xmlns="http://www.w3.org/2000/svg" width="22" height="22" viewBox="-4 -4 32 32">
 <style id="current-color-scheme" type="text/css">.ColorScheme-Text{{color:#808080}}</style>
 <path class="ColorScheme-Text" fill="currentColor" d="{symbol}"/>
</svg>
"""
PLACES = {"places": "translate(21.2 27.2) scale(0.9)", "small": "translate(16.4 22.4) scale(1.3)"}  # bigger symbols in small icons
BACK = "M12 8H23C25 8 26.6 8.8 28 10.2L31.8 14H52A8 8 0 0 1 60 22V40H4V16A8 8 0 0 1 12 8Z"

HERE = Path(__file__).resolve().parent
theme = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "icons/kde-expressive"


def wavy(waves, depth):
    """A circle of 60 with a soft wave around it, as path data."""
    points = []
    for i in range(180):
        angle = 2 * math.pi * i / 180
        radius = 30 * (1 - depth / 2 + depth / 2 * math.cos(waves * angle))
        points.append(f"{32 + radius * math.sin(angle):.2f} {32 - radius * math.cos(angle):.2f}")
    return "M" + "L".join(points) + "Z"


def symbol(name, color, size, middle):
    """One of Google's symbols, a little bolder than they draw it."""
    path = re.search(r' d="([^"]+)"', (HERE / f"material/symbols/{name}.svg").read_text())[1]
    return (f'<path class="ColorScheme-{color}" fill="currentColor" stroke="currentColor" stroke-width="24" stroke-linejoin="round" '
            f'transform="translate({middle - size / 2:g} {middle + size / 2:g}) scale({size / 960:.5f})" d="{path}"/>')


def picture(size, *parts):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}">\n {STYLE}\n {"".join(parts)}\n</svg>\n'


def line(name, color="Text"):
    """The small icon in menus, lists and sidebars: only the symbol."""
    return picture(22, symbol(name, color, 20, 11))


def shape(path, name, color, on):
    return picture(64, f'<path class="ColorScheme-{color}" fill="currentColor" d="{path}"/>', symbol(name, on, 34, 32))


def tile(name):
    """A pale tile with the symbol in the strong color. Solid, so that the symbol also shows on the tile of a selected file."""
    layers = (f'<rect class="ColorScheme-{color}" fill="currentColor" fill-opacity="{strength}" x="6" y="6" width="52" height="52" rx="14"/>'
              for color, strength in (("Background", 1), ("Accent", 0.24)))
    return picture(64, *layers, symbol(name, "Accent", 34, 32))


def file_types():
    """Every file type that the system knows, with the symbol of its group.

    Each needs a file of its own, because KDE prefers the exact type from the icons underneath to a group from here.
    """
    groups = {name: sign for names, sign in FILES.items() for name in names.split()}
    types = dict(groups)
    folders = [theme.parents[1], *map(Path, (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":"))]
    for folder in reversed(folders):  # the user's own last, so that they win
        known, chosen = folder / "mime/types", folder / "mime/generic-icons"
        if known.exists():
            for kind in known.read_text().split():
                if (group := kind.split("/")[0] + "-x-generic") in groups:
                    code = kind.startswith("text/x-") and kind.removeprefix("text/x-") not in PROSE.split()
                    types.setdefault(kind.replace("/", "-"), "code" if code else groups[group])
        if chosen.exists():
            for entry in chosen.read_text().split():
                kind, _, group = entry.partition(":")
                if group in groups:
                    types[kind.replace("/", "-")] = groups[group]
    types |= dict.fromkeys(CODE.split(), "code") | groups
    # Without its own "audio-volume-high", KDE takes "audio-x-generic" from here before it looks for the speaker in the
    # icons underneath. The same goes for video, image and text, so those four cannot be here.
    return {name: sign for name, sign in types.items() if name not in ("audio-x-generic", "video-x-generic", "image-x-generic", "text-x-generic")}


def installed():
    """The icon themes to choose from. Themes that only hold a cursor name no folders."""
    data = [str(theme.parents[1]), *(os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":")]
    found = {}
    for folder in [Path.home() / ".icons", *(Path(place) / "icons" for place in data)]:
        for index in folder.glob("*/index.theme"):
            if re.search(r"^Directories\s*=\s*\S", index.read_text(errors="replace"), re.MULTILINE):
                found.setdefault(index.parent.name, index)
    return sorted(set(found) - {theme.name, "hicolor"}, key=str.lower)


def in_use():
    return subprocess.run(["kreadconfig6", "--group", "Icons", "--key", "Theme", "--default", "breeze"],
                          check=True, stdout=subprocess.PIPE, text=True).stdout.strip()


def base():
    """The icons to build on: those in use now, or the ones from last time when that is KDE Expressive itself."""
    name = in_use()
    if name != "kde-expressive":
        return name
    index = configparser.ConfigParser()
    index.read(theme / "index.theme")
    return index["Icon Theme"]["Inherits"].split(",")[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("icons", nargs="?", help="the icon theme for everything else, such as Papirus-Dark. Default: the one in use")
    parser.add_argument("--list", action="store_true", help="show the icon themes to choose from")
    parser.add_argument("--only", nargs="+", choices=PARTS, default=PARTS, help="draw only these, and leave the rest to the icons underneath")
    args = parser.parse_args()
    if args.list:
        return print("\n".join(installed()))
    if args.icons and args.icons not in installed():
        parser.error(f"no icon theme called {args.icons}. Choose one of: {', '.join(installed())}")
    inherits = args.icons or base()
    # Some themes, such as Adwaita, lack icons that KDE needs. KDE only looks in Breeze by itself for the theme in use.
    underneath = ",".join(dict.fromkeys([inherits, "breeze", "hicolor"]))
    small, large = {}, {}
    if "folders" in args.only:
        for icons, place in (small, PLACES["small"]), (large, PLACES["places"]):
            for names, sign in SYMBOLS.items():
                icons |= dict.fromkeys(names.split(), SVG.format(back=BACK, place=place, symbol=sign))
            icons["user-desktop-symbolic"] = SYMBOLIC.format(symbol=SYMBOLS["user-desktop folder-desktop"])
            plain = SVG.format(back=BACK, place=place, symbol="")
            icons |= {f"folder-{name}": plain.replace("currentColor", color) for name, color in COLORS.items()}
    if "power" in args.only:
        for names, (waves, depth, sign) in POWER.items():
            for name in names.split():
                large[name] = shape(wavy(waves, depth), sign, "Accent", "HighlightedText")
                small[name] = small[f"{name}-symbolic"] = large[f"{name}-symbolic"] = line(sign)
    if "messages" in args.only:
        for name, (waves, depth, sign, small_sign, color) in MESSAGES.items():
            large[name] = shape(wavy(waves, depth), sign, color, "Background")
            small[name] = line(small_sign, color)
            small[f"{name}-symbolic"] = large[f"{name}-symbolic"] = line(small_sign)
    if "files" in args.only:
        for name, sign in file_types().items():
            large[name], small[name] = tile(sign), line(sign, "Accent")
    if "drives" in args.only:
        for names, sign in DRIVES.items():
            for name in names.split():
                large[name] = tile(sign)
                small[name] = small[f"{name}-symbolic"] = large[f"{name}-symbolic"] = line(sign)
    for folder, icons in ("small", small), ("places", large):
        shutil.rmtree(theme / folder, ignore_errors=True)  # what an earlier run made
        (theme / folder).mkdir(parents=True)
        for name, content in icons.items():
            (theme / folder / f"{name}.svg").write_text(content)
    (theme / "index.theme").write_text(f"""[Icon Theme]
Name=Expressive
Comment=Material icons in the color of the wallpaper, on top of {inherits}
Inherits={underneath}
FollowsColorScheme=true
Directories=small,places

[small]
Context=Places
Size=22
MinSize=16
MaxSize=24
Type=Scalable

[places]
Context=Places
Size=64
MinSize=25
MaxSize=512
Type=Scalable
""")
    changer = next((path for path in Path("/usr").glob("lib*/**/plasma-changeicons")), None)
    # Open apps keep the old pictures of a theme that is already active, so go through the icons underneath.
    steps = [inherits, theme.name] if in_use() == theme.name else [theme.name]
    if not changer or any(subprocess.run([changer, name]).returncode for name in steps):
        return print("Made the icons. Choose Expressive in System Settings, under Icons.", file=sys.stderr)
    print(f"The Material icons now follow the wallpaper. All other icons still come from {inherits}.")


if __name__ == "__main__":
    main()
