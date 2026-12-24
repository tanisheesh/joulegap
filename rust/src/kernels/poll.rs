//! Waiting for a slow event: sleep until it is due, or spin on the clock.
//!
//! One unit waits for a deadline counted from the end of the previous unit, then handles the
//! event with a small fixed computation. Size sets the wait: 100 us, 1 ms or 5 ms. Sleeping
//! wakes late, so spinning finishes sooner while keeping a core busy.

use std::time::{Duration, Instant};

use crate::{Kernel, Size, unknown_variant};

pub struct Poll {
    wait: Duration,
    spin: bool,
    state: u64,
}

impl Poll {
    pub fn new(size: Size, variant: &str) -> Result<Self, String> {
        let spin = match variant {
            "block" => false,
            "spin" => true,
            other => return Err(unknown_variant("poll", other)),
        };
        Ok(Self {
            wait: Duration::from_micros(size.pick(100, 1_000, 5_000)),
            spin,
            state: 1,
        })
    }
}

fn handle_event(mut state: u64) -> u64 {
    for round in 0..2_000u64 {
        state = (state ^ round).wrapping_mul(0x0000_0100_0000_01b3);
    }
    state
}

impl Kernel for Poll {
    fn run(&mut self, units: u64) {
        for _ in 0..units {
            if self.spin {
                let due = Instant::now() + self.wait;
                while Instant::now() < due {
                    std::hint::spin_loop();
                }
            } else {
                std::thread::sleep(self.wait);
            }
            self.state = handle_event(self.state);
        }
    }

    fn checksum(&self) -> u64 {
        self.state
    }
}
