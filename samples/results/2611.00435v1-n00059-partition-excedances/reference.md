# Proof

Fix integers n>=0 and k>=0. We define maps in both directions and prove that they are mutually inverse.

First observe that the excedance indices of any partition form an initial segment. Indeed, if lambda_i>i and j<i, then weak decrease gives
\[
\lambda_j\ge \lambda_i>i>j,
\]
so j is also an excedance. Consequently, a partition with exactly k excedances has them precisely at the indices 1,...,k.

## The forward map

Given lambda=(lambda_1,...,lambda_t) in Exc(n,k), define Phi(lambda) by inserting the part k+1 immediately after the first k parts:
\[
\Phi(\lambda)=(\lambda_1,\ldots,\lambda_k,k+1,\lambda_{k+1},\ldots,\lambda_t).
\]
Here the displayed first group is empty when k=0.

We check that this is a partition. If k>=1, the kth part is an excedance, so lambda_k>k and hence lambda_k>=k+1. If also k<t, then index k+1 is not an excedance, so lambda_{k+1}<=k+1. Thus the two new adjacencies at the insertion point preserve weak decrease. If k=t, there is no successor adjacency to check.

If k=0 and t>=1, index 1 is not an excedance, so lambda_1<=1; therefore inserting 1 at the front preserves weak decrease. If k=t=0, the image is simply (1). All other adjacencies are unchanged, so Phi(lambda) is a partition in every case.

Its size is n+k+1, and its part in position k+1 is k+1. Hence
\[
\Phi(\lambda)\in F(n+k+1,k+1).
\]

## The reverse map

Given mu in F(n+k+1,k+1), define Psi(mu) by deleting the part in position k+1. Since mu_{k+1}=k+1, this produces a weakly decreasing sequence lambda of size
\[
(n+k+1)-(k+1)=n.
\]

For 1<=i<=k, the ith part of lambda is mu_i, and
\[
\lambda_i=\mu_i\ge\mu_{k+1}=k+1>i.
\]
Thus every such i is an excedance of lambda. For every subsequent index i>=k+1, deletion gives lambda_i=mu_{i+1}, and weak decrease of mu yields
\[
\lambda_i=\mu_{i+1}\le\mu_{k+1}=k+1\le i.
\]
Thus none of these subsequent indices is an excedance. Therefore lambda has exactly k excedances, namely those at indices 1,...,k, and Psi(mu) belongs to Exc(n,k).

## Bijectivity

The composition Psi o Phi deletes precisely the part inserted by Phi, so it is the identity on Exc(n,k). Conversely, Phi o Psi first deletes mu_{k+1}=k+1 and then inserts k+1 in the same position, so it is the identity on F(n+k+1,k+1). Therefore Phi and Psi are mutually inverse bijections, proving
\[
\Ex(n,k)\cong F(n+k+1,k+1).
\]

## Provenance and repaired edge case

The target and its insertion/deletion construction come from source node n00059 (ExcDef.tex:240--251). The definitions used are from definition-context-1308, definition-context-12413, n00007, and n00004. The source proof writes lambda_k>=k+1 without separately treating k=0, which would involve an undefined lambda_0; the proof above handles k=0 explicitly and also treats an absent (k+1)st part without introducing any extra hypothesis.
