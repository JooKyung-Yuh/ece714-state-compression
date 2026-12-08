// Build the ECE714 final talk deck (assertion-evidence style, one message per slide).
// usage: NODE_PATH=<dir with pptxgenjs> node talk/build_deck.js <skill apply_theme.js> <out.pptx>
const path = require("path");
const fs = require("fs");
const { execFileSync } = require("child_process");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.argv[2]);
const OUT = process.argv[3] || "talk/ece714_talk.pptx";
const FIG = path.join(__dirname, "..", "figs");
const TFIG = path.join(__dirname, "figs");

const FONT = process.env.DECK_FONT || "Apple SD Gothic Neo";
const THEME = {
  name: "ECE714 Talk",
  headFontFace: FONT,
  bodyFontFace: FONT,
  colors: {
    dk1: "1C2333", lt1: "FFFFFF", dk2: "16213E", lt2: "F3F5F9",
    accent1: "1F5FBF", accent2: "84B9F3", accent3: "C2185B", accent4: "8A8F98",
    accent5: "16A085", accent6: "E67E22", hlink: "1F5FBF", folHlink: "6B4FA0",
  },
};
const HEX = { far: "1F5FBF", near: "84B9F3", hi: "C2185B", gray: "8A8F98", grid: "E3E6EC", navy: "16213E", green: "16A085", orange: "E67E22" };

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";            // 13.33 x 7.5 in
pres.theme = { headFontFace: FONT, bodyFontFace: FONT };
pres.title = "모델 압축과 대화 이력";
pres.author = "여주경";
const C = pres.SchemeColor;

// ---------- layouts ----------
pres.defineSlideMaster({
  title: "TITLE_DARK",
  background: { color: HEX.navy },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.2, w: 11.7, h: 1.6, fontSize: 40, bold: true, color: "FFFFFF", valign: "bottom" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.0, w: 11.7, h: 1.6, fontSize: 18, color: "CADCFC", valign: "top" }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "SECTION",
  background: { color: HEX.navy },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.8, w: 11.7, h: 1.2, fontSize: 34, bold: true, color: "FFFFFF" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.0, w: 11.7, h: 1.0, fontSize: 18, color: "CADCFC" }, text: "" } },
  ],
  slideNumber: { x: 12.4, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, color: "CADCFC" },
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: "FFFFFF" },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.55, y: 0.35, w: 12.2, h: 0.95, fontSize: 25, bold: true, color: HEX.navy, valign: "middle" }, text: "" } },
    { line: { x: 0.55, y: 1.33, w: 12.2, h: 0, line: { color: HEX.grid, width: 1 } } },
    { text: { text: "ECE714 · 모델 압축과 대화 이력", options: { x: 0.55, y: 7.02, w: 6, h: 0.3, fontSize: 9, color: HEX.gray } } },
  ],
  slideNumber: { x: 12.4, y: 7.02, w: 0.6, h: 0.3, fontSize: 9, color: HEX.gray },
});

// ---------- helpers ----------
let section = "";
function sec(t) { section = t; pres.addSection({ title: t }); }
function slide(title, notes, master = "CONTENT") {
  const s = pres.addSlide({ masterName: master, sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  if (notes) s.addNotes(notes);
  return s;
}
function text(s, t, o) { s.addText(t, Object.assign({ isTextBox: true, fontFace: FONT, color: "1C2333", fontSize: 16, margin: 0 }, o)); }
function caption(s, t, y = 6.45) { text(s, t, { x: 0.55, y, w: 12.2, h: 0.45, fontSize: 12, color: HEX.gray, italic: true }); }
function takeaway(s, t, y = 5.95) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.55, y, w: 12.2, h: 0.55, rectRadius: 0.08, fill: { color: "F3F5F9" }, line: { color: "F3F5F9" } });
  text(s, t, { x: 0.8, y, w: 11.8, h: 0.55, fontSize: 15, bold: true, color: HEX.navy, valign: "middle" });
}
function image(s, file, x, y, w, h, alt) { s.addImage({ path: file, x, y, w, h, altText: alt }); }
let barN = 0;
function bars(s, labels, series, o = {}) {
  // Rendered to PNG with matplotlib so the chart shows in every viewer (native charts do not).
  const g = Object.assign({ x: 0.8, y: 1.55, w: 11.7, h: 4.3 }, o);
  const opt = { w: g.w, h: g.h, min: o.valAxisMinVal, max: o.valAxisMaxVal, ytitle: o.valAxisTitle,
    stacked: o.barGrouping === "stacked" || undefined, nolabel: o.showValue === false || undefined, catfs: o.catAxisLabelFontSize,
    fmt: o.dataLabelFormatCode === "0.00" ? "{:.2f}" : o.dataLabelFormatCode === "0.000" ? "{:.3f}" : o.dataLabelFormatCode === "0.0" ? "{:.1f}" : o.dataLabelFormatCode === "0" ? "{:.0f}" : "{:+.0f}" };
  for (const k of Object.keys(opt)) if (opt[k] === undefined) delete opt[k];
  fs.mkdirSync(TFIG, { recursive: true });
  const spec = path.join(TFIG, `bar_${++barN}.json`), png = path.join(TFIG, `bar_${barN}.png`);
  fs.writeFileSync(spec, JSON.stringify({ labels, series, opt }));
  execFileSync(process.env.DECK_PY || "python3", [path.join(__dirname, "render_bar.py"), spec, png]);
  s.addImage({ path: png, x: g.x, y: g.y, w: g.w, h: g.h, altText: series.map((x) => `${x.name}: ${x.values.join(", ")}`).join("; ") });
}
function table(s, rows, o) {
  const head = rows[0].map((h) => ({ text: h, options: { bold: true, color: "FFFFFF", fill: { color: HEX.navy } } }));
  const body = rows.slice(1).map((r, i) => r.map((c) => (typeof c === "object" ? c : { text: String(c), options: { fill: { color: i % 2 ? "FFFFFF" : "F3F5F9" } } })));
  s.addTable([head, ...body], Object.assign({ x: 0.55, y: 1.55, w: 12.2, fontFace: FONT, fontSize: 12, color: "1C2333", border: { type: "solid", pt: 0.5, color: "D5D9E0" }, margin: 0.06, valign: "middle" }, o));
}
function box(s, x, y, w, h, fill, t, o = {}) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.1, fill: { color: fill }, line: { color: o.line || fill, width: 1.25 } });
  text(s, t, Object.assign({ x: x + 0.15, y, w: w - 0.3, h, align: "center", valign: "middle", fontSize: 15, color: o.color || "1C2333" }, o.text || {}));
}

