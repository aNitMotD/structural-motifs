import java.util.*;

class Solution {
    /*
     * 시도 목적:
     * 수학적 알고리즘이 확인된 상태에서, 다른 현상으로 대체 가능한지
     * 시도해 본 풀이. 앱 재배치, FIFO 유사 버퍼 교체, 전체 선집계 후
     * 하강식 처리 및 map 소비 구조를 이용한다.
     *
     * 사용자 착안: FIFO 유사 버퍼 교체, 카카오 앱의 재배치,
     * 미처리 간선의 Map 소비, 전체 선집계 후 하강식 처리.
     * AI 구현: 차집합을 정점별 Map으로 구성하고, 연결 성분별 증감량과
     * 시작점을 BFS로 집계하여 순차 교체 및 크기 검증을 수행한다.
     * FIFO는 교체 과정의 구조적 연상이며, queue 배열은 선집계 BFS에 사용한다.
     */
    private int[] a, b;
    private Map<Integer, Integer> oldAt, newAt;
    private int[][] answer;
    private int pos, size, lower;

    public int[][] solution(int n, int m, int[] a, int[] b,
                            int k, int m1, int m2, int[] e1, int[] e2) {
        this.a = a;
        this.b = b;
        oldAt = new HashMap<>();
        newAt = new HashMap<>();
        pos = 0;
        size = m1;
        lower = k - 2;

        // 차집합 및 키-값 대응: 정점 번호를 키, 간선 번호를 값으로 관리한다.
        // 공통 간선은 교체 대상에서만 제외하며 실제 매칭에서는 유지한다.
        for (int e : e1) put(oldAt, e);
        for (int e : e2) {
            if (oldAt.getOrDefault(a[e - 1], 0) == e) {
                erase(oldAt, e);
            } else {
                put(newAt, e);
            }
        }
        answer = new int[(oldAt.size() + newAt.size()) / 2][2];

        // 전체 선집계: 교체 묶음별 증감량과 시작점만 보관한다.
        List<List<Integer>> order = Arrays.asList(
                new ArrayList<>(), new ArrayList<>(), new ArrayList<>());
        boolean[] seen = new boolean[n + 1];
        int[] queue = new int[n];

        for (int v = 1; v <= n; v++) {
            if (seen[v] || (!oldAt.containsKey(v) && !newAt.containsKey(v)))
                continue;

            int head = 0, tail = 0, oldCount = 0, newCount = 0;
            int oldEnd = 0, newEnd = 0, anyNew = 0;
            queue[tail++] = v;
            seen[v] = true;

            while (head < tail) {
                int u = queue[head++];
                int old = oldAt.getOrDefault(u, 0);
                int next = newAt.getOrDefault(u, 0);

                if (old != 0) {
                    oldCount++;
                    int w = other(old, u);
                    if (!seen[w]) { seen[w] = true; queue[tail++] = w; }
                }
                if (next != 0) {
                    newCount++;
                    anyNew = u;
                    int w = other(next, u);
                    if (!seen[w]) { seen[w] = true; queue[tail++] = w; }
                }
                if (old == 0) newEnd = u;
                if (next == 0) oldEnd = u;
            }

            // 각 간선은 양 끝 정점에서 두 번 집계되므로 2로 나눈다.
            int delta = (newCount - oldCount) / 2;
            int start = newEnd != 0 ? newEnd
                      : oldEnd != 0 ? other(oldAt.get(oldEnd), oldEnd)
                      : anyNew;
            order.get(delta + 1).add(start);
        }

        // 미로 주행의 전체 선집계 및 하강식 처리:
        // 순증가 성분으로 여유를 먼저 확보하고, 감소 성분을 마지막에 처리한다.
        // 하강식 처리: +1 -> 0 -> -1
        for (int i = 2; i >= 0; i--)
            for (int start : order.get(i)) consume(start);

        return answer;
    }

    // 현재 교체와 연결된 다음 간선만 찾아 순차 소비한다.
    private void consume(int v) {
        // 삭제만 필요한 단독 간선
        if (!newAt.containsKey(v)) {
            removeOld(oldAt.get(v));
            return;
        }

        while (newAt.containsKey(v)) {
            int e = newAt.get(v);
            int w = other(e, v);
            int left = oldAt.getOrDefault(v, 0);
            int right = oldAt.getOrDefault(w, 0);
            // 삭제할 간선에서 다음 교체에 연결되는 정점을 먼저 확보한다.
            int next = right == 0 ? 0 : other(right, w);

            // 목표 간선이 점유할 두 정점만 비운다.
            if (left != 0) removeOld(left);
            if (right != 0 && right != left) removeOld(right);

            // 처리된 목표 간선은 실제 매칭에 추가하고 미처리 Map에서 제거한다.
            erase(newAt, e);
            record(1, e);
            v = next;
        }
    }

    private int other(int e, int v) {
        return a[e - 1] == v ? b[e - 1] : a[e - 1];
    }

    private void put(Map<Integer, Integer> map, int e) {
        map.put(a[e - 1], e);
        map.put(b[e - 1], e);
    }

    private void erase(Map<Integer, Integer> map, int e) {
        map.remove(a[e - 1]);
        map.remove(b[e - 1]);
    }

    private void removeOld(int e) {
        erase(oldAt, e);
        record(0, e);
    }

    private void record(int op, int e) {
        answer[pos][0] = op;
        answer[pos++][1] = e;
        // 카운트 증감: 제거·추가마다 전체 매칭 크기와 최소 크기를 확인한다.
        size += op == 0 ? -1 : 1;
        if (size < lower) throw new IllegalStateException("Minimum matching violated");
    }
}
