#!/usr/bin/env python3
"""A centre drop groups just the two windows (Zforge#10).

Chrome | Sublime | Chrome, the first two in a split container: dragging the right-hand window onto
the middle of the left-hand one (centre layout: tabbed) turned that whole container into the tab
group, the middle window included, and the preview covered the whole container.

  35.1  HSPLIT[HSPLIT[A, B], VSPLIT[C]]; drag C onto A's middle: TABBED[A, C] next to B, and the
        preview during the drag covers A only
  35.2  HSPLIT[A, B]; drag B onto A's middle: TABBED[A, B] (a guard)

Run on a fresh sandbox:  sandbox/launch.sh && scenarios/35_center_drop_two_windows.py
"""
import json
import os
import sys
import threading
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import harness as h  # noqa: E402


def previews():
    return json.loads(h.js("""JSON.stringify(global.window_group.get_children()
        .filter(a => a.visible && (a.get_style_class_name?.() ?? "").includes("tilepreview"))
        .map(a => [a.get_style_class_name(), Math.round(a.x), Math.round(a.y), Math.round(a.width), Math.round(a.height)]))"""))


def new_windows(n):
    ids = []
    for _ in range(n):
        known = {w["id"] for w in h.windows()}
        h.open_editor()
        ids.append(next(w for w in h.windows() if w["id"] not in known)["id"])
    return ids


def tree_of(build):
    """Put the windows in the tree described by `build` (JS, with A, B, C, mon, t in scope)."""
    h.js(f"""(() => {{ const wm = {h.WM}; const t = wm.tree; const mon = {h.HERE};
      const ids = {json.dumps(IDS)};
      const [A, B, C] = ids.map((id) => t.findNode(global.display.list_all_windows().find(w => w.get_id() === id)));
      for (const x of [A, B, C]) if (x) mon.appendChild(x);
      for (const k of [...mon.childNodes]) if (k.nodeType === "CON") mon.removeChild(k);
      mon.layout = "HSPLIT"; mon.childNodes.forEach((k) => (k.percent = 0));
      {build}
      wm.renderTree("scenario-35"); return "ok"; }})()""")
    time.sleep(1.5)
    h.settle()


def drag_to_middle(dragged_id, target_id):
    """Drag by the title bar to the target's middle; return (previews just before the release)."""
    ws = h.windows()
    w, t = h.find(ws, dragged_id), h.find(ws, target_id)
    x0, y0 = h.title_point(w)
    x1, y1 = t["x"] + t["w"] // 2, t["y"] + t["h"] // 2
    steps = 25
    acts = [("move", x0, y0), ("wait", 100), ("press", 1), ("wait", 100)]
    acts += [("move", x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps) for i in range(1, steps + 1)]
    acts += [("wait", 1500), ("release", 1)]
    box = {}

    def snap():
        time.sleep(2.0)
        box["p"] = previews()
    th = threading.Thread(target=snap)
    th.start()
    h.pointer(acts)
    th.join()
    time.sleep(1.2)
    h.settle()
    return box.get("p", []), t


IDS = []


def main():
    global IDS
    if h.windows():
        raise SystemExit("sandbox must be fresh (no windows); run sandbox/launch.sh first")
    h.set_forge_setting("dnd-center-layout", "tabbed")
    h.set_forge_setting("preview-hint-enabled", True)
    r = []

    IDS = new_windows(3)
    a, b, c = IDS
    tree_of("""t.split(A, 1, true); const left = A.parentNode; left.layout = "HSPLIT"; left.appendChild(B);
               t.split(C, 2, true); C.parentNode.layout = "VSPLIT";""")
    print(f"before: {h.tree_summary()}")
    shown, target = drag_to_middle(c, a)
    tag = lambda i: f"w{i % 1000}"
    want = f"HSPLIT[HSPLIT[TABBED[{tag(a)}, {tag(c)}], {tag(b)}]]"
    got = h.tree_summary()
    tabbed = [p for p in shown if "tabbed" in p[0]]
    covers_a = bool(tabbed) and abs(tabbed[0][3] - target["w"]) < 40
    ok = got == want and covers_a
    print(f"  {'PASS' if ok else 'FAIL'}  35.1 C dropped on A's middle: {got} (want {want}); "
          f"preview {shown}, A is {target['w']} wide")
    r.append(ok)
    h.close_windows()
    time.sleep(1.0)

    IDS = new_windows(2) + [0]
    a, b, _ = IDS
    tree_of("")
    drag_to_middle(b, a)
    got = h.tree_summary()
    ok = got.startswith("HSPLIT[TABBED[") or got.startswith("TABBED[")
    print(f"  {'PASS' if ok else 'FAIL'}  35.2 two windows: {got}")
    r.append(ok)

    sys.exit(h.summary(r))


main()
