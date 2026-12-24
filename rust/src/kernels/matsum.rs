//! Memory access order: add up a row-major matrix by columns or by rows.
//!
//! Values are small integers held as f64, so both orders give the same exact sum and neither
//! loop can be vectorised. Size sets the matrix: inside L2, inside L3 or in main memory. One
//! unit adds 4 Mi elements in total.

use std::hint::black_box;

use crate::{Kernel, Size, unknown_variant};

const TOUCHED: usize = 4 << 20;

pub struct MatSum {
    side: usize,
    data: Vec<f64>,
    by_rows: bool,
    total: f64,
}

impl MatSum {
    pub fn new(size: Size, variant: &str) -> Result<Self, String> {
        let by_rows = match variant {
            "column" => false,
            "row" => true,
            other => return Err(unknown_variant("matsum", other)),
        };
        let side: usize = size.pick(128, 1024, 2048);
        let data = (0..side * side).map(|i| (i % 17) as f64).collect();
        Ok(Self {
            side,
            data,
            by_rows,
            total: 0.0,
        })
    }
}

fn sum_rows(data: &[f64], side: usize) -> f64 {
    let mut sum = 0.0;
    for row in 0..side {
        for column in 0..side {
            sum += data[row * side + column];
        }
    }
    sum
}

fn sum_columns(data: &[f64], side: usize) -> f64 {
    let mut sum = 0.0;
    for column in 0..side {
        for row in 0..side {
            sum += data[row * side + column];
        }
    }
    sum
}

impl Kernel for MatSum {
    fn run(&mut self, units: u64) {
        let sum = if self.by_rows { sum_rows } else { sum_columns };
        for _ in 0..units * (TOUCHED / self.data.len()) as u64 {
            self.total += sum(black_box(&self.data), self.side);
        }
    }

    fn checksum(&self) -> u64 {
        self.total as u64
    }
}
