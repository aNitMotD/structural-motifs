# 조합한 기존 문제:
# - 안티세포: 공집합 초기값 및 경우의 수 누적
# - 리프 노드 수 최대화: 제한된 자원(쿼리 횟수) 분배
# - 미로 주행 테스트: 정수 좌표쌍 중첩 집계
# - 스마트한 프로도: 인접 조건 기반 연결 성분 분리 및 순차 처리

# 사용자 제안: 전체 경우의 수 선집계, 미로 주행의 중첩 처리,
#              스마트한 프로도의 비인접 조건을 반대로 활용한 연결 관계.
# AI 구현: 목표값별 쿼리 영역, 포함-배제 및 지수생성함수(EGF)로 결합.
# 당시 제출 결과: 전체 통과.

MOD = 998244353


def solution(q, a):
    n = len(a)

    # 1. 미로 주행의 전체 선집계 관계: 목표 배열을 초과하지 않는 쿼리 수 계산.
    total = 0
    for l in range(n):
        low = a[l]
        for r in range(l, n):
            low = min(low, a[r])
            total += low

    # 2. 프로도의 인접 관계 활용: 동일 목표값 + 작은 값으로 끊기지 않는 연결 성분.
    # 실제 배열의 연속한 인덱스에 한정하지 않고, 같은 유효 범위를 갖는 위치를 묶음.
    groups = {}
    for i, h in enumerate(a):
        l = r = i
        while l > 0 and a[l - 1] >= h:
            l -= 1
        while r + 1 < n and a[r + 1] >= h:
            r += 1
        groups.setdefault((h, l, r), []).append(i)

    # 각 성분을 충족시키려면 적어도 하나의 쿼리가 필요
    if len(groups) > q:
        return 0

    # 3. AI의 수학적 결합 방식: exp(x*z)의 q차 절단으로 쿼리 횟수별 계수 구성.
    fact = [1] * (q + 1)
    inv = [0] * (q + 1)
    inv[1] = 1
    for i in range(1, q + 1):
        fact[i] = fact[i - 1] * i % MOD
        if i > 1:
            inv[i] = MOD - MOD // i * inv[MOD % i] % MOD

    def exp_series(x):
        x %= MOD
        out = [1] * (q + 1)
        for i in range(1, q + 1):
            out[i] = out[i - 1] * x * inv[i] % MOD
        return out

    def add_product(out, p, s, sign):
        # q차까지만 합산. 쿼리 횟수 자원 분배를 계수곱으로 처리.
        for i, v in enumerate(p):
            if v:
                v *= sign
                for j in range(q - i + 1):
                    out[i + j] += v * s[j]

    result = exp_series(total)

    # 4. 성분별 미달 조건의 포함-배제
    for (_, l, r), positions in groups.items():
        # 안티세포의 공집합 초기값 관계: 미달 지점을 선택하지 않은 항 1.
        empty = [1] + [0] * q
        component = empty.copy()
        states = [(l - 1, empty)]

        for p in positions:
            cur = [0] * (q + 1)
            # 마지막 미달 지점이 같은 부분집합의 부호 있는 계수를 누적.
            # 중첩 계산을 위해 각 부분집합의 직전 선택 지점만 기억한다.
            for prev, poly in states:
                # 직전 직사각형까지의 합집합에 새로 추가되는 좌표쌍
                delta = (p - prev) * (r - p + 1)
                add_product(cur, poly, exp_series(-delta), -1)

            cur = [v % MOD for v in cur]
            states.append((p, cur))
            for i, v in enumerate(cur):
                component[i] = (component[i] + v) % MOD

        # 서로 다른 성분의 목표값 충족 쿼리 집합은 서로소이다.
        # 성분별 포함-배제 계수를 곱해 전체 q회에 대한 경우의 수로 결합.
        nxt = [0] * (q + 1)
        add_product(nxt, result, component, 1)
        result = [v % MOD for v in nxt]

    # 5. 순서가 구별되는 q개 쿼리의 경우의 수 복원
    return result[q] * fact[q] % MOD
