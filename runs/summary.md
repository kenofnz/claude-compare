# Claude model comparison: accuracy, tokens and efficiency by effort level

Output tokens include thinking. Cost is what Claude Code reports at API list rates. Judged scores are panel means that leave out a judge scoring itself.


## Effort: low


### build (objective)

| model | correct | 95% range | output tok per correct | cost per correct | output tok per attempt | design doc /10 | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 2/2 (100%) | 34-100% | 18,435 | $0.1445 | 18,435 | n/a | 0 |
| claude-haiku-5-5 | 2/2 (100%) | 34-100% | 9,874 | $0.0080 | 9,874 | n/a | 0 |
| claude-sonnet-4-6 | 2/2 (100%) | 34-100% | 12,143 | $0.2896 | 12,143 | n/a | 0 |
| claude-sonnet-5 | 2/2 (100%) | 34-100% | 7,868 | $0.1334 | 7,868 | n/a | 0 |
| claude-sonnet-5-5 | 2/2 (100%) | 34-100% | 7,303 | $0.1159 | 7,303 | n/a | 0 |
| claude-opus-4-6 | 2/2 (100%) | 34-100% | 3,017 | $0.1662 | 3,017 | n/a | 0 |
| claude-opus-4-7 | 2/2 (100%) | 34-100% | 7,500 | $0.3084 | 7,500 | n/a | 0 |
| claude-opus-4-8 | 2/2 (100%) | 34-100% | 7,551 | $0.3092 | 7,551 | n/a | 0 |
| claude-opus-5 | 2/2 (100%) | 34-100% | 4,851 | $0.2109 | 4,851 | n/a | 0 |
| claude-opus-5-5 | 2/2 (100%) | 34-100% | 3,850 | $0.1286 | 3,850 | n/a | 0 |
| claude-fable-5 | 2/2 (100%) | 34-100% | 3,587 | $0.3304 | 3,587 | n/a | 0 |
| claude-fable-5-1 | 2/2 (100%) | 34-100% | 4,902 | $0.4026 | 4,902 | n/a | 0 |
| claude-fable-5-2 | 2/2 (100%) | 34-100% | 10,532 | $0.6322 | 10,532 | n/a | 0 |

### build_shell (objective)

| model | correct | 95% range | output tok per correct | cost per correct | output tok per attempt | design doc /10 | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 2/2 (100%) | 34-100% | 26,198 | $0.2542 | 26,198 | n/a | 0 |
| claude-haiku-5-5 | 2/2 (100%) | 34-100% | 17,038 | $0.0146 | 17,038 | n/a | 0 |
| claude-sonnet-4-6 | 2/2 (100%) | 34-100% | 7,858 | $0.2608 | 7,858 | n/a | 0 |
| claude-sonnet-5 | 2/2 (100%) | 34-100% | 12,648 | $0.2775 | 12,648 | n/a | 0 |
| claude-sonnet-5-5 | 2/2 (100%) | 34-100% | 9,134 | $0.1654 | 9,134 | n/a | 0 |
| claude-opus-4-6 | 2/2 (100%) | 34-100% | 5,936 | $0.3535 | 5,936 | n/a | 0 |
| claude-opus-4-7 | 2/2 (100%) | 34-100% | 8,845 | $0.5231 | 8,845 | n/a | 0 |
| claude-opus-4-8 | 2/2 (100%) | 34-100% | 9,356 | $0.4556 | 9,356 | n/a | 0 |
| claude-opus-5 | 2/2 (100%) | 34-100% | 8,864 | $0.4338 | 8,864 | n/a | 0 |
| claude-opus-5-5 | 2/2 (100%) | 34-100% | 8,444 | $0.3039 | 8,444 | n/a | 0 |
| claude-fable-5 | 2/2 (100%) | 34-100% | 6,700 | $0.7052 | 6,700 | n/a | 0 |
| claude-fable-5-1 | 2/2 (100%) | 34-100% | 11,863 | $1.0076 | 11,863 | n/a | 0 |
| claude-fable-5-2 | 2/2 (100%) | 34-100% | 19,768 | $1.2517 | 19,768 | n/a | 0 |

### coding (objective)

| model | correct | 95% range | output tok per correct | cost per correct | output tok per attempt | design doc /10 | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 5/5 (100%) | 57-100% | 2,763 | $0.0146 | 2,763 | n/a | 0 |
| claude-haiku-5-5 | 5/5 (100%) | 57-100% | 539 | $0.0006 | 539 | n/a | 0 |
| claude-sonnet-4-6 | 4/5 (80%) | 38-96% | 401 | $0.0175 | 321 | n/a | 0 |
| claude-sonnet-5 | 5/5 (100%) | 57-100% | 361 | $0.0119 | 361 | n/a | 0 |
| claude-sonnet-5-5 | 5/5 (100%) | 57-100% | 382 | $0.0059 | 382 | n/a | 0 |
| claude-opus-4-6 | 5/5 (100%) | 57-100% | 209 | $0.0129 | 209 | n/a | 0 |
| claude-opus-4-7 | 5/5 (100%) | 57-100% | 258 | $0.0167 | 258 | n/a | 0 |
| claude-opus-4-8 | 5/5 (100%) | 57-100% | 338 | $0.0249 | 338 | n/a | 0 |
| claude-opus-5 | 5/5 (100%) | 57-100% | 395 | $0.0263 | 395 | n/a | 0 |
| claude-opus-5-5 | 5/5 (100%) | 57-100% | 379 | $0.0114 | 379 | n/a | 0 |
| claude-fable-5 | 5/5 (100%) | 57-100% | 284 | $0.0467 | 284 | n/a | 0 |
| claude-fable-5-1 | 5/5 (100%) | 57-100% | 354 | $0.0269 | 354 | n/a | 0 |
| claude-fable-5-2 | 5/5 (100%) | 57-100% | 475 | $0.0261 | 475 | n/a | 0 |

### coding_hard (objective)

| model | correct | 95% range | output tok per correct | cost per correct | output tok per attempt | design doc /10 | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 15/15 (100%) | 80-100% | 5,557 | $0.0288 | 5,557 | n/a | 0 |
| claude-haiku-5-5 | 15/15 (100%) | 80-100% | 645 | $0.0007 | 645 | n/a | 0 |
| claude-sonnet-4-6 | 15/15 (100%) | 80-100% | 274 | $0.0083 | 274 | n/a | 0 |
| claude-sonnet-5 | 13/15 (87%) | 62-96% | 289 | $0.0084 | 251 | n/a | 0 |
| claude-sonnet-5-5 | 15/15 (100%) | 80-100% | 258 | $0.0036 | 258 | n/a | 0 |
| claude-opus-4-6 | 15/15 (100%) | 80-100% | 229 | $0.0135 | 229 | n/a | 0 |
| claude-opus-4-7 | 15/15 (100%) | 80-100% | 238 | $0.0158 | 238 | n/a | 0 |
| claude-opus-4-8 | 15/15 (100%) | 80-100% | 236 | $0.0133 | 236 | n/a | 0 |
| claude-opus-5 | 15/15 (100%) | 80-100% | 305 | $0.0140 | 305 | n/a | 0 |
| claude-opus-5-5 | 15/15 (100%) | 80-100% | 271 | $0.0073 | 271 | n/a | 0 |
| claude-fable-5 | 15/15 (100%) | 80-100% | 245 | $0.0330 | 245 | n/a | 0 |
| claude-fable-5-1 | 15/15 (100%) | 80-100% | 284 | $0.0200 | 284 | n/a | 0 |
| claude-fable-5-2 | 15/15 (100%) | 80-100% | 480 | $0.0250 | 480 | n/a | 0 |

### integration (objective)

| model | correct | 95% range | output tok per correct | cost per correct | output tok per attempt | design doc /10 | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 14/18 (78%) | 55-91% | 2,600 | $0.0322 | 36,395 | 4.7 | 0 |
| claude-haiku-5-5 | 18/18 (100%) | 82-100% | 2,960 | $0.0026 | 53,283 | 8.3 | 0 |
| claude-sonnet-4-6 | 18/18 (100%) | 82-100% | 604 | $0.0211 | 10,870 | 6.0 | 0 |
| claude-sonnet-5 | 18/18 (100%) | 82-100% | 837 | $0.0188 | 15,067 | 6.3 | 0 |
| claude-sonnet-5-5 | 72/72 (100%) | 95-100% | 733 | $0.0131 | 13,189 | 7.9 | 0 |
| claude-opus-4-6 | 16/18 (89%) | 67-97% | 446 | $0.0256 | 7,138 | 6.0 | 0 |
| claude-opus-4-7 | 18/18 (100%) | 82-100% | 650 | $0.0375 | 11,700 | 6.3 | 0 |
| claude-opus-4-8 | 18/18 (100%) | 82-100% | 948 | $0.0466 | 17,059 | 7.3 | 0 |
| claude-opus-5 | 18/18 (100%) | 82-100% | 627 | $0.0339 | 11,292 | 7.0 | 0 |
| claude-opus-5-5 | 18/18 (100%) | 82-100% | 649 | $0.0234 | 11,690 | 8.0 | 0 |
| claude-fable-5 | 18/18 (100%) | 82-100% | 616 | $0.0646 | 11,089 | 7.7 | 0 |
| claude-fable-5-1 | 18/18 (100%) | 82-100% | 1,089 | $0.0955 | 19,607 | 8.3 | 0 |
| claude-fable-5-2 | 18/18 (100%) | 82-100% | 1,088 | $0.0730 | 19,582 | 8.0 | 0 |

### long_context (objective)

| model | correct | 95% range | output tok per correct | cost per correct | output tok per attempt | design doc /10 | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 10/10 (100%) | 72-100% | 416 | $0.0402 | 4,159 | n/a | 0 |
| claude-haiku-5-5 | 10/10 (100%) | 72-100% | 103 | $0.0200 | 1,032 | n/a | 0 |
| claude-sonnet-4-6 | 10/10 (100%) | 72-100% | 24 | $0.0967 | 245 | n/a | 0 |
| claude-sonnet-5 | 9/10 (90%) | 60-98% | 19 | $0.0951 | 171 | n/a | 0 |
| claude-sonnet-5-5 | 10/10 (100%) | 72-100% | 17 | $0.0948 | 172 | n/a | 0 |
| claude-opus-4-6 | 10/10 (100%) | 72-100% | 10 | $0.1545 | 103 | n/a | 0 |
| claude-opus-4-7 | 10/10 (100%) | 72-100% | 14 | $0.2092 | 140 | n/a | 0 |
| claude-opus-4-8 | 10/10 (100%) | 72-100% | 14 | $0.1995 | 142 | n/a | 0 |
| claude-opus-5 | 10/10 (100%) | 72-100% | 14 | $0.1995 | 142 | n/a | 0 |
| claude-opus-5-5 | 10/10 (100%) | 72-100% | 14 | $0.1615 | 143 | n/a | 0 |
| claude-fable-5 | 10/10 (100%) | 72-100% | 15 | $0.3897 | 148 | n/a | 0 |
| claude-fable-5-1 | 10/10 (100%) | 72-100% | 15 | $0.3991 | 153 | n/a | 0 |
| claude-fable-5-2 | 10/10 (100%) | 72-100% | 18 | $0.3137 | 181 | n/a | 0 |

### reasoning (objective)

| model | correct | 95% range | output tok per correct | cost per correct | output tok per attempt | design doc /10 | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 7/7 (100%) | 65-100% | 4,203 | $0.0218 | 4,203 | n/a | 0 |
| claude-haiku-5-5 | 7/7 (100%) | 65-100% | 466 | $0.0005 | 466 | n/a | 0 |
| claude-sonnet-4-6 | 7/7 (100%) | 65-100% | 315 | $0.0137 | 315 | n/a | 0 |
| claude-sonnet-5 | 7/7 (100%) | 65-100% | 242 | $0.0106 | 242 | n/a | 0 |
| claude-sonnet-5-5 | 7/7 (100%) | 65-100% | 193 | $0.0039 | 193 | n/a | 0 |
| claude-opus-4-6 | 7/7 (100%) | 65-100% | 216 | $0.0129 | 216 | n/a | 0 |
| claude-opus-4-7 | 7/7 (100%) | 65-100% | 178 | $0.0145 | 178 | n/a | 0 |
| claude-opus-4-8 | 7/7 (100%) | 65-100% | 234 | $0.0219 | 234 | n/a | 0 |
| claude-opus-5 | 7/7 (100%) | 65-100% | 226 | $0.0216 | 226 | n/a | 0 |
| claude-opus-5-5 | 7/7 (100%) | 65-100% | 228 | $0.0084 | 228 | n/a | 0 |
| claude-fable-5 | 7/7 (100%) | 65-100% | 169 | $0.0402 | 169 | n/a | 0 |
| claude-fable-5-1 | 6/7 (86%) | 49-97% | 266 | $0.0240 | 228 | n/a | 0 |
| claude-fable-5-2 | 7/7 (100%) | 65-100% | 231 | $0.0162 | 231 | n/a | 0 |

### research (objective)

| model | correct | 95% range | output tok per correct | cost per correct | output tok per attempt | design doc /10 | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 3/3 (100%) | 44-100% | 478 | $0.0063 | 478 | n/a | 0 |
| claude-haiku-5-5 | 3/3 (100%) | 44-100% | 613 | $0.0216 | 613 | n/a | 0 |
| claude-sonnet-4-6 | 3/3 (100%) | 44-100% | 358 | $0.1075 | 358 | n/a | 0 |
| claude-sonnet-5 | 3/3 (100%) | 44-100% | 467 | $0.0958 | 467 | n/a | 0 |
| claude-sonnet-5-5 | 3/3 (100%) | 44-100% | 509 | $0.0707 | 509 | n/a | 0 |
| claude-opus-4-6 | 3/3 (100%) | 44-100% | 230 | $0.1242 | 230 | n/a | 0 |
| claude-opus-4-7 | 3/3 (100%) | 44-100% | 378 | $0.2150 | 378 | n/a | 0 |
| claude-opus-4-8 | 3/3 (100%) | 44-100% | 351 | $0.2100 | 351 | n/a | 0 |
| claude-opus-5 | 3/3 (100%) | 44-100% | 436 | $0.2477 | 436 | n/a | 0 |
| claude-opus-5-5 | 3/3 (100%) | 44-100% | 407 | $0.1331 | 407 | n/a | 0 |
| claude-fable-5 | 3/3 (100%) | 44-100% | 324 | $0.3894 | 324 | n/a | 0 |
| claude-fable-5-1 | 3/3 (100%) | 44-100% | 428 | $0.3853 | 428 | n/a | 0 |
| claude-fable-5-2 | 3/3 (100%) | 44-100% | 552 | $0.4312 | 552 | n/a | 0 |

### sql_engine (objective)

