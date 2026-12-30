import unittest
from decimal import Decimal
from io import BytesIO
from tempfile import TemporaryDirectory
from pathlib import Path
from generate_samples import generate_samples
from traceability import BANK,CERT,index_file,match,highlight,pymupdf

def upload(data,name):
    file = BytesIO(data)
    file.name = name
    return file

class EvidenceTests(unittest.TestCase):
    def test_fields(self):
        with TemporaryDirectory() as tmp:
            generate_samples(Path(tmp))
            for ext in ("pdf","png"):
                for stem,keys in (("bank_statement",BANK),("salary_certificate",CERT)):
                    name = stem+"."+ext
                    f = upload((Path(tmp)/name).read_bytes(),name)
                    index = index_file(f,keys)
                    for key in keys:
                        self.assertEqual(len(index[key]),1)
                        self.assertIsNotNone(index[key][0][-1])
                    rows = index[keys[3 if keys==BANK else 2]]
                    value = Decimal(3800 if keys==BANK else 5000)
                    self.assertIsNotNone(match(rows,value)[1])
                    self.assertIsNone(match(rows*2,value)[1])
                    self.assertIsNone(match(rows,Decimal(8))[1])
                    self.assertIsNone(match([],value)[1])
                    self.assertIsNone(match(rows,None)[1])

    def test_second_page_scan(self):
        with TemporaryDirectory() as tmp:
            generate_samples(Path(tmp))
            with pymupdf.open() as doc:
                doc.new_page()
                page = doc.new_page(width=612,height=792)
                page.insert_image(page.rect,filename=str(Path(tmp)/"bank_statement.png"))
                file = upload(doc.tobytes(),"scan.pdf")
            row = match(index_file(file,BANK)["Salary Deposit"],Decimal(3800))[1]
            self.assertEqual(row[0],2)
            crop,full = highlight(file,row)
            self.assertLess(crop.height,full.height)

if __name__ == "__main__":
    unittest.main()
