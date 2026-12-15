import unittest,tempfile,sys,json,zipfile,subprocess
from pathlib import Path
import numpy as np,pandas as pd
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'tools'))
import research,prepare_nefin,prepare_cvm,veritas_cli

class QuantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=R/'data/atlas-synthetic-returns.csv'
        cls.report=research.research(cls.data)
    def test_js_python_parity(self):
        j=json.loads((R/'reports/atlas-demo.json').read_text());self.assertEqual(j['chosen'],self.report['forecast_model'])
        for a,b in [('adaptive','adaptive_daily'),('baseline','equal_daily')]:
            for m in ['total','cagr','vol','sharpe','mdd','turnover','fees']:
                self.assertAlmostEqual(j[a][m],self.report['results'][b][m],places=9)
    def test_minvar_known_solution(self):
        np.testing.assert_allclose(research.minvar(np.diag([1.,4.])),[.8,.2],atol=1e-6)
    def test_minvar_single_asset(self):np.testing.assert_allclose(research.minvar([[.01]]),[1.])
    def test_monthly_rebalance_uses_only_past(self):
        d,r,c,_=research.load(self.data);i=1200;x=r.copy();x[i-1:i+1]+=0.2
        a=research.monthly_policy(r,d,i,'shrinkage')(i,np.ones(6)/6);b=research.monthly_policy(x,d,i,'shrinkage')(i,np.ones(6)/6)
        np.testing.assert_allclose(a,b,atol=1e-12);self.assertAlmostEqual(a.sum(),1);self.assertTrue((a>=0).all())
    def test_factor_hac_known_beta(self):
        rng=np.random.default_rng(13);n=300;f=rng.normal(0,.01,(n,2));dates=pd.Series(pd.bdate_range('2024-01-01',periods=n));cash=np.zeros(n);returns=.0001+1.2*f[:,0]-.4*f[:,1]+rng.normal(0,.00001,n)
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'f.csv';pd.DataFrame({'date':dates,'mkt':f[:,0],'smb':f[:,1]}).to_csv(p,index=False);out=research.factor_attribution(p,dates,returns,cash)
            self.assertAlmostEqual(out['coefficients']['mkt']['estimate'],1.2,places=3);self.assertAlmostEqual(out['coefficients']['smb']['estimate'],-.4,places=3)
            pd.read_csv(p).iloc[1:].to_csv(p,index=False)
            with self.assertRaisesRegex(ValueError,'missing'):research.factor_attribution(p,dates,returns,cash)
class AdapterTests(unittest.TestCase):
    def test_nefin_explicit_schema_and_cash_conversion(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);dates=pd.bdate_range('2023-01-02',periods=510)
            pd.DataFrame({'Year':dates.year,'Month':dates.month,'Day':dates.day,'Sector A':.001,'Sector B':-.001}).to_excel(p/'sample.xlsx',sheet_name='test_sheet',index=False)
            pd.DataFrame({'data':dates.strftime('%d/%m/%Y'),'valor':.04}).to_csv(p/'cash.csv',index=False)
            m=prepare_nefin.normalize(p/'sample.xlsx','test_sheet',0,['Year','Month','Day'],['Sector A','Sector B'],p/'cash.csv','data','valor','percent','%d/%m/%Y',p/'out.csv')
            x=pd.read_csv(p/'out.csv');self.assertAlmostEqual(x.cash.iloc[0],.0004);self.assertEqual(m['observations'],510);self.assertEqual(len(m['output_sha256']),64)
            pd.read_csv(p/'cash.csv').iloc[1:].to_csv(p/'cash.csv',index=False)
            with self.assertRaisesRegex(ValueError,'Missing'):prepare_nefin.normalize(p/'sample.xlsx','test_sheet',0,['Year','Month','Day'],['Sector A','Sector B'],p/'cash.csv','data','valor','percent','%d/%m/%Y',p/'out.csv')
    def test_cvm_version_scale_and_exercise(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'mock.zip';member='dfp_cia_aberta_DRE_con_2025.csv';base={'CD_CVM':'9512','CD_CONTA':'3.01','ORDEM_EXERC':'ÚLTIMO','DT_REFER':'2025-12-31','DT_FIM_EXERC':'2025-12-31','VERSAO':'1','MOEDA':'REAL','ESCALA_MOEDA':'MIL','VL_CONTA':'100000','DS_CONTA':'Receita','DENOM_CIA':'TEST CO'};rows=[base,{**base,'VERSAO':'2','VL_CONTA':'250000'},{**base,'VERSAO':'2','ORDEM_EXERC':'PENÚLTIMO','DT_FIM_EXERC':'2024-12-31','VL_CONTA':'300000'}]
            with zipfile.ZipFile(p,'w') as z:z.writestr(member,pd.DataFrame(rows).to_csv(index=False,sep=';').encode('latin1'))
            out=prepare_cvm.extract(p,member,9512,'3.01',2025);self.assertEqual(out['version'],2);self.assertAlmostEqual(out['value'],.25);self.assertEqual(out['status'],'staged_requires_review')
            with self.assertRaisesRegex(ValueError,'single'):prepare_cvm.extract(p,member,9512,'3.99',2025)
    def test_local_veritas_boundary(self):
        out=veritas_cli.execute('Lucro líquido da Petrobras em 2025');self.assertEqual(out['status'],'supported');self.assertAlmostEqual(out['value'],110.1)
        out=veritas_cli.execute('test',{'company':'PETROBRAS','op':'run_shell','metrics':['net_income'],'years':[2025]});self.assertEqual(out['status'],'abstain')
        proposal={'company':'PETROBRAS','op':'lookup','metrics':['net_income'],'years':[2025]}
        self.assertEqual(veritas_cli.execute('test',proposal)['status'],'abstain')
        out=veritas_cli.execute('Lucro líquido Petrobras 2025',proposal);self.assertEqual(out['status'],'supported')
if __name__=='__main__':unittest.main(verbosity=2)
