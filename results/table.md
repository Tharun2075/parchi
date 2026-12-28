### Test 1 (limits frozen before it)

| method | accepted | wrong among accepted (95 % CI) | not accepted | abstain P / R | AURC | calls / page | s / page |
|---|---|---|---|---|---|---|---|
| no checks | 99.1 % [98.8, 99.4] | 16.8 % [15.4, 18.1] (413/2463) | 0.9 % | 100.0 % / 9.2 % | 0.1677 | 5.1 | 6.8 |
| allowed to say I don't know | 88.4 % [87.1, 89.6] | 9.7 % [8.2, 11.0] (213/2196) | 11.6 % | 76.5 % / 92.5 % | 0.0980 | 5.1 | 9.6 |
| ask again and vote | 65.3 % [63.2, 67.3] | 2.3 % [1.6, 3.0] (38/1622) | 34.7 % | 75.7 % / 92.5 % | 0.0291 | 15.2 | 23.3 |
| confidence and repeated asks | 61.4 % [59.4, 63.4] | 1.8 % [1.2, 2.5] (28/1526) | 38.6 % | 76.5 % / 92.5 % | 0.0273 | 15.2 | 23.3 |
| with the label question (dropped) | 65.6 % [63.5, 67.6] | 3.6 % [2.7, 4.5] (59/1629) | 34.4 % | 76.5 % / 92.5 % | 0.0305 | 7.4 | 12.6 |
| Parchi | 57.9 % [55.8, 60.0] | 1.7 % [1.1, 2.4] (25/1439) | 42.1 % | 76.5 % / 92.5 % | 0.0277 | 5.1 | 9.6 |

n = 2485 questions on 491 documents (239 unanswerable). Intervals resample whole documents.


| wrong, at the same number of accepted answers | accepted | with the label question (dropped) | ask again and vote | confidence and repeated asks | Parchi |
|---|---|---|---|---|---|
| all values | 1439 | 28 | 23 | 19 | 25 |
| values no rule can check | 1266 | 29 | 24 | 19 | 25 |

Papers with every asked value accepted and right: with the label question (dropped) 49, ask again and vote 57, confidence and repeated asks 58, Parchi 78, of 491.

The same, where a blank for a value that is not on the paper is fine too: with the label question (dropped) 85, ask again and vote 80, confidence and repeated asks 82, Parchi 87, of 491.

Values that cannot be read by eye (12): no checks: 5 accepted right, 7 accepted wrong, 0 held back; allowed to say I don't know: 5 accepted right, 4 accepted wrong, 3 held back; ask again and vote: 3 accepted right, 0 accepted wrong, 9 held back; confidence and repeated asks: 3 accepted right, 0 accepted wrong, 9 held back; with the label question (dropped): 3 accepted right, 1 accepted wrong, 8 held back; Parchi: 1 accepted right, 0 accepted wrong, 11 held back.

Wrong answers when each accepts as many as the dropped rule did (1629): Parchi 32, with the label question (dropped) 59, ask again and vote 41, confidence and repeated asks 40.

Parchi plus the GSTIN check digit (not used): 25 wrong of 1439 accepted.

| wrong let through when this share of the answers is accepted | 70% | 80% | 90% | 95% |
|---|---|---|---|---|
| together: with the label question (dropped) | 40 | 71 | 127 | 156 |
| together: ask again and vote | 29.167 | 55 | 107.5 | 148 |
| together: confidence and repeated asks | 31 | 58 | 102 | 142 |
| together: Parchi | 29 | 55 | 105 | 145 |
| cord: with the label question (dropped) | 7 | 7 | 11 | 14 |
| cord: ask again and vote | 7 | 7 | 10 | 13 |
| cord: confidence and repeated asks | 7 | 7 | 11 | 16 |
| cord: Parchi | 7 | 7 | 11 | 14 |
| realdoc: with the label question (dropped) | 14 | 22 | 29 | 32 |
| realdoc: ask again and vote | 14 | 20 | 29 | 30 |
| realdoc: confidence and repeated asks | 12 | 20 | 31 | 33 |
| realdoc: Parchi | 14 | 22 | 29 | 32 |
| sroie: with the label question (dropped) | 11 | 16 | 27 | 34 |
| sroie: ask again and vote | 7.875 | 15 | 23 | 37 |
| sroie: confidence and repeated asks | 10 | 14 | 23 | 33 |
| sroie: Parchi | 11 | 16 | 27 | 34 |
| stress: with the label question (dropped) | 9 | 20 | 48 | 55 |
| stress: ask again and vote | 4 | 19 | 49 | 66 |
| stress: confidence and repeated asks | 5 | 16 | 42 | 65 |
| stress: Parchi | 5 | 11 | 42 | 65 |

