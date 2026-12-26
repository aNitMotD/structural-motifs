# Codeforces 2206L — Onion / Storm and Rain v0.2 (2차 구현)
# 한국어 주석 및 탐색 모티브 기록. 실행 로직은 원본과 동일하다.
# 사용자 모티브: 모니터 내부의 순환(토러스), 반복 구간, 비정형 마름모,
#   평행사변형 격자, 반사대칭, 적분에 대한 관찰.
# AI 구현 기여: 정수 가우스 기저 축소, 빗줄기별 정수 구간 표현,
#   경계 체인 구성, 사다리꼴 합산, 구간 끝값 갱신.
# 주의: 테트리스식 넓이 보존, 집합 누적 및 순서 독립 추출은 미구현이다.
# 관측된 제출 결과: Test 4 TLE. 전체 정확성은 미확정.

import sys


# [모티브: 토러스의 순환, 반복 구간, 비정형 마름모/평행사변형 격자]
# 사용자 관찰을 계산 구조로 연결하기 위해 AI가 정수 가우스 기저 축소를 적용했다.
# 원래 기저 (1,a), (0,n)을 같은 격자를 생성하는 짧은 벡터 u,v로 바꾼다.
# 점을 이동하거나 삭제하는 것이 아니라 동일한 격자를 다른 방향에서 표현한다.
def basis(n, a):
    ux, uy, vx, vy = 1, a, 0, n
    while True:
        uu = ux * ux + uy * uy
        vv = vx * vx + vy * vy
        # 더 짧은 벡터를 u로 배치한다. uu와 vv는 길이의 제곱이다.
        if vv < uu:
            ux, uy, vx, vy = vx, vy, ux, uy
            uu, vv = vv, uu
        dot = ux * vx + uy * vy
        if 2 * abs(dot) <= uu:
            break
        # v에서 u의 정수배를 빼어 반복 벡터를 줄인다. 부동소수점은 사용하지 않는다.
        q = (2 * dot + uu) // (2 * uu)
        vx -= q * ux
        vy -= q * uy
    # u의 방향 및 두 기저의 행렬식 부호를 정규화한다.
    if ux < 0 or (ux == 0 and uy < 0):
        ux, uy = -ux, -uy
    if ux * vy - uy * vx < 0:
        vx, vy = -vx, -vy
    return ux, uy, vx, vy


