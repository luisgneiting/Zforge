import { describe, it, expect, beforeEach, vi } from "vitest";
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
 * Zforge#10: Chrome | Sublime | Chrome, the first two in a split container. Dropping
 * the right-hand Chrome on the middle of the other (centre layout: tabbed) turned the
 * whole container into the tab group, Sublime included, and the preview covered the
 * whole container. Now only the two windows are grouped, in the target's place, and
 * the preview covers the target window.
 */
describe("Zforge#10: a centre drop groups just the two windows", () => {
  let ctx;
  let monitor;

  beforeEach(() => {
    ctx = createWindowManagerFixture({ settings: { "dnd-center-layout": "tabbed" } });
    monitor = getWorkspaceAndMonitor(ctx).monitor;
    monitor.layout = LAYOUT_TYPES.HSPLIT;
  });

  const wm = () => ctx.windowManager;

  function win(parent, rect) {
    const node = new Node(
      NODE_TYPES.WINDOW,
      createMockWindow({ rect: new Rectangle(rect), workspace: ctx.workspaces[0] })
    );
    node.mode = WINDOW_MODES.TILE;
    parent.appendChild(node);
    return node;
  }

  function con(parent, layout) {
    const node = new Node(NODE_TYPES.CON, new Bin());
    node.layout = layout;
    parent.appendChild(node);
    return node;
  }

  function layout() {
    const left = con(monitor, LAYOUT_TYPES.HSPLIT);
    const chrome1 = win(left, { x: 0, y: 0, width: 500, height: 1080 });
    const sublime = win(left, { x: 500, y: 0, width: 500, height: 1080 });
    const right = con(monitor, LAYOUT_TYPES.VSPLIT);
    const chrome2 = win(right, { x: 1000, y: 0, width: 920, height: 1080 });
    chrome2.mode = WINDOW_MODES.GRAB_TILE;
    setPointer(250, 540); // middle of chrome1
    wm().nodeWinAtPointer = chrome1;
    return { left, chrome1, sublime, chrome2 };
  }

  it("tabs the two Chromes and leaves Sublime Text out", () => {
    const { left, chrome1, sublime, chrome2 } = layout();

    wm().moveWindowToPointer(chrome2, false);

    const [group, rest] = left.childNodes;
    expect(rest).toBe(sublime);
    expect(group.nodeType).toBe(NODE_TYPES.CON);
    expect(group.layout).toBe(LAYOUT_TYPES.TABBED);
    expect(group.childNodes).toEqual([chrome1, chrome2]);
    expect(left.layout).toBe(LAYOUT_TYPES.HSPLIT);
  });

  it("previews over the target window, not the whole container", () => {
    const { chrome2 } = layout();
    ctx.settings.get_boolean.mockImplementation((key) => key === "preview-hint-enabled");
    const previewHint = {
      set_style_class_name: vi.fn(),
      set_position: vi.fn(),
      set_size: vi.fn(),
      show: vi.fn(),
      hide: vi.fn(),
    };
    chrome2.previewHint = previewHint;

    wm().moveWindowToPointer(chrome2, true);

    expect(previewHint.show).toHaveBeenCalled();
    expect(previewHint.set_style_class_name).toHaveBeenCalledWith("window-tilepreview-tabbed");
    expect(previewHint.set_position).toHaveBeenCalledWith(0, 0);
    expect(previewHint.set_size).toHaveBeenCalledWith(500, 1080);
  });

  it("a container holding only the target still becomes the group itself", () => {
    const left = con(monitor, LAYOUT_TYPES.VSPLIT);
    left.rect = { x: 0, y: 0, width: 960, height: 1080 };
    const target = win(left, { x: 0, y: 0, width: 960, height: 1080 });
    const dragged = win(monitor, { x: 960, y: 0, width: 960, height: 1080 });
    dragged.mode = WINDOW_MODES.GRAB_TILE;
    setPointer(480, 540);
    wm().nodeWinAtPointer = target;

    wm().moveWindowToPointer(dragged, false);

    expect(left.layout).toBe(LAYOUT_TYPES.TABBED);
    expect(left.childNodes).toEqual([target, dragged]);
  });
});
