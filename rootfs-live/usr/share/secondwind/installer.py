#!/usr/bin/python3
"""Second Wind graphical installer: collects answers, then runs secondwind-install."""
import gi, os, re, subprocess, threading
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib, Gdk

ZONES = [("US Eastern", "America/New_York"), ("US Central", "America/Chicago"), ("US Mountain", "America/Denver"),
         ("US Arizona", "America/Phoenix"), ("US Pacific", "America/Los_Angeles"), ("US Alaska", "America/Anchorage"),
         ("US Hawaii", "Pacific/Honolulu"), ("Canada Atlantic", "America/Halifax"), ("London", "Europe/London"),
         ("Paris, Berlin, Rome", "Europe/Paris"), ("Athens, Helsinki", "Europe/Athens"), ("India", "Asia/Kolkata"),
         ("Manila", "Asia/Manila"), ("Tokyo", "Asia/Tokyo"), ("Sydney", "Australia/Sydney"),
         ("Sao Paulo", "America/Sao_Paulo"), ("Lagos", "Africa/Lagos"), ("UTC", "Etc/UTC")]
CSS = b"""
.side{background:linear-gradient(#0f5566,#072433)}
.side label{color:#fff}.big{font-size:23px;font-weight:700}.sub{font-size:14px}
.dim{opacity:.6}.now{font-weight:700}.warn{background:#fff0d9;border-radius:10px;padding:12px}
.warn label{color:#5b3300}label.err{color:#c0392b}
"""

def disks():
    out = subprocess.run(["/usr/local/sbin/secondwind-install", "--list"], capture_output=True, text=True).stdout
    return [l.split("\t") for l in out.splitlines() if "\t" in l]

def label(t, *cls, **kw):
    l = Gtk.Label(label=t, xalign=0, wrap=True, max_width_chars=58, **kw)
    for c in cls: l.get_style_context().add_class(c)
    return l

