// ---- dynamics: M qddot + C = f - Phi^T lambda, with Phi qddot = gamma ----
const K: usize = N + R;
/// The saddle system's constraint block is regularised: a dynamics model has a free
/// direction, so the constraint rows have a left null vector and the system is singular.
const EPS: f64 = 1e-10;

/// `d(p + R o)/dq` for the seven pose parameters, at a body's centre of mass.
#[inline]
fn pjac(o: [f64; 3], w: f64, x: f64, y: f64, z: f64) -> [[f64; 7]; 3] {
    let v = [x, y, z];
    let mut j = [[0.0f64; 7]; 3];
    for k in 0..3 {
        j[k][k] = 1.0;
    }
    let c = cross3(v, o);
    for k in 0..3 {
        j[k][3] = 2.0 * (w * o[k] + c[k]);
    }
    let vo = dot3(v, o);
    for k in 0..3 {
        let mut axis = [0.0f64; 3];
        axis[k] = 1.0;
        let a = cross3(axis, o);
        for r in 0..3 {
            j[r][4 + k] = 2.0 * (-v[k] * o[r] + axis[r] * vo + v[r] * o[k] + w * a[r]);
        }
    }
    j
}

/// `omega = W(q) qdot`: the world-frame angular velocity from the quaternion rate.
#[inline]
fn omega_map(w: f64, x: f64, y: f64, z: f64) -> [[f64; 4]; 3] {
    let mut m = [[0.0f64; 4]; 3];
    m[0] = [2.0 * -x, 2.0 * w, 2.0 * -z, 2.0 * y];
    m[1] = [2.0 * -y, 2.0 * z, 2.0 * w, 2.0 * -x];
    m[2] = [2.0 * -z, 2.0 * -y, 2.0 * x, 2.0 * w];
    m
}

/// One body's 7x7 block of M.
#[inline]
fn body_block(b: usize, q: &[f64; N]) -> [[f64; 7]; 7] {
    let s = BODY_START[b];
    let (w, x, y, z) = (q[s + 3], q[s + 4], q[s + 5], q[s + 6]);
    let jv = pjac(BODY_COM[b], w, x, y, z);
    let om = omega_map(w, x, y, z);
    let i = BODY_INERTIA[b];
    let inertia = [[i[0], i[3], i[4]], [i[3], i[1], i[5]], [i[4], i[5], i[2]]];
    let mut out = [[0.0f64; 7]; 7];
    for r in 0..7 {
        for c in 0..7 {
            let mut acc = 0.0;
            for k in 0..3 {
                acc += jv[k][r] * jv[k][c];
            }
            out[r][c] = BODY_MASS[b] * acc;
        }
    }
    for r in 3..7 {
        for c in 3..7 {
            let mut acc = 0.0;
            for k in 0..3 {
                for l in 0..3 {
                    acc += om[k][r - 3] * inertia[k][l] * om[l][c - 3];
                }
            }
            out[r][c] += acc;
        }
    }
    out
}

#[inline]
fn kinetic_body(b: usize, q: &[f64; N], v: &[f64; N]) -> f64 {
    let s = BODY_START[b];
    let block = body_block(b, q);
    let mut sum = 0.0;
    for r in 0..7 {
        for c in 0..7 {
            sum += v[s + r] * block[r][c] * v[s + c];
        }
    }
    0.5 * sum
}

