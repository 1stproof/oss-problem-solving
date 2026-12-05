Decomposer graph, arXiv 2611.00435 v1, target n00059.

Target statement: task.md (ExcDef.tex:240–243).
Target proof: human_proof.md (ExcDef.tex:244–251).

Below are all resolved dependency-closure statements, including definitions. Dependency proofs are elided.

definition-context-12413: definition_context
ExcDef.tex:237–238

We also give combinatorial proofs for Corollaries \ref{excdiag} and \ref{excadiag}.  Let $\Ex(n,k)$ be the set of partitions of $n$ with $k$ excedances.
Write $F(n,d)$ for the set of partitions $\lambda \in P(n)$ with a fixed point $\lambda_d = d$ and $F(n)$ for the set of partitions in $P(n)$ with a fixed point \cite{h24}.

---

definition-context-1308: definition_context
ExcDef.tex:42–43

A partition of a positive integer $n$ is a weakly decreasing sequence of positive integers whose sum
is $n$. The positive integers in the sequence are called parts.  Let $P(n)$ be the set of partitions of $n$ and write $p(n) = | P(n) |$.  By convention, $p(0) = 1$.

---

definition-context-1575: definition_context
ExcDef.tex:45–49

The Durfee square of a partition $\lambda = (\lambda_1, \ldots, \lambda_t)$ has dimension $d$ where $d$ is the greatest index for which $\lambda_d \ge d$.  This statistic gives a combinatorial understanding of Jacobi's result
\begin{equation}
\sum_{n \ge 0} p(n)q^n =  \frac{1}{(q;q)_\infty} = \sum_{d \ge 0} \frac{q^{d^2}}{(q;q)_d^2} \label{jac}
 \end{equation}
 where we use standard $q$-series notation; see, for example, Chapter 10 of Andrews, Askey, and Roy \cite{aar}.  As shown in Figure \ref{dab}, a partition can be decomposed into its $d \times d$ Durfee square, the conjugate $\alpha'$ of a partition $\alpha$ with largest part at most $d$ to the right of the Durfee square, and a partition $\beta$ with largest part at most $d$ below the Durfee square.

---

definition-context-3128: definition_context
ExcDef.tex:71–71

The crank of a partition, named by Dyson in 1944 but not found until 1988 work of Andrews and Garvan \cite{ag}, is arguably the most important partition statistic.  We will not need its definition, but will use the following generating function for the number of partitions of $n$ with positive crank.  This was established in both Andrews--Newman \cite[Theorem 1]{an20} and Hopkins--Sellers \cite[proof of Theorem 1]{hs20},  2020 works that independently established a connection between the crank and another partition statistic called the mex.

---

definition-context-4124: definition_context
ExcDef.tex:84–84

Note that, due to the ordering convention, a partition has at most one fixed point.  Also, if $\lambda_i = i$, then $i$ is the size of the Durfee square.

---

definition-context-4615: definition_context
ExcDef.tex:92–92

To refine the notion of fixed point, let $f(n,d)$ be the number of partitions $\lambda$ of $n$ that have a fixed point $d$, i.e., $\lambda_d  = d$.  Hopkins established the following recurrence \cite{h24}.

---

definition-context-5246: definition_context
ExcDef.tex:101–103

\begin{defn}
An excedance of a partition $\lambda \in P(n)$ is an index $i$ such that $\lambda_i > i$ while a deficiency is an index $i$ such that $\lambda_i < i$.  For $k \ge 0$, let $\ex(n,k)$ be the number of partitions of $n$ with $k$ excedances, similarly $\df(n,k)$ for deficiencies.
\end{defn}

---

macro-0025dad9642eee28: macro
ExcDef.tex:20–20

\DeclareMathOperator{\df}{dfc}

---

macro-3418eb7c5440e69b: macro
ExcDef.tex:19–19

\DeclareMathOperator{\Ex}{Exc}

---

macro-de5d00c85f4c9cb8: macro
ExcDef.tex:22–22

\DeclareMathOperator{\diag}{diag}

---

macro-dec62b94a9e06166: macro
ExcDef.tex:18–18

