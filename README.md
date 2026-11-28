# Quietest paths

Finding the walk between two points of a city whose loudest street is as quiet as possible, for 500 000 pairs of points on a 200 000 node graph, in pure Python.

![Kruskal builds the spanning tree of a small city while the Kruskal reconstruction tree grows next to it, then two queries are answered](figures/kruskal_krt.gif)

*Left: Kruskal adds the streets of a toy city from the quietest to the loudest. Right: each merge adds a node to the Kruskal reconstruction tree at the height of that street's noise. The answer for (A, B) is the height at which A and B meet.*

> **Proofs are in the report: [`report/quietest_paths.pdf`](report/quietest_paths.pdf).** It proves the correctness and running time of every solver below (section numbers in the table). This page only gives the ideas and the results.

There is also an [interactive version on a real map](https://guillaume845.github.io/quietest-paths/) of the Latin Quarter, computed in the browser by this code (Pyodide, a few seconds to load).

## The problem

Every street $e$ of a connected graph has a noise level $c_e$. For two points $u, v$ we want

$$\beta(u,v) = \min_{P : u \leadsto v} \ \max_{e \in P} c_e ,$$

the noise of the loudest street on the best route (the minimax, or bottleneck, path problem). The instances go up to 200 000 vertices, 300 000 edges and 500 000 queries, with a 30 second limit. This started as a project for the algorithms course INF421 at École polytechnique (see the credits).

The key fact is that the path between $u$ and $v$ in any minimum spanning tree is already a quietest route (report, §2). After one run of Kruskal, the problem is to find the maximum edge on a tree path, fast.

## The solvers

| solver | idea | complexity | test 9 | proof |
|---|---|---|---|---|
| tree walk | DFS in the tree for each query | $O(n)$ per query | over 30 s | §3.1 |
| binary lifting | ancestors at distance $2^k$ and the max on the way | $O(n \log n)$, then $O(\log n)$ per query | 11.5 s | §3.2 |
| offline Tarjan | LCA and path maxima in one DFS | $O((n+q) \log n)$, offline | 6.3 s | §3.3 |
| reconstruction tree + Tarjan | LCA in the Kruskal reconstruction tree | $O((n+q)\,\alpha(n))$, offline | 4.7 s | §4 |
| small-to-large | queries answered during Kruskal | $O(m \log m + q \log q)$, offline | 5.1 s | §5 |
| reconstruction tree + sparse table | range maximum over the leaves of the tree | $O(n \log n)$, then $O(1)$ per query | 3.0 s | §4.1 |

Test 9 is the largest official instance; times are on my laptop (i7-9750H), one core, input reading excluded. "Offline" means all queries are known in advance. The tests compare every solver with a brute-force oracle that does not use spanning trees (report, §6).

**Kruskal reconstruction tree.** Each time Kruskal joins two components with an edge of noise $c$, create a node of value $c$ above them. Then $\beta(u,v)$ is the value of the lowest common ancestor of $u$ and $v$. Better: in the in-order traversal, leaves and internal nodes alternate, and $\beta(u,v)$ is the maximum of the internal values between $u$ and $v$. A sparse table answers that in $O(1)$, with no need to know the queries in advance.

## Running times

![Solving time on the ten official instances](figures/runtime_official.png)

![Running time against n](figures/scaling.png)

![Different graph shapes](figures/adversarial.png)

The tree walk is quadratic (26 s already at $n = 5\,000$); the other methods are almost linear. The sparse table is the fastest on 7 of the 8 large instances, about 3 s for 500 000 queries. On a path of 200 000 vertices, small-to-large becomes the slowest correct method. Red bars: Tarjan with union by rank, which is wrong (see below).

## On a real map

The walking network of the 5th and 6th arrondissements of Paris (OpenStreetMap, 4 753 intersections), with the official strategic noise map of Paris for road traffic (Lden 2022, Bruitparif). This map is modelled from traffic, not measured, and comes in 5 dB classes. My earlier guesses from street types matched its class on only 40% of the segments.

A walker wants the shortest route among the quietest ones: compute $\beta(u,v)$, then run Dijkstra on the streets not louder than that.

![Three routes from the Arènes de Lutèce to the Institut de France](figures/paris_route.png)

From the Arènes de Lutèce to the Institut de France, the shortest route (2.16 km) follows the quays and reaches 75 dB or more; the quietest one goes through the 6th and stays in the 70-75 dB class, for 2.28 km.

Such examples are rare: over 400 random walks of more than 800 m, only 29% can avoid a louder class than the shortest route. Cutting the reconstruction tree at 70 dB shows why:

![The walking network keeping only streets below 70 dB](figures/paris_islands.png)

Below 70 dB the area splits into islands bounded by the boulevards and the quays (14% of pairs of points stay connected, against 97% below 75 dB). Almost every long walk must cross a 70-75 dB axis, and minimax cannot tell crossing it once from walking along it. A better criterion would be the length spent above a given level.

## What does not work: Tarjan with union by rank

Binary lifting and Tarjan's offline algorithm are the two natural ideas, and the natural way to write Tarjan is the textbook one, with union by rank. For path maxima it fails: the LCA is right but the maximum is wrong on 254 of 300 small random graphs, and already on a path 1, 2, 3 with noise 1 then 0 (the query (1, 2) gets 0). The code keeps this version (`tarjan_rank_buggy.py`) because seeing why it fails explains the two methods that work (report, §9).

![Tarjan with union by rank on a 7 vertex tree](figures/tarjan_bug.gif)

With union by rank, the root of a set need not be a tree ancestor, so some union-find pointers go down or sideways (red), and the maxima stored on them describe the wrong paths. The fix is to always link a finished vertex below its tree parent; the reconstruction tree avoids the issue altogether.

## Reproduce

```bash
pip install -e ".[figures,paris,dev]"
pytest                  # 26 tests
python reproduce.py     # benchmarks, figures, animations, web page data, PDF
python -m quietest_paths --algo krt-sparse instance.in -o answers.out --time
```

Instance format: `n m`, then `m` lines `u v c`, then `q`, then `q` lines `u v`. The course instances are not included ([`data/README.md`](data/README.md)); the benchmark then uses random graphs of the same sizes.

## Repository layout

```
src/quietest_paths/   the solvers (pure Python, no dependency)
tests/                comparison with the oracle, counterexample, routes
benchmarks/           timing script, plots, counterexample search
simulation/           animations, Paris network and noise map
docs/                 the interactive page (GitHub Pages + Pyodide)
report/               the write-up with all proofs, and its LaTeX source
results/              raw timings and statistics behind the figures
```

## Credits and references

Started as a project with Kristen Boitier for INF421, the algorithms course taught by Benjamin Doerr at École polytechnique, on a problem statement by Patrick Loiseau. The first versions (tree walk, binary lifting, Tarjan with rank, reconstruction tree with Tarjan) were written together; the rewrite, the other solvers, the proofs in their current form, the tests, benchmarks, animations, Paris part and web page are mine. Street data © OpenStreetMap contributors (ODbL). Noise data: strategic noise map of Paris, road traffic, Lden 2022, Bruitparif, published by the DRIEAT Île-de-France under the Licence Ouverte 2.0.

- M. Pollack, *The maximum capacity through a network*, Operations Research, 1960.
- R. E. Tarjan, *Applications of path compression on balanced trees*, Journal of the ACM, 1979.
- R. E. Tarjan and J. van Leeuwen, *Worst-case analysis of set union algorithms*, Journal of the ACM, 1984.
- M. A. Bender and M. Farach-Colton, *The LCA problem revisited*, LATIN 2000.
