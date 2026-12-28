//! Learning from demonstrations: a small neural network finds out which speeds a person chose for what the robot noticed.
//!
//! Several networks learn the same thing side by side, each from another beginning. The robot follows their average, which
//! is steadier than any one of them.
use crate::{helpers, noise::dice};

const BATCH: usize = 128; // moments that are looked at in one step
const SPEED: f32 = 0.003; // how far the weights move in one step

/// Where Python can see how far it is: part done, first mistake, last mistake.
pub struct Progress(pub *mut f32);
unsafe impl Sync for Progress {}

impl Progress {
    fn tell(&self, part: f32, mistake: f32) {
        unsafe {
            if part == 0. {
                self.0.add(1).write_volatile(mistake);
            }
            self.0.add(2).write_volatile(mistake);
            self.0.write_volatile(part);
        }
    }
}

/// How many weights a network has: a table and one more number for each neuron of the next layer.
pub fn weights(sizes: &[usize]) -> usize {
    sizes.windows(2).map(|pair| (pair[0] + 1) * pair[1]).sum()
}

pub fn train(seen: &[f32], done: &[f32], sizes: &[usize], steps: usize, out: &mut [f32], progress: &Progress) {
    let nets: Vec<_> = out.chunks_mut(weights(sizes)).enumerate().collect();
    let queue = std::sync::Mutex::new(nets.into_iter());
    std::thread::scope(|scope| {
        for _ in 0..helpers() {
            scope.spawn(|| loop {
                let next = queue.lock().unwrap().next();
                let Some((k, net)) = next else { break };
                learn(seen, done, sizes, steps, k as u64, net, |part, mistake| if k == 0 { progress.tell(part, mistake) });
            });
        }
    });
    progress.tell(1., unsafe { progress.0.add(2).read_volatile() });
}

/// The same work, but with the wide registers of newer processors if there are any.
fn learn(seen: &[f32], done: &[f32], sizes: &[usize], steps: usize, seed: u64, net: &mut [f32], tell: impl Fn(f32, f32)) {
    #[target_feature(enable = "avx2,fma")]
    unsafe fn wide(seen: &[f32], done: &[f32], sizes: &[usize], steps: usize, seed: u64, net: &mut [f32], tell: impl Fn(f32, f32)) {
        plain(seen, done, sizes, steps, seed, net, tell)
    }
    if is_x86_feature_detected!("avx2") && is_x86_feature_detected!("fma") {
        unsafe { wide(seen, done, sizes, steps, seed, net, tell) }
    } else {
        plain(seen, done, sizes, steps, seed, net, tell)
    }
}

