/// Damped Newton from the current Q. Returns the infinity norm of the residual; a
/// negative value means a singular or non-square Jacobian (-1) or no improving step (-2).
#[no_mangle]
pub extern "C" fn solve(iters: i32) -> f64 {
    if M != N {
        return -1.0;
    }
    let mut q: [f64; N] = read(O_Q);
    let g: [f64; G] = read(O_G);
    let t: [f64; A] = read(O_T);
    let mut out = [0.0f64; M];
    let mut jac = [0.0f64; N * M];
    let mut worst = residual(&q, &g, &t, &mut out, &mut jac);
    let mut status = -2.0;
    for _ in 0..iters {
        if worst < 1e-12 {
            status = worst;
            break;
        }
        let mut a = [0.0f64; N * N];
        let mut b = [0.0f64; N];
        for k in 0..N * N {
            a[k] = jac[k];
        }
        for i in 0..N {
            b[i] = -out[i];
        }
        if !solve_linear(N, &mut a, &mut b) {
            status = -1.0;
            break;
        }
        let base = worst;
        let mut alpha = 1.0;
        let mut moved = false;
        for _ in 0..12 {
            let mut trial = q;
            for i in 0..N {
                trial[i] += alpha * b[i];
            }
            let mut out_trial = [0.0f64; M];
            let mut jac_trial = [0.0f64; N * M];
            let value = residual(&trial, &g, &t, &mut out_trial, &mut jac_trial);
            if value < base {
                q = trial;
                worst = value;
                out = out_trial;
                jac = jac_trial;
                moved = true;
                status = worst;
                break;
            }
            alpha *= 0.5;
        }
        if !moved {
            status = -2.0;
            break;
        }
    }
    write(O_Q, &q);
    status
}
