# Analysis: cheapest route to a verified result, per kind of work

Cost is the cost Claude Code reports at API rates, used as a stand-in for plan usage. Each model is shown at its own cheapest effort level.


## Routine coding (single functions and classes)

Pooled from: coding, coding_hard. Verified by: run the tests.

| model | best effort | succeeded | rate | cost per success |
|---|---|---:|---:|---:|
| haiku-5-5 | low | 20/20 | 100% | $0.0006 |
| sonnet-5-5 | low | 20/20 | 100% | $0.0042 |
| sonnet-5 | high | 20/20 | 100% | $0.0081 |
| opus-5-5 | low | 20/20 | 100% | $0.0083 |
| sonnet-4-6 | low | 19/20 | 95% | $0.0102 |
| opus-4-6 | low | 20/20 | 100% | $0.0134 |
| opus-4-8 | medium | 20/20 | 100% | $0.0160 |
| opus-4-7 | low | 20/20 | 100% | $0.0161 |
| opus-5 | low | 20/20 | 100% | $0.0170 |
| fable-5-1 | low | 20/20 | 100% | $0.0218 |
| haiku-4-5 | high | 20/20 | 100% | $0.0236 |
| fable-5-2 | low | 20/20 | 100% | $0.0253 |
| fable-5 | low | 20/20 | 100% | $0.0364 |

First rung: **claude-haiku-5-5 at low** (20/20 succeeded, $0.0006 per success). Strong rung: **claude-haiku-5-5 at low** (20/20 succeeded, $0.0006 per success).

## Multi-file build from a clear spec

Pooled from: build_shell. Verified by: run the tests.

| model | best effort | succeeded | rate | cost per success |
|---|---|---:|---:|---:|
| haiku-5-5 | low | 2/2 | 100% | $0.0146 |
| sonnet-5-5 | medium | 2/2 | 100% | $0.1641 |
| haiku-4-5 | low | 2/2 | 100% | $0.2542 |
| sonnet-4-6 | low | 2/2 | 100% | $0.2608 |
| sonnet-5 | low | 2/2 | 100% | $0.2775 |
| opus-5-5 | low | 2/2 | 100% | $0.3039 |
| opus-4-6 | low | 2/2 | 100% | $0.3535 |
| opus-5 | low | 2/2 | 100% | $0.4338 |
| opus-4-8 | low | 2/2 | 100% | $0.4556 |
| opus-4-7 | low | 2/2 | 100% | $0.5231 |
| fable-5 | low | 2/2 | 100% | $0.7052 |
| fable-5-1 | high | 2/2 | 100% | $0.9268 |
| fable-5-2 | low | 2/2 | 100% | $1.2517 |

First rung: **claude-haiku-5-5 at low** (2/2 succeeded, $0.0146 per success). Strong rung: **claude-haiku-5-5 at low** (2/2 succeeded, $0.0146 per success).

## Complex build or multi-system integration

Pooled from: integration, sql_engine. Verified by: run the tests.

| model | best effort | succeeded | rate | cost per success |
|---|---|---:|---:|---:|
| haiku-5-5 | low | 86/86 | 100% | $0.0107 |
| sonnet-5-5 | low | 86/86 | 100% | $0.0112 |
| sonnet-5 | low | 75/86 | 87% | $0.0156 |
| sonnet-4-6 | low | 85/86 | 99% | $0.0179 |
| opus-4-6 | low | 83/86 | 97% | $0.0186 |
| opus-5-5 | low | 86/86 | 100% | $0.0210 |
| haiku-4-5 | low | 70/86 | 81% | $0.0228 |
| opus-4-7 | low | 86/86 | 100% | $0.0253 |
| opus-4-8 | low | 86/86 | 100% | $0.0255 |
| opus-5 | low | 86/86 | 100% | $0.0378 |
| fable-5 | low | 86/86 | 100% | $0.0519 |
| fable-5-1 | low | 86/86 | 100% | $0.0568 |
| fable-5-2 | low | 86/86 | 100% | $0.1455 |

First rung: **claude-haiku-5-5 at low** (86/86 succeeded, $0.0107 per success). Strong rung: **claude-haiku-5-5 at low** (86/86 succeeded, $0.0107 per success).

## Architecture design and design review

Pooled from: architecture. Verified by: review against a checklist.

