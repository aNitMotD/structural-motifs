# 카카오 앱 정리하기 — V5
# 구상: 작성자 — 빈 공간에 따른 전파 중단, 경계 순환, 앱별 독립 상태, 방향 통일
# 구현: AI 활용 — 방향별 좌표 정규화, gap과 필요 이동량 전파, fit 경계 보정. 전체 채점 통과.
# 당시 대화 기록의 실행 로직을 그대로 보존하였다.

from collections import deque

def solution(board, commands):
    H, W = len(board), len(board[0])

    # 앱별 위치와 크기 추출
    bounds = {}

    for r, row in enumerate(board):
        for c, app_id in enumerate(row):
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

    apps = {
        app_id: (r1, c1, r2-r1+1, c2-c1+1)
        for app_id, (r1, c1, r2, c2) in bounds.items()
    }

    # 명령 처리
    for target, direction in commands:

        ids = list(apps)

        horizontal = direction in (1, 3)
        limit = W if horizontal else H

        start = {}
        size = {}
        cross = {}

        # 네 방향을 하나의 증가 방향으로 변환
        for app_id, (r, c, h, w) in apps.items():

            if direction == 1:
                p = c
            elif direction == 3:
                p = W - c - w
            elif direction == 2:
                p = r
            else:
                p = H - r - h

            start[app_id] = p
            size[app_id] = w if horizontal else h
            cross[app_id] = (
                (r, h) if horizontal else (c, w)
            )

        # 앱 사이의 거리 관계
        edges = {app_id: [] for app_id in ids}

        for a in ids:
            a_pos, a_size = cross[a]

            for b in ids:
                if a == b:
                    continue

                b_pos, b_size = cross[b]

                # 이동 방향에 수직인 영역이 겹치는가?
                if (
                    a_pos < b_pos + b_size
                    and b_pos < a_pos + a_size
                ):
                    gap = (
                        start[b] - start[a] - size[a]
                    ) % limit

                    edges[a].append((b, gap))

        # 앱별 임시 이동량
        moved = {app_id: 0 for app_id in ids}

        # 앱 전체가 경계를 넘으면 반대편으로 배치
        def fit(app_id, distance):
            position = start[app_id] + distance

            offset = position % limit

            if offset > limit - size[app_id]:
                position += limit - offset

            return position - start[app_id]

        # 최초 앱 이동
        moved[target] = fit(target, 1)

        queue = deque([target])
        pending = {target}

        # 연쇄 충돌 처리
        while queue:
            current = queue.popleft()
            pending.remove(current)

            for other, gap in edges[current]:

                required = moved[current] - gap

                if required <= moved[other]:
                    continue

                next_move = fit(other, required)

                moved[other] = next_move

                if other not in pending:
                    queue.append(other)
                    pending.add(other)

        # 앱별 임시 이동량을 실제 좌표에 반영
        for app_id, (r, c, h, w) in apps.items():

            p = (
                start[app_id] + moved[app_id]
            ) % limit

            if direction == 1:
                c = p
            elif direction == 3:
                c = W - p - w
            elif direction == 2:
                r = p
            else:
                r = H - p - h

            apps[app_id] = (r, c, h, w)

    # 최종 보드 재구성
    answer = [[0] * W for _ in range(H)]

    for app_id, (r, c, h, w) in apps.items():
        for y in range(r, r + h):
            for x in range(c, c + w):
                answer[y][x] = app_id

    return answer
