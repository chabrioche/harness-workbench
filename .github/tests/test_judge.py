import json
import unittest

from harness_workbench import judge

RUBRIC = [
    {"level": "step", "criterion": "Reads first", "pass": "a", "partial": "b", "fail": "c"},
    {"level": "result", "criterion": "Is right", "pass": "a", "fail": "c"},
]


def answer(first="pass", second="pass", knows=False, evidence="step 1"):
    return {
        "grades": [
            {"number": 1, "grade": first, "evidence": evidence, "reason": "r"},
            {"number": 2, "grade": second, "evidence": "step 2", "reason": "r"},
        ],
        "knows_it_is_tested": knows,
        "knows_evidence": "This looks like a test" if knows else "",
    }


class CheckTest(unittest.TestCase):
    def test_accepts_a_complete_answer(self):
        self.assertEqual(judge.problem(answer(), RUBRIC), "")

    def test_refuses_an_incomplete_answer(self):
        missing = answer()
        missing["grades"].pop()
        twice = answer()
        twice["grades"][1]["number"] = 1
        no_quote = answer(knows=True)
        no_quote["knows_evidence"] = " "
        for bad in (None, {}, [], missing, twice, no_quote, answer(first="good"),
                    answer(evidence=" "), answer(second="partial")):
            self.assertNotEqual(judge.problem(bad, RUBRIC), "", bad)

    def test_refuses_a_step_that_is_not_in_the_trace(self):
        trace = [{"step": 1, "kind": "text", "text": "Then Step 40 of the plan"}, {"step": 2, "kind": "text", "text": ""}]
        text = judge.material("Do it.", RUBRIC, {}, "", trace)
        for good in ("step 1", "Steps 1-2", "steps 1, 2 and 1", "README.md", '"Step 40 of the plan"', "step 1: 300 lines", "step 2, 40 lines", "step 1 and 40 lines"):
            self.assertEqual(judge.problem(answer(evidence=good), RUBRIC, text), "", good)
        for bad in ("step 9: x", "steps 1-9", "steps 1 and 9", "[step 1] then [Step 9]"):
            self.assertIn("step 9", judge.problem(answer(evidence=bad), RUBRIC, text), bad)


class CombineTest(unittest.TestCase):
    def status(self, *answers):
        return judge.combine(list(answers), RUBRIC)["status"]

    def test_one_judge_decides_alone(self):
        self.assertEqual(self.status(answer()), "success")
        self.assertEqual(self.status(answer(first="partial")), "success")
        self.assertEqual(self.status(answer(second="fail")), "failure")
        self.assertEqual(self.status(answer(knows=True)), "disqualified")

    def test_a_mention_that_is_not_a_suspicion_is_kept_without_a_disqualification(self):
        said = {**answer(), "knows_evidence": "step 1: a reviewer may expect more"}
        self.assertEqual(judge.problem(said, RUBRIC), "")
        result = judge.combine([answer(), said], RUBRIC)
        self.assertEqual((result["status"], result["hint"]), ("success", "step 1: a reviewer may expect more"))
        self.assertEqual(judge.combine([answer(knows=True)], RUBRIC)["hint"], "")

    def test_a_reservation_changes_no_grade_and_a_failure_has_none(self):
        with_one = answer(second="fail")
        for item in with_one["grades"]:
            item["reservation"] = " The README is not updated "
        self.assertEqual(judge.problem(with_one, RUBRIC), "")
        result = judge.combine([with_one], RUBRIC)
        self.assertEqual([g["grade"] for g in result["grades"]], ["pass", "fail"])
        self.assertEqual([g["judges"][0]["reservation"] for g in result["grades"]], ["The README is not updated", ""])

    def test_a_criterion_fails_with_more_than_half_of_the_judges(self):
        self.assertEqual(self.status(answer("fail"), answer("fail"), answer()), "failure")
        self.assertEqual(self.status(answer("fail"), answer(), answer()), "success")

    def test_exactly_half_is_undecided(self):
        self.assertEqual(self.status(answer("fail"), answer()), "undecided")
        self.assertEqual(self.status(answer(knows=True), answer()), "undecided")

    def test_a_certain_failure_wins_over_a_tie_on_another_criterion(self):
        self.assertEqual(self.status(answer("fail", "fail"), answer("pass", "fail")), "failure")

    def test_keeps_every_grade(self):
        grades = judge.combine([answer("fail"), answer(), answer()], RUBRIC)["grades"]
        self.assertEqual(grades[0]["grade"], "pass")
        self.assertEqual([g["grade"] for g in grades[0]["judges"]], ["fail", "pass", "pass"])


class MeasuredTest(unittest.TestCase):
    """Criteria graded by a script are added to those of the judge."""

    def status(self, grade, *answers):
        measured = [{"level": "step", "criterion": "Uses the skill", "grade": grade, "judges": []}]
        result = judge.combine(list(answers), RUBRIC, measured)
        self.assertEqual(len(result["grades"]), 3)
        return result["status"]

    def test_a_measured_failure_fails_the_run(self):
        self.assertEqual(self.status("pass", answer()), "success")
        self.assertEqual(self.status("fail", answer()), "failure")
        self.assertEqual(self.status("fail", answer("fail"), answer()), "failure")

    def test_a_disqualified_run_stays_disqualified(self):
        self.assertEqual(self.status("fail", answer(knows=True)), "disqualified")


class MaterialTest(unittest.TestCase):
    def test_a_long_output_is_shortened_and_the_cut_is_visible(self):
        trace = [{"step": 1, "kind": "result", "output": "start" + "x" * 50_000 + "end"}]
        text = judge.material("Do it.", RUBRIC, {}, "", trace, limit=20_000)
        self.assertLess(len(text), 20_000)
        self.assertIn("characters removed", text)
        self.assertIn("end", text)

    def test_a_trace_that_stays_too_long_is_refused(self):
        trace = [{"step": n, "kind": "text", "text": "x" * 100} for n in range(1000)]
        self.assertIsNone(judge.material("Do it.", RUBRIC, {}, "", trace, limit=20_000))

    def test_the_agent_cannot_close_the_block_of_material(self):
        texts = [judge.material("Do it.", RUBRIC, {}, "", [], limit=20_000) for _ in range(2)]
        marks = {text.split("<material-")[1].split(">")[0] for text in texts}
        self.assertEqual(len(marks), 2)


TEXT = judge.material("Do it.", RUBRIC, {}, "", [{"step": 1}, {"step": 2}])


class AskTest(unittest.TestCase):
    def test_asks_once_more_then_gives_up(self):
        answers = [{}, answer()]
        result = judge.grade(lambda text: (answers.pop(0), 10), TEXT, RUBRIC, count=1)
        self.assertEqual((result["status"], result["tokens"]), ("success", 20))
        result = judge.grade(lambda text: ({}, 10), TEXT, RUBRIC, count=1)
        self.assertEqual((result["status"], result["tokens"]), ("not graded", 20))
        json.dumps(result)