// =====================================================================
sec("도입");
{
  const s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: section });
  s.addText("모델을 압축하면, 대화 앞쪽의 값부터 잊는다", { placeholder: "title" });
  s.addText("층 제거와 가지치기가 긴 대화의 위치에 따라 남기는 손상\n여주경 · ECE714 차세대컴퓨팅특론 기말 발표 · 2026-12-09", { placeholder: "body" });
  s.addNotes("안녕하세요. 오늘 발표는 한 문장으로 요약하면 이렇습니다. 모델을 압축하면 일반 능력 지표로는 거의 안 보이는데, 대화 앞쪽에 나온 값을 다시 써야 할 때만 골라서 틀리는 손상이 생깁니다. 이게 어떤 압축에서 생기고 어떤 압축에서는 안 생기는지, 그리고 왜 그런지를 보여 드리겠습니다.");
}
{
  const s = slide("에이전트는 대화 앞쪽에서 들은 값을 나중에 그대로 다시 써야 한다",
    "고객지원 에이전트를 생각해 보겠습니다. 손님이 처음에 주문 번호를 말합니다. 그 뒤로 2천 토큰쯤 잡담과 다른 요청이 이어지고, 마지막에 '그 주문 취소해 주세요'라고 합니다. 모델은 도구 호출 인자에 앞에서 들은 489340을 정확히 넣어야 합니다. 중간에 손님이 번호를 한 번 바꿨다면, 옛 번호가 아니라 바뀐 번호를 넣어야 합니다. 이렇게 '앞쪽에서 들은 값을 다시 쓰는 능력'이 오늘의 대상입니다.");
  const y0 = 1.7;
  box(s, 0.8, y0, 7.2, 0.75, "EAF2FD", "손님: 주문 489340 건 문의드려요", { text: { align: "left" } });
  box(s, 0.8, y0 + 0.95, 7.2, 0.75, "F3F5F9", "… 배송 문의, 잡담, 다른 요청 (약 2,000 토큰) …", { color: HEX.gray, text: { align: "left" } });
  box(s, 0.8, y0 + 1.9, 7.2, 0.75, "EAF2FD", "손님: 그 주문 취소해 주세요", { text: { align: "left" } });
  box(s, 0.8, y0 + 2.85, 7.2, 0.75, "FFFFFF", 'cancel_order(order_id="489340")', { line: HEX.far, text: { align: "left", fontFace: "Courier New", bold: true, color: HEX.far } });
  text(s, "정답 값은\n대화 앞쪽에 있다", { x: 8.6, y: y0 + 0.3, w: 4.0, h: 1.0, fontSize: 20, bold: true, color: HEX.far });
  text(s, "중간에 값이 바뀌었다면\n옛 값이 아니라 바뀐 값을 써야 한다", { x: 8.6, y: y0 + 1.7, w: 4.2, h: 1.0, fontSize: 16, color: "333333" });
  s.addShape(pres.shapes.LINE, { x: 8.3, y: y0 + 0.37, w: 0, h: 3.0, line: { color: HEX.far, width: 2, endArrowType: "triangle" } });
  takeaway(s, "질문: 압축 모델은 정답 값이 멀리 있을 때 더 많이 틀리는가?");
}
{
  const s = slide("압축 평가는 이런 위치별 손상을 따로 보지 않는다",
    "그런데 압축 논문은 보통 perplexity와 짧은 문제 정확도로 평가합니다. 긴 대화 벤치마크도 있지만, 거기서는 값의 위치, 옛 값과의 충돌, 대화 길이가 같이 바뀝니다. 그래서 '멀리 있어서 틀렸다'를 따로 떼어 낼 수 없습니다. 저희는 이 세 가지를 따로 조작할 수 있는 실험을 만들었습니다.");
  const cols = [
    ["압축 논문의 평가", "perplexity, 짧은 문제 정확도", "값의 위치가 없다"],
    ["긴 대화 벤치마크", "위치, 충돌, 길이가 함께 바뀜", "원인을 떼어 낼 수 없다"],
    ["이 연구", "길이는 고정, 위치와 충돌만 조작", "위치 효과만 잰다"],
  ];
  cols.forEach((c, i) => {
    const x = 0.8 + i * 4.05, hi = i === 2;
    box(s, x, 1.75, 3.75, 0.8, hi ? HEX.far : "F3F5F9", c[0], { color: hi ? "FFFFFF" : HEX.navy, text: { bold: true, fontSize: 18 } });
    text(s, c[1], { x: x + 0.1, y: 2.75, w: 3.55, h: 1.0, fontSize: 16, align: "center", color: "333333" });
    text(s, c[2], { x: x + 0.1, y: 3.8, w: 3.55, h: 0.8, fontSize: 18, bold: true, align: "center", color: hi ? HEX.far : HEX.hi });
  });
  takeaway(s, "Q1 멀리 있을 때 더 틀리나?  Q2 일반 능력 손실의 부산물인가?  Q3 압축 방법마다 다른가?", 5.2);
}

// =====================================================================
sec("결과 요약");
{
  const s = slide("층 제거와 Wanda는 먼 값을 먼저 잊고, 양자화는 그렇지 않다",
    "먼저 결과부터 보여 드리겠습니다. Qwen3-8B에서 압축 방법별로, 정답 값이 가까이 있을 때와 멀리 있을 때 모델의 확신이 얼마나 줄었는지입니다. 세로축은 원본 대비 margin 변화율입니다. margin은 정답 값과 옛 값의 로그 확률 차이인데 뒤에서 정의하겠습니다. 층을 하나 빼면 가까운 값은 30% 줄지만 먼 값은 60% 줄어듭니다. Wanda 50%도 16% 대 59%입니다. 반면 4비트 양자화인 AWQ와 NF4는 오히려 조금 올라가고, 가깝고 먼 것의 차이가 없습니다. 아래 숫자는 일반 능력 손실인 WikiText NLL 증가입니다. 층 하나 제거는 NLL이 0.02밖에 안 오르는데 먼 값 확신은 60%가 줄어듭니다. 오늘 발표의 나머지는 이 그림을 하나씩 뜯어보는 과정입니다.");
  bars(s, ["BI 1층 제거\nNLL +0.02", "지도 2층 제거\nNLL +0.12", "Wanda 50%\nNLL +0.22", "AWQ 4-bit\nNLL +0.05", "NF4 4-bit\nNLL +0.04"],
    [{ name: "정답 값이 가까이 (near)", values: [-30, -17, -16, 12, 11], color: HEX.near },
     { name: "정답 값이 멀리 (far)", values: [-60, -47, -59, 5, 19], color: HEX.far }],
    { valAxisMinVal: -70, valAxisMaxVal: 30, valAxisMajorUnit: 10, valAxisTitle: "margin 변화 (원본 대비 %)", showValAxisTitle: true, valAxisTitleFontSize: 12, valAxisTitleFontFace: "+mn-lt", valAxisTitleColor: "666666", h: 4.4, dataLabelFormatCode: "+0;-0;0" });
  caption(s, "Qwen3-8B, held-out 1,024 시나리오. near·far는 충돌 유무 두 칸의 평균. NLL은 WikiText 토큰당 증가(nats).", 6.05);
  text(s, "층 제거는 Qwen3-14B, Qwen2.5-7B, 두 번째 시드, Granite(margin)에서도 같다. Wanda는 8B에서만 강하다.", { x: 0.55, y: 6.45, w: 12.2, h: 0.45, fontSize: 14, bold: true, color: HEX.hi });
}

