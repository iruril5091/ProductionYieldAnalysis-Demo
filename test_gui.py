"""Functional tests for all five original workflows, using fictional records."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import gui
from demo_config import DEMO_ROOT, Settings, DemoFTP, generate_demo_data


class TextBox:
    def __init__(self):
        self.value = ""
    def config(self, **_):
        pass
    def delete(self, *_):
        self.value = ""
    def insert(self, _index, value):
        self.value += str(value)


class ListBox:
    def __init__(self, values=()):
        self.values = list(values)
    def delete(self, *_):
        self.values.clear()
    def insert(self, _index, value):
        self.values.append(value)
    def get(self, *_):
        return tuple(self.values)
    def curselection(self):
        return [0] if self.values else []


class FunctionalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        generate_demo_data()

    def setUp(self):
        self.app = gui.generate_defect_summary_report.__new__(gui.generate_defect_summary_report)
        self.app.cfg = Settings()
        self.messages = patch.object(gui, "messagebox", Mock())
        self.messages.start()
        self.addCleanup(self.messages.stop)
        self.env = patch.dict(os.environ, {"YIELD_FTP_MODE": "demo"})
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_ftp_sort_search_and_download(self):
        self.app.FTP_Path = "/batch-yield"
        self.app.search_entry = Mock(get=Mock(return_value="_sum"))
        self.app.file_listbox = ListBox()
        self.app.download_btn = Mock()
        self.app.search_ftp_files()
        self.assertEqual(self.app.matching_files, ["batch_202601011000_sum.csv", "batch_202601010900_sum.csv"])
        self.assertEqual(self.app.file_listbox.values, self.app.matching_files)
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(gui.filedialog, "askdirectory", return_value=tmp):
                self.app.download_files()
            output = Path(tmp) / self.app.matching_files[0]
            self.assertEqual(output.read_bytes(), (DEMO_ROOT / "batch-yield" / output.name).read_bytes())

    def test_demo_ftp_disallows_directory_traversal(self):
        ftp = DemoFTP(DEMO_ROOT)
        with self.assertRaises(ValueError):
            ftp.cwd("/../../")
        with self.assertRaises(ValueError):
            ftp.retrbinary("RETR ../anything", lambda _: None)

    def test_rtp_filter_group_mean_save(self):
        inp = DEMO_ROOT / "measurements" / "measurement_202601010900.csv"
        self.app.text_area = TextBox()
        self.app.save_button = Mock()
        with patch.object(gui.filedialog, "askopenfilename", return_value=str(inp)):
            self.app.load_file()
        df = self.app.dataframe
        self.assertEqual(len(df), 11)
        self.assertEqual(df["gap_mean"].notna().sum(), 4)
        self.assertAlmostEqual(df.loc[df["chip_ID"] == "D1", "gap_mean"].dropna().iloc[0], 13)
        self.assertIn("D1", self.app.text_area.value)
        self.assertNotIn("D2", self.app.text_area.value)
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "result.csv"
            with patch.object(gui.filedialog, "asksaveasfilename", return_value=str(target)):
                self.app.save_file()
            self.assertTrue(target.exists())
            self.assertEqual(len(target.read_text().splitlines()), 11)

    def test_mt_multi_csv_yield(self):
        self.app.mt_directory = str(DEMO_ROOT / "batch-yield")
        self.app.csv_file = os.listdir(self.app.mt_directory)
        self.app.analysis_MT_text = TextBox()
        self.app.run_MT_analysis()
        self.assertIn("75.0%", self.app.analysis_MT_text.value)
        self.assertIn("BATCH-01", self.app.analysis_MT_text.value)

    def test_asm_defect_grouping_and_threshold_yield(self):
        self.app.defect_file_path = str(DEMO_ROOT / "defect-yield" / "defects_202601011000.csv")
        self.app.text_result = TextBox()
        self.app.run_analysis_and_display()
        self.assertIn("25.0%", self.app.text_result.value)
        self.assertIn("50.0%", self.app.text_result.value)
        self.assertIn("D3", self.app.text_result.value)

    def test_pn_merge_and_yield_keeps_original_formula(self):
        self.app.pn_directory = str(DEMO_ROOT / "combined-yield")
        self.app.PN_file_list = ListBox(os.listdir(self.app.pn_directory))
        self.app.display_merge_dataframe = Mock()
        self.app.analysis_PN_text = TextBox()
        self.app.merge_and_save()
        self.assertEqual(len(self.app.merged_df), 3)
        self.app.display_merge_dataframe.assert_called_once()
        self.assertEqual(len(self.app.display_merge_dataframe.call_args.args[0]), 3)
        self.app.run_PN_analysis()
        self.assertIn("66.67%", self.app.analysis_PN_text.value)

    def test_wrong_station_rejected(self):
        import pandas as pd
        with tempfile.TemporaryDirectory() as tmp:
            df = pd.read_csv(DEMO_ROOT / "combined-yield" / "batch_202601010900_sum.csv")
            df["OPID"] = "WRONG-DEMO-STATION"
            df.to_csv(Path(tmp) / "test_sum.csv", index=False)
            self.app.pn_directory = tmp
            self.app.PN_file_list = ListBox(["test_sum.csv"])
            self.app.display_merge_dataframe = Mock()
            self.app.merged_df = None
            self.app.merge_and_save()
            self.assertIsNone(self.app.merged_df)
            self.app.display_merge_dataframe.assert_not_called()
            gui.messagebox.showerror.assert_called_once()


if __name__ == "__main__":
    unittest.main()
