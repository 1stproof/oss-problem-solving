# Proof

All logarithms are natural. Graphs are finite and simple, and the average degree of a nonempty graph K is d(K)=2|E(K)|/|V(K)|. For S⊆V(H), let H(S) denote the induced subgraph on S and let ∂_H S denote the set of edges of H with exactly one endpoint in S.

We first prove three lemmas and then deduce the theorem.

## Lemma 1: expansion in a maximizing subgraph

Let H be an n-vertex subgraph of G, with n≥2, maximizing d(K)/log|V(K)| among all subgraphs K of G having at least two vertices. Then, for every nonempty S⊆V(H),

    |∂_H S|/|S| ≥ d(H)/(2 log n) · log(n/|S|).

### Proof

Put D=d(H). If 2≤|S|<n, maximality gives

    d(H(S)) ≤ D log|S|/log n.

This also holds when |S|=1, because H(S) then has no edges, and when S=V(H), because it is an equality. Thus

    |E(H(S))| ≤ |S|D log|S|/(2 log n).

If V(H)\S is nonempty and has at least two vertices, maximality gives

    d(H(V(H)\S)) ≤ D log(n-|S|)/log n ≤ D.

The same edge bound is immediate when the complement has one vertex, since then the induced subgraph has no edges. Hence

    |E(H(V(H)\S))| ≤ (n-|S|)D/2,

and this also holds when the complement is empty. Therefore

    |∂_H S|
      = |E(H)|-|E(H(S))|-|E(H(V(H)\S))|
      ≥ nD/2 - |S|D log|S|/(2 log n) - (n-|S|)D/2
      = |S|D/(2 log n) · (log n-log|S|).

Dividing by |S| proves Lemma 1. ∎

## Lemma 2: Russo–Margulis formula

Let C be a finite set, and let C_q be obtained by retaining each element of C independently with probability q. For every function F:2^C→R, the function Φ(q)=E[F(C_q)] is a polynomial, and

    Φ'(q) = E[ Σ_{c∈C} (F(C_q∪{c})-F(C_q\{c})) ].

### Proof

Write M=|C| and p_A(q)=Pr(C_q=A)=q^{|A|}(1-q)^{M-|A|}. For 0<q<1,

    p_A'(q) = ( |A|/q - (M-|A|)/(1-q) ) p_A(q),

so differentiating Φ(q)=Σ_{A⊆C}F(A)p_A(q) gives

    Φ'(q)=Σ_{A⊆C}F(A)( |A|/q - (M-|A|)/(1-q) )p_A(q).       (1)

On the other hand, conditioning on B=C_q\{c} for each fixed c shows that the right-hand side in the lemma equals

    Σ_{c∈C} Σ_{B⊆C\{c}}
      (F(B∪{c})-F(B)) q^{|B|}(1-q)^{M-1-|B|}.                 (2)

For a fixed A⊆C, the positive F(A) terms in (2) occur precisely when A=B∪{c} and c∈A. Each has coefficient

    q^{|A|-1}(1-q)^{M-|A|}=p_A(q)/q,

so together they contribute |A|F(A)p_A(q)/q. The negative F(A) terms occur precisely when B=A and c∉A. Each has coefficient

    -q^{|A|}(1-q)^{M-|A|-1}=-p_A(q)/(1-q),

so together they contribute -(M-|A|)F(A)p_A(q)/(1-q). Thus (2) equals (1). This proves the formula for 0<q<1, and at q=0 or 1 the corresponding one-sided derivative formula follows by continuity of both sides. ∎

## Reachable sets and the boundary estimate

Now let H be as in Lemma 1, fix x∈V(H), and let C be the finite set of colors appearing on edges of H. A rainbow walk is a walk whose edge colors are pairwise distinct. For A⊆C, define

    U_x(A) = { v∈V(H) : there is a rainbow walk from x to v
                         all of whose colors belong to A }.

The empty walk is permitted, so x∈U_x(A) for every A. We write U(A)=U_x(A) when x is fixed. Note that U(A) is monotone in A and 1≤|U(A)|≤n.

For 0≤q≤1/2, let C_q be as in Lemma 2, and define

    g(A)=log|U(A)|,    Φ(q)=E[g(C_q)].

Monotonicity of U implies that Φ is nondecreasing.

## Lemma 3: boundary derivative inequality

For every 0≤q≤1/2,

    E[ |∂_H U(C_q)|/|U(C_q)| ] ≤ 2Φ'(q).

### Proof

Fix A⊆C. Consider an edge uv of color c with u∈U(A) and v∉U(A). Call it red if u∉U(A\{c}), and blue otherwise.

If c∈A and u∈U(A\{c}), then a rainbow walk from x to u avoiding c, followed by uv, is a rainbow walk to v using colors in A, contradicting v∉U(A). Hence every boundary edge whose color belongs to A is red. If c∉A, then U(A\{c})=U(A), so the edge is blue.