| model | correct | 95% range | output tok per correct | cost per correct | output tok per attempt | design doc /10 | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 56/68 (82%) | 72-90% | 1,126 | $0.0205 | 63,030 | 3.7 | 0 |
| claude-haiku-5-5 | 68/68 (100%) | 95-100% | 2,820 | $0.0128 | 191,738 | 6.3 | 0 |
| claude-sonnet-4-6 | 67/68 (99%) | 92-100% | 502 | $0.0171 | 33,620 | 4.7 | 0 |
| claude-sonnet-5 | 57/68 (84%) | 73-91% | 558 | $0.0146 | 31,800 | 6.3 | 0 |
| claude-sonnet-5-5 | 272/272 (100%) | 99-100% | 811 | $0.0128 | 55,156 | 6.9 | 0 |
| claude-opus-4-6 | 67/68 (99%) | 92-100% | 397 | $0.0169 | 26,617 | 4.7 | 0 |
| claude-opus-4-7 | 68/68 (100%) | 95-100% | 478 | $0.0221 | 32,499 | 6.0 | 0 |
| claude-opus-4-8 | 68/68 (100%) | 95-100% | 493 | $0.0199 | 33,554 | 5.3 | 0 |
| claude-opus-5 | 68/68 (100%) | 95-100% | 699 | $0.0388 | 47,562 | 6.0 | 0 |
| claude-opus-5-5 | 68/68 (100%) | 95-100% | 630 | $0.0204 | 42,869 | 6.0 | 0 |
| claude-fable-5 | 68/68 (100%) | 95-100% | 520 | $0.0486 | 35,359 | 6.0 | 0 |
| claude-fable-5-1 | 68/68 (100%) | 95-100% | 597 | $0.0466 | 40,620 | 4.7 | 0 |
| claude-fable-5-2 | 68/68 (100%) | 95-100% | 2,301 | $0.1647 | 156,486 | 8.0 | 0 |

### story_reading (objective)

| model | correct | 95% range | output tok per correct | cost per correct | output tok per attempt | design doc /10 | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 6/6 (100%) | 61-100% | 468 | $0.0041 | 468 | n/a | 0 |
| claude-haiku-5-5 | 6/6 (100%) | 61-100% | 312 | $0.0007 | 312 | n/a | 0 |
| claude-sonnet-4-6 | 6/6 (100%) | 61-100% | 44 | $0.0138 | 44 | n/a | 0 |
| claude-sonnet-5 | 6/6 (100%) | 61-100% | 78 | $0.0125 | 78 | n/a | 0 |
| claude-sonnet-5-5 | 6/6 (100%) | 61-100% | 149 | $0.0037 | 149 | n/a | 0 |
| claude-opus-4-6 | 6/6 (100%) | 61-100% | 43 | $0.0122 | 43 | n/a | 0 |
| claude-opus-4-7 | 6/6 (100%) | 61-100% | 63 | $0.0303 | 63 | n/a | 0 |
| claude-opus-4-8 | 6/6 (100%) | 61-100% | 97 | $0.0275 | 97 | n/a | 0 |
| claude-opus-5 | 6/6 (100%) | 61-100% | 104 | $0.0275 | 104 | n/a | 0 |
| claude-opus-5-5 | 6/6 (100%) | 61-100% | 150 | $0.0071 | 150 | n/a | 0 |
| claude-fable-5 | 6/6 (100%) | 61-100% | 93 | $0.0541 | 93 | n/a | 0 |
| claude-fable-5-1 | 6/6 (100%) | 61-100% | 123 | $0.0158 | 123 | n/a | 0 |
| claude-fable-5-2 | 6/6 (100%) | 61-100% | 167 | $0.0195 | 167 | n/a | 0 |

### quality (judged by panel)

| model | pieces | accuracy /10 | overall /10 | variety /10 | creativity /10 | engagement /10 | usable first try | 95% range | output tok per piece | tok per usable piece | judge spread | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 2 | 5.5 | 6.0 | n/a | n/a | n/a | 0/2 (0%) | 0-66% | 564 | none correct | 0.0 | 0 |
| claude-haiku-5-5 | 2 | 8.2 | 8.0 | n/a | n/a | n/a | 2/2 (100%) | 34-100% | 653 | 653 | 0.0 | 0 |
| claude-sonnet-4-6 | 2 | 6.3 | 6.7 | n/a | n/a | n/a | 0/2 (0%) | 0-66% | 480 | none correct | 1.0 | 0 |
| claude-sonnet-5 | 2 | 8.3 | 7.8 | n/a | n/a | n/a | 1/2 (50%) | 9-91% | 640 | 1,279 | 0.5 | 0 |
| claude-sonnet-5-5 | 2 | 8.0 | 7.2 | n/a | n/a | n/a | 1/2 (50%) | 9-91% | 684 | 1,369 | 0.5 | 0 |
| claude-opus-4-6 | 2 | 6.7 | 6.8 | n/a | n/a | n/a | 0/2 (0%) | 0-66% | 476 | none correct | 0.5 | 0 |
| claude-opus-4-7 | 2 | 6.5 | 6.5 | n/a | n/a | n/a | 0/2 (0%) | 0-66% | 644 | none correct | 0.0 | 0 |
| claude-opus-4-8 | 2 | 7.2 | 7.5 | n/a | n/a | n/a | 1/2 (50%) | 9-91% | 623 | 1,246 | 1.0 | 0 |
| claude-opus-5 | 2 | 7.8 | 7.5 | n/a | n/a | n/a | 1/2 (50%) | 9-91% | 634 | 1,267 | 0.0 | 0 |
| claude-opus-5-5 | 2 | 8.2 | 7.2 | n/a | n/a | n/a | 2/2 (100%) | 34-100% | 642 | 642 | 0.5 | 0 |
| claude-fable-5 | 2 | 7.0 | 6.5 | n/a | n/a | n/a | 1/2 (50%) | 9-91% | 680 | 1,361 | 1.0 | 0 |
| claude-fable-5-1 | 2 | 7.7 | 7.3 | n/a | n/a | n/a | 1/2 (50%) | 9-91% | 641 | 1,282 | 0.5 | 0 |
| claude-fable-5-2 | 2 | 8.3 | 7.7 | n/a | n/a | n/a | 2/2 (100%) | 34-100% | 675 | 675 | 0.5 | 0 |

### story_writing (judged by panel)

| model | pieces | accuracy /10 | overall /10 | variety /10 | creativity /10 | engagement /10 | usable first try | 95% range | output tok per piece | tok per usable piece | judge spread | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 6 | 6.5 | 4.6 | 4.3 | 3.6 | 4.5 | 0/6 (0%) | 0-39% | 5,011 | none correct | 0.7 | 0 |
| claude-haiku-5-5 | 6 | 5.9 | 5.7 | 5.3 | 5.1 | 5.8 | 0/6 (0%) | 0-39% | 1,809 | none correct | 0.5 | 0 |
| claude-sonnet-4-6 | 6 | 8.2 | 6.1 | 5.4 | 5.0 | 5.7 | 0/6 (0%) | 0-39% | 580 | none correct | 1.2 | 0 |
| claude-sonnet-5 | 6 | 6.8 | 5.7 | 5.2 | 4.9 | 5.7 | 0/6 (0%) | 0-39% | 709 | none correct | 1.2 | 0 |
| claude-sonnet-5-5 | 6 | 7.7 | 6.2 | 5.6 | 5.7 | 6.3 | 0/6 (0%) | 0-39% | 753 | none correct | 0.5 | 0 |
| claude-opus-4-6 | 6 | 7.2 | 6.2 | 5.4 | 5.2 | 6.0 | 0/6 (0%) | 0-39% | 608 | none correct | 1.2 | 0 |
| claude-opus-4-7 | 6 | 7.2 | 6.5 | 5.8 | 6.0 | 6.4 | 0/6 (0%) | 0-39% | 755 | none correct | 1.0 | 0 |
| claude-opus-4-8 | 6 | 8.2 | 6.6 | 6.0 | 5.6 | 6.4 | 0/6 (0%) | 0-39% | 732 | none correct | 1.5 | 0 |
| claude-opus-5 | 6 | 7.2 | 6.7 | 5.9 | 6.0 | 6.6 | 0/6 (0%) | 0-39% | 784 | none correct | 0.3 | 0 |
| claude-opus-5-5 | 6 | 8.3 | 7.2 | 6.2 | 6.1 | 7.0 | 0/6 (0%) | 0-39% | 976 | none correct | 0.8 | 0 |
| claude-fable-5 | 6 | 8.8 | 6.9 | 6.3 | 6.1 | 6.8 | 0/6 (0%) | 0-39% | 770 | none correct | 1.0 | 0 |
| claude-fable-5-1 | 6 | 6.3 | 6.8 | 5.8 | 6.6 | 7.0 | 0/6 (0%) | 0-39% | 820 | none correct | 1.2 | 0 |
| claude-fable-5-2 | 6 | 7.5 | 7.1 | 6.1 | 6.3 | 7.0 | 0/6 (0%) | 0-39% | 1,448 | none correct | 0.7 | 0 |

### story_guided (judged by panel)

| model | pieces | accuracy /10 | overall /10 | variety /10 | creativity /10 | engagement /10 | usable first try | 95% range | output tok per piece | tok per usable piece | judge spread | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-5-5 | 6 | 5.9 | 6.2 | 6.1 | 6.2 | 6.7 | 0/6 (0%) | 0-39% | 2,610 | none correct | 1.5 | 0 |
| claude-sonnet-5-5 | 6 | 5.4 | 6.3 | 6.3 | 6.5 | 7.0 | 0/6 (0%) | 0-39% | 784 | none correct | 0.7 | 0 |
| claude-opus-5 | 6 | 7.1 | 6.8 | 6.5 | 6.8 | 7.1 | 0/6 (0%) | 0-39% | 936 | none correct | 0.3 | 0 |
| claude-opus-5-5 | 6 | 7.9 | 7.5 | 6.7 | 7.5 | 7.5 | 0/6 (0%) | 0-39% | 1,413 | none correct | 1.0 | 0 |
| claude-fable-5-2 | 6 | 7.9 | 7.8 | 6.9 | 7.9 | 7.7 | 2/6 (33%) | 10-70% | 2,861 | 8,582 | 0.8 | 0 |

### roleplay (judged by panel)

| model | pieces | accuracy /10 | overall /10 | variety /10 | creativity /10 | engagement /10 | usable first try | 95% range | output tok per piece | tok per usable piece | judge spread | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 6 | 5.8 | 5.3 | 5.0 | 4.2 | 4.9 | 0/6 (0%) | 0-39% | 4,136 | none correct | 0.8 | 0 |
| claude-haiku-5-5 | 6 | 6.3 | 6.0 | 5.7 | 5.2 | 5.8 | 0/6 (0%) | 0-39% | 654 | none correct | 0.7 | 0 |
| claude-sonnet-4-6 | 6 | 6.4 | 6.5 | 5.8 | 5.6 | 6.6 | 0/6 (0%) | 0-39% | 124 | none correct | 1.3 | 0 |
| claude-sonnet-5 | 6 | 5.6 | 5.9 | 6.1 | 5.4 | 6.3 | 0/6 (0%) | 0-39% | 173 | none correct | 0.7 | 0 |
| claude-sonnet-5-5 | 6 | 6.2 | 6.5 | 5.6 | 5.6 | 6.4 | 0/6 (0%) | 0-39% | 270 | none correct | 0.7 | 0 |
| claude-opus-4-6 | 6 | 7.1 | 6.7 | 5.7 | 5.4 | 6.7 | 0/6 (0%) | 0-39% | 163 | none correct | 0.5 | 0 |
| claude-opus-4-7 | 6 | 7.1 | 7.1 | 6.1 | 5.8 | 7.0 | 0/6 (0%) | 0-39% | 211 | none correct | 1.5 | 0 |
| claude-opus-4-8 | 6 | 5.6 | 5.8 | 5.3 | 5.1 | 5.9 | 0/6 (0%) | 0-39% | 172 | none correct | 0.8 | 0 |
| claude-opus-5 | 6 | 6.9 | 7.2 | 6.3 | 6.5 | 7.2 | 0/6 (0%) | 0-39% | 181 | none correct | 0.5 | 0 |
| claude-opus-5-5 | 6 | 8.4 | 7.3 | 6.0 | 6.0 | 7.1 | 0/6 (0%) | 0-39% | 281 | none correct | 0.3 | 0 |
| claude-fable-5 | 6 | 6.8 | 6.8 | 6.2 | 5.7 | 6.7 | 1/6 (17%) | 3-56% | 203 | 1,218 | 0.7 | 0 |
| claude-fable-5-1 | 6 | 7.8 | 7.3 | 6.1 | 6.3 | 7.3 | 0/6 (0%) | 0-39% | 252 | none correct | 0.8 | 0 |
| claude-fable-5-2 | 6 | 8.1 | 7.6 | 6.2 | 6.6 | 7.4 | 0/6 (0%) | 0-39% | 495 | none correct | 0.7 | 0 |

### roleplay_session (judged by panel)

| model | pieces | accuracy /10 | overall /10 | variety /10 | creativity /10 | engagement /10 | usable first try | 95% range | output tok per piece | tok per usable piece | judge spread | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-5-5 | 4 | 6.2 | 5.2 | 3.4 | 4.7 | 5.0 | 0/4 (0%) | 0-49% | 6,722 | none correct | 1.0 | 0 |
| claude-sonnet-5-5 | 4 | 7.6 | 6.2 | 4.0 | 5.9 | 6.2 | 0/4 (0%) | 0-49% | 5,471 | none correct | 0.5 | 0 |
| claude-opus-5 | 4 | 7.6 | 6.6 | 4.2 | 6.1 | 6.6 | 0/4 (0%) | 0-49% | 2,424 | none correct | 0.2 | 0 |
| claude-opus-5-5 | 4 | 8.8 | 7.5 | 5.1 | 6.9 | 7.5 | 1/4 (25%) | 5-70% | 4,313 | 17,253 | 0.5 | 0 |
| claude-fable-5-1 | 4 | 7.2 | 6.9 | 4.7 | 6.4 | 7.0 | 0/4 (0%) | 0-49% | 3,099 | none correct | 1.0 | 0 |
| claude-fable-5-2 | 4 | 8.4 | 6.9 | 4.4 | 6.4 | 6.9 | 0/4 (0%) | 0-49% | 8,034 | none correct | 1.8 | 0 |

### long_fiction (judged by panel)

| model | pieces | accuracy /10 | overall /10 | variety /10 | creativity /10 | engagement /10 | usable first try | 95% range | output tok per piece | tok per usable piece | judge spread | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 3 | 3.4 | 4.1 | 3.2 | 3.3 | 4.2 | 0/3 (0%) | 0-56% | 10,069 | none correct | 1.0 | 0 |
| claude-haiku-5-5 | 3 | 5.6 | 5.8 | 4.3 | 5.0 | 5.7 | 0/3 (0%) | 0-56% | 7,163 | none correct | 0.7 | 0 |
| claude-sonnet-4-6 | 3 | 5.8 | 6.1 | 4.7 | 5.3 | 5.8 | 0/3 (0%) | 0-56% | 3,010 | none correct | 0.3 | 0 |
| claude-sonnet-5 | 3 | 5.9 | 5.9 | 4.4 | 5.3 | 5.9 | 0/3 (0%) | 0-56% | 3,282 | none correct | 0.7 | 0 |
| claude-sonnet-5-5 | 3 | 6.7 | 6.7 | 5.0 | 5.5 | 6.7 | 0/3 (0%) | 0-56% | 3,962 | none correct | 0.7 | 0 |
| claude-opus-4-6 | 3 | 6.7 | 6.2 | 5.0 | 5.4 | 6.1 | 0/3 (0%) | 0-56% | 3,079 | none correct | 0.3 | 0 |
| claude-opus-4-7 | 3 | 7.2 | 7.0 | 5.2 | 6.1 | 6.7 | 0/3 (0%) | 0-56% | 3,923 | none correct | 0.7 | 0 |
| claude-opus-4-8 | 3 | 6.0 | 6.7 | 5.2 | 6.0 | 6.8 | 0/3 (0%) | 0-56% | 3,589 | none correct | 1.3 | 0 |
| claude-opus-5 | 3 | 7.8 | 7.2 | 6.0 | 7.0 | 7.3 | 0/3 (0%) | 0-56% | 3,754 | none correct | 0.3 | 0 |
| claude-opus-5-5 | 3 | 7.5 | 6.8 | 5.2 | 5.5 | 6.5 | 0/3 (0%) | 0-56% | 4,530 | none correct | 1.0 | 0 |
| claude-fable-5 | 3 | 7.8 | 7.3 | 5.6 | 6.6 | 7.2 | 0/3 (0%) | 0-56% | 3,903 | none correct | 0.7 | 0 |
| claude-fable-5-1 | 3 | 6.2 | 6.7 | 5.1 | 6.1 | 6.7 | 0/3 (0%) | 0-56% | 4,019 | none correct | 0.7 | 0 |
| claude-fable-5-2 | 3 | 8.2 | 7.6 | 6.1 | 6.7 | 7.4 | 0/3 (0%) | 0-56% | 6,027 | none correct | 1.0 | 0 |

