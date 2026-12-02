#!/usr/bin/env python3
"""A modal dialog attached to its parent stays where GNOME puts it (Zforge#12).

Sublime Text's Save dialog is taller than Sublime when Sublime is in the bottom half of a column,
so it overlaps the windows above. Zforge recentred it on every render (every focus change),
although GNOME attaches a modal dialog to its parent (attach-modal-dialogs) and places it itself,
on top of the parent. On the reporter's screen the dialog jumped between two places, one mostly
off the screen, with each focus change.

  37.1  Zforge never moves or resizes the attached Save dialog, from the moment it opens and
        through focus changes to every window (the old code resized it, 1203 -> 726 px wide here,
        and moved it on every render where it overlapped a neighbour)

Needs Sublime Text (runs it in safe mode, on Wayland). Uses a 4K monitor like the report's:
    sandbox/launch.sh 3840x2160 && scenarios/37_attached_dialog.py
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import harness as h  # noqa: E402

SUBLIME = "/opt/sublime_text/sublime_text"


def all_windows():
    return json.loads(h.js("""JSON.stringify(global.display.list_all_windows().map(w => {
      const f = w.get_frame_rect(); return {id: w.get_id(), cls: w.get_wm_class(), title: w.get_title(),
      type: w.get_window_type(), tr: w.get_transient_for()?.get_id() ?? null,
      x: f.x, y: f.y, w: f.width, h: f.height}; }))"""))


def keys(*keyvals):
    ks = ", ".join(hex(k) for k in keyvals)
    h.js(f"""(() => {{ const kb = global.stage.context.get_backend().get_default_seat()
        .create_virtual_device(imports.gi.Clutter.InputDeviceType.KEYBOARD_DEVICE);
        let t = GLib.get_monotonic_time(); const ks = [{ks}];
        for (const k of ks) {{ kb.notify_keyval(t, k, imports.gi.Clutter.KeyState.PRESSED); t += 20000; }}
        for (const k of ks.reverse()) {{ kb.notify_keyval(t, k, imports.gi.Clutter.KeyState.RELEASED); t += 20000; }}
        return "ok"; }})()""")


def activate(wid):
    h.js(f"""(() => {{ global.display.list_all_windows().find(w => w.get_id() === {wid})
        .activate(global.get_current_time()); return "ok"; }})()""")
    time.sleep(1.5)
    h.settle()


def close(wid):
    h.js(f"""(() => {{ global.display.list_all_windows().find(w => w.get_id() === {wid})
        .delete(global.get_current_time()); return "ok"; }})()""")


def main():
    if h.windows():
        raise SystemExit("sandbox must be fresh (no windows); run sandbox/launch.sh first")
    h.require(apps=(SUBLIME,))
    attach = h.js("""new Gio.Settings({schema_id: "org.gnome.mutter"}).get_boolean("attach-modal-dialogs")""")
    if attach is not True:
        print("SKIP: attach-modal-dialogs is off in this session")
        print("RESULT: skipped (attach-modal-dialogs off)")
        sys.exit(h.SKIP)

    h.open_editor()
    h.open_editor()
    h.open_app(SUBLIME, "--safe-mode", "-n", timeout=30)
    time.sleep(3)
    h.open_editor()
    h.settle()
    sub = next(w["id"] for w in all_windows() if (w["cls"] or "").lower().startswith("sublime") and w["type"] == 0)
    time.sleep(2)
    for w in all_windows():                       # the safe-mode notice
        if w["tr"] == sub:
            close(w["id"])
    time.sleep(2)
    a, b, c = [w["id"] for w in all_windows() if w["cls"] == "org.gnome.TextEditor"]
    # The report's layout: HSPLIT[VSPLIT[HSPLIT[A, B] 60%, Sublime 40%], C]
    h.js(f"""(() => {{ const wm = {h.WM}; const t = wm.tree; const mon = {h.HERE};
      const n = (id) => t.findNode(global.display.list_all_windows().find(w => w.get_id() === id));
      const [A, B, C, S] = [n({a}), n({b}), n({c}), n({sub})];
      for (const x of [A, B, C, S]) mon.appendChild(x);
      for (const k of [...mon.childNodes]) if (k.nodeType === "CON") mon.removeChild(k);
      mon.layout = "HSPLIT"; mon.childNodes.forEach((k) => (k.percent = 0));
      t.split(A, 2, true); const left = A.parentNode; left.layout = "VSPLIT";
      t.split(A, 1, true); const top = A.parentNode; top.layout = "HSPLIT"; top.appendChild(B);
      left.appendChild(S); top.percent = 0.6; S.percent = 0.4;
      wm.renderTree("scenario-37"); return "ok"; }})()""")
    time.sleep(2)
    h.settle()
    print(f"layout: {h.tree_summary()}")

    # Record every move/resize request made to a window, from here on
    h.js("""(() => { const P = Meta.Window.prototype; globalThis.__moves = [];
      for (const name of ["move_resize_frame", "move_frame"]) {
        const orig = P[name];
        P[name] = function (...args) { globalThis.__moves.push(this.get_id()); return orig.apply(this, args); };
      }
      return "ok"; })()""")
    for _ in range(6):
        for w in all_windows():                   # the safe-mode notice, whenever it shows
            if w["tr"] == sub and w["title"] != "Save File":
                close(w["id"])
                time.sleep(1.5)
        activate(sub)
        time.sleep(1)
        keys(0xffe3, 0xffe1, 0x53)                # Ctrl+Shift+S: Save As
        time.sleep(3)
        h.settle()
        if any(w["tr"] == sub and w["title"] == "Save File" for w in all_windows()):
            break
    dialog = next((w for w in all_windows() if w["tr"] == sub and w["title"] == "Save File"), None)
    if not dialog:
        print("SKIP: Sublime's Save dialog did not open")
        print("RESULT: skipped (no Save dialog)")
        sys.exit(h.SKIP)

    seen = []
    for wid in (a, b, c, a, sub, b):
        activate(wid)
        d = next(w for w in all_windows() if w["id"] == dialog["id"])
        seen.append((d["x"], d["y"], d["w"], d["h"]))
    moves = h.js(f"globalThis.__moves.filter((id) => id === {dialog['id']}).length")
    ok = moves == 0 and len(set(seen)) == 1
    print(f"  {'PASS' if ok else 'FAIL'}  37.1 the attached Save dialog is left to GNOME: {moves} move/resize "
          f"requests to it; place and size through the focus changes {sorted(set(seen))}")
    sys.exit(h.summary([ok]))


main()
