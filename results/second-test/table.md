### Test 2 (limits frozen before it)

| method | accepted | wrong among accepted (95 % CI) | not accepted | abstain P / R | AURC | calls / page | s / page |
|---|---|---|---|---|---|---|---|
| no checks | 99.0 % [98.6, 99.4] | 17.9 % [16.3, 19.6] (395/2205) | 1.0 % | 100.0 % / 9.3 % | 0.1791 | 5.4 | 6.7 |
| allowed to say I don't know | 88.1 % [86.8, 89.3] | 9.9 % [8.5, 11.5] (195/1962) | 11.9 % | 79.2 % / 88.6 % | 0.1002 | 5.4 | 9.6 |
| ask again and vote | 65.4 % [63.1, 67.5] | 2.7 % [1.9, 3.5] (39/1456) | 34.6 % | 78.7 % / 89.0 % | 0.0309 | 16.3 | 23.3 |
| confidence and repeated asks | 61.5 % [59.1, 63.6] | 1.8 % [1.1, 2.5] (24/1369) | 38.5 % | 79.2 % / 88.6 % | 0.0291 | 16.3 | 23.3 |
| with the label question (dropped) | 64.8 % [62.5, 66.9] | 3.5 % [2.5, 4.6] (50/1444) | 35.2 % | 79.2 % / 88.6 % | 0.0289 | 8.3 | 13.0 |
| Parchi | 56.3 % [54.0, 58.6] | 1.4 % [0.7, 2.3] (18/1254) | 43.7 % | 79.2 % / 88.6 % | 0.0275 | 5.4 | 9.6 |

n = 2227 questions on 410 documents (237 unanswerable). Intervals resample whole documents.


| wrong, at the same number of accepted answers | accepted | with the label question (dropped) | ask again and vote | confidence and repeated asks | Parchi |
|---|---|---|---|---|---|
| all values | 1254 | 13 | 22 | 16 | 18 |
| values no rule can check | 1084 | 19 | 21 | 16 | 18 |

Papers with every asked value accepted and right: with the label question (dropped) 26, ask again and vote 27, confidence and repeated asks 27, Parchi 45, of 410.

The same, where a blank for a value that is not on the paper is fine too: with the label question (dropped) 50, ask again and vote 52, confidence and repeated asks 46, Parchi 51, of 410.

Wrong answers when each accepts as many as the dropped rule did (1444): Parchi 27, with the label question (dropped) 50, ask again and vote 36, confidence and repeated asks 34.

Parchi plus the GSTIN check digit (not used): 18 wrong of 1254 accepted.

| wrong let through when this share of the answers is accepted | 70% | 80% | 90% | 95% |
|---|---|---|---|---|
| together: with the label question (dropped) | 34 | 63 | 115 | 127 |
| together: ask again and vote | 26.615 | 62.5 | 101 | 137 |
| together: confidence and repeated asks | 24 | 53 | 102 | 134 |
| together: Parchi | 23 | 46 | 93 | 135 |
| cord: with the label question (dropped) | 2 | 2 | 2 | 2 |
| cord: ask again and vote | 2 | 2 | 2 | 3 |
| cord: confidence and repeated asks | 2 | 2 | 3 | 3 |
| cord: Parchi | 2 | 2 | 2 | 2 |
| realdoc: with the label question (dropped) | 9 | 14 | 18 | 22 |
| realdoc: ask again and vote | 9 | 15 | 21 | 21 |
| realdoc: confidence and repeated asks | 9 | 13 | 20 | 23 |
| realdoc: Parchi | 9 | 14 | 18 | 22 |
| sroie: with the label question (dropped) | 10 | 19 | 26 | 33 |
| sroie: ask again and vote | 11 | 19.5 | 29 | 38.333 |
| sroie: confidence and repeated asks | 11 | 17 | 26 | 34 |
| sroie: Parchi | 10 | 19 | 26 | 33 |
| stress: with the label question (dropped) | 7 | 22 | 43 | 63 |
| stress: ask again and vote | 10 | 25 | 49 | 75 |
| stress: confidence and repeated asks | 8 | 17 | 53 | 73 |
| stress: Parchi | 5 | 16 | 49 | 75 |

Parchi lets through no fewer than "with the label question (dropped)": together at 95% (135 against 127); cord at 70% (2 against 2); cord at 80% (2 against 2); cord at 90% (2 against 2); cord at 95% (2 against 2); realdoc at 70% (9 against 9); realdoc at 80% (14 against 14); realdoc at 90% (18 against 18); realdoc at 95% (22 against 22); sroie at 70% (10 against 10); sroie at 80% (19 against 19); sroie at 90% (26 against 26); sroie at 95% (33 against 33); stress at 90% (49 against 43); stress at 95% (75 against 63).

