"""Assemble talk/build_deck2.js (15-minute restructured deck) from the slide blocks of talk/build_deck.js."""
import json
import re

src = open("talk/build_deck.js").read()
head_end = src.index('sec("Introduction");')
tail_start = src.index("(async () => {")
head, body, tail = src[:head_end], src[head_end:tail_start], src[tail_start:]

blocks = {}
for m in re.finditer(r"\{\n  const s = (.*?)\n\}\n", body, re.S):
    t = re.search(r'slide\("([^"]*)"', m.group(0))
    blocks[t.group(1) if t else "TITLE:" + str(len(blocks))] = m.group(0)


def find(prefix):
    ks = [k for k in blocks if k.startswith(prefix)]
    assert len(ks) == 1, (prefix, ks)
    return blocks[ks[0]]


def retitle(block, title=None, notes=None):
    m = re.search(r'slide\("([^"]*)",\s*"((?:[^"\\]|\\.)*)"\)', block, re.S)
    if m is None:  # slide("..", "") on one line
        m = re.search(r'slide\("([^"]*)", "()"\)', block)
    t = title if title is not None else m.group(1)
    n = notes if notes is not None else m.group(2)
    return block[:m.start()] + f"slide({json.dumps(t, ensure_ascii=False)},\n    {json.dumps(n, ensure_ascii=False)})" + block[m.end():]


S = []  # (section, block)
title = '''{
  const s = pres.addSlide({ masterName: "TITLE", sectionTitle: section });
  s.addText("압축된 모델은 대화 앞쪽에서 들은 값부터 잊는다", { placeholder: "title" });
  s.addText("Perplexity로는 보이지 않는 위치 손상: layer pruning과 Wanda, Qwen3-8B 중심\\n여주경 · ECE714 차세대컴퓨팅특론 기말 발표 · 2026-12-09", { placeholder: "body" });
  s.addNotes(NOTES_TITLE);
}
'''
N = {}
N["title"] = "안녕하세요, 여주경입니다. 오늘 할 이야기는 한 문장입니다. 모델을 압축하면, perplexity로는 거의 티가 안 나는데, 대화 앞쪽에서 들은 값을 나중에 다시 써야 할 때만 골라서 틀리는 손상이 생깁니다. 이 손상이 무엇인지, 어떤 압축에서 생기는지, 어디까지 알았고 어디부터 모르는지를 15분 안에 보여 드리겠습니다."
N["ex"] = "먼저 상황 하나를 보겠습니다. 고객지원 에이전트입니다. 손님이 주문 번호를 말하고, 곧바로 정정합니다. 그 뒤로 2천 토큰쯤 다른 이야기가 오가고, 마지막에 '그 주문 취소해 주세요'라고 합니다. 모델은 도구 호출에 정정된 번호 489340을 넣어야 합니다. 이 지금 써야 하는 값을 valid value, 예전 값을 stale value라고 부르겠습니다. 질문은 간단합니다. 압축한 모델은 valid value가 멀리 있을 때 더 많이 틀리는가."
N["gap"] = "그런데 이걸 기존 평가로는 못 봅니다. 압축 논문은 보통 WikiText perplexity와 짧은 문제 정확도를 봅니다. 긴 대화 벤치마크도 있지만, 거기서는 값의 위치와 충돌과 길이가 한꺼번에 바뀌어서 '멀어서 틀렸다'만 떼어 낼 수 없습니다. 그래서 길이는 고정하고 위치와 충돌만 바꾸는 과제를 만들었고, 아래 세 질문에 답합니다."
N["main"] = "결과부터 보여 드리겠습니다. 가로축은 압축 방법이고, 세로축은 원본 대비 모델 확신, margin이 몇 퍼센트 변했는지입니다. 빈 원이 valid value가 가까울 때, 채운 원이 멀 때입니다. 아래로 갈수록 나쁩니다. 블록 하나를 빼면 near는 30% 줄지만 far는 60% 줄어듭니다. Wanda 50%도 16% 대 59%입니다. 반면 4-bit quantization인 AWQ와 NF4는 오히려 조금 오릅니다. 그리고 각 이름 아래 숫자가 NLL 증가인데, 블록 하나 제거는 0.02밖에 안 됩니다. 이 그림이 오늘의 핵심이고, 나머지는 이 그림을 믿어도 되는지 확인하는 과정입니다."
N["design"] = "어떻게 쟀는지 보겠습니다. 막대 하나가 약 4,090 토큰짜리 대화 하나이고, 오른쪽 끝이 도구 호출입니다. 대화 길이는 네 줄 모두 같습니다. 바뀌는 것은 두 가지입니다. 파란 valid value가 호출 바로 앞, 약 130 토큰에 있으면 near, 약 2,050 토큰에 있으면 far입니다. 그리고 빨간 stale value가 있느냐 없느냐입니다. stale value는 항상 대화 첫머리에 고정이고 움직이는 건 valid value뿐입니다. 문장은 네 줄이 같고 값의 자리만 다릅니다."
N["margin"] = "무엇을 재는지입니다. 하나는 실제로 생성한 호출이 틀린 비율, error rate입니다. 더 민감한 지표가 margin입니다. 호출 앞부분을 넣어 두고, 그 자리에 valid value가 올 로그 확률에서 stale value가 올 로그 확률을 뺍니다. 왼쪽 그림처럼 원본은 차이가 크고, 압축 모델은 차이가 줄어듭니다. 아직 맞히고 있어도 확신이 줄어든 것까지 보입니다. 그림의 숫자는 예시입니다."
N["dplace"] = "이제 기호를 하나 도입합니다. 압축 전후로 margin이 얼마나 줄었는지를 drop이라고 하고, far에서 줄어든 양에서 near에서 줄어든 양을 뺀 것이 Δplacement입니다. 양수면 먼 값을 더 많이 잊은 것입니다. 함정이 하나 있는데, near가 오르기만 해도 양수가 됩니다. AWQ가 그랬습니다. 그래서 저는 항상 near와 far 변화율을 같이 보여 드립니다."
N["methods"] = "비교한 압축은 세 종류입니다. 왼쪽부터, transformer 블록을 통째로 빼는 layer pruning, 가중치 절반을 0으로 만드는 Wanda, 정밀도만 낮추는 4-bit quantization입니다. 어떤 블록을 뺄지는 두 방식으로 골랐습니다. BI, 즉 Block Influence는 기존 방법으로, 입력과 출력이 비슷한 블록을 고릅니다. Map은 이 연구에서 만든 것으로, 따로 떼어 둔 pilot 대화에서 블록을 하나씩 빼 보고 Δplacement가 가장 큰 블록을 고릅니다. 평가는 pilot과 겹치지 않는 16개 대화 유형에서 했습니다."
N["err"] = "이제 증거입니다. 실제 생성 결과입니다. 가로축은 네 가지 대화 조건, 세로축은 틀린 비율이고, 색이 압축 방법입니다. 원본, 검정은 far에서도 10% 정도 틀립니다. 블록 하나를 빼면, 파랑, far와 stale이 함께 있는 칸이 9.7%에서 39%로 뜁니다. 반면 near 두 칸은 모든 모델이 5% 안팎으로 낮습니다. 회색 선 중 맨 아래인 AWQ는 원본과 비슷합니다. 손상이 먼 값에 몰려 있다는 것이 확신이 아니라 실제 오답으로도 보입니다."
N["nll"] = "그렇다면 그냥 모델이 전반적으로 나빠진 것 아니냐는 질문이 나옵니다. 가로축이 일반 언어 손실인 WikiText NLL 증가, 세로축이 margin 변화입니다. 빈 원 near, 채운 원 far입니다. 왼쪽 아래를 보시면, BI-1과 Wanda 30%는 NLL 증가가 둘 다 0.02로 같습니다. 그런데 far margin은 60% 대 5%로 열 배 넘게 다릅니다. 같은 perplexity 손실 안에서 이 손상은 따로 움직입니다. 그래서 perplexity만 보고 압축 모델을 고르면 놓칩니다."
N["map"] = "이게 Qwen3-8B만의 이야기인지 봤습니다. 가로축은 모델과 뺀 블록 수, 파랑이 기존 BI로 고른 블록, 보라가 Map으로 고른 블록입니다. 빈 원 near, 채운 원 far입니다. Qwen3-14B와 Qwen2.5에서는 BI 블록을 빼도 거의 안 깨지는데, Map으로 고른 블록을 빼면 far만 크게 떨어집니다. 14B는 58%입니다. 다른 계열인 Granite에서도 Map 블록 하나로 far가 89% 줄었습니다. 그러니 정확한 주장은 '압축하면 항상'이 아니라 '민감한 블록을 건드리면'입니다. 8B에서는 BI가 우연히 그 민감한 블록을 골랐습니다."
N["robust"] = "이 결과가 측정 방식 탓은 아닌지 두 가지를 다시 확인했습니다. 첫째, 원래 margin에는 값 뒤 닫는 따옴표 토큰이 들어가 있었는데, 이걸 빼고 값 토큰만으로 다시 쟀습니다. 둘째, 신뢰구간을 대화 유형 단위로 다시 뽑았습니다. 구간이 3에서 5배 넓어집니다. 표에서 far 열을 보시면 됩니다. 손상 모델은 모두 far가 near보다 크게 줄고 구간이 0 위에 있습니다. 실행 전에 적은 예측대로입니다. AWQ의 양수는 near가 오른 탓이고 NF4는 0입니다."
N["why"] = "그럼 왜 그런가. 여기까지가 관찰이고 그 뒤는 모른다는 것을 분명히 하겠습니다. Wanda를 attention에만, 또는 MLP에만 걸어 봤습니다. 가로축이 그 세 가지, 세로축은 margin 변화입니다. MLP만 깎으면 세 모델 모두 비슷하게 far가 조금 줍니다. 갈리는 것은 attention입니다. 8B는 attention만 깎아도 NLL은 0.01 오르는데 far가 55% 줄어듭니다. 14B와 2.5는 그렇지 않습니다. 왜 8B의 attention만 이런지는 가중치 수준에서 보지 않았고, 이 분석은 결과를 본 뒤에 한 사후 분석입니다."
N["concl"] = "정리하겠습니다. 첫째, Qwen3-8B에서 layer pruning과 Wanda는 먼 값을 먼저 잊게 합니다. 다른 모델에서는 Map으로 고른 민감한 블록을 뺄 때 나타납니다. 둘째, 이 손상은 NLL로 예측되지 않습니다. 셋째, 4-bit quantization에는 없고, 어느 블록이 관련되는지는 pilot에서 만든 지도로 예측할 수 있습니다. 실무적으로는, 에이전트에 쓸 압축 모델은 perplexity와 별도로 먼 위치의 값을 다시 쓰는 평가를 해야 합니다."
N["limit"] = "한계입니다. 생성 오답률로 판정한 것은 Qwen 계열뿐이고, 다른 계열은 margin으로만 봤습니다. Granite의 민감한 블록은 Qwen보다 훨씬 앞쪽이라 같은 메커니즘인지 모릅니다. 과제는 합성 고객지원 대화, 숫자 slot 한 형식입니다. 다음 실험은 오른쪽과 같습니다."
N["end"] = "들어 주셔서 감사합니다. 이 장을 띄워 둔 채로 질문 받겠습니다."

