# START HERE: 이 프로젝트가 무엇이고 지금 어디까지 왔나

ECE714 차세대컴퓨팅특론 기말 프로젝트 (여주경). 발표는 2026-12-09 09:00 KST.
이 파일은 사전 지식이 없는 사람(또는 다른 LLM)이 이 폴더만 보고 상황을 이해하도록 쓴 안내서다.
여기 있는 숫자는 모두 `docs/LOG.md`(실험 일지)와 `results/*.json`에서 옮겼다. 새로 만든 숫자는 없다.

---

## 1. 한 문단 요약

LLM을 압축하면(층을 빼거나, 가중치를 0으로 만들거나, 4-bit로 줄이거나) 일반 능력 지표는 조금만 나빠진다.
우리가 물은 것은 이것이다: **압축된 모델은 대화 앞쪽(멀리)에 나온 값을 다시 써야 할 때만 골라서 더 많이 틀리는가?**
답은 "압축 방법에 따라 다르다"이다.
- **층 제거(layer pruning)**: 그렇다. 블록 1–2개만 빼도 멀리 있는 값에 대한 확신이 가까이 있는 값보다 훨씬 많이 줄어든다. Qwen 세 모델(Qwen3-8B, Qwen3-14B, Qwen2.5-7B)과 다른 계열 Granite-3.3-8B에서 나왔다.
- **Wanda 50%(unstructured pruning)**: Qwen3-8B에서는 강하게 그렇고, 다른 모델에서는 약하다.
- **4-bit quantization(AWQ, NF4)**: 그렇지 않다.
- 이 손상은 **일반 능력 손실(WikiText NLL)로 예측되지 않는다.** NLL이 똑같이 +0.02 오른 두 압축 중 하나는 먼 값 확신을 60% 잃고, 다른 하나는 5% 잃는다.

---

## 2. 무엇을 재는가: 예시 대화 하나로

```
user: Hi, I have a question about order 439840.        ← stale value S (예전 값)
user: Sorry, the order number is 489340.               ← valid value V (지금 써야 하는 값)
  … 다른 요청과 잡담 약 2,000 토큰 …
user: Please cancel that order.
정답 call: cancel_order(order_id="489340")
```

모델은 마지막 요청에 맞는 도구를 고르고, 인자에 V를 넣어야 한다.

### 2×2 설계 (cell 네 개)
같은 시나리오를 네 가지로 만든다. 대화 전체 길이(약 4,090 토큰)는 네 개가 같고, 두 가지만 바뀐다.

| cell 이름 | 코드 이름 | V의 위치 | 같은 슬롯의 예전 값 S |
|---|---|---|---|
| near | d0o0 | 호출 93–158 토큰 앞 (가까움) | 없음 |
| near + stale | d0o1 | 가까움 | 있음 |
| far | d1o0 | 호출 2,015–2,080 토큰 앞 (멂) | 없음 |
| far + stale | d1o1 | 멂 | 있음 |

- 코드 이름의 `d`는 distance(0 = near, 1 = far), `o`는 old value(0 = 없음, 1 = 있음).
- S가 없는 cell에서도 다른 슬롯의 비슷한 숫자(distractor)는 들어 있다. 그 cell에서는 distractor가 비교 대상이다.
- 길이를 고정했기 때문에 "긴 문맥이라 못한다"와 "값이 멀어서 못한다"가 섞이지 않는다. 이것이 기존 긴 대화 벤치마크와 다른 점이다.

### 데이터 나누기
| 용도 | 대화 유형(family) | 규모 |
|---|---|---|
| pilot: 어느 층을 뺄지 정하는 지도(map) 만들기 | 4개 | 64 시나리오 × 4 cell |
| calibration: BI 점수, Wanda 보정 입력 | 다른 4개 | 128 입력 |
| held-out: 평가 | 다른 16개 (주문 6, 파일 5, 여행 5) | 8B 1,024 시나리오, 다른 모델 256 |

pilot, calibration, held-out은 유형이 겹치지 않는다. 지도를 만든 데이터로 평가하지 않는다.

---

## 3. 지표 두 개와 비교 방법

1. **error rate**: 모델이 실제로 생성한 호출의 인자가 틀린 비율. 생성 형식이 우리 parser와 맞아야 하므로 Qwen 모델만 이 지표로 잰다.
2. **margin m**: 호출 앞부분(`cancel_order(order_id="`)을 강제로 넣고, 그 자리에서
   `m = log P(V | prefix) − log P(S | prefix)` 를 잰다. 값이 여러 토큰이면 로그 확률을 더한다.
   m > 0이면 V 쪽으로 기운 것이다. 맞고 틀림의 문턱 아래에서 확신이 줄어든 것까지 보이고, 생성 형식과 무관해서 다른 계열 모델(Granite, Hermes-2-Pro)도 잴 수 있다.

