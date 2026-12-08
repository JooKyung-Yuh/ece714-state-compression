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
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.9, fontSize: 26, bold: true, color: INK, valign: "middle", align: "left" }, text: "" } },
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
  s.addText(title, { placeholder: "title" });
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
sec("Introduction");
{
  const s = pres.addSlide({ masterName: "TITLE", sectionTitle: section });
  s.addText("일부 압축은 대화 앞쪽의 값부터 잊게 만든다", { placeholder: "title" });
  s.addText("In Qwen3-8B, layer pruning and Wanda damage recall of values far back in a conversation; in other models, removing map-selected blocks does\n여주경 · ECE714 차세대컴퓨팅특론 기말 발표 · 2026-12-09", { placeholder: "body" });
  s.addNotes("안녕하세요. 오늘 발표를 한 문장으로 요약하면, 일부 압축은 perplexity 같은 일반 지표로는 거의 안 보이는데 대화 앞쪽에서 나온 값을 다시 써야 할 때만 골라서 틀리는 손상을 만든다는 것입니다. 가장 강한 결과는 Qwen3-8B이고, 다른 모델에서는 민감한 블록을 골라 뺄 때 나타납니다. 어떤 압축에서 생기고 어떤 압축에서는 안 생기는지, 그리고 모델 안 어디와 관련되는지를 보여 드리겠습니다.");
}
{
  const s = slide("에이전트는 대화 앞쪽에서 들은 값을 나중에 그대로 다시 써야 한다",
    "고객지원 에이전트를 생각해 보겠습니다. 손님이 처음에 주문 번호를 말하고, 곧 번호를 정정합니다. 그 뒤로 2천 토큰쯤 다른 요청과 잡담이 이어지고, 마지막에 '그 주문 취소해 주세요'라고 합니다. 모델은 도구 호출 인자에 정정된 번호 489340을 넣어야 합니다. 정정된 번호를 valid value, 예전 번호를 stale value라고 부르겠습니다. 이 '앞쪽에서 들은 값을 다시 쓰는 능력'이 오늘의 대상입니다.");
  const line = (t, o = {}) => ({ text: t, options: Object.assign({ breakLine: true }, o) });
  text(s, [
    line("user:  Hi, I have a question about order 439840.", { color: RED }),
    line("user:  Sorry, the order number is 489340.", { color: BLUE }),
    line("   … other requests and small talk (≈2,000 tokens) …", { color: MUTE, italic: true }),
    line("user:  Please cancel that order."),
    { text: 'call:  cancel_order(order_id="489340")', options: { bold: true, color: BLUE } },
  ], { x: 0.8, y: 1.75, w: 7.8, h: 3.4, fontFace: "Courier New", fontSize: 16, paraSpaceAfter: 14 });
  text(s, [
    { text: "valid value  ", options: { bold: true, color: BLUE } }, { text: "489340: 지금 써야 하는 값", options: { breakLine: true } },
    { text: "stale value  ", options: { bold: true, color: RED } }, { text: "439840: 같은 slot의 예전 값", options: { breakLine: true } },
    { text: " ", options: { breakLine: true } },
    { text: "질문: 압축 모델은 valid value가 멀리 있을 때 더 많이 틀리는가?", options: { bold: true } },
  ], { x: 8.9, y: 1.9, w: 3.8, h: 3.6, fontSize: 18, paraSpaceAfter: 6 });
  caption(s, "예시는 실험 데이터의 형식을 줄인 것이다. 실제 대화는 약 4,090 토큰, 16개 대화 유형.");
}
{
  const s = slide("기존 평가로는 '멀어서 틀렸다'를 따로 떼어 낼 수 없다",
    "압축 논문은 보통 perplexity와 짧은 문제 정확도로 평가합니다. 긴 대화 벤치마크도 있지만, 거기서는 값의 위치, stale value와의 충돌, 대화 길이가 함께 바뀝니다. 그래서 '멀리 있어서 틀렸다'를 따로 떼어 낼 수 없습니다. 이 연구는 길이를 고정하고 위치와 충돌만 바꾸는 과제를 만들어 이 효과만 잽니다. 연구 질문은 세 가지입니다.");
  const cell = (t, o = {}) => ({ text: t, options: Object.assign({ border: [{ type: "none" }, { type: "none" }, { pt: 0.5, color: RULE }, { type: "none" }] }, o) });
  const head = ["", "무엇을 재나", "valid value의 위치"].map((t) => cell(t, { bold: true, color: MUTE, fontSize: 15, border: [{ type: "none" }, { type: "none" }, { pt: 1.5, color: INK }, { type: "none" }] }));
  const rows = [
    ["압축 논문의 평가", "WikiText perplexity, 짧은 문제 정확도", "다루지 않음"],
    ["긴 대화·에이전트 벤치마크", "긴 대화 전체의 정확도", "위치·충돌·길이가 함께 바뀜"],
  ].map((r) => [cell(r[0], { bold: true }), cell(r[1]), cell(r[2])]);
  const ours = ["이 연구", "같은 길이에서 위치와 충돌만 바꿈", "위치 효과만 분리"].map((t) =>
    cell(t, { bold: true, color: BLUE, fill: { color: "EEF4FA" }, border: [{ type: "none" }, { type: "none" }, { pt: 1.5, color: INK }, { type: "none" }] }));
  s.addTable([head, ...rows, ours], { x: 0.6, y: 1.55, w: 12.1, colW: [3.4, 5.0, 3.7], rowH: [0.5, 0.62, 0.62, 0.62], fontFace: FONT, fontSize: 18, color: INK, margin: [0, 0.12, 0, 0.12], valign: "middle" });
  text(s, "예: LLM-KICK은 perplexity가 pruning 손상을 놓친다고 보고했고, ACBench는 압축 모델의 에이전트 능력을 쟀다.", { x: 0.6, y: 4.12, w: 12.1, h: 0.35, fontSize: 14, color: MUTE });
  const rq = [
    ["RQ1", "압축은 far의 valid value를 near보다 더 많이 잊게 하는가?"],
    ["RQ2", "그 손상은 일반 능력 손실(WikiText NLL)로 설명되는가?"],
    ["RQ3", "압축 방법과 모델 안의 위치 중 무엇이 손상을 정하는가?"],
  ];
  rq.forEach(([k, q], i) => {
    const x = 0.6 + i * 4.1;
    s.addShape(pres.shapes.RECTANGLE, { x, y: 4.75, w: 3.9, h: 1.6, fill: { color: "F5F7FA" }, line: { color: "F5F7FA" } });
    s.addShape(pres.shapes.RECTANGLE, { x, y: 4.75, w: 0.07, h: 1.6, fill: { color: BLUE }, line: { color: BLUE } });
    text(s, k, { x: x + 0.3, y: 4.9, w: 3.4, h: 0.4, fontSize: 18, bold: true, color: BLUE });
    text(s, q, { x: x + 0.3, y: 5.35, w: 3.45, h: 0.95, fontSize: 18 });
  });
}
{
  const s = slide("Qwen3-8B: layer pruning과 Wanda는 먼 값을 먼저 잊고, 4-bit는 그렇지 않다",
    "결과부터 보여 드리겠습니다. Qwen3-8B에서 압축 방법별로, valid value가 가까울 때(near, 빈 원)와 멀 때(far, 채운 원) 모델의 확신, margin이 원본 대비 얼마나 변했는지입니다. 세로줄은 95% 신뢰구간입니다. 블록 하나를 빼면 near는 30% 줄지만 far는 60% 줄어듭니다. Wanda 50%도 16% 대 59%입니다. 반면 AWQ와 NF4는 둘 다 오히려 조금 올라갑니다. 아래 숫자는 일반 능력 손실인 WikiText NLL 증가입니다. 블록 하나 제거는 NLL이 0.02밖에 안 오르는데 far margin은 60% 줄어듭니다. 나머지 발표는 이 그림을 하나씩 뜯어보는 과정입니다.");
  fig(s, P("p01_teaser.png"), "Qwen3-8B near/far margin change by compression method", { y: 1.45, h: 4.8 });
  caption(s, "Qwen3-8B, held-out 1,024 scenarios. BI-1: BI로 고른 블록 1개 제거, Map-2: sensitivity map으로 고른 블록 2개 제거. 구간은 scenario bootstrap 95% CI.");
}

