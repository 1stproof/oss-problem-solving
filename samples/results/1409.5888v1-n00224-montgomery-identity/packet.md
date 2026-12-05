Decomposer graph, arXiv 1409.5888 v1, target n00224.

Target statement: task.md (main.tex:549–558).
Target proof: human_proof.md (main.tex:560–566).

Below are all resolved dependency-closure statements, including definitions. Dependency proofs are elided.

definition-context-12637: definition_context
main.tex:272–276

\begin{remark}
The requirement in Steffensen's Theorem \ref{t4} that $f$ be non-negative is essential. For example, let $a=0$, $b=1$, $\alpha=1/2\equiv g$, and $f\equiv -1$. Then $\ell=1/2$, and
\[ \int_{b-\ell}^b f(t)d_{\alpha}t =-2+\sqrt{2} > -1 = \int_a^b f(t)g(t)d_{\alpha}t, \]
a contradiction of the left-hand side of \eqref{steff}.
\end{remark}

---

definition-context-13075: definition_context
main.tex:285–292

Let $\alpha\in(0,1]$ and suppose $f$ is $n+1$ times $\alpha$-fractional differentiable on $[0,\infty)$. Using Taylor's Theorem, Theorem \ref{t144}, we define the remainder function 
by 
$$ R_{-1,f}(\cdot,s):=f(s), $$ 
and for $n>-1$,
\begin{eqnarray}
 R_{n,f}(t,s) &:=& f(s) - \sum_{k=0}^n \frac{D^{k}_{\alpha}f(t)}{k!}\left(\frac{s^\alpha-t^\alpha}{\alpha}\right)^{k} \label{remain} \\
              &= & \frac{1}{n!} \int_{t}^s \left(\frac{s^\alpha-\tau^\alpha}{\alpha}\right)^n D^{n+1}_{\alpha}f(\tau)d_{\alpha}\tau. \nonumber
\end{eqnarray}

---

definition-context-16601: definition_context
main.tex:346–346

Let $\alpha\in(0,1]$. In the following we adapt to the $\alpha$-fractional setting some results from \cite{gauchman} by applying the fractional Steffensen inequality, Theorem \ref{t4}.

---

definition-context-18367: definition_context
main.tex:376–376

The following corollary is the first Hermite-Hadamard inequality, derived from Theorem \ref{t9} with $n=0$.

---

definition-context-22745: definition_context
main.tex:458–458

Let $\alpha\in(0,1]$. We begin with $\breve{\text{C}}$eby$\breve{\text{s}}$ev's inequality for $\alpha$-fractional integrals, then apply it to obtain a Hermite-Hadamard-type inequality.

---

definition-context-2676: definition_context
main.tex:92–101

\section{Taylor Theorem}
We use the conformable $\alpha$-fractional derivative, recently introduced in \cite{hammad,khalil}, which for $\alpha\in(0,1]$ is given by
\begin{equation}\label{derivdef}
 D_{*}f(t):=\lim_{\varepsilon\rightarrow 0}\frac{f(t+\varepsilon t^{1-*})-f(t)}{\varepsilon}, \quad D_{*}f(0)=\lim_{t\rightarrow 0^+}D_{*}f(t).  
\end{equation}
Note that if $f$ is differentiable, then
\begin{equation}\label{fracshort}
 D_{\alpha}f(t) = t^{1-\alpha} f'(t), 
\end{equation}
where $f'(t)=\lim_{\varepsilon\rightarrow 0}[f(t+\varepsilon)-f(t)]/\varepsilon$.

---

definition-context-3257: definition_context
main.tex:103–109

We will consider Taylor's Theorem in the context of iterated fractional differential equations. In this setting, the theorem will be proven using the variation of constants formula, where we use an approach similar to that used for integer-order derivatives found in \cite{kp}.  With this in mind, we begin this note with a general higher-order equation. For $n\in\N_0$ and continuous functions $p_i:[0,\infty)\to\R$, $1\le i\le n$, we consider the higher-order linear $\alpha$-fractional differential equation\index{higher order linear equation}
\begin{equation}\label{13}
  Ly=0,\tx{where}Ly = D^n_{\alpha}y+\sum_{i=1}^n p_i D^{n-i}_{\alpha}y,