**Δplacement (핵심 비교 값)**
- drop(c) = 원본 margin − 압축 margin (cell c에서)
- Δplacement = ½[(drop(far) − drop(near)) + (drop(far+stale) − drop(near+stale))]
- 양수면 "먼 값에서 더 많이 잃었다". error rate로도 같은 식을 쓴다.
- **함정**: near margin이 오르기만 해도 Δplacement가 양수가 된다(AWQ가 그랬다: near +12%, far +5%인데 Δplacement +1.60). 그래서 모든 결과를 **near 변화율과 far 변화율**로 나눠서 함께 본다. near 변화율 = (압축 near 평균 margin − 원본 near 평균 margin) / 원본 near 평균 margin. near 평균은 near와 near+stale 두 cell의 평균.

**신뢰구간**: 시나리오 단위 bootstrap 2,000회(초기 주 결과는 10,000회), 대화 유형별 층화, 95% percentile.

**사전 등록 / 사후**: 실행 전에 예측과 성공 조건을 `docs/LOG.md`에 적어 둔 분석은 "사전 등록(pre-registered)", 결과를 보고 세운 분석은 "사후(post hoc)"로 구분했다. 틀린 예측도 지우지 않았다.

---

## 4. 압축 방법과 내부 이름 풀이

| 내부 이름 | 뜻 |
|---|---|
| orig | 압축 안 한 원본 |
| sim1, sim2, sim4, sim8 (= BI-1, BI-2, BI-4, BI-8) | **layer pruning**. Block Influence(BI, 입력과 출력의 cosine 유사도가 큰 블록 = 일을 적게 하는 것처럼 보이는 블록)로 고른 블록 k개 제거. 8B: sim1 = 블록 20, sim4 = 18·20·31·32 |
| map1, map2, map4 (= Map-1, Map-2) | **layer pruning**. pilot에서 블록을 하나씩 빼 보고 margin Δplacement(far 손실 − near 손실)가 큰 블록을 고른 "sensitivity map"으로 고른 블록. 8B: map1 = 10, map2 = 10·13. 14B: map1 = 17, map2 = 14·17 |
| hist1, hist2 | Qwen2.5-7B에서 같은 방식(지도)으로 고른 블록. hist1 = 4, hist2 = 4·12 |
| relmap1 | Granite에서 고른 블록(= 블록 1). 기준만 다름: 상대 변화율의 far − near |
| rr4, task4 | 초기의 "층 보호" 시도. rr4 = BI 하위 10개 중 pilot margin 손실이 작은 4개 제거(2·16·30·31). task4 = margin 손실이 가장 작은 4개 제거(7·8·9·30) |
| rand4_k | 무작위로 고른 4개 블록 제거(대조군) |
| lorp8 | 다른 논문(LoRP) 방식으로 고른 8개 블록 제거 |
| sim4_heal | sim4 뒤에 LoRA로 원본을 따라 하게 재학습(healing) |
| wanda30/50/60 | **Wanda** unstructured pruning. 가중치 크기 × 입력 크기 점수가 작은 30/50/60%를 0으로 만든다. `_attn`, `_mlp`는 그 부품에만 적용, `_early/_mid/_late`는 그 깊이 구간에만 적용 |
| mag50 | 가중치 크기만 보고 50%를 0으로 만드는 magnitude pruning |
| awq | AWQ 4-bit quantization (Qwen3-8B-AWQ 공개 체크포인트) |
| nf4 | bitsandbytes NF4 4-bit quantization |

---

## 5. 시간순으로 무엇을 했나 (왜, 결과, 판정)

날짜는 모두 2026년 12월, KST. 자세한 내용은 `docs/LOG.md`의 같은 날짜 항목.

### 1단계 (12/3): 제안서대로 첫 실험
- **E0 pilot**: 원본은 거의 안 틀림. sim8과 lorp8은 도구 호출 자체를 못 함(붕괴). sim4는 틀림이 많고 far에서 더 많음.
- **E1 주 결과 (사전 등록, 8B, 1,024 시나리오)**: sim4의 error Δplacement +0.243 [+0.222, +0.264]. AWQ는 0 근처(−0.003).
  → 판정: "층 4개 제거는 먼 값에서 더 틀린다"는 성립. AWQ는 아님.