sec("Task and metrics");
{
  const s = slide("과제: 길이는 고정하고, valid value의 위치와 stale value의 유무만 바꾼다",
    "실험 설계입니다. 대화 길이는 약 4,090 토큰으로 고정합니다. 바꾸는 것은 두 가지입니다. 첫째, valid value V가 호출 직전 약 130 토큰 앞(near)에 있느냐, 약 2,050 토큰 앞(far)에 있느냐. 둘째, 같은 slot에 stale value S가 있느냐, 아니면 다른 slot의 비슷한 숫자만 있느냐. stale value는 항상 대화 첫 교환에 있고, 움직이는 것은 V뿐입니다. 그래서 far에서는 S와 V가 가까워지는데, 이 간격 자체가 원인이 아닌지는 따로 확인했습니다. 그래서 한 시나리오가 네 cell로 만들어지고, 네 cell은 문장이 같고 값의 자리만 다릅니다. 평가 데이터는 16개 대화 유형의 1,024 시나리오, cell로는 4,096개입니다.");
  fig(s, P("k1_design.png"), "2x2 design: near/far x with/without stale value", { y: 1.5, h: 4.1 });
  caption(s, "near: V는 호출 93–158 토큰 앞 · far: 2,015–2,080 토큰 앞. S는 첫 교환에 고정. S–V 간격만 바꾼 대조(gap 데이터)에서 압축×간격 효과는 0 근처 (BI-4: −0.003 [−0.040, +0.036]).", 5.85);
}
{
  const s = slide("지표: margin은 맞고 틀림 아래의 확신까지 잰다",
    "지표는 두 가지입니다. 하나는 실제로 생성한 호출의 인자가 틀린 비율, error rate입니다. 다른 하나가 margin입니다. 호출 앞부분을 강제로 넣어 두고, 인자 자리에서 valid value V의 로그 확률과 stale value S의 로그 확률의 차이를 잽니다. 값이 여러 토큰이면 토큰 로그 확률을 다 더합니다. 양수면 V 쪽, 음수면 S 쪽으로 기운 것입니다. error rate는 문턱을 넘을 때만 바뀌지만 margin은 아직 맞히고 있지만 확신이 줄어든 것까지 보입니다. 생성 형식과 무관해서 호출 형식이 다른 모델도 잴 수 있습니다.");
  fig(s, P("k2_margin.png"), "illustration of the margin", { x: 0.6, y: 1.6, w: 6.4, h: 3.9 });
  text(s, [
    { text: "prefix: 호출의 앞부분, 예: cancel_order(order_id=\"", options: { breakLine: true } },
    { text: "S: stale value. stale이 없는 cell에서는 distractor", options: { breakLine: true } },
    { text: "m > 0이면 valid value 쪽으로 기운다", options: { breakLine: true } },
    { text: " ", options: { breakLine: true } },
    { text: "error rate: 생성한 호출의 인자가 틀린 비율", options: {} },
  ], { x: 7.3, y: 2.5, w: 5.4, h: 3.0, fontSize: 17, paraSpaceAfter: 4 });
  eq(s, "eq_margin", 7.3, 1.8, "m = log P(V | prefix) - log P(S | prefix)", 0.95);
  caption(s, "왼쪽 그림의 숫자는 예시이며 측정값이 아니다.");
}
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