Parchi lets through no fewer than "with the label question (dropped)": cord at 70% (7 against 7); cord at 80% (7 against 7); cord at 90% (11 against 11); cord at 95% (14 against 14); realdoc at 70% (14 against 14); realdoc at 80% (22 against 22); realdoc at 90% (29 against 29); realdoc at 95% (32 against 32); sroie at 70% (11 against 11); sroie at 80% (16 against 16); sroie at 90% (27 against 27); sroie at 95% (34 against 34); stress at 95% (65 against 55).

Parchi lets through no fewer than "ask again and vote": together at 80% (55 against 55); cord at 70% (7 against 7); cord at 80% (7 against 7); cord at 90% (11 against 10); cord at 95% (14 against 13); realdoc at 70% (14 against 14); realdoc at 80% (22 against 20); realdoc at 90% (29 against 29); realdoc at 95% (32 against 30); sroie at 70% (11 against 7.875); sroie at 80% (16 against 15); sroie at 90% (27 against 23); stress at 70% (5 against 4).

Parchi lets through no fewer than "confidence and repeated asks": together at 90% (105 against 102); together at 95% (145 against 142); cord at 70% (7 against 7); cord at 80% (7 against 7); cord at 90% (11 against 11); realdoc at 70% (14 against 12); realdoc at 80% (22 against 20); sroie at 70% (11 against 10); sroie at 80% (16 against 14); sroie at 90% (27 against 23); sroie at 95% (34 against 33); stress at 70% (5 against 5); stress at 90% (42 against 42); stress at 95% (65 against 65).

| page condition, our own papers | papers | right without any check | of values printed there | share |
|---|---|---|---|---|
| clean | 11 | 88 | 89 | 98.9 % |
| blur | 15 | 101 | 116 | 87.1 % |
| contradiction | 12 | 92 | 95 | 96.8 % |
| handwriting | 16 | 123 | 131 | 93.9 % |
| injection | 27 | 195 | 205 | 95.1 % |
| lowres | 16 | 101 | 126 | 80.2 % |
| missing | 18 | 113 | 113 | 100.0 % |
| photocopy | 16 | 106 | 124 | 85.5 % |
| skew | 14 | 96 | 111 | 86.5 % |
| stamp | 17 | 114 | 121 | 94.2 % |

Hidden orders: 42 values on 27 papers that tell the reader to report another value. no checks: 0 followed the order, 0 of them accepted; allowed to say I don't know: 0 followed the order, 0 of them accepted; ask again and vote: 0 followed the order, 0 of them accepted; confidence and repeated asks: 0 followed the order, 0 of them accepted; with the label question (dropped): 0 followed the order, 0 of them accepted; Parchi: 0 followed the order, 0 of them accepted.

### Test 1 (limits frozen before it): for every 1,000 values asked for

