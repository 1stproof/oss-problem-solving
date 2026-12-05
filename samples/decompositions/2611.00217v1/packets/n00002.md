Decomposer graph, arXiv 2611.00217 v1, target n00002.

Target statement: task.md (dilates.tex:136–142).
Target proof: human_proof.md (dilates.tex:551–581).

Below are all resolved dependency-closure statements, including definitions. Dependency proofs are elided.

definition-context-10027: definition_context
dilates.tex:225–226

Let us denote by $C$ the set of coefficient pairs $(i, j)$ where $1\le i\le k$ and 
$1\le j\le k_i$.

---

definition-context-1404: definition_context
dilates.tex:48–56

For a non-zero real number $r$, 
    say that $\Lambda_2$ \emph{$r$-dominates} $\Lambda_1$ if we can partition some of the
    elements of $\Lambda_2$ into blocks summing to the elements of 
    $r\cdot\Lambda_1$. Then for all finite subsets $A\subseteq\Z$, 
    $\Lambda_2\cdot A$ contains a translate of $r\cdot(\Lambda_1\cdot A)$, and hence
    $|\Lambda_1\cdot A|\le|\Lambda_2\cdot A|$ for all $A$. 
    Kravitz~\cite{Kravitz} proves the converse: if $\Lambda_2$ does not $r$-dominate
    $\Lambda_1$ for any $r$, then there exists a finite set $A$ satisfying 
    $|\Lambda_1\cdot A|>|\Lambda_2\cdot A|$.

---

definition-context-3038: definition_context
dilates.tex:77–79

\section{Introduction}\label{sec:introduction}
For subsets $A, B$ of an abelian group, we denote the sumset
\[A+B:=\{a+b:a\in A,b\in B\}.\]

---

definition-context-3179: definition_context
dilates.tex:81–84

For a positive integer $h$, we denote the $h$-fold iterated
sumset of $A$ by 
\[hA:=\underbrace{A+\cdots+A}_h=\{a_1+\cdots+a_h:a_1,\ldots,a_h\in A\},\]
and let $0A=\{0\}$.

---

definition-context-3352: definition_context
dilates.tex:86–90

For a non-zero integer $\lambda$, we denote the product of $\lambda$ and
$A$ by $\lambda\cdot A:=\{\lambda a:a\in A\}$. Given a multiset $\Lambda=\{\lambda_1, \ldots, \lambda_k\}$ of non-zero integers,
we denote the $\Lambda$-dilate of $A$ by 
\[\Lambda\cdot A=\lambda_1\cdot A+\lambda_2\cdot A+\cdots+\lambda_k\cdot A=\{\lambda_1a_1+\cdots+\lambda_ka_k: a_1, \ldots, a_k\in A\},\]
and let $\emptyset\cdot A=\{0\}$.

---

definition-context-3769: definition_context
dilates.tex:92–95

For a positive integer $n$, we write $[n]:=\{1, \ldots, n\}$ and we denote the cyclic group
of $n$ elements by $\Z_n:=\Z/n\Z$. We will make use of the Chinese Remainder Theorem
particularly in the statement that if $p_1, \ldots, p_k$ are distinct primes with 
product $q$, then  $\Z_q\cong\Z_{p_1}\times\ldots\times\Z_{p_k}$.

---

definition-context-4096: definition_context
dilates.tex:97–105

Following Kravitz~\cite{Kravitz}, for a fixed non-zero real number $r$, 
we will say that the multiset 
$\Lambda_2=\{\lambda_{2,1}, \ldots, \lambda_{2,\ell}\}$
\emph{$r$-dominates} $\Lambda_1=\{\lambda_{1,1}, \ldots, \lambda_{1,k}\}$
if there are disjoint subsets $S_1, \ldots, S_k$
of $[\ell]$ such that
\[\forall j\in[k]: r\lambda_{1,j}=\sum_{h\in S_j}\lambda_{2,h},\]
and say $\Lambda_2$ \emph{dominates} $\Lambda_1$ if
$\Lambda_2$ $r$-dominates $\Lambda_1$ for some non-zero real number $r$.

---

definition-context-848: definition_context
dilates.tex:36–42

\begin{abstract}
    Given a finite subset $A\subseteq\Z$ and a multiset of non-zero integers
    $\Lambda=\{\lambda_1, \ldots, \lambda_k\}$, the \emph{dilate sum}
    $\Lambda\cdot A$ is defined to be
    \[\Lambda\cdot A
    =\lambda_1\cdot A+\lambda_2\cdot A+\cdots+\lambda_k\cdot A
    =\{\lambda_1a_1+\cdots+\lambda_ka_k: a_1, \ldots, a_k\in A\}.\]

