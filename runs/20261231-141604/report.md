# Claude model comparison via Claude Code (effort=low, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 1535 |
| claude-sonnet-5-5 | available | 1514 |
| claude-opus-5-5 | available | 1510 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_build | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 4/4 | 100% | 281384 | 177157 | $0.414 | 558.6 | 0 |
| claude-sonnet-5-5 | 4/4 | 100% | 78624 | 22584 | $1.278 | 139.5 | 0 |
| claude-opus-5-5 | 2/4 | 50% | 72124 | 14154 | $2.899 | 376.2 | 0 |

## Mean output tokens per call, by category

| model | ceil_build |
|---|---:|
| claude-haiku-5-5 | 70346 |
| claude-sonnet-5-5 | 19656 |
| claude-opus-5-5 | 18031 |

## Failures

- claude-opus-5-5 ceil_build/sheet: PASSED 399/400 | errors 39/40 e.g. after [('set', 'B6', '=E2>=-"x y"'), ('set', 'D4', '10'), ('set', 'D1', '2.5'), ('set', 'B1', '12abc'), ('set', 'A1', '=-E1'), ('set', 'B5', '10'), ('set', 'C2', '-3'), ('set', 'B2', '=-MIN("a", B5:D4, C6:A3)'), ('set', 'B3', ' '), ('set', 'D5', '=E3'), ('set', 'E2', '=IF(1,2)'), ('set', 'E3', '=E5/E1<="a">="B"'), ('set', 'C3', '=(D5)'), ('set', 'A1', ' 7 '), ('set', 'C4', '100'), ('set', 'E4', '=(D6 <> 1e2)'), ('set', 'A3', '=-(7)')]: B2 is '#DIV/0!', expected '#VALUE!'
- claude-opus-5-5 ceil_build/sheet: PASSED 399/400 | rows 39/40 e.g. after [('set', 'C2', '=D$4&IF(FALSE,d$4,a6)'), ('set', 'E3', '2.5'), ('set', 'B5', '=IF(TRUE,NOT(3),10<=C4)'), ('set', 'C4', '=FALSE'), ('set', 'B1', '-3'), ('set', 'A3', '=MIN(B6:$E6, 1e2)^1'), ('set', 'E3', '4'), ('set', 'D6', '=1'), ('set', 'C6', '=2.5>=$B5/.5'), ('delete_row', 3), ('insert_row', 6), ('insert_row', 3)]: C2 is '', expected '0'
