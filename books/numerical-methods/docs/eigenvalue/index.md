---
title: Eigenvalues
---

# Eigenvalues

**You have one of these when** you ask which values are allowed — which
frequencies, which loads, which energies — rather than what any one of them is.

**Eigenvalues, not [parabolic](../parabolic/).** The answer is a set of allowed
values, fixed once the matrix is written. A parabolic answer moves forward in
time.

## What you are modelling

A system with patterns in it. Most patterns get distorted or decayed by the
system. A few come back unchanged, scaled by a number. Those numbers are the
answer, and they decide what the system is like: how it rings, when it buckles,
whether it is stable.

## The model you write down

$$
A x = \lambda x ,
$$

or, when two matrices are involved because one of them carries the mass or the
metric,

$$
A x = \lambda B x .
$$

The vector $x$ is the pattern. The scalar $\lambda$ is what the system does to
it.

## What it becomes on a computer

**Worked number.** The matrix $\begin{bmatrix}2&1\\1&2\end{bmatrix}$ has
eigenvalues $1$ and $3$: subtract $\lambda$ from the diagonal and set the
determinant to zero.

A matrix, usually large and sparse, and usually not written down on purpose. It
arrives from somewhere else: a discretised structure, a linearisation about an
equilibrium, a network of links. So the method depends on what you can *do* with
the matrix, not on its entries. A **Krylov method** builds a small subspace from
repeated products $Av$ and solves the eigenvalue problem inside that subspace.

- Can you multiply by it cheaply? Then a Krylov method is open to you.
- Can you solve with it, or with a shifted version? Then the eigenvalue you want
  can be turned into the largest one of another problem.
- Is it small and dense? Then compute all of them, and stop worrying.

The gap between the two eigenvalues is the speed. The figure multiplies a vector
by a symmetric matrix and draws it turning toward the dominant eigenvector. The
ratio of the second eigenvalue to the first is the factor by which the wrong
direction shrinks each step.

:::figure power-lab

## The signature

The answers are a discrete set, not a curve. The question is usually *local* —
the first three modes, the smallest one, the one nearest zero — and that
locality is what makes the problem tractable on a matrix with a million rows.

Eigenvalues are also the standard way a stability question is asked: perturb the
equilibrium, linearise, and look at the sign of the real part.

## Flags that matter here

- **Non-symmetric.** Complex eigenvalues arrive in pairs, and a real-only solver
  will either fail or silently lie.
- **Generalised, with a singular $B$ .** Infinite eigenvalues appear. That is
  not a bug; it is what a constraint looks like.
- **Non-linear in $\lambda$ .** The eigenvalue is inside the matrix — a
  frequency in a foundation, a delay in a control loop. Then each step is a root
  problem again, and the safe methods are the ones built on linear solves.

## Techniques

Every method named here is in [Methods, A to Z](../techniques/#eigenvalues),
with its price and what it will not do.

**Start from the model you have.** Each row is a property of the model in front
of you, the methods that fit it, and what the fit costs. The method-keyed table
below is the same list sorted by name.

<!-- table: cards -->
| what your model is | the methods that fit | the price |
|---|---|---|
| the largest eigenvalue, and a matrix you can multiply | [Power iteration](../techniques/#power-iteration) | one eigenvalue, and it may converge slowly |
| the one nearest a value you choose | Inverse iteration, shift-invert | a factorisation per shift |
| symmetric, and several eigenvalues | Lanczos, subspace iteration | reorthogonalisation is the cost |
| non-symmetric | Arnoldi, QR algorithm | storage grows with the basis |
| generalised, or a singular $B$ | [QZ](../techniques/#qz) | cubic, and it is dense |
| a non-linear eigenvalue, or a large sparse one | Jacobi–Davidson, contour integral (FEAST) | a solve inside every step |

<!-- table: cards -->
| technique | what it does | when it wins | when it is the wrong tool |
|---|---|---|---|
| [Power iteration](../techniques/#power-iteration) | Multiplies repeatedly; finds the largest | One dominant eigenvalue, cheap multiply | You want the smallest, or two eigenvalues are close |
| [Inverse iteration, shift-invert](../techniques/#inverse-iteration) | Multiplies by $(A-\sigma I)^{-1}$ | An eigenvalue near $\sigma$ | Each step needs a linear solve |
| [Lanczos](../techniques/#lanczos) | Krylov subspace, symmetric matrices | A few extreme eigenvalues, large sparse $A$ | Non-symmetric matrices |
| [Arnoldi](../techniques/#lanczos) | Krylov subspace, general matrices | A few extreme eigenvalues, non-symmetric | Memory: it stores every vector unless restarted |
| [QR algorithm](../techniques/#qr-algorithm) | Similarity transformations to triangular form | All eigenvalues of a dense matrix | Large sparse problems |
| [QZ](../techniques/#qz) | Generalised problem $Ax=\lambda Bx$ | Singular or ill-conditioned $B$ | Large sparse problems; it is dense |
| [Jacobi–Davidson](../techniques/#jacobi-davidson) | Subspace correction aimed at one eigenvalue | Interior eigenvalues, non-linear problems | You need many eigenvalues |
| [Subspace iteration](../techniques/#subspace-iteration) | Several vectors at once | A block of dominant eigenvalues | Interior eigenvalues |
| [Contour integral (FEAST)](../techniques/#contour-integral) | Integrates around a region of the complex plane | All eigenvalues in a window | Very large problems without a good solver |

## Systems that live here

- The bounce and wheel-hop frequencies of a quarter car: one mass or two changes
  the answer.
- Buckling of a chassis member: the smallest load at which it gives way.
- Brake squeal and flutter: a complex eigenvalue with a positive real part.
- Linear stability of a flow, where the eigenvalues of the linearised operator
  decide whether a disturbance grows.
- Molecular energy levels, from the Schrödinger equation.
- PageRank: the stationary vector of a link matrix.
- Principal components: the directions in which data varies most.

## What goes wrong

<!-- table: cards -->
| symptom | cause | fix |
|---|---|---|
| A complex eigenvalue arrives and the code assumed real | The matrix is non-symmetric | Complex arithmetic, or work with the real block |
| The smallest eigenvalue comes out wrong | Power iteration converges to the largest | [Shift-invert](../techniques/#inverse-iteration) about zero |
| A known mode is missing | The start vector was orthogonal to it | Try several starts; use a block method |
| Spurious eigenvalues near a boundary | The discretisation, not the physics | Refine, and check convergence of each eigenvalue |
| The solver reports an infinite eigenvalue | A generalised problem with singular $B$ | That is a constraint; use QZ and read it as such |

## Used in this collection

:::used

## Read next

- [The same corner, five ways](../worked-case/index.md) — this class, worked
  on one mechanism with the numbers beside it.
- [Finding a chosen eigenvalue](shift-and-invert/index.md) — the working under
  this class: the shift that finds any eigenvalue, not only the largest.
- [Root finding](../root/index.md) — an eigenvalue of a small matrix is the root
  of its determinant.
- [Hyperbolic](../hyperbolic/index.md) — the stability of a wave problem is an
  eigenvalue question in disguise.
- [When it goes wrong](../symptoms/index.md) — the symptom table for every
  class.
- [Study notes: Eigenvalues](study-notes/index.md) — interactive checks,
  predictions and shift-and-invert drills for this section.

Back to the map: [the nine kinds](../index.md) puts this class among the
other eight.
