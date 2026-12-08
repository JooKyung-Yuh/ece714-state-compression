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
N["methods"] = "비교한 압축은 세 종류입니다. 왼쪽부터, transformer 블록을 통째로 빼는 layer pruning, 가중치 절반을 0으로 만드는 Wanda, 정밀도만 낮추는 4-bit quantization입니다. 어떤 블록을 뺄지는 두 방식으로 골랐습니다. BI는 기존 방법으로, 입력과 출력이 비슷한 블록을 고릅니다. Map은 이 연구에서 만든 것으로, 따로 떼어 둔 pilot 대화에서 블록을 하나씩 빼 보고 Δplacement가 가장 큰 블록을 고릅니다. 평가는 pilot과 겹치지 않는 16개 대화 유형에서 했습니다."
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
    ("왜 이런 손상이 생기나?", "모릅니다. 관찰된 것은 8B에서 Wanda를 attention에만 걸어도 far가 55% 줄고 MLP만으로는 그렇지 않다는 것까지이고, 이것도 사후 분석입니다. 어떤 head가 관련되는지는 다음 실험으로 남겨 두었습니다."),
]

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
end = '''{
  const s = pres.addSlide({ masterName: "TITLE", sectionTitle: section });
  s.addText("압축 모델은 perplexity로 안 보이게, 대화 앞쪽 값부터 잊는다", { placeholder: "title" });
  s.addText("Qwen3-8B: BI-1 far −60% vs near −30%, ΔNLL +0.02 · 다른 모델: 민감한 블록 제거 시 · 4-bit quantization: 없음\\n질문 받겠습니다 · docs/LOG.md, docs/PAPER_DRAFT.md", { placeholder: "body" });
  s.addNotes(NOTES_END);
}
'''.replace("NOTES_END", json.dumps(N["end"] + "\n\n[예상 질문]\n" + "\n".join(f"Q. {q}\nA. {a}" for q, a in QA), ensure_ascii=False))
main.append(("Conclusion", end))

backup_titles = ["실험 구성:", "Layer pruning의 위치 손상은", "압축 모델은 '가장 최근", "손상은 처음 1,000", "Pilot에서 만든", "다른 계열 Granite에서도"]
backup = [find(t) for t in backup_titles]
for k in blocks:
    if re.match(r"A\d\.", k):
        backup.append(blocks[k])

# robustness table: 4 columns, far column bold
rb = [i for i, (_, b) in enumerate(main) if "유형 단위 CI" in b][0]
b = main[rb][1]
a0 = b.index("  table(s, [")
a1 = b.index("fontSize: 15 });", a0) + len("fontSize: 15 });")
rows = [
    ["압축", "near 변화", "far 변화", "Δplacement [유형 단위 95% CI]"],
    ["8B BI-1", "−34%", "−66%", "+2.04 [0.87, 3.17]"],
    ["8B Map-2", "−16%", "−46%", "+3.12 [1.72, 4.66]"],
    ["8B Wanda 50%", "−20%", "−60%", "+4.22 [2.91, 5.66]"],
    ["8B AWQ / NF4", "+10% / +10%", "+2% / +16%", "+1.97 (near 상승) / −0.10"],
    ["14B Map-2", "−10%", "−59%", "+10.14 [6.91, 13.61]"],
    ["Granite Map-1", "−5%", "−89%", "+2.48 [1.95, 3.02]"],
]
js = "  {\n    const cell = (t, o = {}) => ({ text: t, options: Object.assign({ border: [{ type: \"none\" }, { type: \"none\" }, { pt: 0.5, color: RULE }, { type: \"none\" }] }, o) });\n"
js += "    const R = " + json.dumps(rows, ensure_ascii=False) + ";\n"
js += "    const hd = R[0].map((t) => cell(t, { bold: true, color: MUTE, border: [{ type: \"none\" }, { type: \"none\" }, { pt: 1.5, color: INK }, { type: \"none\" }] }));\n"
js += "    const bd = R.slice(1).map((r) => r.map((t, j) => cell(t, j === 2 ? { bold: true, color: RED } : j === 0 ? { bold: true } : {})));\n"
js += "    s.addTable([hd, ...bd], { x: 1.2, y: 1.55, w: 10.9, colW: [2.6, 1.9, 1.9, 4.5], fontFace: FONT, fontSize: 18, color: INK, margin: [0, 0.12, 0, 0.12], valign: \"middle\", rowH: 0.52 });\n  }"
b = b[:a0] + js + b[a1:]
b = re.sub(r'caption\(s, "값 토큰만 잰 margin.*?\);', 'caption(s, "값 토큰만 잰 margin (닫는 따옴표 제외), held-out (8B 1,024, 14B·Granite 256 scenarios). 빨간 열이 far. 전체 표는 백업. 무작위 4블록은 재측정 중.", 5.75);', b, flags=re.S)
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
open("talk/build_deck2.js", "w").write(out)
print(len(main), "main,", len(backup), "backup")
md = ["# ECE714 발표 대본 (15분, 본편 16장)", "", "그래프 장은 축과 점의 뜻을 먼저 말하고 결론을 말한다. 각 장 첫 문장이 앞 장과 잇는 전환 문장이다.", ""]
for i, (sec, blk) in enumerate(main, 1):
    t = re.search(r'slide\("([^"]*)"', blk) or re.search(r'addText\("([^"]*)", \{ placeholder: "title"', blk)
    n = re.search(r'addNotes\((".*?")\);', blk, re.S) or re.search(r'slide\("[^"]*",\s*("(?:[^"\\]|\\.)*")\)', blk, re.S)
    md += [f"## {i}. {t.group(1)}", "", json.loads(n.group(1)).split("\n\n[예상 질문]")[0], ""]
md += ["## 예상 질문과 답", ""] + [f"**Q. {q}**\n\nA. {a}\n" for q, a in QA]
open("talk/SCRIPT_v4.md", "w").write("\n".join(md))