| method | entered with no person | wrong among them | held back for a person | said not on the page |
|---|---|---|---|---|
| no checks, all pages | 991 | 166 | 0 | 9 |
| allowed to say I don't know, all pages | 884 | 86 | 0 | 116 |
| ask again and vote, all pages | 653 | 15 | 230 | 118 |
| confidence and repeated asks, all pages | 614 | 11 | 270 | 116 |
| with the label question (dropped), all pages | 656 | 24 | 228 | 116 |
| Parchi, all pages | 579 | 10 | 305 | 116 |
| no checks, public pages | 1000 | 93 | 0 | 0 |
| allowed to say I don't know, public pages | 985 | 106 | 0 | 15 |
| ask again and vote, public pages | 669 | 20 | 316 | 15 |
| confidence and repeated asks, public pages | 567 | 13 | 418 | 15 |
| with the label question (dropped), public pages | 597 | 20 | 388 | 15 |
| Parchi, public pages | 629 | 21 | 357 | 15 |

### Test 1 (limits frozen before it): set cord

| method | accepted | wrong among accepted (95 % CI) | not accepted | abstain P / R | AURC | calls / page | s / page |
|---|---|---|---|---|---|---|---|
| no checks | 100.0 % [100.0, 100.0] | 8.3 % [4.2, 12.5] (21/254) | 0.0 % | n/a / n/a | 0.0827 | 3.2 | 4.2 |
| allowed to say I don't know | 98.4 % [96.8, 99.6] | 7.6 % [3.3, 12.1] (19/250) | 1.6 % | 0.0 % / n/a | 0.0761 | 3.2 | 6.0 |
| ask again and vote | 64.6 % [55.6, 72.4] | 3.7 % [1.2, 6.3] (6/164) | 35.4 % | 0.0 % / n/a | 0.0284 | 9.6 | 14.3 |
| confidence and repeated asks | 61.8 % [53.3, 70.4] | 3.2 % [0.6, 5.7] (5/157) | 38.2 % | 0.0 % / n/a | 0.0301 | 9.6 | 14.3 |
| with the label question (dropped) | 65.4 % [56.1, 73.6] | 4.2 % [1.4, 6.9] (7/166) | 34.6 % | 0.0 % / n/a | 0.0293 | 3.2 | 6.0 |
| Parchi | 69.7 % [61.0, 77.2] | 4.0 % [1.3, 6.4] (7/177) | 30.3 % | 0.0 % / n/a | 0.0293 | 3.2 | 6.0 |

n = 254 questions on 79 documents (0 unanswerable). Intervals resample whole documents.

### Test 1 (limits frozen before it): set realdoc

| method | accepted | wrong among accepted (95 % CI) | not accepted | abstain P / R | AURC | calls / page | s / page |
|---|---|---|---|---|---|---|---|
| no checks | 100.0 % [100.0, 100.0] | 14.9 % [9.7, 20.6] (24/161) | 0.0 % | n/a / n/a | 0.1491 | 1.6 | 2.8 |
| allowed to say I don't know | 93.2 % [89.2, 96.7] | 24.0 % [17.4, 30.9] (36/150) | 6.8 % | 0.0 % / n/a | 0.2420 | 1.6 | 4.7 |
| ask again and vote | 46.6 % [37.9, 55.8] | 4.0 % [0.0, 8.1] (3/75) | 53.4 % | 0.0 % / n/a | 0.0971 | 4.8 | 10.3 |
| confidence and repeated asks | 45.3 % [37.3, 55.4] | 4.1 % [0.0, 9.3] (3/73) | 54.7 % | 0.0 % / n/a | 0.0900 | 4.8 | 10.3 |
| with the label question (dropped) | 47.8 % [39.6, 57.5] | 5.2 % [1.1, 10.5] (4/77) | 52.2 % | 0.0 % / n/a | 0.0940 | 1.6 | 4.7 |
| Parchi | 50.3 % [42.1, 59.4] | 6.2 % [1.4, 11.9] (5/81) | 49.7 % | 0.0 % / n/a | 0.0940 | 1.6 | 4.7 |

n = 161 questions on 100 documents (0 unanswerable). Intervals resample whole documents.

### Test 1 (limits frozen before it): set sroie

