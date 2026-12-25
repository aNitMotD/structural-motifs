from collections import Counter

def solution(message, spoiler_ranges):

    # 1. 공백을 유지하는 방식으로 분리
    words = dict(enumerate(message.split(' ')))

    # 2. 단어별 스포일러 상태
    flags = {i: 0 for i in words}

    # 3. 원본 문자열의 문자 위치 추적
    position = 0

    for i, word in words.items():

        start = position
        end = start + len(word) - 1

        # 빈 문자열은 단어가 아님
        if word:
            for s, e in spoiler_ranges:

                # 단어와 스포일러 구간이 겹치는지 확인
                if start <= e and s <= end:
                    flags[i] = 1
                    break

        # 공백 한 칸의 위치까지 반영
        position += len(word) + 1

    # 4. 전체 단어 등장 횟수
    total = Counter(
        word for word in words.values()
        if word
    )

    # 5. 스포일러 단어 등장 횟수
    spoiler = Counter(
        words[i] for i in words
        if flags[i] == 1
    )

    # 6. 전체 - 스포일러 = 일반 단어
    normal = total - spoiler

    # 7. 일반 구간에 없는 스포일러 단어만 집계
    answer = sum(
        1 for word in spoiler
        if normal[word] == 0
    )

    return answer
