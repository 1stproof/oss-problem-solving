\begin{proof}[Proof of \Cref{thm:shortabszz}]
    Let $\cC$ be the set of all colors and let $H$ be a subgraph of $G$ maximizing $\frac{d(H)}{\log|V(H)|}$ and let $n\coloneqq |V(H)|$. Fix an arbitrary vertex $x\in V(H)$ and for any $\cA\subseteq \cC$, let $U(\cA)=U_x(\cA)$ denote the set of vertices in $H$ reachable from $x$ by a rainbow walk using colors from $\cA$. 
    
    Let $0\leq q\leq \frac12$ and $\cC_q$ be a random subset of $\cC$ such that every $c\in \cC$ is included in $\cC_q$ independently with probability $q$. Define $f(q)=\E\log\frac{n}{|U(\cC_q)|}=\log n-\E \log|U(\cC_q)|$.

    Call an edge $uv$ of color $c$ from $U(\cC_q)$ to its complement \emph{red} if $u\notin U(\cC_q\setminus c)$, i.e. every path from $x$ to $u$ uses color $c$, and \emph{blue} otherwise, i.e. one can reach $u$ without $c$. For every red $uv$ of color $c$, we have $u\in U(\cC_q)\setminus U(\cC_q\setminus c)$, and since $H$ is properly edge colored, the total number of red $uv$ is at most $\sum_{c\in \cC_q}|U(\cC_q)|-|U(\cC_q)\setminus c|$. On the other hand, for every blue $uv$ of color $c$, we have $u\in U(\cC_q)$ and $v\in U(\cC_q\cup c)\setminus U(\cC_q)$, so the number blue edges of color $c$ is at most $\min(|U(\cC_q)|,|U(\cC_q\cup c)|-|U(\cC_q)|)$ and thus there are at most $\sum_{c\notin \cC_q}\min(|U(\cC_q)|,|U(\cC_q\cup c)|-|U(\cC_q)|)$ blue edges in total. Therefore, we have
    \begin{align*}
        \E \frac{|\partial U(\cC_q)|}{|U(\cC_q)|}
        &\leq \E \sum_{c\in \cC_q}\frac{|U(\cC_q)|-|U(\cC_q)\setminus c|}{|U(\cC_q)|}+\E\sum_{c\notin \cC_q}\frac{\min(|U(\cC_q)|,|U(\cC_q\cup c)|-|U(\cC_q)|)}{|U(\cC_q)|}
        \\&=\E \sum_{c\in \cC_q}\left(1-\frac{|U(\cC_q)\setminus c|}{|U(\cC_q)|}\right)+\E\sum_{c\notin \cC_q}\min\left(1, \frac{|U(\cC_q\cup c)|}{|U(\cC_q)|}-1\right)%\frac{\min(|U(\cC_q)|,|U(\cC_q\cup c)|-|U(\cC_q)|)}{|U(\cC_q)|}
        \\&\leq \E \sum_{c\in \cC_q}\log\frac{|U(\cC_q)|}{|U(\cC_q\setminus c)|} + 2\E\sum_{c\notin \cC_q}\log \frac{|U(\cC_q\cup c)|}{|U(\cC_q)|}
        \\&\leq \E\sum_{c\in \cC_q}\log |U(\cC_q)|-\log|U(\cC_q\setminus c)| + 2\E\sum_{c\notin \cC_q}\log |U(\cC_q\cup c)|-\log|U(\cC_q)|
        \\&\leq q\E \sum_{c\in \cC}\log |U(\cC_q)\cup c|-\log |U(\cC_q\setminus c)| + 2(1-q)\E \sum_{c\in \cC}\log |U(\cC_q)\cup c|-\log |U(\cC_q\setminus c)|
        \\&\leq 2\frac{d}{dq}\E \log |U(\cC_q)|=-2\frac{d}{dq}f(q)\mcom
    \end{align*}
    where we use $\min(1,z-1)\leq 2\log z$ in the third line and the last inequality follows from the Russo-Margulis Formula (\Cref{fact:russomargulis}).
    
    By \Cref{lem:maxsubgraph}, we have $\E\frac{|\partial U(\cC_q)|}{|U(\cC_q)|}\geq \E \frac{d(H)}{2\log n}(\log n-\log |U(\cC_q)|)= \frac{d(H)}{2\log n}f(q)$. Therefore
    \begin{align*}
         f'(q)=-\frac{d}{dq}\E\log |U(\cC_q)|
         \leq -\frac12\E\frac{|\partial U(\cC_q)|}{|U(\cC_q)|}
         \leq -\frac{d(H)}{ 4\log n}f(q)\mcom
    \end{align*}
    which implies that $f(\frac12)\leq f(0)\exp\left(\frac{-d(H)}{8\log n}\right)\leq \exp\left(-\frac{ d(H)}{8\log n}\right)\log n$.

    Suppose $G$ does not contain a rainbow cycle, in which case $U(\cC_q)\cap U(\cC_q^c)=\{x\}$, so $|U(\cC_q)|+|U(\cC_q^c)|\leq n+1$ and $\log|U(\cC_q)|+\log|U(\cC_q^c)|= \log(|U(\cC_q)||U(\cC_q^c)|)\leq  2\log((n+1)/2)$. Since $\cC_{1/2}\overset{d}{=}\cC_{1/2}^c$, this implies that $\E\log U(\cC_{1/2})\leq \log(\frac{n+1}{2})$, so $f(\frac12)\geq \log\frac{2n}{n+1}\geq \log(4/3)=\Omega(1)$. Combined with above, we get
    \begin{align*}
        d(H)
        \leq 8\log n\log\log \left(\frac{n}{f(1/2)}\right) &\leq(8+o(1))\cdot\log n\log\log n
        < 9\log n\log\log n\mcom
    \end{align*}
    and therefore $d(G)\leq \frac{\log N}{\log n}d(H) <9\log N\log\log n\leq 9\log N\log\log N.$
\end{proof}
