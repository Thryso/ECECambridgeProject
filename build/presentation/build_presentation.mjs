import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { Presentation, PresentationFile } from "file:///C:/Users/51405/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs";

const here = path.dirname(fileURLToPath(import.meta.url));
const projectRoot = path.resolve(here, "../..");
const outputPath = path.join(projectRoot, "deliverables/Robot_Navigation_Project_Presentation.pptx");

const W = 1280;
const H = 720;
const C = {
  white: "#FFFFFF",
  ink: "#101318",
  muted: "#596273",
  light: "#F2F4F7",
  panel: "#E9EDF2",
  rule: "#B8C0CB",
  blue: "#3D8DFF",
  cyan: "#6DCBF4",
  green: "#18A44B",
  red: "#D8262C",
  orange: "#F59E0B",
  navy: "#17365D",
};

const deck = Presentation.create({ slideSize: { width: W, height: H } });

function pos(position) {
  return {
    left: position.x,
    top: position.y,
    width: position.width,
    height: position.height,
  };
}

function addShape(slide, geometry, position, fill = C.white, line = "none", name = "") {
  const lineSpec = line === "none" ? { style: "solid", fill: "none", width: 0 } : line;
  const shape = slide.shapes.add({ geometry, position: pos(position), fill, line: lineSpec });
  if (name) shape.name = name;
  return shape;
}

function addText(slide, text, position, style = {}, name = "") {
  const shape = slide.shapes.add({
    geometry: "rect",
    position: pos(position),
    fill: "none",
    line: { style: "solid", fill: "none", width: 0 },
  });
  if (name) shape.name = name;
  shape.text = text;
  shape.text.style = {
    typeface: "Arial",
    fontSize: 22,
    color: C.ink,
    verticalAlignment: "middle",
    autoFit: "shrinkText",
    ...style,
  };
  return shape;
}

function addTitle(slide, title, section, number) {
  addText(slide, section.toUpperCase(), { x: 64, y: 30, width: 420, height: 25 }, {
    fontSize: 15, bold: true, color: C.blue, characterSpacing: 2,
  }, `Section ${number}`);
  addText(slide, title, { x: 64, y: 62, width: 1120, height: 70 }, {
    fontSize: 46, bold: true, color: C.ink, verticalAlignment: "top",
  }, `Slide ${number} title`);
  addShape(slide, "rect", { x: 64, y: 137, width: 1152, height: 2 }, C.rule, "none", "Title rule");
}

function addFooter(slide, number, label = "Robot Navigation · Pure PPO") {
  addText(slide, label, { x: 64, y: 683, width: 500, height: 18 }, {
    fontSize: 12, color: C.muted,
  }, "Footer label");
  addText(slide, String(number).padStart(2, "0"), { x: 1154, y: 680, width: 62, height: 22 }, {
    fontSize: 13, bold: true, color: C.muted, alignment: "right",
  }, "Slide number");
}

function addNotes(slide, lines) {
  slide.speakerNotes.textFrame.setText(`[Sources]\n${lines.map((s) => `- ${s}`).join("\n")}\n[/Sources]`);
  slide.speakerNotes.setVisible(true);
}

async function bytes(rel) {
  return fs.readFile(path.join(projectRoot, rel));
}

async function addImage(slide, rel, position, alt, fit = "contain") {
  const image = slide.images.add({
    blob: await bytes(rel),
    contentType: "image/png",
    alt,
    fit,
    position: pos(position),
  });
  return image;
}

function addMetric(slide, x, y, width, value, label, accent = C.blue) {
  addShape(slide, "rect", { x, y, width, height: 126 }, C.light, "none", `${label} metric panel`);
  addShape(slide, "rect", { x, y, width: 8, height: 126 }, accent, "none", `${label} accent`);
  addText(slide, value, { x: x + 26, y: y + 15, width: width - 42, height: 58 }, {
    fontSize: 43, bold: true, color: accent, verticalAlignment: "bottom",
  }, `${label} value`);
  addText(slide, label, { x: x + 28, y: y + 78, width: width - 44, height: 28 }, {
    fontSize: 17, bold: true, color: C.ink, verticalAlignment: "top",
  }, `${label} label`);
}

function addPill(slide, text, x, y, width, fill, color = C.white) {
  addShape(slide, "roundRect", { x, y, width, height: 34 }, fill, "none", `${text} pill`);
  addText(slide, text, { x: x + 10, y: y + 2, width: width - 20, height: 30 }, {
    fontSize: 14, bold: true, color, alignment: "center",
  }, `${text} pill text`);
}