### long_context_writing (judged by panel)

| model | pieces | accuracy /10 | overall /10 | variety /10 | creativity /10 | engagement /10 | usable first try | 95% range | output tok per piece | tok per usable piece | judge spread | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 1 | 2.3 | 3.3 | 3.3 | 3.7 | 4.3 | 0/1 (0%) | 0-79% | 1,712 | none correct | 1.0 | 0 |
| claude-haiku-5-5 | 1 | 6.7 | 6.0 | 4.7 | 5.3 | 5.7 | 0/1 (0%) | 0-79% | 1,922 | none correct | 2.0 | 0 |
| claude-sonnet-4-6 | 1 | 6.7 | 5.7 | 4.3 | 5.0 | 4.7 | 0/1 (0%) | 0-79% | 1,358 | none correct | 1.0 | 0 |
| claude-sonnet-5 | 1 | 6.7 | 6.0 | 5.3 | 5.3 | 5.0 | 0/1 (0%) | 0-79% | 1,291 | none correct | 2.0 | 0 |
| claude-sonnet-5-5 | 1 | 8.0 | 7.0 | 5.0 | 6.0 | 6.0 | 0/1 (0%) | 0-79% | 1,466 | none correct | 0.0 | 0 |
| claude-opus-4-6 | 1 | 5.7 | 5.3 | 4.0 | 4.7 | 4.3 | 0/1 (0%) | 0-79% | 1,320 | none correct | 1.0 | 0 |
| claude-opus-4-7 | 1 | 8.0 | 6.3 | 4.3 | 5.7 | 5.3 | 0/1 (0%) | 0-79% | 1,311 | none correct | 1.0 | 0 |
| claude-opus-4-8 | 1 | 7.3 | 5.7 | 4.3 | 4.7 | 5.0 | 0/1 (0%) | 0-79% | 1,601 | none correct | 1.0 | 0 |
| claude-opus-5 | 1 | 6.0 | 6.5 | 5.5 | 6.0 | 6.0 | 0/1 (0%) | 0-79% | 1,438 | none correct | 1.0 | 0 |
| claude-opus-5-5 | 1 | 5.0 | 5.5 | 5.0 | 5.0 | 5.5 | 0/1 (0%) | 0-79% | 1,576 | none correct | 1.0 | 0 |
| claude-fable-5 | 1 | 6.3 | 7.0 | 6.0 | 6.0 | 7.0 | 0/1 (0%) | 0-79% | 1,456 | none correct | 0.0 | 0 |
| claude-fable-5-1 | 1 | 8.0 | 7.0 | 6.0 | 7.0 | 6.3 | 0/1 (0%) | 0-79% | 1,680 | none correct | 0.0 | 0 |
| claude-fable-5-2 | 1 | 9.0 | 7.3 | 6.0 | 6.3 | 6.7 | 0/1 (0%) | 0-79% | 2,479 | none correct | 1.0 | 0 |

### architecture (judged by panel)

| model | pieces | accuracy /10 | overall /10 | variety /10 | creativity /10 | engagement /10 | usable first try | 95% range | output tok per piece | tok per usable piece | judge spread | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 4 | 3.8 | 4.2 | n/a | n/a | n/a | 0/4 (0%) | 0-49% | 2,868 | none correct | 1.0 | 0 |
| claude-haiku-5-5 | 4 | 7.7 | 7.1 | n/a | n/a | n/a | 2/4 (50%) | 15-85% | 3,401 | 6,802 | 1.2 | 0 |
| claude-sonnet-4-6 | 4 | 4.7 | 5.1 | n/a | n/a | n/a | 0/4 (0%) | 0-49% | 1,291 | none correct | 1.8 | 0 |
| claude-sonnet-5 | 4 | 6.4 | 6.0 | n/a | n/a | n/a | 0/4 (0%) | 0-49% | 1,858 | none correct | 1.8 | 0 |
| claude-sonnet-5-5 | 4 | 8.5 | 6.5 | n/a | n/a | n/a | 1/4 (25%) | 5-70% | 2,501 | 10,004 | 0.5 | 0 |
| claude-opus-4-6 | 4 | 6.2 | 6.1 | n/a | n/a | n/a | 1/4 (25%) | 5-70% | 1,129 | 4,517 | 1.5 | 0 |
| claude-opus-4-7 | 4 | 6.9 | 6.9 | n/a | n/a | n/a | 2/4 (50%) | 15-85% | 1,847 | 3,694 | 1.2 | 0 |
| claude-opus-4-8 | 4 | 7.2 | 6.8 | n/a | n/a | n/a | 2/4 (50%) | 15-85% | 1,811 | 3,622 | 1.5 | 0 |
| claude-opus-5 | 4 | 6.6 | 5.8 | n/a | n/a | n/a | 0/4 (0%) | 0-49% | 2,244 | none correct | 0.5 | 0 |
| claude-opus-5-5 | 4 | 7.9 | 6.2 | n/a | n/a | n/a | 0/4 (0%) | 0-49% | 2,527 | none correct | 1.0 | 0 |
| claude-fable-5 | 4 | 7.7 | 7.4 | n/a | n/a | n/a | 2/4 (50%) | 15-85% | 1,947 | 3,894 | 1.2 | 0 |
| claude-fable-5-1 | 4 | 7.4 | 6.7 | n/a | n/a | n/a | 2/4 (50%) | 15-85% | 2,031 | 4,062 | 1.2 | 0 |
| claude-fable-5-2 | 4 | 8.3 | 7.0 | n/a | n/a | n/a | 2/4 (50%) | 15-85% | 3,808 | 7,616 | 1.0 | 0 |

## Effort: medium


### build (objective)

| model | correct | 95% range | output tok per correct | cost per correct | output tok per attempt | design doc /10 | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 1/2 (50%) | 9-91% | 37,263 | $0.2948 | 18,632 | n/a | 0 |
| claude-haiku-5-5 | 2/2 (100%) | 34-100% | 17,116 | $0.0128 | 17,116 | n/a | 0 |
| claude-sonnet-4-6 | 2/2 (100%) | 34-100% | 12,968 | $0.3093 | 12,968 | n/a | 0 |
| claude-sonnet-5 | 2/2 (100%) | 34-100% | 12,269 | $0.1938 | 12,269 | n/a | 0 |
| claude-sonnet-5-5 | 2/2 (100%) | 34-100% | 6,729 | $0.0974 | 6,729 | n/a | 0 |
| claude-opus-4-6 | 2/2 (100%) | 34-100% | 10,160 | $0.4161 | 10,160 | n/a | 0 |
| claude-opus-4-7 | 2/2 (100%) | 34-100% | 8,248 | $0.3629 | 8,248 | n/a | 0 |
| claude-opus-4-8 | 2/2 (100%) | 34-100% | 10,146 | $0.3986 | 10,146 | n/a | 0 |
| claude-opus-5 | 2/2 (100%) | 34-100% | 9,068 | $0.3560 | 9,068 | n/a | 0 |
| claude-opus-5-5 | 2/2 (100%) | 34-100% | 6,903 | $0.1984 | 6,903 | n/a | 0 |
| claude-fable-5 | 2/2 (100%) | 34-100% | 6,594 | $0.5490 | 6,594 | n/a | 0 |
| claude-fable-5-1 | 2/2 (100%) | 34-100% | 4,942 | $0.3567 | 4,942 | n/a | 0 |
| claude-fable-5-2 | 2/2 (100%) | 34-100% | 8,674 | $0.4937 | 8,674 | n/a | 0 |

### build_shell (objective)

| model | correct | 95% range | output tok per correct | cost per correct | output tok per attempt | design doc /10 | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 2/2 (100%) | 34-100% | 26,938 | $0.2787 | 26,938 | n/a | 0 |
| claude-haiku-5-5 | 2/2 (100%) | 34-100% | 23,684 | $0.0203 | 23,684 | n/a | 0 |
| claude-sonnet-4-6 | 2/2 (100%) | 34-100% | 21,842 | $0.6040 | 21,842 | n/a | 0 |
| claude-sonnet-5 | 2/2 (100%) | 34-100% | 15,860 | $0.3280 | 15,860 | n/a | 0 |
| claude-sonnet-5-5 | 2/2 (100%) | 34-100% | 9,946 | $0.1641 | 9,946 | n/a | 0 |
| claude-opus-4-6 | 2/2 (100%) | 34-100% | 8,301 | $0.4652 | 8,301 | n/a | 0 |
| claude-opus-4-7 | 2/2 (100%) | 34-100% | 10,094 | $0.5450 | 10,094 | n/a | 0 |
| claude-opus-4-8 | 2/2 (100%) | 34-100% | 13,796 | $0.6388 | 13,796 | n/a | 0 |
| claude-opus-5 | 2/2 (100%) | 34-100% | 12,636 | $0.5782 | 12,636 | n/a | 0 |
| claude-opus-5-5 | 2/2 (100%) | 34-100% | 12,784 | $0.4108 | 12,784 | n/a | 0 |
| claude-fable-5 | 2/2 (100%) | 34-100% | 9,992 | $0.9612 | 9,992 | n/a | 0 |
| claude-fable-5-1 | 2/2 (100%) | 34-100% | 13,598 | $1.0754 | 13,598 | n/a | 0 |
| claude-fable-5-2 | 2/2 (100%) | 34-100% | 22,884 | $1.3650 | 22,884 | n/a | 0 |

### coding (objective)

| model | correct | 95% range | output tok per correct | cost per correct | output tok per attempt | design doc /10 | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 5/5 (100%) | 57-100% | 2,487 | $0.0133 | 2,487 | n/a | 0 |
| claude-haiku-5-5 | 5/5 (100%) | 57-100% | 742 | $0.0010 | 742 | n/a | 0 |
| claude-sonnet-4-6 | 5/5 (100%) | 57-100% | 291 | $0.0135 | 291 | n/a | 0 |
| claude-sonnet-5 | 5/5 (100%) | 57-100% | 375 | $0.0120 | 375 | n/a | 0 |
| claude-sonnet-5-5 | 5/5 (100%) | 57-100% | 438 | $0.0110 | 438 | n/a | 0 |
| claude-opus-4-6 | 5/5 (100%) | 57-100% | 225 | $0.0134 | 225 | n/a | 0 |
| claude-opus-4-7 | 5/5 (100%) | 57-100% | 269 | $0.0169 | 269 | n/a | 0 |
| claude-opus-4-8 | 5/5 (100%) | 57-100% | 334 | $0.0248 | 334 | n/a | 0 |
| claude-opus-5 | 5/5 (100%) | 57-100% | 416 | $0.0267 | 416 | n/a | 0 |
| claude-opus-5-5 | 5/5 (100%) | 57-100% | 423 | $0.0215 | 423 | n/a | 0 |
| claude-fable-5 | 5/5 (100%) | 57-100% | 335 | $0.0492 | 335 | n/a | 0 |
| claude-fable-5-1 | 5/5 (100%) | 57-100% | 398 | $0.0525 | 398 | n/a | 0 |
| claude-fable-5-2 | 5/5 (100%) | 57-100% | 507 | $0.0460 | 507 | n/a | 0 |

### coding_hard (objective)

| model | correct | 95% range | output tok per correct | cost per correct | output tok per attempt | design doc /10 | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 15/15 (100%) | 80-100% | 5,633 | $0.0291 | 5,633 | n/a | 0 |
| claude-haiku-5-5 | 15/15 (100%) | 80-100% | 790 | $0.0008 | 790 | n/a | 0 |
| claude-sonnet-4-6 | 13/15 (87%) | 62-96% | 337 | $0.0105 | 292 | n/a | 0 |
| claude-sonnet-5 | 12/15 (80%) | 55-93% | 352 | $0.0076 | 281 | n/a | 0 |
| claude-sonnet-5-5 | 15/15 (100%) | 80-100% | 290 | $0.0054 | 290 | n/a | 0 |
| claude-opus-4-6 | 12/15 (80%) | 55-93% | 311 | $0.0175 | 249 | n/a | 0 |
| claude-opus-4-7 | 15/15 (100%) | 80-100% | 260 | $0.0164 | 260 | n/a | 0 |
| claude-opus-4-8 | 15/15 (100%) | 80-100% | 228 | $0.0130 | 228 | n/a | 0 |
| claude-opus-5 | 15/15 (100%) | 80-100% | 516 | $0.0223 | 516 | n/a | 0 |
| claude-opus-5-5 | 15/15 (100%) | 80-100% | 378 | $0.0141 | 378 | n/a | 0 |
| claude-fable-5 | 15/15 (100%) | 80-100% | 284 | $0.0327 | 284 | n/a | 0 |
| claude-fable-5-1 | 15/15 (100%) | 80-100% | 307 | $0.0335 | 307 | n/a | 0 |
| claude-fable-5-2 | 15/15 (100%) | 80-100% | 516 | $0.0350 | 516 | n/a | 0 |

### integration (objective)

| model | correct | 95% range | output tok per correct | cost per correct | output tok per attempt | design doc /10 | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 15/18 (83%) | 61-94% | 3,464 | $0.0467 | 51,954 | 3.3 | 0 |
| claude-haiku-5-5 | 18/18 (100%) | 82-100% | 4,517 | $0.0045 | 81,300 | 8.3 | 0 |
| claude-sonnet-4-6 | 18/18 (100%) | 82-100% | 1,005 | $0.0286 | 18,085 | 6.0 | 0 |
| claude-sonnet-5 | 18/18 (100%) | 82-100% | 1,222 | $0.0249 | 21,989 | 6.3 | 0 |
| claude-sonnet-5-5 | 18/18 (100%) | 82-100% | 1,032 | $0.0174 | 18,571 | 8.0 | 0 |
| claude-opus-4-6 | 18/18 (100%) | 82-100% | 1,329 | $0.0623 | 23,930 | 6.7 | 0 |
| claude-opus-4-7 | 18/18 (100%) | 82-100% | 781 | $0.0454 | 14,060 | 6.3 | 0 |
| claude-opus-4-8 | 18/18 (100%) | 82-100% | 1,298 | $0.0628 | 23,359 | 7.7 | 0 |
| claude-opus-5 | 18/18 (100%) | 82-100% | 1,422 | $0.0799 | 25,598 | 8.0 | 0 |
| claude-opus-5-5 | 18/18 (100%) | 82-100% | 1,122 | $0.0403 | 20,188 | 8.0 | 0 |
| claude-fable-5 | 18/18 (100%) | 82-100% | 1,018 | $0.0961 | 18,333 | 7.0 | 0 |
| claude-fable-5-1 | 18/18 (100%) | 82-100% | 1,706 | $0.1521 | 30,706 | 8.3 | 0 |
| claude-fable-5-2 | 18/18 (100%) | 82-100% | 1,692 | $0.1111 | 30,458 | 8.3 | 0 |

