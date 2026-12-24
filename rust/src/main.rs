//! Handshake with the runner, so that process start and input setup are not measured:
//! print READY and our process id, wait for a line, run, print DONE with the elapsed time, then the checksum.

use std::io::{BufRead, Write, stdin, stdout};
use std::process::ExitCode;
use std::time::Instant;

use joulegap_kernels::{args, pool, prepare};

fn main() -> ExitCode {
    let raw: Vec<String> = std::env::args().skip(1).collect();
    match serve(&raw) {
        Ok(()) => ExitCode::SUCCESS,
        Err(message) => {
            eprintln!("{message}");
            ExitCode::from(2)
        }
    }
}

fn serve(raw: &[String]) -> Result<(), String> {
    let args = args::parse(raw)?;
    if !pool::pin(args.cpus[0]) {
        return Err(format!("cannot pin to CPU {}", args.cpus[0]));
    }
    let mut kernel = prepare(&args)?;
    say(&format!("READY {}", std::process::id()))?;
    let mut line = String::new();
    stdin()
        .lock()
        .read_line(&mut line)
        .map_err(|error| error.to_string())?;
    if line.trim() != "GO" {
        return Err("the runner closed the connection before GO".into());
    }
    let start = Instant::now();
    kernel.run(args.units);
    let elapsed = start.elapsed().as_nanos();
    say(&format!("DONE {elapsed} 0"))?;
    // The runner reads this process's CPU time now, before it exits.
    line.clear();
    stdin()
        .lock()
        .read_line(&mut line)
        .map_err(|error| error.to_string())?;
    say(&format!("SUM {}", kernel.checksum()))
}

fn say(message: &str) -> Result<(), String> {
    let mut out = stdout().lock();
    writeln!(out, "{message}")
        .and_then(|()| out.flush())
        .map_err(|error| error.to_string())
}
