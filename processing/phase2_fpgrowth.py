import pandas as pd
from mlxtend.preprocessing import TransactionEncoder
from mlxtend.frequent_patterns import fpgrowth, association_rules
import os

OUT = "../output"

df = pd.read_csv(f"{OUT}/baskets.csv")
baskets = df["languages"].apply(lambda x: x.split("|")).tolist()
print(f"Loaded {len(baskets):,} baskets")

te = TransactionEncoder()
te_array = te.fit_transform(baskets)
df_encoded = pd.DataFrame(te_array, columns=te.columns_)

print("Running FP-Growth (min_support=0.02)...")
itemsets = fpgrowth(df_encoded, min_support=0.02, use_colnames=True)
itemsets["length"] = itemsets["itemsets"].apply(len)
itemsets = itemsets.sort_values("support", ascending=False)
print(f"  {len(itemsets)} frequent itemsets")

rules = association_rules(itemsets, metric="confidence", min_threshold=0.5, num_itemsets=len(itemsets))
rules = rules.sort_values("lift", ascending=False)
print(f"  {len(rules)} association rules")

itemsets["itemsets"] = itemsets["itemsets"].apply(lambda x: ", ".join(sorted(x)))
rules["antecedents"] = rules["antecedents"].apply(lambda x: ", ".join(sorted(x)))
rules["consequents"] = rules["consequents"].apply(lambda x: ", ".join(sorted(x)))

itemsets.to_csv(f"{OUT}/fp_itemsets.csv", index=False)
rules.to_csv(f"{OUT}/fp_rules.csv", index=False)

print(f"\nTop 10 rules by lift:")
print(rules[["antecedents", "consequents", "support", "confidence", "lift"]].head(10).to_string(index=False))
print(f"\nItemsets -> {OUT}/fp_itemsets.csv")
print(f"Rules    -> {OUT}/fp_rules.csv")