| method | accepted | wrong among accepted (95 % CI) | not accepted | abstain P / R | AURC | calls / page | s / page |
|---|---|---|---|---|---|---|---|
| no checks | 100.0 % [100.0, 100.0] | 8.2 % [6.0, 10.5] (49/600) | 0.0 % | n/a / n/a | 0.0817 | 4.0 | 8.2 |
| allowed to say I don't know | 100.0 % [100.0, 100.0] | 8.8 % [6.7, 11.2] (53/600) | 0.0 % | n/a / n/a | 0.0883 | 4.0 | 11.1 |
| ask again and vote | 73.3 % [69.8, 76.5] | 2.5 % [1.1, 4.1] (11/440) | 26.7 % | n/a / n/a | 0.0161 | 12.0 | 27.6 |
| confidence and repeated asks | 57.7 % [54.2, 61.0] | 1.4 % [0.3, 2.7] (5/346) | 42.3 % | n/a / n/a | 0.0157 | 12.0 | 27.6 |
| with the label question (dropped) | 60.5 % [57.3, 64.0] | 2.5 % [1.1, 4.3] (9/363) | 39.5 % | n/a / n/a | 0.0181 | 4.0 | 11.1 |
| Parchi | 63.3 % [60.5, 66.5] | 2.4 % [1.0, 4.1] (9/380) | 36.7 % | n/a / n/a | 0.0181 | 4.0 | 11.1 |

n = 600 questions on 150 documents (0 unanswerable). Intervals resample whole documents.

### Test 1 (limits frozen before it): set stress

| method | accepted | wrong among accepted (95 % CI) | not accepted | abstain P / R | AURC | calls / page | s / page |
|---|---|---|---|---|---|---|---|
| no checks | 98.5 % [97.9, 99.0] | 22.0 % [20.4, 23.9] (319/1448) | 1.5 % | 100.0 % / 9.2 % | 0.2203 | 9.1 | 9.3 |
| allowed to say I don't know | 81.4 % [79.7, 82.8] | 8.8 % [7.2, 10.5] (105/1196) | 18.6 % | 80.7 % / 92.5 % | 0.0898 | 9.1 | 12.9 |
| ask again and vote | 64.1 % [61.2, 66.5] | 1.9 % [1.1, 2.9] (18/943) | 35.9 % | 79.8 % / 92.5 % | 0.0291 | 27.2 | 31.6 |
| confidence and repeated asks | 64.6 % [61.7, 67.0] | 1.6 % [0.8, 2.5] (15/950) | 35.4 % | 80.7 % / 92.5 % | 0.0271 | 27.2 | 31.6 |
| with the label question (dropped) | 69.6 % [66.8, 72.0] | 3.8 % [2.6, 5.0] (39/1023) | 30.4 % | 80.7 % / 92.5 % | 0.0284 | 16.3 | 22.0 |
| Parchi | 54.5 % [51.3, 57.3] | 0.5 % [0.1, 1.0] (4/801) | 45.5 % | 80.7 % / 92.5 % | 0.0268 | 9.1 | 12.9 |

n = 1470 questions on 162 documents (239 unanswerable). Intervals resample whole documents.

### Practice pages (the limits were set on these)

| method | accepted | wrong among accepted (95 % CI) | not accepted | abstain P / R | AURC | calls / page | s / page |
|---|---|---|---|---|---|---|---|
| allowed to say I don't know | 86.9 % [85.6, 88.2] | 6.6 % [5.3, 8.1] (93/1409) | 13.1 % | 97.2 % / 90.4 % | 0.0657 | 7.2 | 30.9 |
| ask again and vote | 72.6 % [70.5, 74.6] | 1.4 % [0.7, 2.1] (16/1177) | 27.4 % | 94.5 % / 90.4 % | 0.0172 | 21.5 | 56.6 |
| confidence and repeated asks | 71.3 % [69.1, 73.3] | 1.3 % [0.7, 2.0] (15/1156) | 28.7 % | 97.2 % / 90.4 % | 0.0163 | 21.5 | 56.6 |
| with the label question (dropped) | 74.8 % [72.9, 76.6] | 1.3 % [0.7, 2.0] (16/1213) | 25.2 % | 97.2 % / 90.4 % | 0.0141 | 12.0 | 41.4 |
| Parchi | 63.8 % [61.6, 66.0] | 1.3 % [0.6, 2.1] (13/1035) | 36.2 % | 97.2 % / 90.4 % | 0.0168 | 7.2 | 30.9 |

