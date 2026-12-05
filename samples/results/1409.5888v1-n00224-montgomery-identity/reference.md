Set
\[
q(s):=\frac{s^\alpha-a^\alpha}{\alpha},\qquad
L:=q(b)=\frac{b^\alpha-a^\alpha}{\alpha}>0,
\qquad x:=q(t).
\]
Then $q$ is continuous and strictly increasing on $[a,b]$, with $q(a)=0$, and $0\le x\le L$. Define $F:[0,L]\to\R$ by
\[
F(u):=f(q^{-1}(u)).
\]
Because $f$ and $q^{-1}$ are continuous, $F$ is continuous on $[0,L]$. Also define
\[
G(u):=D_{\alpha}f(q^{-1}(u)),
\]
which is continuous on $[0,L]$ by the assumed continuity of $D_{\alpha}f$.

For $s>0$, fractional differentiability gives ordinary differentiability and
\[
f'(s)=s^{\alpha-1}D_{\alpha}f(s).
\]
Indeed, putting $h=\varepsilon s^{1-\alpha}$ in the definition of $D_{\alpha}f(s)$ yields
\[
\frac{f(s+h)-f(s)}{h}
=s^{\alpha-1}\frac{f(s+\varepsilon s^{1-\alpha})-f(s)}{\varepsilon}
\longrightarrow s^{\alpha-1}D_{\alpha}f(s).
\]
Since $q'(s)=s^{\alpha-1}$ for $s>0$, the chain rule therefore gives, for $0<u<L$ and $s=q^{-1}(u)$,
\[
F'(u)=\frac{f'(s)}{q'(s)}=D_{\alpha}f(s)=G(u).
\]
Thus $F$ is continuously differentiable on $(0,L)$, and its derivative has the continuous extension $G$ to $[0,L]$. Together with continuity of $F$ at the endpoints, this permits the ordinary fundamental theorem and integration by parts on $[0,x]$ and $[x,L]$, including the cases $x=0$ and $x=L$.

Under the strictly increasing substitution $u=q(s)$, we have $du=s^{\alpha-1}ds=d_{\alpha}s$. When $a=0$, the ordinary $s$-integral is improper at the lower endpoint; applying the substitution on $[\delta,b]$ and letting $\delta\downarrow0$ gives the same conclusion, since $f(s)s^{\alpha-1}$ is integrable and $G$ is bounded. Consequently,
\[
\int_a^b f(s)\,d_{\alpha}s=\int_0^L F(u)\,du,
\]
\[
\int_a^t q(s)D_{\alpha}f(s)\,d_{\alpha}s
=\int_0^x uG(u)\,du,
\]
and
\[
\int_t^b (q(s)-L)D_{\alpha}f(s)\,d_{\alpha}s
=\int_x^L (u-L)G(u)\,du.
\]
All these integrals exist finitely by continuity and, for the first one when $a=0$, integrability of $s^{\alpha-1}$.

Using $G=F'$ and integrating by parts, we obtain
\[
\begin{aligned}
\int_0^x uG(u)\,du
&=[uF(u)]_0^x-\int_0^xF(u)\,du\\
&=xF(x)-\int_0^xF(u)\,du,
\end{aligned}
\]
and
\[
\begin{aligned}
\int_x^L(u-L)G(u)\,du
&=[(u-L)F(u)]_x^L-\int_x^LF(u)\,du\\
&=(L-x)F(x)-\int_x^LF(u)\,du.
\end{aligned}
\]
Adding these equalities gives
\[
\int_0^x uG(u)\,du+\int_x^L(u-L)G(u)\,du
=LF(x)-\int_0^LF(u)\,du.
\]
The value of the kernel at the single point $s=t$ does not affect either integral, so the left-hand side is exactly
\[
\int_a^b p(t,s)D_{\alpha}f(s)\,d_{\alpha}s.
\]
Since $F(x)=f(t)$ and $L=(b^\alpha-a^\alpha)/\alpha$, division by $L$ yields
\[
f(t)=\frac1L\int_a^b f(s)\,d_{\alpha}s
+\frac1L\int_a^b p(t,s)D_{\alpha}f(s)\,d_{\alpha}s,
\]
which is precisely the claimed Montgomery identity.
