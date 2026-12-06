/// Levenberg–Marquardt from the current Q, for a redundant model. Returns the infinity
/// norm of the residual; -1 means the normal equations were singular.
#[no_mangle]
pub extern "C" fn solve(iters: i32) -> f64 {
    let mut q: [f64; N] = read(O_Q);
    let g: [f64; G] = read(O_G);
    let t: [f64; A] = read(O_T);
    let mut out = [0.0f64; M];
    let mut jac = [0.0f64; N * M];
    let mut worst = residual(&q, &g, &t, &mut out, &mut jac);
    let mut lambda = 1e-6f64;
    for _ in 0..iters {
        if worst < 1e-12 {
            break;
        }
        let mut a = [0.0f64; N * N];
        let mut b = [0.0f64; N];
        for i in 0..M {
            for p in 0..N {
                b[p] -= jac[i * N + p] * out[i];
            }
        }
        for p in 0..N {
            for r in 0..N {
                let mut s = 0.0f64;
                for i in 0..M {
                    s += jac[i * N + p] * jac[i * N + r];
                }
                a[p * N + r] = s;
            }
        }
        for d in 0..N {
            a[d * N + d] += lambda * (a[d * N + d] + 1e-12);
        }
        if !solve_linear(N, &mut a, &mut b) {
            return -1.0;
        }
        let mut trial = q;
        for i in 0..N {
            trial[i] += b[i];
        }
        let mut out_trial = [0.0f64; M];
        let mut jac_trial = [0.0f64; N * M];
        let value = residual(&trial, &g, &t, &mut out_trial, &mut jac_trial);
        if value < worst {
            q = trial;
            out = out_trial;
            jac = jac_trial;
            worst = value;
            lambda = (lambda * 0.3).max(1e-12);
        } else {
            lambda = (lambda * 10.0).min(1e9);
        }
    }
    write(O_Q, &q);
    worst
}
