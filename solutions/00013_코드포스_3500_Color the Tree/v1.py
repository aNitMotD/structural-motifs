# Codeforces 2141I — Color the Tree / V1 (Python, 제출 전 검증용)
# 사용자: 리프 노드 역산·가변 분배, 토러스의 분배 단위별 무결성 검사,
# 미로 주행의 감소형 카운트, 대칭쌍과 순열·조합 기반 집계에 착안.
# AI: 위 구조를 미매칭 끝점 DP, 조합식 및 홀수 리프 정규화로 구체화하여 구현.
# 정점별 방문 플래그와 색상 배열을 직접 저장하는 초기 구상은 사용하지 않음.
# 원본 실행 로직은 그대로 유지.

import sys
from math import comb, factorial

MOD = 998244353


def solve(n, edges):
    adj = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    # 리프는 경로의 내부에 위치할 수 없으므로 한 연산에서 최대 두 리프를 처리한다.
    leaves = [v for v in range(n) if len(adj[v]) == 1]
    is_leaf = [len(adj[v]) == 1 for v in range(n)]
    L = len(leaves)
    k = (L + 1) // 2

    # 서로 다른 하위 집합의 미매칭 끝점 a, b개에서 x개씩 고른 뒤 x!개의 대응을 집계한다.
    # 사용자 제안의 교차 매칭과 순열·조합 구상을 AI가 구체화한 식이다.
    # 경로의 양 끝점 방향을 별도 경우로 세지 않는다.
    ways = [[[comb(a, x) * comb(b, x) * factorial(x) % MOD
              for x in range(min(a, b) + 1)]
             for b in range(L + 1)] for a in range(L + 1)]

    # 리프에서 상위 분배 노드로 역산하기 위해 부모·자식 관계와 역순 처리 배열을 구성한다.
    # 분기 수는 고정하지 않으며 재귀를 사용하지 않는다.
    def rooted(root):
        parent = [-1] * n
        order = [root]
        children = [[] for _ in range(n)]
        for v in order:
            for u in adj[v]:
                if u != parent[v]:
                    parent[u] = v
                    children[v].append(u)
                    order.append(u)
        return parent, children, order[::-1]

    # 미매칭 끝점 수를 인덱스로 사용하는 하위 집합의 병합.
    # x쌍을 연결하면 끝점 2x개를 소비하므로 상위로 전달할 수는 a+b-2x이다.
    def merge(A, B):
        C = [0] * (len(A) + len(B) - 1)
        for a, ca in enumerate(A):
            if not ca:
                continue
            for b, cb in enumerate(B):
                if not cb:
                    continue
                w = ca * cb % MOD
                for x, mult in enumerate(ways[a][b]):
                    p = a + b - 2 * x
                    C[p] = (C[p] + w * mult) % MOD
        return C

    # 각 하위 트리의 유효 매칭 수를 끝점 상태별로 집계한다.
    # 단일 리프 경로가 있는 경우 그 리프와 커버 범위를 일반 매칭에서 분리한다.
    def matching_dp(tree, root, singleton=-1, forced=0):
        _, children, order = tree
        dp = [None] * n
        for v in order:
            if v == root and singleton != -1:
                break
            if is_leaf[v]:
                dp[v] = [1] if v == singleton else [0, 1]
                continue
            A = [1]
            zero = 1
            for u in children[v]:
                B = dp[u]
                zero = zero * B[0] % MOD
                A = merge(A, B)
            # 모든 자식의 미매칭 끝점이 0이면 일반 경로가 현재 정점을 지나지 않는다.
            # 토러스의 분배 단위별 무결성 확인을 미커버 경우의 수 차감으로 구현했다.
            # 강제 단일 리프 경로의 비트마스크로 커버되는 정점은 제외하지 않는다.
            if not (forced >> v & 1):
                A[0] = (A[0] - zero) % MOD
            dp[v] = A

        if singleton == -1:
            return dp[root][0]

        # 홀수 리프의 단일 리프 경로를 마지막 가시 정점 t에서 끝나도록 정규화한다.
        # 루트 t에서 미매칭 끝점 a와 이 정점을 통과하는 일반 경로 수 m을 별도로 집계한다.
        states = {(0, 0): 1}
        for u in children[root]:
            B = dp[u]
            nxt = {}
            for (a, m), ca in states.items():
                for b, cb in enumerate(B):
                    if not cb:
                        continue
                    w = ca * cb % MOD
                    for x, mult in enumerate(ways[a][b]):
                        key = (a + b - 2 * x, m + x)
                        nxt[key] = (nxt.get(key, 0) + w * mult) % MOD
            states = nxt
        return [(m, count) for (a, m), count in states.items() if a == 0]

    # 짝수 리프: 유효한 리프 쌍 매칭과 연산 순서 k!가 최종 색상 배치를 결정한다.
    fk = factorial(k) % MOD
    if L % 2 == 0:
        root = next(v for v in range(n) if not is_leaf[v])
        return k, matching_dp(rooted(root), root) * fk % MOD

    # 홀수 리프: 최종적으로 리프 하나만 남는 색상의 경로를 마지막 가시 정점 t까지 정규화한다.
    # t를 지나는 다른 m개 경로는 단일 리프 경로보다 먼저 칠해져야 한다.
    # AI가 구체화한 이 순서 제약의 가중치는 k!/(m+1)이며 모듈러 역원으로 계산한다.
    order_weight = [fk * pow(m + 1, MOD - 2, MOD) % MOD for m in range(k)]
    ans = 0
    for t in range(n):
        tree = rooted(t)
        parent = tree[0]
        for s in ([t] if is_leaf[t] else leaves):
            # s에서 t까지의 단일 리프 경로를 비트마스크로 보존하여 별도의 커버 조건으로 사용한다.
            forced = 1 << t
            v = s
            while v != t:
                forced |= 1 << v
                v = parent[v]
            for m, count in matching_dp(tree, t, s, forced):
                ans = (ans + count * order_weight[m]) % MOD
    return k, ans


def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    if not data:
        return
    n = data[0]
    edges = [(data[i] - 1, data[i + 1] - 1) for i in range(1, 2 * n - 1, 2)]
    print(*solve(n, edges))


if __name__ == '__main__':
    main()
