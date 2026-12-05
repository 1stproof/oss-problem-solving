# Statement to prove

For $\alpha\in(0,1]$, the conformable $\alpha$-fractional derivative of $f$ at $s>0$ is
\[
D_{\alpha}f(s):=\lim_{\varepsilon\to0}
\frac{f(s+\varepsilon s^{1-\alpha})-f(s)}{\varepsilon},
\]
and, when the domain contains $0$, $D_{\alpha}f(0):=\lim_{s\to0^+}D_{\alpha}f(s)$. Limits at endpoints of the domain are one-sided. We also write
\[
\int_a^b f(s)\,d_{\alpha}s:=\int_a^b f(s)s^{\alpha-1}\,ds.
\]

\begin{lemma}[Montgomery Identity]\label{monty}
Let $a,b\in\R$ with $0\le a<b$, and let $t\in[a,b]$. Let $f:[a,b]\rightarrow\R$ be $\alpha$-fractional differentiable for $\alpha\in(0,1]$, and assume that both $f$ and $D_{\alpha}f$ are continuous on $[a,b]$. Then
\begin{equation}\label{61}
 f(t) = \frac{\alpha}{b^\alpha-a^\alpha} \int_a^b f(s)d_{\alpha}s + \frac{\alpha}{b^\alpha-a^\alpha} \int_a^b p(t,s)D_{\alpha}f(s)d_{\alpha}s,
\end{equation}
where
\begin{equation}\label{62}
 p(t,s):=\begin{cases} \dfrac{s^\alpha-a^\alpha}{\alpha} &:a\le s < t, \\[4pt] \dfrac{s^\alpha-b^\alpha}{\alpha} &: t\le s\le b. \end{cases}
\end{equation}
\end{lemma}
