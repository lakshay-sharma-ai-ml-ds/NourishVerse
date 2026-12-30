from collections import Counter
from math import sqrt

from ..services.culinary import compounds, metadata, norm
from ..services.foodoscope_client import FoodoscopeError

def lexical_profile(row):
    labels = row.get("profile")
    if isinstance(labels, str):
        labels = labels.replace(";", ",").replace("|", ",").split(",")
    return [norm(label) for label in labels if isinstance(label, str) and norm(label)] if isinstance(labels, list) else []

def similarities(left, right):
    common = left.keys() & right.keys()
    union = left.keys() | right.keys()
    denominator = sqrt(sum(x*x for x in left.values()) * sum(x*x for x in right.values()))
    return {
        "cosine": round(sum(left[x]*right[x] for x in common)/denominator, 3) if denominator else None,
        "weightedJaccard": round(sum(min(left[x], right[x]) for x in common) /
                                 sum(max(left.get(x, 0), right.get(x, 0)) for x in union), 3) if union else None,
    }

def analyze(recipe, preferences, selected, client):
    """One explicit ingredient lookup per action. Never infer compound links from pair names."""
    results = []
    weights = Counter()
    for value in recipe["ingredients"]:
        alias = value.get("alias") or value["name"]
        entry = {"ingredient": value["name"], "alias": alias, "state": "not queried", "compounds": []}
        if norm(alias) == norm(selected):
            try:
                record = client.pair(alias)
                entities = record["data"]
                direct = entities if isinstance(entities, dict) else {}
                entity = direct.get("data", direct.get("payload", direct))
                if isinstance(entity, dict):
                    molecule_list = entity.get("molecules")
                    # Only the primary returned entity's explicit molecules can describe it.
                    entity_alias = entity.get("entity_alias_readable", entity.get("alias", ""))
                    if isinstance(molecule_list, list) and norm(entity_alias) == norm(alias):
                        entry["compounds"] = compounds({"data": molecule_list})
                entry["state"] = "matched" if entry["compounds"] else "compound mapping unavailable"
                entry["provenance"] = metadata(record)
                entry["pairing"] = entities
                for compound in entry["compounds"]:
                    weights.update(lexical_profile(compound))
            except FoodoscopeError as error:
                entry.update(state="lookup unavailable", reason=str(error))
        results.append(entry)
    preference = Counter(norm(p) for p in preferences)
    matches = similarities(weights, preference) if weights and preference else {"cosine":None,"weightedJaccard":None}
    return {"ingredients":results,"features":dict(weights),"preferenceFit":matches}