# 정수 올림 나눗셈: 보드 경계와 만나는 정수 구간의 끝점을 구하는 보조 연산.
def ceildiv(a, b):
    return -((-a) // b)


def intervals(n, a, b):
    # [모티브: 빗줄기와 모니터의 고정 경계 / 공간 단위 상태 표현]
    # p = (0,b) + i*u + j*v, det(u,v) = n.
    # j는 빗줄기 번호, i는 같은 빗줄기 위의 정수 위치다.
    # 점을 생성하지 않고 각 빗줄기의 정수 i 구간만 저장한다.
    # 도트 대미지의 상태 상속, 셰이더 마스크와 연결해 해석할 수 있지만,
    # 실제 구현은 독립적인 플래그나 누적 카운터가 아닌 구간 상태 표현이다.
    ux, uy, vx, vy = basis(n, a)
    h = n - 1
    # 정사각형 보드의 네 모서리에서 가능한 j의 최솟값/최댓값을 계산한다.
    # j = (ux*(y-b) - uy*x) / n 관계를 이용한다.
    lo = ceildiv(min(0, -uy * h) - ux * b, n)
    hi = (max(0, -uy * h) + ux * (h - b)) // n
    rows = []
    for j in range(lo, hi + 1):
        x, y = j * vx, b + j * vy
        # 먼저 0 <= x+i*ux <= h 조건으로 수평 범위를 제한한다.
        if ux:
            l = ceildiv(-x, ux)
            r = (h - x) // ux
        else:
            if not 0 <= x <= h:
                continue
            l, r = -n*n, n*n
        # 이어서 0 <= y+i*uy <= h 조건을 교차 적용한다.
        # uy의 부호에 따라 부등식 방향이 달라진다.
        if uy > 0:
            l = max(l, ceildiv(-y, uy))
            r = min(r, (h - y) // uy)
        elif uy < 0:
            l = max(l, ceildiv(h - y, uy))
            r = min(r, (-y) // uy)
        elif not 0 <= y <= h:
            continue
        if l <= r:
            # [빗줄기 번호, 잔류 구간 시작, 잔류 구간 끝]만 저장한다.
            rows.append([j, l, r])
    return rows


# [모티브: 폭풍의 수축 / 직선을 기준으로 공간 분리]
# 빗줄기별 잔류 구간만으로 상단·하단 볼록 경계를 재구성한다.
# 여전히 매 회차 전체 잔류 빗줄기를 순회하는 순차 제거 방식이다.
def peel(rows, n, k):
    ans = []
    for _ in range(k):
        if len(rows) <= 1:
            break
        lower, upper = [], []
        # 변환된 (j,i) 좌표에서 상단과 하단 체인을 모두 왼쪽부터 오른쪽으로 만든다.
        # [모티브: 셰이더의 공간 분리 / AI가 설명한 외적 판별]
        # 공선인 끝점도 경계 제거 대상이므로 체인에 유지한다.
        # 각 빗줄기의 l은 하단 후보, r은 상단 후보로 사용한다.
        for row in rows:
            x, l, r = row
            while len(lower) >= 2:
                p, q = lower[-2], lower[-1]
                if (q[0]-p[0])*(l-p[1]) >= (q[1]-p[1])*(x-p[0]):
                    break
                lower.pop()
            lower.append(row)
            while len(upper) >= 2:
                p, q = upper[-2], upper[-1]
                if (q[0]-p[0])*(r-p[2]) <= (q[2]-p[2])*(x-p[0]):
                    break
                upper.pop()
            upper.append(row)
        # [모티브: 적분 / 상단과 하단 사이의 공간 넓이]
        # AI 구현: 직선 조각별 사다리꼴의 넓이 2배를 정확히 합산한다.
        # 상단 아래 넓이에서 하단 아래 넓이를 빼면 변환 좌표계의 넓이가 된다.
        # 기저 행렬식의 절댓값이 n이므로 원래 좌표계의 넓이는 n배다.
        # 이 계산은 테트리스식 격자 재결합이나 회차별 넓이 불변성의 구현은 아니다.
        twice = 0
        p = upper[0]
        for q in upper[1:]:
            twice += (q[0]-p[0])*(p[2]+q[2])
            p = q
        p = lower[0]
        for q in lower[1:]:
            twice -= (q[0]-p[0])*(p[1]+q[1])
            p = q
        if twice == 0:
            break
        ans.append(twice*n)
        # [모티브: 폭풍의 외곽 제거 / 상태 상속]
        # 양 극단의 빗줄기는 전체가 경계이므로 제거한다.
        # 나머지 빗줄기는 하단·상단 경계에 닿는 끝점만 최대 하나씩 제거한다.
        # 개별 점을 삭제하는 대신 l을 1 증가시키거나 r을 1 감소시킨다.
        # 같은 구간 객체의 갱신된 상태가 다음 회차로 이어진다.
        for row in lower:
            row[1] += 1
        for row in upper:
            row[2] -= 1
        # 양 극단과 비어 버린 구간을 제외하고 내부의 잔류 구간만 상속한다.
        rows = [row for row in rows[1:-1] if row[1] <= row[2]]
    # 양의 넓이가 더 이상 없으면 남은 회차를 0으로 채운다.
    return ans + [0]*(k-len(ans))


def solve(n, a, b, k):
    # 수평 직선 또는 점이 2개 이하인 퇴화 입력은 모든 넓이가 0이다.
    if a == 0 or n <= 2:
        return [0]*k
    # [모티브: 0~180도 방향 순환 및 반사대칭]
    # 1차부터 사용한 상하 반사 전처리를 유지한다.
    # y -> n-1-y는 넓이와 모든 회차의 경계 제거 관계를 보존한다.
    if 2*a > n:
        a, b = n-a, n-1-b
    # 격자 축소와 잔류 구간 생성 후 순차 제거를 실행한다.
    # 한계: 매 회차 경계 체인 재구성이 남아 있어 시간 압축은 미완성이다.
    return peel(intervals(n, a, b), n, k)


if __name__ == '__main__':
    n,a,b,k = map(int,sys.stdin.buffer.readline().split())
    print(*solve(n,a,b,k),sep='\n')