For fixed c, every red edge of color c has its U(A)-endpoint in U(A)\U(A\{c}). Properness of the edge-coloring means that at most one edge of color c is incident to any vertex. Therefore the total number of red edges is at most

    Σ_{c∈A} ( |U(A)|-|U(A\{c})| ).

For a blue edge uv of color c, following a rainbow walk to u by uv shows that

    v∈U(A∪{c})\U(A).

Properness gives at most one blue edge of color c at each possible u, and also at most one at each possible v. Consequently, the number of blue edges of color c is at most

    min( |U(A)|, |U(A∪{c})|-|U(A)| ),

and every blue edge has c∉A.

Dividing these bounds by |U(A)| and using

    1-1/z ≤ log z,
    min(1,z-1) ≤ 2 log z                         for z≥1,

we obtain

    |∂_H U(A)|/|U(A)|
      ≤ Σ_{c∈A} (g(A)-g(A\{c}))
        + 2Σ_{c∉A} (g(A∪{c})-g(A)).                           (3)

For completeness, the second elementary inequality follows for 1≤z≤2 from log z≥1-1/z=(z-1)/z≥(z-1)/2, and for z≥2 from 2 log z≥2 log 2>1.

Now put A=C_q in (3) and take expectations. For each fixed c, condition on all coordinates of C_q other than c. This yields

    E[ 1_{c∈C_q}(g(C_q)-g(C_q\{c})) ]
      = q E[ g(C_q∪{c})-g(C_q\{c}) ],

and

    E[ 1_{c∉C_q}(g(C_q∪{c})-g(C_q)) ]
      = (1-q) E[ g(C_q∪{c})-g(C_q\{c}) ].

Summing over c and applying Lemma 2 therefore gives

    E[ |∂_H U(C_q)|/|U(C_q)| ]
      ≤ qΦ'(q)+2(1-q)Φ'(q)
      = (2-q)Φ'(q)
      ≤ 2Φ'(q),

where the last inequality uses Φ'(q)≥0. ∎

## Completion of the proof

Let K=log(1/log(4/3)), and choose N so large that

    log log N > 8K.                                               (4)

Such an N exists because log log N tends to infinity. Suppose that an N-vertex graph G satisfies the average-degree hypothesis but contains no rainbow cycle.

Choose H as in Lemma 1, and write n=|V(H)| and D=d(H). Define

    f(q)=E[ log(n/|U(C_q)|) ] = log n-Φ(q),    0≤q≤1/2.

Since U(C_q) is always nonempty, Lemma 1 gives

    E[ |∂_H U(C_q)|/|U(C_q)| ] ≥ D/(2 log n) · f(q).

Combining this with Lemma 3 yields

    D/(2 log n) · f(q) ≤ 2Φ'(q) = -2f'(q),

or

    f'(q) ≤ -D/(4 log n) · f(q).

Thus the derivative of exp(Dq/(4 log n))f(q) is nonpositive on (0,1/2). Moreover, U(∅)={x}, so f(0)=log n. By continuity at the endpoints,

    f(1/2) ≤ log n · exp(-D/(8 log n)).                            (5)

We next use the assumed absence of a rainbow cycle to bound f(1/2) from below. Fix A⊆C, and suppose that y belongs to both U(A) and U(C\A). If y≠x, choose rainbow x-y walks using colors from A and C\A, respectively, and shorten them to x-y paths P and Q by taking subsequences of their edges. Each path remains rainbow, and their color sets are disjoint. They cannot be the same nonempty path, because any edge of such a common path would have a color belonging to both A and C\A. Hence their symmetric difference is nonempty. Every vertex has even degree in this symmetric difference, so it contains a cycle. Every color occurs at most once on that cycle, contradicting the absence of a rainbow cycle. Therefore

    U(A) ∩ U(C\A) = {x}.

It follows that

    |U(A)|+|U(C\A)| ≤ n+1,

and hence

    log|U(A)|+log|U(C\A)|
      = log(|U(A)|·|U(C\A)|)
      ≤ 2 log((n+1)/2).

At q=1/2, C_q and C\C_q have the same distribution. Taking expectations therefore gives

    E[log|U(C_{1/2})|] ≤ log((n+1)/2).

Consequently, since n≥2,

    f(1/2) ≥ log(2n/(n+1)) ≥ β,

where β=log(4/3). Combining this with (5), taking logarithms, and rearranging gives

    D ≤ 8 log n · log(log n/f(1/2))
      ≤ 8 log n · (log log n+log(1/β))
      = 8 log n · (log log n+K).                                  (6)

Finally, maximality of H, applied to G itself, gives

    d(G) ≤ (log N/log n)D.

Together with (6), n≤N, and monotonicity of log log, this implies

    d(G) ≤ 8 log N(log log n+K)
         ≤ 8 log N(log log N+K).

But the hypothesis says d(G)≥9 log N log log N. Combining these inequalities and dividing by log N>0 yields log log N≤8K, contrary to (4). Therefore G contains a rainbow cycle. ∎
