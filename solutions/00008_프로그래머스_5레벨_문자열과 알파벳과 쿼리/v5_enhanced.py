# 문자열과 알파벳과 쿼리 — V5 / 배열 기반 DSU 및 지연 정리
# 구현: AI 활용
# 탐색 맥락: V4와 Claude 풀이를 비교하고, 기존 FragBrake 기반 구조와 배열 기반 소속 관리 결합.
# AI 구현: 배열 DSU, 경계 표현 전환, 미사용 노드의 지연 정리. 당시 전체 통과 및 비교 구간 성능 개선.
# 원본의 실행 로직 및 docstring은 변경하지 않았다.

"""v5: 배열 기반 DSU, 경계 일괄 갱신 및 지연 노드 압축.

모티브: v4의 FragBrake·묶음 재사용, Claude 풀이의 배열 기반 소속 참조.
"""
from bisect import bisect_left, bisect_right
from functools import lru_cache


def solution(s, query):
    n = len(s)
    letters = [ord(ch) - 97 for ch in s]
    positions = [[] for _ in range(26)]
    ranks = [0] * n
    # 원본 번호와 알파벳 내 순번의 대응을 유지한다.
    for i, c in enumerate(letters):
        ranks[i] = len(positions[c])
        positions[c].append(i)

    @lru_cache(maxsize=1024)
    def word_indices(word):
        return tuple({ord(ch) - 97 for ch in word})

    # 객체별 상태를 부모·소속·개수·랭크의 병렬 배열로 관리한다.
    par, own, cnt, rank = [], [], [], []
    labels = [None] * 26
    masks = [0] * 26
    starts = [None] * 26
    initial = {}

    def new_node(g, k):
        v = len(par)
        par.append(v); own.append(g); cnt.append(k); rank.append(0)
        return v

    for c, pos in enumerate(positions):
        if pos:
            v = new_node(0, len(pos))
            row = [-1] * len(pos)
            row[0] = v
            labels[c] = row
            initial[c] = v
            if len(pos) <= 128:
                masks[c] = 1
            else:
                starts[c] = [0]
    groups = {0: initial}
    result = []
    limit = n + max(n // 2, 4096)

    def find(v):
        while par[v] != v:
            p = par[v]
            par[v] = par[p]
            v = par[v]
        return v

    def owner(i):
        c, r = letters[i], ranks[i]
        row, st = labels[c], starts[c]
        if st is None:
            v = row[(masks[c] & ((1 << (r + 1)) - 1)).bit_length() - 1]
        else:
            v = row[st[bisect_right(st, r) - 1]]
        return own[v if par[v] == v else find(v)]

    def drop(v, c, k):
        left = cnt[v] - k
        cnt[v] = left
        if not left:
            g = own[v]
            group = groups[g]
            del group[c]
            if not group:
                del groups[g]

    def extract(c, l, r, gid):
        row = labels[c]
        length = r - l
        st = starts[c]
        if st is None:
            mask = masks[c]
            leftbits = (1 << l) - 1
            inside = mask & (((1 << r) - 1) ^ leftbits)
            p = inside.bit_length() - 1
            if p < l:
                p = (mask & leftbits).bit_length() - 1
            v = row[p]
            if par[v] != v:
                v = find(v)
            if p <= l and cnt[v] == length:
                drop(v, c, length)
                cnt[v] = length; own[v] = gid
                return v
            updated = (mask ^ inside) | (1 << l)
            if r < len(row) and not (mask >> r) & 1:
                row[r] = v
                updated |= 1 << r
            end = r
            while True:
                start = p if p > l else l
                left = cnt[v] - (end - start)
                cnt[v] = left
                if not left:
                    g = own[v]
                    group = groups[g]
                    del group[c]
                    if not group:
                        del groups[g]
                if p <= l:
                    break
                row[p] = -1
                inside ^= 1 << p
                end = p
                p = inside.bit_length() - 1
                if p < l:
                    p = (mask & leftbits).bit_length() - 1
                v = row[p]
                if par[v] != v:
                    v = find(v)
            v = new_node(gid, length)
            row[l] = v
            masks[c] = updated
            if len(row) > 128 and updated.bit_count() < 64:
                st2 = []
                while updated:
                    bit = updated & -updated
                    st2.append(bit.bit_length() - 1)
                    updated ^= bit
                starts[c] = st2
            return v

        # 큰 위치 배열에는 정렬된 경계 리스트와 리스트 슬라이싱을 사용한다.
        i = bisect_right(st, l) - 1
        j = bisect_left(st, r, i)
        v = row[st[i]]
        if par[v] != v:
            v = find(v)
        if j == i + 1 and cnt[v] == length:
            drop(v, c, length)
            cnt[v] = length; own[v] = gid
            return v
        last = row[st[j - 1]]
        if r < len(row) and (j == len(st) or st[j] != r):
            row[r] = last
            tail = [r]
        else:
            tail = []
        a = l
        for t in range(i, j):
            b = st[t + 1] if t + 1 < j else r
            v = row[st[t]]
            if par[v] != v:
                v = find(v)
            left = cnt[v] - (b - a)
            cnt[v] = left
            if not left:
                g = own[v]
                group = groups[g]
                del group[c]
                if not group:
                    del groups[g]
            a = b
        k = i if st[i] == l else i + 1
        st[k:j] = [l] + tail
        v = new_node(gid, length)
        row[l] = v
        if len(row) <= 8192 and len(st) > 128:
            masks[c] = sum(1 << i for i in st)
            starts[c] = None
        return v

    def compact():
        # 현재 활성 대표 노드만 재구축하고 유효한 경계의 참조를 다시 연결한다.
        mapping = {}
        p2, o2, c2, r2 = [], [], [], []
        for g, group in groups.items():
            for c, v in group.items():
                w = len(p2)
                mapping[v] = w
                group[c] = w
                p2.append(w); o2.append(g); c2.append(cnt[v]); r2.append(0)
        for c, row in enumerate(labels):
            if row is None:
                continue
            st = starts[c]
            if st is None:
                bits = masks[c]
                while bits:
                    bit = bits & -bits
                    i = bit.bit_length() - 1
                    row[i] = mapping[find(row[i])]
                    bits ^= bit
            else:
                for i in st:
                    row[i] = mapping[find(row[i])]
        par[:] = p2; own[:] = o2; cnt[:] = c2; rank[:] = r2

    for gid, q in enumerate(query, 1):
        a = q.split()
        op = a[0]
        # 두 원소의 현재 소속 비교
        if op == '1':
            result.append('YES' if owner(int(a[1]) - 1) == owner(int(a[2]) - 1) else 'NO')
        # 현재 소속의 지정 알파벳 전체 이동
        elif op == '2':
            src = owner(int(a[1]) - 1)
            old = groups[src]
            new = {}
            for c in word_indices(a[2]):
                v = old.pop(c, None)
                if v is not None:
                    own[v] = gid
                    new[c] = v
            if new:
                groups[gid] = new
                if not old:
                    del groups[src]
        # 원본 번호 범위의 지정 알파벳 이동
        elif op == '3':
            x, end = int(a[1]) - 1, int(a[2])
            new = {}
            for c in word_indices(a[3]):
                pos = positions[c]
                if pos:
                    l, r = bisect_left(pos, x), bisect_left(pos, end)
                    if l != r:
                        new[c] = extract(c, l, r, gid)
            if new:
                groups[gid] = new
            # 개별 삭제마다 정리하지 않고 임계값을 넘을 때 재구축한다.
            if len(par) > limit:
                compact()
        # 먼저 생성된 소속을 유지하여 병합
        elif op == '4':
            a, b = owner(int(a[1]) - 1), owner(int(a[2]) - 1)
            if a == b:
                continue
            dst, src = (a, b) if a < b else (b, a)
            keep = groups[dst]
            for c, v in groups.pop(src).items():
                u = keep.get(c)
                if u is None:
                    own[v] = dst
                    keep[c] = v
                else:
                    if rank[u] < rank[v]:
                        u, v = v, u
                    par[v] = u
                    if rank[u] == rank[v]:
                        rank[u] += 1
                    cnt[u] += cnt[v]
                    own[u] = dst
                    keep[c] = u
        # 최종 소속별 알파벳 구성 출력
        elif op == '5':
            for group in groups.values():
                result.append(' '.join(f'{chr(c + 97)} {cnt[group[c]]}' for c in sorted(group)))
    return result
