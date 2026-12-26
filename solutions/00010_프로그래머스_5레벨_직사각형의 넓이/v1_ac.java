import java.util.Arrays;

class Solution {
    /*
     * 시도 목적:
     * 미로 주행 테스트 통과 코드(maze_event_delta_v15)의
     * 단일 축 스위프와 점유 상태 전이(0 <-> 양수)를 재사용하여,
     * 정수 좌표쌍 집계를 직사각형 경계 사이의 면적 집계로 대체한다.
     *
     * 사용자 착안: 카카오 앱 정리하기의 영역 겹침과 미로 주행 테스트의
     * 마름모 중첩 집계를 참조하여 정수 좌표쌍 대신 경계 사이의 면적을 본다.
     * AI 구현: X축 경계 압축, Y축 시작·종료 이벤트, 단일 세그먼트 트리,
     * 점유 길이 변화량을 이용한 면적 누적을 Java로 구성한다.
     */
    private int[] xs, cov, covered;

    public long solution(int[][] rectangles) {
        int n = rectangles.length;
        xs = new int[n * 2];
        long[] events = new long[n * 2];

        // 미로 주행 V15의 경계 이벤트 구조를 재사용한다.
        // X 경계 선집계, Y 시작/종료 이벤트 생성
        for (int i = 0; i < n; i++) {
            int[] r = rectangles[i];
            xs[i * 2] = r[0];
            xs[i * 2 + 1] = r[2];
            events[i * 2] = ((long) r[1] << 32) | (i * 2L);
            events[i * 2 + 1] = ((long) r[3] << 32) | (i * 2L + 1);
        }

        // 실제 좌표 간 거리를 유지하도록 경계만 압축한다.
        Arrays.sort(xs);
        int count = 0;
        for (int x : xs) {
            if (count == 0 || xs[count - 1] != x)
                xs[count++] = x;
        }
        xs = Arrays.copyOf(xs, count);
        Arrays.sort(events);

        int segments = count - 1;
        cov = new int[4 * segments + 8];
        covered = new int[4 * segments + 8];
        long answer = 0;

        // 전체 띠를 반복 계산하지 않고 점유 길이의 변화량만 적분
        for (long event : events) {
            int y = (int) (event >>> 32);
            int id = (int) event;
            int[] r = rectangles[id >>> 1];
            int l = Arrays.binarySearch(xs, r[0]);
            int h = Arrays.binarySearch(xs, r[2]);
            int before = covered[1];

            update(1, 0, segments, l, h,
                   (id & 1) == 0 ? 1 : -1);

            // 시작 시 점유 길이 증가분을 차감하고 종료 시 감소분을 더한다.
            // 중첩으로 점유 길이가 변하지 않으면 면적 기여분도 0이다.
            answer += (long) y * (before - covered[1]);
        }
        return answer;
    }

    // 각 노드의 자체 점유 횟수와 실제 점유 길이를 분리해 관리
    private void update(int k, int l, int r, int ql, int qr, int delta) {
        if (ql <= l && r <= qr) {
            cov[k] += delta;
        } else {
            int mid = (l + r) >>> 1;
            if (ql < mid) update(k << 1, l, mid, ql, qr, delta);
            if (qr > mid) update(k << 1 | 1, mid, r, ql, qr, delta);
        }

        // 자체 점유 횟수가 양수라면 중복 점유와 무관하게 전체 길이를 집계한다.
        if (cov[k] > 0) {
            covered[k] = xs[r] - xs[l];
        } else if (r - l == 1) {
            covered[k] = 0;
        } else {
            covered[k] = covered[k << 1] + covered[k << 1 | 1];
        }
    }
}
