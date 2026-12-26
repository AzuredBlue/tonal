# Shared by install.sh and uninstall.sh: takes away one optional part and goes back to what was there before it.
config=${XDG_CONFIG_HOME:-$HOME/.config}
data=${XDG_DATA_HOME:-$HOME/.local/share}

by_hand() { echo "Could not switch back by itself: choose another theme in System Settings, under $1."; }

# What was in use before KDE Expressive, or the second argument if that was not saved.
previous() {
    local value
    value=$(kreadconfig6 --file "$data/kde-expressive/previous" --group Previous --key "$1")
    echo "${value:-$2}"
}

icons_in_use() { [[ $(kreadconfig6 --group Icons --key Theme) == kde-expressive ]]; }
cursor_in_use() { [[ $(kreadconfig6 --file kcminputrc --group Mouse --key cursorTheme) == kde-expressive-cursors ]]; }

# The icon theme in use, or the one underneath when that is KDE Expressive.
icon_base() {
    if icons_in_use; then
        sed -n 's/^Inherits=\([^,]*\).*/\1/p' "$data/icons/kde-expressive/index.theme"
    else
        kreadconfig6 --group Icons --key Theme --default breeze
    fi
}

undo_icons() {
    if icons_in_use; then
        local changer
        changer=$(compgen -G "/usr/lib*/plasma-changeicons" || compgen -G "/usr/lib*/libexec/plasma-changeicons" || true)
        "${changer%%$'\n'*}" "$(icon_base)" || by_hand Icons
    fi
    rm -rf "$data/icons/kde-expressive"
}

undo_cursor() {
    if cursor_in_use; then plasma-apply-cursortheme "$(previous cursorTheme breeze_cursors)" || by_hand Cursors; fi
    rm -rf "$HOME"/.icons/kde-expressive-cursors{,.new}
    rmdir "$HOME/.icons" 2>/dev/null || true
}

undo_gtk() {
    if [[ $(kreadconfig6 --file "$config/gtk-3.0/settings.ini" --group Settings --key gtk-theme-name) == Expressive* ]]; then
        gdbus call --session --dest org.kde.kded6 --object-path /modules/gtkconfig --method org.kde.GtkConfig.setGtkTheme "$(previous gtk-theme-name Breeze)" >/dev/null \
            || by_hand "Application Style, GNOME/GTK"
    fi
    if [[ -e $config/gtk-4.0/gtk.css ]]; then
        sed -i --follow-symlinks "/@import 'kde-expressive.css';/d" "$config/gtk-4.0/gtk.css"
    fi
    rm -rf "$data"/themes/Expressive{Dark,Light} "$config/gtk-4.0/kde-expressive.css"
}

undo_splash() {
    if [[ $(kreadconfig6 --file ksplashrc --group KSplash --key Theme) == kde-expressive-* ]]; then
        kwriteconfig6 --file ksplashrc --group KSplash --key Theme "$(previous Theme org.kde.breeze.desktop)"
        kwriteconfig6 --file ksplashrc --group KSplash --key Engine "$(previous Engine KSplashQML)"
    fi
    rm -rf "$data"/plasma/look-and-feel/kde-expressive-{dark,light}/contents/splash
}
