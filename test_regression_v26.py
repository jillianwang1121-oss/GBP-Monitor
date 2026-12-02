from pathlib import Path
from preferences import normalize_preferences
import ast, subprocess, sys
root=Path(__file__).parent
for p in root.glob('*.py'): compile(p.read_text(),str(p),'exec')
print('[PASS] Python syntax')
assert normalize_preferences({})['lang']=='zh'
assert normalize_preferences({'lang':'en','amount':'250','page':'6','auto':'0'})['amount']==250
assert normalize_preferences({'amount':'nan','page':'99','lang':'xx'})['amount']==10000
assert normalize_preferences({'amount':'-1'})['amount']==10000
print('[PASS] Preference validation')
for name in ['app_v26.py','english_workspace.py','navigation_v26.py','mobile_theme.py']: assert (root/name).exists()
print('[PASS] V2.6 files')
if '--offline' not in sys.argv:
    subprocess.run([sys.executable,str(root/'test_regression_v25.py')],check=True,cwd=root)
    import english_workspace, navigation_v26, mobile_theme
    print('[PASS] V2.6 imports; browser acceptance still required')
