import pandas as pd
import networkx as nx
import community as community_louvain
from collections import defaultdict
from itertools import combinations
import os

OUT = "../output"

df = pd.read_csv(f"{OUT}/baskets.csv")
baskets = df["languages"].apply(lambda x: x.split("|")).tolist()
print(f"{len(baskets):,} baskets loaded")

edge_weights = defaultdict(int)
for basket in baskets:
    for a, b in combinations(sorted(basket), 2):
        edge_weights[(a, b)] += 1

G = nx.Graph()
for (a, b), w in edge_weights.items():
    G.add_edge(a, b, weight=w)
print(f"Graph: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")

partition = community_louvain.best_partition(G, weight="weight", random_state=0)
modularity = community_louvain.modularity(partition, G, weight="weight")
n_communities = len(set(partition.values()))
print(f"Louvain: {n_communities} communities, modularity={modularity:.4f}")

df_comm = pd.DataFrame([
    {"language": lang, "community": comm}
    for lang, comm in partition.items()
]).sort_values(["community", "language"])
df_comm.to_csv(f"{OUT}/louvain_communities.csv", index=False)

rows = []
for comm_id in sorted(set(partition.values())):
    members = [l for l, c in partition.items() if c == comm_id]
    ranked = sorted(members, key=lambda l: G.degree(l, weight="weight"), reverse=True)
    rows.append({"community": comm_id, "size": len(members), "top_languages": ", ".join(ranked[:8])})
    print(f"  Community {comm_id} ({len(members)} langs): {', '.join(ranked[:8])}")

pd.DataFrame(rows).to_csv(f"{OUT}/louvain_summary.csv", index=False)
print(f"\nCommunities -> {OUT}/louvain_communities.csv")
print(f"Summary     -> {OUT}/louvain_summary.csv")
