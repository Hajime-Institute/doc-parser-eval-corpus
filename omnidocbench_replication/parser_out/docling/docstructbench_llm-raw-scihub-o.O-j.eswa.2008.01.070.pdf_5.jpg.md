Fig. 2. The training matrix.

|               |                 |           |                | OUTPUT          | OUTPUT   |
|---------------|-----------------|-----------|----------------|-----------------|----------|
| RAW MATERIAL  | NUMBER OF TINTS | RES (DPI) | FINISHING TYPE | NUMBER OF TOOLS | MACHINE  |
| FAMILY        |                 | N.E.      | N.E.           |                 |          |
| FABRIC FABRIC |                 | 280       | N.E.           | - -             |          |
| FABRIC        |                 | 280       | N.E.           |                 |          |
| FABRIC        |                 | 360       | N.E.           |                 |          |
| FABRIC        |                 | 360       | N.E.           |                 |          |
| FABRIC        | 3               | 400       | LAMINATED      |                 |          |
| FABRIC        |                 | 400       | LAMINATED      |                 | NILPETER |
| FABRIC        | 3               | 400       | LAMINATED      |                 | NILPETER |
| FABRIC        |                 | 700       | N.E.           |                 |          |
| FABRIC        |                 | 700       | N.E.           |                 |          |
| FABRIC        |                 | 700       | N.E.           |                 |          |
| FABRIC        | 7               | 800       | LAMINATED      |                 | NILPETER |
| FABRIC        | 7               | 800       | N.E.           |                 | NILPETER |
| FABRIC        | 7               | 800       | N.E.           |                 | NILPETER |
| CARDBOARD     |                 | 280       | N.E            |                 |          |
| CARDBOARD     | O -             | 360       | N.E.           |                 |          |
|               | 3               | 360       | N.E.           |                 |          |
|               |                 | 500       | LAMINATED      |                 |          |
|               |                 | 360       | N.E.           |                 |          |
|               |                 | 600       | LAMINATED      |                 |          |
|               |                 | 700       | N.E.           | 2               | NILPETER |
|               |                 | 800       | N.E.           | 0 N             | NILPETER |
|               |                 | 700       | LAMINATED      |                 | NILPETER |
|               |                 | 800       | LAMINATED      | 2               | NILPETER |
|               |                 | 360       | N.E.           | 1               |          |
|               |                 | 400       | LAMINATED      |                 |          |
|               |                 | 400       | LAMINATED      |                 |          |
|               |                 | 400       | LAMINATED      |                 |          |
|               |                 | 360       | N.E.           |                 | NILPETER |
|               |                 | 360       | N.E.           |                 |          |
|               |                 | 280       | N.E.           |                 |          |
|               |                 | 360       | LAMINATED      |                 |          |
|               |                 | 400       | N.E.           |                 |          |
|               |                 | 400       | LAMINATED      |                 |          |
|               |                 | 500       | N.E.           |                 |          |
|               |                 | 700       | N.E.           |                 |          |
|               |                 | 800       | N.E.           |                 | NILPETER |
|               |                 | 280       | N.E.           |                 |          |
|               |                 | 280       | N.E.           |                 |          |
|               |                 | 360       | N.E.           |                 |          |
|               | 2               | 360       | N.E.           |                 |          |
|               |                 | 500       | N.E.           |                 |          |
|               |                 | 600       | SULFATED       |                 |          |
|               |                 | 700       | LAMINATED      |                 |          |
|               |                 | 600       | LAMINATED      |                 |          |
|               |                 | 360       | LAMINATED      |                 | NILPETER |
|               |                 | 700       | N.E.           |                 | NILPETER |
|               |                 | 800       | N.E.           |                 | NILPETER |
|               | w0+             | N.E..     | N.E.           |                 | NILPETER |
|               |                 | 500       | N.E.           | 3               |          |

as input 1 of the training matrix has six different values, six processing units are built. However, the actual value is represented by a string, which is not a suitable input type for the FANN. Thus, such values are converted to a stream of O's and I's. Table 1 illustrates the codification for the raw material family.

The prior codification is necessary because FANNs only handle values within the closed interval [0, 1]. Therefore, the actual input and output values that the net receives and obtains are O's and I's. This codification decodification is done by the encoder class attached to the machine agent (see Fig. 5). Therefore, the FANN has six processing units in the input layer, which are in charge of dealing exclusively with the raw material family. The totality of discrete values contained in the input and output sets were

Table 1 Codification of the raw material family set

| Input stream   | Input stream   |      |     |    | Raw material family   |
|----------------|----------------|------|-----|----|-----------------------|
| 0              | 0              |      | . - |  1 | Paper                 |
| 0              |                |      |     |  0 | Fabric                |
| 0              |                |      |     |    | Kimdura               |
| 0              |                | • -° | 0   |    | Cardboard             |
| 0              |                |      |     |    | BOPP                  |
| -              | .. -           |      |     |  0 | Other                 |

codified in a similar way. Tables 2-6 show the resultant codification.

Consequently, the number of processing units in the input layer of the FANN equals the number of codified input values. For this case, 25 processing units in the input