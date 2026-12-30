"""General reference values shown separately from Foodoscope data."""
NIH = "https://ods.od.nih.gov/factsheets/Pregnancy-HealthProfessional/"
DRI = "https://www.ncbi.nlm.nih.gov/books/NBK221374/"

REFERENCES = {
    "Protein": (71, "g", DRI),
    "Iron": (27, "mg", NIH),
    "Calcium": (1000, "mg", NIH),
    "Folate": (600, "µg DFE", NIH),
    "Vitamin B12": (2.6, "µg", NIH),
    "Vitamin D": (15, "µg", NIH),
    "Iodine": (220, "µg", NIH),
}

def maternal_reference():
    return [{"name": name, "target": value, "unit": unit, "source": source,
             "cohort": "Pregnancy, ages 19–50 (U.S. RDA)", "version": "2026-11-14"}
            for name, (value, unit, source) in REFERENCES.items()]

def graph(recipe):
    provenance = recipe["provenance"]
    def meta(unit, status):
        return {"source": provenance["source"], "fetchedAt": provenance["fetchedAt"], "unit":unit, "completeness":status}
    rid = "recipe:" + recipe["id"]
    nodes = [{"id":rid,"label":recipe["title"],"type":"recipe",**meta("", "reported")}]
    edges = []
    for index, ingredient in enumerate(recipe["ingredients"]):
        iid = f"{rid}:ingredient:{index}"
        info = meta(ingredient["unit"], "reported" if ingredient["quantity"] is not None else "quantity unavailable")
        nodes.append({"id":iid, "label":ingredient["name"],"type":"ingredient",**info})
        edges.append({"id":f"{iid}:contains","from":rid,"to":iid,"relation":"contains","value":ingredient["quantity"],**info})
    for name, nutrient in recipe["nutrition"].items():
        nid = f"{rid}:nutrient:{name}"
        info = meta(nutrient["unit"], nutrient["basis"])
        nodes.append({"id":nid,"label":name,"type":"nutrient",**info})
        edges.append({"id":f"{nid}:reports","from":rid,"to":nid,"relation":"reports","value":nutrient["value"],**info})
    return {"nodes":nodes,"edges":edges}
