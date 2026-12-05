#!/usr/bin/env python3
"""Build a staged catalog from a single Tachyon commit."""
import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
from datetime import datetime, timezone
from hashlib import sha256
from ipaddress import ip_network, collapse_addresses, summarize_address_range, IPv4Address, IPv6Address
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
REPO = "https://github.com/Dushnilin/tachyon-lists"
POLICY = json.loads((ROOT / "policy.json").read_text())
CORE = ("domain", "domain_suffix", "domain_regex", "domain_keyword", "ip_cidr")
HOST = re.compile(r"[a-z0-9_](?:[a-z0-9_-]{0,61}[a-z0-9_])?(?:\.[a-z0-9_](?:[a-z0-9_-]{0,61}[a-z0-9_])?)*")


def launch(*args):
    return subprocess.check_output(args, text=True).strip()


def read(path):
    return json.loads(path.read_text())


def write(path, obj, compact=False):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=None if compact else 2,
                               separators=(",", ":") if compact else None) + "\n")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def normalize(kind, value):
    if not isinstance(value, str) or not value or any(c in value for c in "\r\n\x00"):
        raise ValueError(f"Invalid {kind}: {value!r}")
    if kind == "ip_cidr":
        return str(ip_network(value, strict=True))
    if kind in ("domain", "domain_suffix"):
        leading = "." if kind == "domain_suffix" and value.startswith(".") else ""
        value = value.removeprefix(leading).removesuffix(".").lower().encode("idna").decode()
        if not HOST.fullmatch(value) or len(value) > 253:
            raise ValueError(f"Invalid domain: {value!r}")
        return leading + value
    return value


def parse_source(document):
    if document.get("version") not in (2, 3, 4) or not document.get("rules"):
        raise ValueError("Unsupported or empty upstream rule set")
    rows = []
    for rule in document["rules"]:
        if not rule or any(k not in CORE for k in rule):
            raise ValueError(f"Unsupported upstream rule shape: {list(rule)}")
        for kind, values in rule.items():
            if not isinstance(values, list) or not values:
                raise ValueError(f"Invalid array: {kind}")
            rows.extend((kind, normalize(kind, v)) for v in values)
    return rows


def counts(rows):
    return dict(sorted(Counter(k for k, _ in rows).items()))


def parents(host):
    labels = host.split(".")
    for n in range(len(labels)):
        yield ".".join(labels[n:])


def excluded_by(kind, value, denies):
    if kind == "domain_regex":
        return []
    host = value.lstrip(".")
    matches = []
    for parent in parents(host):
        if parent in denies:
            matches.append(parent)
        if (parent != host or value.startswith(".")) and "." + parent in denies:
            matches.append("." + parent)
    return matches


def domain_output(origins, denies, blocked_roots, deny_exact=None):
    deny_exact = deny_exact or {}
    accepted = {}
    skipped = {}
    for (kind, value), sources in sorted(origins.items()):
        if kind == "domain_keyword":
            reason = "unbounded substring; covered roots and explicit hosts retained"
        elif kind == "domain_suffix" and value.lstrip(".") in blocked_roots:
            reason = "shared platform root; specific descendants retained"
        elif kind == "domain" and value in deny_exact:
            reason = "matched exact exclusion"
        elif found := excluded_by(kind, value, denies):
            reason = "covered by direct suffix: " + ", ".join(found)
        else:
            accepted[kind, value] = sources
            continue
        skipped[f"{kind}:{value}"] = {"sources": sorted(sources), "reason": reason}
    # Preserve the rest of any accepted parent rule and cut out only intersecting direct roots.
    suffixes = {v.lstrip(".") for k, v in accepted if k == "domain_suffix"}
    masks = sorted(v for v in denies if any(t in suffixes for t in parents(v.lstrip(".")))
                   or any(k == "domain_regex" for k, _ in accepted))
    return accepted, masks, skipped


def ranges(networks, version):
    return [(int(n.network_address), int(n.broadcast_address)) for n in
            collapse_addresses(n for n in networks if n.version == version)]


