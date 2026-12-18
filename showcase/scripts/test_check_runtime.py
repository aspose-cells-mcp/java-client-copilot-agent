"""Offline tests for the runtime checker's input and output rules (no JDK or Aspose jar needed)."""
import tempfile
import unittest
from pathlib import Path

import check_runtime as cr


class InputTest(unittest.TestCase):
    def test_only_inputs_the_program_reads_are_provided(self):
        code = ('new Workbook("book1.xlsx"); new Workbook(dataDir + "data/sample.xls"); '
                'wb.save("output/result.xlsx"); wb.save("converted.pdf"); String s = "Hello, World";')
        self.assertEqual(cr.input_names(code), ['book1.xlsx', 'data/sample.xls'])

    def test_inputs_stay_inside_the_run_folder_and_text_types_need_no_jar(self):
        code = 'String a = "people.csv"; String b = "../escape.csv"; String c = "data.json"; String d = "in.xlsx";'
        made = []

        def fake_workbook(target):
            target.write_bytes(b'PK\x03\x04')
            made.append(target.name)
            return True
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)/'run'
            folder.mkdir()
            written = cr.provide_inputs(code, folder, fake_workbook)
            self.assertEqual(written, ['people.csv', 'data.json', 'in.xlsx'])
            self.assertFalse((Path(tmp)/'escape.csv').exists())
            self.assertTrue((folder/'data.json').read_text(encoding='utf-8').startswith('['))
            self.assertEqual(made, ['in.xlsx'])

    def test_existing_files_are_not_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder/'book1.csv').write_text('mine', encoding='utf-8')
            self.assertEqual(cr.provide_inputs('"book1.csv"', folder, lambda t: True), [])
            self.assertEqual((folder/'book1.csv').read_text(encoding='utf-8'), 'mine')


class OutputTest(unittest.TestCase):
    def write(self, folder, name, data):
        path = folder/name
        path.write_bytes(data)
        return path

    def test_signatures(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            self.assertIsNone(cr.check_file(self.write(folder, 'a.pdf', b'%PDF-1.7\n')))
            self.assertIsNone(cr.check_file(self.write(folder, 'b.xlsx', b'PK\x03\x04rest')))
            self.assertEqual(cr.check_file(self.write(folder, 'c.xlsx', b'%PDF')), 'not a valid xlsx')
            self.assertIsNone(cr.check_file(self.write(folder, 'd.xls', b'\xd0\xcf\x11\xe0rest')))
            self.assertEqual(cr.check_file(self.write(folder, 'e.png', b'GIF89a')), 'not a valid png')
            self.assertEqual(cr.check_file(self.write(folder, 'f.csv', b'')), 'empty')
            self.assertIsNone(cr.check_file(self.write(folder, 'g.svg', b'<?xml version="1.0"?><svg/>')))
            self.assertIsNone(cr.check_file(self.write(folder, 'h.html', b'\xef\xbb\xbf<html><body/></html>')))
            self.assertEqual(cr.check_file(self.write(folder, 'i.json', b'Region,Units')), 'not a valid json')
            self.assertIsNone(cr.check_file(self.write(folder, 'j.csv', b'a,b\n1,2\n')))

    def test_expected_type_inputs_and_required_calls(self):
        case = {'expected_outputs': ['pdf'],
                'required_calls': [{'pattern': r'calculateFormula\(', 'label': 'calculateFormula()'}]}
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            sample = self.write(folder, 'sample.xlsx', b'PK\x03\x04')
            pdf = self.write(folder, 'output.pdf', b'%PDF-1.7')
            self.assertEqual(cr.judge(case, '', [sample], ['sample.xlsx'], []), 'no output file written')
            self.assertEqual(cr.judge(case, '', [sample], [], []), 'no pdf output written')
            self.assertIn('calculateFormula()', cr.judge(case, 'wb.save(x);', [pdf], [], []))
            self.assertIsNone(cr.judge(case, 'wb.calculateFormula();', [sample, pdf], ['sample.xlsx'], []))
            self.assertIsNone(cr.judge(None, '', [pdf], [], []))
            self.assertEqual(cr.judge(case, '', [pdf], [], ['output.pdf: empty']), 'output.pdf: empty')


if __name__ == '__main__':
    unittest.main()