QA = [
    ("BI-1은 위치가 아니라 S와 V 사이 간격 때문 아닌가?", "부분적으로 맞습니다. S–V 간격만 바꾼 대조(gap96)에서 BI-1은 간격 효과가 +2.03 [1.68, 2.40]으로 0이 아니었고, 간격 효과가 없을 거라는 제 사전 예측은 틀렸습니다. 다만 같은 데이터에서 위치 효과는 +4.59로 그 두 배이고, Map-2(간격 −0.26)와 Wanda 50%(+0.12)는 간격 효과가 0 근처입니다."),
    ("결국 Qwen3-8B 하나의 이야기 아닌가?", "Wanda가 강한 것은 8B뿐입니다(값 토큰 기준 14B +2.32, Qwen2.5 +0.59). 하지만 layer pruning은 Map으로 고른 블록을 빼면 Qwen3-14B(+10.14), Qwen2.5-7B, 다른 계열 Granite(far −89%)에서도 나타납니다. 그래서 주장 범위를 '8B, 그리고 다른 모델에서는 민감한 블록 제거'로 좁혀 말했습니다."),
    ("margin에 닫는 따옴표 토큰이 섞여 있지 않나?", "맞는 지적이라 값 토큰만으로 다시 쟀습니다. 견고성 장의 표가 그 결과이고, 대화 유형 단위 cluster CI로도 사전 등록 예측이 모두 유지됐습니다. NF4는 0 근처, AWQ의 양수는 near 상승 탓입니다."),
    ("먼 값을 잊는 것인가, 최근 창 밖 두 값의 순서를 못 가리고 첫 언급으로 기우는 것인가?", "좋은 지적입니다. S는 항상 첫 교환에 있어 V보다 더 멀고, far + stale 오류에서 가장 흔한 것은 S를 고른 경우입니다. 그래서 V를 far에 고정하고 S 위치만 옮기는 실험을 사전 등록하고 돌렸습니다(분석 5). Map-2와 Wanda 50%는 S가 첫머리일 때 오히려 가장 덜 아파서, 첫 언급 편향보다는 최근 구간 밖 두 값의 순서 판단 실패에 가깝습니다. BI-1은 첫머리일 때 더 아파서 한 가지로 설명되지 않습니다."),
    ("데이터가 얼마나 다양한가?", "대화 유형은 24개입니다. 다만 모든 대화가 같은 잡담 문장 72개 가운데 60여 개를 순서만 바꿔 쓰는 합성 템플릿입니다. 이것은 한계로 인정하고, 자연 대화로의 확장이 후속 과제입니다."),
    ("압축 모델이 그냥 가장 최근 숫자를 베끼는 것 아닌가?", "그래서 따로 시험을 만들었습니다. 요청 직전에 다른 이름표의 숫자를 하나 더 넣어서, 가장 최근 숫자를 베끼면 틀리게 했습니다. 원본도 near는 91% 맞히지만 far는 37%만 맞힙니다. 원본부터 최근 숫자에 끌린다는 뜻입니다. 압축 모델은 더 낮아서, Wanda 50%는 far 11%입니다. 백업 장에 있습니다."),
    ("왜 이런 손상이 생기나?", "모릅니다. 관찰된 것은 8B에서 Wanda를 attention에만 걸어도 far가 55% 줄고 MLP만으로는 그렇지 않다는 것까지이고, 이것도 사후 분석입니다. 어떤 head가 관련되는지는 다음 실험으로 남겨 두었습니다."),
]