sec("Results");
{
  const s = slide("블록 하나만 빼도, far + stale cell의 error rate가 9.7%에서 39%로 오른다",
    "실제 생성 결과로 보면 이렇습니다. 원본은 valid value가 가까우면 거의 안 틀리고, 멀리 있으면 10% 정도 틀립니다. 원본도 먼 값에 약하다는 것이 흥미로운데, 이건 뒤의 probe에서 다시 나옵니다. BI로 고른 블록 하나를 빼면 near cell은 4% 정도지만 far + stale cell은 9.7%에서 39%로 뜁니다. Wanda 50%도 33%입니다. 같은 cell에서 AWQ는 12.6%로 거의 그대로입니다.");
  fig(s, P("p02_error_cells.png"), "error rate per cell", { y: 1.45, h: 4.8 });
  caption(s, "Qwen3-8B, held-out 1,024 scenarios, scenario bootstrap 95% CI.");
}
{
  const s = slide("일반 능력 손실(NLL)로는 이 손상을 예측할 수 없다",
    "이게 모델이 전반적으로 나빠진 부산물이냐는 질문입니다. 가로축이 WikiText NLL 증가, 세로축이 margin 변화율이고, 빈 원이 near, 채운 원이 far입니다. 같은 방법의 두 점을 세로선으로 이었습니다. 점들이 한 줄에 모이지 않습니다. 가장 분명한 비교는 왼쪽입니다. BI-1과 Wanda 30%는 NLL이 둘 다 0.02 올랐습니다. 그런데 BI-1은 far margin이 60% 줄었고 Wanda 30%는 5%만 줄었습니다. 일반 손실이 같아도 위치 손상은 열 배 넘게 다릅니다.");
  fig(s, P("p03_nll.png"), "NLL increase vs margin change", { y: 1.45, h: 4.8 });
  caption(s, "Qwen3-8B. BI-1과 Wanda 30%: ΔNLL 모두 +0.02, far margin −60% 대 −5%.");
}
{
  const s = slide("Layer pruning의 위치 손상은 다른 모델과 두 번째 seed에서도 나타난다",
    "규모, 세대, 계열, 데이터 seed를 바꿔도 남는지 봤습니다. Δplacement와 95% 신뢰구간입니다. 위 줄 왼쪽 두 칸이 Qwen3-8B의 원래 데이터와 새로 생성한 두 번째 seed입니다. seed를 바꿔도 크기가 거의 같고, 이건 실행 전에 적은 예측대로입니다. Qwen3-14B에서 Map-2는 +8.8로 가장 큽니다. Granite에서도 Map으로 고른 블록 하나가 +2.3입니다. 한편 BI는 14B, 2.5, Granite, Hermes에서 위치 손상이 거의 없습니다. 이건 뒤의 Map 대 BI 비교에서 다룹니다. NF4는 0 근처입니다.");
  fig(s, P("p05_models.png"), "Delta placement across models and seeds", { x: 0.6, y: 1.4, w: 8.4, h: 5.0 });
  text(s, [
    { text: "Δplacement > 0", options: { bold: true, breakLine: true } },
    { text: "far에서 margin을 더 많이 잃음", options: { breakLine: true } },
    { text: " ", options: { breakLine: true } },
    { text: "seed 2", options: { bold: true, breakLine: true } },
    { text: "새로 생성한 256 시나리오. 예측(부호 유지, 크기 50% 이상, 양자화 ≤ +0.02)을 실행 전에 기록했고 모두 충족", options: { breakLine: true } },
    { text: " ", options: { breakLine: true } },
    { text: "색: BI 파랑, Map 보라, Wanda 빨강, AWQ 초록, NF4 주황", options: {} },
  ], { x: 9.4, y: 1.8, w: 3.4, h: 4.4, fontSize: 15, color: "444444" });
}
{
  const s = slide("견고성: 값 토큰만 재고, 대화 유형 단위로 신뢰구간을 잡아도 far 손실은 남는다",
    "외부 감사에서 두 가지 지적을 받았습니다. 첫째, 지금까지 margin에는 값 뒤의 닫는 따옴표 토큰이 들어가 있었고, 이 토큰 하나가 정답값과 예전값 사이에 최대 3.4 nats 차이를 만들었습니다. 그래서 따옴표를 빼고 값 토큰만으로 다시 쟀습니다. 둘째, 신뢰구간이 시나리오 단위였는데, 대화 유형 자체를 다시 뽑는 cluster bootstrap으로 바꾸면 구간이 3에서 5배 넓어집니다. 이 표는 두 가지를 모두 적용한 결과입니다. 손상 모델은 모두 far가 near보다 크게 줄고 구간이 0 위에 있습니다. 실행 전에 적은 예측대로입니다. AWQ는 여전히 Δplacement가 양수지만 near가 오른 탓이고 far는 거의 그대로입니다. 위키 글에서 위치 구간별 NLL을 재면 뒤쪽 구간이 더 나빠지지 않아서, 이 손상은 일반 언어 손실에서는 위치 효과로 보이지 않습니다.");
  table(s, [
    ["모델", "압축", "near 변화", "far 변화", "Δplacement [유형 cluster 95% CI]"],
    ["Qwen3-8B", "BI-1 / BI-4", "−34% / −48%", "−66% / −101%", "+2.04 [0.87, 3.17] / +3.78 [2.05, 5.47]"],
    ["", "Map-1 / Map-2", "+4% / −16%", "−20% / −46%", "+3.75 [2.80, 4.71] / +3.12 [1.72, 4.66]"],
    ["", "Wanda 30% / 50%", "0% / −20%", "−7% / −60%", "+1.01 [0.39, 1.59] / +4.22 [2.91, 5.66]"],
    ["", "AWQ / NF4", "+10% / +10%", "+2% / +16%", "+1.97 (near 상승) / −0.10 [−0.68, 0.57]"],
    ["Qwen3-14B", "BI-2 / Wanda 50%", "−9% / −18%", "−12% / −32%", "+0.22 [−0.07, 0.50] / +2.32 [1.35, 3.37]"],
    ["", "Map-1 / Map-2", "−8% / −10%", "−35% / −59%", "+5.59 [3.87, 7.66] / +10.14 [6.91, 13.61]"],
    ["Granite-3.3-8B", "BI-1 / Map-1 (블록 1)", "−1% / −5%", "−2% / −89%", "+0.02 [−0.06, 0.10] / +2.48 [1.95, 3.02]"],
  ], { y: 1.5, colW: [1.9, 2.4, 1.9, 1.9, 4.0], fontSize: 15 });
  caption(s, "값 토큰만 잰 margin (닫는 따옴표 제외), held-out (8B 1,024, 14B·Granite 256 scenarios). 무작위 4블록(rand4_3)은 재측정 중. S–V 간격 대조(gap96): Map-2·Wanda 50%는 간격 효과 0 근처, BI-1은 간격 효과 +2.0도 있음(위치 효과 +4.6의 절반, 예측 틀림). 위치 구간별 WikiText NLL: 뒤/앞 증가 비율 모두 1.5 미만.", 5.4);
}
{
  const s = slide("압축 모델은 '가장 최근 숫자'를 고르는 쪽으로 더 기운다",
    "그럼 무엇이 망가지는 걸까요. 하나의 가설은 압축 모델이 '가장 최근에 나온 숫자를 쓰는' 쉬운 규칙으로 물러난다는 것입니다. 그런데 2×2 과제는 '같은 slot의 최근 값'이라는 규칙으로 다 풀립니다. 그래서 그 규칙이 틀리도록, valid value 뒤에 다른 숫자를 하나 더 넣은 probe를 따로 만들었습니다. 원본도 valid value가 멀면 37%만 맞힙니다. 원본부터 최근 숫자를 선호한다는 뜻입니다. 압축 모델은 더 심합니다. AWQ는 near와 far가 비슷한 비율로 떨어지지만, Wanda 50%와 BI-4는 far가 각각 11%, 6%까지 떨어집니다.");
  fig(s, P("p06_probe.png"), "recency probe accuracy", { y: 1.45, h: 4.7 });
  caption(s, "Recency probe: valid value 뒤에 더 최근의 다른 숫자를 넣어 '최근 숫자' 규칙이 틀리게 만든 과제. Qwen3-8B, 체크인 유형 제외, 95% CI.");
}
{
  const s = slide("손상은 처음 1,000 토큰 안에서 생기고, 그 뒤로는 거의 평평하다",
    "거리에 따라 서서히 줄어드는지 봤습니다. valid value의 위치를 여덟 군데로 옮겨 가며 margin을 쟀습니다. 압축 모델의 margin은 처음 천 토큰 안에서 급하게 떨어지고 그 뒤로는 거의 평평합니다. 그러니까 '멀수록 계속 나빠진다'보다 '최근 구간을 벗어나면 한 번 크게 떨어진다'에 가깝습니다. 3천 토큰 이상은 valid value와 stale value가 붙어 버려서 점선으로 표시했습니다. 이 분석은 사후 분석입니다.");
  fig(s, P("p07_distance.png"), "margin vs distance", { y: 1.45, h: 4.7 });
  caption(s, "Qwen3-8B, 96 scenarios × 8 positions, 사후 분석. 500 토큰 구간별 평균 (구간당 96–133). 3,000 토큰 이상(점선)은 V가 S와 붙어 해석하지 않는다.");
}

