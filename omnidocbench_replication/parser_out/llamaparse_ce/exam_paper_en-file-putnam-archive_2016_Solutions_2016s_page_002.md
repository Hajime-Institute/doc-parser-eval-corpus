
# 2

much cleaner variant of this approach (suggested on AoPS, user henrikjb) is to write values m1, n1, . . ., mr, nr {−1, 1} for which s = gm1 hn1 . . . gmr hnr.

tan−1(x) = ∫0y 1 dy / (1 + y2)

We first check that every s ∈ G admits at least one representation of some length; this is equivalent to saying that the set S of s ∈ G which admit representations of some length is equal to G itself. Since S is closed under the group operation and G is finite, S is also closed under formation of inverses and contains the identity element; that is, S is a subgroup of G. In particular, S contains not only gh but also its inverse h−1g−1; since S also contains g−1h, we deduce that S contains g−2. Since g is of odd order in G, g−2 is also a generator of the cyclic subgroup containing g; it follows that g ∈ S and hence h ∈ S. Since we assumed that g, h generate G, we now conclude that S = G, as claimed.

To complete the proof, we must now check that for each s ∈ G, the smallest possible length of a representation of s cannot exceed |G|. Suppose the contrary, and let

s = gm1 hn1 . . . gmr hnr be a representation of the smallest possible length. Set

l = mn . . . gmihni (i = 0, . . . , r − 1), interpreting s0 as e; since r > |G| by hypothesis, by the pigeonhole principle there must exist indices 0 ≤ i &#x3C; j ≤ r − 1 such that si = sj. Then

s = gm1hn1 . . . gmihnigmj+1hnj+1 . . . gmrhnr is another representation of s of length strictly less than r, a contradiction.

Remark: If one considers s1, . . . , sr instead of s0, . . . , sr−1, then the case s = e must be handled separately: otherwise, one might end up with a representation of length 0 which is disallowed by the problem statement.

Reinterpretation: Note that the elements gh, gh−1, g−1h, g−1h−1 generate gh(g−1h)−1 = g2 and hence all of G (again using the hypothesis that g has odd order, as above). Form the Cayley digraph on the set G, i.e., the directed graph with an edge from s1 to s2 whenever s2 = s1* for * ∈ {gh, gh−1, g−1h, g−1h−1}. Since G is finite, this digraph is strongly connected: there exists at least one path from any vertex to any other vertex (traveling all edges in the correct direction). The shortest such path cannot repeat any vertices (except the starting and ending vertices in case they coincide), and so has length at most |G|.

Second solution: For r a positive integer, let Sr be the set of s ∈ G which admit a representation of length at most r (terminology as in the first solution); obviously Sr ⊆ Sr+1. We will show that Sr = Sr+1 unless Sr = G; this will imply by induction on r that |Sr| ≥ min{r, |G|} and hence that Sr = G for some r ≤ |G|.