OV = {}
EXTRA = {
 "ex": " 이 예시는 실험 데이터의 형식을 줄인 것이고, 실제 대화는 약 4,090 토큰, 16개 대화 유형입니다.",
 "gap": " 예를 들어 LLM-KICK은 perplexity가 pruning 손상을 놓친다고 보고했고, ACBench는 압축 모델의 에이전트 능력을 쟀습니다. 세 질문을 풀어 말하면, RQ1 압축은 far의 valid value를 near보다 더 많이 잊게 하는가, RQ2 그 손상은 WikiText NLL로 설명되는가, RQ3 압축 방법과 모델 안의 위치 중 무엇이 손상을 정하는가입니다.",
 "design": " 정확히는 near가 호출 93–158 토큰 앞, far가 2,015–2,080 토큰 앞입니다. 따옴표 포함 margin 기준으로, S–V 간격만 바꾼 대조에서 BI-4의 압축×간격 효과는 −0.003 [−0.040, +0.036]으로 0 근처였습니다.",
 "margin": " prefix는 호출의 앞부분, 예를 들어 cancel_order(order_id=\" 까지입니다. stale value가 없는 cell에서는 S 자리에 distractor 숫자를 씁니다. error rate는 생성한 호출의 인자가 틀린 비율입니다.",
 "dplace": " 변화율은 압축 후 near 평균 margin에서 원본 near 평균을 뺀 뒤 원본으로 나눈 값이고, far도 같습니다. 신뢰구간은 scenario bootstrap 2,000회, 대화 유형별 층화이고, 유형 자체를 다시 뽑는 cluster CI는 견고성 장에서 보여 드립니다.",
 "map": " 참고로 8B Map-1은 near가 오히려 8% 올라 위치 대비가 커 보입니다. 그래서 near를 바꾸지 않는 블록 13 제거를 따로 사전 등록했고 far −60%였습니다.",
 "limit": " 다음 실험은 네 가지입니다. Granite에서 호출 형식을 맞춘 생성 평가, 8B attention 가중치에서 Wanda가 지우는 head 직접 비교, 자연 대화 데이터와 문자열 slot으로 과제 확장, 그리고 Map으로 고른 블록을 피하는 layer pruning이 far 손실을 줄이는지 검증입니다.",
}
CELL = 'const cell = (t, o = {}) => ({ text: t, options: Object.assign({ border: [{ type: "none" }, { type: "none" }, { pt: 0.5, color: RULE }, { type: "none" }] }, o) });\n  const thick = [{ type: "none" }, { type: "none" }, { pt: 1.5, color: INK }, { type: "none" }];\n'
OV["Perplexity와 기존"] = "  " + CELL + '''  const head = ["", "무엇을 재나", "valid value의 위치"].map((t) => cell(t, { bold: true, color: MUTE, fontSize: 16, border: thick }));
  const rows = [["압축 논문의 평가", "WikiText perplexity, 짧은 문제", "다루지 않음"], ["긴 대화 벤치마크", "긴 대화 전체의 정확도", "위치·충돌·길이가 함께 바뀜"]].map((r) => [cell(r[0], { bold: true }), cell(r[1]), cell(r[2])]);
  const ours = ["이 연구", "같은 길이, 위치와 충돌만 바꿈", "위치 효과만 분리"].map((t) => cell(t, { bold: true, color: BLUE, fill: { color: "EEF4FA" }, border: thick }));
  s.addTable([head, ...rows, ours], { x: 0.6, y: 1.7, w: 12.1, colW: [3.2, 5.0, 3.9], rowH: [0.6, 1.0, 1.0, 1.0], fontFace: FONT, fontSize: 20, color: INK, margin: [0, 0.12, 0, 0.12], valign: "middle" });
  [["RQ1", "먼 값을 더 잊는가?"], ["RQ2", "NLL로 설명되는가?"], ["RQ3", "무엇이 손상을 정하는가?"]].forEach(([k, q], i) => {
    text(s, [{ text: k + "  ", options: { bold: true, color: BLUE } }, { text: q, options: {} }], { x: 0.6 + i * 4.1, y: 5.75, w: 4.0, h: 0.6, fontSize: 23 });
  });
'''
OV["에이전트는"] = '''  const L = (t, o = {}) => ({ text: t, options: Object.assign({}, o) });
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
'''
OV["핵심 결과"] = '''  fig(s, P("p01w_teaser.png"), "Qwen3-8B near/far margin change by compression method", { y: 1.4, h: 5.0 });
  caption(s, "Qwen3-8B, held-out 1,024 scenarios. 처음 잰 margin(닫는 따옴표 포함) 기준, 값 토큰만 다시 잰 결과는 13장.", 6.5);
'''
OV["실제 오답도"] = '''  fig(s, P("p02w_error_cells.png"), "error rate per cell", { y: 1.4, h: 5.0 });
  caption(s, "Qwen3-8B, held-out 1,024 scenarios, scenario bootstrap 95% CI.", 6.5);
'''
OV["설계:"] = '''  fig(s, P("k1_design.png"), "2x2 design: near/far x with/without stale value", { y: 1.4, h: 5.0 });
  caption(s, "near: V가 호출 약 130 토큰 앞 · far: 약 2,050 토큰 앞. S는 첫 교환에 고정.", 6.5);
'''
OV["지표:"] = '''  fig(s, P("k2_margin.png"), "illustration of the margin", { x: 0.4, y: 1.6, w: 7.2, h: 5.0 });
  eq(s, "eq_margin", 7.8, 2.9, "m = log P(V | prefix) - log P(S | prefix)", 0.95);
  text(s, "m > 0이면 valid value 쪽으로 기운다", { x: 7.8, y: 4.0, w: 4.5, h: 1.0, fontSize: 21, bold: true });
  caption(s, "왼쪽 그림의 숫자는 예시이며 측정값이 아니다.", 6.6);
'''
OV["Δplacement > 0"] = '''  eq(s, "eq_dplace", 0.9, 2.0, "Delta placement = 1/2 [(drop far - drop near) + (drop far+stale - drop near+stale)]");
  const box = (x, w, t, fill, col) => s.addText(t, { shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.1, x, y: 3.5, w, h: 1.6, fill: { color: fill }, line: { color: fill }, fontFace: FONT, fontSize: 20, bold: true, color: col, align: "center", valign: "middle" });
  box(0.9, 3.4, "far에서 잃은 margin", "FBE9E9", "A02020");
  text(s, "−", { x: 4.4, y: 3.9, w: 0.6, h: 0.8, fontSize: 34, align: "center" });
  box(5.0, 3.4, "near에서 잃은 margin", "EEEEEE", INK);
  text(s, "=", { x: 8.5, y: 3.9, w: 0.6, h: 0.8, fontSize: 34, align: "center" });
  box(9.1, 3.5, "Δplacement\\n> 0: 먼 값을 더 잊음", "EEF4FA", BLUE);
  text(s, "주의: near가 오르기만 해도 양수가 된다. 그래서 near·far 변화율을 항상 같이 보여 준다.", { x: 0.9, y: 5.75, w: 11.7, h: 0.5, fontSize: 19, color: MUTE });
'''
OV["비교한 압축:"] = '''  fig(s, P("k3_methods.png"), "three compression families", { y: 1.4, h: 4.3 });
  text(s, [{ text: "BI-k", options: { bold: true } }, { text: ": 입력·출력이 가장 비슷한 블록 k개 (기존)      ", options: {} }, { text: "Map-k", options: { bold: true, color: "7B3FA0" } }, { text: ": pilot에서 Δplacement가 큰 블록 k개 (이 연구)", options: {} }], { x: 0.6, y: 5.95, w: 12.1, h: 0.5, fontSize: 18, align: "center" });
'''
OV["같은 NLL"] = '''  fig(s, P("p03w_nll.png"), "NLL increase vs margin change", { y: 1.4, h: 5.0 });
  caption(s, "Qwen3-8B, held-out 1,024 scenarios. 회색: 나머지 압축 (BI-2–4, Map, Wanda 50·60%, AWQ, NF4).", 6.5);
'''
OV["다른 모델에서는"] = '''  fig(s, P("p09w_map.png"), "BI vs Map in Qwen3-14B and Qwen2.5-7B", { y: 1.4, h: 5.0 });
  caption(s, "다른 계열 Granite에서도 Map 블록 하나로 far −89% (백업). 8B는 BI가 민감한 블록을 골라 둘 다 깨진다.", 6.5);
'''
OV["관찰:"] = '''  fig(s, P("p11w_wanda.png"), "Wanda all / attention-only / MLP-only", { y: 1.4, h: 5.0 });
  caption(s, "사후 분석, 한 가지 설정. 8B attention only: ΔNLL +0.01, far −55%.", 6.5);
'''
OV["결론:"] = '''  [["RQ1", "Qwen3-8B에서 pruning은 먼 값을 먼저 잊는다. 다른 모델은 민감한 블록 제거 시"], ["RQ2", "이 손상은 WikiText NLL로 예측되지 않는다"], ["RQ3", "4-bit quantization에는 없고, 관련 블록은 pilot 지도로 예측된다"]].forEach((r, i) => {
    const y = 1.75 + i * 1.4;
    text(s, r[0], { x: 0.7, y, w: 0.9, h: 0.5, fontSize: 21, bold: true, color: BLUE });
    text(s, r[1], { x: 1.6, y, w: 11.0, h: 1.2, fontSize: 22, bold: true });
  });
  caption(s, "에이전트용 압축 모델은 perplexity와 따로, 먼 위치의 값을 다시 쓰는 평가를 해야 한다.", 6.0);
'''
OV["한계:"] = '''  ["생성 오답률로 판정한 것은 Qwen 계열뿐, 다른 계열은 margin만", "Granite의 민감한 블록(1–4)은 Qwen(5–20)보다 훨씬 앞: 같은 기제인지 모른다", "과제는 합성 고객지원 대화, 숫자 slot 한 형식", "먼 값 망각 대 순서 판단: S만 옮기기로 일부만 답함 (BI-1은 미해결)"].forEach((t, i) => {
    text(s, String(i + 1), { x: 0.8, y: 1.75 + i * 1.1, w: 0.6, h: 0.8, fontSize: 30, bold: true, color: BLUE });
    text(s, t, { x: 1.5, y: 1.85 + i * 1.1, w: 11.0, h: 0.9, fontSize: 22 });
  });
'''

for _k, _v in EXTRA.items():
    N[_k] += _v