class Win(Gtk.Window):
    STEPS = ["Welcome", "Disk", "Your account", "Check", "Installing", "Done"]
    good = True; busy = False
    def __init__(s):
        super().__init__(title="Install Second Wind", icon_name="secondwind", resizable=False)
        s.set_default_size(820, 540); s.set_position(Gtk.WindowPosition.CENTER)
        p = Gtk.CssProvider(); p.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, 700)
        s.connect("delete-event", lambda *_: True if s.busy else Gtk.main_quit())
        root = Gtk.Box(); s.add(root)
        side = Gtk.Box(orientation=1, spacing=14, width_request=220); side.get_style_context().add_class("side"); root.pack_start(side, 0, 0, 0)
        side.pack_start(Gtk.Image(icon_name="secondwind", pixel_size=84, margin_top=34, margin_bottom=18), 0, 0, 0)
        s.marks = []
        for t in s.STEPS:
            l = label(t, "sub", margin_start=46); s.marks.append(l); side.pack_start(l, 0, 0, 0)
        right = Gtk.Box(orientation=1, margin=30, spacing=16); root.pack_start(right, 1, 1, 0)
        s.stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE); right.pack_start(s.stack, 1, 1, 0)
        bar = Gtk.Box(spacing=10); right.pack_end(bar, 0, 0, 0)
        s.back = Gtk.Button(label="Back"); s.next = Gtk.Button(label="Next"); s.next.get_style_context().add_class("suggested-action")
        for b in (s.back, s.next): b.set_size_request(130, 42)
        bar.pack_start(s.back, 0, 0, 0); bar.pack_end(s.next, 0, 0, 0)
        s.back.connect("clicked", lambda *_: s.go(s.i - 1)); s.next.connect("clicked", s.forward)
        for i, f in enumerate((s.welcome, s.disk, s.account, s.check, s.progress, s.done)): s.stack.add_named(f(), str(i))
        s.show_all(); s.go(0)

    def page(s, title, *kids):
        b = Gtk.Box(orientation=1, spacing=14); b.pack_start(label(title, "big"), 0, 0, 0)
        for k in kids: b.pack_start(k, 0, 0, 0)
        return b
    def note(s, l):
        w = Gtk.Box(); w.get_style_context().add_class("warn"); w.add(l); return w
    def welcome(s):
        return s.page("Put Second Wind on this computer",
            label("This takes about 10 to 25 minutes. You can also close this window and keep trying Second Wind from the USB stick. Nothing is changed until the last step.", "sub"),
            s.note(label("Installing erases the disk you pick, including Windows and every file on it. Copy your photos and documents to another drive first.")),
            label("Plug in the charger before you start."))
    def disk(s):
        s.radios = []; box = Gtk.Box(orientation=1, spacing=8); first = None
        for name, desc in disks():
            r = Gtk.RadioButton.new_with_label_from_widget(first, desc); first = first or r; r.disk, r.desc = name, desc
            r.set_size_request(-1, 40); s.radios.append(r); box.pack_start(r, 0, 0, 0)
        if not s.radios: box.add(label("No disk of 8 GB or more was found.", "err"))
        return s.page("Which disk should it use?", label("The whole disk will be erased. The USB stick you started from is not listed.", "sub"), box)
    def account(s):
        g = Gtk.Grid(row_spacing=12, column_spacing=16); s.f = {}
        for i, (k, t, v) in enumerate((("user", "User name", ""), ("pw", "Password", ""), ("pw2", "Password again", ""), ("host", "Computer name", "secondwind"))):
            e = Gtk.Entry(text=v, hexpand=True, visibility=not k.startswith("pw")); s.f[k] = e
            g.attach(label(t), 0, i, 1, 1); g.attach(e, 1, i, 1, 1)
        s.tz = Gtk.ComboBoxText()
        for n, z in ZONES: s.tz.append(z, n)
        s.tz.set_active(0); g.attach(label("Time zone"), 0, 4, 1, 1); g.attach(s.tz, 1, 4, 1, 1)
        s.msg = label("", "err")
        return s.page("Create your account", label("Use small letters with no spaces for the user name.", "sub"), g, s.msg)
    def check(s):
        s.sum = label("", "sub"); s.ok = Gtk.CheckButton(label="I understand that everything on this disk will be erased")
        s.ok.connect("toggled", lambda b: s.next.set_sensitive(b.get_active()))
        return s.page("Last check", s.note(s.sum), s.ok)
    def progress(s):
        s.bar = Gtk.ProgressBar(margin_top=16); s.what = label("Starting", "sub")
        return s.page("Installing", label("Leave the USB stick in and the charger connected.", "sub"), s.bar, s.what)
    def done(s):
        s.end_t = label("", "big"); s.end = label("", "sub", selectable=True)
        b = Gtk.Box(orientation=1, spacing=14); b.pack_start(s.end_t, 0, 0, 0); b.pack_start(s.end, 0, 0, 0); return b

    def go(s, i):
        s.i = i; s.stack.set_visible_child_name(str(i))
        for n, l in enumerate(s.marks):
            c = l.get_style_context(); (c.add_class if n == i else c.remove_class)("now"); (c.remove_class if n == i else c.add_class)("dim")
        s.back.set_visible(1 <= i <= 3); s.next.set_visible(i != 4); s.next.set_sensitive(True)
        s.next.set_label({3: "Erase and install", 5: "Restart now" if s.good else "Close"}.get(i, "Next"))
        c = s.next.get_style_context(); (c.add_class if i == 3 else c.remove_class)("destructive-action")
        if i == 1: s.next.set_sensitive(bool(s.radios))
        if i == 3: s.ok.set_active(False); s.next.set_sensitive(False)
    def forward(s, *_):
        if s.i == 2:
            u, p = s.f["user"].get_text(), s.f["pw"].get_text()
            bad = ("Pick a user name using small letters and numbers, starting with a letter." if not re.fullmatch(r"[a-z][a-z0-9_-]{0,30}", u) or u in ("live", "root")
                   else "Type a password." if not p else "The two passwords do not match." if p != s.f["pw2"].get_text()
                   else "The computer name can only use letters, numbers and dashes." if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,40}", s.f["host"].get_text()) else "")
            s.msg.set_text(bad)
            if bad: return
            s.d = next(r for r in s.radios if r.get_active())
            s.sum.set_text(f"Erase this disk:\n{s.d.desc}\n\nThen install Second Wind for \u201c{u}\u201d.")
        if s.i == 3: s.go(4); s.busy = True; threading.Thread(target=s.work, daemon=True).start(); return
        if s.i == 5:
            if s.good: subprocess.run(["systemctl", "reboot"])
            Gtk.main_quit(); return
        s.go(s.i + 1)
    def work(s):
        env = dict(os.environ, SW_DISK=s.d.disk, SW_USER=s.f["user"].get_text(), SW_PASS=s.f["pw"].get_text(),
                   SW_HOST=s.f["host"].get_text(), SW_TZ=s.tz.get_active_id(), SW_YES="ERASE")
        p = subprocess.Popen(["/usr/local/sbin/secondwind-install"], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        n, last = 0, ""
        for l in p.stdout:
            if l.startswith("PCT "):
                try: GLib.idle_add(s.bar.set_fraction, .05 + .75 * int(l[4:]) / 100)
                except ValueError: pass
            elif l.startswith("  - "):
                GLib.idle_add(s.what.set_text, l[4:].strip()); GLib.idle_add(s.bar.set_fraction, (.02, .05, .82, .93)[min(n, 3)]); n += 1
            elif l.startswith("STOPPED"): last = l
        s.good = p.wait() == 0; GLib.idle_add(s.finish, last)
    def finish(s, err):
        s.busy = False
        s.end_t.set_text("Second Wind is installed" if s.good else "The install did not finish")
        s.end.set_text("Press Restart now, and pull out the USB stick when the screen goes dark." if s.good else err + "\nDetails: /var/log/secondwind-install.log")
        s.go(5)

if __name__ == "__main__":
    Win(); Gtk.main()
