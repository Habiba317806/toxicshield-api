// Builds ToxicShield_Presentation.pptx
// Run (from the presentation folder): node build_deck.js
const path = require("path");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.env.PPTX_SKILL_DIR + "/scripts/apply_theme.js");

const OUT = process.env.OUT_FILE || path.join(__dirname, "ToxicShield_Presentation.pptx");

const THEME = {
  name: "ToxicShield",
  headFontFace: "Calibri",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "22243A", lt1: "FFFFFF", dk2: "1E2050", lt2: "F4F3FB",
    accent1: "6C5CE7", accent2: "2F80ED", accent3: "2BA36B",
    accent4: "E08A1E", accent5: "D64545", accent6: "8E5BD9",
    hlink: "6C5CE7", folHlink: "8E5BD9",
  },
};
const HEX = THEME.colors;
const PINK = "D6458E"; // body_shaming - the one category colour outside the theme
const MUTED = "5E6178";
const GRID = "E3E4EE";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5 in
pres.title = "ToxicShield - live Facebook moderation with a hate-speech model";
pres.subject = "Project presentation";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

const LABEL = {
  "Death Threat": C.accent5, "Vulgar Language": C.accent4, "Religious Attack": C.accent6,
  "Ethnicity Discrimination": C.accent2, "body_shaming": PINK, "Non-Toxic": C.accent3,
};

// ---------- layouts ----------
pres.defineSlideMaster({
  title: "TitleDark",
  background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 3.0, w: 11.7, h: 1.2,
        fontSize: 54, bold: true, color: C.background1, align: "center", valign: "middle" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 1.3, y: 4.25, w: 10.7, h: 0.8,
        fontSize: 22, color: "CFCBF7", align: "center", valign: "top" }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "Content",
  background: { color: C.background1 },
  margin: [0.5, 0.6, 0.6, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.85,
        fontSize: 36, bold: true, color: C.text2, align: "left", valign: "middle", margin: 0 }, text: "" } },
    { text: { text: "ToxicShield", options: { x: 0.6, y: 7.0, w: 3, h: 0.3, fontSize: 10, color: MUTED, margin: 0 } } },
  ],
  slideNumber: { x: 12.2, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: MUTED, align: "right" },
});
pres.defineSlideMaster({
  title: "ClosingDark",
  background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 1.2, w: 11.7, h: 1.1,
        fontSize: 48, bold: true, color: C.background1, align: "center", valign: "middle" }, text: "" } },
  ],
});

// ---------- helpers ----------
function card(slide, x, y, w, h, name, fill = C.background2) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12, fill: { color: fill },
    line: { color: fill }, objectName: name });
}
function text(slide, t, opts) {
  slide.addText(t, { isTextBox: true, margin: 0, valign: "top", fontSize: 16, color: C.text1, ...opts });
}
function badge(slide, x, y, d, label, fill, name) {
  slide.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, line: { color: fill }, objectName: name });
  text(slide, label, { x, y, w: d, h: d, fontSize: 18, bold: true, color: C.background1, align: "center", valign: "middle" });
}
function chip(slide, x, y, w, label, fill, name, fontSize = 13) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h: 0.42, rectRadius: 0.2, fill: { color: fill },
    line: { color: fill }, objectName: name });
  text(slide, label, { x, y, w, h: 0.42, fontSize, bold: true, color: C.background1, align: "center", valign: "middle" });
}
function arrow(slide, x, y, w, h, name) {
  // Negative sizes corrupt the file for PowerPoint: draw upward lines with flipV instead.
  const up = h < 0;
  slide.addShape(pres.shapes.LINE, { x, y: up ? y + h : y, w, h: Math.abs(h), flipV: up,
    line: { color: MUTED, width: 1.5, endArrowType: "triangle" }, objectName: name });
}
const chartText = { catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt",
  legendFontFace: "+mn-lt", titleFontFace: "+mn-lt" };