// =====================================================================
sec("방법");
{
  const s = slide("길이는 고정하고, 정답 위치와 옛 값의 유무만 바꾼다 (2×2)",
    "실험 설계입니다. 대화 길이는 약 4천 토큰으로 고정합니다. 바꾸는 것은 두 가지입니다. 첫째, 정답 값 V가 대화 끝 가까이 있느냐 멀리 있느냐. 둘째, 같은 슬롯에 옛 값 D가 있느냐, 아니면 다른 슬롯에 비슷한 숫자만 있느냐. 그래서 한 시나리오가 네 칸으로 만들어지고, 네 칸은 문장이 거의 같고 값의 자리만 다릅니다. 이렇게 하면 '멀리 있어서 틀린 것'을 길이나 내용 차이 없이 잴 수 있습니다. 평가 데이터는 16개 대화 유형의 1,024개 시나리오, 칸으로 치면 4,096개입니다.");
  image(s, path.join(TFIG, "c1_timeline.png"), 0.5, 1.4, 9.9, 4.12, "네 칸의 대화 타임라인: V와 D의 위치");
  text(s, "대화 길이 ≈ 4,000 토큰\n네 칸은 값의 자리만 다르다\n\n평가: 16개 유형\n1,024 시나리오 × 4칸\n\n층 지도용 pilot: 다른 4개 유형", { x: 10.85, y: 1.95, w: 2.2, h: 3.0, fontSize: 13, color: "333333" });
  takeaway(s, "far 칸에서만 더 틀리면, 그것은 길이나 내용이 아니라 위치 때문이다", 5.7);
}
{
  const s = slide("오류율 대신 margin으로, 맞고 틀림 아래의 확신까지 잰다",
    "지표는 두 가지입니다. 하나는 실제로 생성한 호출이 틀린 비율, 오류율입니다. 다른 하나가 margin입니다. 호출의 앞부분을 강제로 넣어 두고, 인자 자리에 정답 값 V가 나올 로그 확률과 옛 값 D가 나올 로그 확률의 차이를 잽니다. 값이 여러 토큰이면 토큰 로그 확률을 다 더하고, 닫는 따옴표까지 포함합니다. margin이 양수면 정답 쪽, 음수면 옛 값 쪽으로 기운 겁니다. 오류율은 0과 1로만 바뀌어서 문턱 근처의 변화만 보이는데, margin은 아직 맞히고 있지만 확신이 줄어든 것까지 보입니다. 그리고 생성 형식과 무관해서, 호출 형식이 다른 모델도 잴 수 있습니다.");
  box(s, 1.2, 1.75, 10.9, 1.25, "F3F5F9", "m  =  log P( V | 대화, 강제 접두 )  −  log P( D | 대화, 강제 접두 )", { color: HEX.navy, text: { fontSize: 26, bold: true } });
  text(s, '강제 접두:  <tool_call>{"name": "cancel_order", "arguments": {"order_id": "', { x: 1.2, y: 3.15, w: 10.9, h: 0.45, fontSize: 14, fontFace: "Courier New", color: "555555", align: "center" });
  image(s, path.join(TFIG, "c2_margin.png"), 0.9, 3.65, 5.9, 2.75, "margin 개념도: 원본과 압축 후의 V, D 로그 확률");
  const pts = [["m > 0", "정답 값 쪽으로 기움", HEX.far], ["m 감소", "아직 맞혀도 확신이 줄어듦", HEX.hi], ["형식 무관", "호출 형식이 달라도 잴 수 있음", HEX.green]];
  pts.forEach((p, i) => {
    text(s, p[0], { x: 7.3, y: 3.8 + i * 0.85, w: 1.9, h: 0.6, fontSize: 20, bold: true, color: p[2], valign: "middle" });
    text(s, p[1], { x: 9.25, y: 3.8 + i * 0.85, w: 3.5, h: 0.6, fontSize: 15, color: "333333", valign: "middle" });
  });
  caption(s, "V·D가 여러 토큰이면 토큰 로그 확률의 합(닫는 따옴표 포함). 오류율: 샘플 4개 + greedy로 생성한 호출의 값이 틀린 비율. 왼쪽 그림은 개념도.", 6.5);
}
{
  const s = slide("Δplacement = far 손상 − near 손상, 그리고 near·far를 따로 본다",
    "압축이 위치에 따라 다른 손상을 주는지는 이 대비로 봅니다. 압축 전후 margin이 얼마나 줄었는지를 칸마다 구하고, far에서 줄어든 양에서 near에서 줄어든 양을 뺍니다. 충돌 있는 칸과 없는 칸 두 쌍의 평균입니다. 양수면 먼 값에서 더 많이 잃은 겁니다. 그런데 한 가지 함정이 있습니다. near margin이 오르기만 해도 이 값은 양수가 됩니다. 실제로 AWQ가 그랬습니다. 그래서 모든 결과를 near 변화와 far 변화로 나눠서 같이 봅니다. 신뢰구간은 시나리오 단위 bootstrap 2천 번입니다.");
  box(s, 0.8, 1.7, 11.7, 1.3, "F3F5F9", "Δplacement  =  ½ [ (drop_d1o0 − drop_d0o0)  +  (drop_d1o1 − drop_d0o1) ]", { color: HEX.navy, text: { fontSize: 23, bold: true } });
  text(s, "drop = 원본 margin − 압축 모델 margin (칸별).   > 0 이면 먼 값에서 더 많이 잃었다.", { x: 0.8, y: 3.1, w: 11.7, h: 0.45, fontSize: 15, align: "center", color: "444444" });
  box(s, 0.8, 3.85, 5.7, 1.45, "FBE9F0", "함정: near가 오르기만 해도 Δplacement > 0\n예) AWQ  near +12%, far +5%  →  +1.60", { color: HEX.hi, text: { fontSize: 16, bold: true } });
  box(s, 6.8, 3.85, 5.7, 1.45, "EAF2FD", "그래서 항상 near·far 변화를 따로 적는다\n예) BI 1층  near −30%, far −60%", { color: HEX.far, text: { fontSize: 16, bold: true } });
  caption(s, "신뢰구간: 시나리오 단위 bootstrap 2,000회. 오류율에도 같은 대비를 쓴다.", 5.55);
}
{
  const s = slide("기존 연구와의 차이: 압축 손상을 '위치'로 분리해 잰다",
    "기존 연구와의 관계입니다. 압축 후 정확도는 비슷해도 출력이 뒤집히는 현상은 양자화 쪽에서 이미 보고됐습니다. 옛 값과 현재 값의 경쟁은 압축 없이 연구된 적이 있습니다. 층의 역할을 지도로 그리는 연구도 있습니다. 저희가 더한 것은 세 가지입니다. 같은 길이에서 위치만 바꿔서 압축 손상을 위치별로 분리했고, 일반 능력 손실로는 이게 예측되지 않는다는 것을 보였고, 압축 방법에 따라 이 손상이 있고 없음이 갈린다는 것을 보였습니다.");
  table(s, [
    ["", "무엇을 보였나", "이 연구가 더한 것"],
    ["양자화의 결정 뒤집힘\nDutta et al. 2024; Wu et al. 2026", "정확도는 같아도 출력이 뒤집힌다; m′ ≈ c·m + b", "층 제거·Wanda에서, 그 선형 사상으로도 남는 위치별 손상"],
    ["옛 값 대 현재 값\nCICM 2026; Compress and Forget 2026", "옛 값 선택 실패; NF4가 단어형 간섭을 키움(숫자형은 반대)", "숫자 슬롯에서 위치를 분리: NF4는 손상 없음, 층 제거는 있음"],
    ["층 역할 지도\nDemystifying the Roles of LLM Layers 외", "층마다 하는 일이 다르다", "위치 손상 지도가 held-out 유형과 부품 수준을 예측"],
    ["긴 대화 벤치마크", "긴 입력에서 성능 하락", "길이 고정, 위치와 충돌만 조작"],
  ], { colW: [3.6, 3.6, 5.0], fontSize: 13, rowH: 0.75 });
  caption(s, "참고문헌 전체와 arXiv 번호는 부록.", 6.1);
}

// =====================================================================
sec("실험");
{
  const s = slide("3개 모델 × 5가지 압축, 결과는 실행 전에 적은 예측과 대조했다",
    "무엇을 돌렸는지입니다. 모델은 Qwen3-8B, Qwen3-14B, Qwen2.5-7B 세 개입니다. 압축은 층 제거 두 가지, 즉 기존 방법인 BI로 고른 층과 저희가 만든 위치 손상 지도로 고른 층, 그리고 가지치기 Wanda, 4비트 양자화 AWQ와 NF4입니다. 대조군으로 무작위 층 제거도 했습니다. 그리고 청중께서 궁금해하실 만한 반론, 예를 들어 '일반 능력이 떨어져서 그런 것 아니냐', '데이터 우연 아니냐'에 대해 각각 실험을 하나씩 붙였습니다. 그중 여섯 개는 실행 전에 예측을 LOG에 적어 두고 돌렸고, 맞은 것과 틀린 것을 둘 다 보고합니다.");
  const groups = [
    ["모델", "Qwen3-8B (36층)\nQwen3-14B (40층)\nQwen2.5-7B (28층)", "EAF2FD"],
    ["압축", "층 제거: BI · 위치 손상 지도\n가지치기: Wanda 30–70%\n양자화: AWQ, NF4 (4-bit)\n대조: 무작위 층, rerank", "F3F5F9"],
    ["반론마다 붙인 실험", "일반 능력 탓? → NLL 맞춤 비교\n문턱 착시? → margin, 선형 사상\n데이터 우연? → 두 번째 시드\n어느 부품? → sublayer 끄기", "FBE9F0"],
  ];
  groups.forEach((g, i) => {
    const x = 0.8 + i * 4.05;
    box(s, x, 1.65, 3.75, 0.6, HEX.navy, g[0], { color: "FFFFFF", text: { bold: true, fontSize: 17 } });
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 2.35, w: 3.75, h: 2.6, rectRadius: 0.1, fill: { color: g[2] }, line: { color: g[2] } });
    text(s, g[1], { x: x + 0.2, y: 2.45, w: 3.4, h: 2.4, fontSize: 15, color: "1C2333", valign: "middle" });
  });
  takeaway(s, "사전 예측 6개(R1–R6): 맞음 R2b·R3·R4·R6 / 틀림 R1·R2a·R5 — 틀린 것도 그대로 보고한다", 5.3);
}
{
  const s = slide("세 압축은 모델의 다른 곳을 줄인다: 블록 전체, 개별 가중치, 정밀도",
    "압축 방법을 그림으로 보겠습니다. 층 제거는 transformer 블록 하나를 통째로 뺍니다. 어느 블록을 뺄지는 두 가지로 골랐습니다. 기존 방법 BI는 블록의 입력과 출력이 가장 비슷한, 즉 하는 일이 적어 보이는 블록을 고릅니다. 위치 손상 지도는 pilot에서 블록을 하나씩 빼 보고 먼 값 margin이 가장 많이 준 블록을 고릅니다. Wanda는 블록은 그대로 두고, 가중치 크기와 그 가중치로 들어오는 입력 크기를 곱한 점수가 작은 절반을 0으로 만듭니다. 양자화는 아무것도 지우지 않고 모든 가중치를 16단계로 반올림합니다. 결과를 미리 말씀드리면, 무언가를 지우는 앞의 두 방법에서만 위치 손상이 나왔습니다.");
  image(s, path.join(TFIG, "c3_methods.png"), 0.6, 1.5, 12.1, 3.85, "층 제거, Wanda, 양자화 개념도");
  takeaway(s, "지우는 압축(층 제거, Wanda)에서만 위치 손상이 나오고, 정밀도만 줄이는 양자화에서는 나오지 않았다", 5.7);
}