// Slide 1 — cover
{
  const slide = deck.slides.add();
  slide.background.fill = C.white;
  addText(slide, "ROBOT NAVIGATION", { x: 64, y: 52, width: 420, height: 28 }, {
    fontSize: 16, bold: true, color: C.blue, characterSpacing: 2,
  }, "Cover eyebrow");
  addText(slide, "Robot Obstacle\nAvoidance and\nPath Planning", { x: 64, y: 105, width: 560, height: 265 }, {
    fontSize: 66, bold: true, color: C.ink, verticalAlignment: "top",
  }, "Deck title");
  addText(slide, "Pure PPO control with classical planning baselines", { x: 68, y: 390, width: 500, height: 50 }, {
    fontSize: 25, color: C.muted, verticalAlignment: "top",
  }, "Cover subtitle");
  addPill(slide, "MiniGrid Dynamic Obstacles 6×6", 68, 468, 328, C.navy);
  addShape(slide, "roundRect", { x: 642, y: 70, width: 574, height: 536 }, C.light, "none", "Cover image frame");
  await addImage(slide, "figures/planner_comparison.png", { x: 668, y: 101, width: 522, height: 470 }, "Comparison of A-star, dynamic-window, and potential-field planner paths", "contain");
  addText(slide, "Direct actions · no scripted controller · no safety override", { x: 66, y: 623, width: 650, height: 34 }, {
    fontSize: 18, bold: true, color: C.ink,
  }, "Cover claim");
  addText(slide, "ECE Cambridge Project", { x: 986, y: 650, width: 230, height: 22 }, {
    fontSize: 13, color: C.muted, alignment: "right",
  }, "Cover footer");
  addNotes(slide, [
    path.join(projectRoot, "deliverables/Robot_Navigation_Project_Report.docx"),
    path.join(projectRoot, "figures/planner_comparison.png"),
    path.join(projectRoot, "results/ppo_pure_training.json"),
  ]);
}

// Slide 2 — problem and data generation
{
  const slide = deck.slides.add();
  slide.background.fill = C.white;
  addTitle(slide, "A small grid still poses a hard control problem", "Problem & data", 2);
  addMetric(slide, 64, 176, 330, "6 × 6", "dynamic grid world", C.blue);
  addMetric(slide, 415, 176, 330, "7 × 7 × 3", "symbolic local observation", C.cyan);
  addMetric(slide, 766, 176, 330, "3", "direct actions", C.orange);
  addText(slide, "left · right · forward", { x: 860, y: 275, width: 210, height: 24 }, {
    fontSize: 14, color: C.muted, alignment: "center",
  }, "Action labels");
  addShape(slide, "roundRect", { x: 64, y: 336, width: 1032, height: 248 }, C.light, "none", "Online data panel");
  addText(slide, "Where does the experiment data come from?", { x: 96, y: 364, width: 720, height: 44 }, {
    fontSize: 29, bold: true, color: C.ink,
  }, "Data question");
  addText(slide,
    "The agent generates its own training data by interacting with MiniGrid. Each environment step produces an observation, selected action, reward, termination signal, and next observation. Eight environments run in parallel; there is no offline demonstration dataset.",
    { x: 96, y: 420, width: 925, height: 110 },
    { fontSize: 22, color: C.ink, verticalAlignment: "top" },
    "Online data explanation"
  );
  addPill(slide, "ONLINE INTERACTION", 96, 536, 205, C.green);
  addPill(slide, "NO SCRIPTED LABELS", 316, 536, 205, C.navy);
  addPill(slide, "MOVING OBSTACLES", 536, 536, 205, C.orange);
  addFooter(slide, 2);
  addNotes(slide, [
    path.join(projectRoot, "robot_navigation.py"),
    path.join(projectRoot, "results/ppo_pure_training.json"),
    path.join(projectRoot, "deliverables/Robot_Navigation_Project_Report.docx"),
  ]);
}