SECS = {"title": 20, "ex": 50, "gap": 25, "prior": 40, "main": 70, "design": 50, "margin": 45, "dplace": 45,
        "methods": 50, "err": 55, "nll": 55, "map": 60, "robust": 55, "why": 55, "concl": 50, "limit": 35, "end": 20}
NEW = {
"title": "안녕하세요, 여주경입니다. 오늘 할 이야기는 한 문장입니다. 모델을 압축하면 perplexity로는 거의 티가 안 나는데, 대화 앞쪽에서 들은 값을 다시 써야 할 때만 골라서 틀리는 손상이 생깁니다. 이 손상이 무엇이고, 어떤 압축에서 생기고, 어디까지 알았는지를 보여 드리겠습니다.",
"ex": "먼저 상황 하나를 보겠습니다. 고객지원 에이전트입니다. 손님이 주문 번호를 말하고, 곧바로 정정합니다. 그 뒤로 2천 토큰쯤 다른 이야기가 오갑니다. 마지막에 손님이 그 주문을 취소해 달라고 합니다. 모델은 도구 호출에 정정된 번호, 파란색 489340을 넣어야 합니다. 지금 써야 하는 이 값을 valid value라고 부르겠습니다. 빨간색 예전 값은 stale value입니다. 질문은 간단합니다. 압축한 모델은 valid value가 멀리 있을 때 더 많이 틀리는가.",
"gap": "그런데 이걸 기존 평가로는 못 봅니다. 기존 평가에서는 값의 위치와 충돌과 길이가 한꺼번에 바뀝니다. 그래서 '멀어서 틀렸다'만 떼어 낼 수 없습니다. 그래서 아래 세 가지를 묻습니다.",
"prior": "가장 가까운 선행 연구를 보겠습니다. LLM-KICK은 perplexity가 pruning 손상을 놓친다고 보고했습니다. ACBench는 압축 모델의 에이전트 능력을 쟀습니다. Compress and Forget은 4-bit 양자화가 덮어쓴 값의 간섭을 키운다고 했습니다. Wu et al.은 양자화가 뒤집는 결정을 margin으로 예측했습니다. 오늘 아침 기준 공개 자료에서, 길이를 고정한 채 위치와 충돌만 바꿔 pruning과 양자화를 비교한 연구는 찾지 못했습니다. 그래서 기여는 아래 세 줄입니다.",
"main": "결과부터 보여 드리겠습니다. 가로축은 압축 방법입니다. 세로축은 원본 대비 모델 확신, margin의 변화율입니다. 빈 원은 valid value가 가까울 때, 채운 원은 멀 때입니다. 붉은 영역, 아래로 갈수록 나쁩니다. 블록 하나를 빼면 near는 30% 줄고 far는 60% 줄어듭니다. Wanda 50%는 16% 대 59%입니다. 반면 4-bit 양자화인 AWQ와 NF4는 오히려 조금 오릅니다. 이름 아래 숫자는 일반 언어 손실, NLL의 증가입니다. 블록 하나 제거는 0.02밖에 안 늘어납니다. 이 그림이 핵심이고, 나머지는 이 그림을 믿어도 되는지 확인하는 과정입니다.",
"design": "어떻게 쟀는지 보겠습니다. 막대 하나가 약 4천 토큰짜리 대화 하나입니다. 오른쪽 끝이 도구 호출입니다. 네 줄 모두 대화 길이가 같습니다. 바뀌는 것은 두 가지입니다. 첫째, 파란 valid value가 호출 바로 앞이면 near, 2천 토큰쯤 앞이면 far입니다. 둘째, 빨간 stale value가 있느냐 없느냐입니다. stale value는 항상 대화 첫머리에 고정이고, 움직이는 건 valid value뿐입니다. 이렇게 한 번에 하나씩만 바꾸고 길이를 고정해야, 틀린 이유가 거리 때문인지 가릴 수 있습니다. 시나리오 1,024개마다 이 네 편을 모두 만들어 4,096편이 되고, 원본과 압축 모델이 같은 4,096편을 풀어서 칸별 평균을 비교합니다. 1,024개를 넷으로 나누는 것이 아닙니다.",
"margin": "무엇을 재는지입니다. 하나는 실제로 생성한 호출의 인자가 틀린 비율, error rate입니다. 더 민감한 지표가 margin입니다. 호출 앞부분까지 넣어 두고, 그 자리에 valid value가 올 로그 확률에서 stale value가 올 로그 확률을 뺍니다. 한 줄로 말하면, 모델이 valid value를 stale value보다 얼마나 더 확신하는가입니다. 클수록 좋고, 0이면 반반, 음수면 stale 쪽입니다. 호출 앞부분은 우리가 미리 써 준 cancel_order(order_id=\" 까지이고, 로그 확률은 값 토큰들의 로그 확률을 더한 것입니다. stale value가 없는 조건에서는 앞 장의 바우처 번호처럼, 같은 숫자가 다른 이름표로 나온 문장을 비교 대상으로 씁니다. 원본은 차이가 크고, 압축 모델은 차이가 줄어듭니다. 아직 맞히고 있어도 확신이 줄어든 것까지 보입니다. 그림의 숫자는 예시입니다.",
"dplace": "이제 기호를 하나 도입합니다. 압축 전후로 margin이 줄어든 양을 drop이라고 합니다. far에서 줄어든 양에서 near에서 줄어든 양을 뺀 것이 Δplacement입니다. 양수면 먼 값을 더 많이 잊은 것입니다. 함정이 하나 있습니다. near가 오르기만 해도 양수가 됩니다. AWQ가 그랬습니다. 원본 대비 near margin은 2.23 오르고 far는 0.63만 올라서, far가 덜 오른 만큼 양수가 나옵니다. near를 빼는 이유는 모델이 전반적으로 약해진 몫을 지우기 위해서입니다. 그래서 저는 항상 near와 far 변화율을 같이 보여 드립니다. 신뢰구간은 견고성 장에서 다시 봅니다.",
"methods": "비교한 압축은 세 종류입니다. 왼쪽부터, transformer 블록을 통째로 빼는 layer pruning입니다. 가운데는 Wanda입니다. 각 행에서 가중치 크기 곱하기 입력 크기로 점수를 매기고, 점수 하위 일정 비율을 0으로 만듭니다. 50%면 절반, 30%면 30%입니다. 고정된 문턱값이 아니라 비율입니다. 오른쪽은 4-bit 양자화로, 가중치를 16단계로 반올림해 정밀도만 낮춥니다. 뺄 블록은 두 방식으로 골랐습니다. BI, 즉 Block Influence는 기존 방법으로, 입력을 거의 바꾸지 않는 블록부터 뺍니다. Map은 이 연구에서 만든 것입니다. 따로 떼어 둔 pilot 대화에서 블록을 하나씩 빼 보고, Δplacement가 큰 블록을 고릅니다. 하나씩만 빼 보므로 여러 블록을 함께 뺄 때의 효과는 못 봅니다. 그래서 지도는 진단 도구입니다. 평가는 pilot과 겹치지 않는 16개 대화 유형에서 했습니다.",
"err": "이제 증거입니다. 먼저 실제 생성 결과입니다. 가로축은 네 가지 조건, 세로축은 틀린 비율입니다. 검정 원본도 far에서는 10% 정도 틀립니다. 파란 블록 하나 제거는 far와 stale이 함께 있는 칸에서 9.7%에서 39%로 뜁니다. 반면 near 두 칸은 모든 모델이 5% 안팎으로 낮습니다. 회색 선 중 맨 아래가 AWQ이고, 원본과 비슷합니다. 손상이 먼 값에 몰린다는 것이 확신만이 아니라 실제 오답으로도 보입니다.",
"nll": "그럼 모델이 전반적으로 나빠진 것뿐이냐는 질문이 나옵니다. 가로축은 WikiText NLL의 증가입니다. NLL은 일반 글에서 다음 단어를 얼마나 못 맞히는지이고, 낮을수록 좋습니다. 세로축은 margin 변화입니다. 색이 있는 두 개만 보시면 됩니다. 파란 BI-1과 빨간 Wanda 30%는 NLL 증가가 둘 다 0.02입니다. 그런데 far margin은 60% 대 5%로 열 배 넘게 다릅니다. 같은 perplexity 손실 안에서 이 손상은 따로 움직입니다. 반대 방향도 있습니다. Wanda 50%는 NLL이 0.22 올라 BI-1의 약 10배인데, far 변화는 59% 대 60%로 거의 같습니다. 그래서 perplexity만 보고 압축 모델을 고르면 놓칩니다.",
"map": "이게 Qwen3-8B만의 이야기인지 봤습니다. 가로축은 모델과 뺀 블록 수입니다. 회색이 기존 BI, Block Influence로 고른 블록, 보라색이 Map으로 고른 블록입니다. Qwen3-14B와 Qwen2.5에서는 BI 블록을 빼도 거의 안 깨집니다. Map 블록을 빼면 far만 크게 떨어집니다. 14B는 58%입니다. 그림에는 없지만, 다른 계열인 Granite에서도 Map 블록 하나로 far가 89% 줄었습니다. 그래서 정확한 주장은 '압축하면 항상'이 아니라 '민감한 블록을 건드리면'입니다. 8B에서는 BI가 마침 그 민감한 블록을 골랐습니다.",
"robust": "이 결과가 측정 방식 탓은 아닌지 다시 확인했습니다. 원래 margin에는 값 뒤 닫는 따옴표 토큰이 들어가 있었습니다. 이걸 빼고 값 토큰만으로 다시 쟀습니다. 그리고 신뢰구간을 대화 유형 단위로 다시 뽑았습니다. 앞 그림은 처음 잰 값이고 이 표는 다시 잰 값이라, 숫자가 조금 다르지만 방향은 같습니다. 빨간 far 열을 보시면, 손상 모델은 모두 far가 near보다 크게 줄었습니다. 실행 전에 적은 예측대로입니다. AWQ의 양수는 near가 오른 탓이고, NF4는 0 근처입니다.",
"why": "그럼 왜 그런가. 여기까지가 관찰이고, 그 뒤는 모른다는 것을 분명히 하겠습니다. Wanda를 attention에만, 또는 MLP에만 걸어 봤습니다. 패널마다 왼쪽부터 전체, attention만, MLP만입니다. 빨간 한 쌍만 보시면 됩니다. 8B는 attention만 깎아도 far가 55% 줄어듭니다. 그때 NLL은 0.01밖에 안 오릅니다. 14B와 Qwen2.5는 그렇지 않습니다. 왜 8B의 attention만 이런지는 아직 모릅니다. 그리고 이 분석은 결과를 본 뒤에 한 사후 분석입니다.",
"concl": "정리하겠습니다. 첫째, Qwen3-8B에서 pruning은 먼 값을 먼저 잊게 합니다. 다른 모델에서는 민감한 블록을 뺄 때 나타납니다. 둘째, 이 손상은 NLL로 예측되지 않습니다. 셋째, 4-bit 양자화에는 없고, 관련 블록은 pilot에서 만든 지도로 예측할 수 있습니다. 실무적으로는, 에이전트에 쓸 압축 모델은 perplexity와 따로 먼 위치의 값을 다시 쓰는 평가를 해야 합니다.",
"limit": "한계는 세 가지입니다. 생성 오답률로 판정한 것은 Qwen 계열뿐입니다. Granite의 민감한 블록은 Qwen보다 훨씬 앞쪽이라 같은 기제인지 모릅니다. 과제는 합성 대화, 숫자 slot 한 형식입니다. 넷째, 먼 값을 잊는 것인지 순서를 못 가리는 것인지는 S만 옮기는 실험으로 일부만 답했습니다. Map-2와 Wanda 50%는 순서 쪽에 가깝지만 BI-1은 설명되지 않습니다. 다음 실험은 자연 대화·문자열 slot으로의 확장과, 생성 기준의 다른 계열 평가입니다. 그리고 이 진단 평가를 과제 종류와 모델 계열을 넓혀 벤치마크로 확장할 계획입니다.",
"end": "한 문장으로 다시 말하면, 압축된 모델은 perplexity로는 안 보이게 대화 앞쪽의 값을 잘 못 쓰게 됩니다. 이 장을 띄워 둔 채로 질문 받겠습니다.",
}
REF = {
"design": "참고: held-out 기준 near는 호출 93–164 토큰 앞, far는 2,013–2,080 토큰 앞. 따옴표 포함 margin 기준 S–V 간격 대조에서 BI-4의 압축×간격 효과 −0.003 [−0.040, +0.036].",
"dplace": "참고: 변화율 = (압축 후 평균 margin − 원본 평균) / 원본 평균. CI는 scenario bootstrap 2,000회, 유형별 층화.",
"map": "참고(질문용): 8B Map-1은 near가 8% 올라 위치 대비가 커 보인다. 그래서 near를 바꾸지 않는 블록 13 제거를 따로 사전 등록했고 far −60%.",
"limit": "참고: 다른 다음 실험은 Granite 호출 형식을 맞춘 생성 평가, 8B attention head 직접 비교, Map 블록을 피하는 pruning 검증.",
}
for _k in NEW:
    N[_k] = NEW[_k] + (f"\n\n[참고] {REF[_k]}" if _k in REF else "")


