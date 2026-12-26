# Codeforces 1773C — Cactus Meets Torus / v4
# 소속 사이클 수와 실제 접점 수를 분리한다. 리프 모티브에 따라 실제 접점 0~1인 비사이클 성분은 말단으로 처리.
# 원본 실행 로직 보존; 문제 탐색 모티브와 당시의 판별 가설을 주석으로 기록.

import sys


# 공유 정점으로 연결된 사이클 그룹의 중복 소속 무결성을 검사한다. V=Σℓ-(k-g)는 공간 배치 가능성의 판별식이 아니다.
def overlap_summary(k, memberships):
    """Cycle membership counts; components linked by shared vertices only.

    In a cactus, unique = total - (k - groups). This is an integrity
    identity, not a torus embeddability criterion.
    """
    parent = list(range(k))
    size = [1] * k
    groups = k
    unique = total = shared = max_membership = 0

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for ids in memberships:
        d = len(ids)
        if not d:
            continue
        unique += 1
        total += d
        max_membership = max(max_membership, d)
        if d < 2:
            continue
        shared += 1
        a = find(ids[0])
        for j in range(1, d):
            b = find(ids[j])
            if a != b:
                if size[a] < size[b]:
                    a, b = b, a
                parent[b] = a
                size[a] += size[b]
                groups -= 1
    duplicate = total - unique
    return {
        'cycles': k, 'groups': groups, 'total_cycle_vertices': total,
        'unique_cycle_vertices': unique, 'duplicate_memberships': duplicate,
        'shared_vertices': shared, 'max_membership': max_membership,
        'integrity': duplicate == k - groups,
    }


