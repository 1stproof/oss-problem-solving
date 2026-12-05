My proof proceeds by first proving Lemmas 1, 2, 3, 4, and 5. Given these, we prove the result.

Throughout, dilates and domination have the meanings in the statement. We use the Chinese remainder theorem in the form that if u,v are coprime positive integers, then ℤ_u×ℤ_v≅ℤ_(uv), compatibly with the two projections. We also use Euclid's theorem that there are arbitrarily large primes.

## Auxiliary lemmas

**Lemma 1 (Rational block cancellation).** Let Λ₁,…,Λ_k and Λ* be multisets of nonzero integers such that, for no i, does Λ* dominate Λ_i. Write Λ_i={λ_(i,1),…,λ_(i,k_i)} and Λ*={λ*₁,…,λ*_m}, and put C={(i,j):1≤i≤k, 1≤j≤k_i}. For every P⊆[m] and every choice of c_h∈C for h∈P, there are rational numbers (q_c:c∈C) such that

  Σ_(j=1)^(k_i) λ_(i,j)q_((i,j))=1  (1≤i≤k)

and

  Σ_(h∈P) λ*_h q_(c_h)=0.

**Lemma 2 (Solutions modulo large primes).** With the hypotheses and notation of Lemma 1, for every sufficiently large prime p, every P⊆[m], and every choice of c_h∈C for h∈P, there are elements (q_c:c∈C) of ℤ_p satisfying the same two systems of equations, now in ℤ_p.

**Lemma 3 (Inductive extension).** With the hypotheses and notation of Lemma 1, suppose in addition that m≥1. Let N,q be coprime positive integers, and suppose that functions (φ_c:ℤ_q→ℤ_q:c∈C) satisfy

  Σ_(j=1)^(k_i) λ_(i,j)φ_((i,j))(x)=x  (x∈ℤ_q, 1≤i≤k).

For every ε>0, there are a positive integer q′ coprime to Nq and functions φ̃_c:ℤ_q×ℤ_(q′)→ℤ_q×ℤ_(q′), for c∈C, such that, if π is projection onto the first coordinate and

  E={Σ_(j=1)^m λ*_j φ̃_(c_j)(x_j): c₁,…,c_m∈C; x₁,…,x_m∈ℤ_q×ℤ_(q′); |{x₁,…,x_m}|=|{π(x₁),…,π(x_m)}|},

then:
1. π∘φ̃_c=φ_c∘π for every c∈C;
2. Σ_(j=1)^(k_i) λ_(i,j)φ̃_((i,j))(x)=x for all x and all i;
3. |E|<εqq′.

**Lemma 4 (Main cyclic construction).** Let Λ₁,…,Λ_k and Λ* be multisets of nonzero integers such that, for no i, does Λ* dominate Λ_i. For every positive integer N and every ε>0, there are a positive integer q coprime to N and a subset A⊆ℤ_q such that Λ_i·A=ℤ_q for 1≤i≤k and |Λ*·A|<εq.

**Lemma 5 (Simultaneous cyclic inequalities).** Let Λ₁,…,Λ_k be multisets of nonzero integers such that, for no i<j, does Λ_j dominate Λ_i. For every ε>0, there are a positive integer q and a subset A⊆ℤ_q such that |Λ_(i+1)·A|<ε|Λ_i·A| for 1≤i<k.

## Proofs of the auxiliary lemmas

### Proof of Lemma 1

Every Λ_i is nonempty: otherwise Λ* would dominate it by taking the empty collection of blocks.

For 1≤i≤k and 1≤j≤k_i, define μ_(i,j) to be the sum of λ*_h over all h∈P with c_h=(i,j). Thus

  Σ_(h∈P) λ*_h q_(c_h)=Σ_(i,j) μ_(i,j)q_((i,j)).

For fixed i, the vector (μ_(i,1),…,μ_(i,k_i)) cannot be a nonzero scalar multiple of (λ_(i,1),…,λ_(i,k_i)). Indeed, if it were r times that vector with r≠0, the disjoint sets S_j={h∈P:c_h=(i,j)}, for 1≤j≤k_i, would satisfy Σ_(h∈S_j) λ*_h=rλ_(i,j), witnessing that Λ* r-dominates Λ_i.

Initially set q_((i,1))=λ_(i,1)^(−1), and q_((i,j))=0 if j>1. These rational numbers satisfy all the normalization equations. Define

  S=Σ_(i,j) μ_(i,j)q_((i,j))=Σ_i μ_(i,1)/λ_(i,1).