/// `C = Mdot qdot - d(half qdot^T M qdot)/dq`, per body.
fn velocity_products(q: &[f64; N], v: &[f64; N], out: &mut [f64; N]) {
    let mut speed = 0.0;
    for i in 0..N {
        speed += v[i] * v[i];
    }
    let speed = speed.sqrt();
    let step = if speed > 0.0 { 1e-7 / speed } else { 0.0 };
    for i in 0..N {
        out[i] = 0.0;
    }
    for b in 0..NB {
        let s = BODY_START[b];
        let mut grad = [0.0f64; 7];
        for j in 0..7 {
            let h = 1e-7 * (1.0 + q[s + j].abs());
            let mut qp = *q;
            let mut qm = *q;
            qp[s + j] += h;
            qm[s + j] -= h;
            grad[j] = (kinetic_body(b, &qp, v) - kinetic_body(b, &qm, v)) / (2.0 * h);
        }
        if step > 0.0 {
            let mut qp = *q;
            let mut qm = *q;
            for i in 0..N {
                qp[i] += step * v[i];
                qm[i] -= step * v[i];
            }
            let bp = body_block(b, &qp);
            let bm = body_block(b, &qm);
            for r in 0..7 {
                let mut fp = 0.0;
                let mut fm = 0.0;
                for c in 0..7 {
                    fp += bp[r][c] * v[s + c];
                    fm += bm[r][c] * v[s + c];
                }
                out[s + r] = (fp - fm) / (2.0 * step) - grad[r];
            }
        } else {
            for r in 0..7 {
                out[s + r] = -grad[r];
            }
        }
    }
}

/// Gravity, the study's loads, and the springs' and dampers' internal forces.
fn forces(
    q: &[f64; N],
    v: &[f64; N],
    g: &[f64; G],
    t: &[f64; A],
    ld: &[f64; LD],
    out: &mut [f64; N],
) {
    *out = applied(q, g, ld);
    for b in 0..NB {
        let s = BODY_START[b];
        let (w, x, y, z) = (q[s + 3], q[s + 4], q[s + 5], q[s + 6]);
        let jv = pjac(BODY_COM[b], w, x, y, z);
        for r in 0..7 {
            let mut acc = 0.0;
            for k in 0..3 {
                acc += jv[k][r] * BODY_MASS[b] * GRAVITY[k];
            }
            out[s + r] += acc;
        }
    }
    let mut values = [0.0f64; M];
    let mut jac = [0.0f64; N * M];
    compute_inner(q, g, t, &mut values, &mut jac);
    for s in 0..S {
        let row = SPRING_ROWS[s];
        let compliance = g[SPRING_C[s]];
        let tension = if compliance != 0.0 {
            values[row] / compliance
        } else {
            0.0
        };
        let mut rate = 0.0;
        for i in 0..N {
            rate += jac[row * N + i] * v[i];
        }
        let force = tension + SPRING_DAMPING[s] * rate;
        for i in 0..N {
            out[i] -= force * jac[row * N + i];
        }
    }
}

/// `gamma = -d(Phi_q qdot)/dt`, at constant q.
fn gamma(q: &[f64; N], v: &[f64; N], g: &[f64; G], t: &[f64; A], out: &mut [f64; R]) {
    let mut speed = 0.0;
    for i in 0..N {
        speed += v[i] * v[i];
    }
    let speed = speed.sqrt();
    if speed == 0.0 {
        for r in 0..R {
            out[r] = 0.0;
        }
        return;
    }
    let step = 1e-6 / speed;
    let mut qp = *q;
    let mut qm = *q;
    for i in 0..N {
        qp[i] += step * v[i];
        qm[i] -= step * v[i];
    }
    let mut values = [0.0f64; M];
    let mut jacp = [0.0f64; N * M];
    let mut jacm = [0.0f64; N * M];
    compute_inner(&qp, g, t, &mut values, &mut jacp);
    compute_inner(&qm, g, t, &mut values, &mut jacm);
    for r in 0..R {
        let row = CONSTRAINED[r];
        let mut acc = 0.0;
        for i in 0..N {
            acc += (jacp[row * N + i] - jacm[row * N + i]) / (2.0 * step) * v[i];
        }
        out[r] = -acc;
    }
}

