"""Prepare canonical corpora, audit overlap, and select blinded reannotation tasks.

Raw files are never modified. No pragmatic gold is inferred from another task.
Outputs are versioned manifests and JSONL/CSV data, not experimental results.
"""
from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".deps"))
import ast
from collections import Counter, defaultdict
import csv
import io
import json
import math
import inspect
import re
import zipfile

import numpy as np
import pandas as pd
from datasketch import MinHash, MinHashLSH
from rapidfuzz.fuzz import ratio

from data_common import *

DATA = ROOT / "data"
RAW = DATA / "raw"
TARGET = 12622
CALIBRATION = 300
LICENSES = {
    "uit_vsfc": "source_terms_not_explicit_private_research_only_pending_confirmation",
    "uit_vsmec": "source_terms_not_explicit_private_research_only_pending_confirmation",
    "aivivn": "competition_archive_terms_unverified_private_research_only",
    "vigoemotions": "author_nonprofit_research_no_redistribution_body_overrides_mit_tag",
    "vihsd": "author_research_only",
    "vihos": "author_hf_card_mit_underlying_text_rights_not_inferred",
    "vilexnorm": "CC-BY-NC-SA-4.0",
    "viisa": "author_terms_not_explicit_private_research_only",
}


def load_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def make_record(dataset, split, index, text, labels=None, original=None,
                source_file=None, source_id=None, original_split=None):
    text_safe, flags = clean_text(text)
    labs = {x: None for x in FIELDS}
    labs.update(labels or {})
    bad = [k for k, v in labs.items() if v is not None and
           (v not in (0, 1) if k in PRAG else v not in (POLARITIES if k == "polarity_intended" else EMOTIONS))]
    if bad:
        raise ValueError(f"Invalid source label {dataset}/{split}/{index}: {bad}")
    return {
        "example_id": f"{dataset}_{original_split or split}_{index:06d}",
        "dataset": dataset, "source_record_id": str(source_id if source_id is not None else index),
        "source_file": source_file, "original_split": original_split or split,
        "split": split, "text": text_safe, "text_sha256": text_digest(text_safe),
        "text_lexical_conservative": conservative_lexical_view(text_safe),
        "text_sha256_before_cleaning": text_digest(str(text)),
        "labels": labs, "label_mask": {k: v is not None for k, v in labs.items()},
        "original_labels": original or {}, "cleaning_flags": flags,
        "quality_status": "rejected" if set(flags) & {"empty_or_contact_only", "invalid_unicode"} else "machine_cleaned",
        "platform": "unknown", "thread_id": None, "author_id": None,
        "context_available": False,
        "privacy_review": "not_human_reviewed", "license_id": LICENSES[dataset],
        "preprocessing_version": VERSION,
    }


def parse_competition(path, prefix):
    text = path.read_text(encoding="utf-8-sig")
    matches = list(re.finditer(rf"(?m)^({prefix}_\d+)\s*$", text))
    result = []
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[m.end():end].strip()
        label = None
        if prefix == "train":
            lm = re.search(r"(?:\r?\n)([01])\s*$", body)
            if not lm:
                raise ValueError(f"Missing original AIVIVN label {m.group(1)}")
            label = int(lm.group(1))
            body = body[:lm.start()].strip()
        if body.startswith('"') and body.endswith('"'):
            body = body[1:-1]
        result.append((m.group(1), body, label))
    expected = 16087 if prefix == "train" else 10981
    assert len(result) == expected and len({x[0] for x in result}) == expected
    return result