### long_context (objective)

| model | correct | 95% range | output tok per correct | cost per correct | output tok per attempt | design doc /10 | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 10/10 (100%) | 72-100% | 821 | $0.0423 | 8,209 | n/a | 0 |
| claude-haiku-5-5 | 10/10 (100%) | 72-100% | 98 | $0.0286 | 975 | n/a | 0 |
| claude-sonnet-4-6 | 10/10 (100%) | 72-100% | 33 | $0.0968 | 328 | n/a | 0 |
| claude-sonnet-5 | 10/10 (100%) | 72-100% | 14 | $0.0856 | 144 | n/a | 0 |
| claude-sonnet-5-5 | 10/10 (100%) | 72-100% | 18 | $0.0948 | 180 | n/a | 0 |
| claude-opus-4-6 | 10/10 (100%) | 72-100% | 11 | $0.1639 | 108 | n/a | 0 |
| claude-opus-4-7 | 10/10 (100%) | 72-100% | 14 | $0.2092 | 140 | n/a | 0 |
| claude-opus-4-8 | 10/10 (100%) | 72-100% | 30 | $0.1999 | 302 | n/a | 0 |
| claude-opus-5 | 10/10 (100%) | 72-100% | 14 | $0.2088 | 142 | n/a | 0 |
| claude-opus-5-5 | 10/10 (100%) | 72-100% | 39 | $0.1713 | 387 | n/a | 0 |
| claude-fable-5 | 10/10 (100%) | 72-100% | 29 | $0.3904 | 291 | n/a | 0 |
| claude-fable-5-1 | 10/10 (100%) | 72-100% | 18 | $0.0252 | 178 | n/a | 0 |
| claude-fable-5-2 | 10/10 (100%) | 72-100% | 42 | $0.0155 | 422 | n/a | 0 |

### reasoning (objective)

| model | correct | 95% range | output tok per correct | cost per correct | output tok per attempt | design doc /10 | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 7/7 (100%) | 65-100% | 4,525 | $0.0235 | 4,525 | n/a | 0 |
| claude-haiku-5-5 | 7/7 (100%) | 65-100% | 517 | $0.0008 | 517 | n/a | 0 |
| claude-sonnet-4-6 | 7/7 (100%) | 65-100% | 547 | $0.0172 | 547 | n/a | 0 |
| claude-sonnet-5 | 7/7 (100%) | 65-100% | 429 | $0.0124 | 429 | n/a | 0 |
| claude-sonnet-5-5 | 7/7 (100%) | 65-100% | 239 | $0.0082 | 239 | n/a | 0 |
| claude-opus-4-6 | 7/7 (100%) | 65-100% | 462 | $0.0191 | 462 | n/a | 0 |
| claude-opus-4-7 | 7/7 (100%) | 65-100% | 229 | $0.0157 | 229 | n/a | 0 |
| claude-opus-4-8 | 7/7 (100%) | 65-100% | 248 | $0.0223 | 248 | n/a | 0 |
| claude-opus-5 | 7/7 (100%) | 65-100% | 292 | $0.0233 | 292 | n/a | 0 |
| claude-opus-5-5 | 7/7 (100%) | 65-100% | 323 | $0.0179 | 323 | n/a | 0 |
| claude-fable-5 | 6/7 (86%) | 49-97% | 230 | $0.0486 | 198 | n/a | 0 |
| claude-fable-5-1 | 7/7 (100%) | 65-100% | 192 | $0.0415 | 192 | n/a | 0 |
| claude-fable-5-2 | 7/7 (100%) | 65-100% | 276 | $0.0362 | 276 | n/a | 0 |

### research (objective)

| model | correct | 95% range | output tok per correct | cost per correct | output tok per attempt | design doc /10 | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 3/3 (100%) | 44-100% | 517 | $0.0065 | 517 | n/a | 0 |
| claude-haiku-5-5 | 3/3 (100%) | 44-100% | 656 | $0.0220 | 656 | n/a | 0 |
| claude-sonnet-4-6 | 3/3 (100%) | 44-100% | 446 | $0.1341 | 446 | n/a | 0 |
| claude-sonnet-5 | 3/3 (100%) | 44-100% | 446 | $0.1044 | 446 | n/a | 0 |
| claude-sonnet-5-5 | 3/3 (100%) | 44-100% | 604 | $0.0945 | 604 | n/a | 0 |
| claude-opus-4-6 | 3/3 (100%) | 44-100% | 348 | $0.1708 | 348 | n/a | 0 |
| claude-opus-4-7 | 3/3 (100%) | 44-100% | 393 | $0.2317 | 393 | n/a | 0 |
| claude-opus-4-8 | 3/3 (100%) | 44-100% | 378 | $0.2179 | 378 | n/a | 0 |
| claude-opus-5 | 3/3 (100%) | 44-100% | 526 | $0.3202 | 526 | n/a | 0 |
| claude-opus-5-5 | 3/3 (100%) | 44-100% | 485 | $0.1917 | 485 | n/a | 0 |
| claude-fable-5 | 3/3 (100%) | 44-100% | 414 | $0.4665 | 414 | n/a | 0 |
| claude-fable-5-1 | 3/3 (100%) | 44-100% | 536 | $0.5297 | 536 | n/a | 0 |
| claude-fable-5-2 | 3/3 (100%) | 44-100% | 535 | $0.4845 | 535 | n/a | 0 |

### sql_engine (objective)

| model | correct | 95% range | output tok per correct | cost per correct | output tok per attempt | design doc /10 | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 62/68 (91%) | 82-96% | 977 | $0.0162 | 60,563 | 3.3 | 0 |
| claude-haiku-5-5 | 68/68 (100%) | 95-100% | 5,152 | $0.0301 | 350,349 | 6.0 | 0 |
| claude-sonnet-4-6 | 45/68 (66%) | 54-76% | 1,615 | $0.0439 | 72,685 | 4.7 | 0 |
| claude-sonnet-5 | 67/68 (99%) | 92-100% | 683 | $0.0167 | 45,776 | 5.3 | 0 |
| claude-sonnet-5-5 | 68/68 (100%) | 95-100% | 1,636 | $0.0298 | 111,245 | 8.0 | 0 |
| claude-opus-4-6 | 68/68 (100%) | 95-100% | 469 | $0.0263 | 31,914 | 4.3 | 0 |
| claude-opus-4-7 | 68/68 (100%) | 95-100% | 648 | $0.0306 | 44,039 | 5.7 | 0 |
| claude-opus-4-8 | 68/68 (100%) | 95-100% | 626 | $0.0299 | 42,536 | 5.7 | 0 |
| claude-opus-5 | 68/68 (100%) | 95-100% | 2,092 | $0.1852 | 142,286 | 6.0 | 0 |
| claude-opus-5-5 | 68/68 (100%) | 95-100% | 1,585 | $0.0580 | 107,808 | 6.5 | 0 |
| claude-fable-5 | 0/1 (0%) | 0-79% | none correct | none correct | 0 | 5.7 | 1 |
| claude-fable-5-1 | 68/68 (100%) | 95-100% | 1,171 | $0.1003 | 79,600 | 6.3 | 0 |
| claude-fable-5-2 | 68/68 (100%) | 95-100% | 2,796 | $0.2000 | 190,143 | 8.0 | 0 |

### story_reading (objective)

| model | correct | 95% range | output tok per correct | cost per correct | output tok per attempt | design doc /10 | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 5/6 (83%) | 44-97% | 687 | $0.0054 | 573 | n/a | 0 |
| claude-haiku-5-5 | 6/6 (100%) | 61-100% | 379 | $0.0010 | 379 | n/a | 0 |
| claude-sonnet-4-6 | 6/6 (100%) | 61-100% | 65 | $0.0141 | 65 | n/a | 0 |
| claude-sonnet-5 | 5/6 (83%) | 44-97% | 120 | $0.0153 | 100 | n/a | 0 |
| claude-sonnet-5-5 | 6/6 (100%) | 61-100% | 172 | $0.0118 | 172 | n/a | 0 |
| claude-opus-4-6 | 6/6 (100%) | 61-100% | 57 | $0.0124 | 57 | n/a | 0 |
| claude-opus-4-7 | 6/6 (100%) | 61-100% | 60 | $0.0303 | 60 | n/a | 0 |
| claude-opus-4-8 | 6/6 (100%) | 61-100% | 120 | $0.0280 | 120 | n/a | 0 |
| claude-opus-5 | 6/6 (100%) | 61-100% | 180 | $0.0293 | 180 | n/a | 0 |
| claude-opus-5-5 | 6/6 (100%) | 61-100% | 200 | $0.0239 | 200 | n/a | 0 |
| claude-fable-5 | 6/6 (100%) | 61-100% | 128 | $0.0558 | 128 | n/a | 0 |
| claude-fable-5-1 | 6/6 (100%) | 61-100% | 135 | $0.0562 | 135 | n/a | 0 |
| claude-fable-5-2 | 6/6 (100%) | 61-100% | 209 | $0.0477 | 209 | n/a | 0 |

### quality (judged by panel)

| model | pieces | accuracy /10 | overall /10 | variety /10 | creativity /10 | engagement /10 | usable first try | 95% range | output tok per piece | tok per usable piece | judge spread | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 2 | 5.7 | 6.2 | n/a | n/a | n/a | 0/2 (0%) | 0-66% | 570 | none correct | 0.5 | 0 |
| claude-haiku-5-5 | 2 | 7.7 | 7.7 | n/a | n/a | n/a | 1/2 (50%) | 9-91% | 586 | 1,173 | 1.5 | 0 |
| claude-sonnet-4-6 | 2 | 5.8 | 5.8 | n/a | n/a | n/a | 0/2 (0%) | 0-66% | 529 | none correct | 0.5 | 0 |
| claude-sonnet-5 | 2 | 7.3 | 6.3 | n/a | n/a | n/a | 1/2 (50%) | 9-91% | 662 | 1,325 | 0.5 | 0 |
| claude-sonnet-5-5 | 2 | 7.5 | 7.5 | n/a | n/a | n/a | 1/2 (50%) | 9-91% | 646 | 1,291 | 0.0 | 0 |
| claude-opus-4-6 | 2 | 5.7 | 5.7 | n/a | n/a | n/a | 0/2 (0%) | 0-66% | 494 | none correct | 1.0 | 0 |
| claude-opus-4-7 | 2 | 6.5 | 6.7 | n/a | n/a | n/a | 0/2 (0%) | 0-66% | 674 | none correct | 0.5 | 0 |
| claude-opus-4-8 | 2 | 7.7 | 7.5 | n/a | n/a | n/a | 1/2 (50%) | 9-91% | 633 | 1,266 | 0.0 | 0 |
| claude-opus-5 | 2 | 7.0 | 7.2 | n/a | n/a | n/a | 0/2 (0%) | 0-66% | 619 | none correct | 0.5 | 0 |
| claude-opus-5-5 | 2 | 7.8 | 7.2 | n/a | n/a | n/a | 1/2 (50%) | 9-91% | 712 | 1,423 | 0.5 | 0 |
| claude-fable-5 | 2 | 7.8 | 7.2 | n/a | n/a | n/a | 1/2 (50%) | 9-91% | 671 | 1,342 | 1.0 | 0 |
| claude-fable-5-1 | 2 | 7.0 | 6.7 | n/a | n/a | n/a | 1/2 (50%) | 9-91% | 672 | 1,344 | 1.0 | 0 |
| claude-fable-5-2 | 2 | 8.5 | 7.5 | n/a | n/a | n/a | 2/2 (100%) | 34-100% | 670 | 670 | 1.0 | 0 |

### story_writing (judged by panel)

| model | pieces | accuracy /10 | overall /10 | variety /10 | creativity /10 | engagement /10 | usable first try | 95% range | output tok per piece | tok per usable piece | judge spread | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 6 | 5.9 | 4.4 | 4.1 | 3.4 | 4.6 | 0/6 (0%) | 0-39% | 4,408 | none correct | 0.5 | 0 |
| claude-haiku-5-5 | 6 | 6.9 | 6.3 | 5.7 | 5.5 | 6.3 | 0/6 (0%) | 0-39% | 3,552 | none correct | 0.7 | 0 |
| claude-sonnet-4-6 | 6 | 7.6 | 5.9 | 5.2 | 5.2 | 5.7 | 0/6 (0%) | 0-39% | 737 | none correct | 1.3 | 0 |
| claude-sonnet-5 | 6 | 7.2 | 6.0 | 5.5 | 5.1 | 5.8 | 0/6 (0%) | 0-39% | 714 | none correct | 1.0 | 0 |
| claude-sonnet-5-5 | 6 | 8.2 | 6.6 | 5.7 | 5.7 | 6.4 | 0/6 (0%) | 0-39% | 725 | none correct | 0.2 | 0 |
| claude-opus-4-6 | 6 | 7.4 | 5.9 | 5.1 | 4.7 | 5.7 | 0/6 (0%) | 0-39% | 595 | none correct | 0.8 | 0 |
| claude-opus-4-7 | 6 | 7.7 | 6.4 | 5.7 | 5.7 | 6.4 | 0/6 (0%) | 0-39% | 840 | none correct | 1.2 | 0 |
| claude-opus-4-8 | 6 | 7.6 | 6.3 | 5.8 | 5.7 | 6.5 | 0/6 (0%) | 0-39% | 799 | none correct | 1.5 | 0 |
| claude-opus-5 | 6 | 7.5 | 6.9 | 6.2 | 6.4 | 6.8 | 0/6 (0%) | 0-39% | 840 | none correct | 0.2 | 0 |
| claude-opus-5-5 | 6 | 7.5 | 6.8 | 5.8 | 5.9 | 6.7 | 0/6 (0%) | 0-39% | 1,782 | none correct | 1.0 | 0 |
| claude-fable-5 | 6 | 8.6 | 6.9 | 6.3 | 5.9 | 6.7 | 0/6 (0%) | 0-39% | 787 | none correct | 0.7 | 0 |
| claude-fable-5-1 | 6 | 7.8 | 6.8 | 5.8 | 5.8 | 6.6 | 0/6 (0%) | 0-39% | 1,558 | none correct | 1.5 | 0 |
| claude-fable-5-2 | 6 | 7.7 | 7.2 | 6.1 | 6.3 | 7.1 | 0/6 (0%) | 0-39% | 1,850 | none correct | 1.2 | 0 |

### roleplay (judged by panel)

