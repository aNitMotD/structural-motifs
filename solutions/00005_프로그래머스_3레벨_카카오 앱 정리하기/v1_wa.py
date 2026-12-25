# 카카오 앱 정리하기 — V1
# 구상: 작성자 — 앱별 좌표·크기, 경계 순환, 임시 좌표, 연쇄 충돌 구상
# 구현: AI 활용 — 이동한 앱을 moving 집합으로 제외하는 초기 구현. 예제 #2 오답.
# 당시 대화 기록의 실행 로직을 그대로 보존하였다.

def solution(board, commands):
    N = len(board)
    M = len(board[0])

    # 앱 ID별 위치 및 크기 추출
    def get_apps(board):
        bounds = {}

        for r in range(N):
            for c in range(M):
                app_id = board[r][c]

                if app_id == 0:
                    continue

                if app_id not in bounds:
                    bounds[app_id] = [r, c, r, c]
                else:
                    b = bounds[app_id]
                    b[0] = min(b[0], r)
                    b[1] = min(b[1], c)
                    b[2] = max(b[2], r)
                    b[3] = max(b[3], c)

        apps = {}

        for app_id, (r1, c1, r2, c2) in bounds.items():
            apps[app_id] = [
                r1,
                c1,
                r2 - r1 + 1,
                c2 - c1 + 1
            ]

        return apps

    # 이동 후 좌표 계산
    def move(app, direction):
        r, c, h, w = app

        if direction == 1:
            c += 1
            if c + w > M:
                c = 0

        elif direction == 2:
            r += 1
            if r + h > N:
                r = 0

        elif direction == 3:
            c -= 1
            if c < 0:
                c = M - w

        elif direction == 4:
            r -= 1
            if r < 0:
                r = N - h

        return [r, c, h, w]

    # 두 앱의 영역 충돌 여부
    def overlap(a, b):
        ar, ac, ah, aw = a
        br, bc, bh, bw = b

        return (
            ar < br + bh and
            ar + ah > br and
            ac < bc + bw and
            ac + aw > bc
        )

    apps = get_apps(board)

    # 명령 순서대로 처리
    for app_id, direction in commands:

        # 이번 명령으로 이동하는 앱 집합
        moving = {app_id}

        # 이동 후 임시 좌표
        temp = {
            app_id: move(apps[app_id], direction)
        }

        # 새 충돌 대상이 없어질 때까지 탐색
        queue = [app_id]

        while queue:
            current = queue.pop()

            for other_id, other_app in apps.items():

                if other_id in moving:
                    continue

                # 이동 후 영역과 기존 영역 비교
                if overlap(temp[current], other_app):

                    moving.add(other_id)

                    temp[other_id] = move(
                        other_app,
                        direction
                    )

                    queue.append(other_id)

        # 모든 충돌 대상의 위치를 한 번에 갱신
        for moving_id in moving:
            apps[moving_id] = temp[moving_id]

    # 최종 배열 재구성
    answer = [[0] * M for _ in range(N)]

    for app_id, (r, c, h, w) in apps.items():
        for i in range(r, r + h):
            for j in range(c, c + w):
                answer[i][j] = app_id

    return answer
