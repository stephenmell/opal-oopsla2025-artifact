from env import *

K = TypeVar("K")
V = TypeVar("V")
DirectedGraphNodeMut = Tuple[
    MutableSet[K],
    MutableSet[K],
    V,
]

DirectedGraph = Dict[K, DirectedGraphNodeMut[K, V]]

def copy_directed_graph(graph : DirectedGraph[K, V]) -> DirectedGraph[K, V]:
    return {
        k : (set(v[0]), set(v[1]), v[2])
        for k, v in graph.items()
    }

def topological_sort_process_node(
    handle_node : Callable[[V], None],
    mut_graph : DirectedGraph[K, V],
    node_id : K,
):
    assert not mut_graph[node_id][0]
    for node2_id in set(mut_graph[node_id][1]):
        # print(node_id, "->", node2_id)
        mut_graph[node2_id][0].remove(node_id)
        mut_graph[node_id][1].remove(node2_id)
        if not mut_graph[node2_id][0]:
            handle_node(mut_graph[node2_id][2])
            topological_sort_process_node(handle_node, mut_graph, node2_id)

def topological_sort(
    graph : DirectedGraph[K, V],
) -> Tuple[V, ...]:
    ret : List[V] = []
    mut_graph = copy_directed_graph(graph)
    initial_nodes = {k for k, v in graph.items() if not v[0]}
    for k in initial_nodes:
        ret.append(mut_graph[k][2])
        topological_sort_process_node(ret.append, mut_graph, k)

    assert all(not v[1] for v in mut_graph.values()), mut_graph
    return tuple(ret)

def make_graph_from_edges(edges : Iterable[Tuple[V, V]]) -> DirectedGraph[int, V]:
    ret : DirectedGraph[int, V] = {}
    def get_key(v : V) -> int:
        k = id(v)
        if k not in ret:
            ret[k] = (set(), set(), v)
        return k
    
    for src, dst in edges:
        k_src = get_key(src)
        k_dst = get_key(dst)
        assert k_dst not in ret[k_src][1]
        ret[k_src][1].add(k_dst)
        assert k_src not in ret[k_dst][0]
        ret[k_dst][0].add(k_src)

    return ret

if False:
    ex1 = make_graph_from_edges((
        (0, 3),
        (2, 3),
        (1, 2),
        (0, 1),
    ))
    print(topological_sort(ex1))