"""Trace changes in a declared handoff dependency graph."""
from collections import deque
from heapq import heapify, heappop, heappush

from checks import array, digest, identifier, record, string


def read_graph(data):
    record(data, ("nodes",))
    nodes = {}
    dependencies = {}
    children = {}
    for node in array(data["nodes"], "nodes", 1, 256):
        record(node, ("id", "kind", "depends_on", "before", "after"))
        key = identifier(node["id"])
        if key in nodes:
            raise ValueError("duplicate node id")
        if node["kind"] not in ("evidence", "assumption", "decision", "task"):
            raise ValueError("invalid node kind")
        deps = [identifier(dep) for dep in array(node["depends_on"], "depends_on", 0, 64)]
        if len(set(deps)) != len(deps):
            raise ValueError("duplicate dependency")
        for version in ("before", "after"):
            string(node[version], version, 32768)
        nodes[key] = node
        dependencies[key] = deps
        children[key] = []
    for key, deps in dependencies.items():
        for dep in deps:
            if dep not in nodes:
                raise ValueError(f"{key} refers to unknown dependency {dep}")
            children[dep].append(key)
    for child_list in children.values():
        child_list.sort()
    return nodes, dependencies, children


def topological_order(dependencies, children):
    counts = {key: len(deps) for key, deps in dependencies.items()}
    ready = [key for key, count in counts.items() if not count]
    heapify(ready)
    order = []
    while ready:
        key = heappop(ready)
        order.append(key)
        for child in children[key]:
            counts[child] -= 1
            if not counts[child]:
                heappush(ready, child)
    if len(order) != len(counts):
        raise ValueError("dependency graph contains a cycle")
    return order


def shortest_tree(seed, children):
    """One shortest witness per reachable node, with lexical tie breaking."""
    parents = {seed: None}
    queue = deque([seed])
    while queue:
        node = queue.popleft()
        for child in children[node]:
            if child not in parents:
                parents[child] = node
                queue.append(child)
    return parents


def analyze(data):
    """Trace changed handoff entries to dependent work and return a review order."""
    nodes, dependencies, children = read_graph(data)
    order = topological_order(dependencies, children)
    changed = sorted(key for key, node in nodes.items() if node["before"] != node["after"])
    witnesses = {seed: shortest_tree(seed, children) for seed in changed}
    results = []
    review = []
    for key in order:
        node = nodes[key]
        reachable = [seed for seed in changed if key in witnesses[seed] and seed != key]
        if key in witnesses:
            state = "changed"
        elif reachable:
            state = "review"
        else:
            state = "unchanged"
        if state != "unchanged":
            review.append(key)
        results.append({"id": key, "kind": node["kind"], "status": state,
                        "upstream_changes": reachable, "before_sha256": digest(node["before"]),
                        "after_sha256": digest(node["after"])})
    return {"format_version": 1, "nodes": results, "review_order": review,
            "witness_parents": witnesses}