def load_canonical():
    records = []
    def add(*args, **kwargs):
        records.append(make_record(*args, **kwargs))
    for split, folder in [("train", "train"), ("dev", "validation"), ("test", "test")]:
        p = RAW / f"uit_vsfc_parquet/default/{folder}/0000.parquet"
        for i, row in enumerate(pd.read_parquet(p).to_dict("records")):
            add("uit_vsfc", split, i, row["sentence"],
                {"polarity_intended": POLARITIES[int(row["sentiment"])]},
                {"sentiment_id": int(row["sentiment"]), "topic_id": int(row["topic"])}, str(p.relative_to(ROOT)))
    for split, filename in [("train", "train_nor_811.xlsx"), ("dev", "valid_nor_811.xlsx"), ("test", "test_nor_811.xlsx")]:
        p = RAW / "uit_vsmec_author_drive" / filename
        for i, row in enumerate(pd.read_excel(p).to_dict('records')):
            emotion = row["Emotion"].lower()
            assert emotion in EMOTIONS
            add("uit_vsmec", split, i, row["Sentence"], {"emotion": emotion},
                {"emotion": row["Emotion"]}, str(p.relative_to(ROOT)),int(row['Unnamed: 0']))
    for prefix in ["train", "test"]:
        p = RAW / f"aivivn/data/{prefix}.crash"
        for i, (sid, text, label) in enumerate(parse_competition(p, prefix)):
            safe, _ = clean_text(text)
            # Identical text has one deterministic split; official test remains unlabeled/protected.
            bucket = int(sha(dedup_key(safe))[:12], 16) % 10000
            split = ("train" if bucket < 8000 else "dev" if bucket < 9000 else "test") if prefix == "train" else "official_test_unlabeled"
            add("aivivn", split, i, text,
                {"polarity_intended": ["positive", "negative"][label]} if label is not None else {},
                {"competition_binary_label": label}, str(p.relative_to(ROOT)), sid, prefix)
    for split, name in [("train", "train.csv"), ("dev", "val.csv"), ("test", "test.csv")]:
        p = RAW / "vigoemotions_github/corpus" / name
        for i, row in enumerate(load_csv(p)):
            emotion_ids = ast.literal_eval(row["labels"])
            assert all(isinstance(x, int) and 0 <= x <= 27 for x in emotion_ids)
            add("vigoemotions", split, i, row["text"], {}, {"finegrained_emotion_ids": emotion_ids},
                str(p.relative_to(ROOT)), row["id"])
    p = RAW / "vihsd/data/vihsd.zip"
    with zipfile.ZipFile(p) as archive:
        for split in ["train", "dev", "test"]:
            member = f"vihsd/{split}.csv"
            rows = csv.DictReader(io.StringIO(archive.read(member).decode("utf-8-sig")))
            for i, row in enumerate(rows):
                lab = int(row["label_id"])
                assert lab in (0, 1, 2)
                add("vihsd", split, i, row["free_text"], {},
                    {"hate_id": lab, "hate_label": ["clean", "offensive", "hate"][lab]},
                    str(p.relative_to(ROOT)) + "::" + member)
    for split, rel in [("train", "train_span_extraction/train.csv"), ("dev", "train_span_extraction/dev.csv"), ("test", "test/test.csv")]:
        p = RAW / "vihos" / rel
        for i, row in enumerate(load_csv(p)):
            spans = ast.literal_eval(row["index_spans"])
            add("vihos", split, i, row["content"], {}, {"raw_character_spans": spans,
                "span_alignment": "raw_text_only_do_not_use_after_cleaning_without_realignment"},
                str(p.relative_to(ROOT)), row.get("Unnamed: 0", i))
    for split in ["train", "dev", "test"]:
        p = RAW / f"vilexnorm/data/{split}.csv"
        for i, row in enumerate(load_csv(p)):
            add("vilexnorm", split, i, row["original"], {}, {"normalized_target": clean_text(row["normalized"])[0]},
                str(p.relative_to(ROOT)), row.get("Unnamed: 0", i))
    p = RAW / "viisa/Implicit_Sentiment_VietNamese/Implicit_Sentiment.csv"
    for i, row in enumerate(load_csv(p)):
        lab = row["Sentiment"].lower().strip()
        assert lab in ("positive", "negative")
        add("viisa", "test", i, row["Text"], {"polarity_intended": lab},
            {"sentiment": row["Sentiment"], "scope": "implicit_polarity_dataset_not_binary_implicit_presence_gold"}, str(p.relative_to(ROOT)))
    return records


class UnionFind:
    def __init__(self, n): self.parent = list(range(n))
    def find(self, x):
        while x != self.parent[x]:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x
    def union(self, a, b):
        a, b = self.find(a), self.find(b)
        if a != b: self.parent[max(a, b)] = min(a, b)