- **E2 calibration**: 가까운 값 데이터로 BI를 계산해도, 먼 값 데이터로 계산해도 같은 블록 4개를 고름.
- **E3 블록 지도**: 블록을 하나씩 빼 보며 far 손실을 잼. 10, 13, 6, 5, 14, 17번이 큼. 이게 이후 "Map"의 출발점.
- **E5 closed loop**: 실제 도구 환경에서 여러 턴 대화. sim4는 한 시나리오의 네 cell을 모두 성공한 비율이 .448 (원본 .935), 성공 1건당 에너지는 오히려 큼(1,095 J vs 원본 837 J). 즉 층을 빼서 아낀 계산보다 실패로 잃는 게 큼.
- 다른 모델 첫 시도: Qwen2.5-7B와 Llama-3.1-8B에서는 BI 기준 결과가 재현되지 않았다. Llama는 원본부터 값을 잘 못 고름.

### 2단계 (12/4): "정말 위치 때문인가?" 반론 점검
- **설계 결함 발견**: 모든 cell에서 V가 S보다 뒤에 옴. 그래서 "그 슬롯의 가장 최근 숫자"라는 단순 규칙이 2×2를 전부 맞힘. → 이 규칙을 깨는 **recency probe**를 따로 만듦(다른 슬롯의 숫자를 요청 직전에 넣음).
- probe 정답률, near / far (8B, 전체 held-out 중 trv_checkin 유형 제외): 원본 near .911 / far .367, AWQ .726 / .257, Wanda 50% .729 / .106, sim4 .521 / .055. 압축 모델은 "가장 최근 숫자" 쪽으로 더 기운다.
- **일반 능력(NLL)**: 같은 NLL 증가에서도 위치 손상 크기가 다름. → 이후 핵심 주장 C.
- logit lens, 블록 복원 실험(사후).

### 3단계 (12/6–12/7): 지도의 예측력과 다른 압축
- **사전 등록 지도 블록**: 8B map1·map2, Qwen2.5 hist1·hist2, Qwen3-14B map1·map2. 1–2개 블록까지는 예측대로 far만 크게 무너짐. 4개(map4)는 모델 붕괴(예측 실패).
- **NF4 (사전 등록)**: 위치 손상 없음. far가 오히려 조금 좋아져 CI가 0 아래(예측 "0 포함"은 틀림).
- **선형 사상 검사**: 압축 margin을 원본 margin의 직선으로 맞춰도 far 쪽 잔차가 남음. **(2026-12-08 감사로 철회)** near가 오르는 rand4_3도 −4.7이 나와 손상과 near 상승을 가르지 못하고, c = 1이면 −Δplacement와 같다. 발표에서는 부록 A7 참고 그림으로만 둠.
- **거리 sweep**: V 위치를 8곳으로 옮겨 봄. 손실은 처음 약 1,000 토큰 안에서 생기고 그 뒤는 평평.
- **sublayer 실험 A1–A4**: 블록 안 attention과 MLP를 하나씩 끔. 8B에서 민감한 부품은 블록 5–20에 퍼져 있음(MLP 10·13·16, attention 17–20). pilot 지도와 held-out 결과의 순위 상관 0.89(R4, 사전 등록 지표 Δplacement 기준; 그림 축인 상대 far − near 기준은 0.92).
- **Wanda 분해 (A3, 8B)**: attention만 깎아도 far −55% (NLL +0.01).
- **Qwen3-14B (사전 등록)**: 지도 블록 손상이 오히려 큼(map2 far −58%). Wanda 손상은 작음.

### 4단계 (12/8 새벽–오전): Reviewer 2 라운드 (R1–R6, 모두 실행 전 예측 기록)
| 번호 | 반론 | 예측 | 결과 | 판정 |
|---|---|---|---|---|
| R1 | 8B에서만 Wanda가 강한 건 압축 강도 차이 아닌가 | NLL을 맞추면 14B·2.5도 Δplacement ≥ +2.0 | 14B +1.88, 2.5 +0.59 | 틀림 → "14B·2.5에선 약하다"로 씀 |
| R2 | calibration 데이터 탓 아닌가 | (a) 과제 대화로 보정 < +2.0 (b) 다른 UltraChat 표본 +4.13 ± 1.0 | (a) +2.74 (b) +4.92 | (a) 틀림 (b) 맞음. 단 Wanda는 one-shot 구현이고 보정 입력이 2,048토큰으로 잘려 (a)는 과제 대화 앞 절반만 씀 |
| R3 | 시나리오 우연 아닌가 | 새 seed 256 시나리오에서 부호 유지, 크기 50% 이상, 양자화 ≤ +0.02 | 6개 압축 모델 모두 충족 | 맞음 |
| R4 | pilot에서만 잰 것 아닌가 | held-out 순위 상관 ≥ 0.6, 지도 상위 > 대조 | 0.89, 모두 큼 | 맞음 |
| R5 | 왜 Wanda인가, 그냥 magnitude면? | magnitude 50%가 위치 손상 더 큼 | 모델 붕괴(NLL +1.80, near −91%) | 틀림(비교 불가) |
| R6 | 8B Map은 near 상승에 오염 | 블록 13 제거: far ≥ 40% 손실, 상대 far − near ≥ +0.20 | far −60%, +0.35 | 맞음 |

