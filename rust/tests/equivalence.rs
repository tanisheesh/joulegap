//! Every variant of a workload must do the same work, or its energy cannot be compared.

use std::process::Command;

use joulegap_kernels::args::Args;
use joulegap_kernels::{Size, prepare};

const SIZES: [Size; 3] = [Size::Small, Size::Medium, Size::Large];

fn checksum(workload: &str, variant: &str, size: Size, units: u64, cpus: &[usize]) -> u64 {
    let args = Args {
        workload: workload.into(),
        variant: variant.into(),
        size,
        units,
        cpus: cpus.to_vec(),
    };
    let mut kernel = prepare(&args).expect("known workload");
    kernel.run(units);
    kernel.checksum()
}

fn assert_variants_agree(workload: &str, variants: &[&str], units: u64) {
    for size in SIZES {
        let expected = checksum(workload, variants[0], size, units, &[0]);
        assert_ne!(expected, 0, "{workload} did nothing at {size:?}");
        for variant in &variants[1..] {
            let actual = checksum(workload, variant, size, units, &[0]);
            assert_eq!(actual, expected, "{workload} {variant} at {size:?}");
        }
    }
}

#[test]
fn single_thread_variants_agree() {
    assert_variants_agree("poll", &["block", "spin"], 3);
    assert_variants_agree("matsum", &["column", "row"], 2);
    assert_variants_agree("transpose", &["naive", "blocked"], 1);
    assert_variants_agree("alloc", &["fresh", "reuse"], 2);
    assert_variants_agree("dot", &["scalar", "sse2"], 5);
    if std::arch::is_x86_feature_detected!("avx2") {
        assert_variants_agree("dot", &["scalar", "avx2"], 5);
    }
}

#[test]
fn worker_count_does_not_change_the_answer() {
    for workload in ["mandel", "triad", "lock"] {
        for size in SIZES {
            let expected = checksum(workload, "workers", size, 1, &[0]);
            assert_ne!(expected, 0, "{workload} did nothing at {size:?}");
            for workers in [2, 3, 6, 12] {
                // Pinning to a CPU that does not exist is ignored, so this also runs in CI.
                let cpus: Vec<usize> = (0..workers).collect();
                let actual = checksum(workload, "workers", size, 1, &cpus);
                assert_eq!(
                    actual, expected,
                    "{workload} with {workers} workers at {size:?}"
                );
            }
        }
    }
}

#[test]
fn triad_works_with_more_workers_than_parts() {
    let expected = checksum("triad", "workers", Size::Small, 1, &[0]);
    // 16,384 elements in parts of 86 are 191 parts.
    let actual = checksum("triad", "workers", Size::Small, 1, &[0; 192]);
    assert_eq!(actual, expected);
}

#[test]
fn an_unavailable_cpu_stops_the_program_before_it_is_ready() {
    let output = Command::new(env!("CARGO_BIN_EXE_joulegap-kernels"))
        .args(["triad", "workers", "small", "1", "0,63"])
        .output()
        .expect("the program starts");
    assert_eq!(output.status.code(), Some(2));
    assert!(output.stdout.is_empty());
    assert!(String::from_utf8_lossy(&output.stderr).contains("cannot pin to CPU 63"));
}

#[test]
fn more_units_change_the_answer() {
    for (workload, variant) in [
        ("mandel", "workers"),
        ("lock", "workers"),
        ("dot", "scalar"),
    ] {
        let once = checksum(workload, variant, Size::Small, 1, &[0]);
        let twice = checksum(workload, variant, Size::Small, 2, &[0]);
        assert_ne!(once, twice, "{workload} ignored its unit count");
    }
}

#[test]
fn unknown_names_are_errors() {
    let args = |workload: &str, variant: &str| Args {
        workload: workload.into(),
        variant: variant.into(),
        size: Size::Small,
        units: 1,
        cpus: vec![0],
    };
    assert!(prepare(&args("nothing", "x")).is_err());
    for workload in ["poll", "dot", "matsum", "transpose", "alloc"] {
        assert!(
            prepare(&args(workload, "x")).is_err(),
            "{workload} accepted a bad variant"
        );
    }
}