\end{equation}
where $D^n_{\alpha}y=D^{n-1}_{\alpha}(D_\alpha y)$. 
A function $y:[0,\infty)\to\R$ is a solution of equation \eqref{13} on $[0,\infty)$ provided $y$ is $n$ times $\alpha$-fractional differentiable
on $[0,\infty)$ and satisfies $Ly(t)=0$ for all $t\in[0,\infty)$. It follows that $D^n_{\alpha}y$ is a continuous function on $[0,\infty)$.

---

definition-context-4265: definition_context
main.tex:111–114

Now let $f:[0,\infty)\to\R$ be continuous and consider the non-homogeneous equation
\begin{equation}\label{78}
  D^n_{\alpha}(t)+\sum_{i=1}^np_i(t)D^{n-i}_{\alpha}y(t)=f(t).
\end{equation}

---

definition-context-4460: definition_context
main.tex:116–120

\begin{definition} 
	\index{Cauchy function!higher order equation}
We define the Cauchy function $y:[0,\infty)\times[0,\infty)\to\R$ for the linear fractional equation \eqref{13} to be, for each fixed $s\in[0,\infty)$, the solution of the initial value problem 
$$ Ly=0,\quad D^i_{\alpha}y(s,s)=0,\quad 0\le i\le n-2,\quad  D^{n-1}_{\alpha}y(s,s)=1. $$
\end{definition}

---

definition-context-4837: definition_context
main.tex:122–126

\begin{remark}
Note that 
$$ y(t,s):= \frac{1}{(n-1)!}\left(\frac{t^\alpha-s^\alpha}{\alpha}\right)^{n-1} $$ 
is the Cauchy function for $D^n_{\alpha}=0$, which can be easily verified using \eqref{fracshort}.
\end{remark}

---

definition-context-8947: definition_context
main.tex:209–209

We begin this section with a definition of  $\alpha$-fractional integrability. The results in this and subsequent sections differ from those in \cite{pps}.

---

definition-context-9106: definition_context
main.tex:211–216

\begin{definition} 
	\index{$\alpha$-fractional integrable}
Let $\alpha\in(0,1]$ and $0 \le a < b$. A function $f:[a,b]\rightarrow\R$ is $\alpha$-fractional integrable on $[a,b]$ if the integral
$$ \int_a^b f(t) d_{\alpha}t := \int_a^b f(t)t^{\alpha-1}dt $$
exists and is finite.
\end{definition}

---

macro-528de03e68efccc7: macro
main.tex:13–13

\newcommand{\N}{\mbox{\Bbb N}}

---

macro-828d44171e333b3e: macro
main.tex:12–12

\newcommand{\R}{\mbox{\Bbb R}}

---

macro-f7f196c092f4a07f: macro
main.tex:51–51