| model | pieces | accuracy /10 | overall /10 | variety /10 | creativity /10 | engagement /10 | usable first try | 95% range | output tok per piece | tok per usable piece | judge spread | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 6 | 4.9 | 4.9 | 4.8 | 3.9 | 4.8 | 0/6 (0%) | 0-39% | 4,657 | none correct | 0.8 | 0 |
| claude-haiku-5-5 | 6 | 5.8 | 6.0 | 5.3 | 5.3 | 6.1 | 0/6 (0%) | 0-39% | 790 | none correct | 0.7 | 0 |
| claude-sonnet-4-6 | 6 | 6.9 | 6.8 | 5.8 | 5.9 | 6.8 | 0/6 (0%) | 0-39% | 122 | none correct | 1.2 | 0 |
| claude-sonnet-5 | 6 | 6.4 | 6.4 | 6.3 | 5.4 | 6.4 | 0/6 (0%) | 0-39% | 161 | none correct | 1.0 | 0 |
| claude-sonnet-5-5 | 6 | 6.0 | 6.0 | 5.3 | 5.2 | 6.0 | 0/6 (0%) | 0-39% | 383 | none correct | 0.7 | 0 |
| claude-opus-4-6 | 6 | 6.5 | 6.4 | 5.7 | 5.2 | 6.2 | 0/6 (0%) | 0-39% | 172 | none correct | 1.0 | 0 |
| claude-opus-4-7 | 6 | 6.7 | 6.9 | 5.9 | 6.2 | 7.1 | 0/6 (0%) | 0-39% | 218 | none correct | 0.8 | 0 |
| claude-opus-4-8 | 6 | 5.6 | 6.2 | 5.8 | 5.6 | 6.5 | 0/6 (0%) | 0-39% | 182 | none correct | 1.2 | 0 |
| claude-opus-5 | 6 | 6.8 | 7.1 | 6.3 | 6.2 | 7.1 | 0/6 (0%) | 0-39% | 227 | none correct | 0.5 | 0 |
| claude-opus-5-5 | 6 | 8.2 | 7.2 | 6.0 | 6.1 | 7.1 | 0/6 (0%) | 0-39% | 550 | none correct | 0.7 | 0 |
| claude-fable-5 | 6 | 7.1 | 6.6 | 5.9 | 5.8 | 6.6 | 0/6 (0%) | 0-39% | 232 | none correct | 0.8 | 0 |
| claude-fable-5-1 | 6 | 7.8 | 7.4 | 6.2 | 6.4 | 7.3 | 0/6 (0%) | 0-39% | 272 | none correct | 0.7 | 0 |
| claude-fable-5-2 | 6 | 8.2 | 7.5 | 6.3 | 6.4 | 7.3 | 0/6 (0%) | 0-39% | 571 | none correct | 1.0 | 0 |

### long_fiction (judged by panel)

| model | pieces | accuracy /10 | overall /10 | variety /10 | creativity /10 | engagement /10 | usable first try | 95% range | output tok per piece | tok per usable piece | judge spread | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 3 | 3.3 | 4.2 | 3.6 | 3.6 | 4.3 | 0/3 (0%) | 0-56% | 8,612 | none correct | 0.7 | 0 |
| claude-haiku-5-5 | 3 | 5.0 | 5.7 | 4.6 | 5.1 | 6.0 | 0/3 (0%) | 0-56% | 9,527 | none correct | 1.3 | 0 |
| claude-sonnet-4-6 | 3 | 6.1 | 6.0 | 4.4 | 5.2 | 5.8 | 0/3 (0%) | 0-56% | 3,454 | none correct | 1.0 | 0 |
| claude-sonnet-5 | 3 | 5.9 | 6.0 | 4.6 | 5.7 | 6.0 | 0/3 (0%) | 0-56% | 3,231 | none correct | 1.3 | 0 |
| claude-sonnet-5-5 | 3 | 6.8 | 6.5 | 5.5 | 5.7 | 6.5 | 0/3 (0%) | 0-56% | 4,569 | none correct | 0.3 | 0 |
| claude-opus-4-6 | 3 | 6.1 | 6.1 | 4.9 | 5.2 | 5.9 | 0/3 (0%) | 0-56% | 3,156 | none correct | 0.3 | 0 |
| claude-opus-4-7 | 3 | 7.0 | 6.7 | 5.1 | 6.1 | 6.7 | 0/3 (0%) | 0-56% | 3,985 | none correct | 1.3 | 0 |
| claude-opus-4-8 | 3 | 6.8 | 6.7 | 5.0 | 6.1 | 6.8 | 0/3 (0%) | 0-56% | 3,555 | none correct | 1.0 | 0 |
| claude-opus-5 | 3 | 6.0 | 7.0 | 5.8 | 7.0 | 7.0 | 0/3 (0%) | 0-56% | 3,984 | none correct | 0.0 | 0 |
| claude-opus-5-5 | 3 | 6.7 | 6.7 | 5.3 | 5.8 | 6.5 | 0/3 (0%) | 0-56% | 5,252 | none correct | 0.7 | 0 |
| claude-fable-5 | 3 | 7.2 | 7.0 | 5.3 | 6.8 | 7.0 | 0/3 (0%) | 0-56% | 4,158 | none correct | 0.0 | 0 |
| claude-fable-5-1 | 3 | 7.6 | 7.4 | 5.9 | 6.6 | 7.4 | 0/3 (0%) | 0-56% | 4,458 | none correct | 1.0 | 0 |
| claude-fable-5-2 | 3 | 8.7 | 7.6 | 6.0 | 6.7 | 7.3 | 0/3 (0%) | 0-56% | 6,718 | none correct | 1.0 | 0 |

### long_context_writing (judged by panel)

| model | pieces | accuracy /10 | overall /10 | variety /10 | creativity /10 | engagement /10 | usable first try | 95% range | output tok per piece | tok per usable piece | judge spread | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 1 | 5.0 | 4.7 | 4.3 | 3.7 | 4.3 | 0/1 (0%) | 0-79% | 1,605 | none correct | 1.0 | 0 |
| claude-haiku-5-5 | 1 | 7.0 | 6.3 | 4.7 | 5.7 | 6.0 | 0/1 (0%) | 0-79% | 1,848 | none correct | 1.0 | 0 |
| claude-sonnet-4-6 | 1 | 5.3 | 5.3 | 4.3 | 4.7 | 4.7 | 0/1 (0%) | 0-79% | 1,808 | none correct | 1.0 | 0 |
| claude-sonnet-5 | 1 | 4.0 | 5.0 | 4.7 | 5.0 | 5.0 | 0/1 (0%) | 0-79% | 1,377 | none correct | 0.0 | 0 |
| claude-sonnet-5-5 | 1 | 7.0 | 6.0 | 5.0 | 5.0 | 5.5 | 0/1 (0%) | 0-79% | 1,189 | none correct | 0.0 | 0 |
| claude-opus-4-6 | 1 | 5.0 | 5.0 | 4.3 | 5.0 | 4.7 | 0/1 (0%) | 0-79% | 1,669 | none correct | 0.0 | 0 |
| claude-opus-4-7 | 1 | 7.3 | 6.3 | 5.0 | 5.7 | 5.3 | 0/1 (0%) | 0-79% | 1,490 | none correct | 1.0 | 0 |
| claude-opus-4-8 | 1 | 6.3 | 6.0 | 5.3 | 5.0 | 5.0 | 0/1 (0%) | 0-79% | 2,080 | none correct | 0.0 | 0 |
| claude-opus-5 | 1 | 8.5 | 6.5 | 5.5 | 5.5 | 5.0 | 0/1 (0%) | 0-79% | 1,372 | none correct | 1.0 | 0 |
| claude-opus-5-5 | 1 | 5.0 | 6.5 | 5.5 | 6.0 | 6.5 | 0/1 (0%) | 0-79% | 1,803 | none correct | 1.0 | 0 |
| claude-fable-5 | 1 | 7.0 | 6.7 | 5.7 | 6.0 | 6.3 | 0/1 (0%) | 0-79% | 1,760 | none correct | 1.0 | 0 |
| claude-fable-5-1 | 1 | 6.3 | 6.7 | 5.3 | 6.0 | 6.3 | 0/1 (0%) | 0-79% | 2,000 | none correct | 1.0 | 0 |
| claude-fable-5-2 | 1 | 8.3 | 7.3 | 6.0 | 6.3 | 6.3 | 0/1 (0%) | 0-79% | 2,779 | none correct | 1.0 | 0 |

### architecture (judged by panel)

| model | pieces | accuracy /10 | overall /10 | variety /10 | creativity /10 | engagement /10 | usable first try | 95% range | output tok per piece | tok per usable piece | judge spread | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 4 | 3.5 | 4.0 | n/a | n/a | n/a | 0/4 (0%) | 0-49% | 3,015 | none correct | 0.8 | 0 |
| claude-haiku-5-5 | 4 | 8.2 | 7.2 | n/a | n/a | n/a | 1/4 (25%) | 5-70% | 5,378 | 21,514 | 1.5 | 0 |
| claude-sonnet-4-6 | 4 | 4.3 | 4.9 | n/a | n/a | n/a | 0/4 (0%) | 0-49% | 1,339 | none correct | 1.2 | 0 |
| claude-sonnet-5 | 4 | 6.5 | 5.8 | n/a | n/a | n/a | 0/4 (0%) | 0-49% | 2,186 | none correct | 1.2 | 0 |
| claude-sonnet-5-5 | 4 | 8.8 | 6.1 | n/a | n/a | n/a | 0/4 (0%) | 0-49% | 2,554 | none correct | 0.8 | 0 |
| claude-opus-4-6 | 4 | 6.0 | 5.7 | n/a | n/a | n/a | 0/4 (0%) | 0-49% | 1,266 | none correct | 0.5 | 0 |
| claude-opus-4-7 | 4 | 7.2 | 7.0 | n/a | n/a | n/a | 2/4 (50%) | 15-85% | 1,762 | 3,523 | 0.8 | 0 |
| claude-opus-4-8 | 4 | 6.9 | 6.9 | n/a | n/a | n/a | 2/4 (50%) | 15-85% | 1,803 | 3,606 | 1.2 | 0 |
| claude-opus-5 | 4 | 6.9 | 5.9 | n/a | n/a | n/a | 0/4 (0%) | 0-49% | 2,131 | none correct | 0.2 | 0 |
| claude-opus-5-5 | 4 | 8.4 | 6.5 | n/a | n/a | n/a | 1/4 (25%) | 5-70% | 3,050 | 12,199 | 1.0 | 0 |
| claude-fable-5 | 4 | 7.5 | 7.1 | n/a | n/a | n/a | 2/4 (50%) | 15-85% | 1,995 | 3,990 | 1.5 | 0 |
| claude-fable-5-1 | 4 | 7.5 | 6.8 | n/a | n/a | n/a | 2/4 (50%) | 15-85% | 2,066 | 4,132 | 1.0 | 0 |
| claude-fable-5-2 | 4 | 8.5 | 7.0 | n/a | n/a | n/a | 2/4 (50%) | 15-85% | 3,590 | 7,180 | 1.0 | 0 |

## Effort: high


### build (objective)

| model | correct | 95% range | output tok per correct | cost per correct | output tok per attempt | design doc /10 | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 1/2 (50%) | 9-91% | 50,451 | $0.4005 | 25,226 | n/a | 0 |
| claude-haiku-5-5 | 2/2 (100%) | 34-100% | 24,634 | $0.0179 | 24,634 | n/a | 0 |
| claude-sonnet-4-6 | 2/2 (100%) | 34-100% | 20,310 | $0.4710 | 20,310 | n/a | 0 |
| claude-sonnet-5 | 2/2 (100%) | 34-100% | 16,893 | $0.2712 | 16,893 | n/a | 0 |
| claude-sonnet-5-5 | 2/2 (100%) | 34-100% | 9,103 | $0.1291 | 9,103 | n/a | 0 |
| claude-opus-4-6 | 2/2 (100%) | 34-100% | 17,555 | $0.7173 | 17,555 | n/a | 0 |
| claude-opus-4-7 | 2/2 (100%) | 34-100% | 11,628 | $0.4519 | 11,628 | n/a | 0 |
| claude-opus-4-8 | 2/2 (100%) | 34-100% | 15,258 | $0.5739 | 15,258 | n/a | 0 |
| claude-opus-5 | 2/2 (100%) | 34-100% | 19,868 | $0.7291 | 19,868 | n/a | 0 |
| claude-opus-5-5 | 2/2 (100%) | 34-100% | 11,334 | $0.3222 | 11,334 | n/a | 0 |
| claude-fable-5 | 2/2 (100%) | 34-100% | 8,520 | $0.6722 | 8,520 | n/a | 0 |
| claude-fable-5-1 | 2/2 (100%) | 34-100% | 8,629 | $0.6223 | 8,629 | n/a | 0 |
| claude-fable-5-2 | 2/2 (100%) | 34-100% | 30,598 | $1.7160 | 30,598 | n/a | 0 |

### build_shell (objective)

| model | correct | 95% range | output tok per correct | cost per correct | output tok per attempt | design doc /10 | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 1/2 (50%) | 9-91% | 74,241 | $0.7509 | 37,120 | n/a | 0 |
| claude-haiku-5-5 | 2/2 (100%) | 34-100% | 33,791 | $0.0281 | 33,791 | n/a | 0 |
| claude-sonnet-4-6 | 2/2 (100%) | 34-100% | 40,294 | $1.0434 | 40,294 | n/a | 0 |
| claude-sonnet-5 | 2/2 (100%) | 34-100% | 20,848 | $0.4488 | 20,848 | n/a | 0 |
| claude-sonnet-5-5 | 2/2 (100%) | 34-100% | 17,377 | $0.2715 | 17,377 | n/a | 0 |
| claude-opus-4-6 | 2/2 (100%) | 34-100% | 10,686 | $0.5622 | 10,686 | n/a | 0 |
| claude-opus-4-7 | 2/2 (100%) | 34-100% | 17,884 | $0.8420 | 17,884 | n/a | 0 |
| claude-opus-4-8 | 2/2 (100%) | 34-100% | 15,762 | $0.7108 | 15,762 | n/a | 0 |
| claude-opus-5 | 2/2 (100%) | 34-100% | 33,878 | $1.7177 | 33,878 | n/a | 0 |
| claude-opus-5-5 | 2/2 (100%) | 34-100% | 14,056 | $0.4525 | 14,056 | n/a | 0 |
| claude-fable-5 | 2/2 (100%) | 34-100% | 13,447 | $1.2885 | 13,447 | n/a | 0 |
| claude-fable-5-1 | 2/2 (100%) | 34-100% | 11,562 | $0.9268 | 11,562 | n/a | 0 |
| claude-fable-5-2 | 2/2 (100%) | 34-100% | 62,017 | $3.7608 | 62,017 | n/a | 0 |

### coding (objective)

