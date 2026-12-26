# 미로 주행 테스트 — V6 / 이벤트 중복 및 캐시 실험
# 구현: AI 활용
# 사용자 착안: HDD 조각 모음 및 SSD TRIM과 유사한 불필요 작업 제거. 실제 저장장치 TRIM 명령을 구현하는 것은 아니다.
# AI 구체화: 동일 이벤트의 순변화량을 합치고 인덱스·리프 통계를 캐싱. 미래 종료 이벤트에서 복원해야 하므로 중복 커버 횟수는 유지한다.
# 시간 초과 유지, 일부 실행 시간과 메모리 증가. 이후 v5로 복귀.
# 원본의 실행 로직 및 docstring은 변경하지 않았다.

"""Experimental v6: v5 plus trimmed redundant event work.

Identical (u, v-interval) start/end events are coalesced, exact
coordinate indices are cached, and unmodified leaf statistics are cached.
All coverage multiplicities are retained: overlapping coverage cannot be
forgotten because a future removal may reveal a previously hidden interval.
This is a performance experiment, not a guaranteed AC solution.
"""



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
    ys = {vlo, vhi + 1}
    for a, b, c, d in neg:
        a = max(ulo, a); b = min(uhi, b)
        c = max(vlo, c); d = min(vhi, d)
        if a <= b and c <= d:
            events.append((a, 1, c, d + 1))
            events.append((b + 1, -1, c, d + 1))
            ys.add(c); ys.add(d + 1)
    events.sort()
    ys = sorted(ys)
    yi = {v: i for i, v in enumerate(ys)}
    # TRIM 연상에 따른 이벤트 병합: 동일 u·구간에서 순변화량만 처리한다.
    # 이후 종료 이벤트를 정확히 처리하기 위해 커버 횟수를 유지한다.
    compact = []
    for u, delta, c, d in events:
        compact.append((u, delta, yi[c], yi[d]))
    compact.sort(key=lambda e: (e[0], e[2], e[3]))
    events = []
    for ev in compact:
        if events and ev[0] == events[-1][0] and ev[2:] == events[-1][2:]:
            old = events.pop()
            new_delta = old[1] + ev[1]
            if new_delta:
                events.append((ev[0], new_delta, ev[2], ev[3]))
        else:
            events.append(ev)
    ns = len(ys) - 1
    length = ns * 4 + 8
    cov = [0] * length
    ec = [0] * length; es = [0] * length
    oc = [0] * length; os = [0] * length

    def stats(a, b):  # 반열린 구간 [a, b)
        a0 = a + (a & 1)
        a1 = a + (1 - (a & 1))
        c0 = max(0, (b + 1 - a0) // 2)
        c1 = max(0, (b + 1 - a1) // 2)
        return c0, c0 * (a0 + c0 - 1), c1, c1 * (a1 + c1 - 1)

    base_ec = [0] * length; base_es = [0] * length
    base_oc = [0] * length; base_os = [0] * length

    def build(k, l, r):
        if r - l == 1:
            ec[k], es[k], oc[k], os[k] = stats(ys[l], ys[r])
            base_ec[k], base_es[k], base_oc[k], base_os[k] = ec[k], es[k], oc[k], os[k]
        else:
            md = (l + r) // 2
            build(k * 2, l, md); build(k * 2 + 1, md, r)
            ec[k] = ec[k * 2] + ec[k * 2 + 1]
            es[k] = es[k * 2] + es[k * 2 + 1]
            oc[k] = oc[k * 2] + oc[k * 2 + 1]
            os[k] = os[k * 2] + os[k * 2 + 1]

    build(1, 0, ns)

    # 종료 이벤트의 복원을 위해 커버 횟수 자체는 정확하게 갱신한다.
    def update(k, l, r, a, b, delta):
        if a <= l and r <= b:
            cov[k] += delta
        else:
            mid = (l + r) // 2
            if a < mid: update(k * 2, l, mid, a, b, delta)
            if b > mid: update(k * 2 + 1, mid, r, a, b, delta)
        if cov[k]:
            ec[k] = es[k] = oc[k] = os[k] = 0
        elif l + 1 == r:
            ec[k], es[k], oc[k], os[k] = base_ec[k], base_es[k], base_oc[k], base_os[k]
        else:
            ec[k] = ec[k * 2] + ec[k * 2 + 1]
            es[k] = es[k * 2] + es[k * 2 + 1]
            oc[k] = oc[k * 2] + oc[k * 2 + 1]
            os[k] = os[k * 2] + os[k * 2 + 1]

    def query(k, l, r, a, b):
        if cov[k] or b <= ys[l] or ys[r] <= a:
            return 0, 0, 0, 0
        if a <= ys[l] and ys[r] <= b:
            return ec[k], es[k], oc[k], os[k]
        if r - l == 1:
            return stats(max(a, ys[l]), min(b, ys[r]))
        mid = (l + r) // 2
        if b <= ys[mid]: return query(k * 2, l, mid, a, b)
        if a >= ys[mid]: return query(k * 2 + 1, mid, r, a, b)
        e0, s0, o0, t0 = query(k * 2, l, mid, a, b)
        e1, s1, o1, t1 = query(k * 2 + 1, mid, r, a, b)
        return e0 + e1, s0 + s1, o0 + o1, t0 + t1

    def f(v, u):
        if u < 0 or abs(v) > u: return 0
        top = min(u, 2 * m + v, 2 * n - v)
        if top < abs(v): return 0
        return (top - abs(v)) // 2 + 1

    # 현재 이벤트 사이의 U 구간을 경계식과 홀짝 집계로 직접 계산한다.
    def consume(L, R):
        if L > R: return 0
        # f(v,R)-f(v,L-1)의 선형식은 이 경계점에서만 바뀐다.
        # 불필요한 조회를 피하기 위해 v를 가능한 범위로 제한한다.
        vstart = max(vlo, -R)
        vend = min(vhi, R)
        if vstart > vend: return 0
        lo = L - 1
        cuts = {vstart, vend + 1}
        for u in (R, lo):
            for c in (-u, 0, u, n - m, u - 2 * m, 2 * n - u):
                if vstart < c <= vend:
                    cuts.add(c)
                if vstart < c + 1 <= vend:
                    cuts.add(c + 1)
        points = sorted(cuts)
        ans = 0
        for i in range(len(points) - 1):
            a, b = points[i], points[i + 1]
            if a >= b: continue
            # 홀짝 통계를 한 번 조회하고 선형식을 직접 계산한다.
            ee, se, oo, so = query(1, 0, ns, a, b)
            if ee:
                first = a + (a & 1)
                y0 = f(first, R) - f(first, lo)
                y2 = f(first + 2, R) - f(first + 2, lo)
                ans += y0 * ee + (y2 - y0) * ((se - first * ee) // 2)
            if oo:
                first = a + (1 - (a & 1))
                y0 = f(first, R) - f(first, lo)
                y2 = f(first + 2, R) - f(first + 2, lo)
                ans += y0 * oo + (y2 - y0) * ((so - first * oo) // 2)
        return ans

    ans = 0
    prev = ulo
    idx = 0
    total = len(events)
    while idx < total:
        u = events[idx][0]
        if prev < u and (ec[1] or oc[1]):
            ans += consume(prev, min(u - 1, uhi))
        while idx < total and events[idx][0] == u:
            _, delta, c, d = events[idx]
            update(1, 0, ns, c, d, delta)
            idx += 1
        prev = u
    if prev <= uhi and (ec[1] or oc[1]):
        ans += consume(prev, uhi)
    return ans
