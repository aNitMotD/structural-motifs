# 미로 주행 테스트 — V1 / 최초 영역 모델과 스위프
# 구현: AI 활용
# 사용자 착안: 고등학교 도형의 방정식의 절댓값 부등식(<=), 넓이·꼭짓점의 관계를 이용한 정수 좌표 계산. 이동 경로가 아닌 후보 위치를 센다.
# AI 구체화: u=x+y, v=x-y 좌표 변환과 홀짝·지도 경계 조건, U축 스위프 및 V축 세그먼트 트리. 두 누적 집계의 차로 구간을 계산한다.
# 당시 테스트 1~18 통과, 19~22 시간 초과, 이후 실행 중단.
# 원본의 실행 로직 및 docstring은 변경하지 않았다.

from array import array


class SegmentTree:
    def __init__(self, coords):
        self.coords = coords
        self.n = len(coords) - 1
        size = 4 * self.n + 10

        self.cover = array('i', [0]) * size

        self.cnt = [
            array('q', [0]) * size,
            array('q', [0]) * size
        ]

        self.total = [
            array('q', [0]) * size,
            array('q', [0]) * size
        ]

        self.build(1, 0, self.n)

    def base(self, left, right, parity):
        first = left + ((parity - left) & 1)

        if first >= right:
            return 0, 0

        count = (right - 1 - first) // 2 + 1
        return count, count * (first + count - 1)

    def build(self, node, left, right):
        if right - left == 1:
            for p in (0, 1):
                self.cnt[p][node], self.total[p][node] = (
                    self.base(
                        self.coords[left],
                        self.coords[right],
                        p
                    )
                )
            return

        mid = (left + right) // 2

        self.build(node * 2, left, mid)
        self.build(node * 2 + 1, mid, right)
        self.pull(node, left, right)

    def pull(self, node, left, right):
        if self.cover[node]:
            for p in (0, 1):
                self.cnt[p][node] = 0
                self.total[p][node] = 0

        elif right - left == 1:
            for p in (0, 1):
                self.cnt[p][node], self.total[p][node] = (
                    self.base(
                        self.coords[left],
                        self.coords[right],
                        p
                    )
                )

        else:
            l, r = node * 2, node * 2 + 1

            for p in (0, 1):
                self.cnt[p][node] = (
                    self.cnt[p][l] + self.cnt[p][r]
                )
                self.total[p][node] = (
                    self.total[p][l] + self.total[p][r]
                )

    def update(self, a, b, value, node=1, left=0, right=None):
        if right is None:
            right = self.n

        if a <= self.coords[left] and self.coords[right] <= b:
            self.cover[node] += value
            self.pull(node, left, right)
            return

        mid = (left + right) // 2

        if a < self.coords[mid]:
            self.update(a, b, value, node * 2, left, mid)

        if b > self.coords[mid]:
            self.update(a, b, value, node * 2 + 1, mid, right)

        self.pull(node, left, right)

    def query(self, a, b, parity, node=1, left=0, right=None):
        if right is None:
            right = self.n

        if a >= b or self.cover[node]:
            return 0, 0

        if a <= self.coords[left] and self.coords[right] <= b:
            return (
                self.cnt[parity][node],
                self.total[parity][node]
            )

        if right - left == 1:
            return self.base(
                max(a, self.coords[left]),
                min(b, self.coords[right]),
                parity
            )

        mid = (left + right) // 2

        if b <= self.coords[mid]:
            return self.query(a, b, parity, node * 2, left, mid)

        if a >= self.coords[mid]:
            return self.query(
                a, b, parity, node * 2 + 1, mid, right
            )

        c1, s1 = self.query(
            a, b, parity, node * 2, left, mid
        )
        c2, s2 = self.query(
            a, b, parity, node * 2 + 1, mid, right
        )

        return c1 + c2, s1 + s2


# 성공 조건의 교집합과 실패 조건의 제외 영역을 구성한다. 좌표변환 후에도 지도 경계 및 정수점의 홀짝 조건이 필요하다.
def solution(n, m, tests):
    u_min, u_max = 0, n + m
    v_min, v_max = -m, n

    excluded = []

    # 1. 성공 조건의 교집합
    for x, y, d, flag in tests:
        u, v = x + y, x - y

        if flag == 1:
            u_min = max(u_min, u - d)
            u_max = min(u_max, u + d)

            v_min = max(v_min, v - d)
            v_max = min(v_max, v + d)

        else:
            excluded.append((u - d, u + d, v - d, v + d))

    if u_min > u_max or v_min > v_max:
        return 0

    # 2. 실패 조건을 제외 영역으로 등록
    events = []
    edges = {v_min, v_max + 1}

    for ua, ub, va, vb in excluded:
        ua = max(ua, u_min)
        ub = min(ub, u_max)

        va = max(va, v_min)
        vb = min(vb, v_max)

        if ua > ub or va > vb:
            continue

        events.append((ua, 1, va, vb + 1))
        events.append((ub + 1, -1, va, vb + 1))

        edges.add(va)
        edges.add(vb + 1)

    events.sort()
    tree = SegmentTree(sorted(edges))

    # 3. 원래 좌표 경계와 홀짝을 반영한 누적 좌표 개수
    # 고정 U 경계까지의 유효 격자점 누적 개수. 스위프 구간은 두 누적값의 차로 집계한다.
    def count_until(U):
        if U < 0:
            return 0

        result = 0

        for parity in (0, 1):
            k = U - ((U - parity) & 1)

            if k < 0:
                continue

            def left_region(a, b):
                nonlocal result

                if a > b:
                    return

                if a < 0:
                    c, s = tree.query(
                        a, min(b, -1) + 1, parity
                    )
                    result += (m + 1) * c + s

                if b >= 0:
                    c, s = tree.query(
                        max(a, 0), b + 1, parity
                    )
                    result += (m + 1) * c

            def right_region(a, b):
                nonlocal result

                if a > b:
                    return

                if a < 0:
                    c, s = tree.query(
                        a, min(b, -1) + 1, parity
                    )
                    result += (n + 1) * c

                if b >= 0:
                    c, s = tree.query(
                        max(a, 0), b + 1, parity
                    )
                    result += (n + 1) * c - s

            def capped_region(a, b):
                nonlocal result

                a = max(a, -k)
                b = min(b, k)

                if a > b:
                    return

                if a < 0:
                    c, s = tree.query(
                        a, min(b, -1) + 1, parity
                    )
                    result += ((k + 2) * c + s) // 2

                if b >= 0:
                    c, s = tree.query(
                        max(a, 0), b + 1, parity
                    )
                    result += ((k + 2) * c - s) // 2

            mid = n - m

            # v <= n-m
            low = v_min
            high = min(v_max, mid)

            if low <= high:
                split = k - 2 * m

                left_region(low, min(high, split - 1))
                capped_region(max(low, split), high)

            # v > n-m
            low = max(v_min, mid + 1)
            high = v_max

            if low <= high:
                split = 2 * n - k

                capped_region(low, min(high, split))
                right_region(max(low, split + 1), high)

        return result

    # 4. 스위프 라인으로 제외 영역들을 합집합 처리
    answer = 0
    previous = u_min
    idx = 0

    while idx < len(events):
        current = events[idx][0]

        if previous < current:
            answer += (
                count_until(current - 1)
                - count_until(previous - 1)
            )

        while idx < len(events) and events[idx][0] == current:
            _, value, va, vb = events[idx]

            tree.update(va, vb, value)
            idx += 1

        previous = current

    if previous <= u_max:
        answer += (
            count_until(u_max)
            - count_until(previous - 1)
        )

    return answer