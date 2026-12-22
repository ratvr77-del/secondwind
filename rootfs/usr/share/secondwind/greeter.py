#!/usr/bin/python3
"""Second Wind lock and sign-in screen: a big clock, then your password.
LightDM checks the password; this program only draws the screen and passes on what is typed.
greeter.py --demo shows it in a window without LightDM."""
import gi, glob, math, os, sys, time
gi.require_version("Gtk", "3.0"); gi.require_version("GdkPixbuf", "2.0"); gi.require_version("PangoCairo", "1.0")
from gi.repository import Gtk, Gdk, GLib, GdkPixbuf
DEMO = "--demo" in sys.argv
if not DEMO:
    gi.require_version("LightDM", "1")
    from gi.repository import LightDM
WALL = "/usr/share/backgrounds/secondwind.jpg"
CSS = b"""
window{background:#072433}
label{color:#fff;text-shadow:0 2px 14px rgba(0,20,35,.45)}
.time{font-family:Inter,sans-serif;font-weight:700;font-size:124px;letter-spacing:-3px}
.date{font-family:Inter,sans-serif;font-weight:500;font-size:27px}
.hint{font-size:15px;opacity:.85}.name{font-size:25px;font-weight:600}.msg{font-size:15px;font-weight:500}
entry{background:rgba(255,255,255,.94);color:#0a2f3d;caret-color:#0a2f3d;border:none;border-radius:14px;min-height:46px;padding:0 16px;font-size:17px;box-shadow:0 6px 22px rgba(0,20,35,.35)}
button{background:rgba(255,255,255,.16);color:#fff;border:none;border-radius:14px;min-height:46px;padding:0 16px;font-size:15px;font-weight:600;box-shadow:none;text-shadow:none}
button label{text-shadow:none}button:hover,button:focus{background:rgba(255,255,255,.3)}
button.go{background:#ffc27a;color:#0a2f3d}button.go label{color:#0a2f3d}button.go:hover{background:#ffd49f}
.bar label{font-size:16px;font-weight:600}
"""

def label(text, *classes):
    l = Gtk.Label(label=text)
    for c in classes: l.get_style_context().add_class(c)
    return l

class User:
    def __init__(s, name, full, image=""): s.name, s.full, s.image = name, full or name, image

