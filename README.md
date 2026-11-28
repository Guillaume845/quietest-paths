# Quietest paths

Finding the walk between two points of a city whose loudest street is as quiet as possible, for 500 000 pairs of points on a 200 000 node graph, in pure Python.

![Kruskal builds the spanning tree of a small city while the Kruskal reconstruction tree grows next to it, then two queries are answered](figures/kruskal_krt.gif)

*Left: Kruskal adds the streets of a toy city from the quietest to the loudest. Right: each time two neighbourhoods get connected, a node is added to the Kruskal reconstruction tree at the height of that street's noise. For a query (A, B), the answer is the height at which A and B meet in that tree.*

There is also an [interactive version on a real map](https://guillaume845.github.io/quietest-paths/) of the Latin Quarter in Paris. The routes are computed in the browser by the code of this repository (through Pyodide), so it takes a few seconds to load.

## The problem

The city is a connected graph and every street $e$ has a noise level $c_e$. Between two points $u$ and $v$ we look for the route whose worst street is the least noisy:

$$\beta(u,v) = \min_{P : u \leadsto v} \ \max_{e \in P} c_e .$$

The idea behind the criterion is that a single very loud boulevard is enough to spoil a walk. In the literature this is the minimax, or bottleneck, path problem. The instances we were given go up to $n = 200\,000$ vertices, $m = 300\,000$ edges and $q = 500\,000$ queries, with a 30 second limit.

I first worked on this in 2025 with Kristen Boitier, as a project for the algorithms course INF421 at École polytechnique. A year later I came back to it, rewrote everything, tested it properly and added the parts described below. Who did what is detailed in the credits at the bottom.

## Why a spanning tree is enough

You never need the whole graph: in any minimum spanning tree $T$, the path between $u$ and $v$ is already a quietest route.

Let $w$ be the noise of the loudest edge $e^\*$ on that tree path. Removing $e^\*$ splits $T$ into a part containing $u$ and a part containing $v$, so any route from $u$ to $v$ in the graph uses at least one edge $f$ going from one part to the other. If $f$ were quieter than $w$, replacing $e^\*$ by $f$ would give a lighter spanning tree, which contradicts the minimality of $T$. Every route therefore contains an edge of noise at least $w$, and the tree path reaches exactly $w$.

After one run of Kruskal, the question becomes how to find the maximum edge on a path of a tree quickly.

## The solvers

| solver | idea | complexity | test 9 |
|---|---|---|---|
| v1, naive walk | DFS in the tree for each query | $O(n)$ per query | over 30 s |
| v2, binary lifting | ancestors at distance $2^k$ and the max on the way | $O(n \log n)$, then $O(\log n)$ per query | 11.5 s |
| v3, Tarjan with union by rank | offline LCA with a weighted union-find | gives wrong answers | 6.6 s |
| v3, Tarjan fixed | same, without union by rank | close to linear, offline | 6.3 s |
| KRT + Tarjan | LCA in the Kruskal reconstruction tree | $O((n+q)\,\alpha(n))$, offline | 4.7 s |
| small-to-large | queries answered during Kruskal | $O(m \log m + q \log q)$, offline | 5.1 s |
| KRT + sparse table | range maximum over the leaves of the KRT | $O(n \log n)$, then $O(1)$ per query, online | 3.0 s |

Test 9 is the largest official instance (200 000 vertices, 300 000 edges, 500 000 queries). Times are measured on my laptop (i7-9750H), one core, without reading the input. All solvers except the rank version are compared with a brute-force oracle that does not use spanning trees at all (a Dijkstra where the cost of a path is its loudest edge), so the argument above is also checked numerically.

v1, v2, the rank version of Tarjan and KRT + Tarjan come from the original project, rewritten here. The fixed Tarjan, the sparse table and small-to-large are new.

## Tarjan and union by rank

Tarjan's offline algorithm finds lowest common ancestors with a single DFS: each finished subtree is merged into the set of its parent with a union-find. To get the maximum on the path as well, we stored on each union-find node the loudest edge between that node and its union-find parent, and we kept union by rank as in the textbook version.

The answers were wrong, and we had not measured how often until I compared everything against the oracle. The rank version fails on 254 of 300 small random graphs, and already on a path with three vertices (1, 2, 3 with noise 1 then 0: the query (1, 2) gets 0). The LCA it returns is always correct; only the maximum is not.

![Tarjan with union by rank on a 7 vertex tree](figures/tarjan_bug.gif)

The animation shows why. With union by rank, the root of a set is whichever representative had the larger rank, and not necessarily an ancestor in the tree, so some union-find pointers go down or sideways (in red). The maxima stored along these pointers then describe paths to the wrong vertex. For the query (4, 3) the answer is 50, the edge between 1 and 2, but that edge is never on the union-find path.

The fix is to drop union by rank and always attach a finished vertex below its parent in the tree, with the noise of the edge between them. Every pointer then goes to an ancestor, and path compression keeps the stored maxima correct. A query is handled in two steps: when its second endpoint is finished we know the LCA and store the query there, and when the DFS leaves the LCA both maxima can be read. Without the rank, path compression only guarantees $O(\log n)$ amortized per operation, but on these instances it runs as fast as the wrong version.

## Kruskal reconstruction trees

What we used back then to get around the problem was the Kruskal reconstruction tree. While Kruskal runs, each time an edge of noise $c$ connects two components, we create a node of value $c$ with these two components as children. The result is a binary tree whose leaves are the $n$ vertices, with $n - 1$ internal nodes whose values increase towards the root (right panel of the animation).

For two vertices $u$ and $v$, $\beta(u,v)$ is the value of their lowest common ancestor in this tree. That node was created at the moment $u$ and $v$ first ended up in the same component, and by then Kruskal had already tried every quieter edge. The problem becomes a plain LCA problem, so the textbook Tarjan with union by rank is correct again.

Coming back to it, I noticed that one can avoid the LCA altogether. In the in-order traversal of the tree, leaves and internal nodes alternate, and between two leaves the highest internal node is exactly their LCA. If $g_k$ is the value between the $k$-th and the $(k+1)$-th leaf, and $u, v$ are at positions $i < j$,

$$\beta(u,v) = \max(g_i, \dots, g_{j-1}).$$

That is a range maximum over $n - 1$ numbers. A sparse table answers it in constant time, and the queries no longer need to be known in advance.

The same remark also gives a solver without any tree: $\beta(u,v)$ is the noise of the edge that first connects $u$ and $v$ in Kruskal. Each component keeps the list of its pending queries. When two components merge, I go through the shorter list, answer the queries whose other endpoint is on the other side, and move the remaining ones to the longer list. A query only moves into a list at least twice as long, so it moves $O(\log q)$ times.

## Running times

![Solving time on the ten official instances](figures/runtime_official.png)

![Running time against n](figures/scaling.png)

![Different graph shapes](figures/adversarial.png)

The naive walk is quadratic in practice (slope 2.3 in the log-log plot) and needs 26 s already at $n = 5\,000$. All the other methods grow almost linearly. The sparse table on the reconstruction tree is the fastest on 7 of the 8 large official instances, around 3 s for 500 000 queries. Binary lifting stays well under the limit but is 2 to 7 times slower than the best: in Python, the $\log n$ jumps per query cost a lot.

The shape of the tree matters more than I expected. On a path of 200 000 vertices, small-to-large becomes the slowest of the correct methods, while the reconstruction tree is not affected. On a star, the rank version of Tarjan happens to give the right answers, since a tree of depth one leaves no room for the bug.

Measuring everything with the same script also showed that our original report was wrong on one point: it said binary lifting did not finish within 30 s, while it takes 10 to 15 s on the large instances.

## On a real map

I also wanted to try the method on real streets. I took the OpenStreetMap walking network of the 5th and 6th arrondissements of Paris (4 753 intersections, 6 766 segments). OpenStreetMap has no noise measurements, so I gave each street a noise level guessed from its type: around 74 dB for a primary road, 57 for a residential street, 45 for a footpath in a garden. Sidewalks and crossings take the level of the road they are next to. These values are an approximation I chose, not measurements.

The tree path is a correct answer, but often a strange route, since the spanning tree ignores distances. What makes more sense for a walk is the shortest route among those whose loudest street equals $\beta(u,v)$. I get $\beta(u,v)$ from the reconstruction tree, then run Dijkstra on lengths using only the streets that are not louder than that.

![Three routes from the Jardin des Plantes to Saint-Michel](figures/paris_route.png)

From the Jardin des Plantes to Saint-Michel, the shortest route (1.87 km) goes along a street estimated at 74 dB. The quietest route follows the river bank along the Seine and never goes above 54 dB, for 2.29 km. The tree path has the same loudest street but is 2.66 km long.

![Noise avoided against extra distance](figures/paris_tradeoff.png)

Over 400 random walks longer than 800 m, the quiet route is strictly quieter than the shortest one in 85% of cases, with a median gain of 8 dB on the loudest street. The extra distance is large, though: 43% in the median, and more than 175% for the worst 10% of walks. Since minimax only looks at the single worst street, it is a rather crude criterion for real walks.

## Next steps

To make the Paris part useful, I would replace my street-type estimates with a measured noise map (Bruitparif publishes some for Paris). I would also use a criterion that balances distance and noise exposure, for example the Pareto front between length and worst noise, instead of pure minimax. Everything here is single-threaded pure Python, partly so that it runs in the browser; a C++ version would change the absolute times but probably not the ranking.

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
  mst.py                Kruskal, tree helpers          naive.py           v1
  binary_lifting.py     v2                             tarjan.py          v3, fixed
  tarjan_rank_buggy.py  v3 with union by rank          krt.py             reconstruction tree, Tarjan, sparse table
  small_to_large.py     answers during Kruskal         routes.py          routes on a map
  oracle.py             brute force for the tests      generate.py        random instances
tests/                comparison with the oracle, counterexample, routes
benchmarks/           timing script, plots, counterexample search
simulation/           the two animations and the Paris figures
docs/                 the interactive page (GitHub Pages + Pyodide)
report/               write-up with proofs (quietest_paths.pdf) and its LaTeX source
results/              raw timings and statistics behind the figures
```

## Credits and references

This started as a project with Kristen Boitier for INF421, the algorithms course taught by Benjamin Doerr at École polytechnique; the problem statement was written by Patrick Loiseau. The first versions (v1, v2, Tarjan with rank, reconstruction tree with Tarjan) were written together. The rewrite, the fixed Tarjan, the sparse table, small-to-large, the tests, the benchmarks, the animations, the Paris part and the web page are mine. Street data © OpenStreetMap contributors (ODbL).

- M. Pollack, *The maximum capacity through a network*, Operations Research, 1960.
- R. E. Tarjan, *Applications of path compression on balanced trees*, Journal of the ACM, 1979.
- R. E. Tarjan and J. van Leeuwen, *Worst-case analysis of set union algorithms*, Journal of the ACM, 1984.
- M. A. Bender and M. Farach-Colton, *The LCA problem revisited*, LATIN 2000.

The write-up with the proofs is in [`report/quietest_paths.pdf`](report/quietest_paths.pdf).