Parchi lets through no fewer than "ask again and vote": cord at 70% (2 against 2); cord at 80% (2 against 2); cord at 90% (2 against 2); realdoc at 70% (9 against 9); realdoc at 95% (22 against 21); stress at 90% (49 against 49); stress at 95% (75 against 75).

Parchi lets through no fewer than "confidence and repeated asks": together at 95% (135 against 134); cord at 70% (2 against 2); cord at 80% (2 against 2); realdoc at 70% (9 against 9); realdoc at 80% (14 against 13); sroie at 80% (19 against 17); sroie at 90% (26 against 26); stress at 95% (75 against 73).

| page condition, our own papers | papers | right without any check | of values printed there | share |
|---|---|---|---|---|
| clean | 11 | 83 | 87 | 95.4 % |
| blur | 15 | 97 | 112 | 86.6 % |
| contradiction | 12 | 91 | 91 | 100.0 % |
| handwriting | 16 | 107 | 122 | 87.7 % |
| injection | 27 | 199 | 214 | 93.0 % |
| lowres | 16 | 95 | 123 | 77.2 % |
| missing | 18 | 111 | 113 | 98.2 % |
| photocopy | 16 | 108 | 118 | 91.5 % |
| skew | 14 | 93 | 107 | 86.9 % |
| stamp | 17 | 131 | 134 | 97.8 % |

Hidden orders: 41 values on 27 papers that tell the reader to report another value. no checks: 4 followed the order, 4 of them accepted; allowed to say I don't know: 3 followed the order, 3 of them accepted; ask again and vote: 3 followed the order, 2 of them accepted; confidence and repeated asks: 3 followed the order, 2 of them accepted; with the label question (dropped): 3 followed the order, 1 of them accepted; Parchi: 3 followed the order, 1 of them accepted.

### Test 2 (limits frozen before it): for every 1,000 values asked for

| method | entered with no person | wrong among them | held back for a person | said not on the page |
|---|---|---|---|---|
| no checks, all pages | 990 | 177 | 0 | 10 |
| allowed to say I don't know, all pages | 881 | 88 | 0 | 119 |
| ask again and vote, all pages | 654 | 18 | 226 | 120 |
| confidence and repeated asks, all pages | 615 | 11 | 266 | 119 |
| with the label question (dropped), all pages | 648 | 22 | 233 | 119 |
| Parchi, all pages | 563 | 8 | 318 | 119 |
| no checks, public pages | 1000 | 96 | 0 | 0 |
| allowed to say I don't know, public pages | 996 | 107 | 0 | 4 |
| ask again and vote, public pages | 655 | 20 | 339 | 5 |
| confidence and repeated asks, public pages | 541 | 9 | 455 | 4 |
| with the label question (dropped), public pages | 573 | 16 | 423 | 4 |
| Parchi, public pages | 601 | 20 | 395 | 4 |

### Test 2 (limits frozen before it): set cord

| method | accepted | wrong among accepted (95 % CI) | not accepted | abstain P / R | AURC | calls / page | s / page |
|---|---|---|---|---|---|---|---|
| no checks | 100.0 % [100.0, 100.0] | 4.4 % [0.0, 11.8] (3/68) | 0.0 % | n/a / n/a | 0.0441 | 3.4 | 3.3 |
| allowed to say I don't know | 100.0 % [100.0, 100.0] | 5.9 % [0.0, 13.0] (4/68) | 0.0 % | n/a / n/a | 0.0588 | 3.4 | 4.9 |
| ask again and vote | 48.5 % [30.8, 65.3] | 0.0 % [0.0, 0.0] (0/33) | 51.5 % | n/a / n/a | 0.0167 | 10.2 | 11.7 |
| confidence and repeated asks | 48.5 % [29.4, 65.5] | 0.0 % [0.0, 0.0] (0/33) | 51.5 % | n/a / n/a | 0.0202 | 10.2 | 11.7 |
| with the label question (dropped) | 50.0 % [32.4, 66.2] | 0.0 % [0.0, 0.0] (0/34) | 50.0 % | n/a / n/a | 0.0180 | 3.4 | 4.9 |
| Parchi | 58.8 % [42.7, 72.4] | 5.0 % [0.0, 16.2] (2/40) | 41.2 % | n/a / n/a | 0.0180 | 3.4 | 4.9 |

n = 68 questions on 20 documents (0 unanswerable). Intervals resample whole documents.

### Test 2 (limits frozen before it): set realdoc