def solve_case(n, paths, stats=None):
    # 1. 입력 라인별 임시 매핑, 등장 상태 및 간선 구성
    adj = [[] for _ in range(n + 1)]
    edges = []
    cycle_of_edge = []
    cycles = []
    cycle_vertices = []
    line_shared_vertices = line_duplicate_memberships = line_cycles = 0
    line_group_count = line_cycle_vertex_count = 0
    seen = bytearray(n + 1)
    parity = bytearray(n + 1)
    unique_count = 0

    def register_cycle(eids):
        cid = len(cycles)
        cycles.append(eids)
        vertices = set()
        for eid in eids:
            cycle_of_edge[eid] = cid
            vertices.update(edges[eid])
        cycle_vertices.append(vertices)

    for s, path in paths:
        line_count = 0
        first_cycle = len(cycles)
        stack = []
        stack_edges = []
        pos = {}
        prev = None
        for v in path:
            line_count += 1
            parity[v] ^= 1
            if not seen[v]:
                seen[v] = 1
                unique_count += 1
            if prev is None:
                pos[v] = 0
                stack.append(v)
            else:
                eid = len(edges)
                edges.append((prev, v))
                cycle_of_edge.append(-1)
                adj[prev].append((v, eid))
                adj[v].append((prev, eid))
                stack_edges.append(eid)
                if v in pos:
                    # 다른 입력 위치에서 같은 정점에 도달: 사이클
                    k = pos[v]
                    register_cycle(stack_edges[k:])
                    for u in stack[k + 1:]:
                        del pos[u]
                    del stack[k + 1:]
                    del stack_edges[k:]
                else:
                    pos[v] = len(stack)
                    stack.append(v)
            prev = v
        if line_count != s:
            return False
        # v3: 라인 안에서 완성된 사이클만 별도로 집계한다.
        k = len(cycles) - first_cycle
        if k:
            local = {}
            for cid in range(first_cycle, len(cycles)):
                for v in cycle_vertices[cid]:
                    local.setdefault(v, []).append(cid - first_cycle)
            summary = overlap_summary(k, local.values())
            if not summary['integrity']:
                return False
            line_cycles += k
            line_group_count += summary['groups']
            line_cycle_vertex_count += summary['unique_cycle_vertices']
            line_shared_vertices += summary['shared_vertices']
            line_duplicate_memberships += summary['duplicate_memberships']
        # 남은 경로는 아직 비사이클로 확정하지 않는다.

    if stats is not None:
        stats['line'] = {
            'cycles': line_cycles, 'groups': line_group_count,
            'unique_cycle_vertices_sum': line_cycle_vertex_count,
            'shared_vertices_sum': line_shared_vertices,
            'duplicate_memberships': line_duplicate_memberships,
        }
        stats['input_unique_vertices'] = unique_count

    if n == 1:
        if stats is not None:
            stats['global'] = overlap_summary(0, ())
            stats['cross_line_cycles'] = 0
            stats['shared_by_vertex'] = {}
        return not edges
    if unique_count != n:
        return False

    # 2. 다른 입력 라인에 걸친 사이클 보완 (비재귀 탐색)
    depth = [-1] * (n + 1)
    parent = [0] * (n + 1)
    parent_edge = [-1] * (n + 1)
    for root in range(1, n + 1):
        if depth[root] != -1:
            continue
        depth[root] = 0
        stack = [(root, 0)]
        while stack:
            u, i = stack[-1]
            if i == len(adj[u]):
                stack.pop()  # 말단/완료 상태 복귀
                continue
            stack[-1] = (u, i + 1)
            v, eid = adj[u][i]
            if cycle_of_edge[eid] != -1 or eid == parent_edge[u]:
                continue
            if depth[v] == -1:
                depth[v] = depth[u] + 1
                parent[v] = u
                parent_edge[v] = eid
                stack.append((v, 0))
            elif depth[v] < depth[u]:
                eids = [eid]
                x = u
                while x != v:
                    eids.append(parent_edge[x])
                    x = parent[x]
                register_cycle(eids)

    # 3. 사이클 대표 ID 및 공유 정점 기록
    memberships = [[] for _ in range(n + 1)]
    for cid, vertices in enumerate(cycle_vertices):
        for v in vertices:
            memberships[v].append(cid)
    del cycle_vertices

    # v3: 라인 간 사이클까지 포함한 전역 공유 카운트.
    summary = overlap_summary(len(cycles), memberships)
    if not summary['integrity']:
        return False
    if stats is not None:
        stats['global'] = summary
        stats['cross_line_cycles'] = len(cycles) - line_cycles
        stats['shared_by_vertex'] = {
            v: len(ids) for v, ids in enumerate(memberships) if len(ids) > 1
        }

    # 4. v1/v2 공간 가설 유지 + v4 공유 정점의 말단 처리.
    # 공유 정점이 있는 그래프의 다중 접점 판정은 여전히 미완성이다.
    disjoint = summary['shared_vertices'] == 0
    distribution = [0] * len(cycles) if disjoint else None

    # 두 사이클 사이를 직접 연결하는 비사이클 간선.
    if disjoint:
        for eid, (u, v) in enumerate(edges):
            if cycle_of_edge[eid] == -1 and memberships[u] and memberships[v]:
                a, b = memberships[u][0], memberships[v][0]
                if a != b:
                    distribution[a] += 1
                    distribution[b] += 1
    done = bytearray(n + 1)
    valid_count = 0
    for v in range(1, n + 1):
        if memberships[v]:
            done[v] = 1
            valid_count += 1

    terminal_components = 0
    multi_attachment_components = 0
    for root in range(1, n + 1):
        if done[root]:
            continue
        done[root] = 1
        stack = [root]
        count = 0
        attachment_vertices = set()
        while stack:
            u = stack.pop()
            count += 1
            for v, eid in adj[u]:
                if memberships[v]:
                    attachment_vertices.add(v)
                elif not done[v]:
                    done[v] = 1
                    stack.append(v)
        # v4: 실제 접점이 0~1개인 외부 연결 성분은 말단/트리다.
        # 공유 정점의 사이클 소속 개수는 실제 접점 개수와 다르다.
        # 말단에서 동일 접점을 여러 사이클로 확장 집계하지 않는다.
        if len(attachment_vertices) <= 1:
            terminal_components += 1
            valid_count += count
            continue
        multi_attachment_components += 1
        # 접점이 둘 이상인 경우 기존 v3 가설을 그대로 유지한다.
        adjacent_cycles = set()
        for v in attachment_vertices:
            adjacent_cycles.update(memberships[v])
        if len(adjacent_cycles) <= 2:
            valid_count += count
            # 사이클 두 개를 잇는 외부 연결 성분은 양쪽의 분배 1개씩.
            # 사이클 0~1개와 만나는 말단 가지는 공간 카운트에서 제외.
            if disjoint and len(adjacent_cycles) == 2:
                a, b = adjacent_cycles
                distribution[a] += 1
                distribution[b] += 1

    # 사이클 자체에서 세 방향 이상으로 다른 사이클에 연결되는 경우.
    # 유효 정점 누적 방식 유지: 불가능 판정된 사이클의 정점만 차감.
    # 정점 집합이 서로 분리되어 있으므로 같은 정점을 두 번 차감하지 않는다.
    if disjoint:
        for cid, count in enumerate(distribution):
            if count > 2:
                valid_count -= len(cycles[cid])

    if stats is not None:
        stats['terminal_components'] = terminal_components
        stats['multi_attachment_components'] = multi_attachment_components
        stats['valid_count'] = valid_count
    return valid_count == n


def main():
    read = sys.stdin.buffer.readline
    answers = []
    while True:
        line = read()
        if not line:
            break
        if not line.strip():
            continue
        n, m = map(int, line.split())
        if n == 0 and m == 0:
            break

        def paths():
            for _ in range(m):
                s, *path = map(int, read().split())
                yield s, path

        answers.append('Yes' if solve_case(n, paths()) else 'No')
    sys.stdout.write('\n'.join(answers))


if __name__ == '__main__':
    main()