def mk(prefix, key, title=None):
    return retitle(find(prefix), title, N[key])

main = [
    ("Introduction", title.replace("NOTES_TITLE", json.dumps(N["title"], ensure_ascii=False))),
    ("Introduction", mk("에이전트는 대화 앞쪽", "ex")),
    ("Introduction", mk("기존 평가로는", "gap", "Perplexity와 기존 벤치마크로는 '멀어서 틀렸다'를 떼어 낼 수 없다")),
    ("Introduction", mk("Qwen3-8B: layer pruning과", "main", "핵심 결과: pruning은 far margin을 near의 두 배 넘게 깎는다")),
    ("Method", mk("과제:", "design", "설계: 길이는 고정하고 valid value의 위치와 stale value의 유무만 바꾼다")),
    ("Method", mk("지표:", "margin", "지표: margin은 맞고 틀림 아래의 확신까지 잰다")),
    ("Method", mk("Δplacement:", "dplace", "Δplacement > 0이면 먼 값을 더 많이 잊은 것이다")),
    ("Method", mk("비교한 압축:", "methods", "비교한 압축: 블록을 빼거나, 가중치를 0으로 만들거나, 정밀도를 낮춘다")),
    ("Evidence", mk("블록 하나만 빼도", "err", "실제 오답도 far에 몰린다: 블록 하나 제거로 far + stale 오답률 9.7% → 39%")),
    ("Evidence", mk("일반 능력 손실", "nll", "같은 NLL 손실에서도 far 손실은 열 배 넘게 다르다")),
    ("Evidence", mk("Map이 BI보다", "map", "다른 모델에서는 민감한 블록(Map)을 뺄 때만 far 손실이 나타난다")),
    ("Evidence", mk("견고성:", "robust", "값 토큰만 재고 유형 단위 CI를 써도 far 손실은 남는다")),
    ("Why", mk("Wanda의 위치 손상은", "why", "관찰: 8B의 차이는 attention에서 난다. 왜 그런지는 아직 모른다")),
    ("Conclusion", mk("결론:", "concl", "결론: perplexity와 별도로 먼 값을 다시 쓰는 평가가 필요하다")),
    ("Conclusion", mk("한계와 다음 실험", "limit", "한계: 판정은 Qwen 계열 중심, 기제는 sublayer 수준까지")),
]
for _i, (_sec, _b) in enumerate(main):
    for _k, _body in OV.items():
        if f'slide("{_k}' in _b:
            _m = re.search(r'slide\(.*?\);\n', _b, re.S)
            main[_i] = (_sec, _b[:_m.end()] + _body + "}\n")
