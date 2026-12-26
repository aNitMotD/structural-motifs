# 미로 주행 테스트 — V13 / 종단 상태 변경 생략
# 구현: AI 활용
# 탐색 맥락: v12 이후 상태 변경·복원 비용을 분석하고 새로운 실험안을 검토.
# AI 구체화: 자손에게 전달할 상태가 없는 종단 V 노드는 읽기 전용으로 계산. 완전히 보존된 영역은 공식으로 직접 계산.
# 테스트 24, 23, 27, 29 시간 초과. 별도 실험안 v13a/b/c는 이 코드에 포함되지 않음.
# 원본의 실행 로직 및 docstring은 변경하지 않았다.

"""v13: read-only terminal integration; avoid mutation and rollback on terminal branches."""
from bisect import bisect_right, bisect_left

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
    # 상태 저장·갱신에는 제외 구간의 끝점만 필요하다.
    two_m, two_n = 2 * m, 2 * n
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
    def removed(runs, a, b, terminal=False):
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

        # 홀짝별 선형 가중치의 두 배를 지역 분할 구간마다 캐싱한다.
        coeffs = [None] * (len(points) - 1)
        def get(i):
            coeff = coeffs[i]
            if coeff is None:
                start = points[i]
                even = start + (start & 1)
                odd = start + (1 - (start & 1))
                he = h(even); ho = h(odd)
                be = h(even + 2) - he
                bo = h(odd + 2) - ho
                coeff = (2 * he - be * even, be, 2 * ho - bo * odd, bo)
                coeffs[i] = coeff
            return coeff

        def integrate(start, end, i):
            ae, be, ao, bo = get(i)
            first = start + (start & 1)
            e = (end + 1 - first) // 2
            se = e * (first + e - 1)
            first = start + (1 - (start & 1))
            o = (end + 1 - first) // 2
            so = o * (first + o - 1)
            return ae * e + be * se + ao * o + bo * so

        # 완전히 남은 노드는 자식 탐색 없이 계산한다.
        def weight(k, l, r, i, j):
            e, o = ec[k], oc[k]
            if not (e or o): return 0
            if i == j:
                ae, be, ao, bo = get(i)
                return ae * e + be * es[k] + ao * o + bo * os[k]
            start, end = xs[l], xs[r]
            if e + o == end - start:
                total = 0
                for t in range(i, j + 1):
                    total += integrate(max(start, points[t]), min(end, points[t + 1]), t)
                return total
            mid = (l + r) >> 1
            left = k << 1
            x = xs[mid]
            li = bisect_left(points, x, i + 1, j + 1) - 1
            ri = bisect_right(points, x, i + 1, j + 1) - 1
            return weight(left, l, mid, i, li) + weight(left | 1, mid, r, ri, j)

        def erase_multi(k, l, r, ql, qr, i, j):
            e, o = ec[k], oc[k]
            if not (e or o): return 0
            if i == j:
                ae, be, ao, bo = get(i)
                return 2 * erase(k, l, r, ql, qr, ae, be, ao, bo)
            se, so = es[k], os[k]
            if ql <= l and r <= qr:
                total = weight(k, l, r, i, j)
                undo.append((k, e, se, o, so))
                ec[k] = es[k] = oc[k] = os[k] = 0
                return total
            mid = (l + r) >> 1
            left = k << 1; right = left | 1
            total = 0
            x = xs[mid]
            if ql < mid:
                li = j if qr <= mid else bisect_left(points, x, i + 1, j + 1) - 1
                total += erase_multi(left, l, mid, ql, qr, i, li)
            if qr > mid:
                ri = i if ql >= mid else bisect_right(points, x, i + 1, j + 1) - 1
                total += erase_multi(right, mid, r, ql, qr, ri, j)
            ne = ec[left] + ec[right]; no = oc[left] + oc[right]
            if ne != e or no != o:
                undo.append((k, e, se, o, so))
                ec[k] = ne; es[k] = es[left] + es[right]
                oc[k] = no; os[k] = os[left] + os[right]
            return total

        # 종단 V 노드에서 서로소 구간을 처리할 때는 상속 상태를 변경할 필요가 없다.
        # 상태 변경의 영향을 전달받을 자손이 없기 때문이다.
        if terminal:
            # 종단 노드 전용: 차감값을 읽어 계산하되 상속할 자손이 없으므로 트리 상태를 바꾸지 않는다.
            def read(k, l, r, ql, qr, i, j):
                e, o = ec[k], oc[k]
                if not (e or o): return 0
                if ql <= l and r <= qr:
                    if i == j:
                        ae, be, ao, bo = get(i)
                        return ae * e + be * es[k] + ao * o + bo * os[k]
                    return weight(k, l, r, i, j)
                if e + o == xs[r] - xs[l]:
                    start, end = xs[max(l, ql)], xs[min(r, qr)]
                    if i == j: return integrate(start, end, i)
                    return sum(integrate(max(start, points[t]), min(end, points[t+1]), t)
                               for t in range(i, j+1))
                mid = (l + r) >> 1
                left = k << 1
                total = 0
                if ql < mid:
                    li = j if i == j or qr <= mid else bisect_left(points, xs[mid], i + 1, j + 1) - 1
                    total = read(left, l, mid, ql, qr, i, li)
                if qr > mid:
                    ri = i if i == j or ql >= mid else bisect_right(points, xs[mid], i + 1, j + 1) - 1
                    total += read(left | 1, mid, r, ql, qr, ri, j)
                return total
            total = 0
            i = 0
            for t in range(0, len(runs), 2):
                start, end = runs[t], runs[t + 1]
                while points[i + 1] <= start: i += 1
                j = i
                while points[j + 1] < end: j += 1
                total += read(1, 0, nu, ui[start], ui[end], i, j)
                i = j
            return total // 2

        total = 0
        i = 0
        for t in range(0, len(runs), 2):
            if not (ec[1] or oc[1]): break
            start, end = runs[t], runs[t + 1]
            while points[i + 1] <= start: i += 1
            j = i
            while points[j + 1] < end: j += 1
            if i == j:
                ae, be, ao, bo = get(i)
                total += 2 * erase(1, 0, nu, ui[start], ui[end], ae, be, ao, bo)
            else:
                total += erase_multi(1, 0, nu, ui[start], ui[end], i, j)
            i = j
        return total // 2

    # V축을 하향 탐색하며 필요 구간만 차감하고 합산한다.
    def descend(k, l, r):
        if not live[k] or not (ec[1] or oc[1]):
            return 0
        runs = intervals[k]
        left = k << 1
        if r - l == 1 or not (live[left] or live[left | 1]):
            return removed(runs, ys[l], ys[r] - 1, True) if runs else 0
        mark = len(undo)
        total = removed(runs, ys[l], ys[r] - 1) if runs else 0
        if r - l > 1 and (ec[1] or oc[1]):
            mid = (l + r) >> 1
            left = k << 1
            if live[left]: total += descend(left, l, mid)
            if live[left | 1]: total += descend(left | 1, mid, r)
        rollback(mark)
        return total

    return answer - descend(1, 0, nv)
