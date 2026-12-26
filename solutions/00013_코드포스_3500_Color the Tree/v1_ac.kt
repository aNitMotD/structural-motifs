// Codeforces 2141I — Color the Tree / V1 (Kotlin 1.9, 최초 제출 AC)
// 사용자: 리프 노드 역산·가변 분배, 토러스의 분배 단위별 무결성 검사,
// 미로 주행의 감소형 카운트, 대칭쌍과 순열·조합 기반 집계에 착안.
// AI: 미매칭 끝점 DP와 홀수 리프 정규화를 구현한 Python V1을 그대로 이식.
// 정점별 방문 플래그와 색상 배열을 직접 저장하는 초기 구상은 사용하지 않음.
// 원본 실행 로직은 그대로 유지.

import java.io.BufferedInputStream

private const val MOD = 998244353L

// Kotlin 이식 단계의 버퍼 기반 입력 처리.
private class FastScanner {
    private val input = BufferedInputStream(System.`in`)
    fun nextInt(): Int {
        var c = input.read()
        while (c <= 32) {
            if (c == -1) return -1
            c = input.read()
        }
        var x = 0
        while (c > 32) {
            x = x * 10 + c - 48
            c = input.read()
        }
        return x
    }
}

// 홀수 리프 순서 가중치의 모듈러 역원 계산에 사용한다.
private fun modPow(base: Long, exponent: Long): Long {
    var b = base
    var e = exponent
    var r = 1L
    while (e > 0) {
        if ((e and 1L) != 0L) r = r * b % MOD
        b = b * b % MOD
        e = e shr 1
    }
    return r
}

private data class Rooted(val parent: IntArray, val children: Array<ArrayList<Int>>, val order: IntArray)

private class Solver(private val adj: Array<ArrayList<Int>>) {
    private val n = adj.size
    // 리프는 경로 끝점에서만 색칠할 수 있으므로 한 연산이 처리하는 리프는 최대 두 개다.
    private val isLeaf = BooleanArray(n) { adj[it].size == 1 }
    private val leaves = (0 until n).filter { isLeaf[it] }
    private val l = leaves.size
    private val k = (l + 1) / 2
    private val fact = LongArray(l + 1)
    private val comb = Array(l + 1) { LongArray(l + 1) }
    private val ways: Array<Array<LongArray>>

    init {
        fact[0] = 1L
        for (i in 1..l) fact[i] = fact[i - 1] * i % MOD
        for (a in 0..l) {
            comb[a][0] = 1L
            comb[a][a] = 1L
            for (x in 1 until a) comb[a][x] = (comb[a - 1][x - 1] + comb[a - 1][x]) % MOD
        }
        // 두 하위 집합의 미매칭 끝점 a, b개에서 x개씩 골라 x!개의 대응을 사전 집계한다.
        // 사용자의 교차 매칭 및 순열·조합 구상을 AI가 구체화한 식이다.
        // 모듈러 연산에는 Long을 사용하고 경로의 역방향을 별개로 세지 않는다.
        ways = Array(l + 1) { a -> Array(l + 1) { b ->
            LongArray(minOf(a, b) + 1) { x -> comb[a][x] * comb[b][x] % MOD * fact[x] % MOD }
        } }
    }

    // 리프에서 상위 분배 노드로 역산할 수 있도록 부모·자식 관계와 역순 배열을 구성한다.
    // 자식 수를 고정하지 않고 비재귀 방식으로 처리한다.
    private fun rooted(root: Int): Rooted {
        val parent = IntArray(n) { -1 }
        val children = Array(n) { ArrayList<Int>() }
        val order = IntArray(n)
        var size = 1
        order[0] = root
        var i = 0
        while (i < size) {
            val v = order[i++]
            for (u in adj[v]) {
                if (u == parent[v]) continue
                parent[u] = v
                children[v].add(u)
                order[size++] = u
            }
        }
        order.reverse()
        return Rooted(parent, children, order)
    }

    // 미매칭 끝점 수를 인덱스로 두 하위 집합의 상태를 병합한다.
    // x쌍을 매칭하면 2x개의 끝점을 소비한다. 잔여 상태 a+b-2x에 조합 수를 누적한다.
    private fun merge(aDp: LongArray, bDp: LongArray): LongArray {
        val cDp = LongArray(aDp.size + bDp.size - 1)
        for (a in aDp.indices) {
            val ca = aDp[a]
            if (ca == 0L) continue
            for (b in bDp.indices) {
                val cb = bDp[b]
                if (cb == 0L) continue
                val w = ca * cb % MOD
                val row = ways[a][b]
                for (x in row.indices) {
                    val p = a + b - 2 * x
                    cDp[p] = (cDp[p] + w * row[x]) % MOD
                }
            }
        }
        return cDp
    }

