//! Noise that repeats without a seam: the beginning of grass, clouds, wood and concrete.
use crate::helpers;

/// A number from 0 to 1 that only depends on these numbers.
pub fn dice(seed: u64, a: usize, b: usize) -> f32 {
    let mut x = seed.wrapping_mul(0x9E37_79B9_7F4A_7C15) ^ (a as u64).wrapping_mul(0xBF58_476D_1CE4_E5B9) ^ (b as u64).wrapping_mul(0x94D0_49BB_1331_11EB);
    x = (x ^ (x >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
    x = (x ^ (x >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
    ((x ^ (x >> 31)) >> 40) as f32 / (1u64 << 24) as f32
}

/// Runs over all rows of a table with several threads.
pub fn rows<T: Send>(table: &mut [T], wide: usize, work: impl Fn(usize, &mut [T]) + Sync) {
    let part = (table.len() / wide).div_ceil(helpers());
    std::thread::scope(|scope| {
        for (k, lines) in table.chunks_mut(part * wide).enumerate() {
            let work = &work;
            scope.spawn(move || lines.chunks_mut(wide).enumerate().for_each(|(i, line)| work(k * part + i, line)));
        }
    });
}

/// Fast Fourier transform of one line. Its length is a power of two.
fn transform(line: &mut [(f32, f32)], roots: &[(f32, f32)]) {
    let n = line.len();
    for i in 0..n {
        let j = i.reverse_bits() >> (usize::BITS - n.trailing_zeros());
        if i < j {
            line.swap(i, j);
        }
    }
    let mut half = 1;
    while half < n {
        for block in line.chunks_mut(2 * half) {
            let (left, right) = block.split_at_mut(half);
            for ((a, b), &(c, s)) in left.iter_mut().zip(right).zip(roots.iter().step_by(n / 2 / half)) {
                let turned = (b.0 * c - b.1 * s, b.0 * s + b.1 * c);
                *b = (a.0 - turned.0, a.1 - turned.1);
                *a = (a.0 + turned.0, a.1 + turned.1);
            }
        }
        half *= 2;
    }
}

pub struct Clouds {
    size: usize,
    points: Vec<(f32, f32)>,
}

impl Clouds {
    /// A big `rough` gives soft clouds, a small one fine grain. `along` stretches them to the right, like the grain of wood.
    pub fn new(size: usize, rough: f32, along: f32, seed: u64) -> Self {
        let far = |i: usize| if i < size / 2 { i as f32 } else { i as f32 - size as f32 };
        let roots: Vec<_> = (0..size / 2).map(|i| (i as f32 / size as f32 * std::f32::consts::TAU).sin_cos()).map(|(s, c)| (c, s)).collect();
        let mut waves = vec![(0., 0.); size * size];
        rows(&mut waves, size, |x, line| {          // here the lines go downwards
            for (y, wave) in line.iter_mut().enumerate() {
                if x + y > 0 {
                    let strength = (far(x) * along).hypot(far(y)).max(1.).powf(-rough);
                    let (s, c) = (dice(seed, x, y) * std::f32::consts::TAU).sin_cos();
                    *wave = (strength * c, strength * s);
                }
            }
            transform(line, &roots);
        });
        let mut points = vec![(0., 0.); size * size];
        rows(&mut points, size, |y, line| {
            line.iter_mut().enumerate().for_each(|(x, point)| *point = waves[x * size + y]);
            transform(line, &roots);
        });
        let spread = (points.iter().map(|p| (p.0 * p.0) as f64).sum::<f64>() / points.len() as f64).sqrt() as f32 * 5.;
        rows(&mut points, size, |_, line| {
            line.iter_mut().for_each(|p| *p = ((0.5 + p.0 / spread).clamp(0., 1.), (0.5 + p.1 / spread).clamp(0., 1.)))
        });
        Clouds { size, points }
    }

    /// Two independent values from 0 to 1. The place goes from 0 to 1 to the right and downwards, and starts again.
    pub fn both(&self, x: f32, y: f32) -> (f32, f32) {
        let at = |v: f32| (v.rem_euclid(1.) * self.size as f32) as usize % self.size;
        self.points[at(y) * self.size + at(x)]
    }

    pub fn at(&self, x: f32, y: f32) -> f32 {
        self.both(x, y).0
    }
}
