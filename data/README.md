# Data

Nothing in this folder is committed.

- `official/`: the ten instances `itineraries.{0..9}.in` used in the course
  (n up to 200 000, m up to 300 000, q up to 500 000). They are not mine to
  redistribute. If you have them, drop them here and
  `benchmarks/run_benchmarks.py official` will use them; otherwise it falls back
  to random instances of the same sizes (`quietest_paths.generate`).
- `paris/`: OpenStreetMap download cache, created by `simulation/paris.py`.
