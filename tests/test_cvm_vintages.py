import unittest,tempfile,sys,zipfile,csv,io,copy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import cvm_vintages as C

def make_csv(rows):
    b=io.StringIO();w=csv.DictWriter(b,fieldnames=list(rows[0]),delimiter=';');w.writeheader();w.writerows(rows);return b.getvalue().encode('latin1')
class VintageTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.path=Path(self.tmp.name)/'synthetic.zip';self.meta=[];self.rows=[]
        for v,d in [(1,'2025-02-26'),(2,'2025-05-01')]:
            self.meta.append({'CNPJ_CIA':'00.000.000/0001-00','CD_CVM':'99999','DT_REFER':'2024-12-31','VERSAO':str(v),'ID_DOC':str(v),'DT_RECEB':d,'LINK_DOC':'https://www.rad.cvm.gov.br/ENET/fixture','DENOM_CIA':'SYNTHETIC EXAMPLE'})
            for account,val in [('3.01',100+v),('3.11',-10-v)]:self.rows.append({'CNPJ_CIA':'00.000.000/0001-00','CD_CVM':'99999','DT_REFER':'2024-12-31','VERSAO':str(v),'ORDEM_EXERC':'ÚLTIMO','DT_INI_EXERC':'2024-01-01','DT_FIM_EXERC':'2024-12-31','CD_CONTA':account,'VL_CONTA':str(val),'DS_CONTA':'fixture','MOEDA':'REAL','ESCALA_MOEDA':'MIL','GRUPO_DFP':'DF Consolidado - Demonstração do Resultado','DENOM_CIA':'SYNTHETIC EXAMPLE'})
    def write(self):
        with zipfile.ZipFile(self.path,'w') as z:z.writestr('dfp_cia_aberta_2024.csv',make_csv(self.meta));z.writestr('dfp_cia_aberta_dre_con_2024.csv',make_csv(self.rows))
    def run_stage(self,cutoff='2025-03-01',start='2024-01-01'):
        self.write();return C.stage(self.path,'dfp',99999,'2024-12-31',cutoff,'dre',['3.01','3.11'],'2024-12-31',start)
    def test_selection_and_scale(self):
        x=self.run_stage();self.assertEqual(x['version'],1);self.assertEqual(x['accounts'][0]['brl_decimal'],'101000');self.assertAlmostEqual(x['accounts'][1]['brl_bn'],-.000011);self.assertEqual(self.run_stage('2025-05-01')['version'],2)
    def test_receipt_boundary(self):
        with self.assertRaises(C.FilingError):self.run_stage('2025-02-25')
        self.assertEqual(self.run_stage('2025-02-26')['version'],1)
    def test_no_fallback(self):
        self.rows=[x for x in self.rows if x['VERSAO']=='2']
        with self.assertRaisesRegex(C.FilingError,'not present'):self.run_stage()
    def test_missing_account_in_selected_version(self):
        self.rows.pop(1)
        with self.assertRaisesRegex(C.FilingError,'Required account'):self.run_stage()
    def test_duplicate_and_scope(self):
        self.rows.append(dict(self.rows[0]));
        with self.assertRaisesRegex(C.FilingError,'Ambiguous'):self.run_stage()
        self.rows.pop();self.rows[0]['GRUPO_DFP']='DF Individual'
        with self.assertRaises(C.FilingError):self.run_stage()
    def test_period_not_interchangeable(self):
        with self.assertRaises(C.FilingError):self.run_stage(start='2024-10-01')
        with self.assertRaises(C.FilingError):self.run_stage(start=None)
    def test_duplicate_metadata(self):
        self.meta.append(dict(self.meta[0]));
        with self.assertRaises(C.FilingError):self.run_stage()
    def test_version_order(self):
        self.meta[1]['DT_RECEB']='2025-02-25'
        with self.assertRaisesRegex(C.FilingError,'order conflict'):self.run_stage()
    def test_bad_value_identity_url(self):
        for key,value in [('VL_CONTA','NaN'),('ESCALA_MOEDA','UNKNOWN'),('CNPJ_CIA','different'),('MOEDA','USD')]:
            old=self.rows[0][key];self.rows[0][key]=value
            with self.assertRaises(C.FilingError):self.run_stage()
            self.rows[0][key]=old
        self.meta[0]['LINK_DOC']='https://example.org'
        with self.assertRaises(C.FilingError):self.run_stage()
    def test_hash_and_provenance(self):
        x=self.run_stage();self.assertEqual(x['provenance']['archive_sha256'],C.file_hash(self.path));self.assertEqual(x['status'],'STAGED_REQUIRES_REVIEW');self.assertIn('not proof',x['warning'].lower())
if __name__=='__main__':unittest.main()
