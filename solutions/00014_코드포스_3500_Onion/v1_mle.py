# Codeforces 2206L — Onion / Storm and Rain v0.1 (1차 구현)
# 한국어 주석 및 탐색 모티브 기록. 실행 로직은 원본과 동일하다.
# 사용자 모티브: 폭풍과 비, 모듈러의 순환, 고정된 모니터 공간,
#   셰이더의 공간 분리, 안티세포의 제한된 집합 누적.
# AI 구현 기여: 빗줄기 양 끝 k개 후보 추출, 반사 전처리,
#   외적 기반 볼록 껍질 및 신발끈 공식 적용.
# 주의: 집합 누적·순서 독립 추출은 이 버전에 구현되지 않았다.
# 관측된 제출 결과: Test 4 MLE. 전체 정확성은 미확정.

import sys


# [모티브: 셰이더의 빛/어둠 분리, 선을 기준으로 안팎 판별]
# AI가 설명한 외적(CCW)을 사용한다. 세 점의 회전 방향을 정수로 판별한다.
def cross(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def candidates(n, a, b, k):
    # [모티브: 모듈러의 순환 방향 / 반사대칭 전처리]
    # AI 구현: a가 n/2보다 크면 y를 n-1-y로 반사하여 더 작은 기울기를 사용한다.
    # 반사 후 매개변수는 (n-a, n-1-b)이며 넓이와 제거 순서는 보존된다.
    # 사용자가 명시적으로 반사대칭에 주목한 것은 2차 구현 전이다.
    if 2 * a > n:
        a, b = n - a, n - 1 - b
    if a == 0:
        return []  # 모든 점이 수평 직선 위에 있으므로 모든 회차의 넓이는 0이다.

    # [모티브: 비 / 고정된 모니터 공간]
    # y = (a*x+b) mod n 을 y = a*x+b-q*n 으로 전개한다.
    # 같은 몫 q의 점들은 하나의 평행한 빗줄기에 속한다.
    # 각 빗줄기가 0 <= x,y < n인 보드와 만나는 정수 x 구간을 구한다.
    points = []
    for q in range(b // n, (a * (n - 1) + b) // n + 1):
        lo = max(0, (q * n - b + a - 1) // a)
        hi = min(n - 1, ((q + 1) * n - 1 - b) // a)
        if lo > hi:
            continue
        # [모티브: 외곽 k회까지만 관심 / 안티세포의 제한된 집합 탐색]
        # AI 구현: 한 직선의 양 끝에서 최대 k개씩 후보를 보존한다.
        # 볼록 껍질 제거에서 직선 내부의 점은 양 끝보다 먼저 노출되지 않는다.
        # 직선 전체가 경계에 닿는 경우에는 해당 직선의 잔류점이 모두 제거된다.
        # 단, 이것은 회차별 집합 누적 자체가 아니라 후보 점의 사전 압축이다.
        c = b - q * n
        end = min(hi + 1, lo + k)
        points.extend((x, a * x + c) for x in range(lo, end))
        # 앞쪽에서 이미 넣은 점과 중복되지 않도록 뒤쪽 범위를 제한한다.
        points.extend((x, a * x + c) for x in range(max(end, hi - k + 1), hi + 1))
    return points  # q와 x의 순서에 따라 이미 x 오름차순으로 생성된 후보들이다.


# [모티브: 폭풍의 눈과 외곽, 폭풍의 수축 및 최대 k회 관측]
# 현재 점 집합에서 외곽을 찾고, 넓이를 기록한 뒤 경계 위의 점을 제거한다.
# 이 함수는 순서 독립 추출이 아니라 기존의 순차적 껍질 제거를 수행한다.
def peel(points, k):
    ans = []
    for _ in range(k):
        if len(points) < 3:
            break
        # 외적으로 하단·상단 경계를 구성한다. 볼록 조건을 위반하는 후보는 제거한다.
        lower, upper = [], []
        for p in points:
            while len(lower) >= 2 and cross(lower[-2], lower[-1], p) < 0:
                lower.pop()
            lower.append(p)
        for p in reversed(points):
            while len(upper) >= 2 and cross(upper[-2], upper[-1], p) < 0:
                upper.pop()
            upper.append(p)
        # 꼭짓점뿐 아니라 동일 직선 위의 모든 경계 후보도 유지한다.
        # 외적 조건이 <= 0이 아닌 < 0인 이유는 공선점을 보존하기 위해서다.
        hull = lower[:-1] + upper[:-1]
        # [넓이 계산: 폭풍의 면적 / AI가 소개한 신발끈 공식]
        # 다각형의 인접 좌표 곱의 차를 합산하여 넓이의 2배를 정수로 계산한다.
        area = abs(sum(p[0] * q[1] - p[1] * q[0]
                       for p, q in zip(hull, hull[1:] + hull[:1])))
        if area == 0:
            break
        ans.append(area)
        # 폭풍 외곽의 점들을 제거하고 내부 후보만 다음 회차에 넘긴다.
        removed = set(hull)
        points = [p for p in points if p not in removed]
    # 양의 넓이가 더 이상 없으면 남은 회차는 0으로 채운다.
    return ans + [0] * (k - len(ans))


# 후보 추출과 순차 제거를 연결한다.
# 한계: 기울기가 커지면 빗줄기 개수 자체가 많아져 메모리가 다시 증가한다.
def solve(n, a, b, k):
    return peel(candidates(n, a, b, k), k)


if __name__ == '__main__':
    n, a, b, k = map(int, sys.stdin.buffer.readline().split())
    print(*solve(n, a, b, k), sep='\n')