sec("Where in the model");
{
  const s = slide("Pilot에서 만든 블록 지도가 held-out 유형의 sublayer 민감도를 예측한다",
    "어느 층이 관련되는지입니다. pilot 4개 유형에서 블록을 하나씩 빼 보며 sensitivity map을 만들었습니다. 그 지도의 상위 블록에서 attention과 MLP를 하나씩 끄는 실험을, 지도를 만들 때 쓰지 않은 held-out 유형에서 했습니다. 가로축이 pilot, 세로축이 held-out에서 잰 상대 far − near 손실입니다. 점들이 대각선 근처에 있고, 그림의 축 기준 순위 상관은 0.92, 실행 전에 정한 지표인 Δplacement 기준으로는 0.89입니다. 지도 상위 sublayer 8개가 대조 4개보다 모두 큽니다. 다만 손상은 한 곳에 모여 있지 않고 블록 5에서 20 사이에 퍼져 있습니다. 그래서 주장은 '국소화됐다'가 아니라 '지도로 예측할 수 있다'입니다.");
  fig(s, P("p08_sublayer.png"), "pilot vs held-out sublayer sensitivity", { x: 0.6, y: 1.45, w: 6.6, h: 4.9 });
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
  const s = slide("Map이 BI보다 위치 손상을 잘 찾는 것은 Qwen3-14B·Qwen2.5-7B뿐이다",
    "그럼 저희 지도가 기존 BI보다 나은가. 모델마다 다릅니다. 14B에서는 BI가 맨 끝 블록들을 골라서 위치 손상이 거의 없고, Map으로 고른 블록은 far margin을 58% 잃게 합니다. 2.5도 비슷합니다. 하지만 8B에서는 BI가 고른 20번 블록이 이미 far margin을 많이 잃게 하는 블록이었습니다. 지도 1위 블록 13만 뺀 사전 등록 실험(R6)과 BI 블록 20 제거는 둘 다 far 60% 손실입니다. 그래서 'Map이 BI보다 낫다'는 14B와 2.5에서만 주장합니다.");
  fig(s, P("p09_map_vs_bi.png"), "Map vs BI per model", { y: 1.45, h: 4.8 });
  caption(s, "8B Map-1은 near가 오히려 올라(+8%) 위치 대비가 커 보인다. 그래서 near를 바꾸지 않는 블록 13 제거를 따로 사전 등록했다 (R6: far −60%).");
}
{
  const s = slide("다른 계열 Granite에서도 앞쪽 블록 하나를 빼면 far margin만 잃는다",
    "Qwen이 아닌 계열에서도 되는지 봤습니다. Granite-3.3-8B는 호출 형식이 달라 error rate로는 평가할 수 없지만 margin으로는 원본이 과제를 풉니다. pilot에서 지도를 새로 만들었고, 규칙대로 블록 1을 골라 held-out 평가 전에 LOG에 적었습니다. 블록 1을 빼면 near는 그대로이고 far margin이 89% 줄어 사전 기준을 모두 충족했습니다. BI가 고른 블록 26은 거의 영향이 없습니다. 블록 1만 특별한지 보려고 주변 블록도 미리 예측을 적고 하나씩 뺐습니다. 블록 2와 4도 far만 크게 잃었고, 블록 0은 전부 무너졌습니다. 블록 4는 far 손실이 40% 미만일 거라고 예측했는데 48%여서 틀렸고, 그대로 보고합니다. Granite에서는 특정 블록 하나가 아니라 앞쪽 몇 블록이 이 역할을 하고, Qwen의 5–20번보다 훨씬 앞쪽입니다.");
  fig(s, P("p10_granite.png"), "Granite block removal", { y: 1.45, h: 4.7 });
  caption(s, "Granite-3.3-8B, held-out 256 scenarios. 블록 1 제거는 WikiText NLL +0.42 (1.96→2.38)로 일반 언어 손실도 크다 (Qwen3-8B map1은 +0.066). 다만 near margin은 그대로다. 블록 1과 0·2·3·4 대조는 사전 등록, 블록 4 예측(far 손실 < 40%)은 틀림 (실제 48%).");
}
{
  const s = slide("Wanda의 위치 손상은 Qwen3-8B에서만 강하고, 차이는 attention에서 난다",
    "Wanda는 결과가 모델마다 갈렸습니다. 일반 손실을 맞추면 세 모델 모두 같을 거라고 실행 전에 예측했는데(R1), 틀렸습니다. 그래서 Wanda 50%를 attention에만, 또는 MLP에만 걸었습니다. MLP만 깎으면 세 모델 모두 far가 10에서 22% 줄고 near는 거의 그대로입니다. 여기는 모델끼리 비슷합니다. 갈리는 건 attention입니다. 8B는 attention만 깎아도 NLL이 0.01밖에 안 오르는데 far가 55% 줄어듭니다. 14B와 2.5는 attention만 깎으면 near와 far가 비슷하게 10% 안팎 줄어듭니다. 그러니 'Wanda가 8B에서만 강하다'는 '8B의 attention이 Wanda에 far 쪽으로 약하다'로 좁혀집니다. 왜 그런지는 가중치 수준에서 보지 않았고, 이 분석은 사후 분석입니다.");
  fig(s, P("p11_wanda_split.png"), "Wanda all / attention-only / MLP-only", { y: 1.5, h: 4.6 });
  caption(s, "held-out (8B 1,024, 다른 모델 256 scenarios). 사후 분석, 한 가지 설정. 8B attention only: ΔNLL +0.01, far −55%.");
}

