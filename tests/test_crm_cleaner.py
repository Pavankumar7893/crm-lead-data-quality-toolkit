import tempfile, unittest
from pathlib import Path
from crm_cleaner import normalize_email, normalize_phone, process_rows, run

class CleanerTests(unittest.TestCase):
    def test_normalization(self):
        self.assertEqual(normalize_email(" Person@Example.Test "), "person@example.test")
        self.assertEqual(normalize_phone("+1 (202) 555-0101"), "+12025550101")

    def test_validation_and_duplicate_detection(self):
        headers = ["Contact Name", "Company", "Email Address", "Mobile"]
        rows = [
            {"Contact Name":"Sam Green", "Company":"Oak Ltd", "Email Address":"SAM@example.test", "Mobile":"202-555-0101"},
            {"Contact Name":"Sam Green", "Company":"Oak Ltd", "Email Address":"sam@example.test", "Mobile":"202-555-0101"},
            {"Contact Name":"No Contact", "Company":"Pine Ltd", "Email Address":"", "Mobile":""},
            {"Contact Name":"Bad Email", "Company":"Birch Ltd", "Email Address":"not-an-email", "Mobile":""},
        ]
        clean, review, duplicates = process_rows(rows, headers)
        self.assertEqual((len(clean), len(review), len(duplicates)), (1, 2, 1))
        self.assertEqual(duplicates[0]["matched_by"], "email")

    def test_run_writes_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "leads.csv"
            source.write_text("Name,Company,Email\nOne Person,One Co,one@example.test\n", encoding="utf-8")
            out = Path(tmp) / "out"
            self.assertEqual(run(source, out)["cleaned"], 1)
            for name in ("cleaned_leads.csv", "needs_review.csv", "duplicates.csv", "summary.json"):
                self.assertTrue((out / name).exists())

if __name__ == "__main__":
    unittest.main()
