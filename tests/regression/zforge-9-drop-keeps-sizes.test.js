import { describe, it, expect, beforeEach } from "vitest";
import { Node, NODE_TYPES, LAYOUT_TYPES } from "../../lib/extension/tree.js";
import { WINDOW_MODES } from "../../lib/extension/window.js";
import {
  createMockWindow,
  createWindowManagerFixture,
  getWorkspaceAndMonitor,
  setPointer,
} from "../mocks/helpers/index.js";
import { Rectangle } from "../mocks/gnome/Meta.js";
import { Bin } from "../mocks/gnome/St.js";

/**
 * Zforge#9: a drag and drop reset the percents of the split the window was
 * dropped into and of the one it left, so every window in both came out equal.
 * A 20% | B 80%, with C opened under A, then C dropped on B's right edge gave
 * A, B and C a third each. The dropped window now takes half of the target's
 * share, the other windows keep theirs, and the split it left shares the freed
 * space in proportion.
 */
describe("Zforge#9: a drag and drop keeps the sizes the user set", () => {
  let ctx;
  let monitor;

  beforeEach(() => {
    ctx = createWindowManagerFixture({ settings: { "dnd-center-layout": "SWAP" } });
    monitor = getWorkspaceAndMonitor(ctx).monitor;
    monitor.layout = LAYOUT_TYPES.HSPLIT;
  });

  const wm = () => ctx.windowManager;

  function win(parent, rect, percent = 0) {
    const node = new Node(
      NODE_TYPES.WINDOW,
      createMockWindow({ rect: new Rectangle(rect), workspace: ctx.workspaces[0] })
    );
    node.mode = WINDOW_MODES.TILE;
    node.percent = percent;
    parent.appendChild(node);
    return node;
  }

  function con(parent, layout, percent) {
    const node = new Node(NODE_TYPES.CON, new Bin());
    node.layout = layout;
    node.percent = percent;
    parent.appendChild(node);
    return node;
  }

  function drop(dragged, target, x, y) {
    dragged.mode = WINDOW_MODES.GRAB_TILE;
    setPointer(x, y);
    wm().nodeWinAtPointer = target;
    wm().moveWindowToPointer(dragged, false);
  }

  it("C, from under A, dropped on B's right edge splits B's 80% with it", () => {
    const left = con(monitor, LAYOUT_TYPES.VSPLIT, 0.2);
    const a = win(left, { x: 0, y: 0, width: 384, height: 540 });
    const c = win(left, { x: 0, y: 540, width: 384, height: 540 });
    const b = win(monitor, { x: 384, y: 0, width: 1536, height: 1080 }, 0.8);

    drop(c, b, 1850, 540);

    expect(monitor.childNodes).toEqual([left, b, c]);
    expect(left.percent).toBeCloseTo(0.2);
    expect(b.percent).toBeCloseTo(0.4);
    expect(c.percent).toBeCloseTo(0.4);
    expect(left.childNodes).toEqual([a]);
  });

  it("without resized windows the split stays equal", () => {
    const a = win(monitor, { x: 0, y: 0, width: 640, height: 1080 });
    const b = win(monitor, { x: 640, y: 0, width: 640, height: 1080 });
    const c = win(monitor, { x: 1280, y: 0, width: 640, height: 1080 });

    drop(a, c, 1850, 540);

    expect(monitor.childNodes).toEqual([b, c, a]);
    [a, b, c].forEach((n) => expect(n.percent).toBe(0));
  });

  it("moving a window inside its own split frees its share for the others first", () => {
    const a = win(monitor, { x: 0, y: 0, width: 384, height: 1080 }, 0.2);
    const b = win(monitor, { x: 384, y: 0, width: 576, height: 1080 }, 0.3);
    const c = win(monitor, { x: 960, y: 0, width: 960, height: 1080 }, 0.5);

    drop(a, c, 1850, 540);

    expect(monitor.childNodes).toEqual([b, c, a]);
    expect(b.percent).toBeCloseTo(0.375);
    expect(c.percent).toBeCloseTo(0.3125);
    expect(a.percent).toBeCloseTo(0.3125);
  });

  it("a drop that makes a new container gives it the target's whole share", () => {
    const a = win(monitor, { x: 0, y: 0, width: 384, height: 1080 }, 0.2);
    const b = win(monitor, { x: 384, y: 0, width: 768, height: 1080 }, 0.4);
    const c = win(monitor, { x: 1152, y: 0, width: 768, height: 1080 }, 0.4);

    // Bottom edge of B: B and A stack in a new vertical split in B's place
    drop(a, b, 768, 1050);

    const [newCon, last] = monitor.childNodes;
    expect(last).toBe(c);
    expect(newCon.nodeType).toBe(NODE_TYPES.CON);
    expect(newCon.childNodes).toEqual([b, a]);
    // A's 20% went back to B and C in proportion (half each), then the new
    // container took all of B's share
    expect(newCon.percent).toBeCloseTo(0.5);
    expect(c.percent).toBeCloseTo(0.5);
    expect(b.percent).toBe(0);
    expect(a.percent).toBe(0);
  });
});
