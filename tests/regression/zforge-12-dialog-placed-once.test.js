import { describe, it, expect, beforeEach, afterEach } from "vitest";
import { WINDOW_MODES } from "../../lib/extension/window.js";
import { NODE_TYPES } from "../../lib/extension/tree.js";
import { WindowType } from "../mocks/gnome/Meta.js";
import {
  createMockWindow,
  createWindowManagerFixture,
  getWorkspaceAndMonitor,
} from "../mocks/helpers/index.js";

/**
 * Zforge#12: Sublime Text's Save dialog, taller than Sublime, overlapped the windows
 * above it, and every focus change moved it between two places. processFloats runs
 * on every render and recentred any transient dialog over a tiled neighbour, also
 * a modal dialog GNOME attaches to its parent (which Mutter places and keeps there)
 * and a dialog the user had dragged away. Now attached dialogs are left to Mutter
 * and any other dialog is placed only once, when it first appears.
 */
describe("Zforge#12: Zforge places a dialog once, and never an attached one", () => {
  let ctx;
  let parent;
  let neighbor;

  beforeEach(() => {
    ctx = createWindowManagerFixture();
    parent = createMockWindow({
      id: 4001,
      title: "Sublime",
      rect: { x: 0, y: 0, width: 960, height: 1080 },
    });
    neighbor = createMockWindow({
      id: 4002,
      title: "Tabby",
      rect: { x: 960, y: 0, width: 960, height: 1080 },
    });
    const { monitor } = getWorkspaceAndMonitor(ctx);
    for (const w of [parent, neighbor]) {
      ctx.tree.createNode(monitor.nodeValue, NODE_TYPES.WINDOW, w).mode = WINDOW_MODES.TILE;
    }
  });

  afterEach(() => ctx.cleanup());

  function dialog(params) {
    const w = createMockWindow({
      title: "Save File",
      window_type: WindowType.MODAL_DIALOG,
      transient_for: parent,
      rect: { x: 800, y: 400, width: 400, height: 300 },
      ...params,
    });
    const { monitor } = getWorkspaceAndMonitor(ctx);
    ctx.tree.createNode(monitor.nodeValue, NODE_TYPES.WINDOW, w);
    return w;
  }

  it("leaves a dialog attached to its parent where GNOME put it, render after render", () => {
    const d = dialog({ id: 4003, attached_dialog: true });

    for (let i = 0; i < 3; i++) ctx.windowManager.processFloats();

    expect(d.get_frame_rect().x).toBe(800);
    expect(d.get_frame_rect().y).toBe(400);
  });

  it("places a detached dialog over its parent once, then leaves it where the user drags it", () => {
    const d = dialog({ id: 4004 });

    ctx.windowManager.processFloats();
    expect(d.get_frame_rect().x).toBe(280); // centred over the parent: (960 - 400) / 2

    d.move_frame(true, 1200, 500); // the user drags it over the neighbour
    ctx.windowManager.processFloats();
    ctx.windowManager.processFloats();

    expect(d.get_frame_rect().x).toBe(1200);
    expect(d.get_frame_rect().y).toBe(500);
  });
});