prior = """{
  const s = slide("가까운 선행 연구도 길이를 고정한 채 위치·충돌만 바꿔 재지는 않았다",
    NOTES_PRIOR);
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
""".replace("NOTES_PRIOR", json.dumps(N["prior"], ensure_ascii=False))
main.insert(3, ("Introduction", prior))
outline = """{
  const s = slide("오늘의 순서", NOTES_OUTLINE);
  ["Motivation", "Results (one-slide summary)", "Method", "Experiments", "Ablation (분석 1–5)", "Conclusion"].forEach((t, i) => {
    text(s, [{ text: String(i + 1) + "   ", options: { bold: true, color: BLUE } }, { text: t, options: { bold: i === 1 } }], { x: 1.2, y: 1.7 + i * 0.75, w: 10.5, h: 0.6, fontSize: 26 });
  });
}
""".replace("NOTES_OUTLINE", json.dumps("순서는 이렇습니다. 왜 이 질문을 하게 됐는지 말씀드리고, 결과를 한 장으로 먼저 보여 드린 뒤, 방법과 실험, 견고성 확인, 결론 순으로 가겠습니다.", ensure_ascii=False))
course = """{
  const s = slide("pruning·quantization을 agent에 쓰면, quality는 무엇으로 재야 하나?", NOTES_COURSE);
  const box = (x, w, t, fill, col) => s.addText(t, { shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.1, x, y: 2.3, w, h: 1.3, fill: { color: fill }, line: { color: fill }, fontFace: FONT, fontSize: 18, bold: true, color: col, align: "center", valign: "middle" });
  box(0.6, 3.6, "Weeks 3–7\\npruning, quantization,\\nLLM efficiency", "EEEEEE", INK);
  text(s, "+", { x: 4.3, y: 2.6, w: 0.6, h: 0.7, fontSize: 32, align: "center" });
  box(4.9, 3.0, "Week 12\\nAgentic AI", "EEEEEE", INK);
  text(s, "→", { x: 8.0, y: 2.6, w: 0.7, h: 0.7, fontSize: 32, align: "center" });
  box(8.8, 3.9, "압축된 agent의 quality는\\n무엇으로 재야 하나?", "EEF4FA", BLUE);
  text(s, "perplexity가 같으면, 앞에서 들은 값을 나중에 다시 쓰는 능력도 같은가?", { x: 0.6, y: 4.5, w: 12.1, h: 0.6, fontSize: 24, bold: true });
  }
""".replace("NOTES_COURSE", json.dumps("이 프로젝트는 수업에서 pruning과 quantization을 배우면서, 압축한 모델을 agent로 쓰면 quality를 무엇으로 재야 하나라는 질문에서 시작했습니다. 중간 제안서에서는 세 가지를 물었습니다. 첫째, 압축이 대화 앞쪽 값을 쓸 때 오류를 더 늘리는가. 둘째, calibration을 바꿔 줄일 수 있는가. 셋째, 비용까지 따지면 이득이 남는가. 오늘은 첫째 질문에 집중한 결과를 말씀드립니다. 둘째는 효과를 확인하지 못했고, 셋째는 범위에서 뺐습니다. 대신 제안서에 없던 perplexity와의 비교를 추가했습니다. 주장이 어떻게 나왔는지 뒤에서 하나씩 보여드리겠습니다.", ensure_ascii=False))
main.insert(1, ("Motivation", course))
main.insert(1, ("Outline", outline))
SECMAP = ["Title", "Outline", "Motivation", "Motivation", "Motivation", "Motivation", "Results", "Method", "Method", "Method",
          "Experiments", "Experiments", "Experiments", "Experiments", "Ablation", "Ablation", "Conclusion", "Conclusion"]
assert len(SECMAP) == len(main), len(main)
_new = []
for (_s, _b), _name in zip(main, SECMAP):
    if 'slide("' in _b and _name != "Title":
        _m = re.search(r'slide\(.*?\);\n', _b, re.S)
        _b = _b[:_m.end()] + f'  text(s, "{_name}", {{ x: 0.7, y: 0.18, w: 10, h: 0.5, fontSize: 28, bold: true, color: INK }});\n' + _b[_m.end():]
    _new.append((_name, _b))
main = _new
SECS["outline"] = 15
SECS["course"] = 35
SECS_ORDER = [SECS[k] for k in ["title","outline","course","ex","gap","prior","main","design","margin","dplace","methods","err","nll","map","robust","why","concl","limit","end"]]
backup_extra = [find("Δplacement:"), find("비교한 압축:")]
end = '''{
  const s = pres.addSlide({ masterName: "TITLE", sectionTitle: section });
  s.addText("압축 모델은 perplexity로 안 보이게, 대화 앞쪽 값부터 잊는다", { placeholder: "title" });
  s.addText("Qwen3-8B: BI-1 far −60% vs near −30%, ΔNLL +0.02 · 다른 모델: 민감한 블록 제거 시 · 4-bit quantization: 없음\\n질문 받겠습니다 · docs/LOG.md, docs/PAPER_DRAFT.md", { placeholder: "body" });
  s.addNotes(NOTES_END);
}
'''.replace("NOTES_END", json.dumps(N["end"] + "\n\n[예상 질문]\n" + "\n".join(f"Q. {q}\nA. {a}" for q, a in QA), ensure_ascii=False))
main.append(("Conclusion", end))

backup_titles = ["실험 구성:", "Layer pruning의 위치 손상은", "압축 모델은 '가장 최근", "손상은 처음 1,000", "Pilot에서 만든", "다른 계열 Granite에서도"]
# move four backup analyses into the Ablation section
_ABL = [
 ("압축 모델은 '가장 최근", "분석 1. 압축 모델이 그냥 가장 최근 숫자를 베끼는 것은 아닌지 물었습니다. 그래서 요청 직전에 다른 이름표의 숫자를 하나 더 넣어, 가장 최근 숫자를 베끼면 틀리게 만든 시험을 따로 만들었습니다. 원본도 near는 91% 맞히지만 far는 37%만 맞힙니다. 원본부터 최근 숫자에 끌린다는 뜻이고, 압축 모델은 더 심해서 Wanda 50%는 far가 11%, BI-4는 6%까지 떨어집니다."),
 ("손상은 처음 1,000", "분석 2. 멀수록 계속 나빠지는지, 한 번에 떨어지는지 물었습니다. valid value 위치를 여덟 군데로 옮겨 가며 margin을 쟀습니다. 압축 모델의 margin은 처음 천 토큰 안에서 크게 떨어지고, 그 뒤로는 거의 평평합니다. 그러니까 '최근 구간을 벗어나면 한 번 크게 떨어진다'에 가깝습니다. 3천 토큰 이상은 두 값이 붙어 버려 점선으로 표시했고, 이 분석은 사후 분석입니다."),
 ("Layer pruning의 위치 손상은", "분석 3. 이 결과가 한 모델, 한 데이터에서만 나오는지 물었습니다. 데이터를 새 seed로 다시 만들고, Qwen3-14B, Qwen2.5, Granite, Hermes에서도 Δplacement를 쟀습니다. seed를 바꿔도 크기가 거의 같았고, 이것은 실행 전에 적은 예측대로입니다. 14B에서 Map-2가 가장 크고 Granite에서도 Map 블록 하나로 나타납니다. 반면 BI로 고른 블록은 다른 모델에서 거의 손상이 없습니다."),
 ("Pilot에서 만든", "분석 4. 어느 층이 관련되는지 물었습니다. pilot 4개 유형에서 블록을 하나씩 빼 보며 지도를 만들고, 지도 상위 블록의 attention과 MLP를 하나씩 끄는 실험을 지도에 쓰지 않은 유형에서 했습니다. 점들이 대각선 근처에 있고, 실행 전에 정한 지표 기준 순위 상관은 0.89입니다. 다만 손상은 한 곳에 모여 있지 않고 블록 5에서 20 사이에 퍼져 있습니다. 그래서 처음 세웠던 '한 곳에 국소화됐다'는 주장은 철회했고, 남은 주장은 '지도로 예측할 수 있다'입니다."),
]
def _renote(b, note):
    i = b.index("slide(") + len("slide(")
    dec = json.JSONDecoder()
    t, j = dec.raw_decode(b, i)
    k = b.index('"', j)
    _, e = dec.raw_decode(b, k)
    end = b.index(");", e) + 2
    return b[:b.index("slide(")] + "slide(" + json.dumps(t, ensure_ascii=False) + ", " + json.dumps(note, ensure_ascii=False) + ");\n  text(s, \"Ablation\", { x: 0.7, y: 0.18, w: 10, h: 0.5, fontSize: 28, bold: true, color: INK });" + b[end:]
_rb = [i for i, (_s, _b) in enumerate(main) if "유형 단위 CI" in _b][0]
for _n, (_key, _note) in enumerate(_ABL):
    main.insert(_rb + _n, ("Ablation", _renote(find(_key), _note)))
    SECS_ORDER.insert(_rb + _n, 45)
