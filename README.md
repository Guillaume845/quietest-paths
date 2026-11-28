# Quietest paths

Finding the walk between two points of a city whose loudest street is as quiet as possible, for 500 000 pairs of points on a 200 000 node graph, in pure Python.

![Kruskal builds the spanning tree of a small city while the Kruskal reconstruction tree grows next to it, then two queries are answered](figures/kruskal_krt.gif)

*Left: Kruskal adds the streets of a toy city from the quietest to the loudest. Right: each time two neighbourhoods get connected, a node is added to the Kruskal reconstruction tree at the height of that street's noise. For a query (A, B), the answer is the height at which A and B meet in that tree.*

There is also an [interactive version on a real map](https://guillaume845.github.io/quietest-paths/) of the Latin Quarter in Paris. The routes are computed in the browser by the code of this repository (through Pyodide), so it takes a few seconds to load.

Every algorithm here comes with a proof of correctness and of its running time in the write-up, [`report/quietest_paths.pdf`](report/quietest_paths.pdf). This page gives the ideas.

## The problem

The city is a connected graph and every street $e$ has a noise level $c_e$. Between two points $u$ and $v$ we look for the route whose worst street is the least noisy:

$$\beta(u,v) = \min_{P : u \leadsto v} \ \max_{e \in P} c_e .$$

The idea behind the criterion is that a single very loud boulevard is enough to spoil a walk. In the literature this is the minimax, or bottleneck, path problem. The instances we were given go up to $n = 200\,000$ vertices, $m = 300\,000$ edges and $q = 500\,000$ queries, with a 30 second limit.

I first worked on this in 2025 with Kristen Boitier, as a project for the algorithms course INF421 at École polytechnique. A year later I rewrote it, with proofs and tests, and added the parts described below. Who did what is detailed in the credits at the bottom.

## Why a spanning tree is enough

You never need the whole graph: in any minimum spanning tree $T$, the path between $u$ and $v$ is already a quietest route.

Let $w$ be the noise of the loudest edge $e^\*$ on that tree path. Removing $e^\*$ splits $T$ into a part containing $u$ and a part containing $v$, so any route from $u$ to $v$ in the graph uses at least one edge $f$ going from one part to the other. If $f$ were quieter than $w$, replacing $e^\*$ by $f$ would give a lighter spanning tree, which contradicts the minimality of $T$. Every route therefore contains an edge of noise at least $w$, and the tree path reaches exactly $w$.

After one run of Kruskal, the question becomes how to find the maximum edge on a path of a tree quickly.

## The solvers

| solver | idea | complexity | test 9 |
|---|---|---|---|
| tree walk | DFS in the tree for each query | $O(n)$ per query | over 30 s |
| binary lifting | ancestors at distance $2^k$ and the max on the way | $O(n \log n)$, then $O(\log n)$ per query, online | 11.5 s |
| offline Tarjan | lowest common ancestors and path maxima in one DFS | $O((n+q) \log n)$, offline | 6.3 s |
| reconstruction tree + Tarjan | LCA in the Kruskal reconstruction tree | $O((n+q)\,\alpha(n))$, offline | 4.7 s |
| small-to-large | queries answered during Kruskal | $O(m \log m + q \log q)$, offline | 5.1 s |
| reconstruction tree + sparse table | range maximum over the leaves of the tree | $O(n \log n)$, then $O(1)$ per query, online | 3.0 s |

Test 9 is the largest official instance (200 000 vertices, 300 000 edges, 500 000 queries). Times are measured on my laptop (i7-9750H), one core, without reading the input. "Offline" means that all queries must be known before answering.

The tests compare every solver with a brute-force oracle that does not use spanning trees at all (a Dijkstra where the cost of a path is its loudest edge), so the argument above is also checked numerically. The repository contains one more solver, Tarjan with union by rank, which does not work; [its own section](#what-does-not-work-tarjan-with-union-by-rank) below explains why.

**Offline Tarjan.** Tarjan's algorithm runs one DFS on the tree and, when a vertex is finished, links it below its parent in a union-find structure. With path compression, each vertex then points to an ancestor and stores the loudest edge on the way, so when the DFS leaves the lowest common ancestor of a query, both halves of the path can be read. A query is first parked at its lowest common ancestor (known as soon as its second endpoint is finished) and answered when the DFS leaves that vertex.

## Kruskal reconstruction trees

While Kruskal runs, each time an edge of noise $c$ connects two components, create a node of value $c$ with these two components as children. The result is a binary tree whose leaves are the $n$ vertices, with $n - 1$ internal nodes whose values increase towards the root (right panel of the animation).

For two vertices $u$ and $v$, $\beta(u,v)$ is the value of their lowest common ancestor in this tree. That node was created at the moment $u$ and $v$ first ended up in the same component, and by then Kruskal had already tried every quieter edge. The problem becomes a plain lowest common ancestor problem, with no maximum to carry along a path, and the textbook Tarjan algorithm solves it.

One can also avoid the lowest common ancestor altogether. In the in-order traversal of the tree, leaves and internal nodes alternate, and between two leaves the highest internal node is exactly their lowest common ancestor. If $g_k$ is the value between the $k$-th and the $(k+1)$-th leaf, and $u, v$ are at positions $i < j$,

$$\beta(u,v) = \max(g_i, \dots, g_{j-1}).$$

That is a range maximum over $n - 1$ numbers. A sparse table answers it in constant time, and the queries no longer need to be known in advance.

The same remark also gives a solver without any tree: $\beta(u,v)$ is the noise of the edge that first connects $u$ and $v$ in Kruskal. Each component keeps the list of its pending queries. When two components merge, I go through the shorter list, answer the queries whose other endpoint is on the other side, and move the remaining ones to the longer list. Proving that this costs $O(q \log q)$ in total is less direct than the usual "each element moves into a list twice as long" argument, because answered queries leave the lists; the write-up handles it.

## Running times

![Solving time on the ten official instances](figures/runtime_official.png)

![Running time against n](figures/scaling.png)

![Different graph shapes](figures/adversarial.png)

The tree walk is quadratic in practice (slope 2.3 in the log-log plot) and needs 26 s already at $n = 5\,000$. All the other methods grow almost linearly. The sparse table on the reconstruction tree is the fastest on 7 of the 8 large official instances, around 3 s for 500 000 queries. Binary lifting stays under the limit but is 2 to 7 times slower than the best: in Python, the $\log n$ jumps per query cost a lot.

The shape of the tree matters more than I expected. On a path of 200 000 vertices, small-to-large becomes the slowest of the correct methods, while the reconstruction tree is not affected. The red bars are Tarjan with union by rank, described below.

## On a real map

I also wanted to try the method on real streets. I took the OpenStreetMap walking network of the 5th and 6th arrondissements of Paris (4 753 intersections, 6 766 segments) and the official strategic noise map of Paris for road traffic (2022, Lden indicator, produced by Bruitparif). That map is modelled from traffic data, as the European noise directive requires, rather than read from microphones, and it comes in 5 dB classes: below 55, 55-60, and so on up to 75 dB or more. Each street segment gets the class of its loudest point, sampled every 5 m and leaving out the first and last 5 m, so that a quiet street is not counted as loud only because it ends on a boulevard.

Before using the map, I had guessed a noise level from the type of each street (primary road, residential street, path in a garden...). Those guesses fall in the same class as the map for only 40% of the segments, which is why the map is worth the extra step.

The tree path is a correct answer, but often a strange route, since the spanning tree ignores distances. What makes more sense for a walk is the shortest route among those whose loudest street equals $\beta(u,v)$. I get $\beta(u,v)$ from the reconstruction tree, then run Dijkstra on lengths using only the streets that are not louder than that.

![Three routes from the Arènes de Lutèce to the Institut de France](figures/paris_route.png)

From the Arènes de Lutèce to the Institut de France, the shortest route (2.16 km) follows the quays and reaches the 75 dB class. The quietest route cuts through the 6th arrondissement instead and stays in the 70-75 dB class, for 2.28 km. The tree path has the same loudest class but is 4.88 km long.

Such examples are the exception. Over 400 random walks longer than 800 m, the quiet route avoids a louder class in only 29% of cases, and always by a single class; the other 71% cannot do better than the shortest route. The reason is visible on the reconstruction tree, cut at a given threshold:

![The walking network keeping only streets below 70 dB](figures/paris_islands.png)

Below 70 dB, the network falls apart into separate islands bounded by the boulevards and the quays, and only 14% of pairs of points can still be joined. Below 75 dB, 97% can. So for almost any walk across these two arrondissements, the bottleneck is a 70-75 dB axis that has to be crossed or followed, and minimax cannot see the difference between crossing it once and walking along it for a kilometre.

![Noise avoided over 400 random walks](figures/paris_tradeoff.png)

## What does not work: Tarjan with union by rank

Binary lifting and Tarjan's offline algorithm are the two natural ideas for this problem, and the natural way to write Tarjan is the textbook one, with union by rank. For path maxima, this does not work. It returns the correct lowest common ancestor but a wrong maximum on 254 of 300 small random graphs, and already on a path with three vertices (1, 2, 3 with noise 1 then 0: the query (1, 2) gets 0 instead of 1).

Seeing why it fails is the clearest way to understand the two methods that do work, so the repository keeps this version (`tarjan_rank_buggy.py`). It is the only solver whose correctness is not claimed, the tests check that it fails on the counterexample, and in the timings it shows that the corrected version costs nothing.

![Tarjan with union by rank on a 7 vertex tree](figures/tarjan_bug.gif)

The animation shows what goes wrong. With union by rank, the root of a set is whichever representative had the larger rank, and not necessarily an ancestor in the tree, so some union-find pointers go down or sideways (in red). The maxima stored along these pointers then describe paths to the wrong vertex. For the query (4, 3) the answer is 50, the edge between 1 and 2, but that edge is never on the union-find path.

The fix is the one described above: drop union by rank and always link a finished vertex below its tree parent, so that every pointer goes up the tree. The reconstruction tree avoids the issue in another way, since there the answer is read from a node of the tree and not from a path in the union-find forest.

## Next steps

The Paris results point to the natural next criterion: the length of the route spent above a given level (for instance 65 dB), or the Pareto front between that exposure and the total length, instead of the single loudest street. Everything here is single-threaded pure Python, partly so that it runs in the browser; a C++ version would change the absolute times but probably not the ranking.

## Reproduce

```bash
pip install -e ".[figures,paris,dev]"
pytest                  # 26 tests, about 30 s
python reproduce.py     # benchmarks, figures, animations, web page data, PDF
```

To solve an instance (format: `n m`, then `m` lines `u v c`, then `q`, then `q` lines `u v`):

```bash
python -m quietest_paths --algo krt-sparse instance.in -o answers.out --time
```

The ten instances from the course are not included (see [`data/README.md`](data/README.md)). Without them, the benchmark uses random graphs of the same sizes.

## Repository layout

```
src/quietest_paths/   the solvers (pure Python, no dependency)
  mst.py                Kruskal, tree helpers          naive.py           tree walk
  binary_lifting.py     binary lifting                 tarjan.py          offline Tarjan
  krt.py                reconstruction tree, Tarjan, sparse table
  small_to_large.py     answers during Kruskal         routes.py          routes on a map
  oracle.py             brute force for the tests      generate.py        random instances
  tarjan_rank_buggy.py  Tarjan with union by rank, which does not work (see above)
tests/                comparison with the oracle, counterexample, routes
benchmarks/           timing script, plots, counterexample search
simulation/           the two animations and the Paris figures
docs/                 the interactive page (GitHub Pages + Pyodide)
report/               write-up with all proofs (quietest_paths.pdf) and its LaTeX source
results/              raw timings and statistics behind the figures
```

## Credits and references

This started as a project with Kristen Boitier for INF421, the algorithms course taught by Benjamin Doerr at École polytechnique; the problem statement was written by Patrick Loiseau. The first versions (tree walk, binary lifting, Tarjan with rank, reconstruction tree with Tarjan) were written together. The rewrite, the corrected Tarjan, the sparse table, small-to-large, the proofs in their current form, the tests, the benchmarks, the animations, the Paris part and the web page are mine. Street data © OpenStreetMap contributors (ODbL). Noise data: strategic noise map of Paris, road traffic, Lden, 2022, by Bruitparif, published by the DRIEAT Île-de-France on data.gouv.fr under the Licence Ouverte 2.0.

- M. Pollack, *The maximum capacity through a network*, Operations Research, 1960.
- R. E. Tarjan, *Applications of path compression on balanced trees*, Journal of the ACM, 1979.
- R. E. Tarjan and J. van Leeuwen, *Worst-case analysis of set union algorithms*, Journal of the ACM, 1984.
- M. A. Bender and M. Farach-Colton, *The LCA problem revisited*, LATIN 2000.