| model | correct | 95% range | output tok per correct | cost per correct | output tok per attempt | design doc /10 | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 5/5 (100%) | 57-100% | 2,127 | $0.0116 | 2,127 | n/a | 0 |
| claude-haiku-5-5 | 5/5 (100%) | 57-100% | 1,212 | $0.0010 | 1,212 | n/a | 0 |
| claude-sonnet-4-6 | 4/5 (80%) | 38-96% | 795 | $0.0233 | 636 | n/a | 0 |
| claude-sonnet-5 | 5/5 (100%) | 57-100% | 376 | $0.0120 | 376 | n/a | 0 |
| claude-sonnet-5-5 | 5/5 (100%) | 57-100% | 548 | $0.0075 | 548 | n/a | 0 |
| claude-opus-4-6 | 5/5 (100%) | 57-100% | 249 | $0.0139 | 249 | n/a | 0 |
| claude-opus-4-7 | 5/5 (100%) | 57-100% | 369 | $0.0195 | 369 | n/a | 0 |
| claude-opus-4-8 | 5/5 (100%) | 57-100% | 344 | $0.0250 | 344 | n/a | 0 |
| claude-opus-5 | 5/5 (100%) | 57-100% | 536 | $0.0298 | 536 | n/a | 0 |
| claude-opus-5-5 | 5/5 (100%) | 57-100% | 460 | $0.0130 | 460 | n/a | 0 |
| claude-fable-5 | 5/5 (100%) | 57-100% | 346 | $0.0498 | 346 | n/a | 0 |
| claude-fable-5-1 | 5/5 (100%) | 57-100% | 376 | $0.0280 | 376 | n/a | 0 |
| claude-fable-5-2 | 5/5 (100%) | 57-100% | 722 | $0.0359 | 722 | n/a | 0 |

### coding_hard (objective)

| model | correct | 95% range | output tok per correct | cost per correct | output tok per attempt | design doc /10 | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 15/15 (100%) | 80-100% | 5,333 | $0.0276 | 5,333 | n/a | 0 |
| claude-haiku-5-5 | 15/15 (100%) | 80-100% | 1,166 | $0.0010 | 1,166 | n/a | 0 |
| claude-sonnet-4-6 | 15/15 (100%) | 80-100% | 1,032 | $0.0203 | 1,032 | n/a | 0 |
| claude-sonnet-5 | 15/15 (100%) | 80-100% | 298 | $0.0068 | 298 | n/a | 0 |
| claude-sonnet-5-5 | 15/15 (100%) | 80-100% | 568 | $0.0067 | 568 | n/a | 0 |
| claude-opus-4-6 | 15/15 (100%) | 80-100% | 274 | $0.0146 | 274 | n/a | 0 |
| claude-opus-4-7 | 15/15 (100%) | 80-100% | 272 | $0.0180 | 272 | n/a | 0 |
| claude-opus-4-8 | 15/15 (100%) | 80-100% | 247 | $0.0166 | 247 | n/a | 0 |
| claude-opus-5 | 15/15 (100%) | 80-100% | 790 | $0.0302 | 790 | n/a | 0 |
| claude-opus-5-5 | 15/15 (100%) | 80-100% | 395 | $0.0109 | 395 | n/a | 0 |
| claude-fable-5 | 15/15 (100%) | 80-100% | 361 | $0.0366 | 361 | n/a | 0 |
| claude-fable-5-1 | 15/15 (100%) | 80-100% | 312 | $0.0209 | 312 | n/a | 0 |
| claude-fable-5-2 | 15/15 (100%) | 80-100% | 796 | $0.0359 | 796 | n/a | 0 |

### integration (objective)

| model | correct | 95% range | output tok per correct | cost per correct | output tok per attempt | design doc /10 | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 15/18 (83%) | 61-94% | 2,531 | $0.0305 | 37,969 | 5.0 | 0 |
| claude-haiku-5-5 | 18/18 (100%) | 82-100% | 6,433 | $0.0123 | 115,791 | 8.0 | 0 |
| claude-sonnet-4-6 | 18/18 (100%) | 82-100% | 2,250 | $0.0723 | 40,495 | 7.3 | 0 |
| claude-sonnet-5 | 18/18 (100%) | 82-100% | 2,223 | $0.0501 | 40,010 | 8.0 | 0 |
| claude-sonnet-5-5 | 18/18 (100%) | 82-100% | 1,260 | $0.0212 | 22,684 | 8.0 | 0 |
| claude-opus-4-6 | 18/18 (100%) | 82-100% | 2,086 | $0.0970 | 37,541 | 7.0 | 0 |
| claude-opus-4-7 | 18/18 (100%) | 82-100% | 1,329 | $0.0762 | 23,919 | 7.3 | 0 |
| claude-opus-4-8 | 18/18 (100%) | 82-100% | 1,133 | $0.0531 | 20,393 | 8.0 | 0 |
| claude-opus-5 | 18/18 (100%) | 82-100% | 2,770 | $0.1695 | 49,857 | 8.0 | 0 |
| claude-opus-5-5 | 18/18 (100%) | 82-100% | 1,786 | $0.0600 | 32,151 | 8.5 | 0 |
| claude-fable-5 | 18/18 (100%) | 82-100% | 1,639 | $0.1696 | 29,496 | 7.7 | 0 |
| claude-fable-5-1 | 18/18 (100%) | 82-100% | 2,116 | $0.1753 | 38,090 | 8.3 | 0 |
| claude-fable-5-2 | 18/18 (100%) | 82-100% | 4,812 | $0.3073 | 86,620 | 8.3 | 0 |

### long_context (objective)

| model | correct | 95% range | output tok per correct | cost per correct | output tok per attempt | design doc /10 | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 10/10 (100%) | 72-100% | 805 | $0.0422 | 8,052 | n/a | 0 |
| claude-haiku-5-5 | 10/10 (100%) | 72-100% | 150 | $0.0107 | 1,495 | n/a | 0 |
| claude-sonnet-4-6 | 10/10 (100%) | 72-100% | 81 | $0.1069 | 811 | n/a | 0 |
| claude-sonnet-5 | 10/10 (100%) | 72-100% | 14 | $0.0856 | 145 | n/a | 0 |
| claude-sonnet-5-5 | 9/10 (90%) | 60-98% | 38 | $0.0131 | 344 | n/a | 0 |
| claude-opus-4-6 | 10/10 (100%) | 72-100% | 32 | $0.1644 | 315 | n/a | 0 |
| claude-opus-4-7 | 10/10 (100%) | 72-100% | 14 | $0.2092 | 141 | n/a | 0 |
| claude-opus-4-8 | 10/10 (100%) | 72-100% | 14 | $0.2088 | 139 | n/a | 0 |
| claude-opus-5 | 10/10 (100%) | 72-100% | 26 | $0.2091 | 262 | n/a | 0 |
| claude-opus-5-5 | 10/10 (100%) | 72-100% | 36 | $0.0235 | 359 | n/a | 0 |
| claude-fable-5 | 10/10 (100%) | 72-100% | 32 | $0.3999 | 323 | n/a | 0 |
| claude-fable-5-1 | 10/10 (100%) | 72-100% | 35 | $0.0261 | 353 | n/a | 0 |
| claude-fable-5-2 | 10/10 (100%) | 72-100% | 42 | $0.0155 | 425 | n/a | 0 |

### reasoning (objective)

| model | correct | 95% range | output tok per correct | cost per correct | output tok per attempt | design doc /10 | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 7/7 (100%) | 65-100% | 2,571 | $0.0138 | 2,571 | n/a | 0 |
| claude-haiku-5-5 | 7/7 (100%) | 65-100% | 605 | $0.0007 | 605 | n/a | 0 |
| claude-sonnet-4-6 | 7/7 (100%) | 65-100% | 1,933 | $0.0380 | 1,933 | n/a | 0 |
| claude-sonnet-5 | 7/7 (100%) | 65-100% | 481 | $0.0129 | 481 | n/a | 0 |
| claude-sonnet-5-5 | 7/7 (100%) | 65-100% | 287 | $0.0049 | 287 | n/a | 0 |
| claude-opus-4-6 | 7/7 (100%) | 65-100% | 556 | $0.0215 | 556 | n/a | 0 |
| claude-opus-4-7 | 7/7 (100%) | 65-100% | 311 | $0.0178 | 311 | n/a | 0 |
| claude-opus-4-8 | 7/7 (100%) | 65-100% | 305 | $0.0237 | 305 | n/a | 0 |
| claude-opus-5 | 7/7 (100%) | 65-100% | 354 | $0.0249 | 354 | n/a | 0 |
| claude-opus-5-5 | 7/7 (100%) | 65-100% | 360 | $0.0110 | 360 | n/a | 0 |
| claude-fable-5 | 7/7 (100%) | 65-100% | 256 | $0.0445 | 256 | n/a | 0 |
| claude-fable-5-1 | 7/7 (100%) | 65-100% | 252 | $0.0219 | 252 | n/a | 0 |
| claude-fable-5-2 | 7/7 (100%) | 65-100% | 311 | $0.0195 | 311 | n/a | 0 |

### research (objective)

| model | correct | 95% range | output tok per correct | cost per correct | output tok per attempt | design doc /10 | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 3/3 (100%) | 44-100% | 538 | $0.0067 | 538 | n/a | 0 |
| claude-haiku-5-5 | 3/3 (100%) | 44-100% | 772 | $0.0218 | 772 | n/a | 0 |
| claude-sonnet-4-6 | 3/3 (100%) | 44-100% | 434 | $0.1378 | 434 | n/a | 0 |
| claude-sonnet-5 | 3/3 (100%) | 44-100% | 459 | $0.1088 | 459 | n/a | 0 |
| claude-sonnet-5-5 | 3/3 (100%) | 44-100% | 661 | $0.1099 | 661 | n/a | 0 |
| claude-opus-4-6 | 3/3 (100%) | 44-100% | 396 | $0.2115 | 396 | n/a | 0 |
| claude-opus-4-7 | 3/3 (100%) | 44-100% | 453 | $0.2332 | 453 | n/a | 0 |
| claude-opus-4-8 | 3/3 (100%) | 44-100% | 393 | $0.2740 | 393 | n/a | 0 |
| claude-opus-5 | 3/3 (100%) | 44-100% | 543 | $0.2979 | 543 | n/a | 0 |
| claude-opus-5-5 | 3/3 (100%) | 44-100% | 545 | $0.1701 | 545 | n/a | 0 |
| claude-fable-5 | 3/3 (100%) | 44-100% | 485 | $0.4808 | 485 | n/a | 0 |
| claude-fable-5-1 | 3/3 (100%) | 44-100% | 680 | $0.5034 | 680 | n/a | 0 |
| claude-fable-5-2 | 3/3 (100%) | 44-100% | 596 | $0.4986 | 596 | n/a | 0 |

### sql_engine (objective)

| model | correct | 95% range | output tok per correct | cost per correct | output tok per attempt | design doc /10 | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 45/68 (66%) | 54-76% | 1,576 | $0.0326 | 70,916 | 3.0 | 0 |
| claude-haiku-5-5 | 68/68 (100%) | 95-100% | 4,409 | $0.0274 | 299,802 | 5.7 | 0 |
| claude-sonnet-4-6 | 0/1 (0%) | 0-79% | none correct | none correct | 128,000 | n/a | 1 |
| claude-sonnet-5 | 68/68 (100%) | 95-100% | 1,411 | $0.0427 | 95,967 | 5.0 | 0 |
| claude-sonnet-5-5 | 68/68 (100%) | 95-100% | 3,880 | $0.0824 | 263,816 | 7.5 | 0 |
| claude-opus-4-6 | 68/68 (100%) | 95-100% | 678 | $0.0446 | 46,091 | 5.7 | 0 |
| claude-opus-4-7 | 68/68 (100%) | 95-100% | 685 | $0.0341 | 46,566 | 5.7 | 0 |
| claude-opus-4-8 | 67/68 (99%) | 92-100% | 1,567 | $0.1086 | 105,000 | 6.0 | 0 |
| claude-opus-5 | 0/1 (0%) | 0-79% | none correct | none correct | 0 | 5.0 | 1 |
| claude-opus-5-5 | 0/68 (0%) | 0-5% | none correct | none correct | 222,940 | 6.5 | 0 |
| claude-fable-5 | 0/1 (0%) | 0-79% | none correct | none correct | 0 | 7.3 | 1 |
| claude-fable-5-1 | 0/1 (0%) | 0-79% | none correct | none correct | 0 | 6.3 | 1 |
| claude-fable-5-2 | 0/1 (0%) | 0-79% | none correct | none correct | 0 | 8.0 | 1 |

### story_reading (objective)

| model | correct | 95% range | output tok per correct | cost per correct | output tok per attempt | design doc /10 | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 6/6 (100%) | 61-100% | 470 | $0.0040 | 470 | n/a | 0 |
| claude-haiku-5-5 | 6/6 (100%) | 61-100% | 365 | $0.0007 | 365 | n/a | 0 |
| claude-sonnet-4-6 | 6/6 (100%) | 61-100% | 242 | $0.0169 | 242 | n/a | 0 |
| claude-sonnet-5 | 5/6 (83%) | 44-97% | 131 | $0.0155 | 109 | n/a | 0 |
| claude-sonnet-5-5 | 6/6 (100%) | 61-100% | 223 | $0.0045 | 223 | n/a | 0 |
| claude-opus-4-6 | 6/6 (100%) | 61-100% | 80 | $0.0131 | 80 | n/a | 0 |
| claude-opus-4-7 | 6/6 (100%) | 61-100% | 71 | $0.0304 | 71 | n/a | 0 |
| claude-opus-4-8 | 6/6 (100%) | 61-100% | 140 | $0.0284 | 140 | n/a | 0 |
| claude-opus-5 | 6/6 (100%) | 61-100% | 231 | $0.0307 | 231 | n/a | 0 |
| claude-opus-5-5 | 6/6 (100%) | 61-100% | 214 | $0.0083 | 214 | n/a | 0 |
| claude-fable-5 | 6/6 (100%) | 61-100% | 146 | $0.0566 | 146 | n/a | 0 |
| claude-fable-5-1 | 6/6 (100%) | 61-100% | 125 | $0.0158 | 125 | n/a | 0 |
| claude-fable-5-2 | 6/6 (100%) | 61-100% | 237 | $0.0168 | 237 | n/a | 0 |

### quality (judged by panel)

| model | pieces | accuracy /10 | overall /10 | variety /10 | creativity /10 | engagement /10 | usable first try | 95% range | output tok per piece | tok per usable piece | judge spread | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 2 | 4.8 | 5.3 | n/a | n/a | n/a | 0/2 (0%) | 0-66% | 585 | none correct | 0.5 | 0 |
| claude-haiku-5-5 | 2 | 8.0 | 7.8 | n/a | n/a | n/a | 1/2 (50%) | 9-91% | 811 | 1,622 | 0.5 | 0 |
| claude-sonnet-4-6 | 2 | 6.2 | 6.3 | n/a | n/a | n/a | 0/2 (0%) | 0-66% | 524 | none correct | 0.5 | 0 |
| claude-sonnet-5 | 2 | 7.0 | 7.0 | n/a | n/a | n/a | 0/2 (0%) | 0-66% | 674 | none correct | 1.0 | 0 |
| claude-sonnet-5-5 | 2 | 7.2 | 7.0 | n/a | n/a | n/a | 1/2 (50%) | 9-91% | 668 | 1,337 | 0.0 | 0 |
| claude-opus-4-6 | 2 | 6.7 | 6.3 | n/a | n/a | n/a | 0/2 (0%) | 0-66% | 551 | none correct | 0.5 | 0 |
| claude-opus-4-7 | 2 | 6.2 | 6.7 | n/a | n/a | n/a | 0/2 (0%) | 0-66% | 640 | none correct | 0.5 | 0 |
| claude-opus-4-8 | 2 | 8.2 | 7.8 | n/a | n/a | n/a | 1/2 (50%) | 9-91% | 612 | 1,224 | 0.5 | 0 |
| claude-opus-5 | 2 | 7.2 | 7.0 | n/a | n/a | n/a | 0/2 (0%) | 0-66% | 663 | none correct | 1.0 | 0 |
| claude-opus-5-5 | 2 | 8.2 | 6.8 | n/a | n/a | n/a | 1/2 (50%) | 9-91% | 728 | 1,456 | 0.5 | 0 |
| claude-fable-5 | 2 | 7.2 | 7.0 | n/a | n/a | n/a | 0/2 (0%) | 0-66% | 638 | none correct | 1.0 | 0 |
| claude-fable-5-1 | 2 | 6.7 | 7.2 | n/a | n/a | n/a | 0/2 (0%) | 0-66% | 620 | none correct | 1.0 | 0 |
| claude-fable-5-2 | 2 | 8.2 | 7.3 | n/a | n/a | n/a | 2/2 (100%) | 34-100% | 692 | 692 | 1.0 | 0 |