\DeclareMathOperator{\ex}{exc}

---

macro-e56107b4e85def66: macro
ExcDef.tex:23–23

\DeclareMathOperator{\adiag}{adiag}

---

n00003: proposition 1
ExcDef.tex:73–76

\begin{prop} \label{nonnegcrankgf}
A generating function for partitions with non-negative crank is
\[ \frac{1}{(q;q)_\infty} \sum_{n \ge 0} (-1)^n q^{\binom{n+1}{2}}.\]
\end{prop}

---

n00004: definition 2
ExcDef.tex:80–82

\begin{defn}
A partition $\lambda = (\lambda_1, \ldots, \lambda_t)$ has a fixed point if $\lambda_i = i$ for some index $i$.
\end{defn}

---

n00005: proposition 3
ExcDef.tex:88–90

\begin{prop} \label{fixedposcrank}
Given $n \ge 1$, the number of partitions of $n$ with a fixed point equals the number of partitions of $n$ with positive crank.
\end{prop}

---

n00007: definition 5
ExcDef.tex:101–103

\begin{defn}
An excedance of a partition $\lambda \in P(n)$ is an index $i$ such that $\lambda_i > i$ while a deficiency is an index $i$ such that $\lambda_i < i$.  For $k \ge 0$, let $\ex(n,k)$ be the number of partitions of $n$ with $k$ excedances, similarly $\df(n,k)$ for deficiencies.
\end{defn}

---

n00009: equation
ExcDef.tex:142–145

\begin{align}
 \sum_{n,k} \ex(n,k)w^kq^n & = 1+ \sum_{d \ge 1} \frac{w^{d-1}q^{d^2}(1-q^d+wq^d)}{(q;q)_d^2}. \label{exc1} \\
 & = \frac{1}{(q;q)_\infty} \sum_{n \ge 0} \frac{(wq;q)_n (-1)^n q^{\binom{n+1}{2}}(1+q^{n+1})}{(q;q)_n}. \label{exc2}
 \end{align}

---

n00045: corollary 9
ExcDef.tex:217–219

\begin{cor} \label{excdiag}
For $n \ge 1$, the diagonal sum $\diag(\ex,n)$ equals the number of partitions of $n+1$ with positive crank.
\end{cor}

---

n00052: corollary 10
ExcDef.tex:227–229

\begin{cor} \label{excadiag}
The antidiagonal sum $\adiag(\ex,n)$ equals $p(n) + p(n-1)$.
\end{cor}

---

n00143: context
ExcDef.tex:51–65

 \begin{figure}[th]
 \centering
\begin{tikzpicture}[scale=0.5]
\draw[thick] (0,0) -- (0,3) -- (4,3) -- (3,0);
\draw[thick] (0,3) -- (0,7) -- (4,7) -- (4,3) -- (0,3);
\draw[thick] (7,4) -- (4,3) -- (4,7) -- (7,7);
\draw[dashed] (7,4) -- (7,7);
\draw[dashed] (0,0) -- (3,0);
\node at (2,5) {$d \times d$};
\node at (1.75,1.5) {$\beta$};
\node at (5.5,5.25) {$\alpha'$};
\end{tikzpicture}
 \caption{The Durfee square decomposition of a partition.} \label{dab}
 \end{figure}



---

src-e5f2f339d221565f: figure 1
ExcDef.tex:51–64

\begin{figure}[th]
 \centering
\begin{tikzpicture}[scale=0.5]
\draw[thick] (0,0) -- (0,3) -- (4,3) -- (3,0);
\draw[thick] (0,3) -- (0,7) -- (4,7) -- (4,3) -- (0,3);
\draw[thick] (7,4) -- (4,3) -- (4,7) -- (7,7);
\draw[dashed] (7,4) -- (7,7);
\draw[dashed] (0,0) -- (3,0);
\node at (2,5) {$d \times d$};
\node at (1.75,1.5) {$\beta$};
\node at (5.5,5.25) {$\alpha'$};
\end{tikzpicture}
 \caption{The Durfee square decomposition of a partition.} \label{dab}
 \end{figure}

---