// =====================================================================
sec("결과");
{
  const s = slide("층을 하나만 빼도, 정답이 멀 때의 오류가 4배로 는다",
    "실제 오류율로 보면 이렇습니다. 원본은 정답이 가까우면 거의 안 틀리고, 멀리 있으면 10% 정도 틀립니다. 원본도 먼 값에 약하다는 것 자체가 흥미로운데, 이건 뒤에서 다시 나옵니다. BI로 고른 층 하나를 빼면 먼 칸, 특히 옛 값이 있는 칸의 오류가 9.7%에서 39%로 뜁니다. 같은 칸에서 AWQ는 12.6%로 거의 그대로입니다.");
  bars(s, ["가까이 · 충돌 없음", "가까이 · 충돌", "멀리 · 충돌 없음", "멀리 · 충돌"],
    [{ name: "원본", values: [1.1, 0.0, 11.5, 9.7], color: HEX.gray },
     { name: "BI 1층 제거", values: [3.9, 4.2, 22.5, 39.2], color: HEX.far },
     { name: "AWQ 4-bit", values: [5.3, 0.6, 11.2, 12.6], color: HEX.green }],
    { valAxisMinVal: 0, valAxisMaxVal: 45, valAxisMajorUnit: 10, valAxisTitle: "오류율 (%)", showValAxisTitle: true, valAxisTitleFontSize: 12, valAxisTitleFontFace: "+mn-lt", dataLabelFormatCode: "0.0" });
  caption(s, "Qwen3-8B held-out. 오류 Δplacement: BI 1층 +0.168, AWQ −0.010, NF4 −0.019 [−0.029, −0.009].", 6.05);
}
{
  const s = slide("일반 능력 손실로는 이 손상을 예측할 수 없다",
    "두 번째 질문, 이게 그냥 모델이 전반적으로 나빠져서 생긴 부산물이냐는 겁니다. 가로축이 일반 능력 손실, WikiText NLL 증가이고, 세로축이 위치 손상 Δplacement입니다. 점들이 대각선에 모이지 않습니다. 가장 분명한 비교는 왼쪽 아래입니다. BI 1층 제거와 Wanda 30%는 NLL이 둘 다 0.02 올랐습니다. 그런데 BI 1층은 먼 값 margin이 60% 줄었고 Wanda 30%는 5%만 줄었습니다. 일반 손실이 같아도 위치 손상은 열 배 넘게 다릅니다.");
  image(s, path.join(TFIG, "f2_margin_panel.png"), 2.3, 1.45, 8.7, 4.45, "WikiText NLL 증가 대비 margin Δplacement 산점도");
  takeaway(s, "NLL +0.02로 같아도:  BI 1층 far −60%, near −30%   vs   Wanda 30% far −5%, near +1%", 6.0);
}
{
  const s = slide("문턱 착시가 아니다: 선형 margin 사상을 빼도 먼 쪽 손실이 남는다",
    "Reviewer라면 이렇게 물을 겁니다. 원래 먼 값의 margin이 작으니, 똑같이 깎여도 먼 쪽이 먼저 0 아래로 내려가는 것 아니냐. 문턱 효과 아니냐. 그래서 압축 전후 margin 관계를 모델마다 직선 m' ≈ c·m + b로 맞추고, 그 직선으로 설명되지 않는 잔차를 near와 far로 나눠 봤습니다. 층 제거와 Wanda는 기울기를 추정해도, 1로 고정해도 far 쪽에 음의 잔차가 남습니다. 양자화는 남지 않습니다. 오류율의 일부, 특히 1층 제거의 오류 증가는 문턱으로 설명되지만, margin 손실은 문턱만으로 설명되지 않습니다.");
  image(s, path.join(FIG, "f8_linear_map.png"), 1.6, 1.45, 10.1, 4.45, "선형 margin 사상 후 far−near 잔차");
  takeaway(s, "Wu et al.(2026)의 m′ ≈ c·m + b 로 맞춘 뒤에도 층 제거·Wanda는 far 잔차가 남고, 양자화는 남지 않는다", 6.0);
}
{
  const s = slide("층 제거의 위치 손상은 세 모델 모두에서 나타난다",
    "규모와 세대를 바꿔도 남는지 봤습니다. 각 모델에서 위치 손상 지도로 고른 두 층을 뺐을 때입니다. 세 모델 모두 먼 값이 50% 이상 줄고, 가까운 값은 10-18%만 줄었습니다. 14B는 더 큰 모델인데도 오히려 차이가 큽니다.");
  bars(s, ["Qwen3-8B\n지도 2층 [10, 13]", "Qwen3-14B\n지도 2층 [14, 17]", "Qwen2.5-7B\n지도 2층 [4, 12]"],
    [{ name: "near", values: [-17, -11, -18], color: HEX.near }, { name: "far", values: [-47, -58, -59], color: HEX.far }],
    { valAxisMinVal: -70, valAxisMaxVal: 0, valAxisMajorUnit: 10, valAxisTitle: "margin 변화 (원본 대비 %)", showValAxisTitle: true, valAxisTitleFontSize: 12, valAxisTitleFontFace: "+mn-lt", dataLabelFormatCode: "+0;-0;0" });
  caption(s, "margin Δplacement: 8B +2.50, 14B +8.77 [7.76, 9.81], 2.5 +2.92. 오류 Δplacement: 14B +0.239 [0.205, 0.271], 2.5 hist2 +0.421.", 6.05);
}
{
  const s = slide("두 번째 데이터 시드에서도 여섯 개 압축 모델 모두 재현된다",
    "데이터 우연이 아니냐는 반론에 대해, 시나리오를 새로 생성한 두 번째 시드 256개에서 같은 압축 모델을 다시 쟀습니다. 실행 전에 '부호가 유지되고 크기가 절반 이상이며 양자화의 오류 Δplacement는 0.02 이하'라고 예측했고, 여섯 모델 모두 충족했습니다. 막대 높이가 거의 같습니다.");
  bars(s, ["BI 1층", "BI 4층", "지도 1층", "Wanda 50%", "AWQ", "NF4"],
    [{ name: "원래 시드 (1,024)", values: [1.67, 4.13, 3.51, 4.13, 1.60, -0.24], color: HEX.near },
     { name: "두 번째 시드 (256)", values: [1.58, 4.03, 3.42, 4.28, 1.44, -0.26], color: HEX.far }],
    { valAxisMinVal: -1, valAxisMaxVal: 5, valAxisMajorUnit: 1, valAxisTitle: "margin Δplacement", showValAxisTitle: true, valAxisTitleFontSize: 12, valAxisTitleFontFace: "+mn-lt", dataLabelFormatCode: "0.00" });
  caption(s, "사전 등록 R3. AWQ의 +1.60은 near 상승(+12%)에서 온 값이라 손상으로 세지 않는다. 두 번째 시드 오류 Δplacement: AWQ +0.006, NF4 −0.009.", 6.05);
}

