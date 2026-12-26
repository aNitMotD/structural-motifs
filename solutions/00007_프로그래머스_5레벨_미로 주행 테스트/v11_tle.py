# 미로 주행 테스트 — V11 / 전체 집계 후 하향 차감
# 구현: AI 활용
# 사용자 제안: 다른 풀이에서 본 카운트 감소 형태와 상향 재귀를 하향 방식으로 변경하는 방향. 초기에 많이 처리하고 이후 줄여 가는 비유.
# AI 구체화: 초기 후보 개수 계산, V축 트리 노드별 U 구간 병합 및 하향 차감, 이미 차감된 좌표 생략, 형제 간 상태 롤백. U축 트리 내부 집계는 여전히 상향 갱신될 수 있다.
# 테스트 22, 23, 27, 29 시간 초과; 나머지 통과.
# 원본의 실행 로직 및 docstring은 변경하지 않았다.

"""v11: offline V-tree descent with rollback of remaining U-axis coverage.

Each excluded rectangle is assigned to disjoint canonical V nodes.
Ancestors remove U intervals before descendants; only newly removed U
positions contribute to the answer. Rollback isolates sibling subtrees.
"""


# 성공 조건의 교집합과 실패 조건의 제외 영역을 구성한다. 좌표변환 후에도 지도 경계 및 정수점의 홀짝 조건이 필요하다.
def solution(n, m, tests):
    ulo, uhi = 0, n + m
    vlo, vhi = -m, n
    neg = []
    for x, y, d, flag in tests:
        u, v = x + y, x - y
        if flag:
            ulo = max(ulo, u - d); uhi = min(uhi, u + d)
            vlo = max(vlo, v - d); vhi = min(vhi, v + d)
        else:
            neg.append((u - d, u + d, v - d, v + d))
    if ulo > uhi or vlo > vhi:
        return 0

    def f(v, u):
        if u < 0 or abs(v) > u:
            return 0
        top = min(u, 2 * m + v, 2 * n - v)
        return max(0, (top - abs(v)) // 2 + 1)

    # c+1을 포함한 v5/v7/v10의 기존 경계 분할 정책 유지.
    # 변환 좌표에서 직사각형의 원래 격자점 개수를 수식으로 계산한다.
    def rectangle_count(L, R, a, b):
        a = max(a, -R); b = min(b, R)
        if L > R or a > b:
            return 0
        lo = L - 1
        cuts = {a, b + 1}
        for u in (R, lo):
            for c in (-u, 0, u, n - m, u - 2 * m, 2 * n - u):
                if a < c <= b: cuts.add(c)
                if a < c + 1 <= b: cuts.add(c + 1)
        points = sorted(cuts)
        total = 0
        for l, r in zip(points, points[1:]):
            for p in (0, 1):
                first = l + ((p - l) & 1)
                count = (r + 1 - first) // 2
                if count <= 0: continue
                y0 = f(first, R) - f(first, lo)
                y2 = f(first + 2, R) - f(first + 2, lo)
                total += count * y0 + (y2 - y0) * count * (count - 1) // 2
        return total

    answer = rectangle_count(ulo, uhi, vlo, vhi)
    if not answer:
        return 0
    rects = []
    vs = {vlo, vhi + 1}
    us = {ulo, uhi + 1}
    for a, b, c, d in neg:
        a = max(ulo, a); b = min(uhi, b)
        c = max(vlo, c); d = min(vhi, d)
        if a <= b and c <= d:
            rects.append((a, b + 1, c, d + 1))
            vs.add(c); vs.add(d + 1)
            us.add(a); us.add(b + 1)
    if not rects:
        return answer
    ys = sorted(vs)
    vi = {v: i for i, v in enumerate(ys)}
    nv = len(ys) - 1
    # 잘린 V 길이의 정확한 U 경계점을 구성하며 c+1도 포함한다.
    # 하나의 선형 구간이 등호·홀짝 변화 경계를 넘지 않도록 한다.
    two_m, two_n = 2 * m, 2 * n
    for v in ys:
        for t in (v, v - 1):
            for c in (t, -t, t + two_m, two_n - t):
                if ulo < c <= uhi: us.add(c)
                if ulo < c + 1 <= uhi: us.add(c + 1)
    for c in (m, n):
        if ulo < c <= uhi: us.add(c)
        if ulo < c + 1 <= uhi: us.add(c + 1)
    xs = sorted(us)
    ui = {u: i for i, u in enumerate(xs)}
    nu = len(xs) - 1

    # V축 구간을 미리 트리 노드로 분해하고 U 시작점 순으로 처리한다.
    # 같은 V 노드의 인접·중첩 U 구간은 즉시 병합할 수 있다.
    intervals = [None] * (4 * nv + 8)
    live = bytearray(len(intervals))

    # 실패 구간을 V축 트리 노드로 분해하여 저장한다.
    def assign(k, l, r, a, b, start, end):
        live[k] = 1
        if a <= l and r <= b:
            runs = intervals[k]
            if runs is None:
                intervals[k] = [start, end]
            elif start <= runs[-1]:
                if end > runs[-1]: runs[-1] = end
            else:
                runs.extend((start, end))
            return
        mid = (l + r) >> 1
        left = k << 1
        if a < mid: assign(left, l, mid, a, b, start, end)
        if b > mid: assign(left | 1, mid, r, a, b, start, end)

    rects.sort()
    for a, b, c, d in rects:
        assign(1, 0, nv, vi[c], vi[d], a, b)
    del rects, neg, vs, us, vi

    # 처음에는 모든 U 좌표가 남아 있는 상태이며 트리를 재사용한다.
    # V축 하향 탐색 중 변경한 노드만 undo 기록으로 복원한다.
    size = 4 * nu + 8
    ec = [0] * size; es = [0] * size
    oc = [0] * size; os = [0] * size
    undo = []

    def build(k, l, r):
        a, b = xs[l], xs[r]
        first = a + (a & 1)
        ce = (b + 1 - first) // 2
        ec[k] = ce; es[k] = ce * (first + ce - 1)
        first = a + (1 - (a & 1))
        co = (b + 1 - first) // 2
        oc[k] = co; os[k] = co * (first + co - 1)
        if r - l > 1:
            mid = (l + r) >> 1
            left = k << 1
            build(left, l, mid)
            build(left | 1, mid, r)

    build(1, 0, nu)

    def erase(k, l, r, a, b, ae, be, ao, bo):
        e, o = ec[k], oc[k]
        if not (e or o):
            return 0  # 조상 또는 앞선 구간에 의해 이미 차감된 상태이다.
        se, so = es[k], os[k]
        if a <= l and r <= b:
            undo.append((k, e, se, o, so))
            ec[k] = es[k] = oc[k] = os[k] = 0
            return (ae * e + be * se + ao * o + bo * so) // 2
        mid = (l + r) >> 1
        left = k << 1
        right = left | 1
        total = 0
        if a < mid: total += erase(left, l, mid, a, b, ae, be, ao, bo)
        if b > mid: total += erase(right, mid, r, a, b, ae, be, ao, bo)
        ne = ec[left] + ec[right]; no = oc[left] + oc[right]
        if ne != e or no != o:
            undo.append((k, e, se, o, so))
            ec[k] = ne; es[k] = es[left] + es[right]
            oc[k] = no; os[k] = os[left] + os[right]
        return total

    # 형제 탐색이 독립적이도록 이번 탐색에서 변경한 U 상태를 복원한다. 이미 누적한 차감 개수는 되돌리지 않는다.
    def rollback(mark):
        while len(undo) > mark:
            k, e, se, o, so = undo.pop()
            ec[k] = e; es[k] = se; oc[k] = o; os[k] = so

    # V 구간과 실패 U 구간의 관계를 이용해 실제로 새로 차감되는 격자점만 계산한다.
    def removed(runs, a, b):
        # u가 고정된 경우 허용되는 v 구간은 다음과 같다.
        # [max(a,-u,u-2m), min(b,u,2n-u)], v와 u의 홀짝은 동일해야 한다.
        # 정확한 경계점 사이에서 홀짝별 길이는 선형식으로 표현된다.
        lo, hi = runs[0], runs[-1]
        cuts = {lo, hi}
        for c in (m, n, a, -a, a + two_m, two_n - a,
                  b, -b, b + two_m, two_n - b):
            if lo < c < hi: cuts.add(c)
            if lo < c + 1 < hi: cuts.add(c + 1)
        points = sorted(cuts)

        def h(u):
            low = max(a, -u, u - two_m)
            high = min(b, u, two_n - u)
            first = low + ((u - low) & 1)
            return max(0, (high - first) // 2 + 1)

        total = 0
        i = j = 0
        while i < len(runs) and j + 1 < len(points):
            start = max(runs[i], points[j])
            end = min(runs[i + 1], points[j + 1])
            if start < end:
                even = start + (start & 1)
                odd = start + (1 - (start & 1))
                he = h(even); ho = h(odd)
                be = h(even + 2) - he
                bo = h(odd + 2) - ho
                ae = 2 * he - be * even
                ao = 2 * ho - bo * odd
                if ae or be or ao or bo:
                    total += erase(1, 0, nu, ui[start], ui[end], ae, be, ao, bo)
            if runs[i + 1] <= points[j + 1]: i += 2
            else: j += 1
        return total

    # 전체 후보에서 제거하는 방향. 조상에서 제외된 U 상태를 자손이 상속하며 남은 영역이 없으면 탐색하지 않는다.
    def descend(k, l, r):
        if not live[k] or not (ec[1] or oc[1]):
            return 0
        mark = len(undo)
        runs = intervals[k]
        total = removed(runs, ys[l], ys[r] - 1) if runs else 0
        if r - l > 1 and (ec[1] or oc[1]):
            mid = (l + r) >> 1
            left = k << 1
            if live[left]: total += descend(left, l, mid)
            if live[left | 1]: total += descend(left | 1, mid, r)
        rollback(mark)
        return total

    return answer - descend(1, 0, nv)
