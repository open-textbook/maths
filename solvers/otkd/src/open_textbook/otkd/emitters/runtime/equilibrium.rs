/// The KKT system's dimension: the pose unknowns, then one multiplier per constrained row.
const K: usize = N + R;

#[inline]
fn kkt(x: &[f64], g: &[f64; G], t: &[f64; A], ld: &[f64; LD], out: &mut [f64]) {
    let mut q = [0.0f64; N];
    for i in 0..N {
        q[i] = x[i];
    }
    let mut rows = [0.0f64; M];
    let mut jac = [0.0f64; N * M];
    compute_inner(&q, g, t, &mut rows, &mut jac);
    let mut grad = [0.0f64; N];
    for s in 0..S {
        let scale = rows[SPRING_ROWS[s]] / g[SPRING_C[s]];
        for j in 0..N {
            grad[j] += scale * jac[SPRING_ROWS[s] * N + j];
        }
    }
    let load = applied(&q, g, ld);
    for j in 0..N {
        grad[j] -= load[j];
    }
    for r in 0..R {
        let lam = x[N + r];
        for j in 0..N {
            grad[j] -= jac[CONSTRAINED[r] * N + j] * lam;
        }
    }
    for j in 0..N {
        out[j] = grad[j] / FORCE_SCALE;
    }
    for r in 0..R {
        out[N + r] = rows[CONSTRAINED[r]];
    }
}

/// Newton on the KKT residual. Returns its infinity norm, or -1 if the system was
/// singular.
#[no_mangle]
pub extern "C" fn solve(iters: i32) -> f64 {
    let q: [f64; N] = read(O_Q);
    let g: [f64; G] = read(O_G);
    let t: [f64; A] = read(O_T);
    let ld: [f64; LD] = read(O_LD);
    let mut x = [0.0f64; K];
    for i in 0..N {
        x[i] = q[i];
    }
    let mut r = [0.0f64; K];
    kkt(&x, &g, &t, &ld, &mut r);
    let mut worst = maxabs(&r);
    for _ in 0..iters {
        // Tight, because the finite-difference Newton approaches the root from one side and
        // stops wherever the threshold is.
        if worst < 1e-13 {
            break;
        }
        let mut a = [0.0f64; K * K];
        for j in 0..K {
            let h = 1e-7 * (1.0 + x[j].abs());
            let mut xp = x;
            let mut xm = x;
            xp[j] += h;
            xm[j] -= h;
            let mut rp = [0.0f64; K];
            let mut rm = [0.0f64; K];
            kkt(&xp, &g, &t, &ld, &mut rp);
            kkt(&xm, &g, &t, &ld, &mut rm);
            for i in 0..K {
                a[i * K + j] = (rp[i] - rm[i]) / (2.0 * h);
            }
        }
        let mut step = [0.0f64; K];
        for i in 0..K {
            step[i] = -r[i];
        }
        if !solve_linear(K, &mut a, &mut step) {
            return -1.0;
        }
        let base = worst;
        let mut alpha = 1.0;
        let mut moved = false;
        for _ in 0..16 {
            let mut trial = x;
            for i in 0..K {
                trial[i] += alpha * step[i];
            }
            let mut cand = [0.0f64; K];
            kkt(&trial, &g, &t, &ld, &mut cand);
            let value = maxabs(&cand);
            if value < base {
                x = trial;
                r = cand;
                worst = value;
                moved = true;
                break;
            }
            alpha *= 0.5;
        }
        if !moved {
            break;
        }
    }
    write(O_Q, &x[..N]);
    worst
}