def augment_clusters(groups,records,edges):
    path=DATA/'audit/confirmed_additional_near_pairs.jsonl'
    if not path.exists():return groups,edges
    uf=UnionFind(len(records));idx={r['example_id']:i for i,r in enumerate(records)}
    for members in groups:
        for r in members[1:]:uf.union(idx[members[0]['example_id']],idx[r['example_id']])
    existing={(e['left'],e['right'],e['method']) for e in edges}
    for e in read_jsonl(path):
        a,b=idx[e['left']],idx[e['right']]
        score=ratio(dedup_key(records[a]['text']),dedup_key(records[b]['text']))/100
        if score<e['minimum_similarity']:raise ValueError('Supplemental near-pair no longer matches source text')
        uf.union(a,b)
        if (e['left'],e['right'],e['method']) not in existing:
            edges.append(dict(left=e['left'],right=e['right'],method=e['method'],similarity=score))
    updated=defaultdict(list)
    for i,r in enumerate(records):updated[uf.find(i)].append(r)
    for members in updated.values():
        cid='cluster_'+sha('|'.join(sorted(r['example_id'] for r in members)))[:20]
        protected=any(r['split']!='train' for r in members)
        test=any(r['split'] in {'test','official_test_unlabeled'} for r in members)
        conflict=any(len({r['labels'][k] for r in members if r['labels'][k] is not None})>1 for k in FIELDS)
        for r in members:r.update(duplicate_cluster_id=cid,group_id=cid,cluster_has_protected_record=protected,cluster_has_test_record=test,cluster_label_conflict=conflict)
    write_jsonl(DATA/'audit/duplicate_edges.jsonl',edges)
    return list(updated.values()),edges


def cluster_records(records):
    """Exact canonical + candidate-retrieved near copies. Never claim exhaustive semantics."""
    cache_path = DATA / "audit/clusters_cache.json"
    cache_key = sha(VERSION + '|broad-leakage-group-v2|' + '|'.join(r['example_id'] + ':' + r['text_sha256'] + ':' + r['split'] for r in records))
    if cache_path.exists():
        cache = json.loads(cache_path.read_text(encoding='utf-8'))
        if cache.get('input_hash') == cache_key:
            groups = defaultdict(list)
            for r in records:
                cid = cache['assignments'][r['example_id']]
                r['dedup_key_sha256'] = sha(dedup_key(r['text']))
                r['duplicate_cluster_id'] = r['group_id'] = cid
                r['group_scope'] = 'text_duplicate_only_thread_author_metadata_unavailable'
                groups[cid].append(r)
            for members in groups.values():
                for r in members:
                    r['cluster_has_protected_record'] = any(x['split'] != 'train' for x in members)
                    r['cluster_has_test_record'] = any(x['split'] in {'test','official_test_unlabeled'} for x in members)
                    r['cluster_label_conflict'] = any(len({x['labels'][k] for x in members if x['labels'][k] is not None}) > 1 for k in FIELDS)
            print('CLUSTERS reused verified input cache', flush=True)
            return augment_clusters(list(groups.values()),records,list(read_jsonl(DATA/'audit/duplicate_edges.jsonl')))
    uf = UnionFind(len(records))
    exact, templates, edges = {}, {}, []
    representatives = []
    for i, r in enumerate(records):
        key = dedup_key(r["text"])
        r["dedup_key_sha256"] = sha(key)
        if key in exact:
            j = exact[key]; uf.union(i, j)
            edges.append({"left": records[j]["example_id"], "right": r["example_id"], "method": "exact_case_whitespace", "similarity": 1.0})
        else:
            exact[key] = i; representatives.append(i)
        template = leakage_template_key(r['text'])
        if template in templates:
            j = templates[template]; uf.union(i,j)
            if dedup_key(records[j]['text']) != key:
                edges.append({'left':records[j]['example_id'],'right':r['example_id'],
                              'method':'same_lexical_template_group_only','similarity':None})
        else: templates[template] = i
    print(f"EXACT unique={len(representatives)} records={len(records)}", flush=True)
    lsh = MinHashLSH(threshold=0.70, num_perm=64)
    sigs = {}
    for count, i in enumerate(representatives):
        key = dedup_key(records[i]["text"])
        # Short comments can be distinct pragmatic utterances; exact-only below 40 chars.
        if len(key) < 40:
            continue
        shingles = {key[k:k+5].encode("utf-8") for k in range(len(key)-4)}
        m = MinHash(num_perm=64, seed=SEED)
        m.update_batch(list(shingles))
        signature = cue_signature(records[i]["text"])
        for key_j in sorted(lsh.query(m), key=int):
            j = int(key_j)
            other = dedup_key(records[j]["text"])
            score = ratio(key, other) / 100
            if score >= 0.97:
                # Group near copies even when an emoji/negation flips the label. Never copy their labels.
                uf.union(i, j)
                edges.append({"left": records[j]["example_id"], "right": records[i]["example_id"],
                              "method": "minhash_5char_verified_rapidfuzz_group_only", "similarity": round(score, 5)})
        lsh.insert(str(i), m)
        sigs[i] = signature
        if count and count % 10000 == 0:
            print(f"NEAR processed={count}/{len(representatives)} edges={len(edges)}", flush=True)
    groups = defaultdict(list)
    for i, r in enumerate(records): groups[uf.find(i)].append(r)
    for members in groups.values():
        cid = "cluster_" + sha("|".join(sorted(x["example_id"] for x in members)))[:20]
        protected = any(x["split"] != "train" for x in members)
        for r in members:
            r["duplicate_cluster_id"] = cid
            r["group_id"] = cid
            r["group_scope"] = "text_duplicate_only_thread_author_metadata_unavailable"
            r["cluster_has_protected_record"] = protected
            r['cluster_has_test_record'] = any(x['split'] in {'test','official_test_unlabeled'} for x in members)
            r['cluster_label_conflict'] = any(len({x['labels'][k] for x in members if x['labels'][k] is not None}) > 1 for k in FIELDS)
    write_jsonl(DATA / "audit/duplicate_edges.jsonl", edges)
    write_json(cache_path, {'input_hash':cache_key,'method_version':'minhash64-char5-template-v2',
                           'assignments':{r['example_id']:r['duplicate_cluster_id'] for r in records}})
    return augment_clusters(list(groups.values()),records,edges)


