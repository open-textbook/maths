#[no_mangle]
pub static mut MEM: [f64; TOTAL] = [0.0; TOTAL];

#[inline]
fn sub3(a: [f64; 3], b: [f64; 3]) -> [f64; 3] {
    [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
}
#[inline]
fn dot3(a: [f64; 3], b: [f64; 3]) -> f64 {
    a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
}
#[inline]
fn cross3(a: [f64; 3], b: [f64; 3]) -> [f64; 3] {
    [
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    ]
}
#[inline]
fn norm3(a: [f64; 3]) -> f64 {
    dot3(a, a).sqrt()
}
#[inline]
fn norm2(a: [f64; 2]) -> f64 {
    (a[0] * a[0] + a[1] * a[1]).sqrt()
}

/// Intersection of two front-view lines; NaN when they are parallel.
#[inline]
fn intersect2(a: [f64; 2], u: [f64; 2], c: [f64; 2], v: [f64; 2]) -> [f64; 2] {
    let cross = u[0] * v[1] - u[1] * v[0];
    let scale = norm2(u) * norm2(v);
    if scale == 0.0 || cross.abs() < 1e-12 * scale {
        return [f64::NAN, f64::NAN];
    }
    let t = ((c[0] - a[0]) * v[1] - (c[1] - a[1]) * v[0]) / cross;
    [a[0] + t * u[0], a[1] + t * u[1]]
}

#[inline]
fn unit_across(v: [f64; 3], zz: [f64; 3]) -> Option<[f64; 3]> {
    let d = dot3(v, zz);
    let p = sub3(v, [d * zz[0], d * zz[1], d * zz[2]]);
    let pn = norm3(p);
    if pn == 0.0 {
        return None;
    }
    Some([p[0] / pn, p[1] / pn, p[2] / pn])
}

/// Complete a site's declared axes into a right-handed orthonormal frame, z last.
#[inline]
fn frame(z: [f64; 3], x: Option<[f64; 3]>, y: Option<[f64; 3]>) -> Option<[f64; 9]> {
    let zn = norm3(z);
    if zn == 0.0 {
        return None;
    }
    let zz = [z[0] / zn, z[1] / zn, z[2] / zn];
    let xx = if let Some(v) = x {
        unit_across(v, zz)?
    } else if let Some(v) = y {
        cross3(unit_across(v, zz)?, zz)
    } else {
        let helper = if zz[0].abs() < 0.9 {
            [1.0, 0.0, 0.0]
        } else {
            [0.0, 1.0, 0.0]
        };
        unit_across(helper, zz)?
    };
    let yy = cross3(zz, xx);
    Some([
        xx[0], yy[0], zz[0], xx[1], yy[1], zz[1], xx[2], yy[2], zz[2],
    ])
}

#[inline]
fn point(mem: &[f64], index: usize) -> [f64; 3] {
    [
        mem[O_PTS + 3 * index],
        mem[O_PTS + 3 * index + 1],
        mem[O_PTS + 3 * index + 2],
    ]
}

#[inline]
fn read<const L: usize>(offset: usize) -> [f64; L] {
    let mut out = [0.0f64; L];
    unsafe {
        for i in 0..L {
            out[i] = MEM[offset + i];
        }
    }
    out
}

#[inline]
fn write(offset: usize, values: &[f64]) {
    unsafe {
        for i in 0..values.len() {
            MEM[offset + i] = values[i];
        }
    }
}

/// The infinity norm, NaN if any entry is NaN: a residual that is not a number has not converged.
#[inline]
fn maxabs(v: &[f64]) -> f64 {
    let mut worst = 0.0f64;
    for i in 0..v.len() {
        let a = v[i].abs();
        if a.is_nan() {
            return f64::NAN;
        }
        if a > worst {
            worst = a;
        }
    }
    worst
}

#[inline]
fn solve_linear(n: usize, a: &mut [f64], b: &mut [f64]) -> bool {
    for col in 0..n {
        let mut pivot = col;
        let mut best = a[col * n + col].abs();
        for row in col + 1..n {
            let value = a[row * n + col].abs();
            if value > best {
                best = value;
                pivot = row;
            }
        }
        if !(best >= 1e-14) {
            return false;
        }
        if pivot != col {
            for k in 0..n {
                a.swap(col * n + k, pivot * n + k);
            }
            b.swap(col, pivot);
        }
        let d = a[col * n + col];
        for row in col + 1..n {
            let f = a[row * n + col] / d;
            if f != 0.0 {
                for k in col..n {
                    a[row * n + k] -= f * a[col * n + k];
                }
                b[row] -= f * b[col];
            }
        }
    }
    for row in (0..n).rev() {
        let mut s = b[row];
        for k in row + 1..n {
            s -= a[row * n + k] * b[k];
        }
        b[row] = s / a[row * n + row];
    }
    true
}

#[inline]
fn residual(
    q: &[f64; N],
    g: &[f64; G],
    t: &[f64; A],
    out: &mut [f64; M],
    jac: &mut [f64; N * M],
) -> f64 {
    compute_inner(q, g, t, out, jac);
    maxabs(out)
}