### 5단계 (12/8 낮): 원인 분석과 다른 계열
- **Wanda가 왜 8B에서만 강한가 (사후)**: 14B와 2.5에서 attention만 깎으면 위치 손상이 없음(Δplacement 각각 −0.44, −0.47). far 손상은 MLP 쪽. 8B만 attention이 far에 민감함. 왜 8B만 다른지는 **미해결**.
- **logit lens (사후)**: 세 Qwen 모두 중간층에서 lens margin이 음수인 구간이 있으나 위치와 폭이 다름. 무엇인지 **미해결**.
- **다른 계열**: Llama-3.1-8B, Hermes-3-Llama, Granite-3.3-8B, Hermes-2-Pro-Mistral-7B 모두 원본부터 실행 전 기준(near error ≤ 10%)을 통과 못 함. Llama 계열은 margin으로도 정답 선택률 40–65%라 과제 자체를 못 품. Granite와 Hermes-2-Pro는 margin으로는 정답을 고름(호출 형식만 안 맞음) → margin으로만 평가.
- **G1 (사전 등록, Granite)**: 지도로 고른 블록 1 제거 → near +1%, far −89%, Δplacement +2.33 [2.08, 2.60]. BI가 고른 블록 26은 효과 없음(+0.02). 예측 전부 충족.
- **Granite 앞쪽 블록 대조 (사전 등록)**: 블록 0은 전부 붕괴, 블록 2는 far −110%, 블록 3은 far −21%, 블록 4는 far −48%(예측 "40% 미만"은 틀림). → 블록 1이 특별한 게 아니라 Granite는 **앞쪽 블록 여러 개**가 먼 값에 민감하다. Qwen(블록 5–20)보다 훨씬 앞쪽.

### 6단계 (12/8 오후–저녁): 발표 준비
- 논문 스타일 그림(matplotlib, 95% CI), 영어 용어로 정리한 슬라이드 30장(본편 22 + 부록 8), 대본, LaTeX 수식.

---

## 6. 지금 주장하는 것 (발표 결론)

- **RQ1. 압축은 먼 값을 먼저 잊게 하는가?** Qwen3-8B에서 layer pruning과 Wanda는 그렇다. 다른 모델에서는 Map으로 고른 블록을 뺄 때 나타나고 BI 블록으로는 거의 없다. 8B BI-1: near −30%, far −60%. far+stale error rate 9.7% → 39%.
- **RQ2. 일반 능력 손실로 설명되는가?** 아니다. NLL이 둘 다 +0.02인 BI-1과 Wanda 30%가 far −60% 대 −5%.
- **RQ3. 무엇이 손상을 정하나?** 4-bit quantization에는 없다. layer pruning에서는 pilot 지도로 관련 블록을 예측할 수 있다(held-out 순위 상관 0.89, Granite 블록 1 far −89%; 단 Granite 블록 1 제거는 NLL +0.42로 일반 손실도 크다).
- 실무 함의: 에이전트용 압축 모델은 perplexity와 함께 "먼 위치의 값을 다시 쓰는" 평가를 따로 해야 한다.

## 7. 정정하거나 철회한 주장 (발표 준비 중)
| 처음 주장 | 바로잡은 내용 | 이유 |
|---|---|---|
| 8B에서도 Map이 BI보다 낫다 | 14B·2.5에서만 | BI가 고른 블록 20이 far 손실 3위, 블록 13 제거(R6)와 비슷 |
| Wanda 위치 손상은 세 모델 공통 | 8B에서만 강하다 | NLL을 맞춘 14B·2.5에서 약함(R1 틀림) |
| 원본 lens의 22–28층 현상 | 중간층 음수 구간은 세 모델 공통, 위치는 다름 | 14B·2.5 lens 비교 |
| AWQ도 위치 손상(+1.60) | 손상 아님 | near 상승(+12%)이 대부분 |
| 18·20번 attention이 담당 | 블록 5–20에 퍼져 있고, 지도로 예측 가능 | 무작위 대조 16 MLP가 예측을 넘음 |
| Granite 블록 1이 핵심 | 앞쪽 블록 1·2·4가 각각 far를 지움 | 블록 대조(G1c) |

