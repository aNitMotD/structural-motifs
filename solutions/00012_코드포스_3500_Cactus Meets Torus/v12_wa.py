# Codeforces 1773C — Cactus Meets Torus / v12
# 사용자가 공유점 외부 연결의 존재 여부와 확정적인 No의 전달을 제안. 기존 판별을 재사용하되 각 소속 사이클에 수요를 복제하지 않음. 존재 플래그는 실제 연결량과 다름.
# 원본 실행 로직 보존; 문제 탐색 모티브와 당시의 판별 가설을 주석으로 기록.

import sys


# 공유 정점으로 연결된 사이클 그룹의 중복 소속 무결성을 검사한다. V=Σℓ-(k-g)는 공간 배치 가능성의 판별식이 아니다.
def overlap_summary(k, memberships, group_ids=None):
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
    if group_ids is not None:
        dense = {}
        for cid in range(k):
            root = find(cid)
            group_ids.append(dense.setdefault(root, len(dense)))
    return {
        'cycles': k, 'groups': groups, 'total_cycle_vertices': total,
        'unique_cycle_vertices': unique, 'duplicate_memberships': duplicate,
        'shared_vertices': shared, 'max_membership': max_membership,
        'integrity': duplicate == k - groups,
    }



# v8: ε/2를 한 단위로 정규화한 공통 경계 표현. v7의 배치 가설을 함수로 통합한 것이며 새로운 위상적 판별 조건은 아니다. 연결의 존재와 부호 합을 분리한다.
# 대칭 경계의 후보 상태를 비트셋으로 관리한다. 실제 감김은 측정하지 않는다.
def boundary_states(demand):
    """Return the set of feasible side-occupancy masks as a bitset.

    Each independent demand has weight +1 or -1 (in epsilon/2 units).
    A = total absolute weight, S = signed sum.
    A + abs(S) <= 2 is equivalent to at most one unit on each side.
    The zero-demand state (00) differs from the balanced pair (11).
    Directions are local candidates, not globally assigned directions.
    """
    absolute_cost = demand
    if absolute_cost > 2:
        return 0
    states = 0
    for positive in range(demand + 1):
        negative = demand - positive
        signed_balance = positive - negative
        if absolute_cost + abs(signed_balance) <= 2:
            mask = (1 if positive else 0) | (2 if negative else 0)
            states |= 1 << mask
    return states


BOUNDARY_STATES = tuple(boundary_states(d) for d in range(4))


# ε/2를 정수 단위로 정규화한 후보 마스크를 반환한다. 빈 상태와 양측 사용 상태를 구분한다.
def epsilon_candidates(demand):
    """Common local boundary gate: zero bitset means infeasible."""
    return BOUNDARY_STATES[min(demand, 3)]


# 부호 관계를 전역 합성하고 연결의 존재 및 다중성을 보존하는 후보 모델.
def compose_epsilon_ports(group_ports, cycle_ports, event_count, *, validated=False):
    """Candidate global composition for the parallel family.

    A port (event_id, orientation) has signed unit orientation * x[event_id].
    Opposite ends of the SAME connection use opposite orientations. Distinct
    events never disappear merely because their signed sum is zero.
    Local port sets are consumed after their constraints are registered.
    This is an abstract two-side model, not a computed torus embedding.
    """
    parent = list(range(event_count))
    size = [1] * event_count
    parity = bytearray(event_count)

    def find(x):
        # parity[x]는 x의 부호 비트와 부모의 부호 비트의 XOR이다.
        bit = 0
        while parent[x] != x:
            bit ^= parity[x]
            x = parent[x]
        return x, bit

    def opposite(a, b):
        # 두 포트의 부호는 반대여야 한다. 이벤트 변수 자체의 부호 선택은 아직 자유롭다.
        x, ox = a
        y, oy = b
        rx, px = find(x)
        ry, py = find(y)
        required = int(ox == oy)
        delta = required ^ px ^ py
        if rx == ry:
            return delta == 0
        if size[rx] < size[ry]:
            rx, ry = ry, rx
        parent[ry] = rx
        parity[ry] = delta
        size[rx] += size[ry]
        return True

    checked = 0
    for units in (group_ports, cycle_ports):
        for ports in units:
            demand = len(ports)  # 상쇄 이전의 존재 및 절대량 카운트
            if not validated and not epsilon_candidates(demand):
                return False, checked
            if demand == 2:
                a, b = ports.pop(), ports.pop()
                checked += 1
                if not opposite(a, b):
                    return False, checked
            else:
                ports.clear()
    return True, checked


