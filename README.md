# Second Wind

A free, open source operating system for laptops that Windows has slowed down.
It was designed around the HP Notebook 17 with an 8th-gen Intel Core i5 and runs on most 64-bit PCs.

- XFCE desktop, Papirus icons, Orchis theme, own wallpaper, boot splash and installer
- Web browser, LibreOffice, video player, photo and PDF viewers, app store
- Works with Secure Boot on. Security updates install themselves.
- A Settings app, and live updates that apply without a restart
- Based on packages from Ubuntu 24.04 LTS. Not made or endorsed by Canonical, HP or anyone else.

## Put it online for free

1. Make a free account at github.com and create a **public** repository, for example `secondwind`.
2. Upload everything in this folder. Make sure `.github` is included; it is hidden on some computers.
3. In the repository: **Settings > Pages > Source > GitHub Actions**.
4. Open the **Actions** tab, choose **Build and publish**, press **Run workflow**.

After roughly 20 to 40 minutes the site is at `https://YOURNAME.github.io/secondwind/`, and its
Download button serves the image GitHub just built. Later changes you upload rebuild both.

## Send out an update

Change something in `rootfs/` or `packages.txt` on GitHub and save (commit) it. That's all.

1. GitHub packs the change and puts it on your site, usually within a few minutes. Your commit message becomes the update note.
2. Installed laptops look every 3 hours or so, or right away with **Settings > Updates > Update now**.
3. Files are swapped in place, new apps are added, and the panel and desktop refresh. Open apps stay open.

Good to know:

- Add a line about each change at the top of `rootfs/usr/share/secondwind/whats-new.txt`. People see it in **Settings > What's new**.

- Only a new Linux kernel waits for the next restart, and nothing forces one. New default colors or panel layouts reach new accounts, not ones already set up.
- Laptops get updates only if they were installed from the image GitHub built, because that image knows your site's address.
- If you rename the repository or your account, that address changes and installed laptops stop finding updates.
- **Whoever can change your repository can change every installed laptop.** Turn on two-factor sign-in at GitHub and be careful who you add.
- Try a change on one laptop first. If one goes wrong, that laptop has **Undo** in Settings.

## Build it yourself

On Ubuntu 24.04: `sudo ./build.sh`. The result is `out/secondwind.iso`.

| Change | File |
|---|---|
| Which apps are included | `packages.txt` |
| Desktop, theme, panel, menu | `rootfs/etc/xdg/xfce4/` |
| Wallpaper | `art/make-art.py` |
| Games in the Games app | `rootfs/usr/local/bin/secondwind-games` |
| Icons | `art/make-icons.py` |
| Panel layouts | `rootfs/usr/share/secondwind/layouts/` |
| Lock and sign-in screen | `rootfs/usr/share/secondwind/greeter.py` |
| Settings app | `rootfs/usr/local/bin/secondwind-settings` |
| Live updater | `rootfs/usr/local/sbin/secondwind-live-update` |
| Installer and USB-only files | `rootfs-live/` |
| Website | `site/index.html` |

## Licenses

Our scripts, settings, artwork and website are MIT licensed (see `LICENSE`). Everything inside the image
keeps its own license, listed in `/usr/share/doc/*/copyright` on the running system. Each release includes
`package-list.txt` with the exact source package and version of everything in it; matching source code is
at archive.ubuntu.com and launchpad.net. Some hardware firmware is free to share but is not open source.