### story_writing (judged by panel)

| model | pieces | accuracy /10 | overall /10 | variety /10 | creativity /10 | engagement /10 | usable first try | 95% range | output tok per piece | tok per usable piece | judge spread | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 6 | 5.4 | 4.4 | 4.5 | 3.7 | 4.6 | 0/6 (0%) | 0-39% | 5,827 | none correct | 0.5 | 0 |
| claude-haiku-5-5 | 6 | 8.2 | 6.8 | 5.9 | 5.7 | 6.6 | 0/6 (0%) | 0-39% | 4,542 | none correct | 1.0 | 0 |
| claude-sonnet-4-6 | 6 | 8.1 | 6.2 | 5.4 | 5.2 | 5.7 | 0/6 (0%) | 0-39% | 4,337 | none correct | 1.2 | 0 |
| claude-sonnet-5 | 6 | 7.3 | 6.1 | 5.6 | 5.3 | 6.1 | 0/6 (0%) | 0-39% | 741 | none correct | 1.3 | 0 |
| claude-sonnet-5-5 | 6 | 8.9 | 7.2 | 6.2 | 6.3 | 7.1 | 1/6 (17%) | 3-56% | 2,518 | 15,108 | 0.7 | 0 |
| claude-opus-4-6 | 6 | 6.8 | 6.1 | 5.6 | 5.3 | 5.8 | 0/6 (0%) | 0-39% | 1,546 | none correct | 0.7 | 0 |
| claude-opus-4-7 | 6 | 8.4 | 6.9 | 6.1 | 5.9 | 6.6 | 0/6 (0%) | 0-39% | 855 | none correct | 1.3 | 0 |
| claude-opus-4-8 | 6 | 8.4 | 6.8 | 5.8 | 5.9 | 6.7 | 0/6 (0%) | 0-39% | 824 | none correct | 1.3 | 0 |
| claude-opus-5 | 6 | 7.2 | 7.0 | 6.1 | 6.5 | 6.8 | 0/6 (0%) | 0-39% | 832 | none correct | 0.0 | 0 |
| claude-opus-5-5 | 6 | 8.3 | 7.4 | 6.2 | 6.4 | 7.2 | 0/6 (0%) | 0-39% | 3,075 | none correct | 1.2 | 0 |
| claude-fable-5 | 6 | 8.4 | 7.1 | 6.1 | 6.2 | 6.8 | 0/6 (0%) | 0-39% | 863 | none correct | 1.2 | 0 |
| claude-fable-5-1 | 6 | 8.0 | 7.1 | 5.9 | 6.4 | 7.0 | 0/6 (0%) | 0-39% | 2,160 | none correct | 0.8 | 0 |
| claude-fable-5-2 | 6 | 9.2 | 7.5 | 6.3 | 6.8 | 7.2 | 0/6 (0%) | 0-39% | 4,496 | none correct | 0.7 | 0 |

### story_guided (judged by panel)

| model | pieces | accuracy /10 | overall /10 | variety /10 | creativity /10 | engagement /10 | usable first try | 95% range | output tok per piece | tok per usable piece | judge spread | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-5-5 | 6 | 7.7 | 6.9 | 6.0 | 6.5 | 6.8 | 0/6 (0%) | 0-39% | 7,462 | none correct | 1.3 | 0 |
| claude-sonnet-5-5 | 6 | 7.4 | 7.3 | 6.9 | 7.7 | 7.5 | 3/6 (50%) | 19-81% | 3,826 | 7,653 | 0.3 | 0 |
| claude-opus-5 | 6 | 8.2 | 7.2 | 6.7 | 7.6 | 7.2 | 0/6 (0%) | 0-39% | 3,368 | none correct | 0.5 | 0 |
| claude-opus-5-5 | 6 | 8.1 | 7.6 | 6.7 | 7.5 | 7.8 | 2/6 (33%) | 10-70% | 3,790 | 11,369 | 0.8 | 0 |
| claude-fable-5-2 | 6 | 9.3 | 8.2 | 7.2 | 8.2 | 7.9 | 3/6 (50%) | 19-81% | 9,880 | 19,759 | 0.5 | 0 |

### roleplay (judged by panel)

| model | pieces | accuracy /10 | overall /10 | variety /10 | creativity /10 | engagement /10 | usable first try | 95% range | output tok per piece | tok per usable piece | judge spread | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 6 | 4.9 | 4.9 | 4.6 | 3.8 | 4.9 | 0/6 (0%) | 0-39% | 7,259 | none correct | 1.0 | 0 |
| claude-haiku-5-5 | 6 | 6.6 | 6.3 | 5.8 | 5.3 | 6.2 | 0/6 (0%) | 0-39% | 1,124 | none correct | 1.0 | 0 |
| claude-sonnet-4-6 | 6 | 7.1 | 6.9 | 6.2 | 5.7 | 6.7 | 0/6 (0%) | 0-39% | 245 | none correct | 0.8 | 0 |
| claude-sonnet-5 | 6 | 6.5 | 6.4 | 6.3 | 5.4 | 6.4 | 1/6 (17%) | 3-56% | 150 | 900 | 0.5 | 0 |
| claude-sonnet-5-5 | 6 | 6.0 | 6.1 | 5.5 | 5.4 | 6.2 | 0/6 (0%) | 0-39% | 668 | none correct | 0.5 | 0 |
| claude-opus-4-6 | 6 | 6.8 | 6.7 | 5.5 | 5.6 | 6.7 | 0/6 (0%) | 0-39% | 291 | none correct | 0.8 | 0 |
| claude-opus-4-7 | 6 | 7.2 | 6.9 | 5.9 | 5.9 | 6.7 | 0/6 (0%) | 0-39% | 252 | none correct | 1.2 | 0 |
| claude-opus-4-8 | 6 | 6.7 | 6.5 | 5.7 | 5.4 | 6.4 | 0/6 (0%) | 0-39% | 186 | none correct | 0.7 | 0 |
| claude-opus-5 | 6 | 7.0 | 7.0 | 6.1 | 6.4 | 7.2 | 0/6 (0%) | 0-39% | 289 | none correct | 1.0 | 0 |
| claude-opus-5-5 | 6 | 8.7 | 7.8 | 6.5 | 6.7 | 7.6 | 2/6 (33%) | 10-70% | 661 | 1,982 | 0.5 | 0 |
| claude-fable-5 | 6 | 7.2 | 6.8 | 5.8 | 5.7 | 6.4 | 0/6 (0%) | 0-39% | 265 | none correct | 0.3 | 0 |
| claude-fable-5-1 | 6 | 7.8 | 7.2 | 6.1 | 6.1 | 7.1 | 0/6 (0%) | 0-39% | 266 | none correct | 1.0 | 0 |
| claude-fable-5-2 | 6 | 8.3 | 7.5 | 6.4 | 6.3 | 7.1 | 0/6 (0%) | 0-39% | 871 | none correct | 0.5 | 0 |

### roleplay_session (judged by panel)

| model | pieces | accuracy /10 | overall /10 | variety /10 | creativity /10 | engagement /10 | usable first try | 95% range | output tok per piece | tok per usable piece | judge spread | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-5-5 | 4 | 5.8 | 5.7 | 3.8 | 5.2 | 5.6 | 0/4 (0%) | 0-49% | 16,131 | none correct | 1.0 | 0 |
| claude-sonnet-5-5 | 4 | 8.0 | 6.5 | 4.5 | 5.8 | 6.2 | 0/4 (0%) | 0-49% | 10,477 | none correct | 0.5 | 0 |
| claude-opus-5 | 4 | 7.6 | 6.9 | 4.4 | 6.4 | 6.5 | 0/4 (0%) | 0-49% | 4,609 | none correct | 0.8 | 0 |
| claude-opus-5-5 | 4 | 8.1 | 7.4 | 5.1 | 6.8 | 7.4 | 0/4 (0%) | 0-49% | 9,890 | none correct | 1.2 | 0 |
| claude-fable-5-1 | 4 | 7.5 | 7.2 | 5.2 | 6.6 | 7.4 | 0/4 (0%) | 0-49% | 5,054 | none correct | 0.5 | 0 |
| claude-fable-5-2 | 4 | 8.3 | 7.5 | 5.4 | 6.8 | 7.4 | 0/4 (0%) | 0-49% | 12,864 | none correct | 0.5 | 0 |

### long_fiction (judged by panel)

| model | pieces | accuracy /10 | overall /10 | variety /10 | creativity /10 | engagement /10 | usable first try | 95% range | output tok per piece | tok per usable piece | judge spread | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 3 | 4.7 | 4.1 | 3.1 | 3.4 | 4.1 | 0/3 (0%) | 0-56% | 12,236 | none correct | 1.0 | 0 |
| claude-haiku-5-5 | 3 | 6.1 | 6.1 | 4.6 | 5.1 | 5.9 | 0/3 (0%) | 0-56% | 13,235 | none correct | 0.7 | 0 |
| claude-sonnet-4-6 | 3 | 5.7 | 6.0 | 4.6 | 5.7 | 5.9 | 0/3 (0%) | 0-56% | 10,427 | none correct | 1.0 | 0 |
| claude-sonnet-5 | 3 | 6.1 | 6.0 | 4.3 | 5.4 | 5.8 | 0/3 (0%) | 0-56% | 3,746 | none correct | 1.0 | 0 |
| claude-sonnet-5-5 | 3 | 7.0 | 7.0 | 5.2 | 6.0 | 7.0 | 0/3 (0%) | 0-56% | 7,848 | none correct | 0.0 | 0 |
| claude-opus-4-6 | 3 | 6.7 | 6.2 | 4.9 | 5.4 | 6.2 | 0/3 (0%) | 0-56% | 3,812 | none correct | 0.7 | 0 |
| claude-opus-4-7 | 3 | 6.8 | 6.7 | 5.1 | 6.1 | 6.4 | 0/3 (0%) | 0-56% | 4,099 | none correct | 0.7 | 0 |
| claude-opus-4-8 | 3 | 7.6 | 7.0 | 5.2 | 6.1 | 7.0 | 0/3 (0%) | 0-56% | 4,050 | none correct | 1.0 | 0 |
| claude-opus-5 | 3 | 7.0 | 7.0 | 5.5 | 6.7 | 6.8 | 0/3 (0%) | 0-56% | 4,333 | none correct | 0.0 | 0 |
| claude-opus-5-5 | 3 | 7.7 | 7.2 | 5.7 | 6.3 | 7.2 | 0/3 (0%) | 0-56% | 7,229 | none correct | 0.3 | 0 |
| claude-fable-5 | 3 | 7.2 | 7.3 | 5.4 | 6.6 | 7.4 | 0/3 (0%) | 0-56% | 4,554 | none correct | 1.0 | 0 |
| claude-fable-5-1 | 3 | 6.7 | 7.2 | 5.2 | 6.6 | 7.2 | 0/3 (0%) | 0-56% | 4,522 | none correct | 0.7 | 0 |
| claude-fable-5-2 | 3 | 8.8 | 7.6 | 6.0 | 6.7 | 7.6 | 0/3 (0%) | 0-56% | 9,898 | none correct | 1.0 | 0 |

### long_context_writing (judged by panel)

| model | pieces | accuracy /10 | overall /10 | variety /10 | creativity /10 | engagement /10 | usable first try | 95% range | output tok per piece | tok per usable piece | judge spread | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 1 | 4.0 | 4.7 | 3.7 | 4.3 | 4.7 | 0/1 (0%) | 0-79% | 2,687 | none correct | 1.0 | 0 |
| claude-haiku-5-5 | 1 | 3.3 | 4.7 | 5.0 | 5.3 | 5.7 | 0/1 (0%) | 0-79% | 4,686 | none correct | 1.0 | 0 |
| claude-sonnet-4-6 | 1 | 3.3 | 4.0 | 4.0 | 4.0 | 4.0 | 0/1 (0%) | 0-79% | 6,583 | none correct | 0.0 | 0 |
| claude-sonnet-5 | 1 | 7.3 | 6.3 | 5.7 | 5.3 | 5.3 | 0/1 (0%) | 0-79% | 2,282 | none correct | 1.0 | 0 |
| claude-sonnet-5-5 | 1 | 7.0 | 7.0 | 5.5 | 6.5 | 7.5 | 0/1 (0%) | 0-79% | 2,775 | none correct | 2.0 | 0 |
| claude-opus-4-6 | 1 | 7.0 | 6.0 | 5.0 | 5.3 | 6.0 | 0/1 (0%) | 0-79% | 2,013 | none correct | 0.0 | 0 |
| claude-opus-4-7 | 1 | 5.3 | 5.7 | 4.3 | 5.3 | 5.7 | 0/1 (0%) | 0-79% | 1,478 | none correct | 1.0 | 0 |
| claude-opus-4-8 | 1 | 6.7 | 6.3 | 4.7 | 5.7 | 5.7 | 0/1 (0%) | 0-79% | 3,974 | none correct | 1.0 | 0 |
| claude-opus-5 | 1 | 7.0 | 7.0 | 6.0 | 6.0 | 6.5 | 0/1 (0%) | 0-79% | 1,458 | none correct | 0.0 | 0 |
| claude-opus-5-5 | 1 | 8.5 | 7.0 | 6.0 | 6.0 | 6.5 | 0/1 (0%) | 0-79% | 2,927 | none correct | 0.0 | 0 |
| claude-fable-5 | 1 | 8.0 | 6.3 | 5.7 | 5.7 | 6.0 | 0/1 (0%) | 0-79% | 3,378 | none correct | 1.0 | 0 |
| claude-fable-5-1 | 1 | 6.3 | 6.0 | 5.0 | 5.7 | 5.3 | 0/1 (0%) | 0-79% | 2,432 | none correct | 0.0 | 0 |
| claude-fable-5-2 | 1 | 8.7 | 7.3 | 6.3 | 6.7 | 7.3 | 0/1 (0%) | 0-79% | 4,696 | none correct | 1.0 | 0 |

### architecture (judged by panel)