| model | best effort | overall /10 | follows brief /10 | professional quality | cost per piece |
|---|---|---:|---:|---:|---:|
| fable-5 | low | 7.0 | 7.2 | 2/4 | $0.1371 |
| haiku-5-5 | low | 6.8 | 7.4 | 2/4 | $0.0022 |
| opus-4-7 | medium | 6.8 | 6.9 | 2/4 | $0.0568 |
| fable-5-2 | medium | 6.8 | 8.2 | 1/4 | $0.1476 |
| opus-4-8 | medium | 6.5 | 6.8 | 2/4 | $0.0558 |
| fable-5-1 | medium | 6.5 | 7.1 | 2/4 | $0.1085 |
| sonnet-5-5 | low | 6.2 | 8.0 | 1/4 | $0.0313 |
| opus-5-5 | medium | 6.0 | 8.0 | 0/4 | $0.0634 |
| opus-5 | medium | 5.9 | 6.9 | 0/4 | $0.0640 |
| opus-4-6 | low | 5.6 | 5.8 | 1/4 | $0.0373 |
| sonnet-5 | low | 5.5 | 5.9 | 0/4 | $0.0238 |
| sonnet-4-6 | low | 4.6 | 4.0 | 0/4 | $0.0278 |
| haiku-4-5 | low | 3.9 | 3.4 | 0/4 | $0.0156 |

First rung: **claude-haiku-5-5 at low** (panel score 6.8/10 overall, 7.4 for following the brief, 2/4 at professional quality, $0.0022 per piece). Strong rung: **claude-fable-5 at low** (panel score 7.0/10 overall, 7.2 for following the brief, 2/4 at professional quality, $0.1371 per piece).

## Reasoning and calculation

Pooled from: reasoning. Verified by: check the answer.

| model | best effort | succeeded | rate | cost per success |
|---|---|---:|---:|---:|
| haiku-5-5 | low | 7/7 | 100% | $0.0005 |
| sonnet-5-5 | low | 7/7 | 100% | $0.0039 |
| opus-5-5 | low | 7/7 | 100% | $0.0084 |
| sonnet-5 | low | 7/7 | 100% | $0.0106 |
| opus-4-6 | low | 7/7 | 100% | $0.0129 |
| sonnet-4-6 | low | 7/7 | 100% | $0.0137 |
| haiku-4-5 | high | 7/7 | 100% | $0.0138 |
| opus-4-7 | low | 7/7 | 100% | $0.0145 |
| fable-5-2 | low | 7/7 | 100% | $0.0162 |
| opus-5 | low | 7/7 | 100% | $0.0216 |
| fable-5-1 | high | 7/7 | 100% | $0.0219 |
| opus-4-8 | low | 7/7 | 100% | $0.0219 |
| fable-5 | low | 7/7 | 100% | $0.0402 |

First rung: **claude-haiku-5-5 at low** (7/7 succeeded, $0.0005 per success). Strong rung: **claude-haiku-5-5 at low** (7/7 succeeded, $0.0005 per success).

## Research with web search

Pooled from: research. Verified by: check the sources.

| model | best effort | succeeded | rate | cost per success |
|---|---|---:|---:|---:|
| haiku-4-5 | low | 3/3 | 100% | $0.0063 |
| haiku-5-5 | low | 3/3 | 100% | $0.0216 |
| sonnet-5-5 | low | 3/3 | 100% | $0.0707 |
| sonnet-5 | low | 3/3 | 100% | $0.0958 |
| sonnet-4-6 | low | 3/3 | 100% | $0.1075 |
| opus-4-6 | low | 3/3 | 100% | $0.1242 |
| opus-5-5 | low | 3/3 | 100% | $0.1331 |
| opus-4-8 | low | 3/3 | 100% | $0.2100 |
| opus-4-7 | low | 3/3 | 100% | $0.2150 |
| opus-5 | low | 3/3 | 100% | $0.2477 |
| fable-5-1 | low | 3/3 | 100% | $0.3853 |
| fable-5 | low | 3/3 | 100% | $0.3894 |
| fable-5-2 | low | 3/3 | 100% | $0.4312 |

First rung: **claude-haiku-4-5 at low** (3/3 succeeded, $0.0063 per success). Strong rung: **claude-haiku-4-5 at low** (3/3 succeeded, $0.0063 per success).