// ===================================================== 1. Title
pres.addSection({ title: "Introduction" });
let s = pres.addSlide({ masterName: "TitleDark", sectionTitle: "Introduction" });
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 6.07, y: 1.15, w: 1.2, h: 1.45, rectRadius: 0.3,
  fill: { color: C.accent1 }, line: { color: C.accent1 }, objectName: "Shield mark" });
text(s, "T", { x: 6.07, y: 1.15, w: 1.2, h: 1.45, fontSize: 48, bold: true, color: C.background1, align: "center", valign: "middle" });
s.addText("ToxicShield", { placeholder: "title" });
s.addText("An AI that finds and hides hate comments on Facebook Pages", { placeholder: "body" });
text(s, "Project presentation  •  Hate Speech Classifier", { x: 0.8, y: 6.3, w: 11.7, h: 0.4, fontSize: 16,
  color: "AEB2D6", align: "center", objectName: "Presenters line" });
s.addNotes("Introduce the project: we trained a hate-speech classifier and turned it into a live service that moderates a real Facebook Page.");

// ===================================================== 2. Problem
s = pres.addSlide({ masterName: "Content", sectionTitle: "Introduction" });
s.addText("Hate comments are a daily problem for Pages", { placeholder: "title" });
const probs = [
  ["1", "Abuse every day", "Creators, businesses and news Pages receive threats, insults and attacks on religion, ethnicity and bodies."],
  ["2", "Manual moderation fails", "Reading every comment takes hours and hurts moderators' mental health. Toxic comments stay up meanwhile."],
  ["3", "Word filters miss meaning", "Built-in filters block fixed words. \"I will find you and hurt you\" contains no bad word at all."],
];
probs.forEach(([n, h, b], i) => {
  const x = 0.6 + i * 4.1;
  card(s, x, 1.6, 3.8, 4.6, `Problem card ${n}`);
  badge(s, x + 0.35, 1.95, 0.75, n, C.accent5, `Problem badge ${n}`);
  text(s, h, { x: x + 0.35, y: 2.95, w: 3.1, h: 0.95, fontSize: 22, bold: true, color: C.text2 });
  text(s, b, { x: x + 0.35, y: 4.05, w: 3.1, h: 1.9, fontSize: 16, color: C.text1 });
});
s.addNotes("Three reasons this matters. The third is key: meaning, not keywords.");

// ===================================================== 3. Solution
pres.addSection({ title: "Solution" });
s = pres.addSlide({ masterName: "Content", sectionTitle: "Solution" });
s.addText("Understand, categorise, hide - automatically", { placeholder: "title" });
const steps = [["Understand", "A fine-tuned DistilBERT model reads each new comment."],
               ["Categorise", "It picks one of six categories, with a confidence score."],
               ["Hide", "Toxic comments above 80% confidence are hidden on the Page within seconds."]];
steps.forEach(([h, b], i) => {
  const y = 1.6 + i * 1.6;
  badge(s, 0.6, y, 0.8, String(i + 1), C.accent1, `Step badge ${i + 1}`);
  text(s, h, { x: 1.65, y: y - 0.02, w: 4.6, h: 0.5, fontSize: 22, bold: true, color: C.text2 });
  text(s, b, { x: 1.65, y: y + 0.5, w: 4.6, h: 0.9, fontSize: 16 });
});
card(s, 6.9, 1.5, 5.8, 4.9, "Categories panel");
text(s, "Six categories", { x: 7.3, y: 1.8, w: 5, h: 0.5, fontSize: 20, bold: true, color: C.text2 });
Object.entries(LABEL).forEach(([name, col], i) => {
  const col2 = i % 2, row = Math.floor(i / 2);
  chip(s, 7.3 + col2 * 2.6, 2.55 + row * 0.75, 2.4, name === "Ethnicity Discrimination" ? "Ethnicity" : name.replace("_", " "),
       col, `Chip ${name}`, 14);
});
text(s, "Humans stay in control: safe mode, adjustable threshold and one-tap unhide.",
  { x: 7.3, y: 4.9, w: 5.0, h: 1.0, fontSize: 16, italic: true, color: MUTED });
s.addNotes("The Ethnicity chip stands for Ethnicity Discrimination. Non-Toxic comments are never touched.");