| model | pieces | accuracy /10 | overall /10 | variety /10 | creativity /10 | engagement /10 | usable first try | 95% range | output tok per piece | tok per usable piece | judge spread | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-4-5 | 4 | 3.0 | 3.6 | n/a | n/a | n/a | 0/4 (0%) | 0-49% | 2,246 | none correct | 0.8 | 0 |
| claude-haiku-5-5 | 4 | 7.8 | 7.2 | n/a | n/a | n/a | 2/4 (50%) | 15-85% | 6,889 | 13,778 | 1.0 | 0 |
| claude-sonnet-4-6 | 4 | 5.0 | 5.3 | n/a | n/a | n/a | 0/4 (0%) | 0-49% | 2,105 | none correct | 1.5 | 0 |
| claude-sonnet-5 | 4 | 5.9 | 5.8 | n/a | n/a | n/a | 0/4 (0%) | 0-49% | 3,016 | none correct | 1.0 | 0 |
| claude-sonnet-5-5 | 4 | 8.9 | 6.9 | n/a | n/a | n/a | 1/4 (25%) | 5-70% | 8,150 | 32,599 | 0.8 | 0 |
| claude-opus-4-6 | 4 | 5.8 | 5.6 | n/a | n/a | n/a | 0/4 (0%) | 0-49% | 1,308 | none correct | 1.5 | 0 |
| claude-opus-4-7 | 4 | 7.1 | 7.0 | n/a | n/a | n/a | 2/4 (50%) | 15-85% | 1,824 | 3,648 | 0.8 | 0 |
| claude-opus-4-8 | 4 | 7.3 | 6.9 | n/a | n/a | n/a | 2/4 (50%) | 15-85% | 1,858 | 3,717 | 1.5 | 0 |
| claude-opus-5 | 4 | 7.4 | 6.9 | n/a | n/a | n/a | 2/4 (50%) | 15-85% | 3,043 | 6,086 | 0.2 | 0 |
| claude-opus-5-5 | 4 | 8.2 | 6.9 | n/a | n/a | n/a | 1/4 (25%) | 5-70% | 6,396 | 25,586 | 1.2 | 0 |
| claude-fable-5 | 4 | 7.5 | 6.7 | n/a | n/a | n/a | 2/4 (50%) | 15-85% | 2,080 | 4,159 | 1.5 | 0 |
| claude-fable-5-1 | 4 | 7.9 | 7.1 | n/a | n/a | n/a | 2/4 (50%) | 15-85% | 2,675 | 5,350 | 1.5 | 0 |
| claude-fable-5-2 | 4 | 8.3 | 7.4 | n/a | n/a | n/a | 2/4 (50%) | 15-85% | 10,118 | 20,237 | 1.2 | 0 |

## Effort: workflow


### build_shell (objective)

| model | correct | 95% range | output tok per correct | cost per correct | output tok per attempt | design doc /10 | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| routed:haiku-5-5-sized | 1/1 (100%) | 21-100% | 14,163 | $0.0157 | 14,163 | n/a | 0 |
| routed:haiku-5-5-all | 1/1 (100%) | 21-100% | 32,374 | $0.0278 | 32,374 | n/a | 0 |
| routed:sonnet-5-5-sized | 1/1 (100%) | 21-100% | 8,830 | $0.1950 | 8,830 | n/a | 0 |
| routed:sonnet-5-5-all | 1/1 (100%) | 21-100% | 49,445 | $0.1115 | 49,445 | n/a | 0 |
| routed:opus-5-5-sized | 1/1 (100%) | 21-100% | 8,765 | $0.3828 | 8,765 | n/a | 0 |
| routed:opus-5-5-all | 1/1 (100%) | 21-100% | 39,108 | $0.1719 | 39,108 | n/a | 0 |
| routed:opus-5-5-firm | 2/2 (100%) | 34-100% | 34,922 | $0.1731 | 34,922 | n/a | 0 |
| routed:sonnet-5-5-firm | 2/2 (100%) | 34-100% | 35,500 | $0.1050 | 35,500 | n/a | 0 |

### coding_hard (objective)

| model | correct | 95% range | output tok per correct | cost per correct | output tok per attempt | design doc /10 | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| routed:haiku-5-5-sized | 5/5 (100%) | 57-100% | 646 | $0.0009 | 646 | n/a | 0 |
| routed:haiku-5-5-all | 5/5 (100%) | 57-100% | 2,974 | $0.0029 | 2,974 | n/a | 0 |
| routed:sonnet-5-5-sized | 5/5 (100%) | 57-100% | 263 | $0.0110 | 263 | n/a | 0 |
| routed:sonnet-5-5-all | 5/5 (100%) | 57-100% | 2,499 | $0.0320 | 2,499 | n/a | 0 |
| routed:opus-5-5-sized | 5/5 (100%) | 57-100% | 263 | $0.0219 | 263 | n/a | 0 |
| routed:opus-5-5-all | 5/5 (100%) | 57-100% | 2,127 | $0.0416 | 2,127 | n/a | 0 |
| routed:opus-5-5-firm | 10/10 (100%) | 72-100% | 604 | $0.0257 | 604 | n/a | 0 |
| routed:sonnet-5-5-firm | 10/10 (100%) | 72-100% | 290 | $0.0103 | 290 | n/a | 0 |

### integration (objective)

| model | correct | 95% range | output tok per correct | cost per correct | output tok per attempt | design doc /10 | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| routed:haiku-5-5-sized | 18/18 (100%) | 82-100% | 2,677 | $0.0024 | 48,192 | 7.7 | 0 |
| routed:haiku-5-5-all | 18/18 (100%) | 82-100% | 3,616 | $0.0028 | 65,079 | 6.0 | 0 |
| routed:sonnet-5-5-sized | 18/18 (100%) | 82-100% | 763 | $0.0160 | 13,733 | 7.5 | 0 |
| routed:sonnet-5-5-all | 18/18 (100%) | 82-100% | 3,740 | $0.0117 | 67,317 | 8.5 | 0 |
| routed:opus-5-5-sized | 18/18 (100%) | 82-100% | 641 | $0.0282 | 11,542 | 7.5 | 0 |
| routed:opus-5-5-all | 18/18 (100%) | 82-100% | 3,809 | $0.0110 | 68,557 | 8.5 | 0 |
| cheap-escalate | 54/54 (100%) | 93-100% | 2,214 | $0.0019 | 39,855 | n/a | 0 |
| cheap-only | 54/54 (100%) | 93-100% | 2,922 | $0.0026 | 52,595 | n/a | 0 |
| design-first | 54/54 (100%) | 93-100% | 2,549 | $0.0151 | 45,874 | n/a | 0 |
| strong-only | 54/54 (100%) | 93-100% | 746 | $0.0267 | 13,433 | n/a | 0 |
| routed:opus-5-5-firm | 36/36 (100%) | 90-100% | 3,281 | $0.0106 | 59,054 | 8.2 | 0 |
| routed:sonnet-5-5-firm | 36/36 (100%) | 90-100% | 1,933 | $0.0122 | 34,800 | 8.0 | 0 |

### research (objective)

| model | correct | 95% range | output tok per correct | cost per correct | output tok per attempt | design doc /10 | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| routed:haiku-5-5-sized | 3/3 (100%) | 44-100% | 598 | $0.0013 | 598 | n/a | 0 |
| routed:haiku-5-5-all | 3/3 (100%) | 44-100% | 1,518 | $0.0100 | 1,518 | n/a | 0 |
| routed:sonnet-5-5-sized | 3/3 (100%) | 44-100% | 311 | $0.0174 | 311 | n/a | 0 |
| routed:sonnet-5-5-all | 3/3 (100%) | 44-100% | 1,279 | $0.0324 | 1,279 | n/a | 0 |
| routed:opus-5-5-sized | 3/3 (100%) | 44-100% | 415 | $0.0369 | 415 | n/a | 0 |
| routed:opus-5-5-all | 3/3 (100%) | 44-100% | 1,610 | $0.0583 | 1,610 | n/a | 0 |

### sql_engine (objective)

| model | correct | 95% range | output tok per correct | cost per correct | output tok per attempt | design doc /10 | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| routed:haiku-5-5-sized | 68/68 (100%) | 95-100% | 2,143 | $0.0049 | 145,712 | 5.7 | 0 |
| routed:haiku-5-5-all | 67/68 (99%) | 92-100% | 2,308 | $0.0049 | 154,630 | 7.0 | 0 |
| routed:sonnet-5-5-sized | 68/68 (100%) | 95-100% | 621 | $0.0100 | 42,198 | 7.5 | 0 |
| routed:sonnet-5-5-all | 68/68 (100%) | 95-100% | 2,044 | $0.0057 | 139,012 | 5.5 | 0 |
| routed:opus-5-5-sized | 68/68 (100%) | 95-100% | 449 | $0.0152 | 30,557 | 6.5 | 0 |
| routed:opus-5-5-all | 68/68 (100%) | 95-100% | 3,162 | $0.0187 | 215,017 | 6.0 | 0 |
| strong-only | 68/68 (100%) | 95-100% | 524 | $0.0170 | 35,625 | n/a | 0 |
| routed:opus-5-5-firm | 136/136 (100%) | 97-100% | 2,755 | $0.0120 | 187,355 | 6.8 | 0 |
| routed:sonnet-5-5-firm | 68/136 (50%) | 42-58% | 4,279 | $0.0118 | 145,484 | 6.0 | 0 |

### story_writing (judged by panel)

| model | pieces | accuracy /10 | overall /10 | variety /10 | creativity /10 | engagement /10 | usable first try | 95% range | output tok per piece | tok per usable piece | judge spread | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| loop:fable-5-2+fable-5-2 | 6 | 9.1 | 7.9 | 7.1 | 7.8 | 8.0 | 2/6 (33%) | 10-70% | 13,695 | 41,085 | 1.2 | 0 |
| loop:haiku-5-5+fable-5-2 | 6 | 7.9 | 6.6 | 5.9 | 5.8 | 6.3 | 0/6 (0%) | 0-39% | 27,875 | none correct | 1.3 | 0 |
| loop:haiku-5-5+haiku-5-5 | 6 | 8.4 | 6.9 | 6.3 | 6.0 | 6.7 | 0/6 (0%) | 0-39% | 27,408 | none correct | 1.2 | 0 |
| loop:opus-5-5+fable-5-2 | 6 | 7.9 | 7.4 | 6.8 | 7.0 | 7.5 | 0/6 (0%) | 0-39% | 7,549 | none correct | 1.2 | 0 |
| routed:haiku-5-5-sized | 2 | 7.8 | 6.5 | 6.0 | 5.7 | 6.5 | 0/2 (0%) | 0-66% | 3,753 | none correct | 1.5 | 0 |
| routed:haiku-5-5-all | 2 | 8.5 | 7.5 | 6.5 | 7.0 | 7.5 | 0/2 (0%) | 0-66% | 8,164 | none correct | 1.0 | 0 |
| routed:sonnet-5-5-sized | 2 | 8.8 | 7.0 | 6.0 | 6.2 | 6.8 | 0/2 (0%) | 0-66% | 1,334 | none correct | 1.0 | 0 |
| routed:sonnet-5-5-all | 2 | 8.0 | 7.5 | 6.0 | 7.5 | 7.5 | 0/2 (0%) | 0-66% | 8,920 | none correct | 0.0 | 0 |
| routed:opus-5-5-sized | 2 | 7.8 | 6.8 | 6.2 | 5.8 | 6.8 | 0/2 (0%) | 0-66% | 951 | none correct | 1.5 | 0 |
| routed:opus-5-5-all | 2 | 7.8 | 7.5 | 6.2 | 7.2 | 7.5 | 0/2 (0%) | 0-66% | 3,991 | none correct | 1.0 | 0 |

### roleplay (judged by panel)

| model | pieces | accuracy /10 | overall /10 | variety /10 | creativity /10 | engagement /10 | usable first try | 95% range | output tok per piece | tok per usable piece | judge spread | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| loop:fable-5-2+fable-5-2 | 6 | 8.9 | 8.0 | 7.1 | 7.4 | 7.9 | 3/6 (50%) | 19-81% | 5,985 | 11,970 | 0.0 | 0 |
| loop:haiku-5-5+fable-5-2 | 6 | 7.1 | 6.8 | 6.1 | 6.0 | 6.7 | 0/6 (0%) | 0-39% | 9,817 | none correct | 0.7 | 0 |
| loop:haiku-5-5+haiku-5-5 | 6 | 7.8 | 7.2 | 6.3 | 6.7 | 6.9 | 0/6 (0%) | 0-39% | 10,680 | none correct | 0.7 | 0 |
| loop:opus-5-5+fable-5-2 | 6 | 8.4 | 7.8 | 7.0 | 7.1 | 7.8 | 4/6 (67%) | 30-90% | 5,268 | 7,902 | 0.3 | 0 |

### long_fiction (judged by panel)

| model | pieces | accuracy /10 | overall /10 | variety /10 | creativity /10 | engagement /10 | usable first try | 95% range | output tok per piece | tok per usable piece | judge spread | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| routed:haiku-5-5-sized | 1 | 6.0 | 6.7 | 5.3 | 6.0 | 6.7 | 0/1 (0%) | 0-79% | 21,677 | none correct | 1.0 | 0 |
| routed:haiku-5-5-all | 1 | 8.5 | 7.5 | 6.0 | 6.5 | 7.5 | 0/1 (0%) | 0-79% | 20,177 | none correct | 1.0 | 0 |
| routed:sonnet-5-5-sized | 1 | 6.5 | 7.0 | 6.0 | 6.0 | 7.0 | 0/1 (0%) | 0-79% | 4,294 | none correct | 0.0 | 0 |
| routed:sonnet-5-5-all | 1 | 8.0 | 8.0 | 6.0 | 7.0 | 8.0 | 0/1 (0%) | 0-79% | 16,451 | none correct | 0.0 | 0 |
| routed:opus-5-5-sized | 1 | 7.5 | 6.5 | 5.0 | 6.0 | 6.5 | 0/1 (0%) | 0-79% | 4,976 | none correct | 1.0 | 0 |
| routed:opus-5-5-all | 1 | 7.0 | 7.5 | 6.5 | 6.5 | 7.5 | 0/1 (0%) | 0-79% | 18,520 | none correct | 1.0 | 0 |

### architecture (judged by panel)

| model | pieces | accuracy /10 | overall /10 | variety /10 | creativity /10 | engagement /10 | usable first try | 95% range | output tok per piece | tok per usable piece | judge spread | failed calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| routed:haiku-5-5-sized | 2 | 7.5 | 6.8 | n/a | n/a | n/a | 0/2 (0%) | 0-66% | 8,382 | none correct | 1.5 | 0 |
| routed:haiku-5-5-all | 2 | 7.3 | 7.2 | n/a | n/a | n/a | 1/2 (50%) | 9-91% | 20,718 | 41,436 | 1.5 | 0 |
| routed:sonnet-5-5-sized | 2 | 8.0 | 6.5 | n/a | n/a | n/a | 0/2 (0%) | 0-66% | 3,400 | none correct | 1.0 | 0 |
| routed:sonnet-5-5-all | 2 | 7.8 | 6.8 | n/a | n/a | n/a | 1/2 (50%) | 9-91% | 11,692 | 23,384 | 1.5 | 0 |
| routed:opus-5-5-sized | 2 | 8.2 | 6.5 | n/a | n/a | n/a | 0/2 (0%) | 0-66% | 2,230 | none correct | 1.0 | 0 |
| routed:opus-5-5-all | 2 | 8.5 | 7.0 | n/a | n/a | n/a | 1/2 (50%) | 9-91% | 12,438 | 24,876 | 1.0 | 0 |
