import unittest
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from io import BytesIO
from unittest.mock import patch
from types import SimpleNamespace
from generate_samples import generate_samples
from app import run_method, compare, LOCAL, AI
from verifier import BANK, CERT

class Tests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        generate_samples(self.folder)

    def file(self, name):
        f = BytesIO((self.folder/name).read_bytes())
        f.name = name
        return f

    def test_pdf_cases(self):
        for bank, cert, expected in [
            ("statement","matching", [True]*5),
            ("statement","certificate",[True,True,False,True,True]),
            ("statement","wrong_name",[False,True,None,True,True]),
            ("statement","wrong_date",[True,False,None,True,True]),
            ("statement","missing",[True,True,None,True,False]),
            ("wrong_balance","matching",[True,True,True,False,True])]:
            r = run_method(LOCAL,self.file("bank_"+bank+".pdf"),self.file("salary_"+cert+".pdf"))
            self.assertEqual(list(r["checks"].values()),expected)
            if cert == "certificate":
                self.assertEqual(r["gap"],1200)
            if bank == "wrong_balance":
                self.assertEqual(r["balance_gap"],2400)

    def test_png_and_simulated_gemini(self):
        files = self.file("bank_statement.png"), self.file("salary_certificate.png")
        local = run_method(LOCAL,*files)
        self.assertEqual(local["gap"],1200)
        common = ["Alex Johnson","December 2026"]
        responses = [dict(zip(BANK,common+["$2000","$3800","$1200","$350","$150","$4100"])),
                     dict(zip(CERT,common+["$5000"]))]
        with patch.dict("os.environ",GEMINI_API_KEY="fake"), patch("google.genai.Client") as client:
            api = client.return_value.__enter__.return_value
            api.models.generate_content.side_effect = [
                SimpleNamespace(text=json.dumps(data)) for data in responses]
            ai = run_method(AI,*files)
        self.assertEqual(ai["gap"],1200)
        rows = compare(local,ai)
        self.assertEqual([row["Agreement"] for row in rows],["Same"]*11)
        local["fields"][BANK[0]] = ai["fields"][BANK[0]] = None
        self.assertEqual(compare(local,ai)[0]["Agreement"],"Missing data")

if __name__ == "__main__":
    unittest.main()
