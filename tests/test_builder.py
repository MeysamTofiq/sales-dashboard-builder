"""Regression checks for Excel mapping, N-month reports, and the desktop flow."""
import json
import os
import tempfile
import time
import unittest
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pandas as pd
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QApplication

import app as desktop
import sales_engine as engine
from app_theme import QSS, resource_path


ROOT = Path(__file__).resolve().parents[1]
MAPPING = {
    'visitor': 'Seller', 'customer': 'Client', 'invoice': 'Invoice',
    'product': 'Product', 'amount': 'Amount', 'units': 'Qty', 'month': 'Month',
}


def sample_frame():
    return pd.DataFrame([
        {'Seller': 'A', 'Client': 'C1', 'Invoice': i + 1, 'Product': 'P1',
         'Amount': (i + 1) * 100.25, 'Qty': 1.5,
         'Month': month}
        for i, month in enumerate(engine.MONTH_NAMES[:5])
    ])


def payload(path):
    text = Path(path).read_text(encoding='utf-8')
    data = text.split('<script id="payload" type="application/json">', 1)[1]
    return json.loads(data.split('</script>', 1)[0])


class EngineTests(unittest.TestCase):
    def test_persian_numbers(self):
        self.assertEqual(engine.to_number('۱٬۲۳۴٫۵'), 1234.5)
        self.assertEqual(engine.to_number('(12,345)'), -12345)

    def test_five_months_and_fractional_raw_rows(self):
        prep = engine.prepare(sample_frame(), MAPPING, {'currency': 'toman'})
        data = engine.build_dashboard(prep, prep.months, {'currency': 'toman'})
        self.assertEqual(len(data['meta']['months']), 5)
        self.assertEqual(len(data['customers'][0]['months']), 5)
        self.assertEqual(data['scopes']['all::all']['units'], 7.5)
        self.assertEqual(data['rawMeta']['moneyScale'], 1)
        raw_amount = sum(float(r.split(',')[6]) for r in data['raw'].split(';'))
        self.assertAlmostEqual(raw_amount, data['scopes']['all::all']['net'])
        self.assertEqual(data['funnel'][-1]['value'], 1)

    def test_non_default_dataframe_index(self):
        df = sample_frame()
        df.index = [10, 20, 30, 40, 50]
        prep = engine.prepare(df, MAPPING, {'currency': 'toman'})
        self.assertEqual(len(prep.df), 5)
        self.assertFalse(prep.df['gross'].isna().any())

    def test_unit_price_and_currency(self):
        prep = engine.prepare(sample_frame(), MAPPING,
                              {'currency': 'rial', 'amount_mode': 'unit'})
        self.assertAlmostEqual(prep.df.iloc[0]['net'], 100.25 * 1.5 / 10)

    def test_selected_period(self):
        df = sample_frame()
        df['Date'] = [f'1405/{i + 1:02d}/15' for i in range(5)]
        prep = engine.prepare(df, dict(MAPPING, date='Date'))
        data = engine.build_dashboard(prep, [prep.months[2]])
        self.assertEqual(data['meta']['period'], '1405/03/15 تا 1405/03/15')
        self.assertEqual(len(data['monthly']), 1)

    def test_purchase_cycle_only_uses_consecutive_months(self):
        prep = engine.prepare(sample_frame(), MAPPING, {'currency': 'toman'})
        consecutive = engine.build_dashboard(
            prep, prep.months[:3], {'business_model': 'recurring', 'purchase_cycle_months': 1})
        skipped = engine.build_dashboard(
            prep, [prep.months[0], prep.months[2]],
            {'business_model': 'recurring', 'purchase_cycle_months': 1})
        self.assertTrue(consecutive['meta']['consecutive_months'])
        self.assertFalse(skipped['meta']['consecutive_months'])
        self.assertEqual(consecutive['meta']['business_model'], 'recurring')
        self.assertEqual(consecutive['meta']['purchase_cycle_months'], 1)

    def test_missing_invoice_ids_disable_order_level_analysis(self):
        df = sample_frame()
        df['Invoice'] = df['Invoice'].astype(str)
        df.loc[0, 'Invoice'] = ''
        prep = engine.prepare(df, MAPPING, {'currency': 'toman'})
        data = engine.build_dashboard(prep, prep.months)
        self.assertFalse(data['meta']['invoice_ids_complete'])
        self.assertEqual(prep.missing_invoice_rows, 1)
        self.assertTrue(any('شماره فاکتور ندارد' in warning for warning in prep.warnings))
        self.assertFalse(any('insights' in scope for scope in data['scopes'].values()))
        template = (ROOT / 'template.html').read_text(encoding='utf-8')
        self.assertNotIn('function jsInsights(', template)
        self.assertIn('invoice_ids_complete', template)

    def test_concentration_uses_positive_revenue_only(self):
        df = pd.DataFrame([
            {'Seller':'A','Client':customer,'Invoice':invoice,'Product':'P','Amount':amount,'Qty':1,'Month':month}
            for customer, invoice, amount, month in [
                ('C1','I1',100,'فروردین'),('C2','I2',50,'فروردین'),
                ('C3','I3',-40,'فروردین'),('C4','I4',-10,'فروردین')]
        ])
        prep = engine.prepare(df, MAPPING, {'currency':'toman'})
        data = engine.build_dashboard(prep, prep.months)
        scope = data['scopes']['all::all']
        self.assertAlmostEqual(scope['cr5_cust'], 100)
        self.assertAlmostEqual(scope['customer_concentration']['top1_pct'], 100*100/150)
        self.assertEqual(scope['customer_concentration']['positive_entities'], 2)

    def test_multiple_years_are_not_merged(self):
        df = sample_frame().iloc[:2].copy()
        df['Month'] = 'فروردین'
        df['Date'] = ['1404/01/15', '1405/01/15']
        prep = engine.prepare(df, dict(MAPPING, date='Date'))
        self.assertEqual(len(prep.months), 2)
        self.assertIn('1404', prep.months[0])

    def test_no_rows_after_visitor_exclusion(self):
        prep = engine.prepare(sample_frame(), MAPPING)
        with self.assertRaises(ValueError):
            engine.build_dashboard(prep, prep.months, {'excluded_visitors': ['A']})

    def test_html_payload_cannot_end_script(self):
        df = sample_frame()
        df['Client'] = '</script><script>alert(1)</script>'
        prep = engine.prepare(df, MAPPING)
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / 'report.html'
            desktop.MainWindow._build_html(prep, prep.months, {}, out,
                                           resource_path('template.html'))
            data = payload(out)
            self.assertEqual(data['customers'][0]['name'], df.iloc[0]['Client'])
            self.assertNotIn('</script><script>alert(1)', out.read_text(encoding='utf-8'))


class DesktopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt = QApplication.instance() or QApplication([])
        cls.qt.setLayoutDirection(Qt.RightToLeft)
        desktop.load_fonts(cls.qt)
        cls.qt.setStyleSheet(QSS)

    def wait_for_worker(self, win, timeout=180):
        deadline = time.monotonic() + timeout
        while win._busy and time.monotonic() < deadline:
            self.qt.processEvents()
            time.sleep(0.01)
        self.assertFalse(win._busy, 'Worker timed out')
        self.qt.processEvents()

    def test_excel_to_html_five_month_flow(self):
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder) / 'sample.xlsx'
            sample_frame().to_excel(src, index=False)
            win = desktop.MainWindow()
            errors = []
            win._error = errors.append
            win.show()
            win.open_file(str(src))
            self.wait_for_worker(win)
            self.assertEqual(errors, [])
            for key, value in MAPPING.items():
                combo = win.mapping_rows[key].combo
                combo.setCurrentIndex(combo.findData(value))
            for key in set(win.mapping_rows) - set(MAPPING):
                win.mapping_rows[key].combo.setCurrentIndex(0)
            win.currency_combo.setCurrentIndex(1)
            win._mapping_next()
            self.wait_for_worker(win)
            self.assertEqual(win.stack.currentIndex(), 2)
            self.assertEqual(len(win.month_rows), 5)
            self.assertFalse(win.cycle_combo.isEnabled())
            win.business_combo.setCurrentIndex(win.business_combo.findData('recurring'))
            self.assertTrue(win.cycle_combo.isEnabled())
            win.business_combo.setCurrentIndex(win.business_combo.findData('general'))
            win.month_rows[2].cb.setChecked(False)
            win._move_month(0, 1)
            self.assertNotIn(engine.MONTH_NAMES[2], win._selected_months())
            win._months_next()
            self.assertEqual(win.stack.currentIndex(), 3)
            out = Path(folder) / 'output.html'
            win.out_edit.setText(str(out))
            win.open_after.setChecked(False)
            win._generate()
            self.wait_for_worker(win)
            self.assertTrue(out.is_file())
            self.assertEqual(len(payload(out)['meta']['months']), 4)
            win._go(1)
            win.currency_combo.setCurrentIndex(0)
            self.assertIsNone(win.prepared)
            win.close()

    def test_mapping_fits_small_window(self):
        win = desktop.MainWindow()
        win.df_raw = sample_frame()
        win.columns = list(win.df_raw.columns)
        win._build_mapping_rows(MAPPING)
        win.resize(1040, 700)
        win._go(1)
        win.show()
        self.qt.processEvents()
        scroll = win.mapping_rows['visitor'].parent().parent().parent()
        self.assertEqual(scroll.horizontalScrollBar().maximum(), 0)
        win.close()


if __name__ == '__main__':
    unittest.main()
