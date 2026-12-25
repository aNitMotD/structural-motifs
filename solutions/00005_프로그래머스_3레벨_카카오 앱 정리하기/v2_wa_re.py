# 카카오 앱 정리하기 — V2
# 구상: 작성자 — 이동 방향의 공통 인덱스 관리와 순환 후 재충돌 허용
# 구현: AI 활용 — moving 제한을 제거하고 순환 좌표와 재귀 충돌 재검사를 적용. 예제 실행 통과, 채점 오답·런타임 에러 및 장시간 실행으로 직접 중단.
# 당시 대화 기록의 실행 로직을 그대로 보존하였다.

def solution(board, commands):
    N = len(board)
    M = len(board[0])

    # 앱별 위치와 크기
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
        apps[app_id] = (
            r1, c1,
            r2 - r1 + 1,
            c2 - c1 + 1
        )

    # 명령별 이동
    for target, direction in commands:

        horizontal = direction in (1, 3)
        reverse = direction in (3, 4)

        limit = M if horizontal else N

        # 이동 방향을 기준으로 좌표를 통일
        position = {}
        size = {}
        cross = {}

        for app_id, (r, c, h, w) in apps.items():

            if horizontal:
                position[app_id] = (
                    M - c - w if reverse else c
                )
                size[app_id] = w
                cross[app_id] = (r, h)

            else:
                position[app_id] = (
                    N - r - h if reverse else r
                )
                size[app_id] = h
                cross[app_id] = (c, w)

        # 한 칸 이동. 경계를 넘으면 앱 전체를 반대편으로 이동
        def move_one(p, length):
            offset = p % limit

            if offset + length + 1 <= limit:
                return p + 1

            return p + limit - offset

        # 이동 방향에 수직인 영역이 겹치는지
        def cross_overlap(a, b):
            x1, h1 = cross[a]
            x2, h2 = cross[b]

            return x1 < x2 + h2 and x2 < x1 + h1

        # 순환 경계를 포함한 충돌 확인
        def overlap(a, b):
            if not cross_overlap(a, b):
                return []

            x = position[a]
            y = position[b]

            result = []
            base = (x - y) // limit

            for k in range(base - 1, base + 3):
                shifted = y + k * limit

                if (
                    x < shifted + size[b]
                    and shifted < x + size[a]
                ):
                    result.append(shifted)

            return result

        # 충돌한 앱을 밀어내고 연쇄 충돌 검사
        def push(app_id):
            for other_id in apps:

                if other_id == app_id:
                    continue

                collided = overlap(app_id, other_id)

                if not collided:
                    continue

                # 충돌한 앱의 순환 좌표를 맞춤
                position[other_id] = max(collided)

                # 충돌 영역에서 벗어날 때까지 이동
                while overlap(app_id, other_id):
                    position[other_id] = move_one(
                        position[other_id],
                        size[other_id]
                    )

                # 밀려난 앱이 다른 앱과 충돌하는지 확인
                push(other_id)

        # 명령 대상 앱 이동
        position[target] = move_one(
            position[target],
            size[target]
        )

        push(target)

        # 임시 좌표를 실제 보드 좌표로 변환
        for app_id, (r, c, h, w) in apps.items():
            p = position[app_id] % limit

            if horizontal:
                c = M - p - w if reverse else p
            else:
                r = N - p - h if reverse else p

            apps[app_id] = (r, c, h, w)

    # 최종 보드 생성
    answer = [[0] * M for _ in range(N)]

    for app_id, (r, c, h, w) in apps.items():
        for i in range(r, r + h):
            for j in range(c, c + w):
                answer[i][j] = app_id

    return answer
