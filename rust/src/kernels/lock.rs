//! Contended parallel work: workers update one table behind a single mutex.
//!
//! Size sets how much private work separates two updates: little (heavy contention), some, or
//! a lot (light contention). One unit is a parallel region with a fixed number of updates.

use std::sync::Mutex;
use std::sync::atomic::{AtomicU64, Ordering};

use crate::pool::on_each;
use crate::{Kernel, Size};

const UPDATES: u64 = 24_000;
const SLOTS: usize = 256;

pub struct Lock {
    private_rounds: u32,
    cpus: Vec<usize>,
    table: Mutex<[u64; SLOTS]>,
}

impl Lock {
    pub fn new(size: Size, cpus: &[usize]) -> Self {
        Self {
            private_rounds: size.pick(100, 1_000, 10_000),
            cpus: cpus.to_vec(),
            table: Mutex::new([0; SLOTS]),
        }
    }
}

/// A dependent chain of multiplies that the compiler cannot shorten.
fn private_work(seed: u64, rounds: u32) -> u64 {
    let mut value = seed;
    for _ in 0..rounds {
        value = value
            .wrapping_mul(6_364_136_223_846_793_005)
            .wrapping_add(1_442_695_040_888_963);
        value ^= value >> 29;
    }
    value
}

impl Kernel for Lock {
    fn run(&mut self, units: u64) {
        for _ in 0..units {
            let next = AtomicU64::new(0);
            on_each(&self.cpus, |_| {
                loop {
                    let ticket = next.fetch_add(1, Ordering::Relaxed);
                    if ticket >= UPDATES {
                        break;
                    }
                    let value = private_work(ticket, self.private_rounds);
                    let mut table = self.table.lock().expect("no worker panics with the lock");
                    let slot = (value % SLOTS as u64) as usize;
                    table[slot] = table[slot].wrapping_add(value);
                }
            });
        }
    }

    fn checksum(&self) -> u64 {
        let table = self.table.lock().expect("workers have finished");
        table.iter().enumerate().fold(0, |sum, (slot, value)| {
            sum.wrapping_add(value.wrapping_mul(2 * slot as u64 + 1))
        })
    }
}