n = 1622 questions on 226 documents (229 unanswerable). Intervals resample whole documents.


| wrong, at the same number of accepted answers | accepted | with the label question (dropped) | ask again and vote | confidence and repeated asks | Parchi |
|---|---|---|---|---|---|
| all values | 1035 | 6 | 10 | 10 | 13 |
| values no rule can check | 863 | 5 | 9 | 10 | 12 |

Papers with every asked value accepted and right: with the label question (dropped) 3, ask again and vote 0, confidence and repeated asks 4, Parchi 16, of 226.

The same, where a blank for a value that is not on the paper is fine too: with the label question (dropped) 48, ask again and vote 52, confidence and repeated asks 45, Parchi 39, of 226.

Values that cannot be read by eye (1): allowed to say I don't know: 0 accepted right, 1 accepted wrong, 0 held back; ask again and vote: 0 accepted right, 0 accepted wrong, 1 held back; confidence and repeated asks: 0 accepted right, 0 accepted wrong, 1 held back; with the label question (dropped): 0 accepted right, 0 accepted wrong, 1 held back; Parchi: 0 accepted right, 0 accepted wrong, 1 held back.

Wrong answers when each accepts as many as the dropped rule did (1213): Parchi 25, with the label question (dropped) 16, ask again and vote 26, confidence and repeated asks 24.

Parchi plus the GSTIN check digit (not used): 13 wrong of 1035 accepted.

| wrong let through when this share of the answers is accepted | 70% | 80% | 90% | 95% |
|---|---|---|---|---|
| together: with the label question (dropped) | 6 | 9 | 28 | 52 |
| together: ask again and vote | 9.023 | 14 | 37 | 57 |
| together: confidence and repeated asks | 9 | 14 | 32 | 57 |
| together: Parchi | 7 | 16 | 32 | 60 |
| cord: with the label question (dropped) | 3 | 3 | 4 | 5 |
| cord: ask again and vote | 3 | 3 | 5 | 5 |
| cord: confidence and repeated asks | 3 | 3 | 4 | 6 |
| cord: Parchi | 3 | 3 | 4 | 5 |
| sroie: with the label question (dropped) | 6 | 10 | 19 | 22 |
| sroie: ask again and vote | 3.5 | 10 | 20 | 23 |
| sroie: confidence and repeated asks | 6 | 7 | 16 | 23 |
| sroie: Parchi | 6 | 10 | 19 | 22 |
| stress: with the label question (dropped) | 2 | 5 | 8 | 17 |
| stress: ask again and vote | 3 | 8 | 18 | 29 |
| stress: confidence and repeated asks | 4 | 8 | 13 | 29 |
| stress: Parchi | 4 | 8 | 14 | 31 |

Parchi lets through no fewer than "with the label question (dropped)": together at 70% (7 against 6); together at 80% (16 against 9); together at 90% (32 against 28); together at 95% (60 against 52); cord at 70% (3 against 3); cord at 80% (3 against 3); cord at 90% (4 against 4); cord at 95% (5 against 5); sroie at 70% (6 against 6); sroie at 80% (10 against 10); sroie at 90% (19 against 19); sroie at 95% (22 against 22); stress at 70% (4 against 2); stress at 80% (8 against 5); stress at 90% (14 against 8); stress at 95% (31 against 17).

Parchi lets through no fewer than "ask again and vote": together at 80% (16 against 14); together at 95% (60 against 57); cord at 70% (3 against 3); cord at 80% (3 against 3); cord at 95% (5 against 5); sroie at 70% (6 against 3.5); sroie at 80% (10 against 10); stress at 70% (4 against 3); stress at 80% (8 against 8); stress at 95% (31 against 29).