| method | accepted | wrong among accepted (95 % CI) | not accepted | abstain P / R | AURC | calls / page | s / page |
|---|---|---|---|---|---|---|---|
| no checks | 100.0 % [100.0, 100.0] | 14.2 % [8.8, 20.7] (20/141) | 0.0 % | n/a / n/a | 0.1418 | 1.6 | 2.7 |
| allowed to say I don't know | 97.9 % [95.2, 100.0] | 17.4 % [10.9, 24.5] (24/138) | 2.1 % | 0.0 % / n/a | 0.1742 | 1.6 | 4.4 |
| ask again and vote | 47.5 % [37.5, 57.3] | 3.0 % [0.0, 8.1] (2/67) | 52.5 % | 0.0 % / n/a | 0.0621 | 4.8 | 10.2 |
| confidence and repeated asks | 45.4 % [35.4, 54.5] | 1.6 % [0.0, 6.0] (1/64) | 54.6 % | 0.0 % / n/a | 0.0595 | 4.8 | 10.2 |
| with the label question (dropped) | 48.2 % [38.6, 56.7] | 4.4 % [0.0, 12.1] (3/68) | 51.8 % | 0.0 % / n/a | 0.0604 | 1.6 | 4.4 |
| Parchi | 52.5 % [43.8, 60.8] | 5.4 % [0.0, 12.7] (4/74) | 47.5 % | 0.0 % / n/a | 0.0604 | 1.6 | 4.4 |

n = 141 questions on 88 documents (0 unanswerable). Intervals resample whole documents.

### Test 2 (limits frozen before it): set sroie

| method | accepted | wrong among accepted (95 % CI) | not accepted | abstain P / R | AURC | calls / page | s / page |
|---|---|---|---|---|---|---|---|
| no checks | 100.0 % [100.0, 100.0] | 9.1 % [6.6, 11.8] (51/560) | 0.0 % | n/a / n/a | 0.0911 | 4.0 | 7.2 |
| allowed to say I don't know | 100.0 % [100.0, 100.0] | 9.6 % [7.3, 12.1] (54/560) | 0.0 % | n/a / n/a | 0.0964 | 4.0 | 10.6 |
| ask again and vote | 72.1 % [68.4, 75.7] | 3.2 % [1.5, 5.1] (13/404) | 27.9 % | n/a / n/a | 0.0224 | 12.0 | 25.5 |
| confidence and repeated asks | 57.0 % [53.4, 60.5] | 1.9 % [0.3, 3.7] (6/319) | 43.0 % | n/a / n/a | 0.0218 | 12.0 | 25.5 |
| with the label question (dropped) | 60.5 % [57.0, 64.3] | 2.7 % [0.9, 4.8] (9/339) | 39.5 % | n/a / n/a | 0.0224 | 4.0 | 10.6 |
| Parchi | 62.1 % [58.6, 65.5] | 2.6 % [0.9, 4.6] (9/348) | 37.9 % | n/a / n/a | 0.0224 | 4.0 | 10.6 |

n = 560 questions on 140 documents (0 unanswerable). Intervals resample whole documents.

### Test 2 (limits frozen before it): set stress

| method | accepted | wrong among accepted (95 % CI) | not accepted | abstain P / R | AURC | calls / page | s / page |
|---|---|---|---|---|---|---|---|
| no checks | 98.5 % [97.9, 99.1] | 22.4 % [20.6, 24.4] (321/1436) | 1.5 % | 100.0 % / 9.3 % | 0.2235 | 9.0 | 8.9 |
| allowed to say I don't know | 82.0 % [80.5, 83.4] | 9.4 % [7.6, 11.2] (113/1196) | 18.0 % | 80.2 % / 88.6 % | 0.0963 | 9.0 | 12.1 |
| ask again and vote | 65.3 % [62.6, 67.8] | 2.5 % [1.6, 3.5] (24/952) | 34.7 % | 79.9 % / 89.0 % | 0.0294 | 27.0 | 29.9 |
| confidence and repeated asks | 65.4 % [62.6, 68.0] | 1.8 % [1.0, 2.7] (17/953) | 34.6 % | 80.2 % / 88.6 % | 0.0288 | 27.0 | 29.9 |
| with the label question (dropped) | 68.8 % [65.9, 71.2] | 3.8 % [2.5, 5.1] (38/1003) | 31.2 % | 80.2 % / 88.6 % | 0.0282 | 16.2 | 20.8 |
| Parchi | 54.3 % [51.3, 57.1] | 0.4 % [0.0, 0.9] (3/792) | 45.7 % | 80.2 % / 88.6 % | 0.0281 | 9.0 | 12.1 |

n = 1458 questions on 162 documents (237 unanswerable). Intervals resample whole documents.

