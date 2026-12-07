"""M4-C basket analysis & recommendation comparison for UCI Online Retail II
(UK online retailer, wholesale-heavy) — CC BY 4.0. Revenue is nominal GBP,
not profit. All outputs are aggregates; no customer-level rows are exposed.

- Chronological 80/20 holdout on sale invoices (doc_type == 'sale').
- Apriori association rules (hand-rolled; no mlxtend dependency).
- Recommender comparison: popularity vs item-item co-purchase vs
  user-item collaborative filtering (truncated SVD on implicit feedback).
- Metrics: Precision@5, Recall@5, NDCG@5, catalog coverage, cold-start share.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import combinations
from typing import Any

import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.decomposition import TruncatedSVD
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import RetailTransaction


@dataclass
class HoldoutParams:
    min_support: float = 0.005
    min_confidence: float = 0.30
    max_itemset_size: int = 3
    k: int = 5
    svd_components: int = 64
    random_state: int = 20261210


def load_sale_lines(db: Session) -> pd.DataFrame:
    rows = db.execute(
        select(RetailTransaction.invoice_no, RetailTransaction.stock_code,
               RetailTransaction.invoice_ts, RetailTransaction.customer_id)
        .where(RetailTransaction.doc_type == "sale")).all()
    return pd.DataFrame(rows, columns=["invoice_no", "stock_code", "invoice_ts", "customer_id"])


def chronological_split(df: pd.DataFrame, holdout_frac: float = 0.2):
    """Order distinct invoices by (invoice_ts, invoice_no); first
    (1-holdout_frac) -> train, remainder -> holdout. No future leakage:
    every train invoice precedes every holdout invoice."""
    inv = (df[["invoice_no", "invoice_ts"]].drop_duplicates()
           .sort_values(["invoice_ts", "invoice_no"]))
    n = len(inv)
    cut = int(n * (1 - holdout_frac))
    train_inv = set(inv["invoice_no"].iloc[:cut])
    holdout_inv = set(inv["invoice_no"].iloc[cut:])
    meta = {
        "cutoff_invoice_ts": str(inv["invoice_ts"].iloc[cut - 1]),
        "holdout_start_ts": str(inv["invoice_ts"].iloc[cut]),
        "train_invoices": len(train_inv),
        "holdout_invoices": len(holdout_inv),
        "train_lines": int(df["invoice_no"].isin(train_inv).sum()),
        "holdout_lines": int(df["invoice_no"].isin(holdout_inv).sum()),
        "train_customers": int(df.loc[df["invoice_no"].isin(train_inv), "customer_id"].nunique()),
        "holdout_customers": int(df.loc[df["invoice_no"].isin(holdout_inv), "customer_id"].nunique()),
        "holdout_fraction": holdout_frac,
    }
    return (df[df["invoice_no"].isin(train_inv)],
            df[df["invoice_no"].isin(holdout_inv)], meta)


def invoice_baskets(df: pd.DataFrame) -> dict[str, set[str]]:
    return {inv: set(grp["stock_code"])
            for inv, grp in df.groupby("invoice_no", sort=False)}


def apriori_rules(baskets_map: dict[str, set[str]], n_baskets: int,
                  params: HoldoutParams | None = None) -> dict[str, Any]:
    """Hand-rolled Apriori over invoice baskets. Association rules show
    co-occurrence, not causation."""
    params = params or HoldoutParams()
    baskets = list(baskets_map.values())
    min_count = params.min_support * n_baskets

    item_counts = Counter(it for b in baskets for it in b)
    supp: dict[tuple[str, ...], int] = {(it,): c for it, c in item_counts.items()}
    freq_items = {it for it, c in item_counts.items() if c >= min_count}

    for sz in range(2, params.max_itemset_size + 1):
        counts: Counter = Counter()
        for b in baskets:
            fb = sorted(b & freq_items)
            if len(fb) >= sz:
                counts.update(combinations(fb, sz))
        new_freq = {k: v for k, v in counts.items() if v >= min_count}
        for k, v in new_freq.items():
            supp[k] = v
        # prune items that no longer appear in any frequent itemset of this size
        if sz < params.max_itemset_size:
            freq_items = {it for s in new_freq for it in s} & freq_items

    rules = []
    for itemset, sup in supp.items():
        k = len(itemset)
        if k < 2:
            continue
        for r in range(1, k):
            for ante in combinations(itemset, r):
                conseq = tuple(i for i in itemset if i not in ante)
                a_sup, c_sup = supp.get(ante, 0), supp.get(conseq, 0)
                if not a_sup or not c_sup:
                    continue
                conf = sup / a_sup
                if conf < params.min_confidence:
                    continue
                lift = conf / (c_sup / n_baskets)
                rules.append({
                    "antecedent": list(ante), "consequent": list(conseq),
                    "support": round(sup / n_baskets, 5),
                    "confidence": round(conf, 4), "lift": round(lift, 3),
                    "support_count": int(sup),
                })
    rules.sort(key=lambda r: -r["lift"])
    return {
        "n_baskets": n_baskets,
        "min_support": params.min_support,
        "min_confidence": params.min_confidence,
        "n_frequent_items": len(freq_items),
        "n_frequent_itemsets": sum(1 for s in supp if len(s) >= 2),
        "rules": rules[:200],
        "caveat": "Association rules show co-occurrence, not causation.",
    }


def holdout_rule_stability(rules: list[dict],
                           holdout_baskets: dict[str, set[str]]) -> dict[str, Any]:
    """Recompute lift on holdout baskets for the mined rules."""
    if not rules or not holdout_baskets:
        return {"n_rules_checked": 0}
    n = len(holdout_baskets)
    baskets = list(holdout_baskets.values())
    lifts = []
    for r in rules:
        ante, conseq = set(r["antecedent"]), set(r["consequent"])
        both = sum(1 for b in baskets if ante <= b and conseq <= b)
        a_only = sum(1 for b in baskets if ante <= b)
        c_only = sum(1 for b in baskets if conseq <= b)
        if a_only and c_only:
            lifts.append((both / n) / ((a_only / n) * (c_only / n)))
    lifts = np.array(lifts) if lifts else np.array([0.0])
    return {
        "n_rules_checked": len(rules),
        "holdout_lift_gt_1_share": round(float(np.mean(lifts > 1)), 4),
        "holdout_lift_mean": round(float(lifts.mean()), 3),
        "holdout_lift_median": round(float(np.median(lifts)), 3),
    }


def _user_item_matrix(df: pd.DataFrame):
    users = pd.Index(sorted(df["customer_id"].dropna().unique()))
    items = pd.Index(sorted(df["stock_code"].unique()))
    ui = df.dropna(subset=["customer_id"])
    mat = (ui.groupby(["customer_id", "stock_code"]).size()
           .rename("n").reset_index())
    R = sparse.csr_matrix(
        (mat["n"].to_numpy(),
         (users.get_indexer(mat["customer_id"]),
          items.get_indexer(mat["stock_code"]))),
        shape=(len(users), len(items)), dtype=np.float32)
    return R, users, items


def _topk(scores: np.ndarray, exclude: set[int], k: int) -> list[int]:
    s = scores.astype(np.float64).copy()
    if exclude:
        s[list(exclude)] = -np.inf
    kk = min(k, len(s))
    idx = np.argpartition(-s, kk - 1)[:kk]
    return idx[np.argsort(-s[idx])].tolist()


def _metrics(recs: list[list[int]], targets: list[set[int]],
             n_items: int) -> dict[str, Any]:
    p_at_k, r_at_k, ndcg = [], [], []
    covered = set()
    for rec, tgt in zip(recs, targets):
        if not tgt:
            continue
        hits = [i for i in rec if i in tgt]
        p_at_k.append(len(hits) / len(rec) if rec else 0.0)
        r_at_k.append(len(hits) / len(tgt))
        dcg = sum(1.0 / np.log2(i + 2) for i, it in enumerate(rec) if it in tgt)
        idcg = sum(1.0 / np.log2(i + 2) for i in range(min(len(tgt), len(rec))))
        ndcg.append(dcg / idcg if idcg else 0.0)
        covered.update(rec)
    n_eval = len(p_at_k)
    return {
        "n_evaluated_users": n_eval,
        "precision_at_k": round(float(np.mean(p_at_k)), 4) if n_eval else None,
        "recall_at_k": round(float(np.mean(r_at_k)), 4) if n_eval else None,
        "ndcg_at_k": round(float(np.mean(ndcg)), 4) if n_eval else None,
        "catalog_coverage": round(len(covered) / n_items, 4) if n_items else None,
        "items_recommended": len(covered),
    }


def recommendation_eval(train: pd.DataFrame, holdout: pd.DataFrame,
                        params: HoldoutParams | None = None) -> dict[str, Any]:
    """Compare popularity / item-item co-purchase / user-item SVD-CF on the
    chronological holdout. Recs exclude items already bought in train;
    targets are holdout-only purchases (novel items)."""
    params = params or HoldoutParams()
    k = params.k
    train_u = train.dropna(subset=["customer_id"])
    hold_u = holdout.dropna(subset=["customer_id"])

    user_train_items = {u: set(g["stock_code"])
                        for u, g in train_u.groupby("customer_id")}
    user_target_all = {u: set(g["stock_code"])
                       for u, g in hold_u.groupby("customer_id")}

    all_train_items = set(train["stock_code"].unique())
    holdout_items = set(hold_u["stock_code"].unique())
    cold_users = [u for u in user_target_all if u not in user_train_items]
    unseen_item_share = (len(holdout_items - all_train_items) / len(holdout_items)
                         if holdout_items else 0.0)

    eval_users, targets = [], []
    for u, tgt_all in user_target_all.items():
        if u not in user_train_items:
            continue
        tgt = tgt_all - user_train_items[u]  # novel holdout purchases only
        if tgt:
            eval_users.append(u)
            targets.append(tgt)

    # item indices shared by all methods
    items_idx = pd.Index(sorted(set(train["stock_code"]) | set(holdout["stock_code"])))
    item_pos_all = {it: i for i, it in enumerate(items_idx)}
    n_items = len(items_idx)

    # popularity: top-k items by train line count
    pop_top = train["stock_code"].value_counts().index[:k].tolist()

    # item-item co-purchase index: item -> [(other, cosine-ish weight)]
    baskets_map = invoice_baskets(train)
    item_basket_counts = Counter(it for b in baskets_map.values() for it in b)
    co_count: Counter = Counter()
    for b in baskets_map.values():
        bl = sorted(b)
        for a, c in combinations(bl, 2):
            co_count[(a, c)] += 1
            co_count[(c, a)] += 1
    co_index: dict[str, list[tuple[str, float]]] = defaultdict(list)
    for (a, c), cnt in co_count.items():
        w = cnt / np.sqrt(item_basket_counts[a] * item_basket_counts[c])
        co_index[a].append((c, w))

    # user-item CF: truncated SVD on implicit user x item counts
    R, users_idx, _ = _user_item_matrix(train)
    n_comp = int(min(params.svd_components, min(R.shape) - 1))
    svd_ok = n_comp >= 2
    if svd_ok:
        svd = TruncatedSVD(n_components=n_comp,
                           random_state=params.random_state)
        U = svd.fit_transform(R)
        V = svd.components_.T
        user_pos = {u: i for i, u in enumerate(users_idx)}
        item_pos = {it: i for i, it in enumerate(
            pd.Index(sorted(train["stock_code"].unique())))}
        train_item_names = list(item_pos.keys())
    else:
        U = V = None
        user_pos = {}
        item_pos = {}
        train_item_names = []

    recs = {"popularity": [], "item_item": [], "cf_svd": []}
    tgt_idx = [[item_pos_all[t] for t in tgt if t in item_pos_all] for tgt in targets]
    for u, tgt in zip(eval_users, targets):
        owned_names = user_train_items[u]

        recs["popularity"].append(
            [item_pos_all[it] for it in pop_top
             if it in item_pos_all and it not in owned_names][:k])

        sc: Counter = Counter()
        for ui in owned_names:
            for c, w in co_index.get(ui, ()):
                sc[c] += w
        top = sorted(sc.items(), key=lambda kv: -kv[1])
        recs["item_item"].append(
            [item_pos_all[it] for it, _ in top
             if it in item_pos_all and it not in owned_names][:k])

        if svd_ok and u in user_pos:
            scores = U[user_pos[u]] @ V.T  # over train-catalog items
            s = scores.astype(np.float64).copy()
            excl = {item_pos[it] for it in owned_names if it in item_pos}
            if excl:
                s[list(excl)] = -np.inf
            kk = min(k, len(s))
            top_i = np.argpartition(-s, kk - 1)[:kk]
            top_i = top_i[np.argsort(-s[top_i])]
            recs["cf_svd"].append(
                [item_pos_all[train_item_names[i]] for i in top_i
                 if train_item_names[i] in item_pos_all])
        else:
            recs["cf_svd"].append([])

    results = {name: _metrics(rec_lists, tgt_idx, n_items)
               for name, rec_lists in recs.items()}

    return {
        "k": k,
        "split": {"train_customers": int(train_u["customer_id"].nunique()),
                  "holdout_customers": int(hold_u["customer_id"].nunique())},
        "eval_users": len(eval_users),
        "cold_start": {
            "holdout_users_without_train_history": len(cold_users),
            "cold_start_user_share": round(len(cold_users) / max(len(user_target_all), 1), 4),
            "holdout_items_unseen_in_train_share": round(unseen_item_share, 4),
        },
        "methods": results,
        "note": "Recs exclude items already purchased in train; targets are "
                "holdout-only purchases. Association rules are not causal.",
    }