/// One acceleration, by the saddle-point system.
fn accel(
    q: &[f64; N],
    v: &[f64; N],
    g: &[f64; G],
    t: &[f64; A],
    ld: &[f64; LD],
    out: &mut [f64; N],
    lam: &mut [f64; R],
) {
    let mut m = [0.0f64; N * N];
    for b in 0..NB {
        let block = body_block(b, q);
        let s = BODY_START[b];
        for r in 0..7 {
            for c in 0..7 {
                m[(s + r) * N + (s + c)] = block[r][c];
            }
        }
    }
    let mut f = [0.0f64; N];
    forces(q, v, g, t, ld, &mut f);
    let mut c = [0.0f64; N];
    velocity_products(q, v, &mut c);
    for i in 0..N {
        f[i] -= c[i];
    }
    let mut values = [0.0f64; M];
    let mut jac = [0.0f64; N * M];
    compute_inner(q, g, t, &mut values, &mut jac);
    let mut gam = [0.0f64; R];
    gamma(q, v, g, t, &mut gam);
    let mut a = [0.0f64; K * K];
    for i in 0..N {
        for j in 0..N {
            a[i * K + j] = m[i * N + j];
        }
    }
    for r in 0..R {
        let row = CONSTRAINED[r];
        for j in 0..N {
            let value = jac[row * N + j];
            a[j * K + (N + r)] = value;
            a[(N + r) * K + j] = value;
        }
        a[(N + r) * K + (N + r)] = -EPS;
    }
    let mut rhs = [0.0f64; K];
    for i in 0..N {
        rhs[i] = f[i];
    }
    for r in 0..R {
        rhs[N + r] = gam[r];
    }
    if !solve_linear(K, &mut a, &mut rhs) {
        for i in 0..N {
            out[i] = f64::NAN;
        }
        for r in 0..R {
            lam[r] = f64::NAN;
        }
        return;
    }
    for i in 0..N {
        out[i] = rhs[i];
    }
    for r in 0..R {
        lam[r] = rhs[N + r];
    }
}

/// The smallest correction `Jᵀ μ` with `J Jᵀ μ = -rhs` over the constrained rows, or `None` if
/// that Gram system is singular. `+εI`, scaled to the matrix, because a dynamics model has a
/// free direction and the Gram matrix inherits its null space.
fn gram_step(jac: &[f64; N * M], rhs: &[f64; R]) -> Option<[f64; N]> {
    let mut gram = [0.0f64; R * R];
    let mut mu = [0.0f64; R];
    let mut scale = 0.0f64;
    for r in 0..R {
        for c in 0..R {
            let mut acc = 0.0;
            for i in 0..N {
                acc += jac[CONSTRAINED[r] * N + i] * jac[CONSTRAINED[c] * N + i];
            }
            gram[r * R + c] = acc;
            if acc > scale {
                scale = acc;
            }
        }
        mu[r] = -rhs[r];
    }
    let eps = 1e-12 * scale;
    for r in 0..R {
        gram[r * R + r] += eps;
    }
    if !solve_linear(R, &mut gram, &mut mu) {
        return None;
    }
    let mut step = [0.0f64; N];
    for i in 0..N {
        for r in 0..R {
            step[i] += jac[CONSTRAINED[r] * N + i] * mu[r];
        }
    }
    Some(step)
}

/// The constrained rows of `Φ` and of `Φ_q v`, from one evaluation.
fn violations(
    q: &[f64; N],
    v: &[f64; N],
    g: &[f64; G],
    t: &[f64; A],
    jac: &mut [f64; N * M],
) -> ([f64; R], [f64; R]) {
    let mut values = [0.0f64; M];
    compute_inner(q, g, t, &mut values, jac);
    let mut position = [0.0f64; R];
    let mut velocity = [0.0f64; R];
    for r in 0..R {
        position[r] = values[CONSTRAINED[r]];
        for i in 0..N {
            velocity[r] += jac[CONSTRAINED[r] * N + i] * v[i];
        }
    }
    (position, velocity)
}

/// Put the state back on the manifold, by the smallest correction that does it.
fn project(q: &mut [f64; N], v: &mut [f64; N], g: &[f64; G], t: &[f64; A]) {
    let mut jac = [0.0f64; N * M];
    for _ in 0..4 {
        let (position, _) = violations(q, v, g, t, &mut jac);
        if maxabs(&position) < 1e-13 {
            break;
        }
        match gram_step(&jac, &position) {
            Some(step) => {
                for i in 0..N {
                    q[i] += step[i];
                }
            }
            None => break,
        }
    }
    for _ in 0..2 {
        let (_, drift) = violations(q, v, g, t, &mut jac);
        if maxabs(&drift) < 1e-13 {
            break;
        }
        match gram_step(&jac, &drift) {
            Some(step) => {
                for i in 0..N {
                    v[i] += step[i];
                }
            }
            None => break,
        }
    }
}

