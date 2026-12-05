\begin{proof}
Integrating by parts, we have
\[ \int_a^t \left(\frac{s^\alpha-a^\alpha}{\alpha}\right)D_{\alpha} f(s)d_{\alpha}s = \frac{t^\alpha-a^\alpha}{\alpha}f(t) - \int_a^t f(s)d_{\alpha}s \]
and
\[ \int_t^b \left(\frac{s^\alpha-b^\alpha}{\alpha}\right)D_{\alpha} f(s)d_{\alpha}s = \frac{b^\alpha-t^\alpha}{\alpha}f(t) - \int_t^b f(s)d_{\alpha}s. \]
Adding and solving for $f$ yields the result.
\end{proof}
