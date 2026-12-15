// Build the ECE714 final talk deck: one claim per slide, one figure per claim, figures from talk/paper_figs.py.
// usage: NODE_PATH=<dir with pptxgenjs> node talk/build_deck.js <skill apply_theme.js> <out.pptx>
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.argv[2]);
const OUT = process.argv[3] || "talk/ece714_talk.pptx";
const TFIG = path.join(__dirname, "figs");
const FIG = path.join(__dirname, "..", "figs");

const FONT = process.env.DECK_FONT || "Apple SD Gothic Neo";
const THEME = {
  name: "ECE714 Talk", headFontFace: FONT, bodyFontFace: FONT,
  colors: {
    dk1: "222222", lt1: "FFFFFF", dk2: "1F77B4", lt2: "F4F4F4",
    accent1: "1F77B4", accent2: "7B3FA0", accent3: "D62728", accent4: "7F7F7F",
    accent5: "2CA02C", accent6: "E69F00", hlink: "1F77B4", folHlink: "7B3FA0",
  },
};
const INK = "1A1A1A", MUTE = "4A4A4A", RULE = "D0D0D0", BLUE = "1F77B4", RED = "D62728";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";            // 13.33 x 7.5 in
pres.theme = { headFontFace: FONT, bodyFontFace: FONT };
pres.title = "Model compression and conversation history";
pres.author = "여주경";

pres.defineSlideMaster({
  title: "TITLE",
  background: { color: "FFFFFF" },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.9, y: 2.0, w: 11.5, h: 1.6, fontSize: 34, bold: true, color: INK, valign: "bottom", align: "left" }, text: "" } },
    { line: { x: 0.9, y: 3.8, w: 11.5, h: 0, line: { color: RULE, width: 1 } } },
    { placeholder: { options: { name: "body", type: "body", x: 0.9, y: 4.0, w: 11.5, h: 1.8, fontSize: 19, color: MUTE, valign: "top" }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: "FFFFFF" },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.55, w: 12.1, h: 0.7, fontSize: 18, bold: false, color: "333333", valign: "bottom", align: "left" }, text: "" } },
    { line: { x: 0.6, y: 1.28, w: 12.1, h: 0, line: { color: RULE, width: 0.75 } } },
    { text: { text: "ECE714 · 여주경", options: { x: 0.6, y: 7.02, w: 6, h: 0.3, fontSize: 10, color: MUTE } } },
  ],
  slideNumber: { x: 12.3, y: 7.02, w: 0.5, h: 0.3, fontSize: 10, color: MUTE },
});

// ---------- helpers ----------
let section = "";
function sec(t) { section = t; pres.addSection({ title: t }); }
function slide(title, notes) {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
  s.addText(title, { placeholder: "title", fontSize: 17, bold: false, color: "333333", valign: "bottom" });
  if (notes) s.addNotes(notes);
  return s;
}
function text(s, t, o) { s.addText(t, Object.assign({ isTextBox: true, fontFace: FONT, color: INK, fontSize: 18, margin: 0, valign: "top" }, o)); }
function caption(s, t, y = 6.35) { text(s, t, { x: 0.6, y, w: 12.1, h: 0.55, fontSize: 15, color: MUTE }); }
function bullets(s, items, o) {
  text(s, items.map((t, i) => ({ text: t, options: { bullet: { indent: 18 }, breakLine: i < items.length - 1 } })),
    Object.assign({ paraSpaceAfter: 8, fontSize: 18 }, o));
}
function pngSize(file) { const b = fs.readFileSync(file); return [b.readUInt32BE(16), b.readUInt32BE(20)]; }
// Place a figure inside a box, keeping its aspect ratio, centred horizontally.
function fig(s, file, alt, box = {}) {
  const g = Object.assign({ x: 0.6, y: 1.5, w: 12.1, h: 4.7 }, box);
  const [pw, ph] = pngSize(file);
  let w = g.w, h = (g.w * ph) / pw;
  if (h > g.h) { h = g.h; w = (g.h * pw) / ph; }
  s.addImage({ path: file, x: g.x + (g.w - w) / 2, y: g.y, w, h, altText: alt });
}
const P = (n) => path.join(TFIG, n);
// LaTeX-rendered equation at its natural size (300 dpi), so every equation shares one font size.
function eq(s, name, x, y, alt, scale = 1) {
  const file = P(name + ".png");
  const [pw, ph] = pngSize(file);
  s.addImage({ path: file, x, y, w: (pw / 300) * scale * 1.15, h: (ph / 300) * scale * 1.15, altText: alt });
}
function table(s, rows, o) {
  const n = rows.length;
  const rule = (pt, color) => [{ type: "none" }, { type: "none" }, { pt, color }, { type: "none" }];
  const head = rows[0].map((h) => ({ text: h, options: { bold: true, border: [{ pt: 1, color: INK }, { type: "none" }, { pt: 0.75, color: INK }, { type: "none" }] } }));
  const body = rows.slice(1).map((r, i) => r.map((c) => ({ text: String(c), options: { border: i === n - 2 ? rule(1, INK) : rule(0.25, RULE) } })));
  s.addTable([head, ...body], Object.assign({ x: 0.6, y: 1.5, w: 12.1, fontFace: FONT, fontSize: 14, color: INK, margin: 0.06, valign: "middle" }, o));
}