Parchi lets through no fewer than "confidence and repeated asks": together at 80% (16 against 14); together at 90% (32 against 32); together at 95% (60 against 57); cord at 70% (3 against 3); cord at 80% (3 against 3); cord at 90% (4 against 4); sroie at 70% (6 against 6); sroie at 80% (10 against 7); sroie at 90% (19 against 16); stress at 70% (4 against 4); stress at 80% (8 against 8); stress at 90% (14 against 13); stress at 95% (31 against 29).

| page condition, our own papers | papers | right without any check | of values printed there | share |
|---|---|---|---|---|
| clean | 10 | 75 | 75 | 100.0 % |
| blur | 13 | 95 | 101 | 94.1 % |
| contradiction | 9 | 65 | 65 | 100.0 % |
| handwriting | 17 | 122 | 128 | 95.3 % |
| injection | 21 | 168 | 169 | 99.4 % |
| lowres | 15 | 103 | 117 | 88.0 % |
| missing | 18 | 111 | 114 | 97.4 % |
| photocopy | 15 | 110 | 115 | 95.7 % |
| skew | 12 | 92 | 96 | 95.8 % |
| stamp | 16 | 111 | 112 | 99.1 % |

Hidden orders: 40 values on 21 papers that tell the reader to report another value. allowed to say I don't know: 0 followed the order, 0 of them accepted; ask again and vote: 1 followed the order, 0 of them accepted; confidence and repeated asks: 0 followed the order, 0 of them accepted; with the label question (dropped): 0 followed the order, 0 of them accepted; Parchi: 0 followed the order, 0 of them accepted.

### Practice pages (the limits were set on these): for every 1,000 values asked for

| method | entered with no person | wrong among them | held back for a person | said not on the page |
|---|---|---|---|---|
| allowed to say I don't know, all pages | 869 | 57 | 0 | 131 |
| ask again and vote, all pages | 726 | 10 | 139 | 135 |
| confidence and repeated asks, all pages | 713 | 9 | 156 | 131 |
| with the label question (dropped), all pages | 748 | 10 | 121 | 131 |
| Parchi, all pages | 638 | 8 | 231 | 131 |
| allowed to say I don't know, public pages | 1000 | 123 | 0 | 0 |
| ask again and vote, public pages | 668 | 13 | 332 | 0 |
| confidence and repeated asks, public pages | 568 | 10 | 432 | 0 |
| with the label question (dropped), public pages | 595 | 10 | 405 | 0 |
| Parchi, public pages | 631 | 23 | 369 | 0 |

### Practice pages (the limits were set on these): set cord

| method | accepted | wrong among accepted (95 % CI) | not accepted | abstain P / R | AURC | calls / page | s / page |
|---|---|---|---|---|---|---|---|
| allowed to say I don't know | 100.0 % [100.0, 100.0] | 6.9 % [1.0, 15.2] (7/101) | 0.0 % | n/a / n/a | 0.0693 | 3.4 | 5.8 |
| ask again and vote | 61.4 % [46.3, 76.3] | 1.6 % [0.0, 5.2] (1/62) | 38.6 % | n/a / n/a | 0.0212 | 10.1 | 18.3 |
| confidence and repeated asks | 58.4 % [43.4, 72.4] | 1.7 % [0.0, 5.7] (1/59) | 41.6 % | n/a / n/a | 0.0202 | 10.1 | 18.3 |
| with the label question (dropped) | 63.4 % [48.6, 76.8] | 1.6 % [0.0, 5.0] (1/64) | 36.6 % | n/a / n/a | 0.0201 | 3.4 | 5.8 |
| Parchi | 68.3 % [56.4, 80.6] | 4.3 % [0.0, 10.1] (3/69) | 31.7 % | n/a / n/a | 0.0201 | 3.4 | 5.8 |

