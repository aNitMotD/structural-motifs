# 문자열과 알파벳과 쿼리 — V1 / 고정 인덱스 및 하강식 카운트
# 구현: AI 활용
# 탐색 맥락: 스포방지의 문자열 인덱스 및 상태 추적 인덱스, 미로주행 하강식 카운트를 결합.
# AI 구현: 원본 위치와 소속을 분리하고 사전 집계한 잔여량이 0일 때 탐색 종료. 당시 시간 초과.
# 원본의 실행 로직 및 docstring은 변경하지 않았다.

"""v1: 고정 문자 인덱스와 소속 상태 인덱스, 하강식 카운트.

모티브: Lv.1 스포 방지의 문자열 인덱스 및 상태 추적 인덱스.
미로주행 테스트의 하강식 카운트(잔여량 0에서 탐색 종료).
"""
from bisect import bisect_left


def solution(s, query):
    n = len(s)
    letters = [ord(c) - 97 for c in s]
    state = [0] * n
    positions = [[] for _ in range(26)]

    counts = {0: [0] * 26}
    sizes = {0: n}
    result = []

    # 초기 인덱스 및 카운트 구성
    for i, c in enumerate(letters):
        positions[c].append(i)
        counts[0][c] += 1

    for gid, q in enumerate(query, 1):
        args = q.split()
        op = args[0]

        # 1. 소속 비교
        if op == '1':
            x = int(args[1]) - 1
            y = int(args[2]) - 1

            result.append(
                'YES' if state[x] == state[y] else 'NO'
            )

        # 2. 동일 소속 내 지정 알파벳 분리
        elif op == '2':
            x = int(args[1]) - 1
            src = state[x]
            target = {ord(c) - 97 for c in args[2]}

            remaining = sum(
                counts[src][c] for c in target
            )

            if not remaining:
                continue

            moved = remaining
            new = [0] * 26

            for c in target:
                new[c] = counts[src][c]
                counts[src][c] = 0

            # 하강식 카운트
            for i, c in enumerate(letters):
                if state[i] == src and c in target:
                    state[i] = gid
                    remaining -= 1

                    if not remaining:
                        break

            counts[gid] = new
            sizes[gid] = moved
            sizes[src] -= moved

            if not sizes[src]:
                del counts[src], sizes[src]

        # 3. 지정 범위 내 알파벳 분리
        elif op == '3':
            x = int(args[1]) - 1
            end = int(args[2])
            target = {ord(c) - 97 for c in args[3]}

            # 범위 내 대상 문자 개수 사전 집계
            remaining = sum(
                bisect_left(positions[c], end)
                - bisect_left(positions[c], x)
                for c in target
            )

            if not remaining:
                continue

            moved = remaining
            new = [0] * 26

            # 하강식 카운트
            for i in range(x, end):
                c = letters[i]

                if c not in target:
                    continue

                src = state[i]
                state[i] = gid

                counts[src][c] -= 1
                sizes[src] -= 1
                new[c] += 1

                if not sizes[src]:
                    del counts[src], sizes[src]

                remaining -= 1
                if not remaining:
                    break

            counts[gid] = new
            sizes[gid] = moved

        # 4. 문자열 병합
        elif op == '4':
            x = int(args[1]) - 1
            y = int(args[2]) - 1

            # 먼저 생성된 문자열을 유지
            dst, src = sorted((state[x], state[y]))

            if dst == src:
                continue

            remaining = sizes[src]

            # 하강식 카운트
            for i, g in enumerate(state):
                if g == src:
                    state[i] = dst
                    remaining -= 1

                    if not remaining:
                        break

            for c in range(26):
                counts[dst][c] += counts[src][c]

            sizes[dst] += sizes[src]

            del counts[src], sizes[src]

        # 5. 최종 알파벳 구성 출력
        elif op == '5':
            for row in counts.values():
                result.append(
                    ' '.join(
                        f'{chr(c + 97)} {v}'
                        for c, v in enumerate(row)
                        if v
                    )
                )

    return result
