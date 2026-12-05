Decomposer graph, arXiv 2611.05034 v1, target n00001.

Target statement: task.md (main.tex:291–293).
Target proof: human_proof.md (main.tex:299–331).

Below are all resolved dependency-closure statements, including definitions. Dependency proofs are elided.

definition-context-54764: definition_context
main.tex:242–245

Using the reduction of \cite{AG24} and the new generalized rainbow cycle theorem, we prove that for $r\geq 3$, every binary linear $r$-query locally correctable code $E:\F_2^k\mapsto \F_2^n$ satisfies $k\leq \tilde{O}(n^{1-2/(r-1)})$ by showing a rainbow analogue of the odd $r$-LDC lower bounds of \cite{BHKL25,JM25}, closing the gap between the best known lower bounds for odd- and even-query binary linear $r$-LCCs.
\end{abstract}
\section{Introduction}
Graph coloring is a fundamental area of study in extremal combinatorics, and one question with a large amount of recent progress is the structure of properly edge-colored graphs. A cycle in an edge-colored graph is called \emph{rainbow} if no color appears more than once, and the work of \cite{KMSV07} raised the question of the number of edges (equivalently, the average degree) needed to guarantee the existence of a rainbow cycle. Their work showed a lower bound on the average degree of $\Omega(\log n)$, and a long line of work \cite{DLS13,Janzer2020RainbowTN,Tomon2024Robust,Kim2024, JanzerSudakov} culminating in \cite{ABSZZ} proved this is nearly tight, showing that properly edge-colored graphs with average degree $\Omega(\log n\log\log n)$ must contain a rainbow cycle (closing this $\log\log n$ gap remains an open question). The rainbow cycle theorem of \cite{ABSZZ} has found many applications, notably in coding theory. 

---

definition-context-56159: definition_context
main.tex:247–247

A binary code $E:\F_2^k\rightarrow\F_2^n$ is called a \emph{$(r,\delta)$-locally correctable code}, abbreviated as $(r,\delta)$-LCC, if any codeword $E(x)$ has at most a $\delta$ fraction of coordinates flipped to produce some $y\in \F_2^n$, for each coordinate $i\in [n]$, there exists an algorithm which queries at most $r$ coordinates of $y$ and outputs the $i$th bit $E(x)_i$ of the original codeword with nontrivial probability. LCCs were introduced for program checking \cite{BK95}, and played a central role in the proof of the PCP theorem \cite{AS98,ALMSS98}, among numerous other applications. A central question in the study of LCCs is determining the optimal \emph{rate} (the ratio of the message length $k$ to the blocklength $n$ of a codeword) of a $r$-query LCC. 

---

definition-context-58385: definition_context
main.tex:251–266

The work of \cite{AG24} showed a surprising connection between LCCs and rainbow cycles, proving a reduction from binary linear $r$-LCC lower bounds to a stronger notion of "rainbow" $(r-1)$-LDC lower bounds. By using  the rainbow cycle theorem of \cite{ABSZZ}, they prove rainbow lower bounds for even $r$-LDCs, implying a near-optimal bound of $k\leq O(\log^2n\log\log n)$ for binary linear $3$-LCCs, nearly matching the $k=O(\log^2 n)$ given by Reed-Muller codes. They also obtain an improved $k\leq\tilde  O(n^{1-2/(r-1)})$ lower bound for odd $r$-LCCs. However, this does not work for even $r$-LCCs, as we cannot reduce odd LDC lower bounds to analyzing edge-colored graphs where each edge is assigned exactly one color; instead, the graphs here have edges colored by a pair of colors. This in turn motivates the question of proving a generalization of the rainbow cycle to list-colored graphs.
\subsection{Our results}
Our main result is the following theorem, which generalizes the result of \cite{ABSZZ} to weighted, locally bounded list-colored graphs. 
\begin{restatable}{theorem}{fullrainbow}
    \label{thm:fullrainbow}
Let $\cC$ be a set of colors and $G$ be an edge-weighted $N$-vertex graph, where each edge $e\in E(G)$ is assigned a nonempty list $L(e) \subseteq \cC$ where $|L(e)| \leq \ell$, and a weight $w(e)\in \R_{\geq 0}$. Suppose that, for each color $c \in \cC$ and
any vertex $u \in V(G)$, the total weight $\deg_c(u)=\sum_{e\ni S, L(e)\ni c}w(e)$ of all edges $e$ incident to $u$ such that $L(e)\ni c$ is at most $\Delta$. For sufficiently large $N$, if
$d(V(G)) \geq 13\Delta\ell 2^{\ell}\log(N)\log\log(N)$, then $G$ contains a rainbow cycle.
\end{restatable}
Using this theorem, we close the gap between even and odd $r$-LCCs, proving the following lower bound for all $r$.
\begin{restatable}{theorem}{lccbound}
    \label{thm:lccbound}
    Let $E:\F_2^k \rightarrow\F_2^n$ be a linear $(r,\delta)$-LCC for any $r\geq 3$. Then we have $k\leq O(\delta^{-2}n^{1-2/(r-1)}\log^3 n)$.
\end{restatable}
\subsection{Technical Overview}
In this section, we give an overview of the proofs of \Cref{thm:fullrainbow,thm:lccbound}. We first summarize the Kikuchi method of \cite{AlrabiahGKM23,HKMMS24,AG24,BHKL25,JM25} for LDC/LCC lower bounds and the approach of \cite{ABSZZ} for the rainbow cycle theorem.

---

definition-context-60711: definition_context
main.tex:268–268

\parhead{Kikuchi graphs and LDCs/LCCs} Given a linear $r$-LDC, standard reductions allow us to prove lower bounds for \emph{normal linear LDCs}, which have the property that for each bit $i\in [k]$ of the message, there exists a $r$-uniform size-$\Omega(n)$ hypergraph matching $\cH_i$ on $[n]$ such that to decode the $i$th bit $x_i$ of a message $x$ given the encoding $E(x)$, we simply pick any $C\in \cH_i$, and take the XOR of the coordinates in $C$ of $E(x)$. We note that if we have an even cover (a set of hyperedges $C_1, \cdots, C_t$ such that $\oplus_{u\in [t]}C_u=\emptyset$, i.e. it cover every vertex an even (possibly $0$) number of times), such that there is some $\cH_i$ such that we use an odd number of hyperedges from $\cH_i$, then taking the XOR of all $E(x)_i$, $i\in C_u$, will return $0$. However, letting $C_u\in \cH_{i_u}$ for all $u$, the normal LDC decoding property implies that this is equal to the XOR of the $i_u$th bit off $x$, and since there is some $x_i$ that appears an odd number of times, this is not equal to $0$ if $x_i=1$. Therefore, proving a bound of $k<k(r,n)$ for all $r$-LDCs is equivalent to showing that when $k\geq k(r,n)$, any set of $\Omega(n)$, $r$-uniform hypergraph matchings contains an even cover using some $\cH_i$ an odd number of times.