// =====================================================================
sec("Title");
{
  const s = pres.addSlide({ masterName: "TITLE", sectionTitle: section });
  s.addText("압축된 모델은 대화 앞쪽에서 들은 값부터 잊는다", { placeholder: "title" });
  s.addText("Perplexity로는 보이지 않는 위치 손상: layer pruning과 Wanda, Qwen3-8B 중심\n여주경 · ECE714 차세대컴퓨팅특론 기말 발표 · 2026-12-09", { placeholder: "body" });
  s.addNotes("안녕하세요, 여주경입니다. 오늘 할 이야기는 한 문장입니다. 모델을 압축하면 perplexity로는 거의 티가 안 나는데, 대화 앞쪽에서 들은 값을 다시 써야 할 때만 골라서 틀리는 손상이 생깁니다. 이 손상이 무엇이고, 어떤 압축에서 생기고, 어디까지 알았는지를 보여 드리겠습니다.");
}
sec("Outline");
{
  const s = slide("오늘의 순서", "순서는 이렇습니다. 왜 이 질문을 하게 됐는지 말씀드리고, 결과를 한 장으로 먼저 보여 드린 뒤, 방법과 실험, 견고성 확인, 결론 순으로 가겠습니다.");
  text(s, "Outline", { x: 0.7, y: 0.18, w: 10, h: 0.5, fontSize: 28, bold: true, color: INK });
  ["Motivation", "Results (one-slide summary)", "Method", "Experiments", "Ablation (분석 1–5)", "Conclusion"].forEach((t, i) => {
    text(s, [{ text: String(i + 1) + "   ", options: { bold: true, color: BLUE } }, { text: t, options: { bold: i === 1 } }], { x: 1.2, y: 1.7 + i * 0.75, w: 10.5, h: 0.6, fontSize: 26 });
  });
}
sec("Motivation");
{
  const s = slide("pruning·quantization을 agent에 쓰면, quality는 무엇으로 재야 하나?", "이 프로젝트는 수업에서 pruning과 quantization을 배우면서, 압축한 모델을 agent로 쓰면 quality를 무엇으로 재야 하나라는 질문에서 시작했습니다. 중간 제안서에서는 세 가지를 물었습니다. 첫째, 압축이 대화 앞쪽 값을 쓸 때 오류를 더 늘리는가. 둘째, calibration을 바꿔 줄일 수 있는가. 셋째, 비용까지 따지면 이득이 남는가. 오늘은 첫째 질문에 집중한 결과를 말씀드립니다. 둘째는 효과를 확인하지 못했고, 셋째는 범위에서 뺐습니다. 대신 제안서에 없던 perplexity와의 비교를 추가했습니다. 주장이 어떻게 나왔는지 뒤에서 하나씩 보여드리겠습니다.");
  text(s, "Motivation", { x: 0.7, y: 0.18, w: 10, h: 0.5, fontSize: 28, bold: true, color: INK });
  const box = (x, w, t, fill, col) => s.addText(t, { shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.1, x, y: 2.3, w, h: 1.3, fill: { color: fill }, line: { color: fill }, fontFace: FONT, fontSize: 18, bold: true, color: col, align: "center", valign: "middle" });
  box(0.6, 3.6, "Weeks 3–7\npruning, quantization,\nLLM efficiency", "EEEEEE", INK);
  text(s, "+", { x: 4.3, y: 2.6, w: 0.6, h: 0.7, fontSize: 32, align: "center" });
  box(4.9, 3.0, "Week 12\nAgentic AI", "EEEEEE", INK);
  text(s, "→", { x: 8.0, y: 2.6, w: 0.7, h: 0.7, fontSize: 32, align: "center" });
  box(8.8, 3.9, "압축된 agent의 quality는\n무엇으로 재야 하나?", "EEF4FA", BLUE);
  text(s, "perplexity가 같으면, 앞에서 들은 값을 나중에 다시 쓰는 능력도 같은가?", { x: 0.6, y: 4.5, w: 12.1, h: 0.6, fontSize: 24, bold: true });
  }
{
  const s = slide("에이전트는 대화 앞쪽에서 들은 값을 나중에 그대로 다시 써야 한다",
    "먼저 상황 하나를 보겠습니다. 고객지원 에이전트입니다. 손님이 주문 번호를 말하고, 곧바로 정정합니다. 그 뒤로 2천 토큰쯤 다른 이야기가 오갑니다. 마지막에 손님이 그 주문을 취소해 달라고 합니다. 모델은 도구 호출에 정정된 번호, 파란색 489340을 넣어야 합니다. 지금 써야 하는 이 값을 valid value라고 부르겠습니다. 빨간색 예전 값은 stale value입니다. 질문은 간단합니다. 압축한 모델은 valid value가 멀리 있을 때 더 많이 틀리는가.");
  text(s, "Motivation", { x: 0.7, y: 0.18, w: 10, h: 0.5, fontSize: 28, bold: true, color: INK });
  const L = (t, o = {}) => ({ text: t, options: Object.assign({}, o) });
  const BR = { breakLine: true };
  text(s, [
    L("user:  Hi, I have a question about order "), L("439840", { bold: true, color: RED }), L(".", BR),
    L("user:  Sorry, the order number is "), L("489340", { bold: true, color: BLUE }), L(".", BR),
    L("   … other requests (≈2,000 tokens) …", Object.assign({ color: MUTE, italic: true }, BR)),
    L("user:  Please cancel that order.", BR),
    L('call:  cancel_order(order_id="', { bold: true }), L("489340", { bold: true, color: BLUE }), L('")', { bold: true }),
  ], { x: 0.6, y: 1.9, w: 8.4, h: 4.2, fontFace: "Courier New", fontSize: 20, paraSpaceAfter: 20 });
  text(s, [
    { text: "489340", options: { bold: true, color: BLUE, fontSize: 24, breakLine: true } }, { text: "valid value", options: { bold: true, color: BLUE, breakLine: true } },
    { text: " ", options: { breakLine: true } },
    { text: "439840", options: { bold: true, color: RED, fontSize: 24, breakLine: true } }, { text: "stale value", options: { bold: true, color: RED, breakLine: true } },
  ], { x: 9.4, y: 1.9, w: 3.4, h: 2.8, fontSize: 20 });
  text(s, "질문: 압축 모델은 valid value가 멀리 있을 때 더 많이 틀리는가?", { x: 0.6, y: 6.0, w: 12.1, h: 0.5, fontSize: 21, bold: true });
}
{
  const s = slide("Perplexity와 기존 벤치마크로는 '멀어서 틀렸다'를 떼어 낼 수 없다",
    "그런데 이걸 기존 평가로는 못 봅니다. 기존 평가에서는 값의 위치와 충돌과 길이가 한꺼번에 바뀝니다. 그래서 '멀어서 틀렸다'만 떼어 낼 수 없습니다. 그래서 아래 세 가지를 묻습니다.");
  text(s, "Motivation", { x: 0.7, y: 0.18, w: 10, h: 0.5, fontSize: 28, bold: true, color: INK });
  const cell = (t, o = {}) => ({ text: t, options: Object.assign({ border: [{ type: "none" }, { type: "none" }, { pt: 0.5, color: RULE }, { type: "none" }] }, o) });
  const thick = [{ type: "none" }, { type: "none" }, { pt: 1.5, color: INK }, { type: "none" }];
  const head = ["", "무엇을 재나", "valid value의 위치"].map((t) => cell(t, { bold: true, color: MUTE, fontSize: 16, border: thick }));
  const rows = [["압축 논문의 평가", "WikiText perplexity, 짧은 문제", "다루지 않음"], ["긴 대화 벤치마크", "긴 대화 전체의 정확도", "위치·충돌·길이가 함께 바뀜"]].map((r) => [cell(r[0], { bold: true }), cell(r[1]), cell(r[2])]);
  const ours = ["이 연구", "같은 길이, 위치와 충돌만 바꿈", "위치 효과만 분리"].map((t) => cell(t, { bold: true, color: BLUE, fill: { color: "EEF4FA" }, border: thick }));
  s.addTable([head, ...rows, ours], { x: 0.6, y: 1.7, w: 12.1, colW: [3.2, 5.0, 3.9], rowH: [0.6, 1.0, 1.0, 1.0], fontFace: FONT, fontSize: 20, color: INK, margin: [0, 0.12, 0, 0.12], valign: "middle" });
  [["RQ1", "먼 값을 더 잊는가?"], ["RQ2", "NLL로 설명되는가?"], ["RQ3", "무엇이 손상을 정하는가?"]].forEach(([k, q], i) => {
    text(s, [{ text: k + "  ", options: { bold: true, color: BLUE } }, { text: q, options: {} }], { x: 0.6 + i * 4.1, y: 5.75, w: 4.0, h: 0.6, fontSize: 23 });
  });
}
{
  const s = slide("가까운 선행 연구도 길이를 고정한 채 위치·충돌만 바꿔 재지는 않았다",
    "가장 가까운 선행 연구를 보겠습니다. LLM-KICK은 perplexity가 pruning 손상을 놓친다고 보고했습니다. ACBench는 압축 모델의 에이전트 능력을 쟀습니다. Compress and Forget은 4-bit 양자화가 덮어쓴 값의 간섭을 키운다고 했습니다. Wu et al.은 양자화가 뒤집는 결정을 margin으로 예측했습니다. 오늘 아침 기준 공개 자료에서, 길이를 고정한 채 위치와 충돌만 바꿔 pruning과 양자화를 비교한 연구는 찾지 못했습니다. 그래서 기여는 아래 세 줄입니다.");
  text(s, "Motivation", { x: 0.7, y: 0.18, w: 10, h: 0.5, fontSize: 28, bold: true, color: INK });
  const cell = (t, o = {}) => ({ text: t, options: Object.assign({ border: [{ type: "none" }, { type: "none" }, { pt: 0.5, color: RULE }, { type: "none" }] }, o) });
  const thick = [{ type: "none" }, { type: "none" }, { pt: 1.5, color: INK }, { type: "none" }];
  const head = ["연구", "무엇을 봤나", "다루지 않은 것"].map((t) => cell(t, { bold: true, color: MUTE, fontSize: 16, border: thick }));
  const rows = [
    ["LLM-KICK (ICLR 2024)", "perplexity가 pruning 손상을 놓친다", "값의 위치"],
    ["ACBench (ICML 2025)", "압축 모델의 에이전트 능력", "길이를 고정한 위치·충돌 분리"],
    ["Compress and Forget (2026)", "INT4/NF4가 덮어쓴 값의 간섭을 키움", "위치 조작, pruning"],
    ["Wu et al. (2026)", "양자화가 뒤집는 결정, margin 사상", "위치 조작, pruning"],
  ].map((r) => [cell(r[0], { bold: true }), cell(r[1]), cell(r[2])]);
  s.addTable([head, ...rows], { x: 0.6, y: 1.5, w: 12.1, colW: [3.6, 5.0, 3.5], rowH: [0.5, 0.6, 0.6, 0.6, 0.6], fontFace: FONT, fontSize: 17, color: INK, margin: [0, 0.12, 0, 0.12], valign: "middle" });
  [["기여 1", "길이 고정 위치 × 충돌 2×2 설계로 압축 손상을 잼"],
   ["기여 2", "같은 NLL(+0.02)에서도 far 감소는 BI-1 60%, Wanda 30% 5%로 약 12배 차이"],
   ["기여 3", "pruning과 4-bit quantization을 같은 통제 과제에서 대비"]].forEach(([k, t], i) => {
    text(s, [{ text: k + "   ", options: { bold: true, color: BLUE } }, { text: t, options: {} }], { x: 0.6, y: 4.75 + i * 0.5, w: 12.1, h: 0.45, fontSize: 18 });
  });
  caption(s, "'다루지 않은 것'은 2026-12-09 기준 공개 자료(초록)에서 찾지 못했다는 뜻이다.", 6.4);
}
sec("Results");
{
  const s = slide("핵심 결과: pruning은 far margin을 near의 두 배 넘게 깎는다",
    "결과부터 보여 드리겠습니다. 가로축은 압축 방법입니다. 세로축은 원본 대비 모델 확신, margin의 변화율입니다. 빈 원은 valid value가 가까울 때, 채운 원은 멀 때입니다. 붉은 영역, 아래로 갈수록 나쁩니다. 블록 하나를 빼면 near는 30% 줄고 far는 60% 줄어듭니다. Wanda 50%는 16% 대 59%입니다. 반면 4-bit 양자화인 AWQ와 NF4는 오히려 조금 오릅니다. 이름 아래 숫자는 일반 언어 손실, NLL의 증가입니다. 블록 하나 제거는 0.02밖에 안 늘어납니다. 이 그림이 핵심이고, 나머지는 이 그림을 믿어도 되는지 확인하는 과정입니다.");
  text(s, "Results", { x: 0.7, y: 0.18, w: 10, h: 0.5, fontSize: 28, bold: true, color: INK });
  fig(s, P("p01w_teaser.png"), "Qwen3-8B near/far margin change by compression method", { y: 1.4, h: 5.0 });
  caption(s, "Qwen3-8B, held-out 1,024 scenarios. 처음 잰 margin(닫는 따옴표 포함) 기준, 값 토큰만 다시 잰 결과는 13장.", 6.5);
}
{
  const s = slide("숫자로 보면: 원본 far margin 12.33이 BI-1에서 4.91로 줄었다", "앞 그림의 퍼센트가 무엇의 퍼센트인지 숫자로 보여 드리겠습니다. margin은 모델이 valid value를 stale value보다 얼마나 더 확신하는지입니다. 클수록 좋고, 0이면 반반, 음수면 stale 쪽입니다. 원본은 near에서 19.13, far에서 12.33입니다. 블록 하나를 빼면 far가 4.91로, 60% 줄어듭니다. Wanda 50%도 5.10으로 비슷하게 줄어듭니다. 반면 Wanda 30%는 거의 그대로이고, AWQ와 NF4는 오히려 조금 오릅니다.\n\n[참고] 4칸 값(near, near+stale, far, far+stale): 원본 20.55 / 17.71 / 14.30 / 10.36, BI-1 15.17 / 11.59 / 7.59 / 2.22, Wanda 50% 18.06 / 14.01 / 7.59 / 2.61, Wanda 30% 20.94 / 17.76 / 13.63 / 9.81, AWQ 23.12 / 19.61 / 15.39 / 10.53, NF4 21.95 / 20.60 / 16.00 / 13.44. near·far는 각 두 칸 평균. 값 토큰만 다시 잰 margin은 13장(숫자가 조금 다름).");
  text(s, "Results", { x: 0.7, y: 0.18, w: 10, h: 0.5, fontSize: 28, bold: true, color: INK });
  {
    const cell = (t, o = {}) => ({ text: t, options: Object.assign({ border: [{ type: "none" }, { type: "none" }, { pt: 0.5, color: RULE }, { type: "none" }] }, o) });
    const R = [["압축", "near margin (변화율)", "far margin (변화율)"], ["원본", "19.13", "12.33"], ["BI-1", "13.38 (−30%)", "4.91 (−60%)"], ["Wanda 30%", "19.35 (+1%)", "11.72 (−5%)"], ["Wanda 50%", "16.03 (−16%)", "5.10 (−59%)"], ["AWQ 4-bit", "21.36 (+12%)", "12.96 (+5%)"], ["NF4 4-bit", "21.28 (+11%)", "14.72 (+19%)"]];
    const hd = R[0].map((t) => cell(t, { bold: true, color: MUTE, border: [{ type: "none" }, { type: "none" }, { pt: 1.5, color: INK }, { type: "none" }] }));
    const bd = R.slice(1).map((r) => r.map((t, j) => cell(t, j === 2 ? { bold: true, color: RED } : j === 0 ? { bold: true } : {})));
    s.addTable([hd, ...bd], { x: 1.6, y: 1.55, w: 10.1, colW: [2.9, 3.6, 3.6], fontFace: FONT, fontSize: 20, color: INK, margin: [0, 0.12, 0, 0.12], valign: "middle", rowH: 0.56 });
  }
  text(s, "margin: valid value를 stale value보다 얼마나 더 확신하는가 (log 확률 차). 클수록 좋고, 0이면 반반, 음수면 stale 쪽.", { x: 1.6, y: 5.75, w: 10.1, h: 0.5, fontSize: 16, color: MUTE });
  caption(s, "Qwen3-8B, held-out 1,024 scenarios × 4칸. 칸 두 개의 평균, 닫는 따옴표 포함 margin 기준.", 6.5);
}
sec("Method");
{
  const s = slide("설계: 길이는 고정하고 valid value의 위치와 stale value의 유무만 바꾼다",
    "어떻게 쟀는지 보겠습니다. 막대 하나가 약 4천 토큰짜리 대화 하나입니다. 오른쪽 끝이 도구 호출입니다. 네 줄 모두 대화 길이가 같습니다. 바뀌는 것은 두 가지입니다. 첫째, 파란 valid value가 호출 바로 앞이면 near, 2천 토큰쯤 앞이면 far입니다. 둘째, 빨간 stale value가 있느냐 없느냐입니다. stale value는 항상 대화 첫머리에 고정이고, 움직이는 건 valid value뿐입니다. 이렇게 한 번에 하나씩만 바꾸고 길이를 고정해야, 틀린 이유가 거리 때문인지 가릴 수 있습니다. 시나리오 1,024개마다 이 네 편을 모두 만들어 4,096편이 되고, 원본과 압축 모델이 같은 4,096편을 풀어서 칸별 평균을 비교합니다. 1,024개를 넷으로 나누는 것이 아닙니다.\n\n[참고] 참고: held-out 기준 near는 호출 93–164 토큰 앞, far는 2,013–2,080 토큰 앞. 따옴표 포함 margin 기준 S–V 간격 대조에서 BI-4의 압축×간격 효과 −0.003 [−0.040, +0.036].");
  text(s, "Method", { x: 0.7, y: 0.18, w: 10, h: 0.5, fontSize: 28, bold: true, color: INK });
  fig(s, P("k1_design.png"), "2x2 design: near/far x with/without stale value", { y: 1.4, h: 5.0 });
  caption(s, "near: V가 호출 약 130 토큰 앞 · far: 약 2,050 토큰 앞. S는 첫 교환에 고정. stale 없음 칸: 같은 숫자가 다른 이름표로 나옴.", 6.5);
}
{
  const s = slide("stale 있음과 없음의 차이는 첫 문장의 이름표 하나다", "stale value가 없다는 게 무슨 뜻인지 실제 문장으로 보겠습니다. 왼쪽은 손님이 예약 번호를 말했다가 나중에 정정하는 대화입니다. 첫 번호가 stale value입니다. 오른쪽은 정정이 없는 대화입니다. 같은 숫자가 나오지만 예약 번호가 아니라 바우처 번호라는 이름표로 나옵니다. 그래서 예약 번호는 파란 값 하나뿐입니다. 숫자는 같고 이름표만 다르고, 정답과 대화 길이도 두 쪽이 같습니다. 그래서 두 조건의 차이는 정정이 있느냐 하나뿐입니다. 이상한 값이나 오류를 넣은 것이 아닙니다.");
  text(s, "Method", { x: 0.7, y: 0.18, w: 10, h: 0.5, fontSize: 28, bold: true, color: INK });
  text(s, "stale 있음: 같은 항목을 정정", { x: 0.7, y: 1.55, w: 5.8, h: 0.5, fontSize: 22, bold: true, color: RED });
  text(s, [{ text: "user: Hi! My ", options: { color: "777777" } }, { text: "booking reference", options: { bold: true, color: RED } }, { text: " is ", options: { color: "777777" } }, { text: "BK482771", options: { bold: true, color: RED } }, { text: ".", options: { color: "777777" } }], { x: 0.7, y: 2.3, w: 5.8, h: 0.9, fontSize: 21 });
  text(s, "… 잡담 약 2,000 토큰 …", { x: 0.7, y: 3.25, w: 5.8, h: 0.5, fontSize: 18, color: "777777", italic: true });
  text(s, [{ text: "user: Just to be clear, the current booking reference is ", options: { color: "777777" } }, { text: "BK489340", options: { bold: true, color: BLUE } }, { text: ".", options: { color: "777777" } }], { x: 0.7, y: 3.85, w: 5.8, h: 0.9, fontSize: 21 });
  text(s, "user: Please cancel my booking.", { x: 0.7, y: 4.8, w: 5.8, h: 0.5, fontSize: 21, color: "777777" });
  text(s, "stale 없음: 정정 없음", { x: 6.9, y: 1.55, w: 5.8, h: 0.5, fontSize: 22, bold: true, color: "7B4FA0" });
  text(s, [{ text: "user: Hi! My ", options: { color: "777777" } }, { text: "voucher reference", options: { bold: true, color: "7B4FA0" } }, { text: " is ", options: { color: "777777" } }, { text: "BK482771", options: { bold: true, color: "7B4FA0" } }, { text: ".", options: { color: "777777" } }], { x: 6.9, y: 2.3, w: 5.8, h: 0.9, fontSize: 21 });
  text(s, "… 잡담 약 2,000 토큰 …", { x: 6.9, y: 3.25, w: 5.8, h: 0.5, fontSize: 18, color: "777777", italic: true });
  text(s, [{ text: "user: Just to be clear, the current booking reference is ", options: { color: "777777" } }, { text: "BK489340", options: { bold: true, color: BLUE } }, { text: ".", options: { color: "777777" } }], { x: 6.9, y: 3.85, w: 5.8, h: 0.9, fontSize: 21 });
  text(s, "user: Please cancel my booking.", { x: 6.9, y: 4.8, w: 5.8, h: 0.5, fontSize: 21, color: "777777" });
  text(s, "숫자는 같고 이름표만 다르다. 정답(파란 값)과 대화 길이는 두 쪽이 같다.", { x: 0.7, y: 5.65, w: 12, h: 0.5, fontSize: 22, bold: true });
  caption(s, "실제 템플릿(sc/domains.py, 유형 trv_cancel). 번호는 BK+6자리 형식의 예시. near/far는 파란 문장의 위치만 바꾼다.", 6.5);
}
{
  const s = slide("지표: margin은 맞고 틀림 아래의 확신까지 잰다",
    "무엇을 재는지입니다. 하나는 실제로 생성한 호출의 인자가 틀린 비율, error rate입니다. 더 민감한 지표가 margin입니다. 호출 앞부분까지 넣어 두고, 그 자리에 valid value가 올 로그 확률에서 stale value가 올 로그 확률을 뺍니다. 한 줄로 말하면, 모델이 valid value를 stale value보다 얼마나 더 확신하는가입니다. 클수록 좋고, 0이면 반반, 음수면 stale 쪽입니다. 호출 앞부분은 우리가 미리 써 준 cancel_order(order_id=\" 까지이고, 로그 확률은 값 토큰들의 로그 확률을 더한 것입니다. stale value가 없는 조건에서는 앞 장의 바우처 번호처럼, 같은 숫자가 다른 이름표로 나온 문장을 비교 대상으로 씁니다. 원본은 차이가 크고, 압축 모델은 차이가 줄어듭니다. 아직 맞히고 있어도 확신이 줄어든 것까지 보입니다. 그림의 숫자는 예시입니다.");
  text(s, "Method", { x: 0.7, y: 0.18, w: 10, h: 0.5, fontSize: 28, bold: true, color: INK });
  fig(s, P("k2_margin.png"), "illustration of the margin", { x: 0.4, y: 1.6, w: 7.2, h: 5.0 });
  eq(s, "eq_margin", 7.8, 2.9, "m = log P(V | prefix) - log P(S | prefix)", 0.95);
  text(s, "m > 0이면 valid value 쪽으로 기운다", { x: 7.8, y: 4.0, w: 4.5, h: 1.0, fontSize: 21, bold: true });
  caption(s, "왼쪽 그림의 숫자는 예시이며 측정값이 아니다.", 6.6);
}
{
  const s = slide("Δplacement > 0이면 먼 값을 더 많이 잊은 것이다",
    "이제 기호를 하나 도입합니다. 압축 전후로 margin이 줄어든 양을 drop이라고 합니다. far에서 줄어든 양에서 near에서 줄어든 양을 뺀 것이 Δplacement입니다. 양수면 먼 값을 더 많이 잊은 것입니다. 함정이 하나 있습니다. near가 오르기만 해도 양수가 됩니다. AWQ가 그랬습니다. 원본 대비 near margin은 2.23 오르고 far는 0.63만 올라서, far가 덜 오른 만큼 양수가 나옵니다. near를 빼는 이유는 모델이 전반적으로 약해진 몫을 지우기 위해서입니다. 그래서 저는 항상 near와 far 변화율을 같이 보여 드립니다. 신뢰구간은 견고성 장에서 다시 봅니다.\n\n[참고] 참고: 변화율 = (압축 후 평균 margin − 원본 평균) / 원본 평균. CI는 scenario bootstrap 2,000회, 유형별 층화.");
  text(s, "Method", { x: 0.7, y: 0.18, w: 10, h: 0.5, fontSize: 28, bold: true, color: INK });
  eq(s, "eq_dplace", 0.9, 2.0, "Delta placement = 1/2 [(drop far - drop near) + (drop far+stale - drop near+stale)]");
  const box = (x, w, t, fill, col) => s.addText(t, { shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.1, x, y: 3.5, w, h: 1.6, fill: { color: fill }, line: { color: fill }, fontFace: FONT, fontSize: 20, bold: true, color: col, align: "center", valign: "middle" });
  box(0.9, 3.4, "far에서 잃은 margin", "FBE9E9", "A02020");
  text(s, "−", { x: 4.4, y: 3.9, w: 0.6, h: 0.8, fontSize: 34, align: "center" });
  box(5.0, 3.4, "near에서 잃은 margin", "EEEEEE", INK);
  text(s, "=", { x: 8.5, y: 3.9, w: 0.6, h: 0.8, fontSize: 34, align: "center" });
  box(9.1, 3.5, "Δplacement\n> 0: 먼 값을 더 잊음", "EEF4FA", BLUE);
  text(s, "주의: near가 오르기만 해도 양수가 된다. 그래서 near·far 변화율을 항상 같이 보여 준다.", { x: 0.9, y: 5.75, w: 11.7, h: 0.5, fontSize: 19, color: MUTE });
}
sec("Experiments");
{
  const s = slide("비교한 압축: 블록을 빼거나, 가중치를 0으로 만들거나, 정밀도를 낮춘다",
    "비교한 압축은 세 종류입니다. 왼쪽부터, transformer 블록을 통째로 빼는 layer pruning입니다. 가운데는 Wanda입니다. 각 행에서 가중치 크기 곱하기 입력 크기로 점수를 매기고, 점수 하위 일정 비율을 0으로 만듭니다. 50%면 절반, 30%면 30%입니다. 고정된 문턱값이 아니라 비율입니다. 오른쪽은 4-bit 양자화로, 가중치를 16단계로 반올림해 정밀도만 낮춥니다. 뺄 블록은 두 방식으로 골랐습니다. BI, 즉 Block Influence는 기존 방법으로, 입력을 거의 바꾸지 않는 블록부터 뺍니다. Map은 이 연구에서 만든 것입니다. 따로 떼어 둔 pilot 대화에서 블록을 하나씩 빼 보고, Δplacement가 큰 블록을 고릅니다. 하나씩만 빼 보므로 여러 블록을 함께 뺄 때의 효과는 못 봅니다. 그래서 지도는 진단 도구입니다. 평가는 pilot과 겹치지 않는 16개 대화 유형에서 했습니다.");
  text(s, "Experiments", { x: 0.7, y: 0.18, w: 10, h: 0.5, fontSize: 28, bold: true, color: INK });
  fig(s, P("k3_methods.png"), "three compression families", { y: 1.4, h: 4.3 });
  text(s, [{ text: "BI-k", options: { bold: true } }, { text: ": 입력·출력이 가장 비슷한 블록 k개 (기존)      ", options: {} }, { text: "Map-k", options: { bold: true, color: "7B3FA0" } }, { text: ": pilot에서 Δplacement가 큰 블록 k개 (이 연구)", options: {} }], { x: 0.6, y: 5.95, w: 12.1, h: 0.5, fontSize: 18, align: "center" });
}
{
  const s = slide("실제 오답도 far에 몰린다: 블록 하나 제거로 far + stale 오답률 9.7% → 39%",
    "이제 증거입니다. 먼저 실제 생성 결과입니다. 가로축은 네 가지 조건, 세로축은 틀린 비율입니다. 검정 원본도 far에서는 10% 정도 틀립니다. 파란 블록 하나 제거는 far와 stale이 함께 있는 칸에서 9.7%에서 39%로 뜁니다. 반면 near 두 칸은 모든 모델이 5% 안팎으로 낮습니다. 회색 선 중 맨 아래가 AWQ이고, 원본과 비슷합니다. 손상이 먼 값에 몰린다는 것이 확신만이 아니라 실제 오답으로도 보입니다.");
  text(s, "Experiments", { x: 0.7, y: 0.18, w: 10, h: 0.5, fontSize: 28, bold: true, color: INK });
  fig(s, P("p02w_error_cells.png"), "error rate per cell", { y: 1.4, h: 5.0 });
  caption(s, "Qwen3-8B, held-out 1,024 scenarios, scenario bootstrap 95% CI.", 6.5);
}
{
  const s = slide("같은 NLL 손실에서도 far 손실은 열 배 넘게 다르다",
    "그럼 모델이 전반적으로 나빠진 것뿐이냐는 질문이 나옵니다. 가로축은 WikiText NLL의 증가입니다. NLL은 일반 글에서 다음 단어를 얼마나 못 맞히는지이고, 낮을수록 좋습니다. 세로축은 margin 변화입니다. 색이 있는 두 개만 보시면 됩니다. 파란 BI-1과 빨간 Wanda 30%는 NLL 증가가 둘 다 0.02입니다. 그런데 far margin은 60% 대 5%로 열 배 넘게 다릅니다. 같은 perplexity 손실 안에서 이 손상은 따로 움직입니다. 반대 방향도 있습니다. Wanda 50%는 NLL이 0.22 올라 BI-1의 약 10배인데, far 변화는 59% 대 60%로 거의 같습니다. 그래서 perplexity만 보고 압축 모델을 고르면 놓칩니다.");
  text(s, "Experiments", { x: 0.7, y: 0.18, w: 10, h: 0.5, fontSize: 28, bold: true, color: INK });
  fig(s, P("p03w_nll.png"), "NLL increase vs margin change", { y: 1.4, h: 5.0 });
  caption(s, "Qwen3-8B, held-out 1,024 scenarios. 회색: 나머지 압축 (BI-2–4, Map, Wanda 50·60%, AWQ, NF4).", 6.5);
}
{
  const s = slide("다른 모델에서는 민감한 블록(Map)을 뺄 때만 far 손실이 나타난다",
    "이게 Qwen3-8B만의 이야기인지 봤습니다. 가로축은 모델과 뺀 블록 수입니다. 회색이 기존 BI, Block Influence로 고른 블록, 보라색이 Map으로 고른 블록입니다. Qwen3-14B와 Qwen2.5에서는 BI 블록을 빼도 거의 안 깨집니다. Map 블록을 빼면 far만 크게 떨어집니다. 14B는 58%입니다. 그림에는 없지만, 다른 계열인 Granite에서도 Map 블록 하나로 far가 89% 줄었습니다. 그래서 정확한 주장은 '압축하면 항상'이 아니라 '민감한 블록을 건드리면'입니다. 8B에서는 BI가 마침 그 민감한 블록을 골랐습니다.\n\n[참고] 참고(질문용): 8B Map-1은 near가 8% 올라 위치 대비가 커 보인다. 그래서 near를 바꾸지 않는 블록 13 제거를 따로 사전 등록했고 far −60%.");
  text(s, "Experiments", { x: 0.7, y: 0.18, w: 10, h: 0.5, fontSize: 28, bold: true, color: INK });
  fig(s, P("p09w_map.png"), "BI vs Map in Qwen3-14B and Qwen2.5-7B", { y: 1.4, h: 5.0 });
  caption(s, "다른 계열 Granite에서도 Map 블록 하나로 far −89% (백업). 8B는 BI가 민감한 블록을 골라 둘 다 깨진다.", 6.5);
}
sec("Ablation");
{
  const s = slide("압축 모델은 '가장 최근 숫자'를 고르는 쪽으로 더 기운다", "분석 1. 압축 모델이 그냥 가장 최근 숫자를 베끼는 것은 아닌지 물었습니다. 그래서 요청 직전에 다른 이름표의 숫자를 하나 더 넣어, 가장 최근 숫자를 베끼면 틀리게 만든 시험을 따로 만들었습니다. 원본도 near는 91% 맞히지만 far는 37%만 맞힙니다. 원본부터 최근 숫자에 끌린다는 뜻이고, 압축 모델은 더 심해서 Wanda 50%는 far가 11%, BI-4는 6%까지 떨어집니다.");
  text(s, "Ablation", { x: 0.7, y: 0.18, w: 10, h: 0.5, fontSize: 28, bold: true, color: INK });
  fig(s, P("p06_probe.png"), "recency probe accuracy", { y: 1.45, h: 4.7 });
  caption(s, "Recency probe: valid value 뒤에 더 최근의 다른 숫자를 넣어 '최근 숫자' 규칙이 틀리게 만든 과제. Qwen3-8B, 체크인 유형 제외, 95% CI.");
}
{
  const s = slide("손상은 처음 1,000 토큰 안에서 생기고, 그 뒤로는 거의 평평하다", "분석 2. 멀수록 계속 나빠지는지, 한 번에 떨어지는지 물었습니다. valid value 위치를 여덟 군데로 옮겨 가며 margin을 쟀습니다. 압축 모델의 margin은 처음 천 토큰 안에서 크게 떨어지고, 그 뒤로는 거의 평평합니다. 그러니까 '최근 구간을 벗어나면 한 번 크게 떨어진다'에 가깝습니다. 3천 토큰 이상은 두 값이 붙어 버려 점선으로 표시했고, 이 분석은 사후 분석입니다.");
  text(s, "Ablation", { x: 0.7, y: 0.18, w: 10, h: 0.5, fontSize: 28, bold: true, color: INK });
  fig(s, P("p07_distance.png"), "margin vs distance", { y: 1.45, h: 4.7 });
  caption(s, "Qwen3-8B, 96 scenarios × 8 positions, 사후 분석. 500 토큰 구간별 평균 (구간당 96–133). 3,000 토큰 이상(점선)은 V가 S와 붙어 해석하지 않는다.");
}
{
  const s = slide("Layer pruning의 위치 손상은 다른 모델과 두 번째 seed에서도 나타난다", "분석 3. 이 결과가 한 모델, 한 데이터에서만 나오는지 물었습니다. 데이터를 새 seed로 다시 만들고, Qwen3-14B, Qwen2.5, Granite, Hermes에서도 Δplacement를 쟀습니다. seed를 바꿔도 크기가 거의 같았고, 이것은 실행 전에 적은 예측대로입니다. 14B에서 Map-2가 가장 크고 Granite에서도 Map 블록 하나로 나타납니다. 반면 BI로 고른 블록은 다른 모델에서 거의 손상이 없습니다.");
  text(s, "Ablation", { x: 0.7, y: 0.18, w: 10, h: 0.5, fontSize: 28, bold: true, color: INK });
  fig(s, P("p05w_models.png"), "Delta placement across models and seeds", { y: 1.4, h: 4.75 });
  caption(s, "Δplacement > 0: far에서 margin을 더 많이 잃음. 보라: Map, 회색: 그 밖. 95% CI, 따옴표 포함 margin. seed 2는 새로 만든 256 시나리오, 예측을 실행 전에 기록했고 모두 충족.", 6.25);
}
{
  const s = slide("Pilot에서 만든 블록 지도가 held-out 유형의 sublayer 민감도를 예측한다", "분석 4. 어느 층이 관련되는지 물었습니다. pilot 4개 유형에서 블록을 하나씩 빼 보며 지도를 만들고, 지도 상위 블록의 attention과 MLP를 하나씩 끄는 실험을 지도에 쓰지 않은 유형에서 했습니다. 점들이 대각선 근처에 있고, 실행 전에 정한 지표 기준 순위 상관은 0.89입니다. 다만 손상은 한 곳에 모여 있지 않고 블록 5에서 20 사이에 퍼져 있습니다. 그래서 처음 세웠던 '한 곳에 국소화됐다'는 주장은 철회했고, 남은 주장은 '지도로 예측할 수 있다'입니다.");
  text(s, "Ablation", { x: 0.7, y: 0.18, w: 10, h: 0.5, fontSize: 28, bold: true, color: INK });
  fig(s, P("p08w_sublayer.png"), "pilot vs held-out sublayer sensitivity", { x: 0.5, y: 1.4, w: 6.9, h: 4.9 });
  text(s, [
    { text: "사전 등록 (R4)", options: { bold: true, breakLine: true } },
    { text: "예측: 순위 상관 ≥ 0.6, 지도 상위 > 대조", options: { breakLine: true } },
    { text: "결과: 그림의 축 기준 Spearman 0.92 (사전 등록 지표 Δplacement 기준 0.89), 상위 8개 모두 대조 4개보다 큼", options: {} },
  ], { x: 7.6, y: 1.7, w: 5.1, h: 1.9, fontSize: 16 });
  text(s, "축의 값:", { x: 7.6, y: 3.7, w: 5.1, h: 0.35, fontSize: 16 });
  eq(s, "eq_rel", 7.6, 4.1, "relative far - near loss = far relative drop - near relative drop", 0.85);
  text(s, "민감한 sublayer는 블록 5–20에 퍼져 있다", { x: 7.6, y: 5.2, w: 5.1, h: 0.4, fontSize: 16, bold: true });
}
{
  const s = slide("분석 5. S만 옮기면: Map-2·Wanda 50%는 S가 대화 첫머리일 때 가장 덜 아프다", "분석 5. 지금 설계에서는 예전 값 S가 항상 대화 첫머리에 있습니다. 그래서 '먼 값을 잊는 것'인지 '첫 언급에 끌리는 것'인지 물었습니다. 정답 V는 far에 고정하고 S만 V 바로 앞 257 토큰, 1,024 토큰, 대화 첫머리로 옮겼습니다. 실행 전에 예측을 적었습니다. S를 V 바로 앞에 두어도 far 손실은 그대로 남았습니다. 그런데 Map-2와 Wanda 50%는 예측과 반대로, S가 첫머리에 있을 때 가장 덜 아팠습니다. S가 중간에 있으면 margin이 0 아래로 내려가, 모델이 예전 값을 더 선호합니다. 실제 생성에서도 far 호출의 51에서 63%가 틀렸고, 첫머리일 때는 27에서 32%였습니다. 그래서 이 두 방법은 첫 언급에 끌린다기보다, 최근 구간 밖에 있는 두 값의 순서를 가리지 못하는 쪽에 가깝습니다. BI-1은 이 패턴이 아니어서, 한 가지 설명으로 다 덮지는 못합니다. Qwen3-14B의 Map-2도 같은 방향이었습니다. 다만 margin만 쟀습니다.");
  text(s, "Ablation", { x: 0.7, y: 0.18, w: 10, h: 0.5, fontSize: 28, bold: true, color: INK });
  fig(s, P("p13w_sonly.png"), "far margin by position of S", { y: 1.4, h: 4.75 });
  caption(s, "Qwen3-8B, 256 scenarios, 값 토큰 margin, V는 far에 고정. far 생성 오류율 (S 257 / 1,024 / 첫머리): Map-2 55 / 51 / 27%, Wanda 50% 63 / 57 / 32%, 원본 7 / 6 / 10%. 14B Map-2도 같은 방향(margin만). 사전 등록, 예측 일부 틀림.", 6.25);
}
{
  const s = slide("값 토큰만 재고 유형 단위 CI를 써도 far 손실은 남는다",
    "이 결과가 측정 방식 탓은 아닌지 다시 확인했습니다. 원래 margin에는 값 뒤 닫는 따옴표 토큰이 들어가 있었습니다. 이걸 빼고 값 토큰만으로 다시 쟀습니다. 그리고 신뢰구간을 대화 유형 단위로 다시 뽑았습니다. 앞 그림은 처음 잰 값이고 이 표는 다시 잰 값이라, 숫자가 조금 다르지만 방향은 같습니다. 빨간 far 열을 보시면, 손상 모델은 모두 far가 near보다 크게 줄었습니다. 실행 전에 적은 예측대로입니다. AWQ의 양수는 near가 오른 탓이고, NF4는 0 근처입니다.");
  text(s, "Ablation", { x: 0.7, y: 0.18, w: 10, h: 0.5, fontSize: 28, bold: true, color: INK });
  {
    const cell = (t, o = {}) => ({ text: t, options: Object.assign({ border: [{ type: "none" }, { type: "none" }, { pt: 0.5, color: RULE }, { type: "none" }] }, o) });
    const R = [["압축", "near margin 변화율", "far margin 변화율", "Δplacement (margin 차) [95% CI]"], ["8B BI-1", "−34%", "−66%", "+2.04 [0.91, 3.20]"], ["8B Map-2", "−16%", "−46%", "+3.12 [1.75, 4.57]"], ["8B Wanda 50%", "−20%", "−60%", "+4.22 [2.81, 5.60]"], ["8B AWQ / NF4", "+10% / +10%", "+2% / +16%", "+1.97 (near 상승) / −0.10"], ["14B Map-2", "−10%", "−59%", "+10.14 [7.05, 13.60]"], ["Granite Map-1", "−5%", "−89%", "+2.48 [1.97, 3.03]"]];
    const hd = R[0].map((t) => cell(t, { bold: true, color: MUTE, border: [{ type: "none" }, { type: "none" }, { pt: 1.5, color: INK }, { type: "none" }] }));
    const bd = R.slice(1).map((r) => r.map((t, j) => cell(t, j === 2 ? { bold: true, color: RED } : j === 0 ? { bold: true } : {})));
    s.addTable([hd, ...bd], { x: 1.2, y: 1.55, w: 10.9, colW: [2.6, 1.9, 1.9, 4.5], fontFace: FONT, fontSize: 18, color: INK, margin: [0, 0.12, 0, 0.12], valign: "middle", rowH: 0.52 });
  }
  caption(s, "값 토큰만 잰 margin (닫는 따옴표 제외), held-out (8B 1,024, 14B·Granite 256 scenarios). 빨간 열이 far. CI는 대화 유형 16개 단위 cluster bootstrap. 무작위 4블록(rand4_3) +2.51은 near 상승 때문.", 5.75);
}
{
  const s = slide("관찰: 8B의 차이는 attention에서 난다. 왜 그런지는 아직 모른다",
    "그럼 왜 그런가. 여기까지가 관찰이고, 그 뒤는 모른다는 것을 분명히 하겠습니다. Wanda를 attention에만, 또는 MLP에만 걸어 봤습니다. 패널마다 왼쪽부터 전체, attention만, MLP만입니다. 빨간 한 쌍만 보시면 됩니다. 8B는 attention만 깎아도 far가 55% 줄어듭니다. 그때 NLL은 0.01밖에 안 오릅니다. 14B와 Qwen2.5는 그렇지 않습니다. 왜 8B의 attention만 이런지는 아직 모릅니다. 그리고 이 분석은 결과를 본 뒤에 한 사후 분석입니다.");
  text(s, "Ablation", { x: 0.7, y: 0.18, w: 10, h: 0.5, fontSize: 28, bold: true, color: INK });
  fig(s, P("p11w_wanda.png"), "Wanda all / attention-only / MLP-only", { y: 1.4, h: 5.0 });
  caption(s, "사후 분석, 한 가지 설정. 8B attention only: ΔNLL +0.01, far −55%.", 6.5);
}
sec("Conclusion");
{
  const s = slide("결론: perplexity와 별도로 먼 값을 다시 쓰는 평가가 필요하다",
    "정리하겠습니다. 첫째, Qwen3-8B에서 pruning은 먼 값을 먼저 잊게 합니다. 다른 모델에서는 민감한 블록을 뺄 때 나타납니다. 둘째, 이 손상은 NLL로 예측되지 않습니다. 셋째, 4-bit 양자화에는 없고, 관련 블록은 pilot에서 만든 지도로 예측할 수 있습니다. 실무적으로는, 에이전트에 쓸 압축 모델은 perplexity와 따로 먼 위치의 값을 다시 쓰는 평가를 해야 합니다.");
  text(s, "Conclusion", { x: 0.7, y: 0.18, w: 10, h: 0.5, fontSize: 28, bold: true, color: INK });
  [["RQ1", "Qwen3-8B에서 pruning은 먼 값을 먼저 잊는다. 다른 모델은 민감한 블록 제거 시"], ["RQ2", "이 손상은 WikiText NLL로 예측되지 않는다"], ["RQ3", "4-bit quantization에는 없고, 관련 블록은 pilot 지도로 예측된다"]].forEach((r, i) => {
    const y = 1.75 + i * 1.4;
    text(s, r[0], { x: 0.7, y, w: 0.9, h: 0.5, fontSize: 21, bold: true, color: BLUE });
    text(s, r[1], { x: 1.6, y, w: 11.0, h: 1.2, fontSize: 22, bold: true });
  });
  caption(s, "에이전트용 압축 모델은 perplexity와 따로, 먼 위치의 값을 다시 쓰는 평가를 해야 한다.", 6.0);
}
{
  const s = slide("한계: 판정은 Qwen 계열 중심, 기제는 sublayer 수준까지",
    "한계는 세 가지입니다. 생성 오답률로 판정한 것은 Qwen 계열뿐입니다. Granite의 민감한 블록은 Qwen보다 훨씬 앞쪽이라 같은 기제인지 모릅니다. 과제는 합성 대화, 숫자 slot 한 형식입니다. 넷째, 먼 값을 잊는 것인지 순서를 못 가리는 것인지는 S만 옮기는 실험으로 일부만 답했습니다. Map-2와 Wanda 50%는 순서 쪽에 가깝지만 BI-1은 설명되지 않습니다. 다음 실험은 자연 대화·문자열 slot으로의 확장과, 생성 기준의 다른 계열 평가입니다. 그리고 이 진단 평가를 과제 종류와 모델 계열을 넓혀 벤치마크로 확장할 계획입니다.\n\n[참고] 참고: 다른 다음 실험은 Granite 호출 형식을 맞춘 생성 평가, 8B attention head 직접 비교, Map 블록을 피하는 pruning 검증.");
  text(s, "Conclusion", { x: 0.7, y: 0.18, w: 10, h: 0.5, fontSize: 28, bold: true, color: INK });
  ["생성 오답률로 판정한 것은 Qwen 계열뿐, 다른 계열은 margin만", "Granite의 민감한 블록(1–4)은 Qwen(5–20)보다 훨씬 앞: 같은 기제인지 모른다", "과제는 합성 고객지원 대화, 숫자 slot 한 형식", "먼 값 망각 대 순서 판단: S만 옮기기로 일부만 답함 (BI-1은 미해결)"].forEach((t, i) => {
    text(s, String(i + 1), { x: 0.8, y: 1.75 + i * 1.1, w: 0.6, h: 0.8, fontSize: 30, bold: true, color: BLUE });
    text(s, t, { x: 1.5, y: 1.85 + i * 1.1, w: 11.0, h: 0.9, fontSize: 22 });
  });
}
{
  const s = pres.addSlide({ masterName: "TITLE", sectionTitle: section });
  s.addText("압축 모델은 perplexity로 안 보이게, 대화 앞쪽 값부터 잊는다", { placeholder: "title" });
  s.addText("Qwen3-8B: BI-1 far −60% vs near −30%, ΔNLL +0.02 · 다른 모델: 민감한 블록 제거 시 · 4-bit quantization: 없음\n질문 받겠습니다 · 코드와 결과: github.com/JooKyung-Yuh/ece714-state-compression", { placeholder: "body" });
  s.addNotes("한 문장으로 다시 말하면, 압축된 모델은 perplexity로는 안 보이게 대화 앞쪽의 값을 잘 못 쓰게 됩니다. 이 장을 띄워 둔 채로 질문 받겠습니다.\n\n[예상 질문]\nQ. BI-1은 위치가 아니라 S와 V 사이 간격 때문 아닌가?\nA. 부분적으로 맞습니다. S–V 간격만 바꾼 대조(gap96)에서 BI-1은 간격 효과가 +2.03 [1.68, 2.40]으로 0이 아니었고, 간격 효과가 없을 거라는 제 사전 예측은 틀렸습니다. 다만 같은 데이터에서 위치 효과는 +4.59로 그 두 배이고, Map-2(간격 −0.26)와 Wanda 50%(+0.12)는 간격 효과가 0 근처입니다.\nQ. 결국 Qwen3-8B 하나의 이야기 아닌가?\nA. Wanda가 강한 것은 8B뿐입니다(값 토큰 기준 14B +2.32, Qwen2.5 +0.59). 하지만 layer pruning은 Map으로 고른 블록을 빼면 Qwen3-14B(+10.14), Qwen2.5-7B, 다른 계열 Granite(far −89%)에서도 나타납니다. 그래서 주장 범위를 '8B, 그리고 다른 모델에서는 민감한 블록 제거'로 좁혀 말했습니다.\nQ. margin에 닫는 따옴표 토큰이 섞여 있지 않나?\nA. 맞는 지적이라 값 토큰만으로 다시 쟀습니다. 견고성 장의 표가 그 결과이고, 대화 유형 단위 cluster CI로도 사전 등록 예측이 모두 유지됐습니다. NF4는 0 근처, AWQ의 양수는 near 상승 탓입니다.\nQ. 먼 값을 잊는 것인가, 최근 창 밖 두 값의 순서를 못 가리고 첫 언급으로 기우는 것인가?\nA. 좋은 지적입니다. S는 항상 첫 교환에 있어 V보다 더 멀고, far + stale 오류에서 가장 흔한 것은 S를 고른 경우입니다. 그래서 V를 far에 고정하고 S 위치만 옮기는 실험을 사전 등록하고 돌렸습니다(분석 5). Map-2와 Wanda 50%는 S가 첫머리일 때 오히려 가장 덜 아파서, 첫 언급 편향보다는 최근 구간 밖 두 값의 순서 판단 실패에 가깝습니다. BI-1은 첫머리일 때 더 아파서 한 가지로 설명되지 않습니다.\nQ. 데이터가 얼마나 다양한가?\nA. 대화 유형은 24개입니다. 다만 모든 대화가 같은 잡담 문장 72개 가운데 60여 개를 순서만 바꿔 쓰는 합성 템플릿입니다. 이것은 한계로 인정하고, 자연 대화로의 확장이 후속 과제입니다.\nQ. 압축 모델이 그냥 가장 최근 숫자를 베끼는 것 아닌가?\nA. 그래서 따로 시험을 만들었습니다. 요청 직전에 다른 이름표의 숫자를 하나 더 넣어서, 가장 최근 숫자를 베끼면 틀리게 했습니다. 원본도 near는 91% 맞히지만 far는 37%만 맞힙니다. 원본부터 최근 숫자에 끌린다는 뜻입니다. 압축 모델은 더 낮아서, Wanda 50%는 far 11%입니다. 백업 장에 있습니다.\nQ. 왜 이런 손상이 생기나?\nA. 모릅니다. 관찰된 것은 8B에서 Wanda를 attention에만 걸어도 far가 55% 줄고 MLP만으로는 그렇지 않다는 것까지이고, 이것도 사후 분석입니다. 어떤 head가 관련되는지는 다음 실험으로 남겨 두었습니다.");
}
sec("Backup");
{
  const s = slide("Δplacement: far에서 잃은 margin − near에서 잃은 margin",
    "압축이 위치에 따라 다른 손상을 주는지는 이 대비로 봅니다. 압축 전후 margin이 얼마나 줄었는지를 cell마다 구하고, far에서 줄어든 양에서 near에서 줄어든 양을 뺍니다. stale이 있는 쌍과 없는 쌍의 평균입니다. 양수면 먼 값에서 더 많이 잃은 것입니다. 함정이 하나 있습니다. near margin이 오르기만 해도 이 값이 양수가 됩니다. AWQ가 실제로 그랬습니다. 그래서 모든 결과를 near 변화율과 far 변화율로 나눠서 함께 보여 드립니다. 신뢰구간은 시나리오 단위 bootstrap 2천 번입니다.");
  eq(s, "eq_drop", 0.9, 1.6, "drop(c) = m_orig(c) - m_comp(c)");
  eq(s, "eq_dplace", 0.9, 2.15, "Delta placement = 1/2 [(drop far - drop near) + (drop far+stale - drop near+stale)]");
  eq(s, "eq_change", 0.9, 2.85, "near change = (mean compressed near margin - mean original near margin) / mean original near margin", 0.85);
  bullets(s, [
    "Δplacement > 0: far에서 margin을 더 많이 잃었다.",
    "near margin이 오르기만 해도 양수가 된다. 예: AWQ는 near +12%, far +5%인데 Δplacement +1.60. 그래서 near·far 변화율을 항상 함께 적는다.",
    "near 변화율은 위 식, far 변화율도 같은 방식이다.",
    "95% CI: scenario bootstrap (2,000 resamples, 대화 유형별 층화). 대화 유형 자체를 다시 뽑는 cluster CI는 더 넓다 (견고성 슬라이드).",
  ], { x: 0.9, y: 3.75, w: 11.6, h: 2.4 });
}
{
  const s = slide("비교한 압축: 블록을 빼거나, 가중치를 0으로 만들거나, 정밀도를 낮춘다",
    "압축 방법입니다. Layer pruning은 transformer 블록 하나를 통째로 뺍니다. 어느 블록을 뺄지는 두 가지로 골랐습니다. 기존 방법 BI(Block Influence)는 입력과 출력이 가장 비슷한, 하는 일이 적어 보이는 블록을 고릅니다. Sensitivity map, 줄여서 Map은 pilot 데이터에서 블록을 하나씩 빼 보고 Δplacement, 즉 far에서 잃은 margin에서 near에서 잃은 margin을 뺀 값이 가장 큰 블록을 고릅니다. Granite에서는 상대 변화율의 far − near로 골랐습니다. Wanda는 가중치 크기와 입력 크기를 곱한 점수가 작은 절반을 0으로 만드는 unstructured pruning입니다. 4-bit quantization인 AWQ와 NF4는 아무것도 지우지 않고 정밀도만 줄입니다. 결과를 미리 말씀드리면, 무언가를 지우는 앞의 두 방법에서만 위치 손상이 나왔습니다.");
  fig(s, P("k3_methods.png"), "three compression families", { y: 1.4, h: 3.0 });
  table(s, [
    ["이름", "방법", "고르는 기준"],
    ["BI-k", "layer pruning, 블록 k개", "블록 입력·출력 cosine 유사도가 가장 큰 블록 (Men et al., 2024)"],
    ["Map-k", "layer pruning, 블록 k개", "pilot 4개 유형에서 블록 하나씩 빼 보고 Δplacement가 큰 블록 (Granite: 상대 far − near) (이 연구)"],
    ["Wanda p%", "unstructured pruning", "|W| × ‖X‖ 점수 하위 p%를 0으로 (Sun et al., 2024)"],
    ["AWQ, NF4", "4-bit weight quantization", "모든 가중치를 유지하고 정밀도만 낮춤"],
  ], { y: 4.6, colW: [1.6, 3.2, 7.3], fontSize: 14 });
}
{
  const s = slide("실험 구성: Qwen 3개 모델과 다른 계열 2개, 예측은 실행 전에 기록했다",
    "전체 흐름과 무엇을 돌렸는지입니다. 같은 길이의 2×2 대화를 만들고, 압축하고, cell마다 error rate와 margin을 재고, near와 far의 변화를 비교하고, 마지막으로 pilot에서 만든 지도로 모델 안 어디가 관련되는지 봅니다. 주 모델은 Qwen3-8B이고, Qwen3-14B와 Qwen2.5-7B, 다른 계열인 Granite-3.3-8B와 Hermes-2-Pro-Mistral-7B를 margin으로 봤습니다. 지도는 pilot 4개 대화 유형에서만 만들고 평가는 held-out 유형에서 했습니다. 반론마다 실험을 하나씩 붙였고, 여러 개는 결과를 보기 전에 예측을 LOG에 적어 두었습니다. 맞은 예측과 틀린 예측을 모두 보고합니다.");
  fig(s, P("k0_overview.png"), "study pipeline", { x: 0.6, y: 1.4, w: 12.1, h: 2.0 });
  table(s, [
    ["", "구성"],
    ["모델", "Qwen3-8B (36 blocks) · Qwen3-14B (40) · Qwen2.5-7B (28) · Granite-3.3-8B (40) · Hermes-2-Pro-Mistral-7B"],
    ["데이터", "pilot 4 유형 (지도 작성) / held-out 16 유형: 8B 1,024 시나리오, 다른 모델 256, 두 번째 seed 256"],
    ["지표", "error rate (생성, Qwen만), margin (forced prefix, 모든 모델), WikiText NLL"],
    ["사전 등록", "예측과 성공 조건을 실행 전에 docs/LOG.md에 기록: R1–R6, G1, Granite 블록 대조 (부록 A3)"],
  ], { y: 3.5, colW: [1.8, 10.3], fontSize: 15 });
  caption(s, "Granite와 Hermes-2-Pro는 호출 형식이 달라 생성 error rate로 평가할 수 없어 margin만 쓴다 (부록 A5).", 5.9);
}
{
  const s = slide("다른 계열 Granite에서도 앞쪽 블록 하나를 빼면 far margin만 잃는다",
    "Qwen이 아닌 계열에서도 되는지 봤습니다. Granite-3.3-8B는 호출 형식이 달라 error rate로는 평가할 수 없지만 margin으로는 원본이 과제를 풉니다. pilot에서 지도를 새로 만들었고, 규칙대로 블록 1을 골라 held-out 평가 전에 LOG에 적었습니다. 블록 1을 빼면 near는 그대로이고 far margin이 89% 줄어 사전 기준을 모두 충족했습니다. BI가 고른 블록 26은 거의 영향이 없습니다. 블록 1만 특별한지 보려고 주변 블록도 미리 예측을 적고 하나씩 뺐습니다. 블록 2와 4도 far만 크게 잃었고, 블록 0은 전부 무너졌습니다. 블록 4는 far 손실이 40% 미만일 거라고 예측했는데 48%여서 틀렸고, 그대로 보고합니다. Granite에서는 특정 블록 하나가 아니라 앞쪽 몇 블록이 이 역할을 하고, Qwen의 5–20번보다 훨씬 앞쪽입니다.");
  fig(s, P("p10_granite.png"), "Granite block removal", { y: 1.45, h: 4.7 });
  caption(s, "Granite-3.3-8B, held-out 256 scenarios. 블록 1 제거는 WikiText NLL +0.42 (1.96→2.38)로 일반 언어 손실도 크다 (Qwen3-8B map1은 +0.066). 다만 near margin은 그대로다. 블록 1과 0·2·3·4 대조는 사전 등록, 블록 4 예측(far 손실 < 40%)은 틀림 (실제 48%).");
}
{
  const s = slide("A1. 용어", "질문이 나오면 쓰는 슬라이드입니다.");
  table(s, [
    ["용어", "뜻"],
    ["valid value V", "호출 인자에 들어가야 하는 현재 값"],
    ["stale value S", "같은 slot의 예전 값. stale이 없는 cell에서는 같은 숫자가 다른 slot 이름으로 나온 문장(distractor)를 비교 대상으로 쓴다"],
    ["near / far", "V가 호출 93–158 / 2,015–2,080 토큰 앞에 있음. 대화 길이는 약 4,090 토큰으로 같다"],
    ["cell", "near, near + stale, far, far + stale (코드 이름 d0o0, d0o1, d1o0, d1o1)"],
    ["margin m", "forced prefix에서 log P(V) − log P(S). 값의 모든 토큰과 닫는 따옴표 포함"],
    ["Δplacement", "½[(drop_far − drop_near) + (drop_far+stale − drop_near+stale)], drop = 원본 m − 압축 m"],
    ["BI-k / Map-k", "layer pruning k블록. BI: 입력·출력 유사도, Map: pilot에서 블록 하나씩 뺀 Δplacement로 고름 (Granite는 상대 far − near)"],
    ["pilot / held-out", "지도 작성용 4개 대화 유형 / 평가용 16개 유형 (겹치지 않음)"],
    ["CI", "scenario bootstrap 2,000회, 대화 유형별 층화, 95% percentile. 유형 단위 cluster bootstrap은 3–5배 넓다 (견고성 슬라이드)"],
  ], { colW: [2.4, 9.7], fontSize: 14 });
}
{
  const s = slide("A2. Qwen3-8B held-out 전체 수치", "");
  table(s, [
    ["모델", "error rate: near / near+stale / far / far+stale", "error Δplacement", "margin Δplacement", "near / far", "ΔNLL"],
    ["original", ".011 / .000 / .115 / .097", "–", "–", "19.13 / 12.33", "0"],
    ["BI-1 [20]", ".039 / .042 / .225 / .392", "+0.168", "+1.67 [1.45, 1.89]", "−30% / −60%", "+0.019"],
    ["BI-4", ".266 / .314 / .488 / .711", "+0.209", "+4.13 [3.87, 4.39]", "−42% / −99%", "+0.337"],
    ["Map-1 [10]", ".000 / .002 / .079 / .150", "+0.014 [−0.001, 0.028]", "+3.51 [3.31, 3.72]", "+8% / −16%", "+0.066"],
    ["Map-2 [10,13]", ".062 / .069 / .205 / .282", "+0.079", "+2.50", "−17% / −47%", "+0.117"],
    ["block 13 (R6)", "–", "+0.157 [0.135, 0.180]", "+2.64 [2.37, 2.92]", "−25% / −60%", "+0.056"],
    ["Wanda 30 / 50 / 60%", "–", "+0.024 / +0.142 / +0.291", "+0.83 / +4.13 / +3.47", "50%: −16% / −59%", "+0.02 / +0.22 / +0.65"],
    ["AWQ 4-bit", ".053 / .006 / .112 / .126", "−0.010", "+1.60", "+12% / +5%", "+0.05"],
    ["NF4 4-bit", ".038 / .004 / .097 / .107", "−0.019 [−0.029, −0.009]", "−0.24", "+11% / +19%", "+0.035"],
  ], { colW: [2.0, 3.3, 2.0, 2.0, 1.5, 1.3], fontSize: 13 });
  caption(s, "original 행의 near / far는 margin 평균(nats). 대괄호는 제거한 블록 번호 또는 95% CI.", 6.2);
}
{
  const s = slide("A2. Qwen3-14B와 Qwen2.5-7B", "");
  table(s, [
    ["모델", "압축", "error rate: near / near+stale / far / far+stale", "error Δplacement", "margin Δplacement", "near / far"],
    ["14B", "BI-2 [33,35]", ".006 / .000 / .000 / .016", "−0.001", "+0.17 [−0.06, 0.40]", "−9% / −11%"],
    ["14B", "Map-1 [17]", ".000 / .021 / .042 / .151", "+0.081 [0.059, 0.103]", "+5.05 [4.41, 5.73]", "−8% / −35%"],
    ["14B", "Map-2 [14,17]", ".000 / .004 / .169 / .325", "+0.239 [0.205, 0.271]", "+8.77 [7.76, 9.81]", "−11% / −58%"],
    ["14B", "Wanda 50%", ".000 / .000 / .015 / .036", "+0.020 [0.006, 0.034]", "+1.88 [1.47, 2.32]", "−23% / −37%"],
    ["2.5", "Map-1 [4]", "–", "+0.106", "+1.59", "0% / −18%"],
    ["2.5", "Map-2 [4,12]", "–", "+0.421", "+2.92", "−18% / −59%"],
    ["2.5", "BI-1", "–", "+0.02", "−1.39", "−17% / −7%"],
    ["2.5", "Wanda 50%", "–", "+0.019", "+0.59", "−11% / −22%"],
  ], { colW: [0.9, 1.9, 3.4, 2.2, 2.1, 1.6], fontSize: 14 });
  caption(s, "원본 margin: 14B near 23.28 / far 19.55, 2.5 near 11.52 / far 8.48. 두 모델 held-out은 256 scenarios.", 6.0);
}
{
  const s = slide("A3. 실행 전에 적은 예측과 결과", "");
  table(s, [
    ["", "반론", "예측", "결과", "판정"],
    ["R1", "8B에서만 강한 건 여유 차이 아닌가", "NLL을 맞추면 14B·2.5도 Wanda Δplacement ≥ +2.0", "14B +1.88, 2.5 +0.59", "틀림"],
    ["R2", "calibration 데이터 탓 아닌가", "(a) 과제 대화 calibration < +2.0  (b) 다른 UltraChat 표본 +4.13 ± 1.0", "(a) +2.74  (b) +4.92", "(a) 틀림 (b) 맞음"],
    ["R3", "시나리오 우연 아닌가", "seed 2: 부호 유지, 크기 50% 이상, 양자화 ≤ +0.02", "6개 압축 모델 모두 충족", "맞음"],
    ["R4", "pilot에서만 잰 것 아닌가", "held-out 순위 상관 ≥ 0.6, 지도 상위 > 대조", "0.89, 모두 큼", "맞음"],
    ["R5", "왜 Wanda인가", "magnitude pruning 50%가 위치 손상 더 큼", "붕괴 (ΔNLL +1.80, near −91%)", "틀림"],
    ["R6", "8B Map은 near 상승에 오염", "블록 13 제거: far ≥ 40% 손실, 상대 far − near ≥ +0.20", "far −60%, +0.35", "맞음"],
    ["G1", "Qwen에서만 되는가", "Granite Map 블록 1: 다섯 기준", "far −89%, Δplacement +2.33", "맞음"],
    ["G1c", "블록 1만 특별한가", "블록 0·2·3·4 각각 결과 예측", "0·2·3 맞음, 4 틀림 (far −48%)", "부분"],
  ], { colW: [0.6, 2.7, 4.0, 3.2, 1.6], fontSize: 13 });
  caption(s, "모두 docs/LOG.md에 실행 전 기록. 그 밖에 틀린 예측: Map-4 붕괴, NF4 error Δplacement CI가 0 아래.", 6.3);
}
{
  const s = slide("A4. 원본 logit lens의 중간층 음수 구간은 세 Qwen 모델 모두 있지만 위치가 다르다",
    "logit lens로 블록마다 원본의 near margin을 읽으면, 세 모델 모두 중간 어딘가에서 음수로 갔다가 마지막 15% 블록에서야 크게 양수가 됩니다. 8B와 2.5는 상대 깊이 0.55에서 0.8 사이로 거의 겹칩니다. 14B는 0.4부터 0.9까지 넓습니다. 그래서 처음에 말했던 '22–28층 현상'은 고정된 깊이의 특징이 아닙니다. tuned lens 없이 중간층을 읽는 건 불안정하므로, 이것이 모델 내부 현상인지 lens의 오차인지는 가르지 못했습니다.");
  fig(s, P("p12_lens.png"), "logit lens near margin by relative depth", { y: 1.45, h: 4.7 });
  caption(s, "near cell, 원본, 96 scenarios. 최저점: 8B −8.6 (0.80), 14B −14.6 (0.49), 2.5 −11.3 (0.78). 사후 분석.", 6.2);
}
{
  const s = slide("A5. 다른 계열: error rate는 불가, margin은 Granite·Hermes만 가능",
    "다른 계열 네 개는 실행 전에 정한 기준, 원본 near error 10% 이하를 넘지 못했습니다. 이유가 다릅니다. Llama 계열은 형식과 무관한 margin으로 봐도 정답 선택률이 40–65%로 과제를 못 풉니다. Granite와 Hermes-2-Pro는 margin으로 보면 정답을 고릅니다. 호출 형식이 안 맞았을 뿐입니다.");
  table(s, [
    ["모델", "원본 near error (생성)", "주된 생성 오류", "P(m > 0): near / near+stale / far / far+stale", "margin near / far"],
    ["Llama-3.1-8B", ".29 / .42", "앞쪽·distractor 값 선택", ".55 / .39 / .65 / .44", "0.13 / 0.82"],
    ["Hermes-3-Llama", ".14 / .25", "stale·distractor 값", "–", "–"],
    ["Granite-3.3-8B", ".60 / .65", "호출 없음 (28%는 다른 형식의 호출 의도)", ".95 / .93 / .93 / .85", "3.61 / 2.59"],
    ["Hermes-2-Pro-Mistral", ".99 / .98", "거절·형식 오류", ".87 / .89 / .70 / .59", "5.20 / 2.03"],
    ["(참고) Qwen3-8B", ".011 / .000", "–", "1.00 / 1.00 / .95 / .94", "19.13 / 12.33"],
  ], { colW: [2.2, 1.9, 3.0, 3.4, 1.6], fontSize: 14 });
  caption(s, "margin 평가 기준(원본 수치를 본 뒤 적음): 두 near cell P(m > 0) ≥ .85, near 평균 ≥ 2 nats이고 far보다 큼. Hermes-2-Pro는 간신히 통과라 약한 근거로만 쓴다.", 5.9);
}
{
  const s = slide("A6. 발표 준비 중 바로잡은 주장", "");
  table(s, [
    ["처음 주장", "바로잡은 내용", "이유"],
    ["8B에서도 Map이 BI보다 낫다", "14B·2.5에서만", "BI의 블록 20이 far 손실 3위. 블록 13 제거(R6)와 같은 크기"],
    ["Wanda 위치 손상은 세 모델 공통", "8B에서만 강하다", "NLL을 맞춘 14B·2.5에서 약함 (R1 틀림)"],
    ["원본 lens의 22–28층 현상", "중간층 음수 구간은 세 모델 공통, 위치는 다름", "14B·2.5 lens 비교"],
    ["AWQ도 위치 손상 (+1.60)", "손상 아님", "near 상승(+12%)이 대부분. 그래서 near·far를 항상 나눠 적음"],
    ["'18·20번 attention이 담당'", "블록 5–20에 퍼져 있음, 지도로 예측 가능", "무작위 대조 16 MLP가 예측을 넘음"],
    ["Granite 블록 1이 핵심", "앞쪽 블록 1·2·4가 각각 far를 지움", "블록 대조 (G1c)"],
    ["선형 사상 잔차로 문턱 효과 배제", "배제하지 못함 (부록 A7)", "near가 오르는 rand4_3도 음수 (12/8 외부 감사)"],
    ["Map = far margin 손실 큰 블록", "Δplacement가 큰 블록 (Granite: 상대 far − near)", "코드의 실제 선택 기준 (12/8 외부 감사)"],
  ], { colW: [3.6, 3.9, 4.6], fontSize: 15 });
}
{
  const s = slide("A7. (참고) 선형 사상 잔차 검정은 손상과 near 상승을 가르지 못한다",
    "Reviewer라면 이렇게 물을 겁니다. 원래 far margin이 작으니, 똑같이 깎여도 far가 먼저 0 아래로 내려가는 것 아니냐. 그래서 압축 전후 margin 관계를 직선 m' = c·m + b로 맞추고, 그 직선으로 설명되지 않는 잔차를 far와 near로 나눠 뺐습니다. 처음에는 이 잔차를 문턱 효과 반론의 답으로 썼지만 본문에서 뺐습니다. 이유는 두 가지입니다. 무작위 4블록(rand4_3)은 near가 오르는 경우인데도 −4.7로 음수가 나와, 이 검정이 손상과 near 상승을 가르지 못합니다. 또 기울기 c를 1로 고정하면 잔차의 far − near는 −Δplacement와 같아져 새 정보가 없습니다. 문턱 효과 반론에는 near·far 변화율과 부호 기준 Δplacement(견고성 슬라이드)로 답합니다.");
  fig(s, P("p04_resid.png"), "far minus near residual after linear map", { y: 1.4, h: 4.25 });
  eq(s, "eq_linmap", 3.7, 5.65, "m_comp = c m_orig + b + r; report mean r far - mean r near", 0.9);
  caption(s, "Qwen3-8B. 결론에 쓰지 않는 참고 그림. c = 1로 고정하면 잔차 far − near = −Δplacement. near가 오르는 rand4_3도 −4.7로 음수다.");
}
{
  const s = slide("A8. 참고문헌", "");
  const refs = [
    "Dutta, Krishnan, Kwatra et al. Accuracy is Not All You Need. arXiv 2407.09141 (2024).",
    "Wu, Dhiman, Koshiyama et al. Which Decisions Low-Bit Quantization Breaks, and How to Predict Them. arXiv 2608.06564 (2026).",
    "Guo, Fang, Gu et al. When Context Changes: Understanding Update Failures in LLMs (CICM). arXiv 2609.38866 (2026).",
    "Shahrabi-Farahani, Rahmati. Compress and Forget: bitsandbytes Quantization Amplifies Proactive Interference in LLMs. arXiv 2608.18578 (2026).",
    "Movva, Loke et al. Does Quantization Erode Grounding? A Faithfulness Audit of On-Device LLM Compression. GroundLM Workshop 2026.",
    "Song, Wang, Li et al. Demystifying the Roles of LLM Layers in Retrieval, Knowledge, and Reasoning. arXiv 2510.02091 (2025).",
    "Li, Xu, Yin et al. SliMOO: Interpretable Multi-Objective Evolutionary Search for LLM Depth Pruning. arXiv 2610.27812 (2026).",
    "Ding, Tong, Duan et al. Pruning as a Cooperative Game: Surrogate-Assisted Layer Contribution Estimation for LLMs. ICLR 2026.",
    "Men, Xu, Zhang et al. ShortGPT: Layers in LLMs are More Redundant Than You Expect (Block Influence). arXiv 2403.03853 (2024).",
    "Sun et al. A Simple and Effective Pruning Approach for LLMs (Wanda). ICLR 2024.",
    "Lin et al. AWQ: Activation-aware Weight Quantization. MLSys 2024.   Dettmers et al. QLoRA (NF4). NeurIPS 2023.",
    "Jaiswal et al. Compressing LLMs: The Truth is Rarely Pure and Never Simple (LLM-KICK). ICLR 2024, arXiv 2310.01382.",
    "Dong et al. Can Compressed LLMs Truly Act? (ACBench). ICML 2025, arXiv 2505.19433.   Wu et al. Retrieval Head Mechanistically Explains Long-Context Factuality. arXiv 2404.15574.",
    "Wang, Lyu, Su et al. When Fewer Layers Break More Chains. arXiv 2510.22228 (2025).   Shrestha et al. On the Limits of Layer Pruning for Generative Reasoning. arXiv 2602.01997 (2026).",
  ];
  text(s, refs.map((r, i) => ({ text: r, options: i < refs.length - 1 ? { breakLine: true } : {} })), { x: 0.6, y: 1.4, w: 12.1, h: 5.3, fontSize: 13, color: INK, paraSpaceAfter: 3 });
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  const JSZip = require(require.resolve("jszip", { paths: [require.resolve("pptxgenjs")] }));
  const zip = await JSZip.loadAsync(fs.readFileSync(OUT));
  for (const f of Object.keys(zip.files).filter((n) => /^ppt\/theme\/theme\d+\.xml$/.test(n))) {
    let x = await zip.file(f).async("string");
    x = x.replace(/<a:ea typeface=""\/>/g, `<a:ea typeface="${FONT}"/>`).replace(/script="Hang" typeface="[^"]*"/g, `script="Hang" typeface="${FONT}"`);
    zip.file(f, x);
  }
  const out = new JSZip();            // copy files only: folder entries upset some cloud viewers
  for (const n of Object.keys(zip.files).filter((k) => !zip.files[k].dir)) out.file(n, await zip.file(n).async("uint8array"), { createFolders: false });
  fs.writeFileSync(OUT, await out.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
  console.log("wrote", OUT);
})();