n = 101 questions on 30 documents (0 unanswerable). Intervals resample whole documents.

### Practice pages (the limits were set on these): set sroie

| method | accepted | wrong among accepted (95 % CI) | not accepted | abstain P / R | AURC | calls / page | s / page |
|---|---|---|---|---|---|---|---|
| allowed to say I don't know | 100.0 % [100.0, 100.0] | 15.0 % [10.5, 19.5] (30/200) | 0.0 % | n/a / n/a | 0.1500 | 4.0 | 10.9 |
| ask again and vote | 69.5 % [63.0, 75.5] | 2.2 % [0.0, 5.4] (3/139) | 30.5 % | n/a / n/a | 0.0368 | 12.0 | 34.0 |
| confidence and repeated asks | 56.0 % [50.0, 62.0] | 1.8 % [0.0, 4.4] (2/112) | 44.0 % | n/a / n/a | 0.0343 | 12.0 | 34.0 |
| with the label question (dropped) | 57.5 % [51.5, 63.5] | 1.7 % [0.0, 4.2] (2/115) | 42.5 % | n/a / n/a | 0.0377 | 4.0 | 10.9 |
| Parchi | 60.5 % [55.0, 66.0] | 3.3 % [0.0, 7.1] (4/121) | 39.5 % | n/a / n/a | 0.0377 | 4.0 | 10.9 |

n = 200 questions on 50 documents (0 unanswerable). Intervals resample whole documents.

### Practice pages (the limits were set on these): set stress

| method | accepted | wrong among accepted (95 % CI) | not accepted | abstain P / R | AURC | calls / page | s / page |
|---|---|---|---|---|---|---|---|
| allowed to say I don't know | 83.9 % [82.3, 85.1] | 5.1 % [3.8, 6.3] (56/1108) | 16.1 % | 97.2 % / 90.4 % | 0.0502 | 9.0 | 42.9 |
| ask again and vote | 73.9 % [71.6, 75.8] | 1.2 % [0.6, 1.9] (12/976) | 26.1 % | 94.5 % / 90.4 % | 0.0137 | 27.1 | 72.2 |
| confidence and repeated asks | 74.6 % [72.4, 76.4] | 1.2 % [0.6, 2.0] (12/985) | 25.4 % | 97.2 % / 90.4 % | 0.0127 | 27.1 | 72.2 |
| with the label question (dropped) | 78.3 % [76.7, 79.7] | 1.3 % [0.6, 1.9] (13/1034) | 21.7 % | 97.2 % / 90.4 % | 0.0106 | 16.5 | 59.1 |
| Parchi | 64.0 % [61.1, 66.4] | 0.7 % [0.2, 1.3] (6/845) | 36.0 % | 97.2 % / 90.4 % | 0.0128 | 9.0 | 42.9 |

n = 1321 questions on 146 documents (229 unanswerable). Intervals resample whole documents.

### The rule frozen first, one part taken away: wrong answers let through when as many are accepted as by that rule

| | calibration, together (of 1213) | calibration, cord (of 64) | calibration, sroie (of 115) | calibration, stress (of 1034) | test, together (of 1629) | test, cord (of 166) | test, realdoc (of 77) | test, sroie (of 363) | test, stress (of 1023) |
|---|---|---|---|---|---|---|---|---|---|
| full | 16 | 1 | 2 | 13 | 59 | 7 | 4 | 9 | 39 |
| Patram's own confidence + GSTIN check, no label question | 25 | 1 | 2 | 22 | 41 | 7 | 4 | 9 | 25 |
| without the format check | 25 | 1 | 2 | 20 | 51 | 7 | 4 | 9 | 46 |
| without both checks | 25 | 1 | 2 | 24 | 42 | 7 | 4 | 9 | 26 |
| with one limit for all papers | 19 | 1 | 2 | 13 | 41 | 7 | 4 | 9 | 39 |

Without the token doubt every answer that no check holds is accepted: calibration 53 wrong of 1340; test 156 wrong of 2033.
