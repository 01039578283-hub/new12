"""Parent-facing worked examples and neighborhood shortcuts for existing HTML routes."""
import re
from collections import defaultdict
from html import escape, unescape
from pathlib import Path
from urllib.parse import unquote, urlsplit

# Keys identify the purpose of a page. Examples are home exercises, not course promises.
EXAMPLES = {
    '초3 수학': (
        '나눗셈을 식으로 쓰기 어렵다면?',
        '사탕 12개를 3명에게 똑같이 나눌 때와 한 봉지에 3개씩 담을 때를 그려 보세요. 두 답이 모두 4여도 하나는 사탕 개수, 다른 하나는 봉지 수입니다.'),
    '초3 영어': (
        '낱말을 그림 없이도 알아볼까요?',
        '아이가 아는 물건 세 가지의 이름을 영어로 적어 보세요. 글자를 보고 물건을 고른 뒤 순서를 바꿔 다시 읽으면 그림이나 위치에 기대는 낱말을 찾을 수 있습니다.'),
    '초4 수학': (
        '큰 수를 읽을 때 자릿수가 헷갈리나요?',
        '12,040과 12,400에서 숫자 4가 각각 얼마를 뜻하는지 말해 보세요. 자릿값을 잘못 읽었다면 계산 문제보다 수를 풀어 쓰는 연습부터 해 보세요.'),
    '초4 영어': (
        '질문을 듣고 같은 대답만 하나요?',
        '“What is it?”과 “Where is it?”을 같은 물건에 대해 물어보세요. 아이가 이름을 말해야 할 때와 위치를 말해야 할 때를 구별하는지 봅니다.'),
    '초5 수학': (
        '분모가 다른 분수를 바로 더하나요?',
        '같은 크기의 종이 두 장에 각각 1/2과 1/3을 칠한 뒤 둘 다 여섯 칸으로 나눠 보세요. 3칸과 2칸을 더할 수 있는 까닭을 말하면 통분의 의미를 이해한 것입니다.'),
    '초5 영어': (
        '문장을 읽는데 시간이 자꾸 바뀌나요?',
        '짧은 일기에서 yesterday와 every day에 밑줄을 긋고 각각 어떤 동사와 쓰였는지 찾아보세요. 시간 표현 하나를 바꾸고 동사도 바꿔 읽어 봅니다.'),
    '초6 수학': (
        '비와 비율을 혼동한다면?',
        '주스 2컵에 물 3컵을 섞었다고 해 보세요. 주스와 물의 비는 2 대 3이고 전체에서 주스가 차지하는 비율은 2/5입니다. 무엇을 기준으로 삼았는지 두 그림에 표시해 보세요.'),
    '초6 영어': (
        '긴 문장을 어디서 끊어 읽을까요?',
        '교과서에서 장소와 시간을 함께 말하는 문장을 찾아 두 표현을 잠시 가립니다. 남은 문장으로 누가 무엇을 하는지 말한 뒤 정보를 하나씩 붙여 보세요.'),
    '중1 수학': (
        '음수의 뺄셈에서 부호를 놓치나요?',
        '기온이 영하 3도에서 영상 2도로 올랐다면 수직선에 두 지점을 표시해 보세요. 이동한 칸 수를 구한 뒤 2−(−3)이 5가 되는 이유를 설명해 봅니다.'),
    '중1 영어': (
        '주어가 바뀌면 무엇을 고칠까요?',
        '“I walk to school.”의 주어를 Mina로 바꿔 쓰고, 그 문장을 다시 부정문으로 써 보세요. walks와 doesn’t walk에서 달라진 부분을 나란히 비교합니다.'),
    '중2 수학': (
        '두 조건을 한 식에 몰아넣나요?',
        '공책과 연필을 합쳐 7개 샀고 공책이 1개 더 많다고 해 보세요. 합과 차를 각각 식으로 옮긴 뒤 공책 4개, 연필 3개가 두 조건을 모두 만족하는지 확인하세요.'),
    '중2 영어': (
        '접속사 뒤의 내용을 놓친다면?',
        '교과서에서 because가 들어간 문장 하나를 골라 원인과 결과를 두 칸에 적으세요. 원인을 가린 상태에서 왜 그런 결과가 나왔는지 영어로 답해 보세요.'),
    '중3 수학': (
        '인수분해를 했는데 정답이 다른가요?',
        '본인이 구한 두 인수를 다시 곱해 보세요. 가운데 항만 다르면 두 수의 합을, 상수항이 다르면 곱과 부호를 다시 살피세요.'),
    '중3 영어': (
        '관계대명사로 연결된 문장이 길다면?',
        '꾸밈을 받는 명사를 동그라미로 표시하세요. 그 명사를 두 번 써서 짧은 두 문장으로 나눈 뒤 원문과 같은 뜻인지 확인합니다.'),
    '고1 수학': (
        '식을 바꾸며 조건을 빠뜨렸나요?',
        '풀이에서 식의 양변을 같은 문자식으로 나눈 줄을 찾아보세요. 그 식이 0인 경우를 원래 문제에 넣고 빠진 해가 없는지 확인합니다.'),
    '고1 영어': (
        '빈칸의 뜻을 감으로 고른다면?',
        '선택지를 가리고 앞 문장과 뒷문장이 같은 방향인지 반대 방향인지 먼저 적으세요. 그 판단을 뒷받침하는 표현을 찾아 예상한 내용과 보기를 비교합니다.'),
    '고2 수학': (
        '풀이의 첫 줄이 생각나지 않나요?',
        '막힌 문제와 이미 푼 예제에서 주어진 조건과 구할 값을 각각 두 칸에 적으세요. 공통 조건 하나를 골라 예제의 첫 식을 새 문제에 써도 되는 근거를 확인합니다.'),
    '고2 영어': (
        '요약문에서 핵심을 놓치나요?',
        '문단마다 예시를 괄호로 묶고 나머지 문장으로 주장을 한 줄로 줄여 보세요. 요약문에 원문보다 더 강한 표현이 들어가지 않았는지 비교합니다.'),
    '전국-초등': (
        '숙제를 시작할 때 어떤 도움이 필요한가요?',
        '도움 없이 한 문제를 읽고 풀어 보게 한 뒤 아이가 먼저 물어본 말을 그대로 적으세요. 뜻풀이가 필요했는지 풀이 순서가 필요했는지 구분해 상담할 수 있습니다.'),
    '전국-중등': (
        '학교 과제와 시험 공부가 겹치면?',
        '이번 주 마감일과 시험 범위표를 나란히 펴고 두 자료에 모두 있는 단원을 찾으세요. 그 단원의 과제를 먼저 끝내고, 답을 가리고 다시 풀 날짜를 정합니다.'),
    '전국-고등': (
        '시험 직전에 남길 문제는 어떻게 고를까요?',
        '시간을 주면 풀 수 있는 문제와 해설을 읽어도 막히는 문제를 나누세요. 앞쪽은 시간을 재고, 뒤쪽은 첫 질문을 써서 가져갑니다.'),
    '보습': (
        '새 단원 전에 어디까지 복습할까요?',
        '최근 숙제의 첫 오답에서 쓰인 개념을 찾아 앞 단원 예제 한 개를 풀어 보세요. 예제를 혼자 풀었다면 새 문제에서 달라진 조건을 비교할 차례입니다.'),
    '소수정예': (
        '인원과 함께 무엇을 물어볼까요?',
        '최근 틀린 문제 한 장을 보여 주며 학생이 풀이를 설명할 기회가 있는지 물어보세요. 같은 시간에 진도가 다른 학생들은 언제 질문하고 피드백을 받는지도 확인하세요.'),
    '영수': (
        '두 과목을 함께 시작해도 될까요?',
        '지난주 영어와 수학 숙제에 실제로 걸린 시간을 따로 적고 일정표의 빈칸에 배치해 보세요. 복습할 날까지 확보되는지 확인한 뒤 가능한 요일을 물어봅니다.'),
    '전문': (
        '우리 아이에게 맞는 설명은 어떤 방식일까요?',
        '아이에게 해설을 읽고 이해한 문제와 스스로 다시 풀 수 있는 문제를 골라 달라고 해 보세요. 두 문제가 다르면 설명 뒤에 혼자 풀 기회가 얼마나 있는지 물어보세요.'),
    '전문-초등': (
        '외운 다음 날에도 기억나는지 어떻게 볼까요?',
        '전날 배운 낱말이나 계산 방법을 보지 않고 설명하게 해 보세요. 첫 단서만 주면 이어 갈 수 있는 부분과 처음부터 다시 배울 부분을 나눕니다.'),
    '전문-중등': (
        '학교 시험에 맞춘 복습은 어디서 시작할까요?',
        '교과서 예제와 학교 학습지의 비슷한 문제를 한 개씩 골라 다른 조건에 밑줄을 그으세요. 조건이 달라지며 풀이가 바뀐 지점을 질문으로 만듭니다.'),
    '전문-고등': (
        '오래 걸린 문제와 틀린 문제 중 무엇부터 볼까요?',
        '시간 제한을 풀고 다시 시도해 보세요. 혼자 해결됐다면 오래 걸린 단계에 표시하고, 여전히 막히면 그 줄에서 필요한 개념을 찾아봅니다.'),
    '전문-수학': (
        '예제를 보고는 풀지만 혼자 시작하지 못한다면?',
        '예제에서 풀이 첫 줄만 가려 보세요. 조건을 그림으로 바꿀지 식으로 적을지 정하고, 예제와 다른 방법을 골랐다면 이유를 적어 보세요.'),
    '전문-영어': (
        '문장을 외웠는데 응용이 어렵다면?',
        '최근 읽은 문장에서 주어와 시간 표현을 한 번에 하나씩 바꿔 보세요. 원문과 달라져야 하는 동사나 대명사를 직접 찾아 표시합니다.'),
    '전문-영수': (
        '영어와 수학에서 같은 어려움이 보이나요?',
        '영어 지문에서 판단 근거를 놓친 문장과 수학 문제에서 빠뜨린 조건을 나란히 적어 보세요. 긴 글에서 필요한 단서를 찾는 연습이 두 과목 모두에 필요한지 살펴봅니다.'),
}

