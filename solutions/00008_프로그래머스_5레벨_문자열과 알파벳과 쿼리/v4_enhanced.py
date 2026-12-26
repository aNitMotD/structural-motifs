# 문자열과 알파벳과 쿼리 — V4 / 경계 일괄 갱신
# 구현: AI 활용
# 탐색 맥락: V3 통과 후 남은 연산을 검토하여 추가 성능 개선을 시도.
# AI 구현: 묶음 재사용과 단일 비트마스크의 경계 일괄 갱신 추가. 당시 전체 통과 및 성능 개선.
# 원본의 실행 로직 및 docstring은 변경하지 않았다.

"""v4: 경계 비트마스크 일괄 갱신과 묶음 전체 이동 시 재정리 생략.

모티브: FragBrake의 지연·국소 조각모음 확장, 경계 단위 일괄 처리.
"""
from bisect import bisect_left
from functools import lru_cache


class Bucket:
    __slots__ = ('parent', 'owner', 'count', 'rank')

    def __init__(self, owner, count):
        self.parent = self
        self.owner = owner
        self.count = count
        self.rank = 0


def root(b):
    while b.parent is not b:
        b.parent = b.parent.parent
        b = b.parent
    return b


def merge(a, b, owner):
    # 물리적인 대표 노드 선택과 논리적인 문자열 생성 순서를 분리한다.
    if a.rank < b.rank:
        a, b = b, a
    b.parent = a
    if a.rank == b.rank:
        a.rank += 1
    a.count += b.count
    a.owner = owner
    return a


class Runs:
    __slots__ = ('n', 'labels', 'blocks', 'top')

    def __init__(self, n, bucket):
        self.n = n
        self.labels = [None] * n
        self.labels[0] = bucket
        self.blocks = [0] * ((n + 63) >> 6)
        self.blocks[0] = 1
        self.top = 1

    def at(self, i):
        b, k = i >> 6, i & 63
        mask = self.blocks[b] & ((1 << (k + 1)) - 1)
        if not mask:
            b = (self.top & ((1 << b) - 1)).bit_length() - 1
            mask = self.blocks[b]
        return (b << 6) + mask.bit_length() - 1

    def after(self, i):
        b, k = i >> 6, i & 63
        mask = self.blocks[b] >> (k + 1)
        if mask:
            return (b << 6) + k + (mask & -mask).bit_length()
        mask = self.top >> (b + 1)
        if not mask:
            return self.n
        b += (mask & -mask).bit_length()
        mask = self.blocks[b]
        return (b << 6) + (mask & -mask).bit_length() - 1

    def put(self, i, bucket):
        self.labels[i] = bucket
        b = i >> 6
        if not self.blocks[b]:
            self.top |= 1 << b
        self.blocks[b] |= 1 << (i & 63)

    def remove(self, i):
        self.labels[i] = None
        b = i >> 6
        self.blocks[b] &= ~(1 << (i & 63))
        if not self.blocks[b]:
            self.top &= ~(1 << b)

    def owner(self, i):
        b = self.labels[i]
        if b is None:
            b = self.labels[self.at(i)]
        return (b if b.parent is b else root(b)).owner

    def extract(self, l, r, gid, groups, c):
        labels = self.labels
        p = l if labels[l] is not None else self.at(l)
        old = labels[p]
        j = self.after(l)
        length = r - l
        # 묶음 전체를 이동할 때는 새 경계 라벨이나 DSU 노드가 필요 없다.
        if j >= r:
            b = old if old.parent is old else root(old)
            if b.count == length:
                group = groups[b.owner]
                del group[c]
                if not group:
                    del groups[b.owner]
                b.owner = gid
                return b
            b.count -= length
            if j > r:
                self.put(r, b)
            new = Bucket(gid, length)
            if p == l:
                labels[l] = new
            else:
                self.put(l, new)
            return new

        new = Bucket(gid, length)
        start = l
        while True:
            b = old if old.parent is old else root(old)
            end = j if j < r else r
            b.count -= end - start
            if not b.count:
                group = groups[b.owner]
                del group[c]
                if not group:
                    del groups[b.owner]
            if j >= r:
                if j > r:
                    self.put(r, b)
                break
            old = labels[j]
            start = j
            nxt = self.after(j)
            self.remove(j)
            j = nxt
        if p == l:
            labels[l] = new
        else:
            self.put(l, new)
        return new


