# 조합한 기존 문제:
# - 안티세포: 공집합에 대응하는 경우의 수 초기값 및 누적
# - 리프 노드 수 최대화: 제한된 자원(쿼리 횟수) 분배
# 사용자 착안: 결과가 변하지 않는 쿼리도 횟수를 소비하는 선택으로 포함.
# AI 구현: 목표값 도달 여부를 비트마스크로 압축하고 쿼리별 DP로 누적.
# 당시 제출 결과: 시간 초과.

from collections import Counter, defaultdict

MOD = 998244353


def solution(q, a):
    n = len(a)
    full = (1 << n) - 1

    # AI 구현: 구간 최솟값을 넘지 않는 쿼리만 목표 도달 마스크별로 선집계
    choices = Counter()

    for l in range(n):
        minimum = a[l]
        mask = 0

        for r in range(l, n):
            x = a[r]

            if x < minimum:
                minimum = x
                mask = 1 << r

            elif x == minimum:
                mask |= 1 << r

            # x가 구간 최솟값보다 작으면 어느 위치의 목표값도 새로 충족하지 않음.
            choices[0] += minimum - 1

            # 목표값 도달에 기여하는 쿼리
            choices[mask] += 1

    # 안티세포의 초기값 관계: 아직 쿼리를 소비하지 않은 상태를 1가지로 둠.
    dp = {0: 1}

    # 리프 노드의 자원 분배 관계: 쿼리를 정확히 q회 소비하며 경우의 수 누적
    # 전체 도달 상태의 조합이 증가해 시간 초과가 발생한 부분.
    for _ in range(q):
        nxt = defaultdict(int)

        for state, count in dp.items():
            for mask, weight in choices.items():
                if weight:
                    dest = state | mask

                    nxt[dest] = (
                        nxt[dest] + count * weight
                    ) % MOD

        dp = nxt

    return dp.get(full, 0)
