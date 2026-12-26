# Codeforces 1773C — Cactus Meets Torus / v1
# 입력 라인별 임시 매핑과 존재/홀짝 상태 분리(사용자 제안)를 스택 탐색으로 구체화한 AI 구현. 안티세포의 유효 카운트 누적과 리프 노드 분배를 연결한 최초 가설이며 공유점/사이클 자체 분배는 미완성.
# 원본 실행 로직 보존; 문제 탐색 모티브와 당시의 판별 가설을 주석으로 기록.

import sys


def solve_case(n, paths):
    # 1. 입력 라인별 임시 매핑, 등장 상태 및 간선 구성
    adj = [[] for _ in range(n + 1)]
    edges = []
    cycle_of_edge = []
    cycles = []
    seen = bytearray(n + 1)
    parity = bytearray(n + 1)
    unique_count = 0

    def register_cycle(eids):
        cid = len(cycles)
        cycles.append(eids)
        for eid in eids:
            cycle_of_edge[eid] = cid

    for s, path in paths:
        line_count = 0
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
        # 남은 경로는 아직 비사이클로 확정하지 않는다.

    if n == 1:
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
    for cid, eids in enumerate(cycles):
        vertices = set()
        for eid in eids:
            vertices.update(edges[eid])
        for v in vertices:
            memberships[v].append(cid)

    # 4. 1차 공간 가설: 사이클 밖의 연결 성분이 직접 만나는
    #    서로 다른 사이클이 3개 이상이면 유효 카운트에서 제외.
    #    공유 정점이나 사이클 자체의 분배 제약은 아직 판별하지 않음.
    done = bytearray(n + 1)
    valid_count = 0
    for v in range(1, n + 1):
        if memberships[v]:
            done[v] = 1
            valid_count += 1

    for root in range(1, n + 1):
        if done[root]:
            continue
        done[root] = 1
        stack = [root]
        count = 0
        adjacent_cycles = set()
        while stack:
            u = stack.pop()
            count += 1
            for v, eid in adj[u]:
                if memberships[v]:
                    adjacent_cycles.update(memberships[v])
                elif not done[v]:
                    done[v] = 1
                    stack.append(v)
        if len(adjacent_cycles) <= 2:
            valid_count += count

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
