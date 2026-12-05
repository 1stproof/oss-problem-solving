# Statement to prove

\begin{lemma}[Montgomery Identity]\label{monty}
Let $a,b,s,t\in\R$ with $0\le a<b$, and let $f:[a,b]\rightarrow\R$ be $\alpha$-fractional differentiable for $\alpha\in(0,1]$. Then
\begin{equation}\label{61}
 f(t) = \frac{\alpha}{b^\alpha-a^\alpha} \int_a^b f(s)d_{\alpha}s + \frac{\alpha}{b^\alpha-a^\alpha} \int_a^b p(t,s)D_{\alpha}f(s)d_{\alpha}s 
\end{equation}
where
\begin{equation}\label{62}
 p(t,s):=\begin{cases} \frac{s^\alpha-a^\alpha}{\alpha} &:a\le s < t, \\ \frac{s^\alpha-b^\alpha}{\alpha} &: t\le s\le b. \end{cases}
\end{equation}
\end{lemma}
