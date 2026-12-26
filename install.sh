#!/usr/bin/env bash
# Sets up KDE Expressive: shows a menu of the parts to choose from, switches to it and keeps its colors matched to the wallpaper.
# Run it again to update or to change your choices.
# Usage: ./install.sh [dark|light] [--yes]
#   dark, light   switch to this mode and keep your other choices
#   --yes         ask nothing: use your last choices, or everything except the icons the first time
set -euo pipefail
cd "$(dirname "$0")"

mode= yes=
for argument in "$@"; do
    case $argument in
        dark | light) mode=$argument ;;
        --yes) yes=1 ;;
        *) sed -n '2,6s/^# //p' "$0"; exit 1 ;;
    esac
done

missing=()
for program in python3 matugen node ksvgtopng plasma-apply-colorscheme plasma-apply-cursortheme kwriteconfig6 gdbus busctl; do
    command -v "$program" >/dev/null || missing+=("$program")
done
[[ -d /usr/share/union/styles/breeze ]] || missing+=(union)
compgen -G "/usr/lib*/qt6/plugins/org.kde.kdecoration3/org.kde.kwin.aurorae.so" >/dev/null \
    || compgen -G "/usr/lib/*/qt6/plugins/org.kde.kdecoration3/org.kde.kwin.aurorae.so" >/dev/null || missing+=(aurorae)
