from typing import Dict, Iterator, List, Set


from typing import Dict, Iterator, List, Set


def strongly_connected_components(edges: Dict[str, List[str]]) -> Iterator[Set[str]]:
    """
    Compute Strongly Connected Components of a directed graph.

    From https://code.activestate.com/recipes/578507/ From
    https://github.com/python/mypy/blob/master/mypy/build.py

    :param edges: Mapping of vertex-edges values
    """
    identified: Set[str] = set()
    stack: List[str] = []
    index: Dict[str, int] = {}
    lowlink: Dict[str, int] = {}
    on_stack: Set[str] = set()
    
    def strongconnect(node: str) -> Iterator[Set[str]]:
        nonlocal index, lowlink, stack, on_stack, identified
        index[node] = len(index)
        lowlink[node] = index[node]
        stack.append(node)
        on_stack.add(node)
        
        for neighbor in edges.get(node, []):
            if neighbor not in index:
                yield from strongconnect(neighbor)
                lowlink[node] = min(lowlink[node], lowlink[neighbor])
            elif neighbor in on_stack:
                lowlink[node] = min(lowlink[node], index[neighbor])
        
        if lowlink[node] == index[node]:
            component = set()
            while True:
                popped = stack.pop()
                on_stack.remove(popped)
                component.add(popped)
                identified.add(popped)
                if popped == node:
                    break
            yield component
    
    for node in edges:
        if node not in identified:
            yield from strongconnect(node)