#[inline(always)]
fn plain(seen: &[f32], done: &[f32], sizes: &[usize], steps: usize, seed: u64, net: &mut [f32], tell: impl Fn(f32, f32)) {
    let (inputs, outputs, layers) = (sizes[0], sizes[sizes.len() - 1], sizes.len() - 1);
    let count = seen.len() / inputs;
    let mut throws = 0;
    let mut chance = || {
        throws += 1;
        dice(seed + 77, throws, 0)
    };
    // Any beginning will do, as long as it is small and not the same for all neurons.
    let mut start = 0;
    for pair in sizes.windows(2) {
        let (from, to) = (pair[0], pair[1]);
        for weight in &mut net[start..start + from * to] {
            *weight = (chance() + chance() + chance() + chance() - 2.) * (3. / from as f32).sqrt();
        }
        net[start + from * to..start + (from + 1) * to].fill(0.);
        start += (from + 1) * to;
    }
    let mut slope = vec![0f32; net.len()]; // which way each weight should go
    let (mut mean, mut square) = (slope.clone(), slope.clone()); // Adam: how it went in the last steps
    let mut values: Vec<Vec<f32>> = sizes.iter().map(|n| vec![0.; n * BATCH]).collect();
    let mut errors: Vec<Vec<f32>> = values.clone();
    for step in 1..=steps {
        let mut wanted = [0f32; 16 * BATCH];
        for k in 0..BATCH {
            let pick = (chance() * count as f32) as usize % count;
            for (value, &known) in values[0][k * inputs..(k + 1) * inputs].iter_mut().zip(&seen[pick * inputs..]) {
                *value = known + (chance() + chance() + chance() - 1.5) * 0.03; // a little different every time
            }
            wanted[k * outputs..(k + 1) * outputs].copy_from_slice(&done[pick * outputs..(pick + 1) * outputs]);
        }
        // Forwards: what does the network say?
        let mut start = 0;
        for i in 0..layers {
            let (from, to) = (sizes[i], sizes[i + 1]);
            let (table, bias) = net[start..start + (from + 1) * to].split_at(from * to);
            let (before, after) = values.split_at_mut(i + 1);
            for (input, output) in before[i].chunks_exact(from).zip(after[0].chunks_exact_mut(to)) {
                output.copy_from_slice(bias);
                for (&x, line) in input.iter().zip(table.chunks_exact(to)) {
                    output.iter_mut().zip(line).for_each(|(sum, weight)| *sum += x * weight);
                }
                if i + 1 < layers {
                    output.iter_mut().for_each(|x| *x = bend(*x));
                }
            }
            start += (from + 1) * to;
        }
        // How wrong is it?
        let mut mistake = 0.;
        for ((error, said), wanted) in errors[layers].iter_mut().zip(&values[layers]).zip(&wanted) {
            mistake += (said - wanted) * (said - wanted);
            *error = (said - wanted) / BATCH as f32;
        }
        if step == 1 || step % 25 == 0 {
            tell(step as f32 / steps as f32 * (step > 1) as u8 as f32, mistake / (BATCH * outputs) as f32);
        }
        // Backwards: which weights were to blame?
        slope.fill(0.);
        for i in (0..layers).rev() {
            let (from, to) = (sizes[i], sizes[i + 1]);
            start -= (from + 1) * to;
            let table = &net[start..start + from * to];
            let (change, bias) = slope[start..start + (from + 1) * to].split_at_mut(from * to);
            let (before, after) = errors.split_at_mut(i + 1);
            for k in 0..BATCH {
                let (error, input) = (&after[0][k * to..(k + 1) * to], &values[i][k * from..(k + 1) * from]);
                bias.iter_mut().zip(error).for_each(|(sum, e)| *sum += e);
                for (&x, line) in input.iter().zip(change.chunks_exact_mut(to)) {
                    line.iter_mut().zip(error).for_each(|(sum, e)| *sum += x * e);
                }
                if i > 0 {
                    for ((back, &x), line) in before[i][k * from..(k + 1) * from].iter_mut().zip(input).zip(table.chunks_exact(to)) {
                        let mut sum = [0f32; 8];
                        for (a, b) in line.chunks_exact(8).zip(error.chunks_exact(8)) {
                            (0..8).for_each(|n| sum[n] += a[n] * b[n]);
                        }
                        let rest: f32 = line.chunks_exact(8).remainder().iter().zip(error.chunks_exact(8).remainder()).map(|(a, b)| a * b).sum();
                        *back = (sum.iter().sum::<f32>() + rest) * (1. - x * x);
                    }
                }
            }
        }
        // One small step for every weight
        let speed = SPEED * (2. * (1. - step as f32 / steps as f32) + 0.05).min(1.) / (1. - 0.9f32.powi(step as i32));
        let scale = 1. / (1. - 0.999f32.powi(step as i32));
        for (((weight, &slope), mean), square) in net.iter_mut().zip(&slope).zip(&mut mean).zip(&mut square) {
            *mean += 0.1 * (slope - *mean);
            *square += 0.001 * (slope * slope - *square);
            *weight -= speed * *mean / ((*square * scale).sqrt() + 1e-8);
        }
    }
}

/// tanh as a fraction, exact to a few thousandths. learner.py uses the same one.
#[inline(always)]
fn bend(x: f32) -> f32 {
    let x = x.clamp(-3., 3.);
    x * (27. + x * x) / (27. + 9. * x * x)
}
