import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from task1.app import brain


class BrainTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp.name) / "brain.sqlite3"
        self.patch = patch.object(brain, "DB_PATH", self.db_path)
        self.patch.start()
        brain.connect().close()

    def tearDown(self) -> None:
        self.patch.stop()
        self.temp.cleanup()

    def test_article_search_returns_source_url_and_image_notes(self) -> None:
        db = brain.connect()
        db.execute("INSERT INTO articles(url,title,body,image_notes,content_hash) VALUES(?,?,?,?,?)",
                   ("https://help.example/article", "Billing settings", "Update the payment card in billing.", "Screenshot shows card form.", "hash"))
        db.execute("INSERT INTO article_search(url,title,body,image_notes) VALUES(?,?,?,?)",
                   ("https://help.example/article", "Billing settings", "Update the payment card in billing.", "Screenshot shows card form."))
        db.commit()
        db.close()
        result = brain.search_articles("How do I update my payment card?")
        self.assertEqual(result[0]["url"], "https://help.example/article")
        self.assertIn("Screenshot", result[0]["image_notes"])

    def test_expert_resolution_becomes_searchable_knowledge(self) -> None:
        ticket_id = brain.create_ticket("Can I pause billing?")
        brain.resolve_ticket(ticket_id, "Contact support to pause billing.")
        result = brain.search_articles("pause billing")
        self.assertTrue(any("expert://ticket/" in item["url"] for item in result))

    def test_unmatched_question_creates_human_ticket(self) -> None:
        result = __import__("asyncio").run(brain.answer_question("Where is an unknown setting?"))
        self.assertTrue(result["escalated"])
        self.assertIsNotNone(result["ticket_id"])

    def test_article_extracts_clean_text_and_resolves_image_url(self) -> None:
        title, body, images = brain._article_record(
            "https://docs.example.com/help/article",
            "<html><title>Help</title><article><p>Change your settings.</p>"
            "<img alt='Settings screen' src='/images/settings.png'>"
            "<script>ignore this</script></article></html>",
        )
        self.assertEqual(title, "Help")
        self.assertIn("Change your settings", body)
        self.assertNotIn("ignore this", body)
        self.assertIn("https://docs.example.com/images/settings.png", images)

    def test_crawler_restricts_requests_to_configured_https_host(self) -> None:
        with patch.object(brain, "SOURCE_HOST", "docs.example.com"):
            self.assertTrue(brain._is_source_url("https://docs.example.com/sitemap.xml"))
            self.assertFalse(brain._is_source_url("http://docs.example.com/sitemap.xml"))
            self.assertFalse(brain._is_source_url("https://other.example.com/article"))


if __name__ == "__main__":
    unittest.main()
