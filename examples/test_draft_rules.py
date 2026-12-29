import unittest

from draft_rules import DraftRequest, Kind, MissingInput, UnreadableAnswer, write_draft


class FakeModel:
    def __init__(self, answer='{"text": "완성"}'):
        self.answer = answer
        self.calls = []

    def __call__(self, kind, inputs):
        self.calls.append((kind, inputs))
        return self.answer


class RequiredInputTest(unittest.TestCase):
    def test_post_needs_keyword(self):
        model = FakeModel()
        with self.assertRaises(MissingInput):
            write_draft(DraftRequest(Kind.POST), model)
        self.assertEqual(model.calls, [])

    def test_comment_sends_keyword_only(self):
        model = FakeModel()
        request = DraftRequest(Kind.COMMENT, keyword="유산지 크기", parent_comment="안 쓰는 값")
        write_draft(request, model)
        self.assertEqual(model.calls, [(Kind.COMMENT, {"keyword": "유산지 크기"})])

    def test_reply_needs_parent_comment(self):
        model = FakeModel()
        for parent_comment in ("", "   "):
            with self.subTest(parent_comment=parent_comment):
                request = DraftRequest(Kind.REPLY, "유산지 크기", parent_comment)
                with self.assertRaises(MissingInput):
                    write_draft(request, model)
        self.assertEqual(model.calls, [])

    def test_reply_sends_keyword_and_parent_comment(self):
        model = FakeModel()
        write_draft(DraftRequest(Kind.REPLY, "유산지 크기", "몇 호를 쓰세요?"), model)
        expected = {"keyword": "유산지 크기", "parent_comment": "몇 호를 쓰세요?"}
        self.assertEqual(model.calls, [(Kind.REPLY, expected)])


class ReadAnswerTest(unittest.TestCase):
    request = DraftRequest(Kind.POST, keyword="유산지 크기")

    def test_reads_json_in_any_wrapping(self):
        answers = {
            "그대로": '{"text": "완성"}',
            "코드 블록": '```json\n{"text": "완성"}\n```',
            "코드 블록 뒤에 중괄호": '```json\n{"text": "완성"}\n```\n참고: {키워드}는 바꿔 쓰세요',
            "앞뒤에 말이 붙음": '결과예요. {"text": "완성"} 확인해 주세요.',
        }
        for name, answer in answers.items():
            with self.subTest(name):
                result = write_draft(self.request, FakeModel(answer))
                self.assertEqual(result, {"text": "완성"})

    def test_rejects_answer_without_json_object(self):
        for answer in ("그냥 글이에요", "[1, 2]", "{깨진 값}"):
            with self.subTest(answer=answer):
                with self.assertRaises(UnreadableAnswer):
                    write_draft(self.request, FakeModel(answer))


if __name__ == "__main__":
    unittest.main()