If S=0, we are done. Otherwise choose i with μ_(i,1)≠0. Since the μ-vector for this i is not a nonzero scalar multiple of the λ-vector, there is some j≥2 such that μ_(i,1)/λ_(i,1)≠μ_(i,j)/λ_(i,j). Consequently the determinant λ_(i,1)μ_(i,j)−λ_(i,j)μ_(i,1) is nonzero, so there are rational q,q′ satisfying

  λ_(i,1)q+λ_(i,j)q′=0,
  μ_(i,1)q+μ_(i,j)q′=−S.

Replace q_((i,1)) by q_((i,1))+q and q_((i,j)) by q′, leaving all other values unchanged. The normalization equations still hold, and the new value of Σ_(i,j) μ_(i,j)q_((i,j)) is S−S=0.

### Proof of Lemma 2

There are only finitely many pairs consisting of a set P⊆[m] and a choice (c_h)_(h∈P). Choose one rational solution supplied by Lemma 1 for each pair. For every sufficiently large prime p, none of the finitely many denominators occurring in these solutions, and none of the nonzero coefficients λ_(i,j) or λ*_h, is zero modulo p. Reducing the chosen solution for a given pair modulo p therefore gives elements of ℤ_p satisfying precisely the required equations.

### Proof of Lemma 3

Let

  T={((x₁,…,x_m),(c₁,…,c_m)):x_j∈ℤ_q, c_j∈C}.

This is a finite nonempty set. For each t∈T, choose a distinct prime p_t>|T|ε^(−1) which does not divide Nq or any λ_(i,1), and which is large enough for Lemma 2. This is possible because there are arbitrarily large primes.

Fix t=((x₁,…,x_m),(c₁,…,c_m)). We define φ_(t,c):ℤ_q×ℤ_(p_t)→ℤ_(p_t) by cases on the first coordinate u.

If u∈{x₁,…,x_m}, put P_u={j∈[m]:x_j=u}. Lemma 2 gives elements q_(c,u)∈ℤ_(p_t) such that

  Σ_(j=1)^(k_i) λ_(i,j)q_((i,j),u)=1  (1≤i≤k)

and

  Σ_(h∈P_u) λ*_h q_(c_h,u)=0.

Define φ_(t,c)(u,v)=q_(c,u)v. If u∉{x₁,…,x_m}, instead define φ_(t,(i,1))(u,v)=λ_(i,1)^(−1)v and φ_(t,(i,j))(u,v)=0 for j>1. In either case,

  Σ_(j=1)^(k_i) λ_(i,j)φ_(t,(i,j))(u,v)=v  (1≤i≤k).       (1)

We also need the following vanishing identity. Suppose y₁,…,y_m∈ℤ_(p_t) satisfy y_i=y_j whenever x_i=x_j. For each occurring first coordinate u, let v_u be the common value of the y_h with h∈P_u. Then

  Σ_(j=1)^m λ*_j φ_(t,c_j)(x_j,y_j)
  =Σ_u Σ_(h∈P_u) λ*_h φ_(t,c_h)(u,v_u)
  =Σ_u (Σ_(h∈P_u) λ*_h q_(c_h,u))v_u=0.                         (2)

Now set q′=Π_(t∈T) p_t and consider G=ℤ_q×Π_(t∈T)ℤ_(p_t). By the Chinese remainder theorem, identify G with ℤ_q×ℤ_(q′), retaining the individual p_t-coordinates. Define

  φ̃_c(x,(x_t:t∈T))=(φ_c(x),(φ_(t,c)(x,x_t):t∈T)).

No p_t divides Nq, so q′ is coprime to Nq. The first-coordinate formula gives π∘φ̃_c=φ_c∘π. Applying (1) in every new coordinate, and the original normalization in the first coordinate, gives

  Σ_(j=1)^(k_i) λ_(i,j)φ̃_((i,j))(x)=x  (x∈G, 1≤i≤k).

It remains to bound E. Take an element of E, expressed as x=Σ_(j=1)^m λ*_j φ̃_(c_j)(x_j), where projection π is injective on {x₁,…,x_m}. Set

  t=((π(x₁),…,π(x_m)),(c₁,…,c_m))∈T.

If π(x_i)=π(x_j), then x_i=x_j, so the p_t-coordinates of x_i and x_j agree. Identity (2), applied after projecting every term to its p_t-coordinate, shows that the p_t-coordinate of x is zero. Hence E is contained in the union over t∈T of the hyperplanes {a∈G:a_t=0}.

