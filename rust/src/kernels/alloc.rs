//! Allocation churn: build every item in a new buffer, or reuse one.
//!
//! Size sets the buffer: 64 B, 4 KiB or 1 MiB. One unit writes and folds 16 MiB in total, so
//! the small size makes many allocations and the large size makes the system map fresh pages.

use std::hint::black_box;

use crate::{Kernel, Size, unknown_variant};

const TOUCHED_BYTES: usize = 16 << 20;

pub struct Alloc {
    words: usize,
    reuse: bool,
    state: u64,
}

impl Alloc {
    pub fn new(size: Size, variant: &str) -> Result<Self, String> {
        let reuse = match variant {
            "fresh" => false,
            "reuse" => true,
            other => return Err(unknown_variant("alloc", other)),
        };
        Ok(Self {
            words: size.pick(8, 512, 128 << 10),
            reuse,
            state: 1,
        })
    }
}

/// Fill the buffer from `state`, then fold it back into a new state.
fn fill_and_fold(buffer: &mut Vec<u64>, words: usize, state: u64) -> u64 {
    buffer.extend((0..words as u64).map(|i| state.wrapping_add(i)));
    black_box(&mut *buffer);
    buffer
        .iter()
        .fold(state, |fold, value| fold.rotate_left(1) ^ value)
}

impl Kernel for Alloc {
    fn run(&mut self, units: u64) {
        let items = units * (TOUCHED_BYTES / 8 / self.words) as u64;
        let mut shared = Vec::with_capacity(self.words);
        for _ in 0..items {
            self.state = if self.reuse {
                shared.clear();
                fill_and_fold(&mut shared, self.words, self.state)
            } else {
                fill_and_fold(&mut Vec::with_capacity(self.words), self.words, self.state)
            };
        }
    }

    fn checksum(&self) -> u64 {
        self.state
    }
}