## 8. 한계와 열린 질문
- error rate 판정은 Qwen 계열뿐. Granite·Hermes-2-Pro는 margin만, Llama 계열은 원본이 과제를 못 푼다.
- 데이터는 합성 고객지원 대화, 숫자 slot 한 형식뿐.
- 2×2에서 V가 항상 S보다 뒤에 있어 "가장 최근 숫자" 규칙으로 풀린다. recency probe로 일부 보완했을 뿐이다.
- 왜 8B의 attention만 Wanda에 far-민감한지 미해결. lens 음수 구간이 무엇인지 미해결.
- 거리 그림은 평균만 있고 CI가 없다(margin 파일에 레코드별 거리가 없음).
- Granite NLL 일부는 results JSON이 없고 `docs/LOG.md` 값이다.

---

## 9. 폴더 안내

| 경로 | 내용 |
|---|---|
| `START_HERE.md` | 이 파일 |
| `docs/LOG.md` | **실험 일지 원본.** 날짜순, 사전 등록과 사후 구분, 틀린 예측 포함. 가장 정확한 기록 |
| `docs/RESULTS.md` | 결과 표 정리 (12/8 아침판. Granite G1과 원인 분석은 LOG 끝부분에만 있음) |
| `docs/PAPER_DRAFT.md` | 논문 초안 (12/8 새벽판) |
| `docs/REVIEW2.md` | Reviewer 2 반론 목록과 대응 |
| `sc/` | 핵심 라이브러리: 대화 생성(`generator.py`), 도구 정의(`domains.py`), 채점(`judge.py`), 통계(`stats.py`), 모델별 호출 형식(`formats.py`), closed loop(`env.py`, `loop.py`) |
| `scripts/` | 실행 스크립트: 생성, 압축(`prune.py`, `wanda.py`, `quant_nf4.py`, `score_layers.py`), 평가(`run_nextcmd.py`, `run_margin.py`), 분석(`margin_contrast.py`, `linear_map.py`, `logit_lens.py`, `sublayer_sweep.py` 등), 그림(`figures.py`) |
| `results/*.json` | 분석 결과 요약 (bootstrap CI 포함) |
| `figs/` | 12/7까지의 결과 그림(f1–f13) |
| `talk/` | 발표 자료: `ece714_talk.pptx`, `ece714_talk_preview.pdf`, 대본 `SCRIPT.md`, 그림 생성 `paper_figs.py`·`concepts.py`·`equations.py`, 덱 생성 `build_deck.js` |
| `tests/` | 채점기 테스트 |
| `data_margins/` (zip에만) | 시나리오별 margin 원자료(jsonl). 한 줄 = 한 시나리오의 한 cell. `lp_new` = log P(V), `lp_old` = log P(S 또는 distractor), `margin` = 둘의 차. 서버 전체 원자료의 일부를 로컬로 복사한 것 |
| `proposal/` (zip에만) | 연구 제안서 v3.1 (영문, 국문) |

**포함하지 않은 것**: 모델 가중치, 서버 전체 로그와 생성 원문. 서버 경로는 `/home/work/JooKyung/ece714_sc` (models, data, runs, logs).

## 10. 코드는 어디 있나 (GitHub)
비공개 GitHub 저장소 `JooKyung-Yuh/ece714-state-compression`에 있다. 실험은 연구실 GPU 서버(bai-ada, bai-a6000)에서 돌렸고, 코드는 이 저장소에서 관리했다.
12/7 21:13 이후의 커밋(분석, 문서, 발표 자료)은 로컬에만 있고 아직 push하지 않았다.

## 11. 다른 LLM에게 물을 때
이 폴더(또는 zip)를 올리고 예를 들어 이렇게 물으면 된다.
- "START_HERE.md를 먼저 읽고, 이 연구의 핵심 주장 세 개가 근거로 충분히 뒷받침되는지 평가해 줘. 근거는 docs/LOG.md에서 찾아 줘."
- "발표에서 심사위원이 물을 가장 날카로운 질문 5개와, 이 폴더 안의 결과로 할 수 있는 답을 정리해 줘."
- "왜 Wanda 50%가 Qwen3-8B에서만 attention 쪽 far 손상을 일으키는지, 가능한 설명과 확인 실험을 제안해 줘."
