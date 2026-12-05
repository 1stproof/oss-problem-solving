\begin{proof}
Given $\lambda \in \Ex(n,k)$, the $k$ excedances are necessarily the first $k$ parts.  Note that $\lambda_k \ge k+1$ and $\lambda_{k+1} \le k+1$ (else there are at least $k+1$ excedances).  
Assign 
\[\lambda \mapsto \mu = (\lambda_1, \ldots, \lambda_k, k+1, \lambda_{k+1}, \ldots ),\]
a partition of $n+k+1$ with fixed point $\mu_{k+1} = k+1$ so that $\mu \in F(n+k+1,k+1)$.  

The reverse map is clear:\ remove the fixed point from $\mu \in F(n+k+1,k+1)$ to get $\lambda \in \Ex(n,k)$.
\end{proof}