# 상태 후보 및 독립 카운트 대조와 배치·부호 합성 게이트를 수행한다.
def evaluate_epsilon(group_ports, cycle_ports, group_distribution,
                     boundary_demands, event_count, axis_check,
                     base_ok):
    """v10: one primary epsilon gate, followed by sign composition.

    Independent counts are retained as integrity witnesses, not as a second
    feasibility gate. On incomplete port representation, keep v9's legacy
    count-only fallback. Only the applicable forced-axis family is checked.
    All candidate masks are evaluated before consuming any port.
    """
    port_integrity = (
        all(len(p) == d for p, d in zip(group_ports, group_distribution))
        and all(len(p) == d for p, d in zip(cycle_ports, boundary_demands))
    )
    if port_integrity:
        group_demands = map(len, group_ports)
        cycle_demands = map(len, cycle_ports)
    else:
        group_demands = iter(group_distribution)
        cycle_demands = iter(boundary_demands)

    group_conflicts = [gid for gid, d in enumerate(group_demands)
                       if not epsilon_candidates(d)]
    boundary_candidates = [epsilon_candidates(d) for d in cycle_demands]
    boundary_conflicts = [cid for cid, mask in enumerate(boundary_candidates)
                          if not mask]
    boundary_ok = not (axis_check and boundary_conflicts)
    composition_checked = bool(base_ok and not group_conflicts and boundary_ok
                               and axis_check and port_integrity)
    composition_ok = True
    composition_constraints = 0
    if composition_checked:
        # 국소 수용 조건은 앞에서 확인했다. 이 단계에서는 부호 관계를 등록한 뒤 포트를 소비한다.
        composition_ok, composition_constraints = compose_epsilon_ports(
            group_ports, cycle_ports, event_count, validated=True)
    return (group_conflicts, boundary_candidates, boundary_conflicts,
            boundary_ok, port_integrity, composition_checked,
            composition_ok, composition_constraints)