// Slide 3 — direct PPO architecture
{
  const slide = deck.slides.add();
  slide.background.fill = C.white;
  addTitle(slide, "Every executed action comes directly from PPO", "Policy architecture", 3);

  const xs = [64, 350, 636, 922];
  for (let i = 0; i < 3; i++) {
    addShape(slide, "rect", { x: xs[i] + 232, y: 302, width: 54, height: 5 }, C.blue, "none", `Connector ${i + 1}`);
    addShape(slide, "chevron", { x: xs[i] + 270, y: 289, width: 24, height: 31 }, C.blue, "none", `Arrow ${i + 1}`);
  }

  const stages = [
    ["01", "OBSERVE", "7×7×3 symbolic grid", C.blue],
    ["02", "ENCODE", "Conv 16→32\n96 features", C.cyan],
    ["03", "PREDICT", "Actor probabilities\n+ critic V(s)", C.orange],
    ["04", "ACT", "env.step(action)", C.green],
  ];
  stages.forEach(([n, head, body, accent], i) => {
    addShape(slide, "roundRect", { x: xs[i], y: 215, width: 240, height: 196 }, C.light, "none", `${head} stage`);
    addShape(slide, "ellipse", { x: xs[i] + 20, y: 234, width: 48, height: 48 }, accent, "none", `${head} number circle`);
    addText(slide, n, { x: xs[i] + 20, y: 237, width: 48, height: 42 }, {
      fontSize: 17, bold: true, color: C.white, alignment: "center",
    }, `${head} number`);
    addText(slide, head, { x: xs[i] + 82, y: 238, width: 135, height: 36 }, {
      fontSize: 22, bold: true, color: C.ink,
    }, `${head} heading`);
    addText(slide, body, { x: xs[i] + 22, y: 302, width: 196, height: 77 }, {
      fontSize: 19, color: C.ink, alignment: "center",
    }, `${head} detail`);
  });

  addShape(slide, "roundRect", { x: 64, y: 459, width: 1144, height: 155 }, C.navy, "none", "Direct action proof panel");
  addText(slide, "0", { x: 95, y: 476, width: 130, height: 70 }, {
    fontSize: 59, bold: true, color: C.cyan, alignment: "center",
  }, "Override count");
  addText(slide, "proposed-vs-executed action differences", { x: 245, y: 484, width: 430, height: 40 }, {
    fontSize: 23, bold: true, color: C.white,
  }, "Override label");
  addText(slide, "Measured across 2,970 actions in the 200-seed formal evaluation. No scripted controller, action mask, or safety shield changes the action.", { x: 245, y: 530, width: 840, height: 55 }, {
    fontSize: 18, color: C.white, verticalAlignment: "top",
  }, "Direct action proof");
  addFooter(slide, 3);
  addNotes(slide, [
    path.join(projectRoot, "robot_navigation.py"),
    path.join(projectRoot, "results/policy_evaluation.json"),
    path.join(projectRoot, "results/ppo_pure_training.json"),
  ]);
}