The t-th hyperplane has size |G|/p_t. Since p_t>|T|/ε,

  |E|≤Σ_(t∈T) |G|/p_t<|T|(ε/|T|)|G|=εqq′.

This proves all three required properties.

### Proof of Lemma 4

Use the notation of Lemmas 1–3. First suppose m=0, so Λ*=∅. Choose a prime q larger than N, 1/ε, and the absolute value of every coefficient in every Λ_i, and take A=ℤ_q. Then q is coprime to N. Each Λ_i is nonempty, since otherwise it would be dominated by the empty multiset. Every coefficient of Λ_i is invertible modulo q, so already one nonzero scalar term gives Λ_i·A=ℤ_q. Also |Λ*·A|=|{0}|=1<εq.

Now suppose m≥1. We apply Lemma 3 successively m times, always with error ε/m. Put q₀=1, and let every φ_(0,c):ℤ₁→ℤ₁ be the identity. The normalization equations hold trivially.

Suppose q_(z−1) and (φ_(z−1,c):c∈C) have been constructed, with q_(z−1) coprime to N. Apply Lemma 3 with q=q_(z−1), the same N, and error ε/m. Write its new modulus as q′_z, its functions as φ_(z,c), and its exceptional set as E_z. Put q_z=q_(z−1)q′_z, and identify ℤ_(q_z) with ℤ_(q_(z−1))×ℤ_(q′_z) by the Chinese remainder theorem. Inductively, q_z is coprime to N.

After m steps, put q=q_m and φ_c=φ_(m,c). By construction,

  Σ_(j=1)^(k_i) λ_(i,j)φ_((i,j))(x)=x  (x∈ℤ_q, 1≤i≤k).

Define A={φ_c(x):c∈C, x∈ℤ_q}. For every x∈ℤ_q and every i, the normalization identity expresses x as an element of Λ_i·A. Hence Λ_i·A=ℤ_q for all i.

To estimate |Λ*·A|, write an arbitrary element as x=Σ_(j=1)^m λ*_j φ_(c_j)(x_j), where c_j∈C and x_j∈ℤ_q. For 1≤z≤m, let π_z:ℤ_(q_z)→ℤ_(q_(z−1)) be projection onto the first coordinate, and for 0≤z≤m define ρ_z=π_(z+1)∘⋯∘π_m:ℤ_q→ℤ_(q_z), where ρ_m is the identity. Consider X_z={ρ_z(x₁),…,ρ_z(x_m)}. Then

  |X_m|≥|X_(m−1)|≥⋯≥|X₀|=1,  |X_m|≤m.

If all m inequalities were strict, we would have |X_m|≥m+1. Thus there is some z∈[m] for which |X_z|=|X_(z−1)|. Since X_(z−1)=π_z(X_z), this means that π_z is injective on X_z.

The compatibility relations from Lemma 3, applied at every stage, give ρ_z∘φ_(m,c)=φ_(z,c)∘ρ_z. Therefore

  ρ_z(x)=Σ_(j=1)^m λ*_j φ_(z,c_j)(ρ_z(x_j)).

The injectivity just established is exactly the condition in the definition of E_z, so ρ_z(x)∈E_z. Consequently x∈ρ_z^(−1)(E_z).

The surjective homomorphism ρ_z has all fibers of size q/q_z. Since Lemma 3 gave |E_z|<(ε/m)q_z,

  |ρ_z^(−1)(E_z)|=|E_z|q/q_z<εq/m.

Every element of Λ*·A lies in one of these m preimages. Taking their union yields |Λ*·A|<m(εq/m)=εq, as required.

### Proof of Lemma 5

If k=1, take q=1 and A=ℤ₁; the family of inequalities is empty. Assume now that k≥2.

Apply Lemma 4 with target multiset Λ₁, exceptional multiset Λ₂, N=1, and error ε. This gives q₁ and A₁⊆ℤ_(q₁) such that

  Λ₁·A₁=ℤ_(q₁),  |Λ₂·A₁|<εq₁=ε|Λ₁·A₁|.

For 2≤t<k, suppose inductively that q_(t−1) and A_(t−1)⊆ℤ_(q_(t−1)) satisfy

  |Λ_(j+1)·A_(t−1)|<ε|Λ_j·A_(t−1)|  (1≤j<t).

Choose ε_t>0 sufficiently small that

  ε_t|Λ_(t+1)·A_(t−1)|<ε|Λ_t·A_(t−1)|.