def subtract(base, masks):
    """Subtract sorted disjoint integer ranges."""
    result = []
    j = 0
    for lo, hi in base:
        while j < len(masks) and masks[j][1] < lo:
            j += 1
        while j < len(masks) and masks[j][0] <= hi:
            start, stop = masks[j]
            if lo < start:
                result.append((lo, start - 1))
            if hi <= stop:
                lo = hi + 1
                break
            lo = max(lo, stop + 1)
            j += 1
        if lo <= hi:
            result.append((lo, hi))
    return result


def ip_output(origins, denied):
    networks = {ip_network(v): s for (_, v), s in origins.items()}
    accepted = {}
    removed = {}
    for version, address in ((4, IPv4Address), (6, IPv6Address)):
        # Keep each original network's attribution when an output CIDR combines entries.
        items = sorted((int(n.network_address), int(n.broadcast_address), n)
                       for n in networks if n.version == version)
        starts = [a for a, _, _ in items]
        prefix_max = []
        for _, b, _ in items:
            prefix_max.append(max(prefix_max[-1] if prefix_max else -1, b))
        union = ranges(networks, version)
        blocked = ranges(denied, version)
        remaining = subtract(union, blocked)
        for spans, target in [(remaining, accepted), (subtract(union, remaining), removed)]:
            for lo, hi in spans:
                for n in summarize_address_range(address(lo), address(hi)):
                    a, b = int(n.network_address), int(n.broadcast_address)
                    first, last = bisect_right(prefix_max, a - 1), bisect_right(starts, b)
                    target["ip_cidr", str(n)] = {
                        str(src): sorted(networks[src])
                        for x, y, src in items[first:last] if x <= b and a <= y
                    }
    return accepted, removed


def headless(rows, masks, exact_masks=()):
    groups = defaultdict(list)
    for kind, val in sorted(rows):
        groups[kind].append(val)
    rule = dict(groups)
    if masks or exact_masks:
        exclusion = {"invert": True}
        if masks:
            exclusion["domain_suffix"] = masks
        if exact_masks:
            exclusion["domain"] = list(exact_masks)
        rule = {"type": "logical", "mode": "and", "rules": [rule, exclusion]}
    return {"version": 3, "rules": [rule]}


def canonical_rule(obj):
    if isinstance(obj, dict):
        result = {k: canonical_rule([v] if k in CORE and isinstance(v, str) else v)
                  for k, v in obj.items()}
        # The binary matcher folds an exact host into a same-name suffix.
        if "domain" in result and "domain_suffix" in result:
            result["domain"] = sorted(set(result["domain"]) - set(result["domain_suffix"]))
            if not result["domain"]:
                del result["domain"]
        return result
    if isinstance(obj, list):
        if all(isinstance(v, str) for v in obj):
            return sorted(obj)
        return [canonical_rule(v) for v in obj]
    return obj


def guard(label, new, old=None, minimum=1):
    if not minimum <= new <= 150000:
        raise ValueError(f"{label}: {new} outside [{minimum}, 150000]")
    if old is not None and not 0.70 * old <= new <= 1.30 * old:
        raise ValueError(f"{label}: anomaly {old} -> {new} (limit 30%)")


def ips(rows):
    return {ip_network(v) for k, v in rows if k == "ip_cidr"}


def domain_overlap(outputs):
    matrix = {}
    for a, rows in outputs.items():
        domains = [(k, v) for k, v in rows if k in ("domain", "domain_suffix")]
        if not domains:
            continue
        matrix[a] = {}
        for b, other in outputs.items():
            suffixes = {v for k, v in other if k == "domain_suffix"}
            exact = {v for k, v in other if k == "domain"}
            if suffixes or exact:
                matrix[a][b] = sum(k == "domain" and v in exact or bool(excluded_by(k, v, suffixes))
                                   for k, v in domains)
    return matrix


