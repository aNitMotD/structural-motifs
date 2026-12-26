# 문자열과 알파벳과 쿼리 — V3 / 구간 경계와 묶음 소속 관리
# 구현: AI 활용
# 탐색 맥락: 3번 쿼리의 묶음 일부 이동에서 구상 중이던 FragBrake의 지연 조각모음을 연상.
# AI 구현: 알파벳별 위치 압축, 경계 비트마스크 및 DSU로 논리적 소속과 구조 재정리 분리. 당시 최초 전체 통과.
# 원본의 실행 로직 및 docstring은 변경하지 않았다.

"""v3: 알파벳별 구간 경계와 묶음 단위 소속 갱신.

모티브: 스포 방지의 이중 인덱스, FragBrake의 지연·국소 조각모음.
논리적 소속은 즉시 변경하고, 구간 재정리는 필요한 경계에서만 수행.
"""
from bisect import bisect_left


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

    # 구간 시작점의 묶음 대표를 통해 논리적 소속을 조회한다.
    def owner(self, i):
        return root(self.labels[self.at(i)]).owner

    def extract(self, l, r, new, groups, c):
        # [l, r) 구간을 하나의 새 구간으로 대체하고 바깥쪽 경계는 보존한다.
        p = self.at(l)
        old = self.labels[p]
        j = self.after(l)
        start = l
        while True:
            b = root(old)
            end = min(j, r)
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
            old = self.labels[j]
            start = j
            self.remove(j)
            j = self.after(j)
        self.put(l, new)


def solution(s, query):
    letters = [ord(ch) - 97 for ch in s]
    positions = [[] for _ in range(26)]
    ranks = [0] * len(s)
    # 원본 번호와 알파벳 내 순번의 대응을 유지한다.
    for i, c in enumerate(letters):
        ranks[i] = len(positions[c])
        positions[c].append(i)

    initial = {}
    runs = [None] * 26
    for c, pos in enumerate(positions):
        if pos:
            bucket = Bucket(0, len(pos))
            initial[c] = bucket
            runs[c] = Runs(len(pos), bucket)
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
            for ch in set(args[2]):
                c = ord(ch) - 97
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
            for ch in set(args[3]):
                c = ord(ch) - 97
                pos = positions[c]
                if not pos:
                    continue
                l = bisect_left(pos, x)
                r = bisect_left(pos, end)
                if l == r:
                    continue
                b = Bucket(gid, r - l)
                runs[c].extract(l, r, b, groups, c)
                new[c] = b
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
