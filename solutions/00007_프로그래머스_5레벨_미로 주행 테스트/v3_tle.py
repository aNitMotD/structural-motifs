# 미로 주행 테스트 — V3 / 남은 영역의 직접 차감
# 구현: AI 활용
# 사용자 착안: 지도 밖뿐 아니라 겹치는 마름모에도 여집합·차집합 구조를 적용하여 겹침을 따로 처리.
# AI 구체화: 성공 조건의 교집합을 초기 후보로 두고, 실패 조건과의 교집합을 잘라 최대 네 개의 서로소 조각만 남김.
# 시간 초과 및 실행 중단; 분할 조각 수가 늘어날 수 있다.
# 원본의 실행 로직 및 docstring은 변경하지 않았다.

"""Experimental disjoint-complement approach to Programmers '미로 주행 테스트'.

Exact, but NOT worst-case efficient.  Every failed diamond subtracts its rotated
rectangle from the current disjoint set of eligible rectangles.  Each subtraction
keeps at most four pieces and never double-counts overlaps.
"""

# 지도 경계·홀짝 제약을 반영한 격자점 개수 계산.
def _count_rect(n, m, a, b, c, d):
    """Integer x,y in [0,n]x[0,m], a<=x+y<=b, c<=x-y<=d."""
    a = max(a, 0)
    b = min(b, n + m)
    c = max(c, -m)
    d = min(d, n)
    if a > b or c > d:
        return 0

    # 원래 지도와 현재 V 구간을 모두 만족하는 v의 상·하한.
    def bounds(u):
        return max(c, -u, u - 2*m), min(d, u, 2*n - u)

    # 상한과 하한을 결정하는 선형식은 다음 경계점에서만 바뀐다.
    # 경계점으로 나눈 각 구간에서 행별 개수는
    # u의 홀짝별로 등차수열을 이룬다.
    cuts = {a, b + 1}
    for t in (m, n, -c, c + 2*m, d, 2*n-d):
        for k in (t, t+1):
            if a < k <= b:
                cuts.add(k)
    cuts = sorted(cuts)

    def rows(u):
        lo, hi = bounds(u)
        lo += (u - lo) & 1  # u와 v의 홀짝이 같아야 원래 정수 좌표이다.
        return max(0, (hi - lo)//2 + 1)

    total = 0
    for i in range(len(cuts) - 1):
        left, right = cuts[i], cuts[i + 1] - 1
        if left > right:
            continue
        # lo<=hi 성립 여부가 선형 구간 안에서 바뀌면 그 지점도 분할한다.
        l0, h0 = bounds(left)
        l1, h1 = bounds(right)
        ok0, ok1 = l0 <= h0, l1 <= h1
        if ok0 != ok1:
            lo, hi = left, right
            if ok0:
                while lo < hi:
                    mid = (lo + hi + 1)//2
                    if bounds(mid)[0] <= bounds(mid)[1]:
                        lo = mid
                    else:
                        hi = mid-1
                right = lo
            else:
                while lo < hi:
                    mid = (lo+hi)//2
                    if bounds(mid)[0] <= bounds(mid)[1]:
                        hi = mid
                    else:
                        lo = mid+1
                left = lo
        elif not ok0:
            continue

        for parity in (0, 1):
            first = left + ((left - parity) & 1)
            if first > right:
                continue
            count = (right - first)//2 + 1
            initial = rows(first)
            if count == 1:
                total += initial
            else:
                step = rows(first+2) - initial
                total += count*initial + step*count*(count-1)//2
    return total


# 성공 조건의 교집합과 실패 조건의 제외 영역을 구성한다. 좌표변환 후에도 지도 경계 및 정수점의 홀짝 조건이 필요하다.
def solution(n, m, tests):
    # 변환 좌표에서 성공 마름모들의 교집합을 먼저 구한다.
    u_lo, u_hi = 0, n+m
    v_lo, v_hi = -m, n
    failures = []
    for x, y, dist, flag in tests:
        u, v = x+y, x-y
        if flag == 1:
            u_lo = max(u_lo, u-dist)
            u_hi = min(u_hi, u+dist)
            v_lo = max(v_lo, v-dist)
            v_hi = min(v_hi, v+dist)
        else:
            failures.append((u-dist, u+dist, v-dist, v+dist))

    if u_lo > u_hi or v_lo > v_hi:
        return 0

    # 서로 겹치지 않는 남은 후보 직사각형 목록.
    # 각 실패 조건은 현재 잔여 영역과의 교집합만 제거한다.
    remaining = [(u_lo, u_hi, v_lo, v_hi)]
    for a, b, c, d in failures:
        a = max(a, u_lo); b = min(b, u_hi)
        c = max(c, v_lo); d = min(d, v_hi)
        if a > b or c > d:
            continue
        new = []
        append = new.append
        for x1, x2, y1, y2 in remaining:
            ia, ib = max(a, x1), min(b, x2)
            ic, id_ = max(c, y1), min(d, y2)
            if ia > ib or ic > id_:
                append((x1,x2,y1,y2))
                continue
            # 직사각형에서 교집합을 빼고 남은 최대 네 개의 서로소 조각.
            if x1 < ia:
                append((x1, ia-1, y1, y2))
            if ib < x2:
                append((ib+1, x2, y1, y2))
            if y1 < ic:
                append((ia, ib, y1, ic-1))
            if id_ < y2:
                append((ia, ib, id_+1, y2))
        remaining = new
        if not remaining:
            return 0

    return sum(_count_rect(n, m, *rect) for rect in remaining)
