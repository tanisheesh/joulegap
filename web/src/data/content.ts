export const INSTALL_COMMANDS = [
  "git clone https://github.com/tanisheesh/joulegap",
  "cd joulegap",
  "uv sync",
  "uv run joulegap doctor",
] as const;

export const COMPARE_COMMAND =
  "uv run joulegap compare -- python examples/count_primes.py --workers 1 -- python examples/count_primes.py --workers 6";

export const TOOL_COMMANDS = [
  { name: "doctor", effect: "Checks that the machine is quiet enough to measure" },
  { name: "compare", effect: "Compares two commands" },
  { name: "profile", effect: "Estimates energy for each function of a Python script" },
] as const;