sec("Conclusion");
{
  const s = slide("결론: 일부 압축은 '최근 구간 밖의 값'을 쓰는 능력을 따로 망가뜨린다",
    "정리하겠습니다. 첫째, Qwen3-8B에서 layer pruning과 Wanda는 먼 값을 먼저 잊습니다. 다른 모델에서는 BI가 고른 블록으로는 거의 안 나타나고, 지도로 고른 민감한 블록을 뺄 때 Qwen3-14B, Qwen2.5-7B, Granite에서 margin으로 나타났습니다. 둘째, 이 손상은 일반 능력 손실로 예측되지 않습니다. NLL이 같아도 열 배 넘게 다릅니다. 셋째, 4-bit quantization에는 이 손상이 없고, 어느 블록이 관련되는지는 pilot에서 만든 지도로 예측할 수 있습니다. 실무적으로는, 에이전트에 쓸 압축 모델은 perplexity만 보지 말고 먼 위치의 값을 쓰는 평가를 따로 해야 한다는 뜻입니다.");
  const rows = [
    ["RQ1", "Qwen3-8B에서 layer pruning과 Wanda는 far의 valid value를 먼저 잊는다.", "8B BI-1: near −30%, far −60%. 다른 모델에서는 Map으로 고른 블록을 뺄 때 나타난다"],
    ["RQ2", "그 손상은 WikiText NLL로 예측되지 않는다.", "ΔNLL +0.02로 같은 BI-1과 Wanda 30%: far −60% 대 −5%"],
    ["RQ3", "4-bit quantization에는 없고, 관련 블록은 pilot 지도로 예측된다.", "held-out 순위 상관 0.89 (Δplacement 기준). Granite 블록 1: far −89%, 단 NLL도 +0.42"],
  ];
  rows.forEach((r, i) => {
    const y = 1.75 + i * 1.35;
    text(s, r[0], { x: 0.8, y, w: 1.0, h: 1.0, fontSize: 20, bold: true, color: BLUE });
    text(s, r[1], { x: 1.9, y, w: 10.6, h: 0.5, fontSize: 20, bold: true });
    text(s, r[2], { x: 1.9, y: y + 0.5, w: 10.6, h: 0.5, fontSize: 16, color: MUTE });
  });
  caption(s, "실무적 함의: 에이전트용 압축 모델은 perplexity와 함께 먼 위치의 값을 다시 쓰는 평가를 따로 해야 한다.", 5.95);
}
{
  const s = slide("한계와 다음 실험",
    "한계입니다. 가장 큰 것은 모델 계열입니다. error rate로 판정한 것은 Qwen 계열뿐이고, Llama 계열은 원본부터 과제를 못 풀었습니다. Granite에서는 margin으로 layer pruning 결과가 나왔지만, 손상을 만드는 블록이 Qwen보다 훨씬 앞쪽이어서 같은 메커니즘인지는 더 봐야 합니다. 과제도 합성 고객지원 대화 한 형식, 숫자 값 slot뿐입니다. 메커니즘은 sublayer 수준까지만 갔습니다. 다음 실험은 오른쪽과 같습니다.");
  text(s, "한계", { x: 0.8, y: 1.6, w: 5.6, h: 0.4, fontSize: 19, bold: true });
  bullets(s, [
    "error rate 판정은 Qwen 계열뿐. Granite·Hermes-2-Pro는 margin만, Llama 계열은 원본이 과제를 풀지 못함",
    "Granite의 민감한 블록은 1·2·4로 Qwen(5–20)보다 훨씬 앞. 같은 메커니즘인지 미확인",
    "합성 고객지원 대화, 숫자 slot 한 형식",
    "Wanda의 8B 특이성: attention까지 좁혔으나 원인은 미확인 (사후 분석)",
  ], { x: 0.8, y: 2.1, w: 5.8, h: 4.0, fontSize: 16 });
  text(s, "다음 실험", { x: 7.0, y: 1.6, w: 5.6, h: 0.4, fontSize: 19, bold: true });
  bullets(s, [
    "Granite에서 호출 형식을 맞춘 생성 평가",
    "8B attention 가중치에서 Wanda가 지우는 head를 직접 비교",
    "자연 대화 데이터와 문자열 slot으로 과제 확장",
    "Map으로 고른 블록을 피하는 layer pruning이 far 손실을 줄이는지 검증",
  ], { x: 7.0, y: 2.1, w: 5.7, h: 4.0, fontSize: 16 });
}
{
  const s = pres.addSlide({ masterName: "TITLE", sectionTitle: section });
  s.addText("감사합니다", { placeholder: "title" });
  s.addText("질문 받겠습니다\n사전 등록 기록과 전체 수치: docs/LOG.md, docs/PAPER_DRAFT.md", { placeholder: "body" });
  s.addNotes("들어 주셔서 감사합니다. 질문 받겠습니다.");
}

sec("Appendix");
{
  const s = slide("A1. 용어", "질문이 나오면 쓰는 슬라이드입니다.");
  table(s, [
    ["용어", "뜻"],
    ["valid value V", "호출 인자에 들어가야 하는 현재 값"],
    ["stale value S", "같은 slot의 예전 값. stale이 없는 cell에서는 다른 slot의 비슷한 숫자(distractor)를 비교 대상으로 쓴다"],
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