if ((${#missing[@]})); then
    echo "Missing: ${missing[*]}. The README lists what to install." >&2
    exit 1
fi
source ./parts.sh

choices=$data/kde-expressive/choices
saved() { kreadconfig6 --file "$choices" --group Choices --key "$1" --default "$2"; }

has_gtk=
if [[ -e /usr/share/themes/adw-gtk3/gtk-3.0/gtk.css ]]; then has_gtk=1; fi
first=1
if [[ -e $choices ]]; then first=; fi
mode_given=$mode
if [[ -z $mode ]]; then
    # Without a choice, an update keeps the mode in use.
    [[ $(kreadconfig6 --group General --key ColorScheme) == ExpressiveLight ]] && mode=light || mode=dark
fi

# Everything the first time. Later the last choices, without a cursor or icons that were replaced in System Settings since.
for part in gtk cursor splash folders files power; do printf -v $part %s "$(saved $part y)"; done
base=$(icon_base)
if [[ -z $first ]]; then
    if ! cursor_in_use; then cursor=n; fi
    if ! icons_in_use; then folders=n files=n power=n; fi
fi
old_cursor=$cursor old_gtk=$gtk old_splash=$splash

flip() { if [[ ${!1} == y ]]; then printf -v "$1" n; else printf -v "$1" y; fi; }
any_icons() { [[ $folders$files$power == *y* ]]; }

# The menu. Mode and icon set have a value to step through, the others are on or off.
rows=(mode gtk cursor splash folders files power base)
declare -A label=(
    [mode]="Mode" [gtk]="GTK apps" [cursor]="Cursor" [splash]="Splash screen" [folders]="Folder icons"
    [files]="File icons" [power]="Power icons" [base]="Other icons"
)
declare -A about=(
    [mode]="" [gtk]="GNOME apps and others that do not come from KDE" [cursor]="In the color of your wallpaper"
    [splash]="Shown while you log in" [folders]="In the color of your wallpaper" [files]="File types, drives and trash"
    [power]="Shut down, log out, and signs in messages" [base]="The set for everything else"
)
if [[ -z $has_gtk ]]; then about[gtk]="Needs the adw-gtk3 theme, see the README"; fi

# Whether a row can be changed right now.
usable() { case $1 in gtk) [[ -n $has_gtk ]] ;; base) any_icons ;; esac; }
draw() {
    local i row value
    for i in "${!rows[@]}"; do
        row=${rows[i]}
        case $row in
            mode) value="${mode^}" ;;
            base) value="$base" ;;
            *) if [[ ${!row} == y ]] && usable "$row"; then value=$'\e[1;32m[x]\e[0m'; else value="[ ]"; fi ;;
        esac
        if [[ $row == mode || $row == base ]]; then value="    ${label[$row]}: < $value >"; else value="$value ${label[$row]}"; fi
        if ! usable "$row"; then value=$'\e[2m'"${value//$'\e[0m'/}"; fi
        if ((i == at)); then printf '\e[1;36m > \e[0m'; else printf '   '; fi
        printf '%s\e[0m\e[K\e[42G\e[2m%s\e[0m\e[K\n' "$value" "${about[$row]}"
    done
    printf '\e[K\n   Up/Down: move   Space: change   \e[1mEnter: install\e[0m   Esc: cancel\e[K\n'
}
# Changes the current row. With -1 it steps backwards.
change() {
    local row=${rows[at]} i
    usable "$row" || return 0
    case $row in
        mode) [[ $mode == dark ]] && mode=light || mode=dark ;;
        base)
            for i in "${!sets[@]}"; do
                if [[ ${sets[i]} == "$base" ]]; then break; fi
            done
            base=${sets[(i + $1 + ${#sets[@]}) % ${#sets[@]}]}
            ;;
        *) flip "$row" ;;
    esac
}
cancel() {
    printf '\e[?25h\e[?7h\nCancelled. Nothing was changed.\n'
    exit 130
}
menu() {
    local key rest at=0 sets
    mapfile -t sets < <(./icons.py --list)
    printf '\n\e[1mKDE Expressive\e[0m\n'
    printf 'Themes your KDE apps, titlebars and panel to match your wallpaper. What else would you like?\n\n'
    trap cancel INT TERM
    printf '\e[?25l\e[?7l'  # no text cursor, and no wrapping, which would break the redraw
    draw
    while IFS= read -rsn1 key || cancel; do
        if [[ $key == $'\e' ]]; then
            rest=
            read -rsn2 -t 0.1 rest || true
            key+=$rest
        fi
        case $key in
            "") break ;;
            $'\e[A' | $'\eOA' | k) at=$(((at + ${#rows[@]} - 1) % ${#rows[@]})) ;;
            $'\e[B' | $'\eOB' | j) at=$(((at + 1) % ${#rows[@]})) ;;
            " " | $'\e[C' | $'\eOC') change 1 ;;
            $'\e[D' | $'\eOD') change -1 ;;
            $'\e' | q) cancel ;;
        esac
        printf '\e[%dA' $((${#rows[@]} + 2))
        draw
    done
    printf '\e[?25h\e[?7h\n'
    trap - INT TERM
}

if [[ -t 0 && -t 1 && -z $yes && (-n $first || -z $mode_given) ]]; then
    menu
    # Take away what was there before and is not wanted now.
    if [[ $gtk == n && $first$old_gtk != n ]]; then undo_gtk; fi
    if [[ $splash == n && $first$old_splash != n ]]; then undo_splash; fi
    if [[ $cursor == n && $first$old_cursor != n ]]; then undo_cursor; fi
    if ! any_icons && icons_in_use; then undo_icons; fi
    # The program only switches to a cursor that is new, so that updates keep one chosen in System Settings since.
    if [[ $cursor == y ]] && ! cursor_in_use; then rm -rf "$HOME/.icons/kde-expressive-cursors"; fi
    first=
elif [[ -n $first ]]; then
    folders=n files=n power=n  # nobody chose them
fi

options=()
if [[ $gtk == y && -n $has_gtk ]]; then
    options+=(--gtk)
elif [[ $gtk == y ]]; then
    echo "Leaving GTK apps as they are, because the adw-gtk3 theme is not installed."
fi
if [[ $cursor == n ]]; then options+=(--no-cursor); fi
if [[ $splash == n ]]; then options+=(--no-splash); fi
echo "Making the colors and switching to them. This takes a few seconds."
./kde-expressive --follow --apply --mode "$mode" "${options[@]}" >/dev/null  # problems still show

if any_icons; then
    parts=()
    if [[ $folders == y ]]; then parts+=(folders); fi
    if [[ $files == y ]]; then parts+=(files drives); fi
    if [[ $power == y ]]; then parts+=(power messages); fi
    echo "Drawing the icons."
    ./icons.py "$base" --only "${parts[@]}" >/dev/null || echo "Could not make the icons. The rest is ready."
fi

if [[ -z $first ]]; then
    for part in gtk cursor splash folders files power; do
        kwriteconfig6 --file "$choices" --group Choices --key $part "${!part}"
    done
fi
systemctl --user try-restart plasma-plasmashell  # the panel remembers old shapes
echo
echo "Done. KDE Expressive is on, and follows your wallpaper from now on."
echo "  - Reopen your apps to see all of it."
echo "  - Keep this folder: KDE Expressive runs from here."
echo "  - Run ./install.sh again to change your choices, or ./uninstall.sh to go back."