## Technical writing

Pooled from: quality. Verified by: review.

| model | best effort | overall /10 | follows brief /10 | professional quality | cost per piece |
|---|---|---:|---:|---:|---:|
| haiku-5-5 | high | 8.0 | 8.2 | 2/2 | $0.0007 |
| sonnet-5 | low | 7.8 | 8.2 | 1/2 | $0.0145 |
| opus-4-8 | high | 7.8 | 8.0 | 1/2 | $0.0315 |
| fable-5-2 | low | 7.8 | 8.0 | 2/2 | $0.0340 |
| sonnet-5-5 | low | 7.5 | 7.5 | 1/2 | $0.0088 |
| opus-5 | low | 7.5 | 7.8 | 1/2 | $0.0320 |
| opus-5-5 | low | 7.5 | 8.5 | 2/2 | $0.0166 |
| fable-5 | medium | 7.2 | 7.8 | 1/2 | $0.0655 |
| fable-5-1 | low | 7.2 | 7.2 | 1/2 | $0.0411 |
| sonnet-4-6 | low | 6.8 | 6.2 | 0/2 | $0.0163 |
| opus-4-6 | low | 6.8 | 6.5 | 0/2 | $0.0195 |
| opus-4-7 | high | 6.5 | 5.8 | 0/2 | $0.0261 |
| haiku-4-5 | low | 6.0 | 5.5 | 0/2 | $0.0036 |

First rung: **claude-haiku-5-5 at high** (panel score 8.0/10 overall, 8.2 for following the brief, 2/2 at professional quality, $0.0007 per piece). Strong rung: **claude-haiku-5-5 at high** (panel score 8.0/10 overall, 8.2 for following the brief, 2/2 at professional quality, $0.0007 per piece).

## Fiction scenes and short stories

Pooled from: story_writing. Verified by: prose review against the quality bar.

| model | best effort | overall /10 | follows brief /10 | professional quality | cost per piece |
|---|---|---:|---:|---:|---:|
| fable-5-2 | high | 7.3 | 9.0 | 0/6 | $0.1848 |
| opus-5 | high | 7.0 | 7.2 | 0/6 | $0.0350 |
| sonnet-5-5 | high | 6.8 | 8.7 | 1/6 | $0.0267 |
| opus-5-5 | low | 6.8 | 8.0 | 0/6 | $0.0267 |
| fable-5-1 | high | 6.8 | 7.7 | 0/6 | $0.1146 |
| fable-5 | low | 6.7 | 8.8 | 0/6 | $0.0666 |
| haiku-5-5 | high | 6.5 | 8.0 | 0/6 | $0.0028 |
| opus-4-7 | high | 6.5 | 8.2 | 0/6 | $0.0363 |
| opus-4-8 | high | 6.4 | 8.3 | 0/6 | $0.0374 |
| opus-4-6 | high | 5.9 | 6.8 | 0/6 | $0.0480 |
| sonnet-4-6 | high | 5.8 | 7.8 | 0/6 | $0.0728 |
| sonnet-5 | medium | 5.8 | 7.0 | 0/6 | $0.0141 |
| haiku-4-5 | low | 4.4 | 6.5 | 0/6 | $0.0263 |

First rung: **claude-opus-5-5 at low** (panel score 6.8/10 overall, 8.0 for following the brief, 0/6 at professional quality, $0.0267 per piece). Strong rung: **claude-fable-5-2 at high** (panel score 7.3/10 overall, 9.0 for following the brief, 0/6 at professional quality, $0.1848 per piece).

## Roleplay replies

Pooled from: roleplay. Verified by: prose review against the quality bar.

