# 미로 주행 테스트 — V10 / 소비형 순차 조회
# 구현: AI 활용
# 사용자 착안: a,b 출력하기에서 사용한 map()의 소비형 처리처럼 반복 조회를 줄이는 방식 검토. 실제 map() 호출을 추가한 구현은 아니다.
# AI 구체화: 각 수학적 분할 구간을 개별 탐색하지 않고 한 번의 트리 순회에서 해당 버킷에 통계를 분배.
# 시간 일부 감소, 신규 통과 없음. v8·v9는 완성 버전이 확인되지 않으며 기록 번호는 그대로 유지.
# 원본의 실행 로직 및 docstring은 변경하지 않았다.

"""v10: one-pass streaming bucket aggregation for consume() intervals."""
from bisect import bisect_right, bisect_left

# 성공 조건의 교집합과 실패 조건의 제외 영역을 구성한다. 좌표변환 후에도 지도 경계 및 정수점의 홀짝 조건이 필요하다.
def solution(n, m, tests):
    ulo, uhi = 0, n + m
    vlo, vhi = -m, n
    neg = []
    for x, y, d, flag in tests:
        u, v = x + y, x - y
        if flag:
            if u - d > ulo: ulo = u - d
            if u + d < uhi: uhi = u + d
            if v - d > vlo: vlo = v - d
            if v + d < vhi: vhi = v + d
        else:
            neg.append((u - d, u + d, v - d, v + d))
    if ulo > uhi or vlo > vhi:
        return 0

    events = []
    ys_set = {vlo, vhi + 1}
    for a, b, c, d in neg:
        a = max(ulo, a); b = min(uhi, b)
        c = max(vlo, c); d = min(vhi, d)
        if a <= b and c <= d:
            end = d + 1
            events.append((a, 1, c, end))
            events.append((b + 1, -1, c, end))
            ys_set.add(c); ys_set.add(end)
    ys = sorted(ys_set)
    index = {v: i for i, v in enumerate(ys)}
    # 좌표 압축 인덱스를 미리 대응시켜 이벤트당 이진 탐색 두 번을 생략한다.
    events = [(u, delta, index[c], index[d]) for u, delta, c, d in events]
    events.sort()
    ns = len(ys) - 1
    size = 4 * ns + 8
    cov = [0] * size
    ec = [0] * size; es = [0] * size
    oc = [0] * size; os = [0] * size
    # 갱신 중 재계산하지 않도록 불변 리프 통계를 캐싱한다.
    lec = [0] * ns; les = [0] * ns
    loc = [0] * ns; los = [0] * ns
    for i in range(ns):
        a, b = ys[i], ys[i + 1]
        first_e = a + (a & 1)
        first_o = a + (1 - (a & 1))
        ce = max(0, (b + 1 - first_e) // 2)
        co = max(0, (b + 1 - first_o) // 2)
        lec[i] = ce; les[i] = ce * (first_e + ce - 1)
        loc[i] = co; los[i] = co * (first_o + co - 1)

    def build(k, l, r):
        if r - l == 1:
            ec[k] = lec[l]; es[k] = les[l]
            oc[k] = loc[l]; os[k] = los[l]
            return
        mid = (l + r) >> 1
        left = k << 1
        build(left, l, mid)
        build(left | 1, mid, r)
        ec[k] = ec[left] + ec[left | 1]
        es[k] = es[left] + es[left | 1]
        oc[k] = oc[left] + oc[left | 1]
        os[k] = os[left] + os[left | 1]

    build(1, 0, ns)

    def update(k, l, r, a, b, delta):
        if a <= l and r <= b:
            cov[k] += delta
        else:
            mid = (l + r) >> 1
            left = k << 1
            if a < mid: update(left, l, mid, a, b, delta)
            if b > mid: update(left | 1, mid, r, a, b, delta)
        if cov[k]:
            ec[k] = 0; es[k] = 0; oc[k] = 0; os[k] = 0
        elif r - l == 1:
            ec[k] = lec[l]; es[k] = les[l]
            oc[k] = loc[l]; os[k] = los[l]
        else:
            left = k << 1
            ec[k] = ec[left] + ec[left | 1]
            es[k] = es[left] + es[left | 1]
            oc[k] = oc[left] + oc[left | 1]
            os[k] = os[left] + os[left | 1]

    def f(v, u):
        if u < 0 or abs(v) > u: return 0
        top = min(u, 2 * m + v, 2 * n - v)
        if top < abs(v): return 0
        return (top - abs(v)) // 2 + 1

    # map()에서 연상한 소비형 순차 처리: 트리 노드의 개수와 합을 해당 분할 버킷에 한 번의 순회로 분배한다.
    def consume(L, R):
        if L > R: return 0
        vstart = max(vlo, -R)
        vend = min(vhi, R)
        if vstart > vend: return 0
        lo = L - 1
        # c+1을 포함한 v5 분할 정책을 그대로 유지한다.
        cuts = {vstart, vend + 1}
        for u in (R, lo):
            for c in (-u, 0, u, n - m, u - 2 * m, 2 * n - u):
                if vstart < c <= vend: cuts.add(c)
                if vstart < c + 1 <= vend: cuts.add(c + 1)
        points = sorted(cuts)
        answer = 0
        # 관련 트리 노드의 통계를 한 번씩 순회해 해당 출력 버킷에 전달한다.
        # 반열린 구간으로 처리하며 c와 c+1 경계점을 유지한다.
        count = len(points) - 1
        batches = [[0, 0, 0, 0] for _ in range(count)]
        stack = [(1, 0, ns)]
        while stack:
            k, l, r = stack.pop()
            if (ec[k] == 0 and oc[k] == 0) or ys[r] <= points[0] or ys[l] >= points[-1]:
                continue
            start = max(ys[l], points[0]); end = min(ys[r], points[-1])
            if start >= end:
                continue
            i0 = bisect_right(points, start) - 1
            i1 = bisect_left(points, end) - 1
            if i0 == i1 and start == ys[l] and end == ys[r]:
                bucket = batches[i0]
                bucket[0] += ec[k]; bucket[1] += es[k]
                bucket[2] += oc[k]; bucket[3] += os[k]
                continue
            if r - l == 1:
                for j in range(i0, i1 + 1):
                    a = max(start, points[j]); b = min(end, points[j + 1])
                    if a >= b: continue
                    first_e = a + (a & 1)
                    first_o = a + (1 - (a & 1))
                    ce = max(0, (b + 1 - first_e) // 2)
                    co = max(0, (b + 1 - first_o) // 2)
                    bucket = batches[j]
                    bucket[0] += ce; bucket[1] += ce * (first_e + ce - 1)
                    bucket[2] += co; bucket[3] += co * (first_o + co - 1)
                continue
            mid = (l + r) >> 1
            stack.append((k << 1 | 1, mid, r))
            stack.append((k << 1, l, mid))
        for i in range(count):
            a, b = points[i], points[i + 1]
            ee, se, oo, so = batches[i]
            if ee:
                first = a + (a & 1)
                y0 = f(first, R) - f(first, lo)
                y2 = f(first + 2, R) - f(first + 2, lo)
                answer += y0 * ee + (y2 - y0) * ((se - first * ee) // 2)
            if oo:
                first = a + (1 - (a & 1))
                y0 = f(first, R) - f(first, lo)
                y2 = f(first + 2, R) - f(first + 2, lo)
                answer += y0 * oo + (y2 - y0) * ((so - first * oo) // 2)
        return answer

    ans = 0
    prev = ulo
    idx = 0
    total = len(events)
    while idx < total:
        u = events[idx][0]
        if prev < u and (ec[1] or oc[1]):
            ans += consume(prev, min(u - 1, uhi))
        while idx < total and events[idx][0] == u:
            _, delta, a, b = events[idx]
            update(1, 0, ns, a, b, delta)
            idx += 1
        prev = u
    if prev <= uhi and (ec[1] or oc[1]):
        ans += consume(prev, uhi)
    return ans
