//! Memory access order: transpose a matrix naively or in cache-sized blocks.
//!
//! Size sets the matrix side: 256, 1024 or 4096. One unit moves 16 Mi elements in total.

use std::hint::black_box;

use crate::{Kernel, Size, unknown_variant};

const TOUCHED: usize = 16 << 20;
const BLOCK: usize = 16;

pub struct Transpose {
    side: usize,
    source: Vec<u64>,
    target: Vec<u64>,
    blocked: bool,
}

impl Transpose {
    pub fn new(size: Size, variant: &str) -> Result<Self, String> {
        let blocked = match variant {
            "naive" => false,
            "blocked" => true,
            other => return Err(unknown_variant("transpose", other)),
        };
        let side: usize = size.pick(256, 1024, 4096);
        Ok(Self {
            side,
            source: (0..(side * side) as u64).collect(),
            target: vec![0; side * side],
            blocked,
        })
    }
}

fn naive(source: &[u64], target: &mut [u64], side: usize) {
    for row in 0..side {
        for column in 0..side {
            target[column * side + row] = source[row * side + column];
        }
    }
}

fn blocked(source: &[u64], target: &mut [u64], side: usize) {
    for block_row in (0..side).step_by(BLOCK) {
        for block_column in (0..side).step_by(BLOCK) {
            for row in block_row..block_row + BLOCK {
                for column in block_column..block_column + BLOCK {
                    target[column * side + row] = source[row * side + column];
                }
            }
        }
    }
}

impl Kernel for Transpose {
    fn run(&mut self, units: u64) {
        let transpose = if self.blocked { blocked } else { naive };
        for _ in 0..units * (TOUCHED / self.source.len()) as u64 {
            transpose(
                black_box(&self.source),
                black_box(&mut self.target),
                self.side,
            );
        }
    }

    fn checksum(&self) -> u64 {
        self.target.iter().enumerate().fold(0, |sum, (i, value)| {
            sum.wrapping_add(value.wrapping_mul(2 * i as u64 + 1))
        })
    }
}
