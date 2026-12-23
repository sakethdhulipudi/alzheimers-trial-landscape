#!/usr/bin/env python3
"""
resolve_names.py -- resolve clinical-trial intervention strings to ChEMBL molecules.

Written for an Alzheimer's trial-landscape analysis. The point is that the
mechanism classification is reproducible: re-run this against a newer ChEMBL
release and you get the table again, with the provenance of every row.

Design decision that matters: precision over recall. A wrong molecule attached
to a trial is worse than an unresolved one, because it is invisible downstream.
So a name is accepted only when
  1. it matches a ChEMBL synonym exactly, or
  2. it matches a preferred name exactly, or
  3. full-text search returns a hit whose OWN synonym list contains the query.
Anything else is returned as ambiguous or not_found and stays unresolved.

Usage:  python3 resolve_names.py names.txt out.csv
        (names.txt: one intervention string per line)

ChEMBL data is CC BY-SA 3.0. Be polite to the public API: PAUSE is deliberate.
"""
import sys, json, time, re, csv, urllib.request, urllib.parse, urllib.error

BASE  = "https://www.ebi.ac.uk/chembl/api/data"
UA    = "resolve_names.py (academic trial-landscape analysis; rate-limited)"
PAUSE = 0.34          # ~3 req/s ceiling

def _get(path, params, tries=4):
    url = f"{BASE}/{path}?" + urllib.parse.urlencode(params)
    for k in range(tries):
        try:
            rq = urllib.request.Request(url, headers={"Accept": "application/json",
                                                      "User-Agent": UA})
            with urllib.request.urlopen(rq, timeout=45) as r:
                time.sleep(PAUSE)
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and k < tries - 1:
                time.sleep(2 ** k); continue
            return {"__error__": f"HTTP {e.code}"}
        except Exception as e:
            if k < tries - 1:
                time.sleep(2 ** k); continue
            return {"__error__": f"{type(e).__name__}: {e}"}
    return {"__error__": "retries exhausted"}

def _synonyms(mol):
    s = {x.get("molecule_synonym", "").lower().strip()
         for x in (mol.get("molecule_synonyms") or [])}
    s.add((mol.get("pref_name") or "").lower().strip())
    return s

def _parent(mols):
    """Prefer the parent record, but note this can lose synonyms held only on a
    salt record -- e.g. a development code attached to the mesylate."""
    for m in mols:
        h = m.get("molecule_hierarchy") or {}
        if h.get("parent_chembl_id") == m.get("molecule_chembl_id"):
            return m
    return mols[0]

def _atc(mol):
    out = []
    for a in (mol.get("atc_classifications") or []):
        out.append(a if isinstance(a, str) else (a.get("level5") or ""))
    return [x for x in out if x]

def lookup(name):
    q = name.strip()
    if "/" in q:
        return {"status": "combination", "how": "slash in name", "parts": q.split("/")}
    for params, how in (
        ({"molecule_synonyms__molecule_synonym__iexact": q, "limit": 5}, "synonym_exact"),
        ({"pref_name__iexact": q, "limit": 5}, "pref_name_exact"),
    ):
        d = _get("molecule.json", params)
        if "__error__" in d:
            return {"status": "error", "how": how, "detail": d["__error__"]}
        if d.get("molecules"):
            return {"status": "ok", "how": how, "mol": _parent(d["molecules"])}
    d = _get("molecule/search.json", {"q": q, "limit": 10})
    if "__error__" in d:
        return {"status": "error", "how": "search", "detail": d["__error__"]}
    mols = d.get("molecules") or []
    keep = [m for m in mols if q.lower() in _synonyms(m)]
    if keep:
        return {"status": "ok", "how": "search_confirmed", "mol": _parent(keep)}
    if mols:
        return {"status": "ambiguous", "how": "search", "top": mols[0].get("pref_name")}
    return {"status": "not_found", "how": "search"}

def mechanisms(chembl_id):
    """Union of both filters -- NOT molecule_chembl_id alone.

    ChEMBL attaches a curated mechanism to whichever record is the dosed form.
    For salt-formulated drugs that is the salt, not the parent, so querying
    molecule_chembl_id alone silently returns nothing for memantine, donepezil,
    galantamine, sertraline, quetiapine and others -- i.e. exactly the
    well-known approved drugs a reader is most likely to spot-check.
    """
    seen, out = set(), []
    for key in ("molecule_chembl_id", "parent_molecule_chembl_id"):
        d = _get("mechanism.json", {key: chembl_id, "limit": 20})
        if "__error__" in d:
            continue
        for m in (d.get("mechanisms") or []):
            k = (m.get("mechanism_of_action"), m.get("action_type"))
            if k not in seen:
                seen.add(k); out.append(m)
    return out

FIELDS = ["query","status","how","chembl_id","canonical","mol_type","max_phase_chembl",
          "withdrawn","usan_stem","stem_meaning","atc","mechanism","mech_pmids","top_hit","detail"]

def resolve(name):
    r = lookup(name)
    m = r.get("mol") or {}
    cid = m.get("molecule_chembl_id")
    mech = mechanisms(cid) if cid else []
    return {
        "query": name, "status": r["status"], "how": r.get("how"), "chembl_id": cid,
        "canonical": m.get("pref_name"), "mol_type": m.get("molecule_type"),
        "max_phase_chembl": m.get("max_phase"), "withdrawn": m.get("withdrawn_flag"),
        # usan_stem_definition names a CHEMICAL SERIES, not a target: '-mantine' is
        # defined as "antivirals/antiparkinsonians (adamantane derivatives)", which is
        # not memantine's pharmacology. Never promote this field to a mechanism.
        "usan_stem": m.get("usan_stem"), "stem_meaning": m.get("usan_stem_definition"),
        "atc": "; ".join(_atc(m)) or None,
        "mechanism": "; ".join(sorted({x["mechanism_of_action"] for x in mech
                                       if x.get("mechanism_of_action")})) or None,
        "mech_pmids": "; ".join(sorted({str(rf.get("ref_id")) for x in mech
                                        for rf in (x.get("mechanism_refs") or [])
                                        if rf.get("ref_type") == "PubMed"})) or None,
        "top_hit": r.get("top"), "detail": r.get("detail"),
    }

def main(src, dst):
    names = [l.strip() for l in open(src) if l.strip()]
    with open(dst, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS); w.writeheader()
        for i, n in enumerate(names, 1):
            w.writerow(resolve(n)); fh.flush()
            if i % 10 == 0:
                print(f"  {i}/{len(names)}", file=sys.stderr, flush=True)
    print(f"wrote {dst} ({len(names)} names)", file=sys.stderr)

if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