TINT, INK = '#fff2e8', '#803714'
CARD = re.compile(r'<article class="cd-card cd-center"[^>]*>.*?</article>', re.S)
HOME = []  # Grade and subject directories already have home links.


def _role(path, intent):
    if path.startswith('/과목별학원/'):
        return intent if intent in EXAMPLES else None
    if path.startswith('/전국학원/'):
        key = '전국-' + intent
        return key if key in EXAMPLES else None
    if path.startswith('/지점안내/'):
        if '전문학원/' in path:
            tail = path.rstrip('/').rsplit('/', 1)[-1]
            key = '전문' if tail.endswith('전문학원') else '전문-' + tail
            return key if key in EXAMPLES else None
        for name in ('보습', '소수정예', '영수'):
            if path.endswith(name + '학원/'):
                return name
    return None


def _options(subjects):
    yield '전문', '학년별 복습'
    if {'영어', '수학'} <= subjects:
        yield '전문-영수', '영어·수학 비교'


def _attach(raw, links):
    return raw[:-10] + links + '</article>'


def _home(page, links):
    return page


def _path(tag):
    href = re.search(r'\bhref="([^"]+)"', tag)
    return unquote(urlsplit(unescape(href[1])).path) if href else None


def _links(pairs, label):
    items = ''.join(
        '<a data-study-route href="' + escape(path) + '" style="display:inline-flex;'
        'align-items:center;box-sizing:border-box;min-height:40px;padding:6px 10px;'
        'background:' + TINT + ';color:' + INK + ';border-radius:8px;font-size:14px;'
        'font-weight:600;line-height:1.45;word-break:keep-all;overflow-wrap:anywhere;'
        'text-underline-offset:3px;text-decoration:underline">' + escape(text) + '</a>'
        for path, text in pairs)
    if not items:
        return ''
    return ('<nav aria-label="' + escape(label) + '" data-study-routes '
            'style="display:flex;flex-wrap:wrap;align-items:center;gap:6px;'
            'margin:12px 0 0;padding:0;position:relative;min-width:0">' + items + '</nav>')


