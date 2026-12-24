//! Workloads whose variants do the same work in different ways.
//!
//! Every kernel runs a number of identical units and returns a checksum. Variants of one
//! workload must return the same checksum for the same size and unit count.

pub mod args;
pub mod kernels;
pub mod pool;

use args::Args;

/// Input scale. What it means is up to each kernel and is documented there.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Size {
    Small,
    Medium,
    Large,
}

impl Size {
    /// Pick the value that belongs to this size.
    pub fn pick<T>(self, small: T, medium: T, large: T) -> T {
        match self {
            Size::Small => small,
            Size::Medium => medium,
            Size::Large => large,
        }
    }
}

/// A prepared workload: `run` is the measured region, `checksum` is read after it.
pub trait Kernel {
    fn run(&mut self, units: u64);
    fn checksum(&self) -> u64;
}

/// Prepare the kernel named on the command line, including all input allocation.
pub fn prepare(args: &Args) -> Result<Box<dyn Kernel>, String> {
    use kernels::{alloc, dot, lock, mandel, matsum, poll, transpose, triad};
    let variant = args.variant.as_str();
    match args.workload.as_str() {
        "mandel" => Ok(Box::new(mandel::Mandel::new(args.size, &args.cpus))),
        "triad" => Ok(Box::new(triad::Triad::new(args.size, &args.cpus))),
        "lock" => Ok(Box::new(lock::Lock::new(args.size, &args.cpus))),
        "poll" => Ok(Box::new(poll::Poll::new(args.size, variant)?)),
        "dot" => Ok(Box::new(dot::Dot::new(args.size, variant)?)),
        "matsum" => Ok(Box::new(matsum::MatSum::new(args.size, variant)?)),
        "transpose" => Ok(Box::new(transpose::Transpose::new(args.size, variant)?)),
        "alloc" => Ok(Box::new(alloc::Alloc::new(args.size, variant)?)),
        other => Err(format!("unknown workload '{other}'")),
    }
}

/// Message for a variant name that a workload does not have.
pub(crate) fn unknown_variant(workload: &str, variant: &str) -> String {
    format!("workload '{workload}' has no variant '{variant}'")
}
