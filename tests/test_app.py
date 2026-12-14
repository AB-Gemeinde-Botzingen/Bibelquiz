import copy
import json
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from werkzeug.security import generate_password_hash

from app import (
    BASE,
    CATEGORIES,
    LEVELS,
    create_app,
    evaluate_answer,
    load_questions,
    save_questions,
    validate_questions,
)

RELEASE_QUESTIONS = BASE / "deployment" / "release-catalog" / "questions.json"


class QuestionsTests(unittest.TestCase):
    def setUp(self):
        self.data = [
            q for q in load_questions(RELEASE_QUESTIONS) if q["category"] in CATEGORIES
        ]
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "questions.json"
        save_questions(self.path, self.data)

    def tearDown(self):
        self.temp.cleanup()

    def test_example_catalog(self):
        self.assertGreaterEqual(len(self.data), 30)
        self.assertEqual(len({q["id"] for q in self.data}), len(self.data))
        self.assertEqual({q["category"] for q in self.data}, set(CATEGORIES))
        for level in LEVELS:
            self.assertGreaterEqual(sum(q["difficulty"] == level for q in self.data), 5)

    def test_reject_invalid_fields(self):
        for field, value in [
            ("correct", True),
            ("correct", 8),
            ("question", ""),
            ("category", "Unbekannt"),
            ("options", ["A", "A", "B", "C"]),
            ("type", "free_text"),
        ]:
            with self.subTest(field=field):
                data = copy.deepcopy(self.data)
                data[0][field] = value
                with self.assertRaises(ValueError):
                    validate_questions(data)

    def test_duplicate_ids_and_missing_level(self):
        data = copy.deepcopy(self.data)
        data[1]["id"] = data[0]["id"]
        with self.assertRaises(ValueError):
            validate_questions(data)
        with self.assertRaises(ValueError):
            validate_questions([q for q in self.data if q["difficulty"] != "Experte"])

    def test_true_false_order(self):
        data = copy.deepcopy(self.data)
        next(q for q in data if q["type"] == "true_false")["options"] = [
            "Falsch",
            "Wahr",
        ]
        with self.assertRaises(ValueError):
            validate_questions(data)

    def test_answer_evaluation(self):
        for q in self.data:
            for index in range(len(q["options"])):
                result = evaluate_answer(q, index)
                self.assertEqual(result["correct"], index == q["correct"])
                self.assertEqual(result["points"], 100 if index == q["correct"] else 0)
                self.assertEqual(result["solution"], q["options"][q["correct"]])
            for value in (-1, 99, True, "0", None):
                with self.assertRaises(ValueError):
                    evaluate_answer(q, value)

    def test_json_roundtrip(self):
        self.assertEqual(load_questions(self.path), self.data)

    def test_invalid_save_preserves_file(self):
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            save_questions(self.path, [])
        self.assertEqual(before, self.path.read_bytes())

    def test_write_failure_preserves_file_and_cleans_temp(self):
        before = self.path.read_bytes()
        with (
            patch("app.os.replace", side_effect=OSError("Disk error")),
            self.assertRaises(OSError),
        ):
            save_questions(self.path, self.data)
        self.assertEqual(before, self.path.read_bytes())
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])


class ApplicationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "questions.json"
        self.data = [
            q for q in load_questions(RELEASE_QUESTIONS) if q["category"] in CATEGORIES
        ]
        save_questions(self.path, self.data)
        self.app = create_app(
            {
                "TESTING": True,
                "QUESTIONS_PATH": self.path,
                "ADMIN_PASSWORD_HASH": generate_password_hash("test-password"),
            }
        )
        self.client = self.app.test_client()
        self.assertEqual(self.client.get("/").status_code, 200)
        with self.client.session_transaction() as sess:
            self.token = sess["csrf"]

    def tearDown(self):
        self.temp.cleanup()

    def post(self, path, body):
        return self.client.post(path, json=body, headers={"X-CSRF-Token": self.token})

    def test_csrf_and_admin_protection(self):
        self.assertEqual(
            self.client.post("/api/start", json={"mode": "wheel"}).status_code, 403
        )
        self.assertEqual(self.client.get("/api/admin/questions").status_code, 401)
        self.assertEqual(self.post("/api/admin/import", self.data).status_code, 401)
        self.assertEqual(
            self.post("/api/admin/login", {"password": "wrong"}).status_code, 401
        )
        self.assertEqual(
            self.post("/api/admin/login", {"password": "test-password"}).status_code,
            200,
        )
        self.assertEqual(self.client.get("/api/admin/questions").status_code, 200)

    def test_logo_upload_persistence_and_reset(self):
        endpoint = "/api/admin/logo"
        headers = {"X-CSRF-Token": self.token}
        with self.client.get("/logo.png") as response:
            self.assertEqual(response.status_code, 200)
            default_logo = response.get_data()
        image = BytesIO()
        Image.new("RGB", (800, 400), "purple").save(image, format="JPEG")
        self.assertEqual(
            self.client.put(
                endpoint, data=image.getvalue(), headers=headers
            ).status_code,
            401,
        )
        self.assertEqual(
            self.post("/api/admin/login", {"password": "test-password"}).status_code,
            200,
        )
        self.assertEqual(
            self.client.put(endpoint, data=image.getvalue()).status_code, 403
        )
        self.assertEqual(
            self.client.put(
                endpoint, data=image.getvalue(), headers=headers
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.put(endpoint, data=b"<svg/>", headers=headers).status_code, 400
        )

        restarted = create_app({"TESTING": True, "QUESTIONS_PATH": self.path})
        with restarted.test_client().get("/logo.png") as response:
            self.assertEqual(response.mimetype, "image/png")
            with Image.open(BytesIO(response.data)) as saved:
                self.assertEqual((saved.format, saved.size), ("PNG", (512, 256)))

        self.assertEqual(self.client.delete(endpoint, headers=headers).status_code, 200)
        with self.client.get("/logo.png") as response:
            self.assertEqual(response.data, default_logo)

    def test_quiz_five_unique_questions_and_score(self):
        for level in LEVELS:
            for all_correct in (True, False):
                with self.subTest(level=level, all_correct=all_correct):
                    started = self.post(
                        "/api/start", {"mode": "quiz", "difficulty": level}
                    ).get_json()
                    gid = started["game_id"]
                    current = started
                    ids = set()
                    for i in range(5):
                        q = current["question"]
                        self.assertNotIn("correct", q)
                        self.assertEqual(q["difficulty"], level)
                        self.assertNotIn(q["id"], ids)
                        ids.add(q["id"])
                        full = next(item for item in self.data if item["id"] == q["id"])
                        index = (
                            full["correct"]
                            if all_correct
                            else (full["correct"] + 1) % len(full["options"])
                        )
                        payload = {
                            "game_id": gid,
                            "question_id": q["id"],
                            "answer": index,
                        }
                        result = self.post("/api/answer", payload)
                        self.assertEqual(result.status_code, 200)
                        self.assertEqual(
                            result.get_json()["score"],
                            (i + 1) * 100 if all_correct else 0,
                        )
                        self.assertEqual(
                            self.post("/api/answer", payload).status_code, 400
                        )
                        current = self.post("/api/next", {"game_id": gid}).get_json()
                    self.assertTrue(current["done"])
                    self.assertEqual(current["score"], 500 if all_correct else 0)

    def test_wheel_category_matches_question(self):
        for _ in range(40):
            response = self.post("/api/start", {"mode": "wheel"})
            self.assertEqual(response.status_code, 200)
            data = response.get_json()
            self.assertEqual(data["category"], data["question"]["category"])
            self.assertEqual(data["total"], 1)

    def test_next_before_answer_and_stale_game(self):
        old = self.post("/api/start", {"mode": "wheel"}).get_json()
        self.assertEqual(
            self.post("/api/next", {"game_id": old["game_id"]}).status_code, 400
        )
        self.post("/api/reset", {})
        self.assertEqual(
            self.post(
                "/api/answer",
                {
                    "game_id": old["game_id"],
                    "question_id": old["question"]["id"],
                    "answer": 0,
                },
            ).status_code,
            400,
        )

    def test_admin_create_edit_delete_import_export(self):
        self.post("/api/admin/login", {"password": "test-password"})
        q = dict(self.data[0], id="new", question="Neue Testfrage?")
        self.assertEqual(self.post("/api/admin/questions", q).status_code, 200)
        q["question"] = "Geänderte Testfrage?"
        self.assertEqual(self.post("/api/admin/questions?id=new", q).status_code, 200)
        self.assertEqual(load_questions(self.path)[-1]["question"], q["question"])
        deleted = self.client.delete(
            "/api/admin/questions/new", headers={"X-CSRF-Token": self.token}
        )
        self.assertEqual(deleted.status_code, 200)
        before = self.path.read_bytes()
        self.assertEqual(self.post("/api/admin/import", []).status_code, 400)
        self.assertEqual(before, self.path.read_bytes())
        self.assertEqual(self.post("/api/admin/import", self.data).status_code, 200)
        exported = self.client.get("/api/admin/export")
        self.assertEqual(exported.get_json(), self.data)
        self.assertIn("attachment", exported.headers["Content-Disposition"])

    def test_custom_category_persistence_validation_and_wheel(self):
        self.assertEqual(
            self.post("/api/admin/categories", {"name": "Paulus"}).status_code, 401
        )
        self.post("/api/admin/login", {"password": "test-password"})
        self.assertEqual(
            self.post("/api/admin/categories", {"name": "  Paulus  "}).status_code, 201
        )
        for name in ("paulus", "", " " * 3, "x" * 61, None):
            self.assertEqual(
                self.post("/api/admin/categories", {"name": name}).status_code, 400
            )
        self.assertIn("Paulus", self.client.get("/api/admin/categories").get_json())
        self.assertNotIn(
            "Paulus",
            self.post("/api/start", {"mode": "wheel"}).get_json()["categories"],
        )
        q = dict(self.data[0], id="paulus-test", category="Paulus")
        self.assertEqual(self.post("/api/admin/questions", q).status_code, 200)
        restarted = create_app({"TESTING": True, "QUESTIONS_PATH": self.path})
        self.assertIsNotNone(restarted)
        self.assertEqual(load_questions(self.path)[-1]["category"], "Paulus")
        self.assertIn("Paulus", self.client.get("/api/categories").get_json())
        self.assertIn(b"Paulus", self.client.get("/").data)
        with patch("app.secrets.SystemRandom") as rng:
            rng.return_value.choice.side_effect = lambda items: items[-1]
            result = self.post("/api/start", {"mode": "wheel"})
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.get_json()["category"], "Paulus")
        self.assertEqual(result.get_json()["question"]["id"], q["id"])
        self.assertEqual(
            self.client.delete(
                "/api/admin/questions/paulus-test", headers={"X-CSRF-Token": self.token}
            ).status_code,
            200,
        )
        self.assertNotIn(
            "Paulus",
            self.post("/api/start", {"mode": "wheel"}).get_json()["categories"],
        )

    def test_delete_category_protection_and_persistence(self):
        def delete(name, csrf=True):
            return self.client.delete(
                "/api/admin/categories",
                json={"name": name},
                headers={"X-CSRF-Token": self.token} if csrf else {},
            )

        self.assertEqual(delete("Paulus").status_code, 401)
        self.post("/api/admin/login", {"password": "test-password"})
        self.post("/api/admin/categories", {"name": "Paulus"})
        self.assertEqual(delete("Paulus", csrf=False).status_code, 403)
        self.assertEqual(delete(CATEGORIES[0]).status_code, 400)
        self.assertEqual(delete("Unbekannt").status_code, 400)
        self.assertEqual(delete(None).status_code, 400)
        q = dict(self.data[0], id="paulus-test", category="Paulus")
        self.post("/api/admin/questions", q)
        before = self.path.with_name("categories.json").read_bytes()
        self.assertEqual(delete("Paulus").status_code, 400)
        self.assertEqual(before, self.path.with_name("categories.json").read_bytes())
        q["category"] = CATEGORIES[0]
        self.assertEqual(
            self.post("/api/admin/questions?id=paulus-test", q).status_code, 200
        )
        self.assertEqual(delete("Paulus").status_code, 200)
        self.assertNotIn("Paulus", self.client.get("/api/admin/categories").get_json())
        restarted = create_app({"TESTING": True, "QUESTIONS_PATH": self.path})
        self.assertIsNotNone(restarted)
        self.assertNotIn(
            "Paulus", json.loads(self.path.with_name("categories.json").read_text())
        )
        self.assertEqual(len(load_questions(self.path)), len(self.data) + 1)

    def test_delete_category_with_questions_requires_confirmation(self):
        self.post("/api/admin/login", {"password": "test-password"})
        self.post("/api/admin/categories", {"name": "Paulus"})
        q = dict(self.data[0], id="paulus-test", category="Paulus")
        self.post("/api/admin/questions", q)

        def delete(confirmed):
            return self.client.delete(
                "/api/admin/categories",
                json={"name": "Paulus", "delete_questions": confirmed},
                headers={"X-CSRF-Token": self.token},
            )

        before = self.path.read_bytes()
        for confirmed in (False, "true", 1):
            self.assertEqual(delete(confirmed).status_code, 400)
            self.assertEqual(self.path.read_bytes(), before)
        result = delete(True)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.get_json()["deleted_questions"], 1)
        self.assertEqual(load_questions(self.path), self.data)
        self.assertNotIn("Paulus", self.client.get("/api/admin/categories").get_json())

    def test_delete_category_preserves_minimum_questions(self):
        self.post("/api/admin/login", {"password": "test-password"})
        self.post("/api/admin/categories", {"name": "Paulus"})
        changed = copy.deepcopy(self.data)
        level_questions = [q for q in changed if q["difficulty"] == LEVELS[0]]
        for q in level_questions[4:]:
            q["category"] = "Paulus"
        save_questions(self.path, changed)
        before = self.path.read_bytes()
        categories_before = self.path.with_name("categories.json").read_bytes()
        result = self.client.delete(
            "/api/admin/categories",
            json={"name": "Paulus", "delete_questions": True},
            headers={"X-CSRF-Token": self.token},
        )
        self.assertEqual(result.status_code, 400)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(
            self.path.with_name("categories.json").read_bytes(), categories_before
        )

    def test_snapshot_survives_catalog_changes(self):
        current = self.post("/api/start", {"mode": "wheel"}).get_json()
        q = next(q for q in self.data if q["id"] == current["question"]["id"])
        original = q["correct"]
        q["correct"] = (original + 1) % len(q["options"])
        save_questions(self.path, self.data)
        result = self.post(
            "/api/answer",
            {"game_id": current["game_id"], "question_id": q["id"], "answer": original},
        ).get_json()
        self.assertTrue(result["correct"])


if __name__ == "__main__":
    unittest.main()
