Compiler Construction: Principles and Practice           Chapter 5 Exercise Answers, Page 5

# (d) Parsing stack

| Step | Parsing stack | Input     | Action   |
| ---- | ------------- | --------- | -------- |
| 1    | $ 0           | int x,y,z | shift 3  |
| 2    | $0 int        | 3         | reduce 2 |
| 3    | $ 0 T         | 2         | shift 6  |
| 4    | $ 0 T 2id     | 6         | reduce 5 |
| 5    | $0 T 2V       | 5         | shift 7  |
| 6    | $0T2V         | 5,7       | shift 8  |
| 7    | $ 0T 2V 5,7id | 8         | reduce 4 |
| 8    | $ 0T 2V 5     |           | shift 7  |
| 9    | $0T2V5        | 7         | shift 8  |
| 10   |               |           | reduce 4 |
| 11   | $0T2V5,7id    | 8         |          |
| 12   | $ 0 T 2 V 5   |           | reduce 1 |
|      | $0 D 1        |           | accept   |

# (e)

> D → D , $ ] D [D′ D.,$]

[ D → . T V , $] ①

[T → . int,id]

[T → . float,id] T D T .V,$]

0 SOU [V . ,$/,] , id V

int float [V .id,$/, ] ②

int..id [T → f1 ,id] id ③

[V → id., $/,] 6

D $ [V → V , .id , $/, ] id [V → V, id. , $/, ] ⑦ ⑧

,$/,] ③

# (f)

is the same as the SLR(1) parsing table shown in (c)

# Exercise 5.10

We use similar language to that on page 210, with appropriate modifications:

The SLR(1) parsing algorithm. Let s be the current state whose number is at the top of the parsing stack. Then actions are defined as follows:

1. If state s contains any item of the form A α .X β, where X is a terminal, and X is the next token in the input string, then the action is to remove the current input token and push onto the stack the number of the state containing the item A αX . β.

https://www.coursehero.com/file/23512560/ch5ans/