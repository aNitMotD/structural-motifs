# 안티세포 — 최초 구현 및 통과
# 구상(작성자): 리프 노드 수 최대화의 부분집합·부분합, 완전수의 합산 관계,
# 카카오 앱 정리하기의 원본과 임시 상태 분리를 연결.
# 공집합 포함, 왼쪽부터 순차 진행, 인접 구간의 X/Y 합 비교,
# 합성 상태 유지 및 경우의 수 누적을 제안.
# 구현(AI 활용): 누적합과 키-값 대응으로 같은 합의 구간 경계를 찾고,
# 이진 탐색으로 이미 합성 가능한 구간인지 확인하며 DP로 경우의 수를 누적.
# 진법의 자리올림 및 공통 인수 제거는 탐색 중 연상한 관계이며
# 별도의 진법 변환이나 공통 인수 정규화는 적용하지 않았다.
# 실행 로직은 당시 최초 통과 코드와 동일하며 주석만 보강하였다.

from bisect import bisect_left
from array import array

MOD = 1_000_000_007


def count_cases(b):
    n = len(b)

    # 누적합: 구간의 합을 반복 합산하지 않고 경계 값의 차로 계산(AI 구현)
    prefix = [0] * (n + 1)

    # 누적합 -> 해당 위치
    positions = {0: 0}

    # 작성자의 temp 상태 분리 제안: 구간 자체 대신 합성 가능 시작 위치를 보관(AI 구현)
    temp = []

    # dp[i]: 처음 i개 원소까지의 합성 기록 개수
    dp = [0] * (n + 1)
    dp[0] = 1  # 작성자의 공집합 포함 구상: 합성하지 않은 기록부터 카운트

    for i, value in enumerate(b):

        prefix[i + 1] = prefix[i] + value
        positions[prefix[i + 1]] = i + 1

        # 원소 하나도 독립적인 세포
        starts = [i]

        idx = 0

        while idx < len(starts):
            right_start = starts[idx]
            idx += 1

            if right_start == 0:
                continue

            # 오른쪽 구간과 합이 같은 왼쪽 구간 탐색
            target_sum = (
                2 * prefix[right_start]
                - prefix[i + 1]
            )

            left_start = positions.get(target_sum)

            if left_start is None:
                continue

            # 왼쪽 구간도 하나의 세포로 합성 가능한가?
            previous = temp[right_start - 1]

            pos = bisect_left(previous, left_start)

            if (
                pos < len(previous)
                and previous[pos] == left_start
            ):
                starts.append(left_start)

        # 다음 계산에서 이진 탐색할 수 있도록 정렬
        starts.sort()

        # 앱 문제처럼 임시 상태를 별도로 보관
        temp.append(array("i", starts))

        # 작성자의 순차 카운트 구상: 시작 경계 이전의 경우의 수를 더하는 DP로 구현
        dp[i + 1] = sum(dp[start] for start in starts) % MOD

    return dp[n]


def solution(a, s):
    answer = []
    offset = 0

    for length in s:
        b = a[offset:offset + length]

        answer.append(count_cases(b))

        offset += length

    return answer