// ===================================================== 4. Today at a glance
s = pres.addSlide({ masterName: "Content", sectionTitle: "Solution" });
s.addText("What we achieved today", { placeholder: "title" });
const stats = [["6", "categories\ndetected live"], ["68 MB", "deployed model\n(was 268 MB)"],
               ["293 MB", "peak memory\n(free limit 512 MB)"], ["19 / 19", "automated tests\npassing"]];
stats.forEach(([v, l], i) => {
  const x = 0.6 + i * 3.05;
  card(s, x, 1.6, 2.85, 2.6, `Stat card ${i + 1}`);
  text(s, v, { x, y: 1.95, w: 2.85, h: 1.0, fontSize: 48, bold: true, color: C.accent1, align: "center" });
  text(s, l, { x: x + 0.25, y: 3.05, w: 2.35, h: 0.9, fontSize: 15, color: MUTED, align: "center" });
});
const done = ["Model running locally", "REST API (FastAPI)", "Facebook webhook", "Model compressed (ONNX int8)",
              "Free cloud deployment", "Meta app live", "Dataset audit + evaluation", "Flutter app plan"];
done.forEach((d, i) => {
  const col = i % 4, row = Math.floor(i / 4);
  const x = 0.6 + col * 3.05, y = 4.7 + row * 0.95;
  badge(s, x, y, 0.5, "✓", C.accent3, `Done badge ${i + 1}`);
  text(s, d, { x: x + 0.65, y, w: 2.3, h: 0.5, fontSize: 15, valign: "middle" });
});
s.addNotes("Headline numbers. Every item in the bottom grid was built and verified today.");

// ===================================================== 5. Architecture
pres.addSection({ title: "How it works" });
s = pres.addSlide({ masterName: "Content", sectionTitle: "How it works" });
s.addText("How a comment gets hidden", { placeholder: "title" });
function node(x, y, w, h, title, sub, fill, name) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12, fill: { color: fill }, line: { color: fill }, objectName: name });
  text(s, [{ text: title, options: { bold: true, fontSize: 18, breakLine: true } }, { text: sub, options: { fontSize: 14 } }],
    { x: x + 0.15, y, w: w - 0.3, h, color: C.background1, align: "center", valign: "middle" });
}
node(0.6, 1.7, 2.5, 1.5, "Facebook Page", "someone comments", C.accent2, "Node Facebook");
node(3.7, 1.7, 2.6, 1.5, "Meta webhook", "signed request", "4A5BBF", "Node Webhook");
node(6.9, 1.5, 5.8, 1.9, "ToxicShield API", "FastAPI on Render  •  checks signature  •  classifies  •  decides", C.text2, "Node API");
node(6.9, 4.3, 2.75, 1.5, "Model", "DistilBERT, ONNX int8", C.accent1, "Node Model");
node(9.95, 4.3, 2.75, 1.5, "Graph API", "is_hidden = true", "4A5BBF", "Node Graph");
node(0.6, 4.3, 2.5, 1.5, "GitHub", "private repo", MUTED, "Node GitHub");
arrow(s, 3.1, 2.45, 0.6, 0, "Arrow FB to webhook");
arrow(s, 6.3, 2.45, 0.6, 0, "Arrow webhook to API");
arrow(s, 8.27, 3.4, 0, 0.9, "Arrow API to model");
arrow(s, 11.32, 3.4, 0, 0.9, "Arrow API to Graph");
arrow(s, 3.1, 5.05, 3.8, -1.65, "Arrow GitHub to API");
text(s, "push = auto-deploy", { x: 4.6, y: 4.75, w: 2.2, h: 0.35, fontSize: 13, color: MUTED });
text(s, "Under 30 seconds from comment to hidden. Comments by the Page itself are ignored.",
  { x: 0.6, y: 6.25, w: 12.1, h: 0.5, fontSize: 16, color: MUTED });
s.addNotes("Walk the arrows left to right. The HMAC signature proves the request came from Meta.");