# 순회 방향/감김 대신 강제 동일 축 관계를 추출한다. 미확정 축을 수직으로 확정하지 않는다.
def axis_relations(meeting_count, group_count):
    """Forced same-axis classes, without oriented winding vectors.

    The cactus cycle-incidence structure implies that the disjointness
    graph has one nontrivial component at most; cycles meeting every other
    cycle are isolated in that graph. Disjoint essential cycles must be
    parallel. Class 0 denotes a forced-parallel family, NOT an X/Y axis.
    -1 means the relative axis is not forced, not that it is perpendicular.
    This only extracts relations; it does not choose transverse directions.
    """
    k = len(meeting_count)
    universal = [cid for cid, count in enumerate(meeting_count)
                 if count == k - 1]
    if k < 2:
        return [-1] * k, universal, False
    if group_count >= 2 or not universal:
        return [0] * k, universal, True
    classes = [0 if count != k - 1 else -1 for count in meeting_count]
    return classes, universal, False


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
    group_ids = []
    summary = overlap_summary(len(cycles), memberships, group_ids)
    if not summary['integrity']:
        return False
    if stats is not None:
        stats['global'] = summary
        stats['cross_line_cycles'] = len(cycles) - line_cycles
        stats['shared_by_vertex'] = {
            v: len(ids) for v, ids in enumerate(memberships) if len(ids) > 1
        }

    # 4. v5: 공유 정점으로 결합된 사이클들을 그룹으로 매핑한다.
    # 사이클 ID는 보존하고, 실제 접점과 그룹 분배는 별도 누적한다.
    k = len(cycles)
    g = summary['groups']
    group_of_vertex = [-1] * (n + 1)
    group_size = [0] * g
    group_distribution = [0] * g
    shared_sites = [0] * k
    cycle_external_sites = [0] * k
    boundary_demands = [0] * k
    external_site = bytearray(n + 1)
    external_demand = [0] * (n + 1)  # v7: 존재 여부와 실제 분배량을 별도 관리한다.
    meeting_count = [0] * k  # 정점을 공유하는 서로 다른 다른 사이클의 수
    # v9: 현재 테스트 케이스에 한정된 임시 연결 ID. 두 그룹을 잇는 하나의 연결은 반대 방향의 두 끝점 포트를 가진 하나의 이벤트이다.
    group_ports = [set() for _ in range(g)]
    cycle_ports = [set() for _ in range(k)]
    event_count = 0
    # v12: 공유점에는 다른 그룹과의 외부 연결 존재 여부 및 참조할 해당 그룹의 판정만 기록한다. 추가 엡실론 수요나 포트가 아닌 참조이다.
    shared_external_targets = {}
    shared_external_rejected = set()

    def new_event():
        nonlocal event_count
        event = event_count
        event_count += 1
        return event

    def register_external(attachments):
        # attachments는 그룹 ID별 실제 접점 정점 집합이다. v8과 같이 두 그룹을 잇는 연결만 집계한다.
        a, b = sorted(attachments)
        event = new_event()
        for gid, remote, side in ((a, b, 1), (b, a, -1)):
            port = (event, side)
            group_ports[gid].add(port)
            for v in attachments[gid]:
                if len(memberships[v]) == 1:
                    cycle_ports[memberships[v][0]].add(port)
                else:
                    # 사이클 소속 수와 관계없이 실제 공유 정점은 하나이다.
                    shared_external_targets.setdefault(v, set()).add(remote)

    done = bytearray(n + 1)
    valid_count = 0
    for v in range(1, n + 1):
        ids = memberships[v]
        if not ids:
            continue
        gid = group_ids[ids[0]]
        group_of_vertex[v] = gid
        group_size[gid] += 1
        done[v] = 1
        valid_count += 1
        if len(ids) > 1:
            for cid in ids:
                shared_sites[cid] += 1
                meeting_count[cid] += len(ids) - 1

    # 사이클 정점끼리 직접 연결하는 비사이클 간선.
    for eid, (u, v) in enumerate(edges):
        if cycle_of_edge[eid] != -1:
            continue
        a, b = group_of_vertex[u], group_of_vertex[v]
        if a != -1 and b != -1 and a != b:
            group_distribution[a] += 1
            group_distribution[b] += 1
            external_site[u] = external_site[v] = 1
            external_demand[u] += 1
            external_demand[v] += 1
            register_external({a: {u}, b: {v}})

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
                if group_of_vertex[v] != -1:
                    attachment_vertices.add(v)
                elif not done[v]:
                    done[v] = 1
                    stack.append(v)
        # v4 말단 처리 유지. 동일 접점의 사이클 소속 수는 세지 않는다.
        if len(attachment_vertices) <= 1:
            terminal_components += 1
            valid_count += count
            continue
        multi_attachment_components += 1
        groups = {group_of_vertex[v] for v in attachment_vertices}
        # v8: 외부 성분에도 같은 국소 엡실론 경계 판별을 적용한다.
        if epsilon_candidates(len(groups)):
            valid_count += count
            if len(groups) == 2:
                for gid in groups:
                    group_distribution[gid] += 1
                for v in attachment_vertices:
                    external_site[v] = 1
                    external_demand[v] += 1
                attachments = {gid: set() for gid in groups}
                for v in attachment_vertices:
                    attachments[group_of_vertex[v]].add(v)
                register_external(attachments)
        else:
            # 기존 외부 성분 게이트에서 이미 거부한다. 공유 접점에는 No만 전달하고 소속 사이클에 추가 수요를 할당하지 않는다.
            shared_external_rejected.update(
                v for v in attachment_vertices if len(memberships[v]) > 1)
        # 엡실론 경계 초과인 외부 성분은 기존 가설에 따라 무효.

    # 정점 -> 사이클 역매핑: 각 사이클의 외부 접점/공유 접점 수.
    # 접점은 진단용이고, 소속 수를 공간 수로 직접 해석하지 않는다.
    for v in range(1, n + 1):
        if external_site[v]:
            for cid in memberships[v]:
                cycle_external_sites[cid] += 1

    # v11: 강제된 동일 축 관계만 추출한다. 감김, 실제 좌표, 순회 방향 또는 횡단 각도는 지정하지 않는다.
    axis_classes, universal_cycles, parallel_required = axis_relations(
        meeting_count, g)
    axis_check = axis_classes.count(0) >= 2

    # 기존 엡실론 가설은 평행이 강제된 집합에만 적용한다. 미확정 축의 접점은 평행 수요로 확정하지 않는다.
    # v12에서는 추가 사이클 수요를 할당하지 않고 공유점에서 외부 판정을 전달한다. 동일 축 사이클이 3개 이상이면 독립적인 국소 자리 표현을 유지하며 공동 순서는 정하지 않는다.
    for v in range(1, n + 1):
        ids = memberships[v]
        if len(ids) > 1:
            active = ids if parallel_required else [
                cid for cid in ids if axis_classes[cid] == 0]
            if len(active) < 2:
                continue
            for cid in active:
                boundary_demands[cid] += 1
            if len(active) == 2:
                a, b = sorted(active)
                event = new_event()
                cycle_ports[a].add((event, 1))
                cycle_ports[b].add((event, -1))
            else:
                for cid in active:
                    cycle_ports[cid].add((new_event(), 1))
        elif ids and axis_classes[ids[0]] == 0:
            boundary_demands[ids[0]] += external_demand[v]
    # 혼합 축 관계에서는 그룹 간 외부 이벤트가 없다(g == 1).
    # 평행이 강제된 집합 내 동일 축 포트만 합성한다. 미확정 사이클에는 부호 관계를 강제하지 않으며 다른 축에서의 배치 가능성도 확정하지 않는다.
    # v10: 검증된 포트 표현을 주 판별 원천으로 삼는다. 카운트는 독립 대조값과 미표현 사례의 대체 경로로 유지한다.
    base_ok = valid_count == n
    (group_conflicts, boundary_candidates, boundary_conflicts,
     boundary_ok, port_integrity, composition_checked, composition_ok,
     composition_constraints) = evaluate_epsilon(
        group_ports, cycle_ports, group_distribution, boundary_demands,
        event_count, axis_check, base_ok)
    # v12: 외부 연결을 통해 기존 국소 No 판정을 전달한다. 그룹 게이트 또는 적용 가능한 소속 사이클 게이트가 No이면 원격 그룹도 No이다. 국소 통과가 전체 배치를 증명하지는 않는다.
    # 전역 부호 합성은 별도 게이트이며, 국소 근거 없이 실패를 특정 공유점에 귀속하지 않는다.
    shared_external_no = set(shared_external_rejected)
    if shared_external_targets and (group_conflicts or not boundary_ok):
        failed_groups = set(group_conflicts)
        if not boundary_ok:
            failed_groups.update(group_ids[cid] for cid in boundary_conflicts)
        for v, targets in shared_external_targets.items():
            if not targets.isdisjoint(failed_groups):
                shared_external_no.add(v)
    shared_external_ok = not shared_external_no
    # 기존 정점 수 진단은 유지하되 그룹 배치 가능성의 별도 게이트로 사용하지 않는다.
    if stats is not None:
        valid_count -= sum(group_size[gid] for gid in group_conflicts)
    v5_valid_count = valid_count
    # 소비되지 않았거나 조기 거부된 포트도 현재 테스트 케이스에만 속한다. 다음 테스트 케이스로 상태를 넘기지 않는다.
    del group_ports, cycle_ports

    if stats is not None:
        stats['terminal_components'] = terminal_components
        stats['multi_attachment_components'] = multi_attachment_components
        stats['cycle_group_ids'] = group_ids
        stats['group_distribution'] = group_distribution
        stats['cycle_shared_sites'] = shared_sites
        stats['cycle_external_sites'] = cycle_external_sites
        stats['v5_valid_count'] = v5_valid_count
        stats['parallel_required'] = parallel_required
        stats['axis_relation_classes'] = axis_classes
        stats['axis_relation_check'] = axis_check
        stats['axis_unresolved_cycles'] = [cid for cid, c in enumerate(axis_classes) if c < 0]
        stats['universal_cycles'] = universal_cycles
        stats['cycle_meeting_count'] = meeting_count
        stats['external_demand_by_vertex'] = {v: d for v, d in enumerate(external_demand) if d}
        stats['boundary_demands'] = boundary_demands
        stats['boundary_candidates'] = boundary_candidates
        stats['boundary_conflicts'] = boundary_conflicts
        stats['boundary_ok'] = boundary_ok
        stats['valid_count'] = valid_count
        stats['epsilon_event_count'] = event_count
        stats['epsilon_port_integrity'] = port_integrity
        stats['epsilon_primary'] = port_integrity
        stats['epsilon_count_fallback'] = not port_integrity
        stats['epsilon_group_conflicts'] = group_conflicts
        # 여기서 True는 기존 외부 국소 게이트가 접점을 거부하지 않았다는 뜻일 뿐 완전한 배치를 증명하지 않는다. 연결이 없는 접점은 생략한다.
        stats['shared_external_presence'] = {
            v: True for v in shared_external_targets.keys() | shared_external_rejected
        }
        stats['shared_external_targets'] = {
            v: sorted(targets) for v, targets in shared_external_targets.items()
        }
        stats['shared_external_local_ok'] = {
            v: v not in shared_external_no
            for v in stats['shared_external_presence']
        }
        stats['shared_external_no'] = sorted(shared_external_no)
        stats['shared_external_ok'] = shared_external_ok
        stats['epsilon_composition_checked'] = composition_checked
        stats['epsilon_composition_constraints'] = composition_constraints
        stats['epsilon_composition_ok'] = composition_ok if composition_checked else None
    # 전달된 No는 거부에 충분하다. 다른 성분, 사이클, 부호 관계의 기존 전역 게이트는 유지한다.
    return (shared_external_ok and base_ok and not group_conflicts
            and boundary_ok and composition_ok)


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
