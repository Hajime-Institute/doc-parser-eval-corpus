Compiler Construction: Principles and Practice
Chapter 5 Exercise Answers, Page 5

(d)

| Parsing stack | Input       | Action      |
|---------------|-------------|-------------|
| 1 $0          | int x,y,z$  | shift 3     |
| 2 $0 int 3     | x,y,z$     | reduce 2    |
| 3 $0T2         | x,y,z$     | shift 6     |
| 4 $0T2 id 6    | ,y,z$      | reduce 5    |
| 5 $0T2V5       | ,y,z$      | shift 7     |
| 6 $0T25,7      | y, z$      | shift 8     |
| 7 $0T2V 5,7 id 8 | , z$      | reduce 4    |
| 8 $0T2V5       | , z$      | shift 7     |
| 9 $0T2V 5,7    | z$        | shift 8     |
| 10 $0T25,7 id 8 | $         | reduce 4    |
| 11 $0T2V5      | $         | reduce 1    |
| 12 $0D1        |           | accept      |

(e)
[Figure: Flowchart showing parsing states and transitions]

(f) The LALR(1) parsing table is the same as the SLR(1) parsing table shown in (c).

Exercise 5.10

We use similar language to that on page 210, with appropriate modifications:

The SLR(1) parsing algorithm. Let s be the current state whose number is at the top of the parsing stack. Then actions are defined as follows:
(1) If state s contains any item of the form A → α.Xβ, where X is a terminal, and X is the next token in the input string, then the action is to remove the current input token and push onto the stack the number of the state containing the item A → αX. β.

https://www.coursehero.com/file/23512560/ch5ans/