class CompactRuns:
    __slots__ = ('n', 'labels', 'mask')

    def __init__(self, n, bucket):
        self.n = n
        self.labels = [None] * n
        self.labels[0] = bucket
        self.mask = 1

    def owner(self, i):
        b = self.labels[i]
        if b is None:
            p = (self.mask & ((1 << i) - 1)).bit_length() - 1
            b = self.labels[p]
        return (b if b.parent is b else root(b)).owner

    def extract(self, l, r, gid, groups, c):
        labels = self.labels
        mask = self.mask
        leftbits = (1 << l) - 1
        inside = mask & (((1 << r) - 1) ^ leftbits)
        p = inside.bit_length() - 1
        if p < l:
            p = (mask & leftbits).bit_length() - 1
        old = labels[p]
        b = old if old.parent is old else root(old)
        length = r - l
        # 단일 구간의 묶음 전체를 옮기는 경우 논리적 소속만 변경한다.
        if p <= l and b.count == length:
            group = groups[b.owner]
            del group[c]
            if not group:
                del groups[b.owner]
            b.owner = gid
            return b
        # 내부 시작점들을 한꺼번에 제거한 뒤 새로운 시작점을 표시한다.
        updated = (mask ^ inside) | (1 << l)
        if r < self.n and labels[r] is None:
            labels[r] = b
            updated |= 1 << r
        end = r
        # 개별 문자가 아닌 기존 구간 경계를 역순으로 순회한다.
        while True:
            start = p if p > l else l
            b.count -= end - start
            if not b.count:
                group = groups[b.owner]
                del group[c]
                if not group:
                    del groups[b.owner]
            if p <= l:
                break
            labels[p] = None
            inside ^= 1 << p
            end = p
            p = inside.bit_length() - 1
            if p < l:
                p = (mask & leftbits).bit_length() - 1
            old = labels[p]
            b = old if old.parent is old else root(old)
        new = Bucket(gid, length)
        labels[l] = new
        self.mask = updated
        return new


def solution(s, query):
    letters = [ord(ch) - 97 for ch in s]
    positions = [[] for _ in range(26)]
    ranks = [0] * len(s)
    # 원본 번호와 알파벳 내 순번의 대응을 유지한다.
    for i, c in enumerate(letters):
        ranks[i] = len(positions[c])
        positions[c].append(i)

    @lru_cache(maxsize=1024)
    def word_indices(word):
        return tuple({ord(ch) - 97 for ch in word})

    initial = {}
    runs = [None] * 26
    for c, pos in enumerate(positions):
        if pos:
            bucket = Bucket(0, len(pos))
            initial[c] = bucket
            # 위치 배열의 길이에 따라 단일 마스크 또는 블록 마스크를 선택한다.
            runs[c] = (CompactRuns if len(pos) <= 8192 else Runs)(len(pos), bucket)
    groups = {0: initial}
    result = []

    def owner(i):
        return runs[letters[i]].owner(ranks[i])

    for gid, q in enumerate(query, 1):
        args = q.split()
        op = args[0]

        # 두 원소의 현재 소속 비교
        if op == '1':
            x, y = int(args[1]) - 1, int(args[2]) - 1
            result.append('YES' if owner(x) == owner(y) else 'NO')

        # 현재 소속의 지정 알파벳 전체 이동
        elif op == '2':
            src = owner(int(args[1]) - 1)
            old = groups[src]
            new = {}
            for c in word_indices(args[2]):
                b = old.pop(c, None)
                if b is not None:
                    b.owner = gid
                    new[c] = b
            if new:
                groups[gid] = new
                if not old:
                    del groups[src]

        # 원본 번호 범위의 지정 알파벳 이동
        elif op == '3':
            x, end = int(args[1]) - 1, int(args[2])
            new = {}
            for c in word_indices(args[3]):
                pos = positions[c]
                if not pos:
                    continue
                l, r = bisect_left(pos, x), bisect_left(pos, end)
                if l != r:
                    new[c] = runs[c].extract(l, r, gid, groups, c)
            if new:
                groups[gid] = new

        # 먼저 생성된 소속을 유지하여 병합
        elif op == '4':
            x, y = int(args[1]) - 1, int(args[2]) - 1
            a, b = owner(x), owner(y)
            if a == b:
                continue
            dst, src = (a, b) if a < b else (b, a)
            keep = groups[dst]
            for c, bucket in groups.pop(src).items():
                if c in keep:
                    keep[c] = merge(keep[c], bucket, dst)
                else:
                    bucket.owner = dst
                    keep[c] = bucket

        # 최종 소속별 알파벳 구성 출력
        elif op == '5':
            for group in groups.values():
                result.append(' '.join(
                    f'{chr(c + 97)} {group[c].count}' for c in sorted(group)
                ))
    return result