\newcommand{\tx}[1]{\quad\mbox{ #1 }\quad}

---

n00002: equation 1.2
main.tex:98–100

\begin{equation}\label{fracshort}
 D_{\alpha}f(t) = t^{1-\alpha} f'(t), 
\end{equation}

---

n00003: equation 1.3
main.tex:104–106

\begin{equation}\label{13}
  Ly=0,\tx{where}Ly = D^n_{\alpha}y+\sum_{i=1}^n p_i D^{n-i}_{\alpha}y,
\end{equation}

---

n00005: definition 1.1
main.tex:116–120

\begin{definition} 
	\index{Cauchy function!higher order equation}
We define the Cauchy function $y:[0,\infty)\times[0,\infty)\to\R$ for the linear fractional equation \eqref{13} to be, for each fixed $s\in[0,\infty)$, the solution of the initial value problem 
$$ Ly=0,\quad D^i_{\alpha}y(s,s)=0,\quad 0\le i\le n-2,\quad  D^{n-1}_{\alpha}y(s,s)=1. $$
\end{definition}

---

n00026: theorem 1.2
main.tex:163–167

\begin{theorem}[Taylor Formula]\label{t144}
Let $\alpha\in(0,1]$ and $n\in\N$. Suppose $f$ is $(n+1)$ times $\alpha$-fractional differentiable on $[0,\infty)$, and $s,t\in[0,\infty)$. Then we have
$$  f(t) = \sum_{k=0}^n  \frac{1}{k!}\left(\frac{t^\alpha-s^\alpha}{\alpha}\right)^{k} D^{k}_{\alpha}f(s)
         +\frac{1}{n!} \int_{s}^t \left(\frac{t^\alpha-\tau^\alpha}{\alpha}\right)^n D^{n+1}_{\alpha}f(\tau)\tau^{\alpha-1}d\tau $$
\end{theorem}

---

n00036: proof_step
main.tex:177–177

\begin{equation}\label{uivp}


---

n00048: equation 1.5
main.tex:177–179

\begin{equation}\label{uivp}
   D^{n+1}_{\alpha}u=0, \quad D^{m}_{\alpha}u(s) = D^{m}_{\alpha}f(s), \quad 0\le m \le n. 
\end{equation}

---

n00054: definition 2.1
main.tex:211–216

\begin{definition} 
	\index{$\alpha$-fractional integrable}
Let $\alpha\in(0,1]$ and $0 \le a < b$. A function $f:[a,b]\rightarrow\R$ is $\alpha$-fractional integrable on $[a,b]$ if the integral
$$ \int_a^b f(t) d_{\alpha}t := \int_a^b f(t)t^{\alpha-1}dt $$
exists and is finite.
\end{definition}

---

n00056: equation 2.1
main.tex:222–224

\begin{equation}\label{elldef}
 \ell:=\frac{\alpha(b-a)}{b^{\alpha}-a^{\alpha}}\int_{a}^{b} g(t) d_{\alpha}t \in[0, b-a].
\end{equation}

---

n00057: equation 2.2
main.tex:226–228

\begin{equation}\label{gbds}
 \int_{b-\ell}^{b} 1\; d_{\alpha}t \le \int_{a}^{b} g(t)\; d_{\alpha}t \le \int_{a}^{a+\ell} 1\; d_{\alpha}t.
\end{equation}

---

n00068: theorem 2.2
main.tex:245–251

\begin{theorem}[Fractional Steffensen Inequality]\label{t4}
Let $\alpha\in(0,1]$ and $a,b\in\R$ with $0 \le a < b$. Let $f:[a,b]\rightarrow[0,\infty)$ and $g:[a,b]\rightarrow[0,1]$ be $\alpha$-fractional integrable functions on $[a,b]$, with $f$ decreasing. Then
\begin{equation}\label{steff}
  \int_{b-\ell}^b f(t)d_{\alpha}t \le \int_a^b f(t)g(t)d_{\alpha}t \le \int_a^{a+\ell} f(t)d_{\alpha}t,
\end{equation}
where $\ell$ is given by \eqref{elldef}. 
\end{theorem}

---

n00069: equation 2.3
main.tex:247–249

\begin{equation}\label{steff}
  \int_{b-\ell}^b f(t)d_{\alpha}t \le \int_a^b f(t)g(t)d_{\alpha}t \le \int_a^{a+\ell} f(t)d_{\alpha}t,
\end{equation}

---

n00123: corollary 3.2
main.tex:332–338

\begin{cor}\label{c7}
Let $\alpha\in(0,1]$. For $n\ge -1$,
\begin{eqnarray*}  
  \int_a^b \frac{D^{n+1}_{\alpha}f(s)}{(n+1)!}\left(\frac{a^\alpha-s^\alpha}{\alpha}\right)^{n+1} d_{\alpha}s = \int_a^b R_{n,f}(b,s)d_{\alpha}s, \\
  \int_a^b \frac{D^{n+1}_{\alpha}f(s)}{(n+1)!}\left(\frac{b^\alpha-s^\alpha}{\alpha}\right)^{n+1} d_{\alpha}s = \int_a^b R_{n,f}(a,s)d_{\alpha}s.
\end{eqnarray*}
\end{cor}

---

n00125: theorem 4.1
main.tex:352–361

\begin{theorem}\label{t9}
Let $\alpha\in(0,1]$ and $f:[a,b]\rightarrow\R$ be an $n+1$ times $\alpha$-fractional differentiable function such that $D^{n+1}_{\alpha}f$ is increasing and $D^{n}_{\alpha}f$ is decreasing on $[a,b]$. If
\[ \ell:= \frac{b-a}{n+2}, \]
then 
\begin{eqnarray*}
 D^{n}_{\alpha}f(a+\ell) - D^{n}_{\alpha}f(a) 
 &\le& (n+1)!\left(\frac{\alpha}{b^{\alpha}-a^{\alpha}}\right)^{n+1} \int_a^b R_{n,f}(a,s)d_{\alpha}s \\
 &\le& D^{n}_{\alpha}f(b) - D^{n}_{\alpha}f(b-\ell). 
\end{eqnarray*}
\end{theorem}

---
