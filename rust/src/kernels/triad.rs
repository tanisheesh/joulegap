//! Memory-bound parallel work: `a[i] = b[i] + 3 * c[i]`, the STREAM triad.
//!
//! Size sets the total footprint: inside one core's L2, inside the shared L3, or in main
//! memory. One unit is a parallel region that sweeps the arrays enough times to move the same
//! number of bytes at every size.

use crate::pool::on_each;
use crate::{Kernel, Size};

/// Elements touched per unit, whatever the array length.
const TOUCHED: usize = 8 << 20;

pub struct Triad {
    a: Vec<f64>,
    b: Vec<f64>,
    c: Vec<f64>,
    cpus: Vec<usize>,
}

impl Triad {
    pub fn new(size: Size, cpus: &[usize]) -> Self {
        let len = size.pick(16 << 10, 256 << 10, 8 << 20);
        Self {
            a: vec![0.0; len],
            b: (0..len).map(|i| (i % 1000) as f64).collect(),
            c: (0..len).map(|i| (i % 7) as f64).collect(),
            cpus: cpus.to_vec(),
        }
    }
}

fn sweep(a: &mut [f64], b: &[f64], c: &[f64], factor: f64) {
    for ((a, b), c) in a.iter_mut().zip(b).zip(c) {
        *a = b + factor * c;
    }
}

impl Kernel for Triad {
    fn run(&mut self, units: u64) {
        let len = self.a.len();
        let sweeps = TOUCHED / len;
        let chunk = len.div_ceil(self.cpus.len());
        for _ in 0..units {
            let parts: Vec<_> = self
                .a
                .chunks_mut(chunk)
                .zip(self.b.chunks(chunk).zip(self.c.chunks(chunk)))
                .map(std::sync::Mutex::new)
                .collect();
            on_each(&self.cpus, |worker| {
                // Rounding the part size up can leave the last workers without a part.
                let Some(part) = parts.get(worker) else {
                    return;
                };
                let mut part = part.lock().expect("no other worker takes this part");
                let (a, (b, c)) = &mut *part;
                for _ in 0..sweeps {
                    sweep(std::hint::black_box(a), b, c, 3.0);
                }
            });
        }
    }

    fn checksum(&self) -> u64 {
        // Every element is a small integer, so the sum is exact in any order.
        self.a.iter().sum::<f64>() as u64
    }
}
