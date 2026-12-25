from functools import lru_cache

def solution(dist_limit, split_limit):

    # 탐색 모티브: 분배 인수의 누적곱과 전체 분배 노드 제한을 함께 적용한다.
    # AI 구현: 가능한 분배 순서와 단계별 노드 개수를 재귀적으로 탐색한다.
    @lru_cache(None)
    def search(remaining, frontier, product):
        best = 0

        for k in (2, 3):
            if product * k > split_limit:
                continue

            max_count = min(frontier, remaining)

            # 분배할 노드 개수를 하나씩 나열하는 초기 구현(당시 시간 초과 발생).
            for count in range(1, max_count + 1):
                # 분배 노드 하나를 k개로 확장하면 리프 수는 k-1개 증가한다.
                gain = count * (k - 1)

                result = search(
                    remaining - count,
                    count * k,
                    product * k
                )

                best = max(best, gain + result)

        return best

    answer = 1 + search(dist_limit, 1, 1)
    return answer