    // 일반 리프 쌍의 매칭 수를 하위에서 상위로 누적하는 DP.
    // 홀수 리프의 단일 경로가 있는 경우 그 리프와 커버 범위를 일반 매칭에서 분리한다.
    private fun matchingDP(tree: Rooted, root: Int, singleton: Int, forced: Long): LongArray {
        val dp = Array(n) { LongArray(0) }
        for (v in tree.order) {
            if (v == root && singleton != -1) break
            if (isLeaf[v]) {
                dp[v] = if (v == singleton) longArrayOf(1L) else longArrayOf(0L, 1L)
                continue
            }
            var aDp = longArrayOf(1L)
            var zero = 1L
            for (u in tree.children[v]) {
                val bDp = dp[u]
                zero = zero * bDp[0] % MOD
                aDp = merge(aDp, bDp)
            }
            // 모든 자식이 미매칭 끝점을 하나도 전달하지 않으면 일반 경로는 현재 정점을 커버하지 않는다.
            // 토러스의 분배 단위별 무결성 검사를 미커버 경우의 수 차감으로 구현한다.
            // 단일 리프 경로의 비트마스크로 커버되는 정점은 예외로 둔다.
            if (((forced ushr v) and 1L) == 0L) aDp[0] = (aDp[0] - zero + MOD) % MOD
            dp[v] = aDp
        }
        if (singleton == -1) return longArrayOf(dp[root][0])

        // 홀수 리프: 루트는 단일 리프 경로의 정규화된 마지막 가시 정점 t이다.
        // states[a][m]은 미매칭 끝점 a개와 루트 통과 일반 경로 m개의 조합 수를 나타낸다.
        // Python의 사전 상태를 Kotlin의 정수 인덱스 배열로 이식했다.
        var states = Array(l + 1) { LongArray(k) }
        states[0][0] = 1L
        for (u in tree.children[root]) {
            val bDp = dp[u]
            val next = Array(l + 1) { LongArray(k) }
            for (a in states.indices) {
                for (m in 0 until k) {
                    val ca = states[a][m]
                    if (ca == 0L) continue
                    for (b in bDp.indices) {
                        val cb = bDp[b]
                        if (cb == 0L) continue
                        val w = ca * cb % MOD
                        val row = ways[a][b]
                        for (x in row.indices) {
                            val p = a + b - 2 * x
                            next[p][m + x] = (next[p][m + x] + w * row[x]) % MOD
                        }
                    }
                }
            }
            states = next
        }
        return states[0]
    }

    fun solve(): Pair<Int, Long> {
        // 짝수 리프: 유효한 매칭과 연산 순서 k!가 최종 색상 배치를 결정한다.
        val fk = fact[k]
        if (l % 2 == 0) {
            val root = (0 until n).first { !isLeaf[it] }
            return k to (matchingDP(rooted(root), root, -1, 0L)[0] * fk % MOD)
        }
        // 홀수 리프: 정규화한 경로의 끝점 t를 지나는 일반 경로 m개는 먼저 칠해져야 한다.
        // AI가 구체화한 순서 가중치 k!/(m+1)를 모듈러 역원을 이용해 계산한다.
        val orderWeight = LongArray(k) { m -> fk * modPow((m + 1).toLong(), MOD - 2) % MOD }
        var ans = 0L
        for (t in 0 until n) {
            val tree = rooted(t)
            val candidates = if (isLeaf[t]) listOf(t) else leaves
            for (s in candidates) {
                // 단일 리프 s에서 t까지의 강제 경로를 비트마스크로 보존한다.
                var forced = 1L shl t
                var v = s
                while (v != t) {
                    forced = forced or (1L shl v)
                    v = tree.parent[v]
                }
                val counts = matchingDP(tree, t, s, forced)
                for (m in counts.indices) ans = (ans + counts[m] * orderWeight[m]) % MOD
            }
        }
        return k to ans
    }
}

fun main() {
    val fs = FastScanner()
    val n = fs.nextInt()
    if (n == -1) return
    val adj = Array(n) { ArrayList<Int>() }
    repeat(n - 1) {
        val u = fs.nextInt() - 1
        val v = fs.nextInt() - 1
        adj[u].add(v)
        adj[v].add(u)
    }
    val (k, ans) = Solver(adj).solve()
    println("$k $ans")
}
