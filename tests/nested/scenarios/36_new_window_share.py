#!/usr/bin/env python3
"""A new window next to a window left alone gets half the space (Zforge#11).

On Wayland a new window has no title yet when Forge tracks it, which counted as a window that
floats, so it got no share of the split. Next to a window left alone at 100% (its neighbours
closed) it came out at a third.

  36.1  A | B, resize, close B, open C (auto-split on): A and C half each
  36.2  the same with auto-split off
  36.3  A 65% | B 35%, open C: C gets a third, A and B keep their proportion

Run on a fresh sandbox:  sandbox/launch.sh && scenarios/36_new_window_share.py
"""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import harness as h  # noqa: E402

TOL = 0.03


def new_window():
    known = {w["id"] for w in h.windows()}
    h.open_editor()
    time.sleep(1.0)
    h.settle()
    return next(w for w in h.windows() if w["id"] not in known)


def close(wid):
    h.js(f"""(() => {{ global.display.list_all_windows().find(w => w.get_id() === {wid})
        .delete(global.get_current_time()); return "ok"; }})()""")
    time.sleep(1.5)
    h.settle()


def activate(wid):
    h.js(f"""(() => {{ global.display.list_all_windows().find(w => w.get_id() === {wid})
        .activate(global.get_current_time()); return "ok"; }})()""")
    time.sleep(0.5)


def width(wid):
    return h.find(h.windows(), wid)["w"] / h.monitor_size()[0]


def resized_pair():
    a, b = new_window(), new_window()
    a, b = sorted([a, b], key=lambda w: w["x"])
    h.drag_edge(a["id"], "right", int(h.monitor_size()[0] * 0.15))
    h.settle()
    return a, b


def report(name, ok, detail):
    print(f"  {'PASS' if ok else 'FAIL'}  {name}: {detail}")
    print(f"          after: {h.tree_summary()}")
    h.close_windows()
    time.sleep(1.0)
    return ok


def alone_then_open(name, auto_split):
    h.set_forge_setting("auto-split-enabled", auto_split)
    a, b = resized_pair()
    close(b["id"])
    activate(a["id"])
    c = new_window()
    wa, wc = width(a["id"]), width(c["id"])
    return report(name, abs(wa - 0.5) < TOL and abs(wc - 0.5) < TOL,
                  f"A {wa:.3f}, C {wc:.3f} (want 0.5 each)")


def main():
    if h.windows():
        raise SystemExit("sandbox must be fresh (no windows); run sandbox/launch.sh first")
    r = [alone_then_open("36.1 window left alone, then one opens (auto-split on)", True),
         alone_then_open("36.2 window left alone, then one opens (auto-split off)", False)]

    a, b = resized_pair()
    wa0, wb0 = width(a["id"]), width(b["id"])
    activate(b["id"])
    c = new_window()
    wa, wb, wc = width(a["id"]), width(b["id"]), width(c["id"])
    ok = abs(wc - 1 / 3) < TOL and abs(wa / wb - wa0 / wb0) < 0.1
    r.append(report("36.3 A 65% | B 35%, then C opens", ok,
                    f"A {wa:.3f}, B {wb:.3f}, C {wc:.3f} (C a third, A:B {wa0 / wb0:.2f} -> {wa / wb:.2f})"))
    sys.exit(h.summary(r))


main()
