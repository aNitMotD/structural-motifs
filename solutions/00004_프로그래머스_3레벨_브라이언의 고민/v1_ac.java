import java.util.Arrays;

class Solution {

    private String sentence;
    // 탐색 제안: 문자열의 기호 자체보다 식별자별 위치와 배열 관계를 기준으로 공통 처리한다.
    // AI 구현: 각 소문자의 최초 위치, 최종 위치, 등장 횟수를 동일한 식별자에 대응시킨다.
    private int[] first = new int[26];
    private int[] last = new int[26];
    private int[] count = new int[26];

    private String[] memo;
    private boolean[] visited;

    public String solution(String sentence) {
        this.sentence = sentence;

        Arrays.fill(first, -1);
        Arrays.fill(last, -1);

        int n = sentence.length();

        // 소문자별 위치 정보 수집: 문자별 규칙을 하드코딩하지 않고 인덱스를 대응시킨다.
        for (int i = 0; i < n; i++) {
            char c = sentence.charAt(i);

            if (isLower(c)) {
                int id = c - 'a';

                if (first[id] == -1) {
                    first[id] = i;
                }

                last[id] = i;
                count[id]++;
            }
        }

        memo = new String[n + 1];
        visited = new boolean[n + 1];

        String answer = dfs(0);

        return answer == null ? "invalid" : answer;
    }

    private boolean isLower(char c) {
        return c >= 'a' && c <= 'z';
    }

    private boolean isUpper(char c) {
        return c >= 'A' && c <= 'Z';
    }

    // 탐색 제안: 내부 삽입과 양끝에서 감싸는 배치를 분리하고, 외부 구간에서 내부로 좁혀 본다.
    // AI 구현: 외부 경계가 정해진 단어의 내부에서 대문자 또는 동일 기호 교대 삽입을 검증한다.
    private String parseInside(int start, int end) {
        if (start >= end) {
            return null;
        }

        StringBuilder word = new StringBuilder();
        char marker = 0;

        for (int i = start; i < end; i++) {
            char c = sentence.charAt(i);

            if (isUpper(c)) {
                word.append(c);
                continue;
            }

            // 소문자는 대문자 사이에만 존재해야 함
            if (i == start || i == end - 1) {
                return null;
            }

            if (!isUpper(sentence.charAt(i - 1)) ||
                !isUpper(sentence.charAt(i + 1))) {
                return null;
            }

            if (marker == 0) {
                marker = c;
            } else if (marker != c) {
                return null;
            }
        }

        // 규칙 1이 사용됐다면 모든 글자 사이에 동일 기호가 있어야 한다.
        // 전역 등장 횟수와 최초·최종 위치를 대조하여 해당 구간 밖의 기호 재사용도 검사한다.
        if (marker != 0) {
            int expected = word.length() - 1;
            int id = marker - 'a';

            if (count[id] != expected ||
                first[id] < start ||
                last[id] >= end) {
                return null;
            }

            if (end - start != expected * 2 + 1) {
                return null;
            }
        }

        return word.toString();
    }

    // AI 구현: 단어 경계 후보를 재귀 탐색하고, 현재 시작 인덱스별 결과를 저장한다.
    private String dfs(int pos) {
        int n = sentence.length();

        if (pos == n) {
            return "";
        }

        if (visited[pos]) {
            return memo[pos];
        }

        visited[pos] = true;

        char c = sentence.charAt(pos);

        // 규칙 2: 동일 식별자가 정확히 두 번 나타나면 양끝 경계 후보로 확인한다.
        if (isLower(c)) {
            int id = c - 'a';

            if (count[id] == 2 && first[id] == pos) {
                int end = last[id];

                String word = parseInside(pos + 1, end);

                if (word != null) {
                    String rest = dfs(end + 1);

                    if (rest != null) {
                        memo[pos] = rest.isEmpty()
                            ? word
                            : word + " " + rest;

                        return memo[pos];
                    }
                }
            }

            return null;
        }

        // 규칙 1: 대문자 사이의 동일 소문자를 교대로 읽고 전체 출현 범위를 확인한다.
        if (pos + 2 < n && isLower(sentence.charAt(pos + 1))) {
            char marker = sentence.charAt(pos + 1);
            int id = marker - 'a';

            StringBuilder word = new StringBuilder();
            word.append(c);

            for (int i = pos + 1; i + 1 < n; i += 2) {
                if (sentence.charAt(i) != marker ||
                    !isUpper(sentence.charAt(i + 1))) {
                    break;
                }

                word.append(sentence.charAt(i + 1));

                if (first[id] == pos + 1 && last[id] == i) {
                    String rest = dfs(i + 2);

                    if (rest != null) {
                        memo[pos] = rest.isEmpty()
                            ? word.toString()
                            : word + " " + rest;

                        return memo[pos];
                    }
                }
            }
        }

        // 기호가 없는 일반 단어
        int end = pos;

        while (end < n && isUpper(sentence.charAt(end))) {
            end++;
        }

        // 가능한 단어 경계를 뒤에서부터 확인한다. 기호가 없는 구간도 단어 경계 후보가 된다.
        for (int i = end; i > pos; i--) {
            String word = sentence.substring(pos, i);
            String rest = dfs(i);

            if (rest != null) {
                memo[pos] = rest.isEmpty()
                    ? word
                    : word + " " + rest;

                return memo[pos];
            }
        }

        return null;
    }
}