---

definition-context-62009: definition_context
main.tex:270–270

For even $r$, \cite{AlrabiahGKM23} constructs a level$-\ell$ Kikuchi graph, which has vertex set consisting of all size-$\ell$ subsets of $[n]$, and edges between any two $S,T\in {[n]\choose \ell}$ such that the symmetric difference $S\oplus T$ is a hyperedge. Any cycle in the Kikuchi graph corresponds to an even cover in the set of hypergraph matchings, and by coloring an edge $(S,T)$ with color $i$ if $S\oplus T\in \cH_i$, a sufficient condition for the desired even cover property is to find a cycle which uses some color exactly once, which we call an \emph{weak rainbow cycle}. By deleting a $\frac12$ fraction of edges, we can make the Kikuchi graph properly edge colored, after which classic results \cite{KMSV07} show the existence of a weak rainbow cycle. 

---

definition-context-62780: definition_context
main.tex:272–272

For odd $r$-LDCs, the aforementioned definition of Kikuchi graphs does not work: the symmetric difference of any two size-$\ell$ sets is always even and thus can never be a hyperedge in one of the odd $r$-uniform hypergraph matchings we have. Instead, \cite{AlrabiahGKM23,HKMMS24,BHKL25,JM25} consider pairs of hyperedges $C\in \cH_i,C'\in \cH_j$ from separate matchings with nonempty intersection, instead connecting two Kikuchi vertices $S,T$ if $S\oplus T=C\oplus C'$ and coloring the edge with a pair of colors $\{i,j\}$\footnote{For some, but not all, collections of hypergraph matchings \cite{JM25} may avoid this by constructing a bipartite Kikuchi graph whose edges are colored with a single color.}. As before, finding a weak rainbow cycle is sufficient for proving the desired even cover property, and this can be done using results for list-colored graphs from \cite{KMSV07}. Thus, for LDCs, we have matching lower bounds for odd $r$-LDCs.

---

definition-context-64398: definition_context
main.tex:277–277

\parhead{Finding rainbow cycles: current approaches and barriers to generalization} \cite{ABSZZ} makes use of \emph{robust sublinear expanders}, which are graphs in which any subset $S$ of $n^{1-\eps}$ vertices has a size $\Omega(\eps|S|)=\Omega(|S|(1-\frac{\log |S|}{\log n} ))$ neighborhood even after $\Omega(\eps d_{\text{avg}}|S|)$ edges incident to $S$ are adversarially deleted. Given a properly edge-colored graph $G$ with color set $\cC$, they find a robust sublinear expander subgraph $H$ and obtain a rainbow cycle $H$ as follows: first, pick an arbitrary vertex $x\in V(H)$, and partition $\cC=\cC'\sqcup \cC''$ uniformly at random. Then if there is a vertex $y\in V(H)$ reachable from $x$ by both a rainbow path using only colors in $\cC'$, and a rainbow path using only colors in $\cC''$, then the union of the two paths is a rainbow cycle in $H$. By showing that the set $U(\cC')$ of all vertices reachable from $x$ via a rainbow path in $\cC'$ has size $>\frac{n+1}{2}$ with probability $>\frac12$, one can show that $U(\cC')$ and $U(\cC'')$ (defined analogously, and which has the same distribution as $U(\cC')$) intersect with positive probability and therefore one can find a rainbow cycle.

---

definition-context-65609: definition_context
main.tex:279–279

To do so, after $\cC'\subseteq \cC$ is chosen uniformly at random, they construct a sequence of sets $\cC'=\cA_0\supseteq\cA_1\supseteq\cdots\cA_T$, where $T=O(\davg)$ and each element of $\cA_i$ is included in $\cA_{i+1}$ with probability $1-\frac1T$, and thus $\cA_T$ is nonempty with high probability. We fix an arbitrary $x\in U(\cA_T)$, and undo the subsampling to show that $|U(\cA_0)|>\frac{n+1}{2}$ with probability $>\frac12$. While the sets $U(\cA_{i})$ do not necessarily grow by a significant fraction each step, in expectation, it grows every two steps. Given some $\cA_i$, they show that in expectation, either $U(\cA_{i-1})$ is much larger than $U(\cA_{i})$, or $U(\cA_{i})$ is much larger than $U(\cA_{i+1})$, and thus every two steps, we grow a nontrivial amount based on the sublinear expansion of the set of reachable vertices. For any $uv$ of color $c$ from $U(\cA_{i})$ to its complement, we call it blue if $c\notin \cA_i$ and red if $c\in \cA_i$.

---

definition-context-67875: definition_context
main.tex:283–283

However, the fact that each edge is colored with exactly one color is crucial, and this breaks down when each edge is colored with two colors. In this case, we call an edge $uv$ blue if $c,c'\notin \cA_i$ and red otherwise. Here, we get $v\in U(\cA_{i-1})$ through $uv$ with probability $O(1/T^2)$, and thus we do not get $\Omega(\eps|U(\cA_i)|)$ expansion. Since there are graphs where with high probability, most edges are blue for a constant of $\cA_i$s (the hypercube, for example, where each edge is given colors $\{\alpha_i,\beta_i\}$ if the $i$th bit flips, where these colors are distinct for different $i$), this is unavoidable, and thus we cannot iteratively show expansion in this way.

---

definition-context-70838: definition_context
main.tex:294–296