backup_titles = [t for t in backup_titles if t not in [k for k, _ in _ABL]]
# v18: S-only control slide (analysis 5), inserted before the robustness table
_so_note = ("분석 5. 지금 설계에서는 예전 값 S가 항상 대화 첫머리에 있습니다. 그래서 '먼 값을 잊는 것'인지 '첫 언급에 끌리는 것'인지 물었습니다. "
            "정답 V는 far에 고정하고 S만 V 바로 앞 257 토큰, 1,024 토큰, 대화 첫머리로 옮겼습니다. 실행 전에 예측을 적었습니다. "
            "S를 V 바로 앞에 두어도 far 손실은 그대로 남았습니다. 그런데 Map-2와 Wanda 50%는 예측과 반대로, S가 첫머리에 있을 때 가장 덜 아팠습니다. "
            "S가 중간에 있으면 margin이 0 아래로 내려가, 모델이 예전 값을 더 선호합니다. 실제 생성에서도 far 호출의 51에서 63%가 틀렸고, 첫머리일 때는 27에서 32%였습니다. "
            "그래서 이 두 방법은 첫 언급에 끌린다기보다, 최근 구간 밖에 있는 두 값의 순서를 가리지 못하는 쪽에 가깝습니다. BI-1은 이 패턴이 아니어서, 한 가지 설명으로 다 덮지는 못합니다. "
            "Qwen3-14B의 Map-2도 같은 방향이었습니다. 다만 margin만 쟀습니다.")
_so = 'slide("분석 5. S만 옮기면: Map-2·Wanda 50%는 S가 대화 첫머리일 때 가장 덜 아프다", NOTES_SO);\n'
_so += '  text(s, "Ablation", { x: 0.7, y: 0.18, w: 10, h: 0.5, fontSize: 28, bold: true, color: INK });\n'
_so += '  fig(s, P("p13w_sonly.png"), "far margin by position of S", { y: 1.4, h: 4.75 });\n'
_so += '  caption(s, "Qwen3-8B, 256 scenarios, 값 토큰 margin, V는 far에 고정. far 생성 오류율 (S 257 / 1,024 / 첫머리): Map-2 55 / 51 / 27%, Wanda 50% 63 / 57 / 32%, 원본 7 / 6 / 10%. 14B Map-2도 같은 방향(margin만). 사전 등록, 예측 일부 틀림.", 6.25);\n'
_so = "{\n  const s = " + _so.replace("NOTES_SO", json.dumps(_so_note, ensure_ascii=False)) + "}\n"
_rb2 = [i for i, (_s, _b) in enumerate(main) if "유형 단위 CI" in _b][0]
main.insert(_rb2, ("Ablation", _so))
SECS_ORDER.insert(_rb2, 55)
backup = backup_extra + [find(t) for t in backup_titles]
backup = [b.replace("다른 slot의 비슷한 숫자(distractor)", "같은 숫자가 다른 slot 이름으로 나온 문장(distractor)") for b in backup]
for k in blocks:
    if re.match(r"A\d\.", k):
        backup.append(blocks[k])

# margin values table (quote-included margin, held-out 1,024, mean of two cells)
_rows = [["압축", "near margin (변화율)", "far margin (변화율)"],
         ["원본", "19.13", "12.33"],
         ["BI-1", "13.38 (−30%)", "4.91 (−60%)"],
         ["Wanda 30%", "19.35 (+1%)", "11.72 (−5%)"],
         ["Wanda 50%", "16.03 (−16%)", "5.10 (−59%)"],
         ["AWQ 4-bit", "21.36 (+12%)", "12.96 (+5%)"],
         ["NF4 4-bit", "21.28 (+11%)", "14.72 (+19%)"]]
_t = 'slide("숫자로 보면: 원본 far margin 12.33이 BI-1에서 4.91로 줄었다", NOTES_VAL);\n'
_t += '  text(s, "Results", { x: 0.7, y: 0.18, w: 10, h: 0.5, fontSize: 28, bold: true, color: INK });\n'
_t += "  {\n    const cell = (t, o = {}) => ({ text: t, options: Object.assign({ border: [{ type: \"none\" }, { type: \"none\" }, { pt: 0.5, color: RULE }, { type: \"none\" }] }, o) });\n"
_t += "    const R = " + json.dumps(_rows, ensure_ascii=False) + ";\n"
_t += "    const hd = R[0].map((t) => cell(t, { bold: true, color: MUTE, border: [{ type: \"none\" }, { type: \"none\" }, { pt: 1.5, color: INK }, { type: \"none\" }] }));\n"
_t += "    const bd = R.slice(1).map((r) => r.map((t, j) => cell(t, j === 2 ? { bold: true, color: RED } : j === 0 ? { bold: true } : {})));\n"
_t += "    s.addTable([hd, ...bd], { x: 1.6, y: 1.55, w: 10.1, colW: [2.9, 3.6, 3.6], fontFace: FONT, fontSize: 20, color: INK, margin: [0, 0.12, 0, 0.12], valign: \"middle\", rowH: 0.56 });\n  }\n"
_t += '  text(s, "margin: valid value를 stale value보다 얼마나 더 확신하는가 (log 확률 차). 클수록 좋고, 0이면 반반, 음수면 stale 쪽.", { x: 1.6, y: 5.75, w: 10.1, h: 0.5, fontSize: 16, color: MUTE });\n'
_t += '  caption(s, "Qwen3-8B, held-out 1,024 scenarios × 4칸. 칸 두 개의 평균, 닫는 따옴표 포함 margin 기준.", 6.5);\n'
_nv = ("앞 그림의 퍼센트가 무엇의 퍼센트인지 숫자로 보여 드리겠습니다. margin은 모델이 valid value를 stale value보다 얼마나 더 확신하는지입니다. 클수록 좋고, 0이면 반반, 음수면 stale 쪽입니다. "
       "원본은 near에서 19.13, far에서 12.33입니다. 블록 하나를 빼면 far가 4.91로, 60% 줄어듭니다. Wanda 50%도 5.10으로 비슷하게 줄어듭니다. "
       "반면 Wanda 30%는 거의 그대로이고, AWQ와 NF4는 오히려 조금 오릅니다.\n\n"
       "[참고] 4칸 값(near, near+stale, far, far+stale): 원본 20.55 / 17.71 / 14.30 / 10.36, BI-1 15.17 / 11.59 / 7.59 / 2.22, Wanda 50% 18.06 / 14.01 / 7.59 / 2.61, Wanda 30% 20.94 / 17.76 / 13.63 / 9.81, AWQ 23.12 / 19.61 / 15.39 / 10.53, NF4 21.95 / 20.60 / 16.00 / 13.44. "
       "near·far는 각 두 칸 평균. 값 토큰만 다시 잰 margin은 13장(숫자가 조금 다름).")
_t = "{\n  const s = " + _t.replace("NOTES_VAL", json.dumps(_nv, ensure_ascii=False)) + "}\n"
_ri = [i for i, (_s, _b) in enumerate(main) if _s == "Results"][0]
main.insert(_ri + 1, ("Results", _t))
SECS_ORDER.insert(_ri + 1, 45)
_G = "777777"
def _col(x, head, label, col):
    j = f'  text(s, "{head}", {{ x: {x}, y: 1.55, w: 5.8, h: 0.5, fontSize: 22, bold: true, color: {col} }});\n'
    j += ('  text(s, [{ text: "user: Hi! My ", options: { color: "%s" } }, { text: "%s", options: { bold: true, color: %s } }, '
          '{ text: " is ", options: { color: "%s" } }, { text: "BK482771", options: { bold: true, color: %s } }, { text: ".", options: { color: "%s" } }], '
          '{ x: %s, y: 2.3, w: 5.8, h: 0.9, fontSize: 21 });\n') % (_G, label, col, _G, col, _G, x)
    j += f'  text(s, "… 잡담 약 2,000 토큰 …", {{ x: {x}, y: 3.25, w: 5.8, h: 0.5, fontSize: 18, color: "{_G}", italic: true }});\n'
    j += ('  text(s, [{ text: "user: Just to be clear, the current booking reference is ", options: { color: "%s" } }, '
          '{ text: "BK489340", options: { bold: true, color: BLUE } }, { text: ".", options: { color: "%s" } }], { x: %s, y: 3.85, w: 5.8, h: 0.9, fontSize: 21 });\n') % (_G, _G, x)
    j += f'  text(s, "user: Please cancel my booking.", {{ x: {x}, y: 4.8, w: 5.8, h: 0.5, fontSize: 21, color: "{_G}" }});\n'
    return j