// ===================================================== 6. Compression chart
s = pres.addSlide({ masterName: "Content", sectionTitle: "How it works" });
s.addText("Shrinking the model to fit a free server", { placeholder: "title" });
s.addChart(pres.charts.BAR, [
  { name: "Original (PyTorch)", labels: ["Model file", "RAM at startup", "Peak RAM"], values: [268, 634, 1882] },
  { name: "Compressed (ONNX int8)", labels: ["Model file", "RAM at startup", "Peak RAM"], values: [68, 174, 293] },
], { x: 0.6, y: 1.45, w: 7.6, h: 5.2, barDir: "col", barGrouping: "clustered", barGapWidthPct: 60,
  chartColors: ["B8BBCC", HEX.accent1], showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 12,
  dataLabelColor: HEX.dk1, dataLabelFormatCode: "#,##0", showLegend: true, legendPos: "b", legendFontSize: 13,
  catAxisLabelColor: MUTED, catAxisLabelFontSize: 13, valAxisHidden: true, valGridLine: { style: "none" },
  catGridLine: { style: "none" }, showTitle: true, title: "Megabytes", titleFontSize: 13, titleColor: MUTED, ...chartText,
  objectName: "Memory chart" });
card(s, 8.6, 1.6, 4.1, 3.9, "Compression notes");
text(s, [
  { text: "4x smaller, up to 4x faster", options: { bold: true, fontSize: 20, color: C.text2, breakLine: true } },
  { text: "Converted to ONNX and quantized to 8-bit integers. PyTorch removed from the server.", options: { fontSize: 15, breakLine: true } },
  { text: " ", options: { fontSize: 8, breakLine: true } },
  { text: "Two extra fixes", options: { bold: true, fontSize: 18, color: C.text2, breakLine: true } },
  { text: "Turned off ONNX Runtime's memory pool (1,061 MB to 293 MB peak) and processed comments in chunks of 2.", options: { fontSize: 15 } },
], { x: 8.95, y: 1.9, w: 3.45, h: 3.4 });
s.addNotes("Free hosting has 512 MB. Peak RAM went from 1,882 MB to 293 MB.");

// ===================================================== 7. Evaluation chart
pres.addSection({ title: "Results" });
s = pres.addSlide({ masterName: "Content", sectionTitle: "Results" });
s.addText("Tested on 2,500 comments it never saw", { placeholder: "title" });
s.addChart(pres.charts.BAR, [
  { name: "Original model", labels: ["Clean comments", "Identity hate", "Obscene + insult"], values: [3.9, 77.2, 96.8] },
  { name: "Compressed model", labels: ["Clean comments", "Identity hate", "Obscene + insult"], values: [2.9, 75.6, 97.4] },
], { x: 0.6, y: 1.45, w: 7.6, h: 5.2, barDir: "col", barGrouping: "clustered", barGapWidthPct: 60,
  chartColors: ["B8BBCC", HEX.accent1], showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 12,
  dataLabelColor: HEX.dk1, dataLabelFormatCode: "0.0\"%\"", showLegend: true, legendPos: "b", legendFontSize: 13,
  catAxisLabelColor: MUTED, catAxisLabelFontSize: 13, valAxisHidden: true, valAxisMaxVal: 110, valAxisMinVal: 0,
  valGridLine: { style: "none" }, catGridLine: { style: "none" }, showTitle: true,
  title: "% of comments hidden (threshold 0.80)", titleFontSize: 13, titleColor: MUTED, ...chartText,
  objectName: "Evaluation chart" });
const findings = [[C.accent3, "97%", "of vulgar insults caught"], [C.accent4, "77%", "of identity hate hidden, but often called \"Vulgar\""],
                  [C.accent5, "3%", "false alarms on clean comments"], [C.accent1, "94-99%", "same decisions after compression"]];
findings.forEach(([col, v, l], i) => {
  const y = 1.55 + i * 1.25;
  card(s, 8.6, y, 4.1, 1.08, `Finding card ${i + 1}`);
  text(s, v, { x: 8.85, y, w: 1.55, h: 1.08, fontSize: 28, bold: true, color: col, valign: "middle" });
  text(s, l, { x: 10.4, y, w: 2.15, h: 1.08, fontSize: 14, valign: "middle" });
});
s.addNotes("Jigsaw comments not in the training data. Death threats could not be tested fairly: almost all of Jigsaw's threats were used in training.");

