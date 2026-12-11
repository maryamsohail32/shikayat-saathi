import os
import unittest
import uuid
from urllib.parse import unquote

os.environ.pop("GROQ_API_KEY", None)

from core.graph import build_graph
from core.guide import answer_guide_localized, answer_guide_smart
from core.source_finder import build_source_panel, email_draft_url, official_search_links
from core.state import initial_state


class SourceFinderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        graph = build_graph()
        cls.electricity = graph.invoke(initial_state(
            "K-Electric ne 2 mahine se ghalat bill bheja hai, amount Rs 28500 hai. "
            "Helpline par call ki thi lekin jawab nahi mila."),
            {"configurable": {"thread_id": uuid.uuid4().hex}})
        cls.ecommerce = graph.invoke(initial_state(
            "Daraz se phone order kiya tha, dabba khali aya hai, amount "
            "Rs 45000 tha. Seller jawab nahi de raha, pehli baar complaint hai."),
            {"configurable": {"thread_id": uuid.uuid4().hex}})

    def test_verified_panel_uses_kb_source(self):
        panel = build_source_panel(self.electricity, "roman")
        self.assertTrue(panel["verified"])
        self.assertEqual(panel["source_url"], "https://ke.com.pk/report-theft/")
        self.assertEqual(panel["verified_on"], "2026-12-10")
        self.assertIn("formal written", panel["why"])
        self.assertIn("submit nahi karta", panel["no_submission_note"])
        self.assertTrue(any("nepra.org.pk" in unquote(link["url"])
                            for link in panel["search_links"]))

    def test_unverified_ecommerce_is_labelled(self):
        panel = build_source_panel(self.ecommerce, "roman")
        self.assertFalse(panel["verified"])
        self.assertEqual(panel["verification_label"], "Unverified guidance")
        self.assertEqual(panel["source_url"], "")
        self.assertIn("unverified", panel["note"].lower())
        self.assertTrue(panel["search_links"])
        self.assertTrue(all(link["url"].startswith("https://www.google.com/search?q=")
                            for link in panel["search_links"]))

    def test_no_invented_contacts_in_search_links(self):
        links = official_search_links("banking", "HBL", "en")
        combined = " ".join(link["label"] + " " + unquote(link["url"]) for link in links)
        self.assertIn("sunwai.sbp.org.pk", combined)
        self.assertNotIn("@", combined)
        self.assertNotIn("1199", combined)
        self.assertNotIn("021-", combined)

    def test_missing_company_flag(self):
        result = dict(self.electricity)
        result["facts"] = {}
        panel = build_source_panel(result, "en")
        self.assertTrue(panel["company_missing"])
        self.assertFalse(any(link["kind"] == "company_official_search"
                             for link in panel["search_links"]))

    def test_email_draft_has_no_recipient(self):
        url = email_draft_url("Dear Sir,\nPlease resolve this complaint.")
        self.assertTrue(url.startswith("mailto:?subject="))
        self.assertIn("Dear+Sir", url)

    def test_guide_where_how_to_send_all_languages(self):
        roman = answer_guide_smart("complaint kahan aur kaisay bhejni hai", "roman")
        self.assertIn("verified authority", roman)
        self.assertIn("submit nahi karta", roman)
        english = answer_guide_localized("where and how should I send this complaint?", "en")
        self.assertIn("official source", english)
        self.assertIn("does not submit", english)
        urdu = answer_guide_localized("شکایت کہاں اور کیسے بھیجیں؟", "ur")
        self.assertIn("سرکاری ماخذ", urdu)
        self.assertIn("جمع نہیں کرتا", urdu)


if __name__ == "__main__":
    unittest.main()
