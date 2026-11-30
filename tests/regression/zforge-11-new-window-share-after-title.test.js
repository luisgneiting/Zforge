import { describe, it, expect, beforeEach, afterEach, vi } from "vitest";
import { WINDOW_MODES } from "../../lib/extension/window.js";
import { NODE_TYPES, LAYOUT_TYPES } from "../../lib/extension/tree.js";
import {
  createMockWindow,
  createWindowManagerFixture,
  getWorkspaceAndMonitor,
} from "../mocks/helpers/index.js";
import { WindowType } from "../mocks/gnome/Meta.js";

/**
 * Zforge#11: Nautilus left alone on a workspace (percent 1 after its neighbours
 * closed), then a terminal opened there: 67% / 33% instead of half each. On
 * Wayland a new window has no title yet when it is tracked, which counts as
 * floating, so it got no share of the split (percent 0, laid out as 1/n next to
 * 1). It now gets its share in window-create-queue, once it has a title.
 */
describe("Zforge#11: a window without a title yet still gets its share", () => {
  let ctx;
  let monitor;
  let nodeA;

  beforeEach(() => {
    ctx = createWindowManagerFixture();
    ctx.display.get_current_monitor.mockReturnValue(0);
    monitor = getWorkspaceAndMonitor(ctx).monitor;
    monitor.layout = LAYOUT_TYPES.HSPLIT;
    monitor.rect = { x: 0, y: 0, width: 1920, height: 1080 };
    const winA = createMockWindow({ id: "A", workspace: ctx.workspaces[0], monitor: 0 });
    nodeA = ctx.tree.createNode(monitor.nodeValue, NODE_TYPES.WINDOW, winA);
    nodeA.mode = WINDOW_MODES.TILE;
    nodeA.percent = 1.0; // left alone after its neighbours closed
    ctx.tree.attachNode = nodeA;
  });

  afterEach(() => ctx.cleanup());

  const wm = () => ctx.windowManager;

  /** Track `metaWindow`, give it `title` (as Wayland does a moment later), run the queue. */
  function open(metaWindow, title) {
    const queued = [];
    vi.spyOn(wm(), "queueEvent").mockImplementation((e) => queued.push(e));
    vi.spyOn(wm(), "renderTree").mockImplementation(() => {});
    wm().trackWindow(null, metaWindow);
    metaWindow.title = title;
    queued.filter((e) => e.name === "window-create-queue").forEach((e) => e.callback());
    return ctx.tree.findNode(metaWindow);
  }

  it("a terminal opened next to a window at 100% gets half", () => {
    const term = createMockWindow({ id: "T", title: null, workspace: ctx.workspaces[0] });

    const nodeT = open(term, "Terminal");

    expect(nodeT.percent).toBeCloseTo(0.5);
    expect(nodeA.percent).toBeCloseTo(0.5);
  });

  it("a dialog still takes no share once it has a title", () => {
    const dialog = createMockWindow({
      id: "D",
      title: null,
      workspace: ctx.workspaces[0],
      window_type: WindowType.DIALOG,
    });

    const nodeD = open(dialog, "Save");

    expect(nodeD.percent).toBe(0);
    expect(nodeA.percent).toBe(1.0);
  });
});
