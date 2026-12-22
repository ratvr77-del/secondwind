#!/bin/bash
# Builds the Second Wind ISO from scratch. Needs Ubuntu 24.04 and root:
#   sudo ./build.sh          -> out/secondwind.iso
set -euo pipefail
cd "$(dirname "$0")"
VERSION="${VERSION:-1.0}"
MIRROR="${MIRROR:-http://archive.ubuntu.com/ubuntu}"
WORK="${WORK:-$PWD/work}"; OUT="$PWD/out"; ROOT="$WORK/root"
[ "$(id -u)" = 0 ] || { echo "Run with sudo."; exit 1; }

if [ "${SKIP_DEPS:-0}" = 0 ]; then
  apt-get update
  apt-get install -y --no-install-recommends mmdebstrap squashfs-tools xorriso mtools \
    grub-pc-bin grub-common zstd dosfstools
fi

PKGS=$(grep -v '^#' packages.txt | xargs | tr ' ' ',')
rm -rf "$WORK"; mkdir -p "$WORK" "$OUT"

# Drop firmware for server/phone/very new hardware, plus docs, to stay small.
EXCL=()
for p in netronome mellanox mrvl/prestera qcom qed liquidio dpaa2 ti-connectivity cxgb4 \
  intel/ice intel/ipu intel/vpu intel/avs intel/catpt intel/sof mediatek ath11k ath12k nvidia ueagle-atm cirrus vsc bnx2x cavium \
  amdgpu/gc_1[0-9] amdgpu/dcn_[34] amdgpu/psp_1[34] amdgpu/navi amdgpu/sienna amdgpu/aldebaran amdgpu/arcturus \
  amdgpu/vcn_[345] amdgpu/dimgrey amdgpu/beige amdgpu/yellow amdgpu/vangogh amdgpu/green_s \
  dvb v4l s5p meson rockchip imx amlogic arm powervr xe amdnpu qca/ intel/ibt-00[4-9] intel/ibt-1190 \
  iwlwifi-so iwlwifi-ty iwlwifi-gl iwlwifi-bz iwlwifi-sc iwlwifi-ma iwlwifi-cc iwlwifi-Qu; do
  EXCL+=(--dpkgopt="path-exclude=/lib/firmware/$p*" --dpkgopt="path-exclude=/usr/lib/firmware/$p*")
done
for p in /usr/share/man/'*' /usr/share/info/'*' /usr/share/doc/'*' /usr/share/help/'*' /usr/share/gnome/help/'*'; do
  EXCL+=(--dpkgopt="path-exclude=$p"); done
EXCL+=(--dpkgopt="path-include=/usr/share/doc/*/copyright")

echo "== Downloading and unpacking packages"
mmdebstrap --mode=root --variant=apt --architectures=amd64 \
  --components=main,restricted,universe,multiverse \
  --aptopt='APT::Install-Recommends "false"' "${EXCL[@]}" \
  --include="$PKGS" noble "$ROOT" \
  "deb $MIRROR noble main restricted universe multiverse" \
  "deb $MIRROR noble-updates main restricted universe multiverse" \
  "deb http://security.ubuntu.com/ubuntu noble-security main restricted universe multiverse"

