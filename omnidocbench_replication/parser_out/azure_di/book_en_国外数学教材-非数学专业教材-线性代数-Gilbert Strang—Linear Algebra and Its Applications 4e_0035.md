<!-- PageNumber="26" -->
<!-- PageHeader="Chapter 1 Matrices and Gaussian Elimination" -->

columns b1, b2, b3, the columns of AB should be Ab1, Ab2, Ab3!


# Multiplication by columns AB = A

b1
b2
b3
\=

Ab1
Ab2
Ab3

Our first requirement had to do with rows, and this one is concerned with columns. A
third approach is to describe each individual entry in AB and hope for the best. In fact,
there is only one possible rule, and I am not sure who discovered it. It makes everything
work. It does not allow us to multiply every pair of matrices. If they are square, they
must have the same size. If they are rectangular, they must not have the same shape;
the number of columns in A has to equal the number of rows in B. Then A can be
multiplied into each column of B.

If A is m by n, and B is n by p, then multiplication is possible. The product AB will
be m by p. We now find the entry in row i and column j of AB.

1C The i, j entry of AB is the inner product of the ith row of A and the jth
column of B. In Figure 1.7, the 3, 2 entry of AB comes from row 3 and column
2:

(AB)32=@31b12 + a32b22 + @33b32 + @34b42.
(6)


<figure>
<figcaption>Figure 1.7: A 3 by 4 matrix A times a 4 by 2 matrix B is a 3 by 2 matrix AB.</figcaption>

b12

Row times
column

a21
a31
☒
@11

022
a32
☒
a12

a23
@33
☒
@13

a14
@24

b11
621
b31
641

\*

\*

AB =

b22

=

\*

\*
(AB)32

632

a34

\*

b42

L

</figure>


Note. We write AB when the matrices have nothing special to do with elimination. Our
earlier example was EA, because of the elementary matrix E. Later we have PA, or LU,
or even LDU. The rule for matrix multiplication stays the same.


## Example 1.

=
AB =[2 ][3 2 ] -[11]
1
2
71
8
0
0
4
3
0
-1
0
0
\=
17
4

·

The entry 17 is (2)(1) +(3)(5), the inner product of the first row of A and first column
of B. The entry 8 is (4)(2) +(0)(-1), from the second row and second column.

The third column is zero in B, so it is zero in AB. B consists of three columns side by
side, and A multiplies each column separately. Every column of AB is a combination
of the columns of A. Just as in a matrix-vector multiplication, the columns of A are
multiplied by the entries in B.