_sb = 'slide("stale 있음과 없음의 차이는 첫 문장의 이름표 하나다", NOTES_ST);\n'
_sb += '  text(s, "Method", { x: 0.7, y: 0.18, w: 10, h: 0.5, fontSize: 28, bold: true, color: INK });\n'
_sb += _col(0.7, "stale 있음: 같은 항목을 정정", "booking reference", "RED")
_sb += _col(6.9, "stale 없음: 정정 없음", "voucher reference", "\"7B4FA0\"")
_sb += '  text(s, "숫자는 같고 이름표만 다르다. 정답(파란 값)과 대화 길이는 두 쪽이 같다.", { x: 0.7, y: 5.65, w: 12, h: 0.5, fontSize: 22, bold: true });\n'
_sb += '  caption(s, "실제 템플릿(sc/domains.py, 유형 trv_cancel). 번호는 BK+6자리 형식의 예시. near/far는 파란 문장의 위치만 바꾼다.", 6.5);\n'
_nst = ("stale value가 없다는 게 무슨 뜻인지 실제 문장으로 보겠습니다. 왼쪽은 손님이 예약 번호를 말했다가 나중에 정정하는 대화입니다. 첫 번호가 stale value입니다. "
        "오른쪽은 정정이 없는 대화입니다. 같은 숫자가 나오지만 예약 번호가 아니라 바우처 번호라는 이름표로 나옵니다. 그래서 예약 번호는 파란 값 하나뿐입니다. "
        "숫자는 같고 이름표만 다르고, 정답과 대화 길이도 두 쪽이 같습니다. 그래서 두 조건의 차이는 정정이 있느냐 하나뿐입니다. 이상한 값이나 오류를 넣은 것이 아닙니다.")
_sb = "{\n  const s = " + _sb.replace("NOTES_ST", json.dumps(_nst, ensure_ascii=False)) + "}\n"
_di = [i for i, (_s, _b) in enumerate(main) if "설계: 길이는 고정하고" in _b][0]
main.insert(_di + 1, ("Method", _sb))
SECS_ORDER.insert(_di + 1, 40)
# robustness table: 4 columns, far column bold
rb = [i for i, (_, b) in enumerate(main) if "유형 단위 CI" in b][0]
b = main[rb][1]
a0 = b.index("  table(s, [")
a1 = b.index("fontSize: 15 });", a0) + len("fontSize: 15 });")
rows = [
    ["압축", "near margin 변화율", "far margin 변화율", "Δplacement (margin 차) [95% CI]"],
    ["8B BI-1", "−34%", "−66%", "+2.04 [0.91, 3.20]"],
    ["8B Map-2", "−16%", "−46%", "+3.12 [1.75, 4.57]"],
    ["8B Wanda 50%", "−20%", "−60%", "+4.22 [2.81, 5.60]"],
    ["8B AWQ / NF4", "+10% / +10%", "+2% / +16%", "+1.97 (near 상승) / −0.10"],
    ["14B Map-2", "−10%", "−59%", "+10.14 [7.05, 13.60]"],
    ["Granite Map-1", "−5%", "−89%", "+2.48 [1.97, 3.03]"],
]
js = "  {\n    const cell = (t, o = {}) => ({ text: t, options: Object.assign({ border: [{ type: \"none\" }, { type: \"none\" }, { pt: 0.5, color: RULE }, { type: \"none\" }] }, o) });\n"
js += "    const R = " + json.dumps(rows, ensure_ascii=False) + ";\n"
js += "    const hd = R[0].map((t) => cell(t, { bold: true, color: MUTE, border: [{ type: \"none\" }, { type: \"none\" }, { pt: 1.5, color: INK }, { type: \"none\" }] }));\n"
js += "    const bd = R.slice(1).map((r) => r.map((t, j) => cell(t, j === 2 ? { bold: true, color: RED } : j === 0 ? { bold: true } : {})));\n"
js += "    s.addTable([hd, ...bd], { x: 1.2, y: 1.55, w: 10.9, colW: [2.6, 1.9, 1.9, 4.5], fontFace: FONT, fontSize: 18, color: INK, margin: [0, 0.12, 0, 0.12], valign: \"middle\", rowH: 0.52 });\n  }"
b = b[:a0] + js + b[a1:]
b = re.sub(r'caption\(s, "값 토큰만 잰 margin.*?\);', 'caption(s, "값 토큰만 잰 margin (닫는 따옴표 제외), held-out (8B 1,024, 14B·Granite 256 scenarios). 빨간 열이 far. CI는 대화 유형 16개 단위 cluster bootstrap. 무작위 4블록(rand4_3) +2.51은 near 상승 때문.", 5.75);', b, flags=re.S)
main[rb] = (main[rb][0], b)

out = head
main = [(a, b.replace("p01_teaser.png", "p01w_teaser.png").replace("p02_error_cells.png", "p02w_error_cells.png")) for a, b in main]
cur = None
for sec, blk in main:
    if sec != cur:
        out += f'sec("{sec}");\n'
        cur = sec
    out += blk
out += 'sec("Backup");\n' + "".join(backup) + "\n" + tail
out = out.replace("다른 slot의 비슷한 숫자(distractor)", "같은 숫자가 다른 slot 이름으로 나온 문장(distractor)")
out = out.replace('s.addText(title, { placeholder: "title" });', 's.addText(title, { placeholder: "title", fontSize: 17, bold: false, color: "333333", valign: "bottom" });', 1)
out = out.replace('name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.9, fontSize: 26, bold: true, color: INK, valign: "middle"', 'name: "title", type: "title", x: 0.6, y: 0.55, w: 12.1, h: 0.7, fontSize: 18, bold: false, color: "333333", valign: "bottom"', 1)
out = out.replace("far margin −60% 대 −5%", "far 감소 60% 대 5% (약 12배)").replace("far −60% 대 −5%", "far 감소 60% 대 5% (약 12배)")
out = out.replace("S는 첫 교환에 고정.\", 6.5);", "S는 첫 교환에 고정. 시나리오 1,024개 × 대화 4편 = 4,096편.\", 6.5);")
out = out.replace('fig(s, P("p08_sublayer.png"), "pilot vs held-out sublayer sensitivity", { x: 0.6, y: 1.45, w: 6.6, h: 4.9 });', 'fig(s, P("p08w_sublayer.png"), "pilot vs held-out sublayer sensitivity", { x: 0.5, y: 1.4, w: 6.9, h: 4.9 });')
out = re.sub(r'fig\(s, P\("p05_models.png"\), "Delta placement across models and seeds", \{ x: 0.6, y: 1.4, w: 8.4, h: 5.0 \}\);\n  text\(s, \[.*?\], \{ x: 9.4, y: 1.8, w: 3.4, h: 4.4, fontSize: 15, color: "444444" \}\);', 'fig(s, P("p05w_models.png"), "Delta placement across models and seeds", { y: 1.4, h: 4.75 });\n  caption(s, "Δplacement > 0: far에서 margin을 더 많이 잃음. 보라: Map, 회색: 그 밖. 95% CI, 따옴표 포함 margin. seed 2는 새로 만든 256 시나리오, 예측을 실행 전에 기록했고 모두 충족.", 6.25);', out, flags=re.S)
out = out.replace("S는 첫 교환에 고정. 시나리오 1,024개 × 대화 4편 = 4,096편.", "S는 첫 교환에 고정. stale 없음 칸: 같은 숫자가 다른 이름표로 나옴.")
out = out.replace("질문 받겠습니다 · docs/LOG.md, docs/PAPER_DRAFT.md", "질문 받겠습니다 · 코드와 결과: github.com/JooKyung-Yuh/ece714-state-compression")
open("talk/build_deck2.js", "w").write(out)
print(len(main), "main,", len(backup), "backup")
md = ["# ECE714 발표 대본 (본편 19장)", "", "그래프 장은 축과 점의 뜻을 먼저 말하고 결론을 말한다. 각 장 첫 문장이 앞 장과 잇는 전환 문장이다.", ""]
for i, (sec, blk) in enumerate(main, 1):
    t = re.search(r'slide\("([^"]*)"', blk) or re.search(r'addText\("([^"]*)", \{ placeholder: "title"', blk)
    n = re.search(r'addNotes\((".*?")\);', blk, re.S) or re.search(r'slide\("[^"]*",\s*("(?:[^"\\]|\\.)*")\)', blk, re.S)
    md += [f"## {i}. {t.group(1)}  (약 {SECS_ORDER[i-1]}초)", "", json.loads(n.group(1)).split("\n\n[")[0], ""]
md += [f"합계 약 {sum(SECS_ORDER)}초 ({sum(SECS_ORDER)/60:.1f}분)", ""]
md += ["## 예상 질문과 답", ""] + [f"**Q. {q}**\n\nA. {a}\n" for q, a in QA]
open("talk/SCRIPT_v18.md", "w").write("\n".join(md))