We will make use of the following lemma to find a sublinear expander, which we prove in \Cref{sec:rainbowproofs}.
\begin{restatable}{lemma}{maxsubgraph}\label{lem:maxsubgraph}
        Let $G$ be a graph and let $H$ be a subgraph of $G$ maximizing $\frac{d(H)}{\log|V(H)|}$. Then we have $\frac{|\partial_H S|}{|S|}\geq\frac{d(H)}{2\log n}\log\frac{n}{|S|}$ for all $\emptyset \neq S\subseteq V(H)$.

---

definition-context-75026: definition_context
main.tex:334–347

\section{Preliminaries}
\newcommand{\dec}{\mathsf{Dec}}
\newcommand{\krain}[1]{k_{\text{rainbow}}^{(#1)}}
We first formally define a $r$-query locally correctable code.
\begin{definition}[Binary Linear LCC] A linear code $E : \F_2^k\rightarrow \F_2^n$ is called a $(r,\delta)$-locally correctable code (LCC) if there exists a randomized decoding algorithm $\dec^y(\cdot)$ with oracle access to $y\in \F_2^n$, takes in an input $i\in [n]$, and satisfies the following properties:
\begin{itemize}
    \item $\dec^y(i)$ makes at most $r$ queries to string $y$.
    \item For all $b\in \F_2^k$ and for all $y\in \{\pm 1\}^n$ such that $\operatorname{dist}(y, E(b))\leq \delta n$, $\Pr[\dec(i)=E(b)_i]\geq \frac23$
\end{itemize}
\end{definition}
\begin{definition}[Normal Linear LCC]
    Let $E : \{\pm 1\}^k\rightarrow \{\pm 1\}^n$ be a linear code with generator matrix $M\in \F_2^{n\times k}$ and let $v_i$ denote the $i$th row of $M$ for all $i\in [n]$. We call $E$ a normal $(r,\delta)$-locally correctable code (LCC) if there exists $r$-uniform hypergraph matchings $\cH_1, \cdots, \cH_n$ over vertex set $[n]$ such that $|\cH_i|\geq \delta n$ for all $i\in [n]$ and for all $i\in [n]$ $C=\{a_1, \cdots, a_r\}\in \cH_i$, we have $v_i=\sum_{j=1}^r v_{a_j}$.
\end{definition}
We have the following reduction from linear LCCs to normal LCCs.

---

definition-context-76653: definition_context
main.tex:353–356

\begin{definition}
    Let $\delta > 0$ and $q,n\in \N$ such that $q\geq 2$. We define $\krain{r}(\delta, n)$ to be the smallest $k$ such that if for any collection $\cH_1, \cdots, \cH_k$ of $r$-matchings over vertex set $[n]$ such that $|\cH_i|\geq \delta n$ for all $i\in [n]$, there exists some $\emptyset\neq \mathcal{E}\subseteq \bigcup_{i=1}^k\cH_i$ such that $\bigoplus_{C\in \cE} C=\emptyset$ and $|\cE\cap \cH_i|\leq 1$ for all $i\in [k]$.
\end{definition}
\cite{AG24} proves the following upper bound on $\krain{q}$ for even $q$.

---

definition-context-78605: definition_context
main.tex:377–381

\subsection{Kikuchi Graphs for odd $r$-LDCs}
Here we define the Kikuchi graphs used in \cite{BHKL25}.
\begin{definition}
    For any hypergraph $\cH$ with vertex set $[n]$, the co-degree of a set $Q\subseteq [n]$, which we denote as $d_{\cH,Q}$, is the number of hyperedges in $\cH$ containing $Q$. Moreover, we denote $d_{\cH,t} \coloneqq \max_{|Q| =t} d_{\cH,Q}$ for all $t\in [q]$. When the context is clear, we omit the dependency on $\cH$ and write $d_t$ for simplicity.
\end{definition}

---

definition-context-79099: definition_context
main.tex:383–402

\begin{definition}[Good index $t$, Definition 2.6 of \cite{BHKL25}]
\torestate{
\label{def:goodindex}
Let $d_1\geq d_2 \geq \cdots \geq d_q$. We say that an index $t$ is \emph{good} with respect to the tuple $(d_1, d_2, \ldots, d_q)$ if the following conditions hold:
\begin{enumerate}[(1)]
\item $d_r/d_{t}\leq n^{1-\frac{2r}{q}}$ for every $1 \leq r \leq \lceil \frac{q-t}{2} \rceil$, \label{item:good1}
\item $d_r/d_{t} \leq n^{-\frac{2}{q}(r-t) + \frac{1}{q}(t-\1(t\text{ even}))}$ for every $t \leq r \leq \lfloor \frac{q+t}{2} \rfloor$, \label{item:good2}
\item If $t <q/2$, then $d_{t} \geq d_1 n^{-\frac{2}{q}(t-1)}$, and if $t>q/2$, then $d_{t} \geq d_1 n^{-1+2/q}$. \label{item:d-t-lower-bound} \label{item:good3}
\end{enumerate}
}
\end{definition}
\begin{definition}[Approximate Strong Regularity, Definition 2.7 of \cite{BHKL25}]
\label{def:approxstrongregdef}
For a given $t\in[q]$, a $q$-uniform hypergraph $\cH$ on $[n]$ is called $t$-approximately strongly regular if there exists a partition $\cH = \cH^{(t)}_1 \sqcup \cdots \sqcup \cH^{(t)}_{p_t}$ such that:
    \begin{enumerate}[(1)]
        \item For every $\theta\in[p_t]$, there is some $Q_\theta \in \binom{[n]}{t}$ such that all $C \in \cH^{(t)}_\theta$ contain $Q_\theta$.
        \item $d_{t}/2\leq \big|\cH^{(t)}_\theta\big|\leq d_{t}$ for all $\theta\in[p_t]$.
        \item $t$ is a good index 
        with respect to the sequence $d_1 \geq \cdots \geq d_q$ (recall that $d_r:= \max_{|Q| = r} d_{\cH,Q}$). \label{item:good-index}
    \end{enumerate}

---

definition-context-80631: definition_context
main.tex:404–408

\end{definition}
\newcommand{\chtt}{\cH_{\theta}^{(t)}}
\newcommand{\chtp}{\cH_{\theta}^{\pi}}
\begin{definition}[Definition 2.11 of \cite{BHKL25}] \label{def:kikuchi}
Given a $t$-approximately strongly regular hypergraph $\cH$ on vertex set $[n]$, hypergraph matchings $\cH = (\cH_1,\dots,\cH_k)$, and a partition $\{\cH_{\theta}^{(t)}\}_{\theta\in [p_t]}$ from approximate strong regularity, we define the level-$\ell$ Kikuchi graph $K_\ell(\cH)$ as follows. 

---

definition-context-81094: definition_context
main.tex:410–427

We create two copies $(u,1)$ and $(u,2)$ of the original $n$ variables $1 \leq u \leq n$. The Kikuchi graph has vertices indexed by subsets $S \in {[n] \times [2] \choose \ell}$ for a parameter $\ell \in \N$.
For any $C \neq C' \in \cH^{(t)}_{\theta}$, let  $\widetilde{C} \coloneqq C\setminus Q_{\theta}$ and $\widetilde{C}' \coloneqq C'\setminus Q_{\theta}$.
For any $S,T \in {[n] \times [2]\choose \ell}$, we draw an edge $S\xleftrightarrow{C, C'} T$ with colors $\gamma(S,T)=(i,j)$ if:
    \begin{enumerate}
        \item $S\oplus T = X\oplus Y$, for $X \coloneqq \widetilde{C}\times\{1\}, Y \coloneqq \widetilde{C}'\times\{2\}$. Clearly, $X\oplus Y = X\cup Y$ as $X, Y$ are disjoint.
        \item When $q - t$ is even, $|S\cap X| = |S\cap Y| = |T\cap X| = |T\cap Y| = (q - t)/2$.
    \item When $q - t$ is odd, either
    \begin{enumerate}
        \item $|S\cap X| = |T\cap Y| = \left\lceil\frac{q - t}{2}\right\rceil, |S\cap Y| = |T\cap X| = \left\lfloor\frac{q - t}{2}\right\rfloor$ or
        \item $|S\cap X| = |T\cap Y| = \left\lfloor\frac{q - t}{2}\right\rfloor, |S\cap Y| = |T\cap X| = \left\lceil\frac{q - t}{2}\right\rceil$.
    \end{enumerate}
    \end{enumerate}
    Let $\deg^{\cH}_i(S)=\#\{(S,T)\in E(K_\ell(\cH)): \gamma(S,T)\ni i\}$ and $\deg^\cH(S)=\sum_{i\in [k]}\deg^{\cH}_i(S)$.
\end{definition}
\section{Proofs of \Cref{thm:fullrainbow} and \Cref{thm:lccbound}}
In this section we prove \Cref{thm:fullrainbow} and \Cref{thm:lccbound}. We begin with \Cref{thm:fullrainbow}, which we restate below.
\fullrainbow*
We now prove the theorem using \Cref{lem:maxsubgraph}, which we restate again, and our key technical lemma using the Russo-Margulis Formula, both of which we prove in \Cref{sec:rainbowproofs}.

---

macro-15e98a6ad3ab7603: macro
main.tex:219–219

\renewcommand{\leq}{\leqslant}

---

macro-23f5f93abad2bc82: macro
main.tex:182–182

\newcommand{\cB}{\mathcal B}

---

macro-23fbcc787678f318: macro
main.tex:191–191

\newcommand{\mper}{\,.}

---

macro-25062c9db94bdd70: macro
main.tex:218–218

\renewcommand{\geq}{\geqslant}

---

macro-28101f71e428d849: macro
main.tex:159–159

\newcommand{\F}{{\mathbb F}}

---

macro-4936f506748046d8: macro
main.tex:406–406

\newcommand{\chtp}{\cH_{\theta}^{\pi}}

---

macro-51650f9b4183b12b: macro
main.tex:217–217

\renewcommand{\emptyset}{\varnothing}

---

macro-56c9e71d815036a8: macro
main.tex:192–192

\newcommand{\mcom}{\,,}

---

macro-6c7b695da6456b7b: macro
main.tex:161–161

\newcommand{\E}{{\mathbb E}}

---

macro-8397365fdff3ea60: macro
main.tex:162–162

\newcommand{\cE}{{\mathcal E}}

---

macro-865b6d2a6b76afe1: macro
main.tex:405–405

\newcommand{\chtt}{\cH_{\theta}^{(t)}}

---

macro-87115c58201cfa65: macro
main.tex:185–185

\newcommand{\cS}{\mathcal S}

---

macro-a7ac5188bf935fa8: macro
main.tex:213–213

\newcommand{\cC}{\mathcal C}

---

macro-b0ea3319a8c7dce4: macro
main.tex:157–157

\newcommand{\eps}{\varepsilon}

---

macro-b7b92adc16b4c440: macro
main.tex:153–153

\newcommand{\N}{{\mathbb N}}

---

macro-ba9790a0d20987a0: macro
main.tex:335–335

\newcommand{\dec}{\mathsf{Dec}}

---

macro-bba310c45c1cad82: macro
main.tex:336–336

\newcommand{\krain}[1]{k_{\text{rainbow}}^{(#1)}}

---

macro-db21270a6576730f: macro
main.tex:275–275

\newcommand{\davg}{d_{\text{avg}}}

---

macro-e23c5f7381f82a57: macro
main.tex:152–152

\newcommand{\R}{{\mathbb R}}

---

macro-e23dbcdc3625b1d8: macro
main.tex:181–181

\newcommand{\cA}{\mathcal A}

---

macro-fcb863a712c2440a: macro
main.tex:178–178

\newcommand{\cH}{\mathcal H}

---

n00041: definition 3.1
main.tex:338–343

\begin{definition}[Binary Linear LCC] A linear code $E : \F_2^k\rightarrow \F_2^n$ is called a $(r,\delta)$-locally correctable code (LCC) if there exists a randomized decoding algorithm $\dec^y(\cdot)$ with oracle access to $y\in \F_2^n$, takes in an input $i\in [n]$, and satisfies the following properties:
\begin{itemize}
    \item $\dec^y(i)$ makes at most $r$ queries to string $y$.
    \item For all $b\in \F_2^k$ and for all $y\in \{\pm 1\}^n$ such that $\operatorname{dist}(y, E(b))\leq \delta n$, $\Pr[\dec(i)=E(b)_i]\geq \frac23$
\end{itemize}
\end{definition}

---

n00042: definition 3.2
main.tex:344–346

\begin{definition}[Normal Linear LCC]
    Let $E : \{\pm 1\}^k\rightarrow \{\pm 1\}^n$ be a linear code with generator matrix $M\in \F_2^{n\times k}$ and let $v_i$ denote the $i$th row of $M$ for all $i\in [n]$. We call $E$ a normal $(r,\delta)$-locally correctable code (LCC) if there exists $r$-uniform hypergraph matchings $\cH_1, \cdots, \cH_n$ over vertex set $[n]$ such that $|\cH_i|\geq \delta n$ for all $i\in [n]$ and for all $i\in [n]$ $C=\{a_1, \cdots, a_r\}\in \cH_i$, we have $v_i=\sum_{j=1}^r v_{a_j}$.
\end{definition}

---

n00044: definition 3.4
main.tex:353–355

\begin{definition}
    Let $\delta > 0$ and $q,n\in \N$ such that $q\geq 2$. We define $\krain{r}(\delta, n)$ to be the smallest $k$ such that if for any collection $\cH_1, \cdots, \cH_k$ of $r$-matchings over vertex set $[n]$ such that $|\cH_i|\geq \delta n$ for all $i\in [n]$, there exists some $\emptyset\neq \mathcal{E}\subseteq \bigcup_{i=1}^k\cH_i$ such that $\bigoplus_{C\in \cE} C=\emptyset$ and $|\cE\cap \cH_i|\leq 1$ for all $i\in [k]$.
\end{definition}

---

n00048: fact 3.8
main.tex:371–376

\begin{fact}[Russo-Margulis Formula, see Theorem~2.32 of \cite{Grimmett}]\label{fact:russomargulis}
    Let $\cS$ be a finite set and $\cS_p$ be the random subset of $\cS$ obtained by including every element independently with probability $p$. For every function $f:2^{\cS}\rightarrow \R$, we have
    \begin{align*}
        \frac{d}{dq} \E f(\cS_q)= \E\sum_{s\in \cS}f(\cS_q\cup c)-f(\cS_q\setminus c)\mper
    \end{align*}
\end{fact}

---

n00050: definition 3.9
main.tex:379–381

\begin{definition}
    For any hypergraph $\cH$ with vertex set $[n]$, the co-degree of a set $Q\subseteq [n]$, which we denote as $d_{\cH,Q}$, is the number of hyperedges in $\cH$ containing $Q$. Moreover, we denote $d_{\cH,t} \coloneqq \max_{|Q| =t} d_{\cH,Q}$ for all $t\in [q]$. When the context is clear, we omit the dependency on $\cH$ and write $d_t$ for simplicity.
\end{definition}

---

n00051: definition 3.10
main.tex:383–393

\begin{definition}[Good index $t$, Definition 2.6 of \cite{BHKL25}]
\torestate{
\label{def:goodindex}
Let $d_1\geq d_2 \geq \cdots \geq d_q$. We say that an index $t$ is \emph{good} with respect to the tuple $(d_1, d_2, \ldots, d_q)$ if the following conditions hold:
\begin{enumerate}[(1)]
\item $d_r/d_{t}\leq n^{1-\frac{2r}{q}}$ for every $1 \leq r \leq \lceil \frac{q-t}{2} \rceil$, \label{item:good1}
\item $d_r/d_{t} \leq n^{-\frac{2}{q}(r-t) + \frac{1}{q}(t-\1(t\text{ even}))}$ for every $t \leq r \leq \lfloor \frac{q+t}{2} \rfloor$, \label{item:good2}
\item If $t <q/2$, then $d_{t} \geq d_1 n^{-\frac{2}{q}(t-1)}$, and if $t>q/2$, then $d_{t} \geq d_1 n^{-1+2/q}$. \label{item:d-t-lower-bound} \label{item:good3}
\end{enumerate}
}
\end{definition}

---

n00052: definition 3.11
main.tex:394–404

\begin{definition}[Approximate Strong Regularity, Definition 2.7 of \cite{BHKL25}]
\label{def:approxstrongregdef}
For a given $t\in[q]$, a $q$-uniform hypergraph $\cH$ on $[n]$ is called $t$-approximately strongly regular if there exists a partition $\cH = \cH^{(t)}_1 \sqcup \cdots \sqcup \cH^{(t)}_{p_t}$ such that:
    \begin{enumerate}[(1)]
        \item For every $\theta\in[p_t]$, there is some $Q_\theta \in \binom{[n]}{t}$ such that all $C \in \cH^{(t)}_\theta$ contain $Q_\theta$.
        \item $d_{t}/2\leq \big|\cH^{(t)}_\theta\big|\leq d_{t}$ for all $\theta\in[p_t]$.
        \item $t$ is a good index 
        with respect to the sequence $d_1 \geq \cdots \geq d_q$ (recall that $d_r:= \max_{|Q| = r} d_{\cH,Q}$). \label{item:good-index}
    \end{enumerate}

\end{definition}

---

n00053: definition 3.12
main.tex:407–423

\begin{definition}[Definition 2.11 of \cite{BHKL25}] \label{def:kikuchi}
Given a $t$-approximately strongly regular hypergraph $\cH$ on vertex set $[n]$, hypergraph matchings $\cH = (\cH_1,\dots,\cH_k)$, and a partition $\{\cH_{\theta}^{(t)}\}_{\theta\in [p_t]}$ from approximate strong regularity, we define the level-$\ell$ Kikuchi graph $K_\ell(\cH)$ as follows. 

We create two copies $(u,1)$ and $(u,2)$ of the original $n$ variables $1 \leq u \leq n$. The Kikuchi graph has vertices indexed by subsets $S \in {[n] \times [2] \choose \ell}$ for a parameter $\ell \in \N$.
For any $C \neq C' \in \cH^{(t)}_{\theta}$, let  $\widetilde{C} \coloneqq C\setminus Q_{\theta}$ and $\widetilde{C}' \coloneqq C'\setminus Q_{\theta}$.
For any $S,T \in {[n] \times [2]\choose \ell}$, we draw an edge $S\xleftrightarrow{C, C'} T$ with colors $\gamma(S,T)=(i,j)$ if:
    \begin{enumerate}
        \item $S\oplus T = X\oplus Y$, for $X \coloneqq \widetilde{C}\times\{1\}, Y \coloneqq \widetilde{C}'\times\{2\}$. Clearly, $X\oplus Y = X\cup Y$ as $X, Y$ are disjoint.
        \item When $q - t$ is even, $|S\cap X| = |S\cap Y| = |T\cap X| = |T\cap Y| = (q - t)/2$.
    \item When $q - t$ is odd, either
    \begin{enumerate}
        \item $|S\cap X| = |T\cap Y| = \left\lceil\frac{q - t}{2}\right\rceil, |S\cap Y| = |T\cap X| = \left\lfloor\frac{q - t}{2}\right\rfloor$ or
        \item $|S\cap X| = |T\cap Y| = \left\lfloor\frac{q - t}{2}\right\rfloor, |S\cap Y| = |T\cap X| = \left\lceil\frac{q - t}{2}\right\rceil$.
    \end{enumerate}
    \end{enumerate}
    Let $\deg^{\cH}_i(S)=\#\{(S,T)\in E(K_\ell(\cH)): \gamma(S,T)\ni i\}$ and $\deg^\cH(S)=\sum_{i\in [k]}\deg^{\cH}_i(S)$.
\end{definition}

---

n00054: lemma 4.1
main.tex:428–430

\begin{lemma}\label{lem:maxsubgraph}
    Let $G$ be a graph and let $H$ be a subgraph of $G$ maximizing $\frac{d(H)}{\log|V(H)|}$. Then we have $\frac{|\partial_H S|}{|S|}\geq\frac{d(H)}{2\log n}\log\frac{n}{|S|}$ for all $\emptyset \neq S\subseteq V(H)$.
\end{lemma}

---

n00055: lemma 4.2
main.tex:431–436

\begin{lemma}\label{lem:expansion}
    Consider the setting of \Cref{thm:fullrainbow} and let $\cC_q\subseteq \cC$ be a random subset where each $c\in \cC$ is included independently with probability $q$. For an arbitrary vertex $x$, let $U(\cC_q)$ denote the set of all vertices reachable by a rainbow walk from $x$. Then we have 
\begin{align*}
    \E \frac{|\partial U(\cC_q)|}{|U(\cC_q)|}\leq \Delta\left(\frac{q}{(1-q)^{\ell-1}}+\frac{2(1-q)}{q^{\ell-1}}\right)\frac{d}{dq}\E \log|U(\cC_q)|\mper
\end{align*}
\end{lemma}

---

n00335: context
main.tex:251–267

The work of \cite{AG24} showed a surprising connection between LCCs and rainbow cycles, proving a reduction from binary linear $r$-LCC lower bounds to a stronger notion of "rainbow" $(r-1)$-LDC lower bounds. By using  the rainbow cycle theorem of \cite{ABSZZ}, they prove rainbow lower bounds for even $r$-LDCs, implying a near-optimal bound of $k\leq O(\log^2n\log\log n)$ for binary linear $3$-LCCs, nearly matching the $k=O(\log^2 n)$ given by Reed-Muller codes. They also obtain an improved $k\leq\tilde  O(n^{1-2/(r-1)})$ lower bound for odd $r$-LCCs. However, this does not work for even $r$-LCCs, as we cannot reduce odd LDC lower bounds to analyzing edge-colored graphs where each edge is assigned exactly one color; instead, the graphs here have edges colored by a pair of colors. This in turn motivates the question of proving a generalization of the rainbow cycle to list-colored graphs.
\subsection{Our results}
Our main result is the following theorem, which generalizes the result of \cite{ABSZZ} to weighted, locally bounded list-colored graphs. 
\begin{restatable}{theorem}{fullrainbow}
    \label{thm:fullrainbow}
Let $\cC$ be a set of colors and $G$ be an edge-weighted $N$-vertex graph, where each edge $e\in E(G)$ is assigned a nonempty list $L(e) \subseteq \cC$ where $|L(e)| \leq \ell$, and a weight $w(e)\in \R_{\geq 0}$. Suppose that, for each color $c \in \cC$ and
any vertex $u \in V(G)$, the total weight $\deg_c(u)=\sum_{e\ni S, L(e)\ni c}w(e)$ of all edges $e$ incident to $u$ such that $L(e)\ni c$ is at most $\Delta$. For sufficiently large $N$, if
$d(V(G)) \geq 13\Delta\ell 2^{\ell}\log(N)\log\log(N)$, then $G$ contains a rainbow cycle.
\end{restatable}
Using this theorem, we close the gap between even and odd $r$-LCCs, proving the following lower bound for all $r$.
\begin{restatable}{theorem}{lccbound}
    \label{thm:lccbound}
    Let $E:\F_2^k \rightarrow\F_2^n$ be a linear $(r,\delta)$-LCC for any $r\geq 3$. Then we have $k\leq O(\delta^{-2}n^{1-2/(r-1)}\log^3 n)$.
\end{restatable}
\subsection{Technical Overview}
In this section, we give an overview of the proofs of \Cref{thm:fullrainbow,thm:lccbound}. We first summarize the Kikuchi method of \cite{AlrabiahGKM23,HKMMS24,AG24,BHKL25,JM25} for LDC/LCC lower bounds and the approach of \cite{ABSZZ} for the rainbow cycle theorem.



---

n00359: context
main.tex:464–466


\subsection{Proofs of \Cref{lem:maxsubgraph,lem:expansion}}
\label{sec:rainbowproofs}


---

proof-context-77395: proof_context
main.tex:361–361

We will use the following result of \cite{AG24} to prove lower bounds on even-query locally correctable codes.


---

section-59284: section 1.1
main.tex:252–264

\subsection{Our results}
Our main result is the following theorem, which generalizes the result of \cite{ABSZZ} to weighted, locally bounded list-colored graphs. 
\begin{restatable}{theorem}{fullrainbow}
    \label{thm:fullrainbow}
Let $\cC$ be a set of colors and $G$ be an edge-weighted $N$-vertex graph, where each edge $e\in E(G)$ is assigned a nonempty list $L(e) \subseteq \cC$ where $|L(e)| \leq \ell$, and a weight $w(e)\in \R_{\geq 0}$. Suppose that, for each color $c \in \cC$ and
any vertex $u \in V(G)$, the total weight $\deg_c(u)=\sum_{e\ni S, L(e)\ni c}w(e)$ of all edges $e$ incident to $u$ such that $L(e)\ni c$ is at most $\Delta$. For sufficiently large $N$, if
$d(V(G)) \geq 13\Delta\ell 2^{\ell}\log(N)\log\log(N)$, then $G$ contains a rainbow cycle.
\end{restatable}
Using this theorem, we close the gap between even and odd $r$-LCCs, proving the following lower bound for all $r$.
\begin{restatable}{theorem}{lccbound}
    \label{thm:lccbound}
    Let $E:\F_2^k \rightarrow\F_2^n$ be a linear $(r,\delta)$-LCC for any $r\geq 3$. Then we have $k\leq O(\delta^{-2}n^{1-2/(r-1)}\log^3 n)$.
\end{restatable}


---

section-86597: section 4.1
main.tex:465–530

\subsection{Proofs of \Cref{lem:maxsubgraph,lem:expansion}}
\label{sec:rainbowproofs}
\begin{proof}[Proof of \Cref{lem:maxsubgraph}]
    For all $\emptyset\neq S\subseteq |V(H)|$, we have $d(H(S))\leq d(H)\frac{\log|S|}{\log n}$ and $d(H(\bar{S}))\leq d(H)$. Therefore,
    \begin{align*}
        |\partial S|&=|E(H)|-|E(S)|-|E(V(H)\setminus S)|
        \\&\geq \frac{nd(H)}{2}-|S|d(H)\frac{\log|S|}{2\log n}-\frac12(n-|S|)d(H)
        \\&\geq \frac{|S|d(H)}{2\log n}(\log n-\log|S|)\mper
    \end{align*}
\end{proof}
\begin{proof}[Proof of \Cref{lem:expansion}]
    For any $\cA\subseteq \cC$, call an edge $uv$ from $U(\cA)$ to its complement \emph{red} if $u\notin U(\cA\setminus L(uv))$, i.e. every path from $x$ to $u$ uses at least one element of $L(uv)$, and \emph{blue} otherwise. Define $h_r(U(\cA))$ and $h_b(U(\cA))$ to be the contributions to $h(U(\cA))$ from red and blue elements of $\partial U(\cA)$, respectively, so $h(U(\cA))=h_r(U(\cA))+h_b(U(\cA))$. We will upper bound the quantity $\E h(U(\cC^q))$ by considering red and blue edges separately. 

    Let $uv$ be a red edge, so $u\notin U(\cC^q\setminus L(uv))$. Then there exists some $\cC^q\setminus L(uv)\subset \cA\subseteq \cC^q$ and $c\in \cA\cap L(uv)$ such that $u\in U(\cA)\setminus U(\cA\setminus c)$. Letting $\cB=\cC^q\setminus \cA$, this is equivalent to having some $c\in L(uv)$, $\cB\subset L(uv)\setminus c$, such that $u\in U(\cC^q\setminus \cB)\setminus U(\cC^q\setminus(\cB\cup c))$. Assign each red edge to one such pair $\cA,c$. Note that for each $v\in U(\cA)\setminus U(\cA\setminus c)$, the total weight of all such edges $e$ incident to $v$ such that $c\in L(e)$ is at most $\Delta$, so the total weight of red edges mapped to $\cA,c$ is at most $\Delta(|U(\cA)|-|U(\cA\setminus c)|)$, so the total weight of all edges assigned to $\cA$ is at most $\Delta\sum_{c\in \cA}|U(\cA)|-|U(\cA\setminus c)|$.

    Clearly, any such $\cA$ must satisfy $|\cA|\geq |\cC_q|-\ell+1$. To bound $\E h_r(\cC_q)$, first condition on $|\cC_q|=T$, in which case picking $\cC_q$ followed by $\cA$
    is equivalent to first picking $0\leq a\leq \ell-1$ and $\cA$ such that $|\cA|=T-a$, then choosing the $a$ elements of $\cC_q\setminus \cA\coloneqq \cB$. Letting $\eta_{\cB}(\cA)$ denote the total weight of all edges $uv\in \partial U(\cA\cup \cB)$ such that there exists some $c\in \cA\cap L(uv)$ with $\cB\subset L(uv)\setminus c$ and $u\in U(\cA)\setminus U(\cA\setminus c)$, note that for each $uv$ there are at most ${|L(uv)\setminus c|\choose a}\leq {\ell-1\choose a}$ total $\cB\in \cC\setminus \cA$ such that $uv$ contributes to $\eta_\cB(\cA)$. Therefore we have for all $a,\cA$,
    $$\sum_{\substack{\cB\in \cC\setminus\cA\\|\cB|=a}}\eta_{\cB}(\cA)\leq \Delta{\ell - 1\choose a}\sum_{c\in \cA}|U(\cA)|-|U(\cA\setminus c)|\mper$$

    Finally, note that $\Pr(\cC_q=\cA\cup \cB)=\left(\frac{q}{1-q}\right)^a\Pr(\cC_q=\cA)$ for all $|\cB|=a$ independent of $\cA$. Therefore,

    \begin{align*}
        \E h_r(U(\cC_q))
        &\leq
        \sum_{\cA}\sum_{a=0}^{\ell-1}\sum_{\substack{\cB\in \cC\setminus\cA\\|\cB|=a}}\Pr(\cC_q=\cA\cup \cB)\cdot \frac{\eta_\cB(\cA)}{|U(\cA\cup \cB)|}
        \\&\leq \Delta\sum_{\cA}\sum_{a=0}^{\ell-1}\left(\frac{q}{1-q}\right)^a{\ell-1\choose a}\Pr(\cC_q=\cA)\sum_{c\in \cA}\frac{|U(\cA)|-|U(\cA\setminus c)|}{|U(\cA)|}
        \\&\leq\frac{\Delta}{(1-q)^{\ell - 1}}\sum_{\cA}\Pr(\cC_q=\cA)\sum_{c\in \cA}\frac{|U(\cA)|-|U(\cA\setminus c)|}{|U(\cA)|}
        \\&\leq \frac{\Delta}{(1-q)^{\ell - 1}}\E\sum_{c\in\cC_q}\frac{|U(\cC_q)|-|U(\cC_q\setminus c)|}{|U(\cC_q)|}
        \\&\leq \frac{\Delta}{(1-q)^{\ell - 1}}\E\sum_{c\in\cC_q}\log |U(\cC_q)|-\log |U(\cC_q\setminus c)|
        \\&\leq \frac{q\Delta}{(1-q)^{\ell - 1}}\frac{d}{dq}\E\log |U(\cC_q)|\mcom
    \end{align*}
    where the last line follows from \Cref{fact:russomargulis}.

    Now we consider blue edges $uv$, so $u\in U(\cC^q\setminus L(uv))$ and $v\in U(\cC^q\cup L(uv))\setminus U(\cC^q)$. Then there exists some $\cC^q\subseteq \cA\subset \cC^q\cup L(uv)$ and $c\in L(uv)\setminus \cA$ such that $v\in U(\cA\cup c)\setminus U(\cA)$. First, note that for any such $uv$,
    \begin{align*}
        \frac{w(uv)}{|U(\cC_q)|}
        \leq \sum_{\substack{\cC^q\subseteq \cA\subset \cC_q\cup L(uv)\\c\in L(uv)\setminus \cA \\ v\notin U(\cA) }}w(uv)\left(\frac{1}{|U(\cA)|}-\frac{\1\{v\notin U(\cA\cup c)\}}{|U(\cA\cup c)|}\right)\mper
    \end{align*}
    
    We first condition on $|\cC_q|=T$, in which picking $\cC_q$ followed by $\cA$ is equivalent to first picking $0\leq a\leq \ell - 1$ and $\cA$ such that $|\cA|=T+a$, then choosing the size $a$ set $\cB\coloneqq\cA\setminus \cC_q $. For all $C\subset \cC$, arbitrarily assign each blue edge in $\partial U(C)$ to one $\cA'\supseteq C$ such that there exists some $c'\in L(uv)\setminus \cA'$ such that $v\in U(\cA'\cup c')\setminus U(\cA')$. Note that for each $uv$ there are at most ${|L(uv)\setminus c|\choose a}\leq {\ell - 1\choose a}$ total $\cB\subseteq L(uv)\setminus c$ and the total weight of all $uv\in \partial U(\cA)$ such that $L(uv)\ni c$ is at most $\Delta|U(\cA)|$. Thus we have
\begin{align*}
    &\sum_{c\notin \cA}\sum_{\substack{\cB\in \cA\\|\cB|=a}}\sum_{\substack{uv\in \partial U(\cA)\\\cB\cup c\in L(uv)}}w(uv)\left(\frac{1}{|U(\cA)|}-\frac{\1\{v\notin U(\cA\cup c)\}}{|U(\cA\cup c)|}\right)
        \\&\leq {\ell - 1\choose a}\Delta 
        \sum_{c\notin \cA}\left(|U(\cA)|\left(\frac{1}{|U(\cA)|}-\frac{1}{|U(\cA)\cup c|}\right)+\frac{|U(\cA\cup c)|-|U(\cA)|}{|U(\cA\cup c)|}\right)
        \\&=2{\ell - 1\choose a}\Delta \sum_{c\notin \cA}\frac{|U(\cA\cup c)|-|U(\cA)|}{|U(\cA\cup c)|}\mper
\end{align*}
Finally, note that $\Pr(\cC_q=\cA\setminus \cB)=\left(\frac{1-q}{q}\right)^a\Pr(\cC_q=\cA)$ for all $|\cB|=a$ independent of $\cA$. Letting $\nu_{\cB}(\cA)$ denote the total weight of all edges assigned to $\cA$ for $C=\cA\setminus \cB$,
\begin{align*}
        \E h_b(U(\cC_q))
        &\leq\sum_{\cA}\sum_{a=0}^{\ell -1}\sum_{\substack{\cB\subset \cA\\|\cB|=a}}\Pr(\cC_q=\cA\setminus \cB)\frac{\nu_{\cB}(\cA)}{|U(\cA\setminus \cB)|}
        \\&\leq \sum_{\cA}\Pr(\cC_q=\cA)\sum_{a=0}^{\ell-1}\left(\frac{1-q}{q}\right)^{a}\sum_{c\notin \cA}\sum_{\substack{\cB\subset \cA\\|\cB|=a}}\sum_{\substack{uv\in \partial U(\cA)\\\cB\cup c\in L(uv)}}w(uv)\left(\frac{1}{|U(\cA)|}-\frac{\1\{v\notin U(\cA\cup c)\}}{|U(\cA\cup c)|}\right)
        \\&\leq 2\Delta\sum_{\cA}\Pr(\cC_q=\cA)\sum_{a=0}^{\ell - 1}\left(\frac{1-q}{q}\right)^{a} {\ell - 1\choose a}\sum_{c\notin \cA}\frac{|U(\cA\cup c)|-|U(\cA)|}{|U(\cA\cup c)|}
        \\&\leq \frac{2\Delta}{q^{\ell-1}} \sum_{\cA}\Pr(\cC_q=\cA)\sum_{c\notin \cA}\frac{|U(\cA\cup c)|-|U(\cA)|}{|U(\cA\cup c)|}
        \\&\leq \frac{2\Delta}{q^{\ell-1}} \E\sum_{c\notin \cC_q}\frac{|U(\cC_q\cup c)|-|U(\cC_q)|}{|U(\cC_q\cup c)|}
        \\&\leq \frac{2\Delta}{q^{\ell-1}} \E\sum_{c\notin \cC_q}\log |U(\cC_q\cup c)|-\log |U(\cC_q)|
        \\&\leq \frac{2\Delta(1-q)}{q^{\ell-1}}\frac{d}{dq}\E \log|U(\cC_q)|\mcom
    \end{align*}
    where again the last line follows from \Cref{fact:russomargulis}.
Combining the two inequalities gives
\begin{align*}
    \E h(U(\cC_q))
    =\E h_r(U(\cC_q))+\E h_b(U(\cC_q))
    &\leq \Delta\left(\frac{q}{(1-q)^{\ell-1}}+\frac{2(1-q)}{q^{\ell-1}}\right)\frac{d}{dq}\E \log|U(\cC_q)|\mper
    %\\&\leq \Delta 2^\ell \frac{d}{dq}\E \log|U(\cC_q)|\mper
\end{align*}
\end{proof}


---
