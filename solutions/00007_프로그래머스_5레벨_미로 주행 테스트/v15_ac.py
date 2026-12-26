# 미로 주행 테스트 — V15 / 시작·종료 이벤트의 상태 전이 집계
# 구현: AI 활용
# 탐색 맥락: 사용자가 v12 전면 재분석을 요청하고 AI가 제안한 A1/A2/A3/B1/C1 결합을 검토해 채택. 기존 도형 경계, 차집합, 카운트 증감, 제약 유지 구조와 연결.
# AI 구체화: V 시작·종료 이벤트만 저장하고 U 트리에서 0↔양수 커버리지 전이에 따른 누적함수 차분만 집계. 홀짝 통계 네 개를 전체 개수·합·홀수 개수로 압축.
# 당시 전체 31개 테스트 통과. 기존 이중 트리·롤백을 제거한 제출 버전.
# 원본의 실행 로직 및 docstring은 변경하지 않았다.

"""v15: single-axis sweep, integrate only 0 <-> positive coverage changes.

All coordinates and endpoints are integers. Rectangles are half-open.
A node stores the count, sum and odd-count of its currently uncovered U
coordinates; its own cover counter is kept separately from descendants.
"""
from bisect import bisect_left, bisect_right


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
    end_u = uhi + 1
    two_n = n * 2
    two_m = m * 2

    # G(u,t)는 U=u이고 V<t인 원래 격자의 유효 정수 좌표 개수.
    # q=t-1로 두면 각 분할 구간에서 2G=s*u+c+p*(u&1)이다.
    # 유효 x 범위: max(0,u-m) <= x <= min(n,u,(u+q)//2).
    # V 이벤트 위치 t의 누적함수 2G를 구간별 선형식과 홀짝 보정으로 직접 구한다.
    def pieces(t):
        q = t - 1
        lo = max(ulo, -q)
        hi = min(end_u, q + two_m + 1)
        if lo >= hi:
            return [ulo, end_u], [(0, 0, 0)]
        cuts = [lo, hi]
        if lo < m < hi: cuts.append(m)
        if q >= n:
            if lo < n < hi: cuts.append(n)
        else:
            if lo < q < hi: cuts.append(q)
            c = two_n - q
            if lo < c < hi: cuts.append(c)
        cuts = sorted(set(cuts))
        coef = []
        for a in cuts[:-1]:
            if q >= n:
                s, c, p = (2, 2, 0) if a < n else (0, two_n + 2, 0)
            elif a < q:
                s, c, p = 2, 2, 0
            elif a < two_n - q:
                parity = q & 1
                s, c, p = 1, q + 2 - parity, 2 * parity - 1
            else:
                s, c, p = 0, two_n + 2, 0
            if a >= m:
                s -= 2; c += two_m
            coef.append((s, c, p))
        if lo > ulo:
            cuts.insert(0, ulo); coef.insert(0, (0, 0, 0))
        if hi < end_u:
            cuts.append(end_u); coef.append((0, 0, 0))
        return cuts, coef

    def full_weight(a, b, s, c, p):
        length = b - a
        return s * ((a + b - 1) * length // 2) + c * length + p * ((b // 2) - (a // 2))

    # 초기 성공 후보 영역 개수를 구하기 위한 누적함수 집계.
    def initial(t):
        cuts, coef = pieces(t)
        return sum(full_weight(a, b, *cf) for a, b, cf in zip(cuts, cuts[1:], coef))

    answer = (initial(vhi + 1) - initial(vlo)) // 2
    if not answer:
        return 0
    events = []
    us = {ulo, end_u}
    for a, b, c, d in neg:
        a = max(ulo, a); b = min(uhi, b)
        c = max(vlo, c); d = min(vhi, d)
        if a > b or c > d:
            continue
        # 연속 좌표 영역에서의 교차 필요조건을 이용한다.
        # 직사각형이 이 U 범위와 교차하지 않으면 정수점도 존재하지 않는다.
        a = max(a, c, -d)
        b = min(b, two_m + d, two_n - c)
        if a > b:
            continue
        if a == ulo and b == uhi and c == vlo and d == vhi:
            return 0
        b += 1; d += 1
        us.add(a); us.add(b)
        events.append((c, 1, a, b)); events.append((d, -1, a, b))
    if not events:
        return answer
    xs = sorted(us)
    index = {u: i for i, u in enumerate(xs)}
    events = [(t, delta, index[a], index[b]) for t, delta, a, b in events]
    del neg, us, index
    events.sort()
    nu = len(xs) - 1
    size = 4 * nu + 8
    cov = [0] * size
    cnt = [0] * size
    sm = [0] * size
    odd = [0] * size

    # U좌표 개수, 합, 홀수 개수를 저장한다. 커버 횟수는 별도 상태로 관리한다.
    def build(k, l, r):
        a, b = xs[l], xs[r]
        length = b - a
        cnt[k] = length
        sm[k] = (a + b - 1) * length // 2
        odd[k] = b // 2 - a // 2
        if r - l > 1:
            mid = (l + r) >> 1
            left = k << 1
            build(left, l, mid); build(left | 1, mid, r)
    build(1, 0, nu)

    cuts, coef = [], []

    # 현재 미커버 U좌표에 대한 2G 가중치 합. 선형 구간에서는 세 통계로 직접 계산한다.
    def weight(k, l, r):
        length = cnt[k]
        if not length:
            return 0
        a, b = xs[l], xs[r]
        i = bisect_right(cuts, a) - 1
        if b <= cuts[i + 1]:
            s, c, p = coef[i]
            return s * sm[k] + c * length + p * odd[k]
        if length == b - a:
            total = 0
            while a < b:
                e = min(b, cuts[i + 1])
                total += full_weight(a, e, *coef[i])
                a = e; i += 1
            return total
        mid = (l + r) >> 1
        left = k << 1
        return weight(left, l, mid) + weight(left | 1, mid, r)

    # 0↔양수 전이에서만 누적함수 기여를 반영한다. 상위 커버로 가려진 노드도 상태는 갱신하되 현재 기여는 생략한다.
    def update(k, l, r, ql, qr, delta, visible):
        cover = cov[k]
        if ql <= l and r <= qr:
            cov[k] = cover + delta
            if delta == 1:
                if cover:
                    return 0
                value = -weight(k, l, r) if visible else 0
                cnt[k] = sm[k] = odd[k] = 0
                return value
            if cover > 1:
                return 0
            if r - l == 1:
                a, b = xs[l], xs[r]
                length = b - a
                cnt[k] = length
                sm[k] = (a + b - 1) * length // 2
                odd[k] = b // 2 - a // 2
            else:
                left = k << 1; right = left | 1
                cnt[k] = cnt[left] + cnt[right]
                sm[k] = sm[left] + sm[right]
                odd[k] = odd[left] + odd[right]
            return weight(k, l, r) if visible else 0
        mid = (l + r) >> 1
        left = k << 1; right = left | 1
        value = 0
        child_visible = visible and not cover
        if ql < mid:
            value += update(left, l, mid, ql, qr, delta, child_visible)
        if qr > mid:
            value += update(right, mid, r, ql, qr, delta, child_visible)
        if not cover:
            cnt[k] = cnt[left] + cnt[right]
            sm[k] = sm[left] + sm[right]
            odd[k] = odd[left] + odd[right]
        return value

    # V축 시작·종료 이벤트만 순차 소비한다. 동일 위치의 계수는 재사용하며 차분 합으로 무효 영역을 계산한다.
    total = 0
    last = None
    for t, delta, a, b in events:
        if t != last:
            cuts, coef = pieces(t)
            last = t
        total += update(1, 0, nu, a, b, delta, True)
    return answer - total // 2
