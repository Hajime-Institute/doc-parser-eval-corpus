(d)

|    | Parsing stack   | Input        | Action        |
|----|-----------------|--------------|---------------|
|  1 | $0              | int x, y, z$ | shift 3       |
|  2 | $ 0 int 3       | x, y, z$     | reduce 2      |
|    | $OT2            | x, y, z$     | shift 6       |
|    | $0 T2 id 6      | , x, z$      | reduce 5      |
|    | $OT2 V 5        | ,y, z$       | shift 7       |
|  6 | $O T2 V5,7      | y, z$        | shift 8       |
|    | $O T2 V5,7 id 8 |              | , z$ reduce 4 |
|  8 | $0 T2 V 5       |              | ,z$ shift 7   |
|  9 | $OT2V5,7        |              | z$ shift 8    |
| 10 | $0 T2V5,7 id 8  |              | $ reduce 4    |
| 11 | $OT2V5          |              | $ reduce 1    |
| 12 | $0D1            | $            | accept        |

(f) The LALR(1) parsing table is the same as the SLR(1) parsing table shown in (c).

<!-- image -->

## Exercise 5.10

We use similar language to that on page 210, with appropriate modifications:

The SLR(1) parsing algorithm. Let s be the current state whose number is at the top of the parsing stack. Then actions are defined as follows:

(1) If state s contains any item of the form A → a. X ß, where X is a terminal, and X is the next token in the input string, then the action is to remove the current input token and push onto the stack the number of the state containing the item A → aX. B.