// ===================================================== 8. Data audit
s = pres.addSlide({ masterName: "Content", sectionTitle: "Results" });
s.addText("What the training data taught us", { placeholder: "title" });
const audit = [
  ["Noisy threats", "Many \"Death Threat\" rows are not threats, e.g. \"He should get the death penalty if convicted.\"", C.accent5],
  ["Mixed-up labels", "\"Never Trust a Muslim!\" is labelled Ethnicity instead of Religious Attack.", C.accent4],
  ["Hate vs. criticism", "Text that criticises racism is labelled as racist.", C.accent6],
  ["Missing hard cases", "Too few normal comments with one mild word, quotes or song lyrics.", C.accent2],
];
audit.forEach(([h, b, col], i) => {
  const x = 0.6 + (i % 2) * 6.15, y = 1.55 + Math.floor(i / 2) * 2.45;
  card(s, x, y, 5.95, 2.2, `Audit card ${i + 1}`);
  badge(s, x + 0.35, y + 0.35, 0.6, "!", col, `Audit badge ${i + 1}`);
  text(s, h, { x: x + 1.15, y: y + 0.35, w: 4.5, h: 0.6, fontSize: 20, bold: true, color: C.text2, valign: "middle" });
  text(s, b, { x: x + 1.15, y: y + 1.0, w: 4.5, h: 1.05, fontSize: 15 });
});
text(s, "12,000 training rows across 4 categories, from HateXplain and two Jigsaw datasets. Fixing these is the clearest way to improve accuracy.",
  { x: 0.6, y: 6.5, w: 12.1, h: 0.4, fontSize: 14, color: MUTED });
s.addNotes("These explain the identity-hate mistakes on the previous slide.");

// ===================================================== 9. Facebook setup
pres.addSection({ title: "Facebook integration" });
s = pres.addSlide({ masterName: "Content", sectionTitle: "Facebook integration" });
s.addText("Connecting a real Facebook Page", { placeholder: "title" });
const fb = [["Meta app", "Business app with 5 Page permissions"], ["Page token", "Never-expiring, stored only on the server"],
            ["Webhook", "Page feed events sent to our API"], ["Live mode", "Privacy and data-deletion pages added"],
            ["Safe mode", "Dry run first, then real hiding"]];
fb.forEach(([h, b], i) => {
  const x = 0.6 + i * 2.475, cw = 2.2;
  badge(s, x + (cw - 0.8) / 2, 1.75, 0.8, String(i + 1), C.accent1, `FB step badge ${i + 1}`);
  if (i < fb.length - 1) arrow(s, x + cw / 2 + 0.55, 2.15, 1.38, 0, `FB step arrow ${i + 1}`);
  card(s, x, 2.85, cw, 2.1, `FB step card ${i + 1}`);
  text(s, h, { x: x + 0.15, y: 3.05, w: cw - 0.3, h: 0.5, fontSize: 19, bold: true, color: C.text2, align: "center" });
  text(s, b, { x: x + 0.15, y: 3.6, w: cw - 0.3, h: 1.2, fontSize: 15, align: "center" });
});
card(s, 0.6, 5.3, 12.1, 1.15, "Security note", "EEEBFD");
text(s, "Every request from Facebook is checked with an HMAC-SHA256 signature. Secrets live only in the server's settings, never in the code.",
  { x: 0.95, y: 5.3, w: 11.4, h: 1.15, fontSize: 16, valign: "middle" });
s.addNotes("Meta only sends real comment events to apps in Live mode. That was the hardest lesson of the day.");

// ===================================================== 10. Live results
s = pres.addSlide({ masterName: "Content", sectionTitle: "Facebook integration" });
s.addText("Live on our Toxic Shield Page", { placeholder: "title" });
const live = [["Page admin", "I will find you and hurt you", "Death Threat", "99.9%", true],
              ["Another person", "You are a stupid and idiot!", "Vulgar Language", "99.9%", true],
              ["Another person", "Nice page!", "Non-Toxic", "99.8%", false]];