def build(args, target):
    repo = args.upstream.resolve()
    rev = launch("git", "-C", str(repo), "rev-parse", "HEAD")
    previous = args.previous
    old = read(previous / "manifest.json") if previous and (previous / "manifest.json").exists() else {}
    cat = read(repo / "release/catalog.json")
    entries = {a["id"]: a for a in cat["lists"]}
    sources = {}
    upstream = {}
    domain_sources = list(dict.fromkeys(POLICY["regional"] +
                          [name for group in POLICY["service_groups"].values() for name in group]))
    needed = set(domain_sources + POLICY["ip_sources"] + POLICY["regional_direct"]
                 + POLICY["shared_ip"] + POLICY["domain_exclusion_sources"]
                 + POLICY["ip_exclusion_sources"])
    for name in sorted(needed):
        entry = entries[name]
        path = f"release/json/{name}.json"
        if entry["files"]["json"] != path:
            raise ValueError(f"{name}: unexpected path")
        if entry["recommended_action"] != ("direct" if name in POLICY["regional_direct"] else "proxy"):
            raise ValueError(f"{name}: upstream changed intended action")
        rows = parse_source(read(repo / path))
        files = {"json": {"url": f"{REPO}/blob/{rev}/{path}", "sha256": digest(repo / path)}}
        if entry["counts"].get("ipv4_cidr", 0) + entry["counts"].get("ipv6_cidr", 0):
            subnet_path = f"release/subnets/{name}.lst"
            if entry["files"]["subnets"] != subnet_path:
                raise ValueError(f"{name}: unexpected subnet path")
            subnet_rows = [("ip_cidr", normalize("ip_cidr", line.strip()))
                           for line in (repo / subnet_path).read_text().splitlines()
                           if line.strip() and not line.lstrip().startswith("#")]
            json_ips = [row for row in rows if row[0] == "ip_cidr"]
            if json_ips and set(json_ips) != set(subnet_rows):
                raise ValueError(f"{name}: JSON and subnet file disagree")
            rows = [row for row in rows if row[0] != "ip_cidr"] + subnet_rows
            files["subnets"] = {"url": f"{REPO}/blob/{rev}/{subnet_path}", "sha256": digest(repo / subnet_path)}
        ct = Counter("ipv6_cidr" if ":" in v else "ipv4_cidr" for k, v in rows if k == "ip_cidr")
        ct.update(k for k, _ in rows if k != "ip_cidr")
        if ct != Counter({k: n for k, n in entry["counts"].items() if n}):
            raise ValueError(f"{name}: catalog counts mismatch {dict(ct)} / {entry['counts']}")
        for kind, n in counts(rows).items():
            guard(f"{name}.{kind}", n, old.get("sources", {}).get(name, {}).get("counts", {}).get(kind))
        for kind, n in old.get("sources", {}).get(name, {}).get("counts", {}).items():
            guard(f"{name}.{kind}", counts(rows).get(kind, 0), n)
        guard(name, len(rows), old.get("sources", {}).get(name, {}).get("total"), POLICY["min_counts"].get(name, 1))
        origins = {f"{k}:{v}" for k, v in rows}
        sources[name] = {"files": files,
                         "counts": counts(rows), "total": len(rows), "unique": len(origins)}
        upstream[name] = rows

    def collect(names, kind):
        rules = defaultdict(set)
        for name in names:
            for k, v in upstream[name]:
                if (k == "ip_cidr") == (kind == "ip"):
                    rules[k, v].add(name)
        return rules

    direct = collect(POLICY["regional_direct"] + POLICY["domain_exclusion_sources"], "domain")
    for name, values in POLICY["explicit_direct"].items():
        for value in values:
            direct["domain_suffix", value].add(f"policy:{name}")
    # Play's source contains Googlevideo regex used for media. Exclude explicit Play
    # names and download domains while retaining the YouTube video CDN.
    denies = {v: sorted(s) for (k, v), s in direct.items() if k == "domain_suffix"}
    exact_denies = {v: sorted(s) for (k, v), s in direct.items() if k == "domain"}
    ip_mask_sources = POLICY["shared_ip"] + POLICY["ip_exclusion_sources"] + POLICY["regional_direct"]
    ip_masks = set().union(*(ips(upstream[n]) for n in ip_mask_sources))
    outputs = {}
    manifest_lists = {}
    provenance = {}
    diff = {}
    catalog = {"version": cat["generated_at"], "generated_at": cat["generated_at"],
               "base_url": args.base_url.rstrip("/"), "domain_lists": [], "categories": []}

    def add(name, title, kind, origins, rows, masks, skipped, components, exact_masks=None):
        exact_masks = exact_masks or []
        group = "Russia Smart Routing"
        guard(name, len(rows), old.get("lists", {}).get(name, {}).get("total"))
        outputs[name] = set(rows)
        source = headless(rows, masks, exact_masks)
        rules_path = target / f"{name}.json"
        write(rules_path, source)
        binary = target / f"{name}.srs"
        launch(args.sing_box, "rule-set", "compile", "--output", str(binary), str(rules_path))
        if binary.read_bytes()[:4] != b"SRS\x03":
            raise ValueError(f"{name}: unexpected binary signature/version")
        decoded = target / ".decoded.json"
        launch(args.sing_box, "rule-set", "decompile", "--output", str(decoded), str(binary))
        if canonical_rule(read(decoded)) != canonical_rule(source):
            raise ValueError(f"{name}: binary differs after decompilation")
        decoded.unlink()
        # Use typed lines; a negative mask is visible and deliberately not a raw router import.
        lines = ({f"{k}:{v}" for k, v in rows} | {f"exclude_domain_suffix:{v}" for v in masks}
                 | {f"exclude_domain:{v}" for v in exact_masks})
        (target / f"{name}.lst").write_text("\n".join(sorted(lines)) + "\n")
        exported = [binary, target / f"{name}.lst", rules_path]
        if kind == "ip":
            # Forkozz treats external SRS categories as both domain and subnet sets.
            # Raw IPv4 CIDRs are rejected by the domain parser and read by the subnet parser.
            router_file = target / f"{name}_ipv4.lst"
            ipv4 = sorted(v for _, v in rows if ip_network(v).version == 4)
            guard(f"{name} IPv4", len(ipv4))
            router_file.write_text("\n".join(ipv4) + "\n")
            exported.append(router_file)
        else:
            router_file = binary
        prior = previous / f"{name}.lst" if previous else None
        before = set(prior.read_text().splitlines()) if prior and prior.exists() else set()
        added, removed = lines - before, before - lines
        if before and max(len(added), len(removed)) > max(10, len(before) * 0.25):
            raise ValueError(f"{name}: anomalous churn (+{len(added)}, -{len(removed)})")
        diff[name] = {"added": sorted(added), "removed": sorted(removed)}
        provenance[name] = {
            "entries": {f"{k}:{v}": sorted(s) if isinstance(s, set) else s for (k, v), s in sorted(rows.items())},
            "excluded": skipped,
            "negative_masks": {f"domain_suffix:{v}": denies[v] for v in masks} |
                              {f"domain:{v}": exact_denies[v] for v in exact_masks},
        }
        manifest_lists[name] = {
            "title": title, "group": group, "sources": components,
            "input_counts": counts([row for row, src in origins.items() for _ in src]),
            "input_unique": len(origins), "total": len(rows), "counts": counts(rows),
            "negative_masks": len(masks) + len(exact_masks), "excluded": len(skipped),
            "examples": sorted(f"{k}:{v}" for k, v in rows)[:5],
            "files": {("router_ipv4" if p.name.endswith("_ipv4.lst") else p.suffix[1:]):
                      {"path": p.name, "sha256": digest(p), "bytes": p.stat().st_size}
                      for p in exported}
        }
        bucket = "domain_lists" if kind == "domain" else "categories"
        catalog[bucket].append({"id": f"rsr_{name}", "name_ru": title, "source": "russia-smart-routing",
                                "source_name": group, "format": router_file.suffix[1:],
                                "kind": "domains" if kind == "domain" else "subnets",
                                "file": router_file.name, "url": f"{catalog['base_url']}/{router_file.name}"})

    origins = collect(domain_sources, "domain")
    for name, entries_by_type in POLICY["local"].items():
        for kind, values in entries_by_type.items():
            for value in values:
                origins[kind, normalize(kind, value)].add(f"local:{name}")
    rows, masks, skipped = domain_output(origins, denies, set(POLICY["shared_domain_roots"]), exact_denies)
    add("universal", "Russia Smart Routing", "domain", origins, rows, masks, skipped,
        domain_sources + [f"local:{name}" for name in POLICY["local"]], sorted(exact_denies))

    components = POLICY["ip_sources"]
    origins = collect(components, "ip")
    for name, values in POLICY["local_ip"].items():
        for value in values:
            origins["ip_cidr", normalize("ip_cidr", value)].add(f"local:{name}")
    rows, removed = ip_output(origins, ip_masks)
    if any(not net.is_global or net.is_multicast or net.prefixlen < (12 if net.version == 4 else 28)
           for net in ips(rows)):
        raise ValueError("service_ip: suspicious broad IP prefix")
    add("service_ip", "Service IP", "ip", origins, rows, [],
        {f"{k}:{v}": {"inputs": src, "reason": "overlap with excluded ranges"}
         for (k, v), src in sorted(removed.items())}, components + [f"local:{name}" for name in POLICY["local_ip"]])
    catalog["domain_lists"][0]["same_as_ip"] = [catalog["categories"][0]["id"]]

    manifest = {"schema": 1, "built_at": datetime.now(timezone.utc).isoformat(),
                "upstream_commit": rev, "upstream_generated_at": cat["generated_at"],
                "compiler": launch(args.sing_box, "version").splitlines()[0],
                "sources": sources, "local_sources": POLICY["local_sources"], "lists": manifest_lists,
                "service_groups": POLICY["service_groups"], "catalog_tiles": 1,
                "local_ip_snapshot": POLICY["local_ip_snapshot"],
                "policy_file": "policy.json",
                "list_exact_overlap": {a: {b: len(outputs[a] & outputs[b]) for b in outputs} for a in outputs},
                "positive_domain_coverage_ignoring_masks_and_regex": domain_overlap(outputs),
                "regional_exact_overlap": {a: {b: len(set(upstream[a]) & set(upstream[b]))
                                                for b in POLICY["regional"]} for a in POLICY["regional"]},
                "regional_domain_comparison": regional_comparison(upstream)}
    for name in old.get("lists", {}).keys() - outputs.keys():
        diff[name] = {"added": [], "removed": (previous / f"{name}.lst").read_text().splitlines()}
    write(target / "lists.json", catalog)
    write(target / "manifest.json", manifest)
    write(target / "provenance.json", {"schema": 2, "lists": provenance,
                                       "direct_domain_suffixes": denies, "direct_exact_domains": exact_denies,
                                       "ip_mask_sources": ip_mask_sources,
                                       "ip_mask_input": {n: sorted(str(ip) for ip in ips(upstream[n]))
                                                         for n in ip_mask_sources}}, compact=True)
    write(target / "diff.json", {"schema": 1, "previous_upstream_commit": old.get("upstream_commit"),
                                 "current_upstream_commit": rev, "lists": diff}, compact=True)