Apply Lemma 4 with targets Λ₁,…,Λ_t, exceptional multiset Λ_(t+1), N=q_(t−1), and error ε_t. Its non-domination hypothesis follows from the hypothesis of Lemma 5. We obtain q coprime to q_(t−1) and A⊆ℤ_q such that

  Λ_j·A=ℤ_q  (1≤j≤t),  |Λ_(t+1)·A|<ε_tq.

Put q_t=qq_(t−1), and let A_t⊆ℤ_(q_t) be the image of A×A_(t−1) under the Chinese remainder isomorphism.

For any multiset Λ, independent choices in the two coordinates give

  Λ·(A×A_(t−1))=(Λ·A)×(Λ·A_(t−1)),

and hence

  |Λ·A_t|=|Λ·A|·|Λ·A_(t−1)|.                                      (3)

For 1≤j<t, we have Λ_(j+1)·A=ℤ_q, because j+1≤t. Thus (3) and the induction hypothesis give

  |Λ_(j+1)·A_t|=q|Λ_(j+1)·A_(t−1)|
  <qε|Λ_j·A_(t−1)|=ε|Λ_j·A_t|.

For the new inequality, again using (3),

  |Λ_(t+1)·A_t|=|Λ_(t+1)·A|·|Λ_(t+1)·A_(t−1)|
  <qε_t|Λ_(t+1)·A_(t−1)|
  <qε|Λ_t·A_(t−1)|=ε|Λ_t·A_t|,

where the last equality uses Λ_t·A=ℤ_q. This completes the induction. Taking q=q_(k−1) and A=A_(k−1) proves Lemma 5.

## Proof of the theorem

For each i, define w_i=wt(Λ_i)=Σ_(λ∈Λ_i)|λ|, where the sum counts multiset elements with multiplicity. Choose ε>0 satisfying ε<1/(2w_i+1) for 1≤i≤k. Lemma 5 supplies a positive integer q and a subset B⊆ℤ_q such that

  |Λ_(i+1)·B|<ε|Λ_i·B|  (1≤i<k).                                  (4)

Let A⊆{0,1,…,q−1} be the set of standard representatives of the elements of B. We claim that this finite subset of ℤ has the required property.

Consider any multiset Λ of nonzero integers, and let π:ℤ→ℤ_q be the canonical projection. Projection maps Λ·A onto Λ·B: given any representation of an element of the latter, lift each element of B used in the representation to its representative in A. Therefore

  |Λ·B|≤|Λ·A|.                                                         (5)

We also prove an upper bound. If Λ=∅, both dilates are {0}, so |Λ·A|=(2wt(Λ)+1)|Λ·B|=1. Otherwise write Λ={λ₁,…,λ_h} and w=wt(Λ)>0. Every a∈Λ·A has the form a=Σ_(j=1)^h λ_ja_j with 0≤a_j≤q−1, and hence

  |a|≤Σ_(j=1)^h |λ_j|(q−1)<wq.

For any fixed residue class modulo q, the open interval (−wq,wq) contains at most 2w integers from that class: partitioning the interval into 2w consecutive blocks of length q shows that each block contains at most one such integer. Thus every element of Λ·B has at most 2w preimages in Λ·A. It follows that

  |Λ·A|≤2w|Λ·B|≤(2w+1)|Λ·B|.                                      (6)

Finally, for each 1≤i<k, apply (6) to Λ_(i+1), then (4), and then (5) to Λ_i:

  |Λ_(i+1)·A|≤(2w_(i+1)+1)|Λ_(i+1)·B|
  <(2w_(i+1)+1)ε|Λ_i·B|
  <|Λ_i·B|≤|Λ_i·A|.

The second strict inequality uses (2w_(i+1)+1)ε<1. Hence

  |Λ₁·A|>|Λ₂·A|>⋯>|Λ_k·A|.

For k=1, this chain is vacuously satisfied. This completes the proof.

## Provenance appendix

- Lemma 1 is a restatement of packet node n00007 (Lemma 2.1, dilates.tex:228–265), with the determinant and domination details written explicitly.
- Lemma 2 is packet node n00028 (Corollary 2.2, dilates.tex:271–285).
- Lemma 3 is packet node n00034 (Lemma 2.3, dilates.tex:289–374), stated in the case m≥1 in which it is used.
- Lemma 4 is packet node n00004 (Lemma 1.4, dilates.tex:171–183 and 376–426).
- Lemma 5 is packet node n00139 (Corollary 3.1, dilates.tex:500–547).
- The final lifting argument follows target node n00002 and human_proof.md (dilates.tex:551–581), with the projection and fiber bounds proved in full.

No external paper-specific result is used. All five internal results needed for the proof are proved above.