| model | best effort | overall /10 | follows brief /10 | professional quality | cost per piece |
|---|---|---:|---:|---:|---:|
| opus-5-5 | high | 7.7 | 8.5 | 3/6 | $0.0160 |
| fable-5-2 | low | 7.7 | 8.2 | 0/6 | $0.0321 |
| fable-5-1 | medium | 7.3 | 7.8 | 0/6 | $0.0201 |
| opus-5 | low | 7.2 | 6.9 | 0/6 | $0.0200 |
| opus-4-7 | low | 7.2 | 7.4 | 0/6 | $0.0206 |
| fable-5 | low | 6.8 | 6.9 | 1/6 | $0.0409 |
| sonnet-4-6 | medium | 6.8 | 7.0 | 0/6 | $0.0088 |
| opus-4-6 | low | 6.8 | 7.3 | 0/6 | $0.0125 |
| opus-4-8 | high | 6.6 | 6.8 | 0/6 | $0.0173 |
| sonnet-5 | high | 6.5 | 6.7 | 1/6 | $0.0078 |
| haiku-5-5 | high | 6.2 | 6.6 | 0/6 | $0.0009 |
| sonnet-5-5 | low | 6.2 | 6.0 | 0/6 | $0.0061 |
| haiku-4-5 | low | 5.5 | 6.0 | 0/6 | $0.0217 |

First rung: **claude-opus-5-5 at high** (panel score 7.7/10 overall, 8.5 for following the brief, 3/6 at professional quality, $0.0160 per piece). Strong rung: **claude-opus-5-5 at high** (panel score 7.7/10 overall, 8.5 for following the brief, 3/6 at professional quality, $0.0160 per piece).

## Long-running fiction (chapters in an ongoing story)

Pooled from: long_fiction, long_context_writing. Verified by: continuity and prose review.

| model | best effort | overall /10 | follows brief /10 | professional quality | cost per piece |
|---|---|---:|---:|---:|---:|
| fable-5-2 | medium | 7.2 | 8.4 | 0/4 | $0.3604 |
| fable-5 | low | 7.1 | 7.5 | 0/4 | $1.3004 |
| opus-5 | low | 7.0 | 7.4 | 0/4 | $0.6478 |
| opus-5-5 | high | 7.0 | 7.8 | 0/4 | $0.2080 |
| fable-5-1 | medium | 7.0 | 7.4 | 0/4 | $0.3559 |
| sonnet-5-5 | high | 6.8 | 6.5 | 0/4 | $0.1426 |
| opus-4-7 | low | 6.6 | 7.2 | 0/4 | $0.6809 |
| opus-4-8 | high | 6.5 | 7.0 | 0/4 | $0.6908 |
| opus-4-6 | high | 6.1 | 6.8 | 0/4 | $0.5017 |
| sonnet-4-6 | low | 5.9 | 5.6 | 0/4 | $0.3151 |
| sonnet-5 | high | 5.9 | 6.4 | 0/4 | $0.3013 |
| haiku-5-5 | medium | 5.8 | 5.4 | 0/4 | $0.0563 |
| haiku-4-5 | high | 4.5 | 4.8 | 0/4 | $0.1732 |

First rung: **claude-opus-5-5 at high** (panel score 7.0/10 overall, 7.8 for following the brief, 0/4 at professional quality, $0.2080 per piece). Strong rung: **claude-fable-5-2 at medium** (panel score 7.2/10 overall, 8.4 for following the brief, 0/4 at professional quality, $0.3604 per piece).

## Recalling facts from a long story

Pooled from: story_reading, long_context. Verified by: check the answer.

| model | best effort | succeeded | rate | cost per success |
|---|---|---:|---:|---:|
| haiku-5-5 | high | 16/16 | 100% | $0.0070 |
| sonnet-5-5 | high | 15/16 | 94% | $0.0096 |
| fable-5-2 | high | 16/16 | 100% | $0.0160 |
| opus-5-5 | high | 16/16 | 100% | $0.0178 |
| fable-5-1 | high | 16/16 | 100% | $0.0222 |
| haiku-4-5 | low | 16/16 | 100% | $0.0267 |
| sonnet-5 | low | 15/16 | 94% | $0.0621 |
| sonnet-4-6 | low | 16/16 | 100% | $0.0656 |
| opus-4-6 | low | 16/16 | 100% | $0.1012 |
| opus-4-8 | low | 16/16 | 100% | $0.1350 |
| opus-5 | low | 16/16 | 100% | $0.1350 |
| opus-4-7 | low | 16/16 | 100% | $0.1421 |
| fable-5 | low | 16/16 | 100% | $0.2638 |

First rung: **claude-haiku-5-5 at high** (16/16 succeeded, $0.0070 per success). Strong rung: **claude-haiku-5-5 at high** (16/16 succeeded, $0.0070 per success).