def regional_comparison(upstream):
    regional = {name: {(k, v) for k, v in upstream[name] if k in ("domain", "domain_suffix")}
                for name in POLICY["regional"]}
    base = regional["russia_inside"]
    small = regional["block"] | regional["geoblock"]
    return {"counts": {n: len(r) for n, r in regional.items()},
            "block_geoblock_union": len(small), "block_geoblock_overlap": len(regional["block"] & regional["geoblock"]),
            "block_geoblock_outside_russia_inside": len(small - base),
            "outside_russia_inside": {name: sorted(f"{k}:{v}" for k, v in rules - base)
                                      for name, rules in regional.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True, help="new directory to stage results")
    parser.add_argument("--previous", type=Path)
    parser.add_argument("--base-url", required=True, help="HTTPS directory serving lists.json and its sibling files")
    parser.add_argument("--sing-box", default="sing-box")
    args = parser.parse_args()
    url = urlsplit(args.base_url)
    if url.scheme != "https" or not url.hostname or url.query or url.fragment or url.username:
        parser.error("--base-url must be a plain HTTPS directory URL")
    if args.out.exists():
        parser.error("--out already exists")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".rsr-", dir=args.out.parent) as temp:
        candidate = Path(temp) / "candidate"
        candidate.mkdir()
        build(args, candidate)
        candidate.rename(args.out)


if __name__ == "__main__":
    main()