// Slide 4 — training mechanics
{
  const slide = deck.slides.add();
  slide.background.fill = C.white;
  addTitle(slide, "One rollout becomes 80 PPO updates", "PPO training mechanics", 4);

  addShape(slide, "rect", { x: 365, y: 306, width: 68, height: 5 }, C.blue, "none", "Collect-learn connector");
  addShape(slide, "chevron", { x: 415, y: 292, width: 26, height: 34 }, C.blue, "none", "Collect-learn arrow");
  addShape(slide, "rect", { x: 787, y: 306, width: 68, height: 5 }, C.blue, "none", "Learn-repeat connector");
  addShape(slide, "chevron", { x: 837, y: 292, width: 26, height: 34 }, C.blue, "none", "Learn-repeat arrow");

  const cards = [
    { x: 64, n: "01", title: "COLLECT", value: "8 × 256", sub: "2,048 transitions", body: "Eight environments share one PPO policy and each contributes 256 time steps.", color: C.blue },
    { x: 440, n: "02", title: "LEARN", value: "8 × 10", sub: "80 optimizer updates", body: "The rollout is split into eight mini-batches and reused for ten epochs.", color: C.orange },
    { x: 862, n: "03", title: "REPEAT", value: "≈ 196", sub: "rollouts requested", body: "Discard the old buffer, continue with the updated shared policy, and collect again.", color: C.green },
  ];
  cards.forEach((c) => {
    addShape(slide, "roundRect", { x: c.x, y: 184, width: 330, height: 294 }, C.light, "none", `${c.title} card`);
    addText(slide, c.n, { x: c.x + 22, y: 205, width: 50, height: 30 }, { fontSize: 16, bold: true, color: c.color }, `${c.title} number`);
    addText(slide, c.title, { x: c.x + 74, y: 202, width: 210, height: 38 }, { fontSize: 23, bold: true, color: C.ink }, `${c.title} title`);
    addText(slide, c.value, { x: c.x + 24, y: 250, width: 282, height: 67 }, { fontSize: 47, bold: true, color: c.color, alignment: "center" }, `${c.title} value`);
    addText(slide, c.sub, { x: c.x + 24, y: 319, width: 282, height: 34 }, { fontSize: 19, bold: true, color: C.ink, alignment: "center" }, `${c.title} subtitle`);
    addText(slide, c.body, { x: c.x + 26, y: 365, width: 278, height: 78 }, { fontSize: 17, color: C.muted, alignment: "center", verticalAlignment: "top" }, `${c.title} body`);
  });

  addShape(slide, "roundRect", { x: 64, y: 514, width: 1128, height: 117 }, C.navy, "none", "Training total panel");
  addText(slide, "400,000 requested", { x: 94, y: 530, width: 265, height: 38 }, { fontSize: 25, bold: true, color: C.white }, "Requested steps");
  addText(slide, "→", { x: 367, y: 526, width: 44, height: 44 }, { fontSize: 27, bold: true, color: C.cyan, alignment: "center" }, "Requested arrow");
  addText(slide, "401,408 actual transitions", { x: 424, y: 530, width: 330, height: 38 }, { fontSize: 25, bold: true, color: C.white }, "Actual steps");
  addText(slide, "Training uses shaped reward; formal evaluation uses raw MiniGrid reward.", { x: 94, y: 576, width: 950, height: 30 }, { fontSize: 18, color: C.cyan }, "Reward distinction");
  addFooter(slide, 4);
  addNotes(slide, [
    path.join(projectRoot, "results/ppo_pure_training.json"),
    path.join(projectRoot, "robot_navigation.py"),
    path.join(projectRoot, "deliverables/Robot_Navigation_Project_Report.docx"),
  ]);
}

// Slide 5 — training dynamics
{
  const slide = deck.slides.add();
  slide.background.fill = C.white;
  addTitle(slide, "PPO succeeds—but plateaus near 15 actions", "Training analysis", 5);
  addShape(slide, "roundRect", { x: 64, y: 166, width: 760, height: 455 }, C.light, "none", "Training chart frame");
  await addImage(slide, "figures/training_dynamics.png", { x: 79, y: 181, width: 730, height: 425 }, "Four-panel PPO training plot showing return, episode length, policy loss, and value loss", "contain");

  addText(slide, "WHAT THE CURVES SAY", { x: 862, y: 176, width: 328, height: 31 }, { fontSize: 16, bold: true, color: C.blue, characterSpacing: 1 }, "Interpretation heading");
  const bullets = [
    ["RETURN", "Shaped episodic return rises from roughly −8 to +4.57."],
    ["EFFICIENCY", "Episode length settles around 13–15 actions; the 10-step goal is not reached."],
    ["LOSSES", "Policy and value losses diagnose optimization, but held-out outcomes determine quality."],
  ];
  bullets.forEach(([head, body], i) => {
    const y = 225 + i * 118;
    addShape(slide, "ellipse", { x: 862, y: y + 3, width: 16, height: 16 }, i === 1 ? C.orange : C.blue, "none", `${head} bullet`);
    addText(slide, head, { x: 892, y, width: 260, height: 25 }, { fontSize: 17, bold: true, color: C.ink }, `${head} heading`);
    addText(slide, body, { x: 892, y: y + 30, width: 300, height: 72 }, { fontSize: 17, color: C.muted, verticalAlignment: "top" }, `${head} explanation`);
  });
  addShape(slide, "roundRect", { x: 846, y: 570, width: 362, height: 60 }, "#FFF4DA", "none", "Chart status callout");
  addText(slide, "Efficiency trial 3 · pure PPO · not promoted", { x: 864, y: 581, width: 326, height: 36 }, { fontSize: 16, bold: true, color: "#8A5900", alignment: "center" }, "Chart status text");
  addFooter(slide, 5);
  addNotes(slide, [
    path.join(projectRoot, "figures/training_dynamics.png"),
    path.join(projectRoot, "results/ppo_pure_training.json"),
    path.join(projectRoot, "deliverables/Robot_Navigation_Project_Report.docx"),
  ]);
}

