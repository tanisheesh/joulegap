"""Print a profile as a table."""

from __future__ import annotations

from pathlib import Path

from joulegap.profile.attribution import MIN_SECONDS, Share, attribute, split_by_reliability
from joulegap.profile.sampler import Profile


def _place(share: Share) -> str:
    name, file, line = share.function
    return f"{name} ({Path(file).name}:{line})"


def render(profile: Profile, min_seconds: float = MIN_SECONDS) -> str:
    """Functions by total energy, then the ones refused for lack of data."""
    reported, refused = split_by_reliability(attribute(profile.samples), min_seconds)
    sampled_j = sum(sample.joules for sample in profile.samples)
    share_seen = sampled_j / profile.joules if profile.joules > 0 else 0.0
    lines = [
        f"{profile.seconds:.2f} s, {profile.joules:.2f} J for the whole CPU package, "
        f"{len(profile.samples)} samples covering {share_seen:.0%} of the energy",
        "",
    ]
    if reported:
        lines.append(f"{'total J':>9} {'self J':>9} {'total s':>9} {'self s':>9}  function")
        lines += [
            f"{s.total_j:>9.2f} {s.self_j:>9.2f} {s.total_s:>9.2f} {s.self_s:>9.2f}  {_place(s)}"
            for s in reported
        ]
    else:
        lines.append("No function ran long enough to report.")
    if refused:
        names = ", ".join(_place(share) for share in refused[:5])
        more = f" and {len(refused) - 5} more" if len(refused) > 5 else ""
        lines += [
            "",
            f"Not reported, under {min_seconds * 1000:.0f} ms of samples: {names}{more}.",
            "Call them in a loop to measure them.",
        ]
    lines += ["", "Energy is estimated by sampling and includes everything else the CPU was doing."]
    return "\n".join(lines)