def export_mirrors_and_resources():
    """Normalize downloaded alternatives, but never promote unverified labels to gold."""
    stats = {}
    for dataset, files, text_key in [
        ("viisa_hf_unverified", [(RAW/"viisa_hf"/f"{s}.csv", s) for s in ["train", "dev", "test"]], "text"),
        ("aivivn_hf_unverified", [(RAW/"aivivn_hf"/f"aivivn_{s}.csv", s) for s in ["train", "test"]], "discriptions"),
        ("visolex_resources", [(RAW/"visolex_resources/data"/f"{s}.csv", s) for s in ["train", "dev", "test", "unlabeled"]], "original"),
    ]:
        for p, split in files:
            if not p.exists():
                raise FileNotFoundError(p)
            def convert():
                for i, row in enumerate(load_csv(p)):
                    text, flags = clean_text(row[text_key])
                    yield {"example_id": f"{dataset}_{split}_{i:06d}", "dataset": dataset, "original_split": split,
                           "text": text, "text_sha256": text_digest(text), "cleaning_flags": flags,
                           "original_labels": {k: v for k, v in row.items() if k not in {text_key, "Unnamed: 0"}},
                           "labels": {k: None for k in FIELDS}, "training_allowed": False,
                           "status": "resource_only_not_pragmatic_gold" if dataset == "visolex_resources" else "quarantined_provenance_mismatch",
                           "source_file": str(p.relative_to(ROOT)), "preprocessing_version": VERSION}
            rows = list(convert())
            write_jsonl(DATA/f"normalized/{dataset}/{split}.jsonl", rows)
            stats[f"{dataset}/{split}"] = len(rows)
    return stats


