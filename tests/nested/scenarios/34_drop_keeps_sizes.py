#!/usr/bin/env python3
"""A drag and drop keeps the window sizes the user set (Zforge#9).

Dropping a window next to another reset the shares of the split it was dropped into and of the one
it left, so every window in both came out the same size.

  34.1  A 20% | B 80%; C opens under A; drag C to B's right edge: A keeps 20%, B and C 40% each
  34.2  A | B | C, none resized; drag A to C's right edge: all three still a third (a guard)

Run on a fresh sandbox:  sandbox/launch.sh && scenarios/34_drop_keeps_sizes.py
"""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import harness as h  # noqa: E402

TOL = 0.03      # of the work area's width (gaps and borders)


def new_window():
    known = {w["id"] for w in h.windows()}
    h.open_editor()
    return next(w for w in h.windows() if w["id"] not in known)


def command(win_id, cmd):
    h.js(f"""(() => {{ global.display.list_all_windows().find(w => w.get_id() === {win_id})
        .activate(global.get_current_time()); {h.WM}.command({cmd}); return "ok"; }})()""")
    time.sleep(1.0)


def drop_on_right_edge(dragged_id, target_id):
    t = h.find(h.windows(), target_id)
    h.drag_window(dragged_id, t["x"] + t["w"] - 40, t["y"] + t["h"] // 2)


def widths(ids):
    ws = h.windows()
    return [h.find(ws, i)["w"] / h.monitor_size()[0] for i in ids]


def check(name, ids, expected):
    got = widths(ids)
    ok = all(abs(g - e) < TOL for g, e in zip(got, expected)) and not h.layout_problems()
    print(f"  {'PASS' if ok else 'FAIL'}  {name}: widths {[round(g, 3) for g in got]}, "
          f"expected {expected}")
    print(f"          after: {h.tree_summary()}")
    h.close_windows()
    time.sleep(1.0)
    return ok


def main():
    if h.windows():
        raise SystemExit("sandbox must be fresh (no windows); run sandbox/launch.sh first")
    h.set_forge_setting("auto-split-enabled", False)
    r = []

    # 34.1
    a, b = new_window(), new_window()
    a, b = sorted([a, b], key=lambda w: w["x"])
    h.drag_edge(a["id"], "right", -int(h.monitor_size()[0] * 0.3))
    command(a["id"], '{name: "Split", orientation: "vertical"}')
    c = new_window()                                  # joins A's container, under A
    h.settle()
    print(f"before: {h.tree_summary()} widths {[round(x, 3) for x in widths([a['id'], b['id'], c['id']])]}")
    drop_on_right_edge(c["id"], b["id"])
    r.append(check("34.1 C dropped on B's right edge", [a["id"], b["id"], c["id"]], [0.2, 0.4, 0.4]))

    # 34.2
    a, b, c = new_window(), new_window(), new_window()
    a, b, c = sorted([a, b, c], key=lambda w: w["x"])
    drop_on_right_edge(a["id"], c["id"])
    r.append(check("34.2 nothing resized: still equal", [a["id"], b["id"], c["id"]], [1 / 3] * 3))

    sys.exit(h.summary(r))


main()