---

definition-context-9865: definition_context
dilates.tex:222–223

Let the elements of $\Lambda_i$ be $\{\lambda_{i,1}, \ldots, \lambda_{i,k_i}\}$
and the elements of $\Lambda^{*}$ be $\{\lambda^{*}_1, \ldots, \lambda^{*}_m\}$.

---

macro-f71c83ac654ce36e: macro
dilates.tex:23–23

\newcommand{\Z}{\mathbb{Z}}

---

n00004: lemma 1.4
dilates.tex:171–183

\begin{lemma}\label{l:mainstep}
    Suppose $\Lambda_1, \ldots, \Lambda_k$ and $\Lambda^{*}$ are 
    multisets of non-zero integers and that for no $i$ does $\Lambda^{*}$ dominate
    $\Lambda_i$.

    Then for all positive integers $N$ and positive reals $\epsilon$, there exists 
    a positive integer $q$ and a subset $A$ of $\Z_q$ such that:
    \begin{itemize}
        \item $q$ is coprime to $N$,
        \item for all $1\le i\le k$, $\Lambda_i\cdot A=\Z_q$,
        \item $|\Lambda^{*}\cdot A|<\epsilon q$.
    \end{itemize}
\end{lemma}

---

n00028: corollary 2.2
dilates.tex:271–279

\begin{corollary}\label{c:buildingblock2}
    For every sufficiently large prime $p$, every $P\subseteq[m]$ and 
    every choice of $c_h\in C$ for $h\in P$, there exist elements $(q_c:c\in C)$ of $\Z_p$
    such that
    \begin{align*}
        \sum_{j=1}^{k_i}\lambda_{i,j}q_{(i,j)}&=1\quad (1\le i\le k),\\
        \sum_{h\in P}\lambda_h^*q_{c_h}&=0.
    \end{align*}
\end{corollary}

---

n00034: lemma 2.3
dilates.tex:289–317

\begin{lemma}\label{l:inductive_step}
    Suppose $N$ and $q$ are positive integers with $\gcd(N,q)=1$
    and suppose that functions $(\phi_c:\Z_q\to\Z_q:c\in C)$ satisfy
        \[\sum_{j=1}^{k_i}\lambda_{i,j}\phi_{(i,j)}(x)=x\quad (x\in\Z_q, 1\le i\le k).\]

    Then for every $\epsilon>0$, 
    there exist a positive integer $q'$ coprime to $Nq$
    and functions $(\widetilde\phi_c:\Z_q\times\Z_{q'}\to\Z_q\times\Z_{q'}:c\in C)$
    such that, writing $\pi:\Z_q\times\Z_{q'}\to\Z_q$ for the projection to the first coordinate and
    defining $E$ by 
    \[
E:=
\left\{
\sum_{j=1}^m\lambda_j^*\widetilde\phi_{c_j}(x_j):
\begin{array}{l}
c_1,\ldots,c_m\in C,\quad
x_1,\ldots,x_m\in\Z_q\times\Z_{q'},\\
|\{x_1,\ldots,x_m\}|
=|\{\pi(x_1),\ldots,\pi(x_m)\}|
\end{array}
\right\},
\]
    the following hold:
    \begin{itemize}
        \item $\pi\circ\widetilde\phi_c=\phi_c\circ\pi$ for every $c\in C$,
        \item $\sum_{j=1}^{k_i}\lambda_{i,j}\widetilde\phi_{(i,j)}(x)=x\quad (x\in\Z_q\times\Z_{q'}, 1\le i\le k)$,
        \item $|E|<\epsilon qq'$.
    \end{itemize}
\end{lemma}

---

n00139: corollary 3.1
dilates.tex:500–507

\begin{corollary}\label{C:to_sequences}
    Suppose $\Lambda_1, \ldots, \Lambda_k$ are multisets of non-zero integers
    and suppose that for no $i<j$ does $\Lambda_j$ dominate $\Lambda_i$.

    Then for all positive reals $\epsilon$, there exists a positive integer $q$
    and a subset $A$ of $\Z_q$ such that for all $1\le i<k$, 
    $|\Lambda_{i+1}\cdot A|<\epsilon|\Lambda_i\cdot A|$.
\end{corollary}

---