def compare_mirrors(records):
    by_dataset = defaultdict(set)
    for r in records: by_dataset[r["dataset"]].add(dedup_key(r["text"]))
    out = {}
    original_check={}
    for split,filename in [('train','train.json'),('dev','valid.json'),('test','test.json')]:
        mirror=json.loads((RAW/'uit_vsmec'/filename).read_text(encoding='utf-8'))
        canon=[r for r in records if r['dataset']=='uit_vsmec' and r['split']==split]
        if len(mirror)!=len(canon):raise ValueError('VSMEC mirror count differs from author files')
        text_bad=sum(clean_text(m['Sentence'])[0]!=c['text'] for m,c in zip(mirror,canon))
        label_bad=sum(m['Emotion'].lower()!=c['labels']['emotion'] for m,c in zip(mirror,canon))
        original_check[split]={'author_rows':len(canon),'mirror_rows':len(mirror),'text_mismatches':text_bad,'emotion_mismatches':label_bad}
        if text_bad or label_bad:raise ValueError('VSMEC mirror disagrees with author originals')
    out['uit_vsmec_author_vs_tridm_all_rows']=original_check
    for mirror, path, key, canonical in [
        ("uit_vsmec_secondary", RAW/"uit_vsmec_crosscheck/VSMEC.csv", "comment", "uit_vsmec"),
        ("vilexnorm_secondary", RAW/"vilexnorm_hf/ViLexNorm.csv", "original", "vilexnorm"),
    ]:
        rows = load_csv(path)
        if key not in rows[0]:
            possible = [k for k in ["sentence", "Sentence", "text", "original", "comment"] if k in rows[0]]
            if not possible: raise ValueError(f"Unknown mirror schema {mirror}: {list(rows[0])}")
            key = possible[0]
        keys = {dedup_key(clean_text(x[key])[0]) for x in rows}
        out[mirror] = {"raw_rows": len(rows), "unique_texts": len(keys),
                       "text_intersection_with_canonical": len(keys & by_dataset[canonical]),
                       "mirror_only_unique_texts": len(keys - by_dataset[canonical]),
                       "canonical_only_unique_texts": len(by_dataset[canonical] - keys),
                       "text_match_does_not_verify_label_mapping": True}
    write_json(DATA / "audit/mirror_comparison.json", out)
    return out


def choose_candidates(groups):
    eligible = []
    blocked, excluded = Counter(), []
    for members in groups:
        good = [r for r in members if r["dataset"] in {"vigoemotions", "uit_vsmec"} and r["split"] == "train" and r["quality_status"] != "rejected"]
        if not good: continue
        reason = None
        if any(r["split"] != "train" for r in members):
            reason = "overlaps_any_official_or_internal_holdout"
        # Conflicting source labels are not guessed away. Humans can review them separately.
        # Source label conflicts do not remove hard cases from HUMAN reannotation.
        # They are quarantined from source-supervised auxiliary training below.
        if reason:
            blocked[reason] += len(good)
            excluded.extend({"example_id": r["example_id"], "reason": reason, "duplicate_cluster_id": r["duplicate_cluster_id"]} for r in good)
            continue
        # Prefer original VSMEC provenance when exactly shared. Neither original labels nor models select candidates.
        representative = sorted(good, key=lambda r: (r["dataset"] != "uit_vsmec", r["example_id"]))[0]
        eligible.append(representative)
    eligible.sort(key=lambda r: sha(f"{SEED}|selection|{r['duplicate_cluster_id']}"))
    if len(eligible) < TARGET + CALIBRATION:
        raise RuntimeError(f"Only {len(eligible)} clean eligible clusters; need {TARGET + CALIBRATION}. Do not pad with duplicates or unverified mirrors.")
    selected = eligible[:TARGET]
    calibration = eligible[TARGET:TARGET+CALIBRATION]
    reserve = eligible[TARGET+CALIBRATION:]
    def export(items, role):
        out = []
        for r in items:
            item = dict(r)
            item["source_example_id"] = item["example_id"]
            item["example_id"] = "vps_" + sha(r["duplicate_cluster_id"])[:16]
            item["source_labels_hidden_from_annotators"] = True
            item["source_labels_for_audit_only"] = item.pop("labels")
            item["labels"] = {k: None for k in FIELDS}
            item["label_mask"] = {k: False for k in FIELDS}
            item["split"] = "unassigned_until_human_gold_freeze"
            item["role"] = role
            item["annotation_status"] = "awaiting_independent_A_B"
            out.append(item)
        return out
    selected, calibration, reserve = export(selected,"main_reannotation"), export(calibration,"calibration_excluded_from_main"), export(reserve,"replacement_reserve")
    write_jsonl(DATA / "candidates/main_12622.jsonl", selected)
    write_jsonl(DATA / "candidates/calibration_300.jsonl", calibration)
    write_jsonl(DATA / "candidates/reserve.jsonl", reserve)
    write_jsonl(DATA / "audit/candidate_exclusions.jsonl", excluded)
    return selected, calibration, reserve, {"eligible_clusters": len(eligible), "selected": len(selected),
            "calibration": len(calibration), "reserve": len(reserve), "blocked": dict(blocked),
            "source_distribution": dict(Counter(x["dataset"] for x in selected))}


