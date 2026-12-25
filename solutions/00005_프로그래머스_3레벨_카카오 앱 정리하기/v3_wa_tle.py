# 카카오 앱 정리하기 — V3
# 구상: 작성자 — 한 칸 이동, 연쇄 충돌 종료 조건, 좌우·상하 동일 원리
# 구현: AI 활용 — 재귀 대신 deque를 사용하고 겹침 해소까지 한 칸씩 이동. 채점 오답 및 시간 초과.
# 당시 대화 기록의 실행 로직을 그대로 보존하였다.

from collections import deque

def solution(board, commands):
    N = len(board)
    M = len(board[0])

    # 앱별 좌표와 크기 추출
    apps = {}

    for r in range(N):
        for c in range(M):
            app_id = board[r][c]

            if app_id == 0:
                continue

            if app_id not in apps:
                apps[app_id] = [r, c, r, c]
            else:
                a = apps[app_id]
                a[0] = min(a[0], r)
                a[1] = min(a[1], c)
                a[2] = max(a[2], r)
                a[3] = max(a[3], c)

    for app_id, (r1, c1, r2, c2) in apps.items():
        apps[app_id] = [
            r1,
            c1,
            r2 - r1 + 1,
            c2 - c1 + 1
        ]

    # 앱을 한 칸 이동
    def move(app, direction):
        r, c, h, w = app

        if direction == 1:
            c = 0 if c + w == M else c + 1

        elif direction == 2:
            r = 0 if r + h == N else r + 1

        elif direction == 3:
            c = M - w if c == 0 else c - 1

        elif direction == 4:
            r = N - h if r == 0 else r - 1

        return [r, c, h, w]

    # 두 앱의 점유 영역이 겹치는지 검사
    def overlap(a, b):
        ar, ac, ah, aw = a
        br, bc, bh, bw = b

        return (
            ar < br + bh and
            br < ar + ah and
            ac < bc + bw and
            bc < ac + aw
        )

    # 명령 처리
    for target, direction in commands:

        # 최초 앱을 한 칸 이동
        apps[target] = move(apps[target], direction)

        queue = deque([target])

        while queue:
            current = queue.popleft()

            # 이동 방향의 공간적 위치를 기준으로 정렬
            if direction in (1, 3):
                ordered = sorted(
                    apps,
                    key=lambda k: apps[k][1]
                )
            else:
                ordered = sorted(
                    apps,
                    key=lambda k: apps[k][0]
                )

            for other in ordered:
                if other == current:
                    continue

                # 겹치는 동안 다른 앱을 한 칸씩 밀기
                while overlap(apps[current], apps[other]):
                    apps[other] = move(
                        apps[other],
                        direction
                    )

                    # 이동한 앱도 연쇄 충돌 확인 대상
                    queue.append(other)

    # 최종 보드 재구성
    answer = [[0] * M for _ in range(N)]

    for app_id, (r, c, h, w) in apps.items():
        for i in range(r, r + h):
            for j in range(c, c + w):
                answer[i][j] = app_id

    return answer