// =====================================================================
sec("분석");
{
  const s = slide("압축 모델은 '가장 최근 숫자'에 더 쉽게 속는다",
    "그럼 무엇이 망가지는 걸까요. 하나의 가설은 압축 모델이 '가장 최근에 나온 숫자를 베끼는' 쉬운 규칙으로 후퇴한다는 겁니다. 그런데 2×2 과제는 '같은 슬롯의 최근 값'이라는 규칙으로 다 풀립니다. 그래서 그 규칙이 틀리도록, 정답 뒤에 방해 숫자를 하나 더 넣은 probe를 따로 만들었습니다. 원본도 정답이 멀면 37%만 맞힙니다. 동전 던지기가 50%니까 원본부터 최근 숫자를 선호합니다. 압축 모델은 여기서 더 심해집니다. AWQ는 가깝고 먼 것이 비슷한 비율로 떨어지지만, Wanda와 BI 4층은 먼 쪽만 크게 떨어집니다.");
  bars(s, ["원본", "AWQ 4-bit", "Wanda 50%", "BI 4층"],
    [{ name: "정답 값이 가까이 (near)", values: [0.911, 0.726, 0.729, 0.521], color: HEX.near },
     { name: "정답 값이 멀리 (far)", values: [0.367, 0.257, 0.106, 0.055], color: HEX.far }],
    { valAxisMinVal: 0, valAxisMaxVal: 1, valAxisMajorUnit: 0.2, valAxisTitle: "정답률 (가장 최근 숫자가 오답일 때)", showValAxisTitle: true, valAxisTitleFontSize: 12, valAxisTitleFontFace: "+mn-lt", dataLabelFormatCode: "0.00", h: 4.2 });
  takeaway(s, "원본 대비 far 정답률:  AWQ 0.70배,  Wanda 50% 0.29배,  BI 4층 0.15배  (near는 0.80 / 0.80 / 0.57배)", 5.85);
  caption(s, "late probe, 체크인 유형 제외. 찍기 확률 약 .5 — 원본 far .367은 그보다 낮다(원본부터 최근값 편향).", 6.45);
}
{
  const s = slide("손상은 처음 1,000 토큰 안에서 생기고, 그 뒤로는 평평하다",
    "거리에 따라 서서히 줄어드는지도 봤습니다. 정답 값의 위치를 여덟 군데로 옮겨 가며 margin을 쟀습니다. 압축 모델의 margin은 처음 천 토큰 안에서 급하게 떨어지고 그 뒤로는 평평합니다. 그러니까 '멀수록 계속 나빠진다'가 아니라 '최근 구간을 벗어나면 한 번 크게 떨어진다'에 가깝습니다. 3천 토큰 이상은 V와 D가 붙어 버려서 점선으로 표시했습니다.");
  image(s, path.join(FIG, "f6_distance.png"), 0.9, 1.5, 11.5, 4.0, "정답 거리별 margin");
  takeaway(s, "'멀수록 계속 나빠진다'가 아니라 '최근 구간(~1,000 토큰)을 벗어나면 한 번 크게 떨어진다'", 5.75);
}
{
  const s = slide("pilot에서 만든 층 지도가 처음 보는 대화 유형의 부품 민감도를 예측한다",
    "어느 층이 관련되는지입니다. pilot 4개 유형에서 블록을 하나씩 빼 보며 위치 손상 지도를 만들었습니다. 그 지도로 상위 블록의 attention과 MLP를 하나씩 끄는 실험을, 지도를 만들 때 쓰지 않은 held-out 유형에서 했습니다. 지도 상위 sublayer 8개가 대조 4개보다 모두 큽니다. pilot과 held-out 사이 순위 상관은 0.89입니다. 손상은 한 곳에 모여 있지 않고 블록 5에서 20 사이에 퍼져 있습니다. 그래서 저희 주장은 '국소화됐다'가 아니라 '지도로 예측할 수 있다'입니다.");
  const lab = ["13 MLP\n+0.39", "17 attn\n+0.28", "18 attn\n+0.26", "19 attn\n+0.24", "10 MLP\n+0.22", "20 MLP\n+0.19", "16 MLP\n+0.15", "5 attn\n+0.06", "25 MLP\n0.00", "30 attn\n−0.07", "4 MLP\n−0.02", "7 MLP\n−0.01"];
  bars(s, lab,
    [{ name: "지도 상위 sublayer", values: [0.39, 0.28, 0.26, 0.24, 0.22, 0.19, 0.15, 0.06, null, null, null, null], color: HEX.far },
     { name: "대조 sublayer", values: [null, null, null, null, null, null, null, null, 0.00, -0.07, -0.02, -0.01], color: HEX.gray }],
    { barGrouping: "stacked", barGapWidthPct: 40, valAxisMinVal: -0.1, valAxisMaxVal: 0.45, valAxisMajorUnit: 0.1, valAxisTitle: "상대 far−near 손실", showValAxisTitle: true, valAxisTitleFontSize: 12, valAxisTitleFontFace: "+mn-lt", showValue: false, dataLabelPosition: "inEnd", catAxisLabelFontSize: 11, catAxisLabelPos: "low" });
  caption(s, "사전 등록 R4, Qwen3-8B held-out 96 시나리오. pilot 대 held-out 순위 상관: placement 0.888, 상대 far−near 0.923. 상대 far−near = (1 − far′/far) − (1 − near′/near).", 6.05);
}
{
  const s = slide("BI보다 지도가 낫다는 것은 14B와 2.5에서만 성립한다",
    "그럼 저희 지도가 기존 BI보다 나은가. 모델마다 다릅니다. 14B에서는 BI가 맨 끝 층들을 골라서 위치 손상이 거의 없고, 지도로 고른 층은 먼 값을 58% 잃게 합니다. 2.5도 비슷합니다. 하지만 8B에서는 BI가 고른 20번 블록이 이미 먼 값을 많이 잃게 하는 블록이었습니다. 먼 값 손실 기준으로 3위입니다. 실제로 지도 1위 블록 13만 뺀 실험(R6)과 BI 블록 20 제거는 둘 다 먼 값 60% 손실로 같습니다. 그래서 '지도가 BI보다 낫다'는 14B와 2.5에서만 주장합니다.");
  bars(s, ["8B · BI [20]", "8B · 지도 [13]", "14B · BI 2층", "14B · 지도 2층", "2.5 · 지도 1층 [4]"],
    [{ name: "near", values: [-30, -25, -9, -11, 0], color: HEX.near }, { name: "far", values: [-60, -60, -11, -58, -18], color: HEX.far }],
    { valAxisMinVal: -70, valAxisMaxVal: 5, valAxisMajorUnit: 10, valAxisTitle: "margin 변화 (원본 대비 %)", showValAxisTitle: true, valAxisTitleFontSize: 12, valAxisTitleFontFace: "+mn-lt", dataLabelFormatCode: "+0;-0;0" });
  caption(s, "8B 블록 13 제거(R6, 사전 등록): far −60%, 상대 far−near +0.35. 2.5의 BI 1층은 margin Δplacement −1.39(위치 손상 없음).", 6.05);
}
{
  const s = slide("다른 계열 Granite에서도 앞쪽 블록(1·2·4) 하나를 빼면 먼 값만 잃는다",
    "Qwen이 아닌 계열에서도 되는지 봤습니다. Granite-3.3-8B는 호출 형식이 달라 오류율로는 평가할 수 없지만 margin으로는 원본이 과제를 풉니다. pilot에서 층 지도를 새로 만들었고, 규칙대로 블록 1을 골라 held-out 평가 전에 LOG에 적었습니다(G1). 블록 1을 빼면 near는 그대로이고 far margin이 89% 줄어 사전 기준을 모두 충족했습니다. BI가 고른 블록 26은 거의 영향이 없습니다. 그런데 블록 1만 특별한지 보려고 주변 블록도 하나씩 빼 봤습니다. 블록 2와 4도 far만 크게 잃었고, 블록 0은 전부 무너졌습니다. 그러니까 Granite에서는 특정 블록 하나가 아니라 앞쪽 몇 블록이 이 역할을 하고, Qwen의 5에서 20번보다 훨씬 앞쪽입니다. 블록 4 예측은 틀렸고 그대로 보고합니다. Wanda 50%는 Granite에서 신뢰구간이 0을 포함했고, Hermes-2-Pro에서는 오히려 margin이 올랐습니다.");
  bars(s, ["블록 0\nNLL +6.65", "블록 1 (지도)\nNLL +0.42", "블록 2\nNLL +0.45", "블록 3\nNLL +0.05", "블록 4\nNLL +0.19", "BI [26]\nNLL +0.03", "Wanda 50%\nNLL +0.58"],
    [{ name: "near", values: [-103, 1, -18, 25, 24, -2, -10], color: HEX.near }, { name: "far", values: [-104, -89, -110, -21, -48, -3, -18], color: HEX.far }],
    { valAxisMinVal: -120, valAxisMaxVal: 40, valAxisTitle: "Granite margin 변화 (원본 대비 %)", dataLabelFormatCode: "+0;-0;0" });
  caption(s, "Granite-3.3-8B, hold256, margin만. 블록 1: Δplacement +2.33 [2.07, 2.60], G1 충족. 블록 0·2·3·4 대조는 실행 전 예측 기록(블록 4 예측 틀림). Hermes-2-Pro: BI −1%/+2%, Wanda +37%/+31%.", 6.05);
}
{
  const s = slide("Wanda의 위치 손상은 일반 손실을 맞춰도 8B에서만 강하다",
    "Wanda는 결과가 모델마다 갈렸습니다. 일반 손실을 맞추면 세 모델 모두 같을 거라고 실행 전에 예측했는데(R1), 틀렸습니다. 일반 손실이 8B Wanda 50%와 맞는 비율은 14B와 2.5 모두 50%였고, 그때 먼 값 손실은 8B 59%, 14B 37%, 2.5 22%입니다. 비율을 60, 70%로 올리면 가까운 값이 먼저 무너져서 위치 대비가 오히려 사라집니다. 그래서 Wanda를 attention과 MLP에 나눠 걸어 봤습니다. 다음 장입니다.");
  bars(s, ["Qwen3-8B\nNLL +0.22", "Qwen3-14B\nNLL +0.20", "Qwen2.5-7B\nNLL +0.25"],
    [{ name: "near", values: [-16, -23, -11], color: HEX.near }, { name: "far", values: [-59, -37, -22], color: HEX.far }],
    { valAxisMinVal: -70, valAxisMaxVal: 0, valAxisMajorUnit: 10, valAxisTitle: "Wanda 50%의 margin 변화 (%)", showValAxisTitle: true, valAxisTitleFontSize: 12, valAxisTitleFontFace: "+mn-lt", dataLabelFormatCode: "+0;-0;0" });
  caption(s, "margin Δplacement: 8B +4.13, 14B +1.88 [1.44, 2.28], 2.5 +0.59 [0.29, 0.92]. 사전 등록 R1은 틀림. 보정 데이터를 바꿔도 8B 손상은 남는다(R2b +4.92).", 6.05);
}
{
  const s = slide("차이는 attention에서 난다: attention에만 Wanda를 걸면 8B만 먼 값을 잃는다",
    "Wanda 50%를 attention에만, 또는 MLP에만 걸었습니다. MLP만 깎으면 세 모델 모두 먼 값이 10에서 22% 줄고, 가까운 값은 거의 그대로입니다. 여기는 모델끼리 비슷합니다. 갈리는 건 attention입니다. 8B는 attention만 깎아도 NLL이 0.01밖에 안 오르는데 먼 값이 55% 줄어듭니다. 14B와 2.5는 attention만 깎으면 가깝고 먼 값이 비슷하게 10% 안팎 줄고, 위치 대비는 오히려 약간 음수입니다. 그러니 'Wanda가 8B에서만 강하다'는 '8B의 attention이 Wanda에 먼 값 쪽으로 약하다'로 좁혀집니다. 왜 8B의 attention만 그런지는 가중치 수준에서 보지 않아서 여기까지만 말할 수 있습니다. 이 분석은 결과를 본 뒤 한 사후 분석입니다.");
  bars(s, ["8B\nattention만", "14B\nattention만", "2.5\nattention만", "8B\nMLP만", "14B\nMLP만", "2.5\nMLP만"],
    [{ name: "near", values: [-26, -13, -10, 3, -8, -2], color: HEX.near }, { name: "far", values: [-55, -13, -7, -16, -22, -10], color: HEX.far }],
    { valAxisMinVal: -60, valAxisMaxVal: 10, valAxisMajorUnit: 10, valAxisTitle: "Wanda 50%의 margin 변화 (%)", showValAxisTitle: true, valAxisTitleFontSize: 12, valAxisTitleFontFace: "+mn-lt", dataLabelFormatCode: "+0;-0;0" });
  caption(s, "NLL 증가 attention만: 8B +0.01, 14B +0.02, 2.5 +0.03 / MLP만: +0.20, +0.18, +0.21. Δplacement attention만: +1.73, −0.44 [−0.78, −0.09], −0.47 [−0.75, −0.21]. 사후 분석.", 6.05);
}

