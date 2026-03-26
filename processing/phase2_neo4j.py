# Loads language co-usage graph into Neo4j and computes degree centrality.
# Nodes = languages, edges weighted by number of shared users.
# Also attempts Louvain via GDS if the plugin is installed.

import pandas as pd
from neo4j import GraphDatabase
from collections import defaultdict
from itertools import combinations
import os

OUT = "../output"
URI  = "bolt://localhost:7687"
AUTH = ("neo4j", "password")

driver = GraphDatabase.driver(URI, auth=AUTH)

df = pd.read_csv(f"{OUT}/baskets.csv")
baskets = df["languages"].apply(lambda x: x.split("|")).tolist()
print(f"Loaded {len(baskets):,} baskets")

# build edge list
edge_weights = defaultdict(int)
for basket in baskets:
    for a, b in combinations(sorted(basket), 2):
        edge_weights[(a, b)] += 1

edges = [{"a": a, "b": b, "weight": w} for (a, b), w in edge_weights.items()]
languages = list({lang for basket in baskets for lang in basket})
print(f"Graph: {len(languages)} nodes, {len(edges)} edges")

print("Loading into Neo4j...")
with driver.session() as s:
    s.run("MATCH (n) DETACH DELETE n")

    s.run("""
        UNWIND $langs AS lang
        CREATE (:Language {name: lang})
    """, langs=languages)

    batch_size = 1000
    for i in range(0, len(edges), batch_size):
        batch = edges[i:i+batch_size]
        s.run("""
            UNWIND $edges AS e
            MATCH (a:Language {name: e.a})
            MATCH (b:Language {name: e.b})
            CREATE (a)-[:CO_USED {weight: e.weight}]->(b)
            CREATE (b)-[:CO_USED {weight: e.weight}]->(a)
        """, edges=batch)

print("Computing degree centrality...")
with driver.session() as s:
    result = s.run("""
        MATCH (l:Language)-[r:CO_USED]->()
        WITH l.name AS language,
             COUNT(r) AS degree,
             SUM(r.weight) AS total_weight
        RETURN language, degree, total_weight
        ORDER BY total_weight DESC
    """)
    centrality = [{"language": r["language"], "degree": r["degree"], "total_weight": r["total_weight"]}
                  for r in result]

df_centrality = pd.DataFrame(centrality)
df_centrality.to_csv(f"{OUT}/neo4j_centrality.csv", index=False)
print(f"\nTop 15 by co-usage weight:")
print(df_centrality.head(15).to_string(index=False))

# try GDS Louvain if available
print("\nTrying GDS Louvain...")
try:
    with driver.session() as s:
        s.run("""
            CALL gds.graph.project(
                'langGraph',
                'Language',
                {CO_USED: {orientation: 'UNDIRECTED', properties: 'weight'}}
            )
        """)
        result = s.run("""
            CALL gds.louvain.stream('langGraph', {relationshipWeightProperty: 'weight'})
            YIELD nodeId, communityId
            RETURN gds.util.asNode(nodeId).name AS language, communityId
            ORDER BY communityId, language
        """)
        communities = [{"language": r["language"], "community": r["communityId"]} for r in result]
        df_communities = pd.DataFrame(communities)
        df_communities.to_csv(f"{OUT}/neo4j_communities.csv", index=False)

        summary = df_communities.groupby("community").size().reset_index(name="size").sort_values("size", ascending=False)
        print(f"  {len(summary)} communities")
        for _, row in summary.iterrows():
            members = df_communities[df_communities["community"] == row["community"]]["language"].tolist()
            print(f"  Community {int(row['community']):3d} ({int(row['size']):3d} langs): {', '.join(members[:8])}")

        s.run("CALL gds.graph.drop('langGraph')")

except Exception as e:
    print(f"  GDS not available ({e.__class__.__name__}), skipping Louvain.")

driver.close()
print(f"\nCentrality -> {OUT}/neo4j_centrality.csv")
