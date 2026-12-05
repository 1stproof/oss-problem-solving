# Statement to prove

For subsets $A, B$ of an abelian group, we denote the sumset
\[A+B:=\{a+b:a\in A,b\in B\}.\]

For a non-zero integer $\lambda$, we denote the product of $\lambda$ and
$A$ by $\lambda\cdot A:=\{\lambda a:a\in A\}$. Given a multiset $\Lambda=\{\lambda_1, \ldots, \lambda_k\}$ of non-zero integers,
we denote the $\Lambda$-dilate of $A$ by 
\[\Lambda\cdot A=\lambda_1\cdot A+\lambda_2\cdot A+\cdots+\lambda_k\cdot A=\{\lambda_1a_1+\cdots+\lambda_ka_k: a_1, \ldots, a_k\in A\},\]
and let $\emptyset\cdot A=\{0\}$.

For a positive integer $n$, we write $[n]:=\{1, \ldots, n\}$ and we denote the cyclic group
of $n$ elements by $\Z_n:=\Z/n\Z$.

For a fixed non-zero real number $r$, the multiset 
$\Lambda_2=\{\lambda_{2,1}, \ldots, \lambda_{2,\ell}\}$
\emph{$r$-dominates} $\Lambda_1=\{\lambda_{1,1}, \ldots, \lambda_{1,k}\}$
if there are disjoint subsets $S_1, \ldots, S_k$
of $[\ell]$ such that
\[\forall j\in[k]: r\lambda_{1,j}=\sum_{h\in S_j}\lambda_{2,h}.\]
The multiset $\Lambda_2$ \emph{dominates} $\Lambda_1$ if
$\Lambda_2$ $r$-dominates $\Lambda_1$ for some non-zero real number $r$.

\begin{theorem}\label{t:main}
    Suppose $\Lambda_1, \ldots, \Lambda_k$ are multisets of non-zero integers
    and suppose that for no $i<j$ does $\Lambda_j$ dominate $\Lambda_i$.

    Then there exists a finite set $A\subseteq\Z$ such that 
    \[|\Lambda_1\cdot A|>|\Lambda_2\cdot A|>\cdots>|\Lambda_k\cdot A|.\]
\end{theorem}