/// Renormalise every quaternion: a linear combination of unit quaternions is not one, and
/// the RK4 stages are linear combinations.
#[inline]
fn gauge(q: &mut [f64; N]) {
    for b in 0..NB {
        let s = BODY_START[b] + 3;
        let mut norm = 0.0;
        for k in 0..4 {
            norm += q[s + k] * q[s + k];
        }
        let norm = norm.sqrt();
        if norm != 0.0 {
            for k in 0..4 {
                q[s + k] /= norm;
            }
        }
    }
}

/// The state derivative `(v, a)` at `(q + h dq, v + h dv)`, renormalised first.
fn derivative(
    q: &[f64; N],
    v: &[f64; N],
    h: f64,
    dq: &[f64; N],
    dv: &[f64; N],
    g: &[f64; G],
    t: &[f64; A],
    ld: &[f64; LD],
) -> ([f64; N], [f64; N]) {
    let mut stage = *q;
    let mut speed = *v;
    for i in 0..N {
        stage[i] += h * dq[i];
        speed[i] += h * dv[i];
    }
    gauge(&mut stage);
    let mut acc = [0.0f64; N];
    let mut lam = [0.0f64; R];
    accel(&stage, &speed, g, t, ld, &mut acc, &mut lam);
    (speed, acc)
}

/// The acceleration at the current state. Returns its largest component.
#[no_mangle]
pub extern "C" fn accelerations() -> f64 {
    let q: [f64; N] = read(O_Q);
    let v: [f64; N] = read(O_V);
    let g: [f64; G] = read(O_G);
    let t: [f64; A] = read(O_T);
    let ld: [f64; LD] = read(O_LD);
    let mut out = [0.0f64; N];
    let mut lam = [0.0f64; R];
    accel(&q, &v, &g, &t, &ld, &mut out, &mut lam);
    write(O_ACC, &out);
    maxabs(&out)
}

/// Integrate from the current state: RK4 with a projection after every step.
/// Returns the worst constraint violation seen, or -1 if `steps` is below two or the state
/// left the numbers.
#[no_mangle]
pub extern "C" fn integrate(steps: i32) -> f64 {
    if steps < 2 {
        return -1.0;
    }
    let steps = if steps as usize > ALLOC {
        ALLOC
    } else {
        steps as usize
    };
    let mut q: [f64; N] = read(O_Q);
    let mut v: [f64; N] = read(O_V);
    let g: [f64; G] = read(O_G);
    let t: [f64; A] = read(O_T);
    let ld: [f64; LD] = read(O_LD);
    let zero = [0.0f64; N];
    gauge(&mut q);
    let mut worst = 0.0f64;
    let mut jac = [0.0f64; N * M];
    for step in 0..steps {
        if step > 0 {
            let (k1q, k1v) = derivative(&q, &v, 0.0, &zero, &zero, &g, &t, &ld);
            let (k2q, k2v) = derivative(&q, &v, 0.5 * DT, &k1q, &k1v, &g, &t, &ld);
            let (k3q, k3v) = derivative(&q, &v, 0.5 * DT, &k2q, &k2v, &g, &t, &ld);
            let (k4q, k4v) = derivative(&q, &v, DT, &k3q, &k3v, &g, &t, &ld);
            for i in 0..N {
                q[i] += DT / 6.0 * (k1q[i] + 2.0 * k2q[i] + 2.0 * k3q[i] + k4q[i]);
                v[i] += DT / 6.0 * (k1v[i] + 2.0 * k2v[i] + 2.0 * k3v[i] + k4v[i]);
            }
            project(&mut q, &mut v, &g, &t);
            gauge(&mut q);
        }
        let (position, _) = violations(&q, &v, &g, &t, &mut jac);
        let here = maxabs(&position);
        if here.is_nan() || here > worst {
            worst = here;
        }
        write(O_TRAJ + step * N, &q);
        write(O_TRAJV + step * N, &v);
    }
    write(O_Q, &q);
    write(O_V, &v);
    if worst.is_nan() {
        -1.0
    } else {
        worst
    }
}
