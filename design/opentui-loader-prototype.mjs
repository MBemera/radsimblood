import { BoxRenderable, TextRenderable } from "@opentui/core";
import { createTestRenderer } from "@opentui/core/testing";
import fs from "node:fs";

const W = 100, H = 34;
const { renderer, renderOnce, captureCharFrame, dispose } = await createTestRenderer({ width: W, height: H, exitOnCtrlC: false });

const bg = "#0b0204";
const crimson = "#e11d48";
const darkRed = "#7f1d1d";
const rose = "#fda4af";
const pale = "#fff1f2";
const ember = "#ff5a3c";
const dim = "#9f6470";
const panel = "#16060b";

const root = new BoxRenderable(renderer, { id: "root", width: "100%", height: "100%", backgroundColor: bg, flexDirection: "column" });
renderer.root.add(root);

function tx(parent, content, fg, opts = {}) {
  const t = new TextRenderable(renderer, { content, fg, ...opts });
  parent.add(t);
  return t;
}
function box(parent, opts) {
  const b = new BoxRenderable(renderer, opts);
  parent.add(b);
  return b;
}

// top drip bar
const top = box(root, { id: "top", height: 2, paddingX: 2, flexDirection: "row", justifyContent: "space-between" });
tx(top, "  ▄██▄  R A D S I M   B L O O D", crimson);
tx(top, "sanguine agent  ·  bbb memory  ·  runpod gpu  ", dim);

const drips = box(root, { id: "drips", height: 2, paddingX: 2 });
tx(drips, "  █      █                 ▄            ▄█   ▄", darkRed);
tx(drips, "  ▀      ▀                 ▀             ▀    ▀", darkRed);

// main area
const main = box(root, { id: "main", flexGrow: 1, flexDirection: "row", paddingX: 2, gap: 2 });

// mascot panel
const mascot = box(main, { id: "mascot", width: 34, backgroundColor: panel, border: true, borderStyle: "rounded", borderColor: crimson, paddingX: 1, flexDirection: "column" });
tx(mascot, "        ▄▄▄▄▄▄▄▄▄", darkRed);
tx(mascot, "      ▄█████████▄", crimson);
tx(mascot, "     █████████████", crimson);
tx(mascot, "    ███████████████", crimson);
tx(mascot, "   ███▄▄████████▄▄███", crimson);
tx(mascot, "   ███  ◉▀▀  ▀▀◉  ███", rose);
tx(mascot, "   ███▄  ▀    ▀  ▄███", crimson);
tx(mascot, "    █████╲  ╱██████", crimson);
tx(mascot, "     █████████████", crimson);
tx(mascot, "      ▀█████████▀", darkRed);
tx(mascot, "       █▄  █  ▄█", crimson);
tx(mascot, "       █   █   █", crimson);
tx(mascot, "       ▀   █   ▀", darkRed);
tx(mascot, "           ▀", darkRed);
tx(mascot, "  SANGUINE WRAITH  //  BBB LINKED", dim);

// right panel
const right = box(main, { id: "right", flexGrow: 1, flexDirection: "column", paddingX: 1, paddingY: 1, gap: 1 });

const word = box(right, { id: "word", flexDirection: "column" });
tx(word, "██████╗  █████╗ ██████╗ ███████╗██╗███╗   ███╗", pale);
tx(word, "██╔══██╗██╔══██╗██╔══██╗██╔════╝██║████╗ ████║", pale);
tx(word, "██████╔╝███████║██║  ██║███████╗██║██╔████╔██║", crimson);
tx(word, "██╔══██╗██╔══██║██║  ██║╚════██║██║██║╚██╔╝██║", crimson);
tx(word, "██║  ██║██║  ██║██████╔╝███████║██║██║ ╚═╝ ██║", crimson);
tx(word, "╚═╝  ╚═╝╚═╝  ╚═╝╚═════╝ ╚══════╝╚═╝╚═╝     ╚═╝", darkRed);
tx(word, " B L O O D   ·   s a n g u i n e   c o d i n g   a g e n t", ember);

const load = box(right, { id: "load", flexDirection: "column", gap: 0 });
tx(load, "  blood transfusion in progress", rose);
tx(load, "  ████████████████████░░░░░░░░░░░░░░░  62%", crimson);
tx(load, "  ▁▂▃▄▅▆▇█▇▆▅▄▃▂▁  reasoning on · skills learning · memory bbb · gpu ready", dim);

const logs = box(right, { id: "logs", flexDirection: "column" });
tx(logs, "  ● bbb recalled 4 memories before tool calls", rose);
tx(logs, "  ● learned procedure: fix build error → 41% faster", rose);
tx(logs, "  ● runpod vllm endpoint wired: https://pod-8000.proxy.runpod.net/v1", rose);
tx(logs, "  ● custom command ready: /standup ({{args}})", rose);

// prompt panel
const prompt = box(root, { id: "prompt", height: 5, marginX: 2, backgroundColor: panel, border: true, borderStyle: "rounded", borderColor: crimson, paddingX: 2, flexDirection: "column" });
tx(prompt, "❯ radsim", crimson);
tx(prompt, "  /skills  /reasoning off  /runpod deploy Qwen3-Coder  /cmd create triage  /help", pale);
tx(prompt, "  type a prompt, or /help for commands, /exit to quit", dim);

const hint = box(root, { id: "hint", height: 1, paddingX: 2, flexDirection: "row", justifyContent: "space-between" });
tx(hint, "  blood remembers. blood learns.", dim);
tx(hint, "  v1.8.0-blood  ", dim);

await renderOnce();
const frame = captureCharFrame();
fs.writeFileSync("/tmp/opencode/blood-design/out/opentui_loader.txt", frame + "\n");
console.log(frame);
await dispose();
