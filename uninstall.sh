#!/usr/bin/env bash
# Stops KDE Expressive, switches back to the theme from before it and deletes the files that KDE Expressive made.
set -euo pipefail
source "$(dirname "$0")/parts.sh"

# Writes the saved value of a key in kdeglobals, or deletes the key if it had none.
restore() {
    local value
    value=$(previous "$2" "")
    if [[ -n $value ]]; then
        kwriteconfig6 --file kdeglobals --group "$1" --key "$2" "$value"
    else
        kwriteconfig6 --file kdeglobals --group "$1" --key "$2" --delete
    fi
}

for unit in kde-expressive.path kde-expressive.timer; do systemctl --user disable --now $unit 2>/dev/null || true; done
systemctl --user stop kde-expressive.service 2>/dev/null || true
rm -f "$config"/systemd/user/kde-expressive.{path,timer,service}
systemctl --user daemon-reload || true

# Only switch away from the parts that still use KDE Expressive.
scheme=$(kreadconfig6 --group General --key ColorScheme)
if [[ $scheme == ExpressiveDark || $scheme == ExpressiveLight ]]; then
    restore General AccentColor
    restore General accentColorFromWallpaper
    plasma-apply-colorscheme "$(previous ColorScheme "Breeze${scheme#Expressive}")" || by_hand Colors
fi
for key in LookAndFeelPackage DefaultLightLookAndFeel DefaultDarkLookAndFeel; do
    if [[ $(kreadconfig6 --group KDE --key $key) == kde-expressive-* ]]; then restore KDE $key; fi
done
if [[ $(kreadconfig6 --file plasmarc --group Theme --key name) == kde-expressive ]]; then
    plasma-apply-desktoptheme "$(previous name default)" || by_hand "Plasma Style"
fi
if [[ $(kreadconfig6 --group KDE --key unionStyle) == kde-expressive ]]; then
    restore KDE unionStyle
    if [[ $(kreadconfig6 --group KDE --key widgetStyle) == Union ]]; then
        kwriteconfig6 --file kdeglobals --group KDE --key widgetStyle "$(previous widgetStyle Breeze)"
    fi
fi
kwriteconfig6 --file dolphinrc --group ColorEffects:Inactive --key ChangeSelectionColor --delete
titlebar=(--file kwinrc --group org.kde.kdecoration2)
if [[ $(kreadconfig6 "${titlebar[@]}" --key theme) == kwin4_decoration_kde_expressive ]]; then
    kwriteconfig6 "${titlebar[@]}" --key library "$(previous library org.kde.breeze)"
    kwriteconfig6 "${titlebar[@]}" --key theme "$(previous theme Breeze)"
    gdbus call --session --dest org.kde.KWin --object-path /KWin --method org.kde.KWin.reconfigure >/dev/null \
        || by_hand "Window Decorations"
fi
konsole=(--file konsolerc --group "Desktop Entry" --key DefaultProfile)
if [[ $(kreadconfig6 "${konsole[@]}") == Expressive.profile ]]; then
    kwriteconfig6 "${konsole[@]}" --delete
fi
undo_gtk
undo_icons
undo_cursor
undo_splash

profile=$data/konsole/Expressive.profile
if cmp -s "$profile" <(printf '[General]\nName=Expressive\nParent=FALLBACK/\n\n[Appearance]\nColorScheme=Expressive\n'); then
    rm "$profile"
elif [[ -e $profile ]]; then
    sed -i '/^ColorScheme=Expressive$/d' "$profile"
    echo "Kept the Konsole profile that you changed: $profile"
fi

rm -rf "$data/union/styles/kde-expressive" "$data/plasma/desktoptheme/kde-expressive" "$data/kwin/decorations/kwin4_decoration_kde_expressive" \
    "$data/kde-expressive" "$data"/plasma/look-and-feel/kde-expressive-{dark,light}
rm -f "$data"/color-schemes/Expressive{Dark,Light}.colors "$data"/org.kde.syntax-highlighting/themes/kde-expressive-{dark,light}.theme \
    "$data/konsole/Expressive.colorscheme"
echo "Done. Reopen your apps. You can delete this folder now."
