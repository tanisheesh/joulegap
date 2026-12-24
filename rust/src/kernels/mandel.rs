//! Compute-bound parallel work: Mandelbrot iteration counts, shared out row by row.
//!
//! One unit opens a parallel region, renders the whole grid and closes it. Size sets the grid,
//! so small units spend a larger share of their time starting threads.

use std::sync::atomic::{AtomicU64, AtomicUsize, Ordering};

use crate::pool::on_each;
use crate::{Kernel, Size};

const MAX_ITERATIONS: u32 = 200;

pub struct Mandel {
    side: usize,
    cpus: Vec<usize>,
    total: AtomicU64,
}

impl Mandel {
    pub fn new(size: Size, cpus: &[usize]) -> Self {
        Self {
            side: size.pick(48, 160, 512),
            cpus: cpus.to_vec(),
            total: AtomicU64::new(0),
        }
    }
}

fn iterations(cr: f64, ci: f64) -> u32 {
    let (mut re, mut im) = (0.0f64, 0.0f64);
    for count in 0..MAX_ITERATIONS {
        let (re2, im2) = (re * re, im * im);
        if re2 + im2 > 4.0 {
            return count;
        }
        im = 2.0 * re * im + ci;
        re = re2 - im2 + cr;
    }
    MAX_ITERATIONS
}

impl Kernel for Mandel {
    fn run(&mut self, units: u64) {
        let scale = 3.0 / self.side as f64;
        for _ in 0..units {
            let next_row = AtomicUsize::new(0);
            on_each(&self.cpus, |_| {
                let mut sum = 0u64;
                loop {
                    let row = next_row.fetch_add(1, Ordering::Relaxed);
                    if row >= self.side {
                        break;
                    }
                    let ci = row as f64 * scale - 1.5;
                    for column in 0..self.side {
                        sum += u64::from(iterations(column as f64 * scale - 2.0, ci));
                    }
                }
                self.total.fetch_add(sum, Ordering::Relaxed);
            });
        }
    }

    fn checksum(&self) -> u64 {
        self.total.load(Ordering::Relaxed)
    }
}
