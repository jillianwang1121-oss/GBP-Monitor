"""Offline regression; never calls live collectors or writes the real database."""
import ast
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import test_regression as old

ROOT = Path(__file__).resolve().parent
NEW = ['app_v25.py','ui_theme.py','ui_navigation.py','market_overview.py','bank_comparison.py','cost_workspace.py','history_workspace.py','quality_workspace.py','digital_workspace.py','alert_workspace.py']

def syntax():
    for name in old.REQUIRED_FILES + NEW:
        compile((ROOT/name).read_text(), name, 'exec')

def routes():
    from ui_navigation import PAGES, PAGE_INFO
    assert len(PAGES)==7 and set(PAGES)==set(PAGE_INFO)
    tree=ast.parse((ROOT/'app_v25.py').read_text())
    calls={n.func.id for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name)}
    assert {'render_market_overview','render_bank_comparison','render_cost_workspace','render_history_workspace','render_quality_workspace','render_digital_workspace','render_alert_workspace'} <= calls
    from market_overview import render_market_overview
    from bank_comparison import render_bank_comparison
    from cost_workspace import render_cost_workspace
    from history_workspace import render_history_workspace
    from quality_workspace import render_quality_workspace
    from digital_workspace import render_digital_workspace
    from alert_workspace import render_alert_workspace

def history():
    import database, history_workspace as h
    original_db, original_h=database.DB_PATH,h.DB_PATH
    try:
        with TemporaryDirectory() as tmp:
            database.DB_PATH=h.DB_PATH=Path(tmp)/'rates.db'
            database.init_db()
            now=datetime.now(ZoneInfo('Asia/Shanghai'))
            with sqlite3.connect(h.DB_PATH) as conn:
                for hours,rate in [(48,8.5),(2,8.6),(1,8.7)]:
                    conn.execute('INSERT INTO exchange_rates(bank,buy_rate,sell_rate,collected_at) VALUES(?,?,?,?)',('A',rate,rate+.1,(now-timedelta(hours=hours)).isoformat()))
            df=h.load_history_data(24)
            assert len(df)==2
            row=h.build_history_statistics(df,'buy_rate').iloc[0]
            assert abs(row['最新报价']-8.7)<1e-9 and abs(row['期间报价差']-.1)<1e-9
            assert len(h.load_history_data(72))==3
            assert h.load_history_data(.1).empty
            assert h.build_history_statistics(df.iloc[:1],'buy_rate').iloc[0]['变化幅度'] is None
    finally:
        database.DB_PATH, h.DB_PATH=original_db,original_h

def alerts():
    from alert_workspace import evaluate_target
    rate=old.make_rate('农业银行')
    buy,sell=rate['现汇买入价'],rate['现汇卖出价']
    assert evaluate_target([rate],True,10000,buy)['reached']
    result=evaluate_target([rate],False,10000,sell)
    assert result['reached'] and abs(result['target_cny']-10000*sell)<1e-8
    assert evaluate_target([dict(rate,是否缓存=True)],True,10000,buy) is None

def db_check():
    if (ROOT/'rates.db').exists():
        old.test_database()
    else:
        print('    未提供真实数据库；使用临时数据库验证，不创建真实历史记录。')
        history()

if __name__=='__main__':
    tests=[('核心文件',old.test_files),('语法',syntax),('核心导入',old.test_imports),('机构配置',old.test_institutions),('质量规则',old.test_quality),('双模式',old.test_comparison),('双方向',old.test_ranking),('银行缓存',old.test_bank_cache),('重试',old.test_retry),('成本',old.test_cost),('未知费用',old.test_unknown_fee),('历史提醒隔离',old.test_history_alert_rules),('数字缓存',old.test_digital_cache),('数据库',db_check),('质量指标',old.test_quality_metrics),('七页面路由与导入',routes),('历史统计与时间过滤',history),('双方向提醒与缓存隔离',alerts)]
    for name,fn in tests: old.run_test(name,fn)
    print(f'V2.5: {len(old.PASSED)}/{len(tests)} PASS; {len(old.FAILED)} FAIL')
    raise SystemExit(bool(old.FAILED))