class LocalStudy:
    def __init__(self, info, grades):
        self.areas = info['areas']
        self.grades = grades
        self.questions = {}
        self.by_area = defaultdict(dict)
        self.centers = defaultdict(list)
        for key, (_, _, hub) in self.areas.items():
            self.centers[hub].append(key)
        for path, (key, index) in info['routes'].items():
            role = _role(path, info['topics'][index][-1])
            if role is None:  # Preserve an unfamiliar future route as authored.
                continue
            assert role not in self.by_area[key], (key, role)
            self.by_area[key][role] = path
            self.questions[path] = EXAMPLES[role]
        assert self.centers and self.questions

    def apply(self, path, page):
        if path not in self.questions:
            return page
        question, answer = self.questions[path]
        start = page.index('<h2 ', page.index('data-study-advice='))
        end = page.index('<section data-grade-source=', start)
        copy = page[start:end]
        for pattern, text in [(r'(<h2 [^>]+>)[^<]*(</h2>)', question),
                              (r'(<p itemprop="text"[^>]*>)[^<]*(</p>)', answer)]:
            copy, n = re.subn(pattern, lambda m: m[1] + escape(text) + m[2], copy)
            assert n == 1, path
        return page[:start] + copy + page[end:]

    def shortcuts(self, hub, urls):
        pairs = []
        for key in sorted(self.centers[hub]):
            area, branch, actual = self.areas[key]
            assert hub == actual
            subjects = {subject for subject, _, levels in self.grades.get(branch, []) if levels}
            for role, label in _options(subjects):
                target = self.by_area[key].get(role)
                if target:
                    assert target in urls and target in self.questions
                    pairs.append((target, area + ' ' + label))
        return _links(pairs, self.areas[self.centers[hub][0]][1] + ' 동네별 학습 자료')

    def region(self, page, region, urls):
        seen = set()
        def card(match):
            raw = match[0]
            hub = _path(raw)
            if hub not in self.centers:
                return raw
            assert hub.startswith(region) and hub not in seen, hub
            seen.add(hub)
            links = self.shortcuts(hub, urls)
            return _attach(raw, links) if links else raw
        assert 'data-study-routes' not in page
        result = CARD.sub(card, page)
        assert seen == {hub for hub in self.centers if hub.startswith(region)}, region
        return result

    def directories(self, output, urls):
        changed = set()
        regions = {hub.rstrip('/').rsplit('/', 1)[0] + '/' for hub in self.centers}
        for path in sorted(regions | ({'/'} if HOME else set())):
            assert path in urls and path.startswith('/') and '..' not in path.split('/')
            file = output / path.lstrip('/') / 'index.html'
            page = file.read_bytes().decode('utf8')
            if path == '/':
                assert all(dest in urls for dest, _ in HOME)
                updated = _home(page, _links(HOME, '학년·과목별 동네 찾기'))
            else:
                updated = self.region(page, path, urls)
            if updated != page:
                file.write_bytes(updated.encode('utf8'))
                changed.add(path)
        return changed