def main():
    records = load_canonical()
    print(f"CANONICAL {len(records)}", flush=True)
    groups, edges = cluster_records(records)
    selected, calibration, reserve, selection = choose_candidates(groups)
    # Remove ALL benchmark candidates and calibration clusters from auxiliary training, not just future test.
    reserved_clusters = {x["duplicate_cluster_id"] for x in selected + calibration}
    qc_reasons = Counter()
    by_file, clean_by_file = defaultdict(list), defaultdict(list)
    duplicate_winners = {}
    for r in sorted(records, key=lambda r: (r["dataset"], r["split"], r["example_id"])):
        by_file[(r["dataset"], r["split"])].append(r)
        reason = None
        if r["quality_status"] == "rejected": reason = "invalid_or_empty_text"
        elif r['cluster_label_conflict']: reason = 'conflicting_source_labels_quarantined'
        elif r["split"] == "train" and r["cluster_has_protected_record"]: reason = "cluster_intersects_holdout"
        elif r['split'] == 'dev' and r['cluster_has_test_record']: reason = 'dev_cluster_intersects_test'
        elif r["split"] == "train" and r["duplicate_cluster_id"] in reserved_clusters: reason = "reserved_for_main_or_calibration_annotation"
        key = (r["dataset"], r["split"], r["duplicate_cluster_id"])
        if reason is None and key in duplicate_winners: reason = "duplicate_within_dataset_split"
        if reason is None:
            duplicate_winners[key] = r["example_id"]
            clean_by_file[(r["dataset"], r["split"])].append(r)
        else:
            r["excluded_from_clean_reason"] = reason
            qc_reasons[f"{r['dataset']}:{reason}"] += 1
    counts = {}
    for key, items in by_file.items():
        ds, split = key
        write_jsonl(DATA / f"normalized/{ds}/{split}.jsonl", items)
        write_jsonl(DATA / f"clean/{ds}/{split}.jsonl", clean_by_file[key])
        counts[f"{ds}/{split}"] = {"normalized_rows": len(items), "clean_rows": len(clean_by_file[key]),
                                    "label_counts": {field: dict(Counter(str(x['labels'][field]) for x in items if x['labels'][field] is not None)) for field in FIELDS}}
    mirror_check = compare_mirrors(records)
    additional = export_mirrors_and_resources()
    write_json(DATA/"audit/data_quality.json", {"preprocessing_version": VERSION, "canonical_rows": len(records),
        "datasets": counts, "additional_normalized": additional, "candidate_selection": selection,
        "exclusion_counts": dict(qc_reasons), "duplicate_edges": len(edges),
        "cleaning_flags": dict(Counter(flag for r in records for flag in r['cleaning_flags'])),
        "near_duplicate_policy": {"method": "lexical template grouping + MinHash 64 permutations char5 threshold .70 candidate retrieval, RapidFuzz >=.97; grouping does not imply same gold", "exhaustive": False,
                                  "short_comments": "exact_only_below_40_chars", "thread_author_metadata": "not_available_not_fabricated"},
        "gold_pragmatic_labels_created": 0, "human_privacy_review_pending": True,
        "paper_target_splits": {"train":8412,"dev":2104,"test":2106}, "actual_main_splits": "not_created_until_annotation"})
    # Coordinator audit, no source gold in blind A/B sheets.
    write_jsonl(DATA / "audit/canonical_index.jsonl", ({k:r[k] for k in ["example_id","dataset","original_split","split","duplicate_cluster_id","dedup_key_sha256","text_sha256","source_file","source_record_id","quality_status"]} for r in records))
    print("SELECTION", selection, flush=True)
    print("QUALITY", dict(qc_reasons), flush=True)


if __name__ == "__main__":
    main()
