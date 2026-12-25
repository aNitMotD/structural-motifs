# 카카오 앱 정리하기 — V4
# 구상: 작성자 — 덱 활용과 앱별 독립 temp 영역을 통한 예외 처리
# 구현: AI 활용 — 이동 전후 점유 좌표 집합을 별도로 관리하고 반복 충돌을 검사. 채점 오답 및 시간 초과.
# 당시 대화 기록의 실행 로직을 그대로 보존하였다.

from collections import deque

def solution(board, commands):
    rows, cols = len(board), len(board[0])

    # 1. 앱별 위치 및 크기 추출
    bounds = {}

    for r, line in enumerate(board):
        for c, app_id in enumerate(line):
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
        app_id: (
            top,
            left,
            bottom - top + 1,
            right - left + 1
        )
        for app_id, (top, left, bottom, right) in bounds.items()
    }

    # 2. 앱이 점유하는 좌표 집합
    def cells(rect):
        r, c, h, w = rect

        return {
            (y, x)
            for y in range(r, r + h)
            for x in range(c, c + w)
        }

    # 3. 앱을 한 칸 이동
    def step(rect, direction):
        r, c, h, w = rect

        if direction == 1:
            c = c + 1 if c + w < cols else 0

        elif direction == 2:
            r = r + 1 if r + h < rows else 0

        elif direction == 3:
            c = c - 1 if c > 0 else cols - w

        else:
            r = r - 1 if r > 0 else rows - h

        return (r, c, h, w)

    # 4. 명령 처리
    for target, direction in commands:

        # 앱별 독립 임시 영역
        temp = {
            app_id: {
                "before": cells(rect),
                "after": cells(rect),
                "rect": rect
            }
            for app_id, rect in apps.items()
        }

        # 임시 영역에서 한 칸 이동
        def shift(app_id):
            rect = step(temp[app_id]["rect"], direction)

            temp[app_id]["rect"] = rect
            temp[app_id]["after"] = cells(rect)

        # 최초 앱 이동
        shift(target)

        pending = deque([target])

        # 5. 연쇄 충돌 처리
        while pending:
            current = pending.pop()

            for other in temp:
                if other == current:
                    continue

                pushed = False

                # 겹치는 영역이 없어질 때까지 한 칸씩 이동
                while temp[current]["after"] & temp[other]["after"]:

                    shift(other)
                    pushed = True

                # 밀린 앱도 다른 앱과 충돌할 수 있음
                if pushed:
                    pending.append(other)

        # 6. 충돌 처리 완료 후 좌표 확정
        apps = {
            app_id: state["rect"]
            for app_id, state in temp.items()
        }

    # 7. 최종 보드 재구성
    answer = [[0] * cols for _ in range(rows)]

    for app_id, rect in apps.items():
        for r, c in cells(rect):
            answer[r][c] = app_id

    return answer