live.forEach(([who, msg, lab, conf, hidden], i) => {
  const y = 1.55 + i * 1.6;
  card(s, 0.6, y, 12.1, 1.35, `Comment card ${i + 1}`);
  badge(s, 0.9, y + 0.3, 0.75, who === "Page admin" ? "A" : "P", who === "Page admin" ? C.accent2 : MUTED, `Avatar ${i + 1}`);
  text(s, [{ text: who, options: { bold: true, fontSize: 14, color: MUTED, breakLine: true } },
           { text: `"${msg}"`, options: { fontSize: 20, color: C.text1 } }], { x: 1.9, y: y + 0.2, w: 5.6, h: 1.0, valign: "middle" });
  chip(s, 7.7, y + 0.46, 2.4, `${lab}  ${conf}`, LABEL[lab], `Label chip ${i + 1}`);
  chip(s, 10.4, y + 0.46, 2.0, hidden ? "Hidden" : "Kept", hidden ? C.accent5 : C.accent3, `Action chip ${i + 1}`);
});
text(s, "Hidden comments stay visible to their author and the author's friends, so the commenter does not notice.",
  { x: 0.6, y: 6.4, w: 12.1, h: 0.4, fontSize: 14, color: MUTED });
s.addNotes("Real comments from today's live tests. The second person was not part of our Meta app, which proves it works for any commenter.");

// ===================================================== 11. Testing
pres.addSection({ title: "Testing and lessons" });
s = pres.addSlide({ masterName: "Content", sectionTitle: "Testing and lessons" });
s.addText("Tested at every step", { placeholder: "title" });
card(s, 0.6, 1.55, 3.6, 3.72, "Test total card");
text(s, "19", { x: 0.6, y: 1.75, w: 3.6, h: 1.3, fontSize: 80, bold: true, color: C.accent3, align: "center" });
text(s, "automated tests passing", { x: 0.9, y: 3.1, w: 3.0, h: 0.5, fontSize: 18, color: C.text2, align: "center", bold: true });
text(s, "Webhook signatures, hiding, retries, API keys, diagnostics and legal pages", { x: 0.9, y: 3.7, w: 3.0, h: 1.3, fontSize: 15, color: MUTED, align: "center" });
const rows = [["Live test", "Result"],
  ["Server online and model labels", "Pass"], ["Own comment in safe mode", "Pass - logged only"],
  ["Own toxic comment, hiding on", "Pass - hidden"], ["Another person's comments", "Pass - toxic hidden, normal kept"],
  ["Hide right after server wake-up", "Fixed - automatic retries"]];
s.addTable(rows.map((r, ri) => r.map((c) => ({ text: c, options: ri === 0
    ? { bold: true, color: C.background1, fill: { color: C.text2 }, fontSize: 15 }
    : { color: C.text1, fill: { color: ri % 2 ? C.background1 : C.background2 }, fontSize: 15 } }))),
  { x: 4.6, y: 1.55, w: 8.1, colW: [4.6, 3.5], rowH: 0.62, border: { type: "solid", pt: 0.5, color: GRID },
    valign: "middle", margin: 0.1, objectName: "Live tests table" });
s.addNotes("Unit tests use fake Facebook requests. Live tests used the real Page.");

// ===================================================== 12. Challenges
s = pres.addSlide({ masterName: "Content", sectionTitle: "Testing and lessons" });
s.addText("Problems we hit and how we solved them", { placeholder: "title" });
const ch = [["Hugging Face became paid", "Moved to Render's free tier"],
            ["Model needed 1.9 GB of RAM", "ONNX int8 and chunked batches: 293 MB"],
            ["No comments received", "Switched the Meta app to Live mode"],
            ["Page token expiring in 1 hour", "Rebuilt it from an extended token"],
            ["Webhook menu missing", "Registered it through the Graph API"],
            ["First hide timed out", "Automatic retries with back-off"]];