echo "== Applying Second Wind settings"
rm -f "$ROOT/etc/apt/apt.conf.d/99mmdebstrap" 2>/dev/null || true
bash make-update.sh "$VERSION" "$WORK/update"       # the same files a live update delivers
cp -r --no-preserve=ownership rootfs/. rootfs-live/. "$ROOT/"
mkdir -p "$ROOT/usr/share/secondwind" "$ROOT/etc/secondwind"
cp "$WORK/update/manifest" packages.txt "$ROOT/usr/share/secondwind/"; echo "$VERSION" > "$ROOT/usr/share/secondwind/version"
( cd rootfs-live && find . -type f -printf '%P\n' ) > "$ROOT/usr/share/secondwind/live-files"
echo etc/systemd/system/multi-user.target.wants/secondwind-live-profiles.service >> "$ROOT/usr/share/secondwind/live-files"
echo "URL=${UPDATE_URL:-}" > "$ROOT/etc/secondwind/update.conf"
chmod 755 "$ROOT/etc/skel/Desktop/install.desktop"
chmod 440 "$ROOT"/etc/sudoers.d/live; chmod 755 "$ROOT"/usr/local/{bin,sbin}/*
cat > "$ROOT/etc/apt/sources.list" <<S
deb http://archive.ubuntu.com/ubuntu noble main restricted universe multiverse
deb http://archive.ubuntu.com/ubuntu noble-updates main restricted universe multiverse
deb http://security.ubuntu.com/ubuntu noble-security main restricted universe multiverse
S
rm -f "$ROOT"/etc/apt/sources.list.d/*
echo secondwind > "$ROOT/etc/hostname"
printf '127.0.0.1 localhost\n127.0.1.1 secondwind\n::1 localhost ip6-localhost\n' > "$ROOT/etc/hosts"

for d in proc sys dev; do mount --rbind /$d "$ROOT/$d"; mount --make-rslave "$ROOT/$d"; done
cleanup(){ for d in dev sys proc; do umount -R -l "$ROOT/$d" 2>/dev/null || true; done; }
trap cleanup EXIT
VERSION="$VERSION" chroot "$ROOT" /bin/bash -euo pipefail <<'C'
export DEBIAN_FRONTEND=noninteractive LC_ALL=C.UTF-8
dpkg-divert --local --rename --divert /usr/lib/os-release.base --add /usr/lib/os-release
cat > /usr/lib/os-release <<O
NAME="Second Wind"
PRETTY_NAME="Second Wind $VERSION"
ID=secondwind
ID_LIKE="ubuntu debian"
VERSION_ID="$VERSION"
VERSION_CODENAME=noble
UBUNTU_CODENAME=noble
O
echo "Second Wind $VERSION \\n \\l" > /etc/issue
echo "Second Wind $VERSION" > /etc/issue.net
rm -f /etc/update-motd.d/* /etc/legal
echo 'en_US.UTF-8 UTF-8' > /etc/locale.gen; locale-gen >/dev/null
echo 'LANG=en_US.UTF-8' > /etc/default/locale
useradd -m -s /bin/bash -c "Live session" -G sudo,audio,video,plugdev,netdev live
passwd -d live >/dev/null; passwd -l root >/dev/null
systemctl enable NetworkManager systemd-resolved lightdm zramswap earlyoom secondwind-update.timer secondwind-live-profiles >/dev/null 2>&1
systemctl set-default graphical.target >/dev/null
systemctl disable NetworkManager-wait-online.service 2>/dev/null || true
cp /usr/share/plymouth/themes/spinner/{throbber,animation}-*.png /usr/share/plymouth/themes/spinner/{bullet,entry,lock}.png /usr/share/plymouth/themes/secondwind/ || true
update-alternatives --install /usr/share/plymouth/themes/default.plymouth default.plymouth /usr/share/plymouth/themes/secondwind/secondwind.plymouth 200
update-alternatives --set default.plymouth /usr/share/plymouth/themes/secondwind/secondwind.plymouth
gtk-update-icon-cache -f -q /usr/share/icons/hicolor || true
fc-cache -f; update-initramfs -u -k all
apt-get clean; rm -rf /var/lib/apt/lists/* /var/cache/debconf/*-old /tmp/* /var/log/*.log
: > /etc/machine-id; rm -f /var/lib/dbus/machine-id
C
# Connect the app store to Flathub. Without internet access this is skipped, and the laptop does it itself later.
rm -f "$ROOT/etc/resolv.conf"; cp -L /etc/resolv.conf "$ROOT/etc/resolv.conf"
chroot "$ROOT" timeout 120 flatpak remote-add --system --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo || echo "Flathub not reachable; skipped"
cleanup; trap - EXIT
rm -f "$ROOT/etc/resolv.conf"; ln -s ../run/systemd/resolve/stub-resolv.conf "$ROOT/etc/resolv.conf"
chroot "$ROOT" dpkg-query -W -f '${source:Package} ${Version} (${Package})\n' | sort > "$OUT/package-list.txt"

echo "== Packing the disc image"
ISO="$WORK/iso"; mkdir -p "$ISO/live" "$ISO/boot/grub"
cp "$(ls "$ROOT"/boot/vmlinuz-* | sort -V | tail -1)" "$ISO/live/vmlinuz"
cp "$(ls "$ROOT"/boot/initrd.img-* | sort -V | tail -1)" "$ISO/live/initrd"
cp LICENSE "$ISO/"; cp "$OUT/package-list.txt" "$ISO/"
mksquashfs "$ROOT" "$ISO/live/filesystem.squashfs" -comp ${COMP:-xz} $([ "${COMP:-xz}" = xz ] && echo -b 1M) -noappend -quiet -no-progress
cp grub.cfg art/grub.png /usr/share/grub/unicode.pf2 "$ISO/boot/grub/"
mkdir -p "$ISO/.disk" "$ISO/EFI/BOOT" "$ISO/boot/grub/i386-pc"; echo "Second Wind $VERSION" > "$ISO/.disk/info"
# UEFI: Microsoft-signed shim, then the signed GRUB, so Secure Boot can stay on.
cp "$ROOT/usr/lib/shim/shimx64.efi.signed.latest" "$ISO/EFI/BOOT/BOOTX64.EFI"
cp "$ROOT/usr/lib/grub/x86_64-efi-signed/gcdx64.efi.signed" "$ISO/EFI/BOOT/grubx64.efi"
cp "$ROOT/usr/lib/shim/mmx64.efi" "$ISO/EFI/BOOT/mmx64.efi" 2>/dev/null || true
truncate -s 8M "$WORK/efi.img"; mkfs.vfat -n SWEFI "$WORK/efi.img" >/dev/null
mmd -i "$WORK/efi.img" ::EFI ::EFI/BOOT; mcopy -i "$WORK/efi.img" "$ISO"/EFI/BOOT/* ::EFI/BOOT/
# Older BIOS machines: normal GRUB.
cp /usr/lib/grub/i386-pc/*.{mod,lst} "$ISO/boot/grub/i386-pc/"
grub-mkimage -O i386-pc-eltorito -p /boot/grub -o "$ISO/boot/grub/i386-pc/eltorito.img" biosdisk iso9660 part_gpt part_msdos search normal linux
xorriso -as mkisofs -quiet -V SECONDWIND -o "$OUT/secondwind.iso" -r -J -joliet-long \
  --grub2-mbr /usr/lib/grub/i386-pc/boot_hybrid.img -partition_offset 16 --mbr-force-bootable \
  -append_partition 2 0xef "$WORK/efi.img" -appended_part_as_gpt \
  -c boot.catalog -b boot/grub/i386-pc/eltorito.img -no-emul-boot -boot-load-size 4 -boot-info-table --grub2-boot-info \
  -eltorito-alt-boot -e --interval:appended_partition_2:all:: -no-emul-boot "$ISO"
( cd "$OUT"; sha256sum secondwind.iso > secondwind.iso.sha256 )
ls -lh "$OUT"
