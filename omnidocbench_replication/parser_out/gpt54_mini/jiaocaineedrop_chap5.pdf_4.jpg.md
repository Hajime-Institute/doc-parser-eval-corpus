# Compiler Construction: Principles and Practice — Chapter 5 Exercise Answers, Page 5

## (d)

| Parsing stack | Input | Action |
|---|---|---|
| `$ 0` | `int x,y,z$` | shift 3 |
| `$ 0 int 3` | `x,y,z$` | reduce 2 |
| `$ 0 T 2` | `x,y,z$` | shift 6 |
| `$ 0 T 2` | `,y,z$` | reduce 5 |
| `$ 0 T 2 V 5` | `,y,z$` | shift 7 |
| `$ 0 T 2 V 5,7` | `y,z$` | shift 8 |
| `$ 0 T 2 V 5,7 id 8` | `,z$` | reduce 4 |
| `$ 0 T 2 V 5` | `,z$` | shift 7 |
| `$ 0 T 2 V 5,7` | `z$` | shift 8 |
| `$ 0 T 2 V 5,7 id 8` | `$` | reduce 4 |
| `$ 0 T 2 V 5` | `$` | reduce 1 |
| `$ 0 D 1` | `$` | accept |

## (e)

[Figure: A parsing automaton/state diagram with states 0 through 8 showing transitions for productions D → D , S, D → T V , S, T → int , id, T → float , id, V → id , S, and V → V , id , S]

## (f)

The LALR(1) parsing table is the same as the SLR(1) parsing table shown in (c).

## Exercise 5.10

We use similar language to that on page 210, with appropriate modifications:

*The SLR(1) parsing algorithm.* Let *s* be the current state whose number is at the top of the parsing stack. Then actions are defined as follows:

(1) If state *s* contains any item of the form *A → α.Xβ*, where *X* is a terminal, and *X* is the next token in the input string, then the action is to remove the current input token and push onto the stack the number of the state containing the item *A → αX.β*.

https://www.coursehero.com/file/23512560/ch5ans/