O. López-Ortega, I. Villar-Medina / Expert Systems with Applications 36 (2009) 2937-2946

2941

**INPUTS**

**OUTPUT**

RAW MATERIAL
FAMILY

NUMBER
OF TINTS

RES
(DPI)

FINISHING
TYPE

NUMBER OF
TOOLS

MACHINE

FABRIC
FABRIC
FABRIC
FABRIC
FABRIC
FABRIC
FABRIC
FABRIC
FABRIC
FABRIC
FABRIC
FABRIC
FABRIC
FABRIC
CARDBOARD
CARDBOARD
CARDBOARD
CARDBOARD
CARDBOARD
CARDBOARD
CARDBOARD
CARDBOARD
CARDBOARD
KIMDURA
KIMDURA
KIMDURA
KIMDURA
KIMDURA
KIMDURA
BOPP
BOPP
BOPP
BOPP
BOPP
BOPP
BOPP
PAPER
PAPER
PAPER
PAPER
PAPER
PAPER
PAPER
PAPER
PAPER
PAPER
PAPER
OTHER
OTHER

0
0
1
2
3
3
3
3
4
4
4
7
7
7
0
1
3
4
4
5
6
5
6
5
0
1
1
1
5
6
0
1
3
3
5
6
7
0
0
1
2
3
3
3
3
6
5
6
0
4

N.E.
280
280
360
360
400
400
400
700
700
700
800
800
800
280
360
360
500
360
600
700
800
700
800
360
400
400
400
360
360
280
360
400
400
500
700
800
280
280
360
360
500
600
700
600
360
700
800
N.E.
500

N.E.
N.E.
N.E.
N.E.
N.E.
LAMINATED
LAMINATED
LAMINATED
N.E.
N.E.
N.E.
LAMINATED
N.E.
N.E.
N.E
N.E.
N.E.
LAMINATED
N.E.
LAMINATED
N.E.
N.E.
LAMINATED
LAMINATED
N.E.
LAMINATED
LAMINATED
LAMINATED
N.E.
N.E.
N.E.
LAMINATED
N.E.
LAMINATED
N.E.
N.E.
N.E.
N.E.
N.E.
N.E.
N.E.
SULFATED
LAMINATED
LAMINATED
LAMINATED
N.E.
N.E.
N.E.
N.E.

1
1
1
1
1
1
2
2
2
2
2
2
2
1
1
1
1
1
1
1
2
3
2
2
1
1
2
1
1
1
1
1
1
1
1
1
2
1
1
1
1
1
1
2
2
1
2
3
1
3

830
830
830
830
830
2200
NILPETER
NILPETER
2200
2200
2200
NILPETER
NILPETER
NILPETER
830
830
830
2200
2200
2200
NILPETER
NILPETER
NILPETER
NILPETER
2200
2200
2200
2200
NILPETER
NILPETER
830
830
2200
2200
2200
2200
NILPETER
830
830
830
830
2200
2200
2200
2200
NILPETER
NILPETER
NILPETER
2200
NILPETER

[Figure: The training matrix.]

as input 1 of the training matrix has six different values, six
processing units are built. However, the actual value is rep-
resented by a string, which is not a suitable input type for
the FANN. Thus, such values are converted to a stream of
O's and 1's. Table 1 illustrates the codification for the raw
material family.
The prior codification is necessary because FANNs only
handle values within the closed interval [0, 1]. Therefore,
the actual input and output values that the net receives
and obtains are O's and 1's. This codification-decodifica-
tion is done by the encoder class attached to the machine
agent (see Fig. 5). Therefore, the FANN has six processing
units in the input layer, which are in charge of dealing
exclusively with the raw material family. The totality of dis-
crete values contained in the input and output sets were

Table 1
Codification of the raw material family set

| Input stream | Raw material family |
|---|---|
| 0 0 0 0 0 1 | Paper |
| 0 0 0 0 1 0 | Fabric |
| 0 0 0 1 0 0 | Kimdura |
| 0 0 1 0 0 0 | Cardboard |
| 0 1 0 0 0 0 | BOPP |
| 1 0 0 0 0 0 | Other |

codified in a similar way. Tables 2-6 show the resultant
codification.
Consequently, the number of processing units in the
input layer of the FANN equals the number of codified
input values. For this case, 25 processing units in the input