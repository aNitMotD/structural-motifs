# 미로 주행 테스트 — V14 / 겹침 가능성에 따른 상태 상속
# 구현: AI 활용
# 사용자 제안: 롤백의 위치와 U,V 좌표 관계 확인 후 겹침과 비겹침 분리 및 기존 수식의 정보 활용.
# AI 구체화: v12의 V축 서브트리 U 최소·최대 경계를 이용해 자손과 겹칠 가능성이 있는 범위만 상태 변경; 조상 차감 여부 참조 및 독립 영역의 경계 공식 계산.
# 테스트 23, 24, 27, 29 시간 초과. 판별 추가 비용도 발생하므로 v12로 복귀.
# 원본의 실행 로직 및 docstring은 변경하지 않았다.

"""v14: overlap-aware state inheritance using existing V-subtree bounds."""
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

    # x+y <= U, x-y <= V를 만족하는 제1사분면 좌표 개수.
    # x-y <= -k인 경우 y=x+k+z로 두면 2*x+z <= U-k.
    def half(t):
        if t < 0: return 0
        q = t >> 1
        return (q + 1) * (t + 1 - q)

    def band(U, a, b):
        if U < 0: return 0
        # 두 사분면 누적 개수의 차이며 삼각수 항은
        # V 경계가 모두 0의 같은 쪽에 있을 때 상쇄된다.
        if b < 0: return half(U + b) - half(U + a - 1)
        if a > 0: return half(U - a) - half(U - b - 1)
        return (U + 1) * (U + 2) // 2 - half(U - b - 1) - half(U + a - 1)

    # 변환 좌표에서 직사각형의 원래 격자점 개수를 수식으로 계산한다.
    def rectangle_count(L, R, a, b):
        if L > R or a > b: return 0
        # 직사각형이 원래 격자 내부에 완전히 포함되면 홀짝만 고려한다.
        if L >= max(-a, b) and R <= min(2*m+a, 2*n-b):
            p, q = R-L+1, b-a+1
            return (p*q + (p & q & 1)*(1-2*((L ^ a) & 1))) // 2
        # x<=n, y<=m 조건은 포함·배제로 반영하고 이동 시 홀짝 관계는 유지된다.
        lo = L - 1
        total = band(R, a, b) - band(lo, a, b)
        nx, my = n + 1, m + 1
        if R >= nx:
            total -= band(R-nx, a-nx, b-nx) - band(lo-nx, a-nx, b-nx)
        if R >= my:
            total -= band(R-my, a+my, b+my) - band(lo-my, a+my, b+my)
        # R <= n+m이므로 두 경계를 모두 벗어난 교차 영역은 비어 있다.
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

    # 자손이 상속된 제외 상태의 영향을 받을 수 있는 범위는
    # 서브트리의 U 최소·최대 범위 내부이다. 이 범위에는 빈 구간도 있을 수 있다.
    sublo = [uhi + 1] * len(intervals)
    subhi = [ulo] * len(intervals)
    # 서브트리의 U 최소·최대 경계를 집계한다. 실제 합집합과 동일하지 않으므로 겹침 가능성에 대한 보수적 경계이다.
    def bounds(k, l, r):
        runs = intervals[k]
        a, b = (runs[0], runs[-1]) if runs else (uhi + 1, ulo)
        if r - l > 1:
            mid = (l + r) >> 1
            left = k << 1
            if live[left]:
                c, d = bounds(left, l, mid)
                if c < a: a = c
                if d > b: b = d
            if live[left | 1]:
                c, d = bounds(left | 1, mid, r)
                if c < a: a = c
                if d > b: b = d
        sublo[k], subhi[k] = a, b
        return a, b
    bounds(1, 0, nv)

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

    # 필요한 자손 상속 상태만 변경하며 복원 정보를 유지한다.
    def clear(k, l, r, a, b):
        e, o = ec[k], oc[k]
        if not (e or o): return
        if a <= l and r <= b:
            undo.append((k, e, es[k], o, os[k]))
            ec[k] = es[k] = oc[k] = os[k] = 0
            return
        mid = (l + r) >> 1
        left = k << 1; right = left | 1
        if a < mid: clear(left, l, mid, a, b)
        if b > mid: clear(right, mid, r, a, b)
        ne = ec[left] + ec[right]; no = oc[left] + oc[right]
        if ne != e or no != o:
            undo.append((k, e, es[k], o, os[k]))
            ec[k] = ne; es[k] = es[left] + es[right]
            oc[k] = no; os[k] = os[left] + os[right]

    # 형제 탐색이 독립적이도록 이번 탐색에서 변경한 U 상태를 복원한다. 이미 누적한 차감 개수는 되돌리지 않는다.
    def rollback(mark):
        while len(undo) > mark:
            k, e, se, o, so = undo.pop()
            ec[k] = e; es[k] = se; oc[k] = o; os[k] = so

    # 조상 상태와 겹치는지, 자손에 영향을 줄 수 있는지에 따라 직접 계산·조회·상태 변경을 분리한다.
    def removed(runs, a, b, dl, dh, al, ah):
        # 자손 U 범위와 교차하는 구간만 상태에 저장한다.
        # 그 외 조각은 읽기 전용으로 처리한다. 상속 범위와 분리되어 있으면
        # U 트리 조회도 없이 격자점 개수를 직접 계산할 수 있다.
        pieces = []
        direct = 0
        for t in range(0, len(runs), 2):
            start, end = runs[t], runs[t+1]
            if start >= dh or end <= dl or dl >= dh:
                chunks = ((start, end, False),)
            else:
                p, q = max(start, dl), min(end, dh)
                chunks = ((start, p, False), (p, q, True), (q, end, False))
            for p, q, write in chunks:
                if p >= q: continue
                if al >= ah or p >= ah or q <= al:
                    direct += rectangle_count(p, q - 1, a, b)
                    if write: clear(1, 0, nu, ui[p], ui[q])
                else:
                    pieces.append((p, q, write))
        if not pieces: return direct
        lo, hi = pieces[0][0], pieces[-1][1]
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
        for start, end, write in pieces:
            if not (ec[1] or oc[1]): break
            while points[i + 1] <= start: i += 1
            j = i
            while points[j + 1] < end: j += 1
            ql, qr = ui[start], ui[end]
            if not write:
                total += read(1, 0, nu, ql, qr, i, j)
            elif i == j:
                ae, be, ao, bo = get(i)
                total += 2 * erase(1, 0, nu, ql, qr, ae, be, ao, bo)
            else:
                total += erase_multi(1, 0, nu, ql, qr, i, j)
            i = j
        return direct + total // 2

    # V축을 하향 탐색하며 필요 구간만 차감하고 합산한다.
    def descend(k, l, r, al, ah):
        if not live[k] or not (ec[1] or oc[1]): return 0
        mark = len(undo)
        runs = intervals[k]
        dl, dh = uhi + 1, ulo
        left = k << 1
        if r - l > 1:
            dl = min(sublo[left], sublo[left | 1])
            dh = max(subhi[left], subhi[left | 1])
        total = removed(runs, ys[l], ys[r] - 1, dl, dh, al, ah) if runs else 0
        if runs and len(undo) > mark:
            al = min(al, max(runs[0], dl))
            ah = max(ah, min(runs[-1], dh))
        if r - l > 1 and (ec[1] or oc[1]):
            mid = (l + r) >> 1
            if live[left]: total += descend(left, l, mid, al, ah)
            if live[left | 1]: total += descend(left | 1, mid, r, al, ah)
        rollback(mark)
        return total

    return answer - descend(1, 0, nv, uhi + 1, ulo)