ch.forEach(([p, f], i) => {
  const x = 0.6 + (i % 2) * 6.15, y = 1.5 + Math.floor(i / 2) * 1.75;
  card(s, x, y, 5.95, 1.5, `Challenge card ${i + 1}`);
  text(s, [{ text: p, options: { bold: true, fontSize: 18, color: C.accent5, breakLine: true } },
           { text: f, options: { fontSize: 16, color: C.text1 } }], { x: x + 0.35, y, w: 5.3, h: 1.5, valign: "middle" });
});
s.addNotes("Pick two or three to tell as stories - the Live-mode one is the most surprising.");

// ===================================================== 13. Next steps
pres.addSection({ title: "Next steps" });
s = pres.addSlide({ masterName: "Content", sectionTitle: "Next steps" });
s.addText("Next: a Flutter app any Page owner can use", { placeholder: "title" });
const phases = [["Database", "Supabase; data survives restarts"], ["Facebook login", "Connect Pages in one tap"],
                ["Multi-Page", "Per-Page settings, hide / unhide / delete"], ["App API", "Comments, stats, scan"],
                ["Flutter app", "8 screens from our design"], ["Demo", "APK, test checklist, script"]];
phases.forEach(([h, b], i) => {
  const x = 0.6 + i * 2.02;
  s.addShape(pres.shapes.CHEVRON, { x, y: 1.75, w: 1.9, h: 0.85, fill: { color: i === 5 ? C.accent3 : C.accent1 },
    line: { color: i === 5 ? C.accent3 : C.accent1 }, objectName: `Phase chevron ${i + 1}` });
  text(s, String(i + 1), { x, y: 1.75, w: 1.9, h: 0.85, fontSize: 20, bold: true, color: C.background1, align: "center", valign: "middle" });
  text(s, h, { x, y: 2.85, w: 1.9, h: 0.5, fontSize: 18, bold: true, color: C.text2 });
  text(s, b, { x, y: 3.35, w: 1.85, h: 1.3, fontSize: 14 });
});
card(s, 0.6, 4.95, 5.95, 1.7, "Improve model card");
text(s, [{ text: "Improve the model", options: { bold: true, fontSize: 18, color: C.text2, breakLine: true } },
         { text: "Clean noisy labels, add hard non-toxic examples, keep a real test set.", options: { fontSize: 15 } }],
  { x: 0.95, y: 4.95, w: 5.3, h: 1.7, valign: "middle" });
card(s, 6.75, 4.95, 5.95, 1.7, "Bangla card");
text(s, [{ text: "Bangla and Banglish", options: { bold: true, fontSize: 18, color: C.text2, breakLine: true } },
         { text: "The biggest gap in today's platform filters - and our clearest opportunity.", options: { fontSize: 15 } }],
  { x: 7.1, y: 4.95, w: 5.3, h: 1.7, valign: "middle" });
s.addNotes("Demo target: the teacher can watch a comment get hidden live from the app. No Play Store or App Review needed for that.");

// ===================================================== 14. Closing
s = pres.addSlide({ masterName: "ClosingDark", sectionTitle: "Next steps" });
s.addText("Thank you", { placeholder: "title" });
text(s, "Try it live", { x: 0.8, y: 2.8, w: 11.7, h: 0.5, fontSize: 20, color: "AEB2D6", align: "center" });
text(s, "toxicshield-api.onrender.com/docs", { x: 0.8, y: 3.35, w: 11.7, h: 0.7, fontSize: 30, bold: true,
  color: C.background1, align: "center", objectName: "Live URL" });
text(s, "Questions?", { x: 0.8, y: 5.0, w: 11.7, h: 0.8, fontSize: 32, color: "CFCBF7", align: "center" });
s.addNotes("Open the /health link a few minutes before presenting so the free server is awake.");

// ---------- write ----------
(async () => {
  await pres.writeFile({ fileName: OUT });
  if (!process.env.NO_THEME) await applyTheme(OUT, THEME);
  console.log("written", OUT);
})();

