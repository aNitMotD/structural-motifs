# 문자열과 알파벳과 쿼리 — V2 / 문자열 검색과 집합 이동
# 구현: AI 활용
# 탐색 맥락: 비대상 구간 건너뛰기, 조각모음 연상, 문자열 검색 결과의 인덱스 및 임시 상태 활용.
# AI 구현: 알파벳별 위치 집합, 정규식 검색과 패턴 캐싱. 개별 소속 갱신은 남아 당시 시간 초과.
# 원본의 실행 로직 및 docstring은 변경하지 않았다.

"""v2: 고정 인덱스와 소속 추적, 대상 인덱스 직접 접근.

모티브: 스포 방지의 이중 인덱스, 미로주행의 불필요한 탐색 제거.
조각모음의 집합 단위 이동, 문자열 검색의 반환 인덱스 활용.
"""
import re
from functools import lru_cache


def solution(s, query):
    letters = [ord(c) - 97 for c in s]
    state = [0] * len(s)
    initial = {}
    for i, c in enumerate(letters):
        initial.setdefault(c, set()).add(i)
    groups = {0: initial}
    result = []

    # 원본에서 동일 검색 조건에 사용할 정규식을 임시 캐싱한다.
    @lru_cache(maxsize=256)
    def search_pattern(word):
        return re.compile('[' + word + ']')

    for gid, q in enumerate(query, 1):
        args = q.split()
        op = args[0]

        # 두 원소의 현재 소속 비교
        if op == '1':
            x, y = int(args[1]) - 1, int(args[2]) - 1
            result.append('YES' if state[x] == state[y] else 'NO')

        # 현재 소속의 지정 알파벳 전체 이동
        elif op == '2':
            src = state[int(args[1]) - 1]
            old = groups[src]
            new = {}
            for ch in set(args[2]):
                c = ord(ch) - 97
                bucket = old.pop(c, None)
                if bucket is None:
                    continue
                new[c] = bucket
                for i in bucket:
                    state[i] = gid
            if new:
                groups[gid] = new
                if not old:
                    del groups[src]

        # 원본 번호 범위의 지정 알파벳 이동
        elif op == '3':
            x, end = int(args[1]) - 1, int(args[2])
            word = ''.join(sorted(set(args[3])))
            new = {}
            # 정규식이 반환한 대상 위치만 Python 반복문에서 처리한다.
            for match in search_pattern(word).finditer(s, x, end):
                i = match.start()
                c = letters[i]
                src = state[i]
                old = groups[src]
                bucket = old[c]
                bucket.remove(i)
                if not bucket:
                    del old[c]
                    if not old:
                        del groups[src]
                if c not in new:
                    new[c] = set()
                new[c].add(i)
                state[i] = gid
            if new:
                groups[gid] = new

        # 먼저 생성된 소속을 유지하여 병합
        elif op == '4':
            x, y = int(args[1]) - 1, int(args[2]) - 1
            dst, src = sorted((state[x], state[y]))
            if dst == src:
                continue
            old = groups.pop(src)
            keep = groups[dst]
            for c, bucket in old.items():
                for i in bucket:
                    state[i] = dst
                if c in keep:
                    keep[c].update(bucket)
                else:
                    keep[c] = bucket

        # 최종 소속별 알파벳 구성 출력
        elif op == '5':
            for group in groups.values():
                result.append(' '.join(
                    f'{chr(c + 97)} {len(group[c])}' for c in sorted(group)
                ))

    return result