class Backdrop(Gtk.DrawingArea):
    def __init__(s, w, h):
        super().__init__(); s.dim = 0.0; s.goal = 0.0; s.pix = None
        try:
            p = GdkPixbuf.Pixbuf.new_from_file(WALL); k = max(w / p.get_width(), h / p.get_height())
            p = p.scale_simple(math.ceil(p.get_width() * k), math.ceil(p.get_height() * k), GdkPixbuf.InterpType.BILINEAR)
            s.pix = p.new_subpixbuf((p.get_width() - w) // 2, (p.get_height() - h) // 2, w, h)
            t = s.pix                                     # soft blur for the password view: shrink in steps, then grow in steps
            sizes = [(max(2, w >> n), max(2, h >> n)) for n in range(1, 6)]
            for x, y in sizes + sizes[-2::-1] + [(w, h)]: t = t.scale_simple(x, y, GdkPixbuf.InterpType.BILINEAR)
            s.soft = t
        except GLib.Error: pass
        s.connect("draw", s.draw)
    def draw(s, _, c):
        if s.pix:
            Gdk.cairo_set_source_pixbuf(c, s.pix, 0, 0); c.paint()
            if s.dim: Gdk.cairo_set_source_pixbuf(c, s.soft, 0, 0); c.paint_with_alpha(s.dim)
        c.set_source_rgba(.02, .1, .16, .10 + .30 * s.dim); c.paint()
    def fade(s, goal):
        s.goal = goal
        def step():
            s.dim += max(-.14, min(.14, s.goal - s.dim)); s.queue_draw(); return abs(s.goal - s.dim) > .001
        GLib.timeout_add(24, step)

class Screen:
    def __init__(s):
        p = Gtk.CssProvider(); p.load_from_data(CSS); Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, 900)
        st = Gtk.Settings.get_default(); st.set_property("gtk-icon-theme-name", "SecondWind"); st.set_property("gtk-font-name", "Inter 11"); st.set_property("gtk-cursor-theme-name", "DMZ-White")
        s.prompt = False; s.waiting = None; s.touched = time.monotonic(); s.open = False; s.busy = False; s.session = None
        s.daemon = None if DEMO else s.connect_daemon()
        s.users = [User("sam", "Sam")] if DEMO else [User(u.get_name(), u.get_display_name(), u.get_image() or "") for u in LightDM.UserList.get_instance().get_users()]
        want = None if DEMO else (s.daemon.get_select_user_hint() or s.last_user())
        s.at = next((i for i, u in enumerate(s.users) if u.name == want), 0)
        d = Gdk.Display.get_default(); mons = [d.get_monitor(i) for i in range(d.get_n_monitors())]; main = d.get_primary_monitor() or mons[0]
        for m in mons: s.window(m.get_geometry(), m == main or len(mons) == 1)
        root = Gdk.get_default_root_window(); root.set_cursor(Gdk.Cursor.new_from_name(d, "default"))
        s.tick(); GLib.timeout_add(1000, s.tick)
    def connect_daemon(s):
        g = LightDM.Greeter(); g.connect("show-prompt", s.on_prompt); g.connect("show-message", lambda _, t, k: s.say(t)); g.connect("authentication-complete", s.on_done)
        g.connect_to_daemon_sync(); return g
    STATE = os.path.expanduser("~/.secondwind-last-user")
    def last_user(s):
        try: return open(s.STATE).read().strip()
        except OSError: return None

    # ---- drawing
    def window(s, g, main):
        w = Gtk.Window(type=Gtk.WindowType.TOPLEVEL, decorated=False); w.set_default_size(g.width, g.height); w.resize(g.width, g.height); w.move(g.x, g.y)
        over = Gtk.Overlay(); bg = Backdrop(g.width, g.height); over.add(bg); w.add(over)
        if not main: w.show_all(); return
        s.win, s.bg = w, bg
        w.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.TOUCH_MASK); w.connect("key-press-event", s.key); w.connect("button-press-event", lambda *_: s.show_login())
        w.connect("motion-notify-event", lambda *_: setattr(s, "touched", time.monotonic()))
        s.clock = Gtk.Box(orientation=1, halign=3, valign=1, margin_top=int(g.height * .13)); s.time = label("", "time"); s.date = label("", "date"); s.clock.add(s.time); s.clock.add(s.date); over.add_overlay(s.clock)
        s.hint = label("Press any key to unlock" if DEMO or s.daemon.get_lock_hint() else "Press any key to sign in", "hint"); s.hint.set_halign(3); s.hint.set_valign(2); s.hint.set_margin_bottom(int(g.height * .08)); over.add_overlay(s.hint)
        s.form = Gtk.Box(orientation=1, spacing=14, halign=3, valign=1, margin_top=int(g.height * .52)); s.form.set_size_request(350, -1)
        s.face = Gtk.DrawingArea(halign=3); s.face.set_size_request(92, 92); s.face.connect("draw", s.draw_face)
        s.name = label("", "name"); row = Gtk.Box(spacing=8); s.entry = Gtk.Entry(visibility=False, placeholder_text="Password", hexpand=True, input_purpose=Gtk.InputPurpose.PASSWORD, caps_lock_warning=False)
        s.entry.connect("activate", s.submit); s.entry.connect("changed", lambda *_: setattr(s, "touched", time.monotonic()))
        go = Gtk.Button(); go.add(Gtk.Image.new_from_icon_name("go-next-symbolic", 5)); go.get_accessible().set_name("Sign in"); go.get_style_context().add_class("go"); go.connect("clicked", s.submit); row.pack_start(s.entry, 1, 1, 0); row.pack_start(go, 0, 0, 0)
        s.msg = label(" ", "msg"); s.msg.set_line_wrap(True); s.msg.set_justify(2)
        for x in (s.face, s.name, row, s.msg): s.form.pack_start(x, 0, 0, 0)
        if len(s.users) > 1:
            b = Gtk.Button(label="Someone else", halign=3); b.connect("clicked", lambda *_: s.pick(s.at + 1)); s.form.pack_start(b, 0, 0, 0)
        over.add_overlay(s.form)
        bar = Gtk.Box(spacing=10, halign=2, valign=2, margin=22); bar.get_style_context().add_class("bar"); s.battery = label(""); s.battery.set_margin_end(8); bar.pack_start(s.battery, 0, 0, 0)
        for icon, tip, act in (("weather-clear-night-symbolic", "Sleep", "suspend"), ("system-reboot-symbolic", "Restart", "restart"), ("system-shutdown-symbolic", "Shut down", "shutdown")):
            b = Gtk.Button(tooltip_text=tip); b.add(Gtk.Image.new_from_icon_name(icon, 4)); b.get_accessible().set_name(tip); b.connect("clicked", s.power, tip, act); bar.pack_start(b, 0, 0, 0)
        over.add_overlay(bar); w.show_all(); s.form.hide()
        w.present(); w.get_window().focus(Gdk.CURRENT_TIME); GLib.timeout_add(400, lambda: w.get_window().focus(Gdk.CURRENT_TIME))
    def draw_face(s, _, c):
        u = s.users[s.at] if s.users else User("?", "?"); c.arc(46, 46, 44, 0, 7); c.clip()
        try:
            p = GdkPixbuf.Pixbuf.new_from_file(u.image); k = 92 / min(p.get_width(), p.get_height()); p = p.scale_simple(math.ceil(p.get_width() * k), math.ceil(p.get_height() * k), 2); Gdk.cairo_set_source_pixbuf(c, p, 0, 0); c.paint(); return
        except (GLib.Error, TypeError): pass
        c.set_source_rgb(.10, .71, .65); c.paint(); c.select_font_face("Inter", 0, 1); c.set_font_size(42); c.set_source_rgb(1, 1, 1); t = u.full[:1].upper(); e = c.text_extents(t); c.move_to(46 - e.width / 2 - e.x_bearing, 46 - e.height / 2 - e.y_bearing); c.show_text(t)
    def tick(s):
        n = time.localtime(); s.time.set_text(time.strftime("%-I:%M", n)); s.date.set_text(time.strftime("%A, %B %-d", n))
        b = next(iter(sorted(glob.glob("/sys/class/power_supply/BAT*/capacity"))), None)
        if DEMO: s.battery.set_text("Battery 82%")
        elif b:
            try: s.battery.set_text(f"Battery {open(b).read().strip()}%")
            except OSError: s.battery.set_text("")
        if s.open and not s.busy and not s.entry.get_text() and time.monotonic() - s.touched > 30: s.show_clock()
        if s.open and not s.busy and Gdk.Keymap.get_default().get_caps_lock_state(): s.say("Caps Lock is on")
        elif s.msg.get_text() == "Caps Lock is on": s.say(" ")
        return True

    # ---- moving between the clock and the password
    def key(s, _, e):
        s.touched = time.monotonic()
        if s.open:
            if e.keyval == Gdk.KEY_Escape: s.show_clock(); return True
            return False
        s.show_login(); ch = chr(Gdk.keyval_to_unicode(e.keyval) or 0)
        if ch.isprintable() and ch != " " and ch != "\0": s.entry.set_text(ch); s.entry.set_position(-1)   # nothing typed is lost
        return True
    def show_login(s):
        s.touched = time.monotonic()
        if s.open: return False
        s.open = True; s.hint.hide(); s.form.show(); s.bg.fade(1); s.pick(s.at); return False
    def show_clock(s):
        s.open = False; s.entry.set_text(""); s.say(" "); s.form.hide(); s.hint.show(); s.bg.fade(0); s.waiting = None
        if s.daemon and s.daemon.get_in_authentication(): s.daemon.cancel_authentication()
        s.prompt = False
    def pick(s, i):
        if not s.users: s.say("No accounts were found on this computer."); return
        s.at = i % len(s.users); s.name.set_text(s.users[s.at].full); s.face.queue_draw(); s.entry.set_text(""); s.say(" "); s.begin(); s.entry.grab_focus()
    def say(s, t): s.msg.set_text(t or " ")

    # ---- LightDM
    def begin(s):
        s.prompt = False; s.waiting = None; s.busy = False; s.entry.set_sensitive(True)
        if s.daemon:
            try: s.daemon.authenticate(s.users[s.at].name)
            except GLib.Error as e: s.say(e.message)
    def on_prompt(s, _, text, kind):
        s.prompt = True; s.entry.set_visibility(kind == LightDM.PromptType.QUESTION)
        if s.waiting is not None: s.answer(s.waiting)
    def submit(s, *_):
        t = s.entry.get_text()
        if s.busy or not s.open: return
        s.busy = True; s.entry.set_sensitive(False); s.say("Checking")
        if DEMO: GLib.timeout_add(900, lambda: s.wrong()); return
        if s.prompt: s.answer(t)
        else: s.waiting = t
    def answer(s, t):
        s.prompt = False; s.waiting = None
        try: s.daemon.respond(t)
        except GLib.Error as e: s.say(e.message); s.begin()
    def on_done(s, g):
        if not g.get_is_authenticated(): s.wrong(); return
        u = s.users[s.at].name
        try: open(s.STATE, "w").write(u)
        except OSError: pass
        try: g.start_session_sync(g.get_default_session_hint() or "xfce")
        except GLib.Error as e: s.say(e.message); s.begin()
    def wrong(s):
        if not s.open: return False
        s.entry.set_text(""); s.begin(); s.entry.grab_focus(); s.say("That password didn't work. Try again."); return False
    def power(s, _b, tip, act):
        s.touched = time.monotonic()
        if act != "suspend" and getattr(s, "armed", None) != (act,):
            s.armed = (act,); s.show_login(); s.say(f"Press {tip} again to confirm. Unsaved work will be lost."); GLib.timeout_add_seconds(6, lambda: setattr(s, "armed", None)); return
        if DEMO: return
        try: getattr(LightDM, act)()
        except GLib.Error as e: s.say(e.message)

if __name__ == "__main__":
    Screen(); Gtk.main()