// =====================================================================
sec("결론");
{
  const s = pres.addSlide({ masterName: "SECTION", sectionTitle: section });
  s.addText("압축은 '최근 구간 밖의 값'을 쓰는 능력을 따로 망가뜨린다", { placeholder: "title" });
  s.addText("Q1 예: 층 제거와 Wanda는 먼 값을 먼저 잊는다 (층 제거는 Qwen 3개 모델·2개 시드, Granite에서도 margin으로 재현)\nQ2 아니다: 일반 능력 손실(NLL)로 예측되지 않는다\nQ3 다르다: 양자화(AWQ, NF4)는 이 손상이 없고, 손상은 층 지도로 예측된다", { placeholder: "body" });
  s.addNotes("정리하겠습니다. 첫째, 층 제거와 Wanda는 먼 값을 먼저 잊습니다. 층 제거는 Qwen 세 모델과 두 시드에서 나타났고, 다른 계열인 Granite에서도 margin으로 재현됐습니다. 둘째, 이 손상은 일반 능력 손실로는 예측되지 않습니다. 셋째, 양자화에는 이 손상이 없고, 어느 층을 빼면 생기는지는 pilot에서 만든 지도로 예측할 수 있습니다. 실무적으로는, 에이전트에 쓸 압축 모델은 perplexity만 보지 말고 먼 위치의 값을 쓰는 평가를 따로 해야 한다는 뜻입니다.");
}
{
  const s = slide("한계와 다음 실험",
    "한계입니다. 가장 큰 것은 모델 계열입니다. 오류율로 판정한 것은 Qwen 계열뿐이고, Llama 계열은 원본부터 과제를 못 풀었습니다. Granite에서는 margin으로 층 제거 결과가 나왔지만, 손상을 만드는 블록이 Qwen보다 훨씬 앞쪽이어서 같은 메커니즘인지는 더 봐야 합니다. 과제도 합성 고객지원 대화 하나의 형식, 숫자 값 슬롯뿐입니다. 메커니즘은 sublayer 수준까지만 갔습니다. Wanda 차이는 8B의 attention으로 좁혔지만 왜 8B만 그런지는 모릅니다. 원본 lens의 음수 구간은 세 모델 모두 있지만 위치가 달라서, 무엇인지는 설명하지 못했습니다.");
  const L = [["모델 계열", "오류율 판정은 Qwen만. Granite는 margin으로만. Llama 계열은 원본부터 과제 실패"],
    ["과제", "합성 고객지원 대화, Hermes 호출 형식, 숫자 값 슬롯 하나"],
    ["메커니즘", "sublayer 수준까지. head 단위, activation patching은 안 함"],
    ["설명 못 한 것", "8B의 attention만 Wanda에 약한 이유, 원본 lens 중간층 음수 구간의 정체"]];
  const N = [["다른 계열", "Granite 호출 형식에 맞춘 생성 평가, 뒤쪽 블록 대조, 다른 계열 추가"],
    ["Wanda 원인", "8B attention의 head별 Wanda 손상 (head 단위 분해)"],
    ["lens", "tuned lens로 중간층 음수 구간이 lens 오차인지 확인"],
    ["실무", "압축 평가에 '먼 위치의 값' 항목 추가"]];
  [[L, "한계", HEX.hi, 0.6], [N, "다음 실험", HEX.far, 6.85]].forEach(([rows, h, col, x]) => {
    text(s, h, { x, y: 1.5, w: 5.9, h: 0.5, fontSize: 19, bold: true, color: col });
    rows.forEach((r, i) => {
      text(s, r[0], { x, y: 2.1 + i * 1.0, w: 1.6, h: 0.9, fontSize: 14, bold: true, color: "333333", valign: "top" });
      text(s, r[1], { x: x + 1.65, y: 2.1 + i * 1.0, w: 4.2, h: 0.9, fontSize: 14, color: "333333", valign: "top" });
    });
  });
}
{
  const s = pres.addSlide({ masterName: "SECTION", sectionTitle: section });
  s.addText("감사합니다", { placeholder: "title" });
  s.addText("질문 받겠습니다 · 세부 수치와 정의는 부록", { placeholder: "body" });
  s.addNotes("들어 주셔서 감사합니다. 질문 받겠습니다.");
}

