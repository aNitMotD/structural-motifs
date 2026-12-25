def solution(dist_limit, split_limit):
    answer = 1

    # 탐색 제안: 역순을 포함한 분배 순서 후보는 유지하고 노드 개수 전수 탐색은 제거한다.
    # AI 구현: 고정된 분배 선택에서 count를 잔여 자원과 현재 노드 수의 최솟값으로 계산한다.
    # 완전 분배 경로의 누적곱·부분합 모티브와 연결되며, 전체 트리를 직접 생성하지 않는다.
    def search(product, remaining, frontier, leaves):
        nonlocal answer

        answer = max(answer, leaves)

        if remaining == 0:
            return

        for k in (2, 3):
            next_product = product * k

            if next_product > split_limit:
                continue

            # V1의 count 반복문을 단일 계산식으로 대체한다.
            count = min(frontier, remaining)

            # 리프 증가량, 잔여 분배 노드 수, 다음 층의 노드 수를 갱신한다.
            next_leaves = leaves + count * (k - 1)
            next_remaining = remaining - count
            next_frontier = count * k

            search(
                next_product,
                next_remaining,
                next_frontier,
                next_leaves
            )

    search(1, dist_limit, 1, 1)

    return answer
