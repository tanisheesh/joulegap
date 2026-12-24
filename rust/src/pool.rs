//! Run one closure per pinned worker thread.

/// Pin the calling thread. Returns false when the CPU does not exist or pinning is refused.
pub fn pin(cpu: usize) -> bool {
    core_affinity::set_for_current(core_affinity::CoreId { id: cpu })
}

/// Call `work(worker_index)` on one thread per CPU and collect the results in order.
///
/// Threads are created and joined on every call, so their cost belongs to the measured work.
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
