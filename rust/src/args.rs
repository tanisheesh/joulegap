//! Command line: `<workload> <variant> <size> <units> <cpu,cpu,...>`.

use crate::Size;

#[derive(Debug, PartialEq, Eq)]
pub struct Args {
    pub workload: String,
    pub variant: String,
    pub size: Size,
    pub units: u64,
    /// Logical CPUs to pin workers to, one worker each.
    pub cpus: Vec<usize>,
}

pub fn parse(raw: &[String]) -> Result<Args, String> {
    let [workload, variant, size, units, cpus] = raw else {
        return Err("usage: joulegap-kernels <workload> <variant> <size> <units> <cpus>".into());
    };
    let size = match size.as_str() {
        "small" => Size::Small,
        "medium" => Size::Medium,
        "large" => Size::Large,
        other => return Err(format!("unknown size '{other}'")),
    };
    let units = units
        .parse()
        .ok()
        .filter(|&n: &u64| n > 0)
        .ok_or_else(|| format!("units must be a positive integer, got '{units}'"))?;
    let cpus = cpus
        .split(',')
        .map(|cpu| cpu.parse().map_err(|_| format!("bad CPU number '{cpu}'")))
        .collect::<Result<Vec<usize>, String>>()?;
    Ok(Args {
        workload: workload.clone(),
        variant: variant.clone(),
        size,
        units,
        cpus,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn strings(raw: &[&str]) -> Vec<String> {
        raw.iter().map(|s| (*s).to_string()).collect()
    }

    #[test]
    fn reads_a_complete_command() {
        let args = parse(&strings(&["dot", "avx2", "medium", "20", "2,4"])).unwrap();
        assert_eq!(args.size, Size::Medium);
        assert_eq!(args.units, 20);
        assert_eq!(args.cpus, vec![2, 4]);
    }

    #[test]
    fn rejects_bad_input() {
        for raw in [
            &["dot", "avx2", "medium", "20"][..],
            &["dot", "avx2", "huge", "20", "2"][..],
            &["dot", "avx2", "small", "0", "2"][..],
            &["dot", "avx2", "small", "5", "x"][..],
        ] {
            assert!(parse(&strings(raw)).is_err(), "{raw:?} should be rejected");
        }
    }
}
