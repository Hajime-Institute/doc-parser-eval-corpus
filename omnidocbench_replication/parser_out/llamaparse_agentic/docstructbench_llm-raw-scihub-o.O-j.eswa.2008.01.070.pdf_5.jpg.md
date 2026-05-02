
O. López-Ortega, I. Villar-Medina/ Expert Systems with Applications 36 (2009) 2937-2946

# INPUTS

| RAW MATERIAL FAMILY | NUMBER OF TINTS | RES (DPI) | FINISHING TYPE | NUMBER OF TOOLS | MACHINE |
| ------------------- | --------------- | --------- | -------------- | --------------- | ------- |
| FABRIC              | 20              | N.E.      | N.E.           | 830             |         |
| FABRIC              |                 | 280       | N.E.           | 830             |         |
| FABRIC              |                 | 280       | N.E.           | 830             |         |
| FABRIC              |                 | 360       | N.E.           | 830             |         |
| FABRIC              |                 | 360       | N.E.           | 830             |         |
| FABRIC              |                 | 400       | LAMINATED      | 2200            |         |
| FABRIC              |                 | 400       | LAMINATED      | NILPETER        |         |
| FABRIC              |                 | 400       | LAMINATED      | NILPETER        |         |
| FABRIC              |                 | 700       | N.E.           | 2200            |         |
| FABRIC              | $              | 700       | N.E.           | 200             |         |
| FABRIC              |                 | 700       | N.E.           | 2200            |         |
| FABRIC              |                 | 800       | LAMINATED      | NILPETER        |         |
| FABRIC              |                 | 800       | N.E.           | NILPETER        |         |
| FABRIC              |                 | 800       | N.E.           | NILPETER        |         |
| CARDBOARD           |                 | 280       | N.E.           | 830             |         |
| CARDBOARD           | 20              | 360       | N.E.           | 8830            |         |
| CARDBOARD           |                 | 360       | N.E.           | 830             |         |
| CARDBOARD           |                 | 500       | LAMINATED      | 2200            |         |
| CARDBOARD           |                 | 360       | N.E.           | 2200            |         |
| CARDBOARD           |                 | 600       | LAMINATED      | 2200            |         |
| CARDBOARD           |                 | 700       | N.E.           | NILPETER        |         |
| CARDBOARD           |                 | 800       | N.E.           | NILPETER        |         |
| CARDBOARD           |                 | 700       | LAMINATED      | NILPETER        |         |
| CARDBOARD           |                 | 800       | LAMINATED      | NILPETER        |         |
| KIMDURA             |                 | 360       | N.E.           | 2200            |         |
| KIMDURA             |                 | 400       | LAMINATED      | 2200            |         |
| KIMDURA             |                 | 400       | LAMINATED      | 2200            |         |
| KIMDURA             |                 | 400       | LAMINATED      | 2200            |         |
| KIMDURA             |                 | 360       | N.E.           | NILPETER        |         |
| KIMDURA             |                 | 360       | N.E.           | NILPETER        |         |
| BOPP                |                 | 280       | N.E.           | 830             |         |
| BOPP                |                 | 360       | LAMINATED      | 830             |         |
| BOPP                |                 | 400       | N.E.           | 200             |         |
| BOPP                |                 | 400       | LAMINATED      | 2200            |         |
| BOPP                |                 | 500       | N.E.           | 2200            |         |
| BOPP                |                 | 700       | N.E.           | 2200            |         |
| BOPP                |                 | 800       | N.E.           | NILPETER        |         |
| PAPER               |                 | 280       | N.E.           | 830             |         |
| PAPER               |                 | 280       | N.E.           | 830             |         |
| PAPER               | 20              | 360       | N.E.           | 830             |         |
| PAPER               |                 | 360       | N.E.           | 830             |         |
| PAPER               |                 | 500       | N.E.           | 2200            |         |
| PAPER               |                 | 600       | SULFATED       | 2200            |         |
| PAPER               |                 | 700       | LAMINATED      | 20              | 2200    |
| PAPER               |                 | 600       | LAMINATED      | 2200            |         |
| PAPER               |                 | 360       | LAMINATED      | NILPETER        |         |
| PAPER               |                 | 700       | N.E.           | NILPETER        |         |
| PAPER               |                 | 800       | N.E.           | NILPETER        |         |
| OTHER               |                 | N.E.      | N.E.           | 2200            |         |
| OTHER               | 4               | 500       | N.E.           | NILPETER        |         |

# Fig. 2. The training matrix.

As input 1 of the training matrix has six different values, six processing units are built. However, the actual value is represented by a string, which is not a suitable input type for the FANN. Thus, such values are converted to a stream of 0's and 1's. Table 1 illustrates the codification for the raw material family.

# Table 1

Codification of the raw material family set

| Input stream | Raw material family |
| ------------ | ------------------- |
| 0 0 0 0 0 1  | Paper               |
| 0 0 0 0 1 0  | Fabric              |
| 0 0 0 1 0 0  | Kimdura             |
| 0 0 1 0 0 0  | Cardboard           |
| 0 1 0 0 0 0  | BOPP                |
| 1 0 0 0 0 0  | Other               |

The prior codification is necessary because FANNs only handle values within the closed interval [0, 1]. Therefore, the actual input and output values that the net receives and obtains are 0's and 1's. This codification-decoding is done by the encoder class attached to the machine codified in a similar way. Tables 2-6 show the resultant codification.

Consequently, the number of processing units in the input layer of the FANN equals the number of codified input values. For this case, 25 processing units in the input layer.

