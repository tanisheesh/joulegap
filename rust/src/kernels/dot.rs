//! Vectorisation: a dot product with scalar, SSE2 or AVX2 instructions.
//!
//! Inputs are small integers held as f64, so every order of addition gives the same exact sum.
//! Rust may not reorder float additions, so the scalar loop stays scalar. Size sets the arrays:
//! inside L1, inside L2 or in main memory. One unit is one pass over 1 Mi elements in total.

use std::arch::x86_64::{
    __m128d, __m256d, _mm_add_pd, _mm_loadu_pd, _mm_mul_pd, _mm_setzero_pd, _mm_storeu_pd,
    _mm256_add_pd, _mm256_loadu_pd, _mm256_mul_pd, _mm256_setzero_pd, _mm256_storeu_pd,
};
use std::hint::black_box;

use crate::{Kernel, Size, unknown_variant};

const TOUCHED: usize = 1 << 20;

type DotFn = fn(&[f64], &[f64]) -> f64;

pub struct Dot {
    x: Vec<f64>,
    y: Vec<f64>,
    dot: DotFn,
    total: f64,
}

impl Dot {
    pub fn new(size: Size, variant: &str) -> Result<Self, String> {
        let dot: DotFn = match variant {
            "scalar" => scalar,
            "sse2" => sse2,
            "avx2" if std::arch::is_x86_feature_detected!("avx2") => avx2,
            "avx2" => return Err("this CPU has no AVX2".into()),
            other => return Err(unknown_variant("dot", other)),
        };
        let len = size.pick(1 << 10, 16 << 10, 4 << 20);
        Ok(Self {
            x: (0..len).map(|i| (i % 13) as f64).collect(),
            y: (0..len).map(|i| (i % 11) as f64).collect(),
            dot,
            total: 0.0,
        })
    }
}

fn scalar(x: &[f64], y: &[f64]) -> f64 {
    x.iter().zip(y).fold(0.0, |sum, (x, y)| sum + x * y)
}

fn sse2(x: &[f64], y: &[f64]) -> f64 {
    let mut sums = [unsafe { _mm_setzero_pd() }; 4];
    for (x, y) in x.as_chunks::<8>().0.iter().zip(y.as_chunks::<8>().0) {
        for (lane, sum) in sums.iter_mut().enumerate() {
            // SAFETY: SSE2 is part of x86-64, and both chunks hold 8 values.
            *sum = unsafe {
                let product = _mm_mul_pd(
                    _mm_loadu_pd(x.as_ptr().add(2 * lane)),
                    _mm_loadu_pd(y.as_ptr().add(2 * lane)),
                );
                _mm_add_pd(*sum, product)
            };
        }
    }
    sums.iter().map(|&sum| lanes2(sum)).sum()
}

fn lanes2(value: __m128d) -> f64 {
    let mut lanes = [0.0; 2];
    // SAFETY: the array holds exactly two values.
    unsafe { _mm_storeu_pd(lanes.as_mut_ptr(), value) };
    lanes.iter().sum()
}

fn avx2(x: &[f64], y: &[f64]) -> f64 {
    // SAFETY: `Dot::new` hands out this function only after detecting AVX2.
    unsafe { avx2_inner(x, y) }
}

#[target_feature(enable = "avx2")]
fn avx2_inner(x: &[f64], y: &[f64]) -> f64 {
    let mut sums: [__m256d; 4] = [_mm256_setzero_pd(); 4];
    for (x, y) in x.as_chunks::<16>().0.iter().zip(y.as_chunks::<16>().0) {
        for (lane, sum) in sums.iter_mut().enumerate() {
            // SAFETY: both chunks hold 16 values.
            let (x, y) = unsafe {
                (
                    _mm256_loadu_pd(x.as_ptr().add(4 * lane)),
                    _mm256_loadu_pd(y.as_ptr().add(4 * lane)),
                )
            };
            *sum = _mm256_add_pd(*sum, _mm256_mul_pd(x, y));
        }
    }
    let mut total = 0.0;
    for sum in sums {
        let mut lanes = [0.0; 4];
        // SAFETY: the array holds exactly four values.
        unsafe { _mm256_storeu_pd(lanes.as_mut_ptr(), sum) };
        total += lanes.iter().sum::<f64>();
    }
    total
}

impl Kernel for Dot {
    fn run(&mut self, units: u64) {
        // A large array is longer than one unit, so units walk through it in slices.
        let step = self.x.len().min(TOUCHED);
        let slices = (self.x.len() / step) as u64;
        for unit in 0..units {
            let start = (unit % slices) as usize * step;
            let (x, y) = (&self.x[start..start + step], &self.y[start..start + step]);
            for _ in 0..TOUCHED / step {
                self.total += (self.dot)(black_box(x), black_box(y));
            }
        }
    }

    fn checksum(&self) -> u64 {
        self.total as u64
    }
}