// =====================================================================
sec("부록");
{
  const s = pres.addSlide({ masterName: "SECTION", sectionTitle: section });
  s.addText("부록", { placeholder: "title" });
  s.addText("A1 정의와 데이터 · A2 전체 수치 · A3 사전 예측 · A4 부품과 비가산성 · A5 다른 계열 · A6 정정 이력 · A7 참고문헌", { placeholder: "body" });
}
{
  const s = slide("A1. 정의와 데이터 분할", "질문이 나오면 쓰는 슬라이드입니다.");
  table(s, [
    ["항목", "정의"],
    ["V, D", "V: 마지막 요청에 맞는 유효한 값. D: 같은 슬롯의 옛 값(충돌 칸) 또는 다른 슬롯의 비슷한 숫자"],
    ["d, o", "d=1: V가 끝에서 멀리(far). o=1: 같은 슬롯에 옛 값 D가 있음(conflict)"],
    ["margin m", "강제 접두 뒤 log P(V) − log P(D). 값 토큰 전체와 닫는 따옴표의 합"],
    ["Δplacement", "½[(drop_d1o0 − drop_d0o0) + (drop_d1o1 − drop_d0o1)], drop = 원본 − 압축"],
    ["상대 far−near", "(1 − far′/far) − (1 − near′/near). near 상승에 오염되지 않는 지도용 지표"],
    ["오류율", "샘플 4개 + greedy, 호출의 대상 인자 값이 V가 아니면 오류"],
    ["NLL", "WikiText-103 test 토큰당 음의 로그우도 증가(nats). vLLM과 HF 값 일치 확인"],
    ["데이터", "평가 16개 유형 1,024 시나리오 × 4칸 (held-out). 층 지도는 다른 4개 유형 pilot. 겹침 없음"],
    ["통계", "시나리오 단위 bootstrap 2,000회, 95% CI. 층화"],
  ], { colW: [2.2, 10.0], fontSize: 13 });
}
{
  const s = slide("A2. Qwen3-8B held-out 전체 수치", "");
  table(s, [
    ["모델", "칸별 오류율 (d0o0 / d0o1 / d1o0 / d1o1)", "오류 Δplacement", "margin Δplacement", "near / far", "NLL 증가"],
    ["원본", ".011 / .000 / .115 / .097", "–", "–", "19.13 / 12.33", "0"],
    ["BI 1층 [20]", ".039 / .042 / .225 / .392", "+0.168", "+1.67 [1.45, 1.89]", "−30% / −60%", "+0.019"],
    ["BI 4층", ".266 / .314 / .488 / .711", "+0.209", "+4.13 [3.87, 4.39]", "−42% / −99%", "+0.337"],
    ["지도 1층 [10]", ".000 / .002 / .079 / .150", "+0.014 [−0.001, 0.028]", "+3.51 [3.31, 3.72]", "+8% / −16%", "+0.066"],
    ["지도 2층 [10,13]", ".062 / .069 / .205 / .282", "+0.079", "+2.50", "−17% / −47%", "+0.117"],
    ["블록 13 (R6)", "–", "+0.157 [0.135, 0.180]", "+2.64 [2.37, 2.92]", "−25% / −60%", "+0.056"],
    ["Wanda 30 / 50 / 60%", "–", "+0.024 / +0.142 / +0.291", "+0.83 / +4.13 / +3.47", "50%: −16% / −59%", "+0.02 / +0.22 / +0.65"],
    ["AWQ 4-bit", ".053 / .006 / .112 / .126", "−0.010", "+1.60", "+12% / +5%", "+0.05"],
    ["NF4 4-bit", ".038 / .004 / .097 / .107", "−0.019 [−0.029, −0.009]", "−0.24", "+11% / +19%", "+0.035"],
    ["rr4 (rerank 대조)", ".001 / .000 / .017 / .018", "−0.083", "−0.55", "–", "+0.36"],
  ], { colW: [2.0, 3.2, 2.0, 2.0, 1.6, 1.4], fontSize: 11 });
}
{
  const s = slide("A2. Qwen3-14B와 Qwen2.5-7B", "");
  table(s, [
    ["모델", "압축", "칸별 오류율", "오류 Δplacement", "margin Δplacement", "near / far"],
    ["14B", "BI 2층 [33,35]", ".006 / .000 / .000 / .016", "−0.001", "+0.17 [−0.06, 0.40]", "−9% / −11%"],
    ["14B", "지도 1층 [17]", ".000 / .021 / .042 / .151", "+0.081 [0.059, 0.103]", "+5.05 [4.41, 5.73]", "−8% / −35%"],
    ["14B", "지도 2층 [14,17]", ".000 / .004 / .169 / .325", "+0.239 [0.205, 0.271]", "+8.77 [7.76, 9.81]", "−11% / −58%"],
    ["14B", "Wanda 50 / 60%", ".000 / .000 / .015 / .036 (50%)", "+0.020 [0.006, 0.034]", "+1.88 / −0.72", "−23% / −37% (50%)"],
    ["2.5", "지도 1층 [4]", "–", "+0.106", "+1.59", "0% / −18%"],
    ["2.5", "지도 2층 [4,12]", "–", "+0.421", "+2.92", "−18% / −59%"],
    ["2.5", "BI 1층", "–", "+0.02", "−1.39", "–"],
    ["2.5", "Wanda 50 / 60%", "–", "+0.019", "+0.59 / −0.03", "−11% / −22% (50%)"],
  ], { colW: [0.9, 2.1, 3.2, 2.2, 2.1, 1.7], fontSize: 12 });
  caption(s, "원본 margin: 14B near 23.28 / far 19.55, 2.5 near 11.52 / far 8.48. 14B·2.5 held-out은 256 시나리오.", 6.3);
}
{
  const s = slide("A3. 실행 전에 적은 예측과 결과", "");
  table(s, [
    ["", "반론", "예측", "결과", "판정"],
    ["R1", "8B에서만 강한 건 여유 차이 아닌가", "NLL을 맞추면 14B·2.5도 margin Δplacement ≥ +2.0", "14B +1.88, 2.5 +0.59. 비율을 올리면 near가 먼저 무너짐", "틀림"],
    ["R2", "보정 데이터 탓 아닌가", "(a) 과제 대화 보정 < +2.0  (b) 다른 UltraChat은 +4.13 ± 1.0", "(a) +2.74 (far −66%)  (b) +4.92", "(a) 틀림 (b) 맞음"],
    ["R3", "시나리오 우연 아닌가", "부호 유지, 크기 50% 이상, 양자화 ≤ +0.02", "6개 압축 모델 모두 충족", "맞음"],
    ["R4", "pilot에서만 잰 것", "held-out 순위 상관 ≥ 0.6, 지도 상위 > 대조", "0.89, 모두 큼 (5a는 근소)", "맞음"],
    ["R5", "왜 Wanda인가", "크기 가지치기 50%가 위치 손상 더 큼", "붕괴(NLL +1.80, near −91%), 비교 불가", "틀림"],
    ["R6", "8B 지도는 near 상승에 오염", "블록 13 제거: far ≥ 40% 손실, 상대 far−near ≥ +0.20", "far −60%, +0.35", "맞음"],
  ], { colW: [0.6, 2.6, 3.6, 3.9, 1.5], fontSize: 12 });
  caption(s, "그 밖에 틀린 예측: map4(붕괴), NF4 CI가 0 아래, 무작위 대조 16 MLP. 모두 docs/LOG.md에 실행 전 기록.", 6.3);
}
{
  const s = slide("A4. 블록별 attention·MLP 끄기와 블록 지도 (8B pilot)",
    "블록 전체를 뺐을 때의 지도와, 블록 안의 attention이나 MLP만 껐을 때의 위치 손상입니다. 상대 척도로 둘 다 바꾸면 순위 상관이 0.94입니다.");
  image(s, path.join(FIG, "f11_a1_blocks.png"), 1.0, 1.5, 11.3, 4.3, "블록별 sublayer 끄기 위치 손상");
  caption(s, "절대 척도 순위 상관 0.74 [0.49, 0.89]; 상대 far−near 척도 0.94 [0.86, 0.97], 순열 p < 0.001.", 6.0);
}
{
  const s = slide("A4. 층 효과는 더해지지 않는다 (층 쌍, 사후 분석)",
    "층 두 개를 함께 뺐을 때 위치 손상은 15쌍 중 13쌍에서 단일 층 합보다 작았습니다. 대신 전체 margin 손실은 합보다 컸습니다. near까지 같이 무너지면 위치 대비가 줄어든다는 해석인데, 결과를 본 뒤 세운 해석입니다.");
  image(s, path.join(FIG, "f12_a2_pairs.png"), 2.2, 1.5, 8.9, 4.3, "층 쌍 제거 대 단일 층 합");
  caption(s, "블록 6이 낀 쌍의 부족분 평균 8.7, 나머지 2.6. 4층 이상 조합은 예측하지 못했다(map4 붕괴).", 6.0);
}
{
  const s = slide("A4. 원본 lens의 중간층 음수 구간은 세 Qwen 모델 모두 있지만 위치가 다르다",
    "logit lens로 층마다 원본의 near margin을 읽으면, 세 모델 모두 중간 어딘가에서 음수로 갔다가 마지막 15% 층에서야 크게 양수가 됩니다. 8B와 2.5는 상대 깊이 0.55에서 0.8 사이로 거의 겹칩니다. 14B는 더 이르고 넓어서 0.4부터 0.9까지 대부분 음수입니다. 그래서 처음에 말했던 '22-28층 현상'은 고정된 깊이의 특징이 아닙니다. 그 구간 sublayer를 꺼도 near와 far가 같이 떨어져서 특정 부품 탓도 아닙니다. tuned lens 없이 중간층을 읽는 건 원래 불안정하므로, 이것이 모델 내부 현상인지 lens의 오차인지는 아직 가르지 못했습니다.");
  image(s, path.join(FIG, "f13_lens_models.png"), 2.4, 1.5, 8.5, 4.5, "세 모델 원본 logit lens margin, 상대 깊이");
  caption(s, "near·충돌 없음(d0o0), 원본, 96 시나리오. 최저점: 8B −8.6 (0.80), 14B −14.6 (0.49), 2.5 −11.3 (0.78). 사후 분석.", 6.1);
}
{
  const s = slide("A5. 다른 계열: 생성 오류율로는 평가 불가, margin으로는 Granite·Hermes-2-Pro 가능",
    "다른 계열 네 개는 실행 전에 정한 기준, 원본 near 오류 10% 이하를 넘지 못했습니다. 그런데 이유가 다릅니다. Llama 계열은 형식과 무관한 margin으로 봐도 정답 선택률이 40-65%로 거의 찍기라 과제를 못 푸는 겁니다. Granite와 Hermes-2-Pro는 margin으로 보면 정답을 85-95%, 59-89% 고릅니다. 호출 형식이 안 맞았을 뿐입니다. 그래서 이 둘은 margin으로 압축 실험을 했고, 결과는 본편에 있습니다.");
  table(s, [
    ["모델", "원본 near 오류 (생성)", "주된 생성 오류", "forced-prefix P(m>0)  d0o0 / d0o1 / d1o0 / d1o1", "margin near / far"],
    ["Llama-3.1-8B", ".29 / .42", "앞쪽·방해 값 선택", ".55 / .39 / .65 / .44", "0.13 / 0.82"],
    ["Hermes-3-Llama", ".14 / .25", "옛 값·방해 값", "–", "–"],
    ["Granite-3.3-8B", ".60 / .65", "무호출 (28%는 다른 형식의 호출 의도)", ".95 / .93 / .93 / .85", "3.61 / 2.59"],
    ["Hermes-2-Pro-Mistral", ".99 / .98", "거절·형식 오류", ".87 / .89 / .70 / .59", "5.20 / 2.03"],
    ["(참고) Qwen3-8B", ".011 / .000", "–", "1.00 / 1.00 / .95 / .94", "19.13 / 12.33"],
  ], { colW: [2.2, 1.9, 3.0, 3.4, 1.7], fontSize: 12 });
  caption(s, "margin 평가 기준(원본 수치를 본 뒤 적음): 두 near 칸 P(m>0) ≥ .85, near 평균 ≥ 2 nats이고 far보다 큼. Hermes-2-Pro는 간신히 통과라 약한 근거로만 쓴다.", 6.2);
}
{
  const s = slide("A6. 발표 준비 중 바로잡은 주장", "");
  table(s, [
    ["처음 주장", "바로잡은 내용", "이유"],
    ["8B에서도 지도가 BI보다 낫다", "14B·2.5에서만", "BI의 블록 20이 먼 값 손실 3위. 블록 13 제거(R6)와 같은 크기"],
    ["Wanda 위치 손상은 세 모델 공통", "8B에서만 강하다", "NLL을 맞춘 14B·2.5에서 약함 (R1 틀림)"],
    ["원본 lens의 22–28층 현상", "중간층 음수 구간은 세 Qwen 모델 공통이나 위치는 다르다", "14B·2.5 lens (12/8 낮)"],
    ["AWQ도 위치 손상(+1.60)", "손상 아님", "near 상승(+12%)이 대부분. 그래서 near·far를 항상 나눠 적음"],
    ["'18·20번 attention이 담당'", "블록 5–20에 퍼져 있음, 지도로 예측 가능", "무작위 대조 16 MLP가 예측을 넘음"],
    ["다른 계열은 평가 불가", "Llama 계열은 원본 실패, Granite·Hermes-2-Pro는 형식 불일치", "형식 무관 margin으로 나눠 확인"],
  ], { colW: [3.6, 3.9, 4.7], fontSize: 13 });
}
{
  const s = slide("A7. 참고문헌", "");
  const refs = [
    "Dutta, Krishnan, Kwatra et al. Accuracy is Not All You Need. arXiv 2407.09141 (2024).",
    "Wu, Dhiman, Koshiyama et al. Which Decisions Low-Bit Quantization Breaks, and How to Predict Them. arXiv 2608.06564 (2026). — m′ ≈ c·m + b",
    "Guo, Fang, Gu et al. When Context Changes: Understanding Update Failures in LLMs (CICM). arXiv 2609.38866 (2026).",
    "Shahrabi-Farahani, Rahmati. Compress and Forget: bitsandbytes Quantization Amplifies Proactive Interference in LLMs. arXiv 2608.18578 (2026).",
    "Movva, Loke et al. Does Quantization Erode Grounding? A Faithfulness Audit of On-Device LLM Compression. GroundLM Workshop 2026.",
    "Song, Wang, Li et al. Demystifying the Roles of LLM Layers in Retrieval, Knowledge, and Reasoning. arXiv 2510.02091 (2025).",
    "Li, Xu, Yin et al. SliMOO: Interpretable Multi-Objective Evolutionary Search for LLM Depth Pruning. arXiv 2610.27812 (2026).",
    "Ding, Tong, Duan et al. Pruning as a Cooperative Game: Surrogate-Assisted Layer Contribution Estimation for LLMs. ICLR 2026 (arXiv 2602.07804).",
    "Men, Xu, Zhang et al. ShortGPT: Layers in LLMs are More Redundant Than You Expect (Block Influence). arXiv 2403.03853 (2024).",
    "Sun et al. A Simple and Effective Pruning Approach for LLMs (Wanda). ICLR 2024.",
    "Lin et al. AWQ: Activation-aware Weight Quantization. MLSys 2024.   Dettmers et al. QLoRA (NF4). NeurIPS 2023.",
  ];
  text(s, refs.map((r, i) => ({ text: r, options: i < refs.length - 1 ? { breakLine: true } : {} })), { x: 0.6, y: 1.5, w: 12.1, h: 4.9, fontSize: 12.5, color: "333333", paraSpaceAfter: 5, valign: "top" });
  caption(s, "arXiv API와 ACL Anthology에서 제목·저자 확인(2026-12-08). 초안에 있던 'Sememe (COLM 2026)'는 찾지 못해 뺐다.", 6.45);
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  // Korean text uses the East Asian font slot: point it (and the Hangul script font) at FONT.
  const JSZip = require(require.resolve("jszip", { paths: [require.resolve("pptxgenjs")] }));
  const fs = require("fs");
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