// Slide 6 — formal evaluation
{
  const slide = deck.slides.add();
  slide.background.fill = C.white;
  addTitle(slide, "Pure PPO succeeded on all 200 held-out seeds", "Formal evaluation", 6);
  addShape(slide, "roundRect", { x: 64, y: 170, width: 610, height: 422 }, C.light, "none", "Outcome image frame");
  await addImage(slide, "figures/policy_outcomes.png", { x: 79, y: 185, width: 580, height: 392 }, "Random-policy collision beside pure-PPO successful navigation", "contain");

  addMetric(slide, 712, 171, 235, "100%", "success", C.green);
  addMetric(slide, 968, 171, 235, "0", "collisions / freezes", C.red);
  addMetric(slide, 712, 321, 491, "14.85", "mean actions to termination", C.blue);
  addShape(slide, "roundRect", { x: 712, y: 481, width: 491, height: 111 }, C.navy, "none", "Evaluation method panel");
  addText(slide, "RAW REWARD · SEEDS 10,000–10,199", { x: 737, y: 496, width: 440, height: 27 }, { fontSize: 16, bold: true, color: C.cyan, alignment: "center" }, "Evaluation method heading");
  addText(slide, "0 action overrides across 2,970 executed actions", { x: 737, y: 534, width: 440, height: 34 }, { fontSize: 20, bold: true, color: C.white, alignment: "center" }, "Evaluation method detail");
  addFooter(slide, 6);
  addNotes(slide, [
    path.join(projectRoot, "results/policy_evaluation.json"),
    path.join(projectRoot, "figures/policy_outcomes.png"),
    path.join(projectRoot, "models/ppo_pure.zip"),
  ]);
}

// Slide 7 — conclusion and next work
{
  const slide = deck.slides.add();
  slide.background.fill = C.white;
  addTitle(slide, "Safe in simulation; the 10-step objective remains open", "Conclusion", 7);
  addMetric(slide, 64, 176, 346, "200 / 200", "formal successes", C.green);
  addMetric(slide, 431, 176, 346, "1,000 / 1,000", "stress-test successes", C.green);
  addMetric(slide, 798, 176, 346, "0", "action overrides", C.blue);

  addShape(slide, "roundRect", { x: 64, y: 344, width: 535, height: 244 }, C.navy, "none", "Retain panel");
  addText(slide, "RETAIN", { x: 94, y: 370, width: 160, height: 30 }, { fontSize: 17, bold: true, color: C.cyan, characterSpacing: 1 }, "Retain heading");
  addText(slide, "Stable pure-PPO model", { x: 94, y: 413, width: 420, height: 45 }, { fontSize: 31, bold: true, color: C.white }, "Retain title");
  addText(slide, "It already provides collision-free direct navigation and is the final promoted checkpoint.", { x: 94, y: 474, width: 420, height: 77 }, { fontSize: 20, color: C.white, verticalAlignment: "top" }, "Retain body");

  addShape(slide, "roundRect", { x: 625, y: 344, width: 519, height: 244 }, C.light, "none", "Next panel");
  addText(slide, "NEXT", { x: 655, y: 370, width: 160, height: 30 }, { fontSize: 17, bold: true, color: C.orange, characterSpacing: 1 }, "Next heading");
  addText(slide, "Improve efficiency, not safety", { x: 655, y: 413, width: 450, height: 45 }, { fontSize: 29, bold: true, color: C.ink }, "Next title");
  addText(slide, "Recurrent memory · richer observations · hardware-in-the-loop validation", { x: 655, y: 478, width: 440, height: 68 }, { fontSize: 20, color: C.muted, verticalAlignment: "top" }, "Next body");
  addText(slide, "Pure PPO learned collision-free navigation online—without a scripted policy or safety intervention.", { x: 110, y: 620, width: 1060, height: 42 }, { fontSize: 23, bold: true, color: C.ink, alignment: "center" }, "Closing statement");
  addFooter(slide, 7);
  addNotes(slide, [
    path.join(projectRoot, "results/policy_evaluation.json"),
    path.join(projectRoot, "results/ppo_stress_evaluation.json"),
    path.join(projectRoot, "results/ppo_pure_training.json"),
    path.join(projectRoot, "deliverables/Robot_Navigation_Project_Report.docx"),
  ]);
}

const pptx = await PresentationFile.exportPptx(deck);
await pptx.save(outputPath);

console.log(outputPath);
