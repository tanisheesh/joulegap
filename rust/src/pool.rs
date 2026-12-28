//! Run one closure per pinned worker thread.

/// Pin the calling thread. Returns false when the CPU does not exist or pinning is refused.
pub fn pin(cpu: usize) -> bool {
    core_affinity::set_for_current(core_affinity::CoreId { id: cpu })
}

/// Try every CPU, then stay on the first one. Fails on the first CPU that cannot be used.
///
/// This runs before the measurement, so that `on_each` does not have to report a failure from
/// inside the timed work.
pub fn check_cpus(cpus: &[usize]) -> Result<(), String> {
    for &cpu in cpus.iter().rev() {
        if !pin(cpu) {
            return Err(format!("cannot pin to CPU {cpu}"));
        }
    }
    Ok(())
}

/// Call `work(worker_index)` on one thread per CPU and collect the results in order.
///
/// Threads are created and joined on every call, so their cost belongs to the measured work.
/// `check_cpus` must have accepted the CPUs, because a failed pin is not reported here.
/// With a single CPU the work runs on the calling thread, as sequential code would.
pub fn on_each<T: Send>(cpus: &[usize], work: impl Fn(usize) -> T + Sync) -> Vec<T> {
    if cpus.len() == 1 {
        return vec![work(0)];
    }
    std::thread::scope(|scope| {
        let work = &work;
        let handles: Vec<_> = cpus
            .iter()
            .enumerate()
            .map(|(index, &cpu)| {
                scope.spawn(move || {
                    pin(cpu);
                    work(index)
                })
            })
            .collect();
        handles
            .into_iter()
            .map(|handle| handle.join().expect("worker panicked"))
            .collect()
    })
}
