\begin{proof}[Proof of Theorem~\ref{t:main}]
    Apply Corollary~\ref{C:to_sequences} to the multisets $\Lambda_1, \ldots, \Lambda_k$ with an
    error value $\epsilon$ we will specify later to get a subset $A$ of $\Z_q$ satisfying
    the required inequalities.

    Let $A^*$ be the subset of the standard representatives $\{0, 1, \ldots, q-1\}$ 
    which is the preimage of $A$ under the canonical projection map. 

    Then it is clear that for every multiset $\Lambda$ of non-zero integers,
    $\Lambda\cdot A^*$ contains at least one preimage of each element of $\Lambda\cdot A$,
    so $|\Lambda\cdot A^*|\ge|\Lambda\cdot A|$.

    Furthermore, if $\Lambda=\{\lambda_1, \lambda_2, \ldots, \lambda_h\}$ and we write 
    $\mathrm{wt}(\Lambda)=|\lambda_1|+\cdots+|\lambda_h|$, then one can show that 
    $(2\mathrm{wt}(\Lambda)+1)|\Lambda\cdot A|\ge |\Lambda\cdot A^*|$. If $\Lambda$ is empty,
    both $|\Lambda\cdot A|$ and $|\Lambda\cdot A^*|$ are equal to 1. Otherwise,
    it is clear that for any element
    $a\in\Lambda\cdot A^*$, $|a|<\mathrm{wt}(\Lambda)q$ and hence there are at most $2\mathrm{wt}(\Lambda)$
    preimages of any given element of $\Lambda\cdot A$.

    Choose the error value $\epsilon$ above, so that it is smaller than $\frac{1}{2\mathrm{wt}(\Lambda_i)+1}$
    for all $1\le i\le k$, 
    \[
        |\Lambda_{i+1}\cdot A^*|
        \le(2\mathrm{wt}(\Lambda_{i+1})+1)|\Lambda_{i+1}\cdot A|
        <(2\mathrm{wt}(\Lambda_{i+1})+1)\epsilon|\Lambda_i\cdot A|
        <|\Lambda_i\cdot A|
        \le |\Lambda_i\cdot A^*|
    \]
    as is required.
\end{proof}
