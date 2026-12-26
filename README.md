# KDE Expressive

A compact **Material 3 Expressive** theme for KDE Plasma that takes its colors from your wallpaper.

An independent project, not made or endorsed by KDE.

![Green and pink wallpapers, dark and light](previews/pink-green.png)

- **One look everywhere:** KDE and GTK apps, titlebars, the panel and its pop-ups, Kate and Konsole
- **Follows your wallpaper:** change the picture and the colors change with it
- **Google's own colors:** the palette comes from Material's 2025 Expressive rules
- **Its own cursor:** in the color of your wallpaper, and visible on any background
- **Dark and light**

## Install

You need Plasma 6.8 and a picture as your wallpaper. On Arch, install the rest with:

```sh
sudo pacman -S --needed union aurorae matugen nodejs adw-gtk-theme
```

On Fedora the packages are `plasma-union aurorae nodejs adw-gtk3-theme`, and [matugen](https://github.com/InioX/matugen) comes separately.
Without `adw-gtk3`, everything but GTK apps still works.

Then clone it somewhere it can stay, because it runs from that folder:

```sh
git clone https://github.com/AzuredBlue/kde-expressive.git
cd kde-expressive
./install.sh
```

A menu shows the optional parts: GTK apps, cursor, splash screen and icons. Move with the arrow keys, change with Space, and press Enter to install.

KDE apps, titlebars and the panel are always included. `./install.sh --yes` asks nothing and leaves your icons alone.

That's all. KDE Expressive is now on, and it updates its colors on every wallpaper change, also after a restart.
Slideshows, other activities and wallpapers that change with the time of day can take up to a minute.
Nothing runs in the background in between, except a short check every minute if you use one of those three.

| To | Run |
|---|---|
| Update | `git pull && ./install.sh` |
| Change your choices | `./install.sh` |
| Switch to light or dark | `./install.sh light` or `./install.sh dark` |
| Pause the wallpaper colors | `systemctl --user disable --now kde-expressive.path kde-expressive.timer` |
| Resume them | `./install.sh` |
| Remove it and go back to your previous theme | `./uninstall.sh` |

If you move the folder or change how Node.js is installed, run `./install.sh` again.

To switch by the time of day, choose Expressive Light and Expressive Dark as the light and dark global themes in System Settings.
Both always have the colors of your wallpaper.

## What changes when

| Right away | After reopening the app |
|---|---|
| KDE apps, titlebars, panel, cursor | GTK apps, code colors in Kate, Konsole |

KDE Expressive follows the wallpaper of the main screen, and only while its own color scheme is active.
Installing it clears a custom accent color, which would replace the one from your wallpaper.

## Cursor

![The cursor in four wallpaper colors](previews/cursor.png)

It is pale in dark mode and deep in light mode. A rim around it shows on every other background.
The size is the one you set under Cursors in System Settings. To use another cursor, choose it there: updates leave it alone.
Apps that load the cursor themselves, such as older GTK and X11 apps, show new colors after you reopen them.

## Icons (optional)

`./install.sh` offers them. You can also make them on their own:

```sh
./icons.py                  # on top of the icons you use now
./icons.py Papirus-Dark     # on top of another set
./icons.py --list           # the sets you have
```

Folders, files, drives, messages and the power buttons become Material icons in the wallpaper's color.
All other icons still come from the set underneath. It can be any icon theme, and its own files stay as they are.

To keep more of that set, name the parts to draw: `./icons.py --only folders power`. The others are `files`, `drives` and `messages`.

It only adds a small icon theme of its own, and `./uninstall.sh` removes it again. GTK apps show these icons in violet.

## Colors for your other apps

KDE Expressive writes its colors to `~/.local/share/kde-expressive/colors.json` on every wallpaper change, for your own scripts and themes.
It has every Material color by name, such as `primary` and `surface`, and the 16 `terminal` colors.

For example, `jq -r .primary ~/.local/share/kde-expressive/colors.json` prints the accent color.

## Your own color

```sh
./kde-expressive --color '#6750a4' --gtk --apply
./kde-expressive --image picture.jpg --mode light --gtk --apply
```

Pause the wallpaper colors first. Running `./install.sh` turns them back on.

For another Material scheme that keeps following the wallpaper:

```sh
./kde-expressive --follow --type vibrant --gtk --apply    # or tonal-spot; add --mode light
```

Updates keep that scheme. To go back, run it with `--type expressive`.

## Known limits

- Controls do not animate, because Union has no transitions yet.
- The theme color follows the wallpaper's overall tone. A pink rose on a grey background can give violet.
- Apps with their own color scheme still get a titlebar in the system's colors.
- Windows that draw their own titlebar keep it.

## Changing it

| File | What it holds |
|---|---|
| `style/contents/css/` | KDE apps. Sizes and strengths are in `tokens.css` |
| `plasma_theme.py` | panel, pop-ups and their controls |
| `decoration/` | titlebar |
| `gtk/` | GTK apps |
| `syntax_theme.py` | Kate and Konsole colors |
| `cursors.py` | cursor |
| `icons.py` | folder, file and power icons |
| `splash/` | splash screen |
| `parts.sh` | how to take away one optional part |
| `material/` | Google's color library, in one file, and symbols |

`test/render.sh out/` draws every control in dark and light without touching your desktop.
After a change, run `./install.sh`. For the titlebar, choose Breeze under Window Decorations first, because KWin remembers the old files.

## License

BSD-2-Clause. Google's color library and symbols in `material/` and `icons.py` are Apache-2.0.
