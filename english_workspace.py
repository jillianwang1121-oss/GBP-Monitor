"""English presentation layer. Internal quote keys and eligibility rules remain unchanged."""
import streamlit as st
import pandas as pd
from comparison_service import build_ranking,can_compare
from data_quality import evaluate_rate
from bank_comparison import build_comparison_report
from cost_calculator import compare_cost_scenarios,format_result
from history_workspace import load_history_data,build_history_statistics
from quality_panel import build_quality_report,calculate_metrics
from alert_workspace import evaluate_target
from digital_bank_panel import initialize_digital_session,refresh_digital_quotes,prepare_display_rates,CACHE_PATH,get_digital_rates,MONZO_URL,REVOLUT_FX_URL,REVOLUT_TRANSFER_URL
BANKS=dict(zip('中国银行 招商银行 建设银行 农业银行 邮储银行 交通银行 工商银行 平安银行 汇丰银行 中信银行 兴业银行 浦发银行'.split(),['Bank of China','China Merchants Bank','China Construction Bank','Agricultural Bank of China','Postal Savings Bank','Bank of Communications','ICBC','Ping An Bank','HSBC','CITIC Bank','Industrial Bank','SPDB']))
LABELS={'近期报价':'Recent quote','延迟报价':'Delayed quote','未知':'Unknown','时效未知':'Unknown freshness','过期报价':'Expired quote','待核实参考报价':'Unverified reference','基础检查通过':'Basic checks passed','缓存报价':'Cached quote','无效数据':'Invalid data','异常价差':'Abnormal spread','时间异常':'Invalid timestamp','采集失败':'Collection failed','首次成功':'First attempt succeeded','重试成功':'Retry succeeded','缓存恢复':'Cache recovered','采集异常':'Collection error','未公开':'Not published','货币兑换':'Currency exchange','跨境汇款':'International transfer'}
def bank(x): return BANKS.get(x,x)
def label(x): return LABELS.get(x,x)
def table(df,columns):
    out=df[list(columns)].rename(columns=columns).copy()
    for c in out.columns:
        if c=='Bank': out[c]=out[c].map(bank)
        elif c in ('Quality','Freshness','Collection'): out[c]=out[c].map(label)
    return out

def ranking(rates,s): return build_ranking(rates,is_sell=s['is_sell'],mode=s['comparison_mode'])
def overview(rates,errors,s):
    report=build_comparison_report(rates,s)
    a,b,c=st.columns(3)
    a.metric('Live collections',f'{sum(not r.get("是否缓存") and r["银行"] not in errors for r in rates)}/12')
    b.metric('Eligible banks',len(report))
    c.metric('Best candidate',f'{report.iloc[0]["参考汇率"]:.5f}' if not report.empty else 'N/A')
    st.info('Reference quotes may be delayed or have unknown freshness. All amounts exclude fees.')
    comparison(rates,errors,s)

def comparison(rates,errors,s):
    report=build_comparison_report(rates,s)
    if not report.empty:
        cols={'排名':'Rank','银行':'Bank','参考汇率':'Rate CNY/GBP','预计人民币金额':'Estimated CNY','与首位金额差':'Gap to first (CNY)','报价时效':'Freshness','报价时间':'Quote time'}
        out=table(report,cols)
        st.dataframe(out,hide_index=True,width='stretch')
        st.bar_chart(out.set_index('Bank')['Gap to first (CNY)'])
        st.download_button('Download comparison CSV',out.to_csv(index=False).encode('utf-8-sig'),'comparison.csv')
        st.subheader('Official sources')
        for _,r in report.iterrows():
            url=r['数据来源']
            if isinstance(url,str) and url.startswith('https://'): st.link_button(bank(r['银行']),url)
    else: st.info('No eligible quotes in this mode.')
    st.subheader('Excluded banks')
    excluded=[{'Bank':bank(r['银行']),'Quality':label(evaluate_rate(r)['数据质量']),'Buy':r.get('现汇买入价'),'Sell':r.get('现汇卖出价')} for r in rates if not can_compare(r,s['comparison_mode'])]
    excluded += [{'Bank':bank(b),'Quality':'Collection failed'} for b in errors if not any(r['银行']==b for r in rates)]
    if excluded: st.dataframe(pd.DataFrame(excluded),hide_index=True,width='stretch')

def costs(rates,s):
    if not s['is_sell']: st.info('Cost calculation currently supports GBP → CNY only.'); return
    eligible=ranking(rates,s)
    if not eligible: st.warning('No eligible quotes.'); return
    by={r['银行']:r for r in eligible}
    st.info('Enter all three fees explicitly. Zero means confirmed zero. Fees are hypothetical and deducted from principal; actual charges may differ.')
    selected=st.multiselect('Banks to compare',list(by),default=list(by)[:1],format_func=bank,key='en_cost_banks')
    scenarios=[]
    for b in selected:
        r=by[b]; fx=r['现汇买入价']
        with st.container(border=True):
            st.subheader(bank(b)); st.caption(f'{fx:.5f} · {label(evaluate_rate(r)["报价时效"])}')
            key=f'en_fee_{b}_{s["amount"]}'
            f=st.number_input('Fixed fee GBP',min_value=0.,value=None,key=key+'f')
            p=st.number_input('Percentage fee %',min_value=0.,max_value=100.,value=None,key=key+'p')
            c=st.number_input('Recipient fee CNY',min_value=0.,value=None,key=key+'c')
            scenarios.append({'方案名称':bank(b),'参考汇率':fx,'固定手续费GBP':f,'比例手续费百分比':p,'收款方费用CNY':c})
    if not scenarios:return
    results,errors=compare_cost_scenarios(s['amount'],scenarios)
    if errors: st.warning('Complete all fees with valid values; total fees must not exhaust the principal or exceed the received amount.'); return
    rows=[format_result(r) for r in results]
    out=table(pd.DataFrame(rows),{'方案名称':'Scenario','净到账CNY':'Net CNY','有效汇率':'Effective rate','综合费用CNY':'Total cost CNY','综合费用率':'Cost %'})
    st.metric('Highest estimated net CNY',f'¥{rows[0]["净到账CNY"]:,.2f}')
    st.dataframe(out,hide_index=True,width='stretch'); st.bar_chart(out.set_index('Scenario')['Net CNY'])

def history(s):
    hours=st.selectbox('Time range (hours)',[6,24,72,168,720],index=1)
    try: df=load_history_data(hours)
    except Exception as e: st.error('History unavailable: '+str(e)); return
    col='buy_rate' if s['is_sell'] else 'sell_rate'
    if df.empty: st.info('No historical records in this period.'); return
    df=df[df[col].between(3,20)].copy()
    banks=sorted(df.bank.dropna().unique())
    selected=st.multiselect('Banks',banks,default=banks[:1],format_func=bank)
    df=df[df.bank.isin(selected)]
    if df.empty: st.info('Select at least one bank with records.'); return
    stats=build_history_statistics(df,col)
    chart=df.assign(Bank=df.bank.map(bank),Time=df.collected_at.dt.tz_localize(None),Rate=df[col])
    st.line_chart(chart,x='Time',y='Rate',color='Bank')
    out=table(stats,{'银行':'Bank','记录数量':'Records','最新报价':'Latest','最高报价':'High','最低报价':'Low','平均报价':'Mean','变化幅度':'Change %'})
    st.dataframe(out,hide_index=True,width='stretch')
    st.download_button('Download history CSV',df.assign(bank=df.bank.map(bank)).to_csv(index=False).encode('utf-8-sig'),'history.csv')
    st.download_button('Download statistics CSV',out.to_csv(index=False).encode('utf-8-sig'),'statistics.csv')
    st.caption('Collection time in Beijing; recorded quotes only, not continuous market prices.')

def quality(rates,errors):
    report=build_quality_report(rates,errors); m=calculate_metrics(report)
    a,b,c=st.columns(3); a.metric('Collection success',f'{m["采集成功率"]}%'); b.metric('Quote coverage',f'{m["报价覆盖率"]}%'); c.metric('Strict candidates',m['严格比价'])
    st.metric('Cache recoveries',m['缓存恢复']); st.metric('Retry successes',m['重试成功'])
    out=table(report,{'银行':'Bank','本次采集状态':'Collection','数据质量':'Quality','报价时效':'Freshness','报价延迟分钟':'Age (min)','采集耗时秒':'Duration (s)','允许严格比价':'Strict eligible'})
    st.dataframe(out,hide_index=True,width='stretch'); st.bar_chart(out.Quality.value_counts())
    st.caption('Collection success does not guarantee freshness. Cached quotes never enter rankings.')

def digital(s):
    initialize_digital_session(CACHE_PATH)
    st.info('Digital quotes are separate from bank rankings, history, costs and alerts. Manual reference quotes only.')
    if st.button('Refresh Revolut reference quotes',key='en_digital_refresh'):
        with st.spinner('Fetching official reference quotes…'): refresh_digital_quotes(get_digital_rates,CACHE_PATH)
    for r in prepare_display_rates(st.session_state.digital_rates):
        with st.container(border=True):
            st.subheader(label(r['报价类型'])); st.metric('Reference CNY/GBP',f'{r["参考汇率"]:.5f}')
            st.caption('Cached historical quote' if r.get('是否缓存') else 'Last manual collection')
            st.caption('Collected (Beijing): '+str(r.get('采集时间'))+' · Publication time unknown')
            if s['is_sell']: st.metric('Estimated CNY before fees',f'¥{s["amount"]*r["参考汇率"]:,.2f}')
            st.caption('Actual fees unknown; example fees are not applied.')
    if st.session_state.digital_errors: st.warning('One or more digital sources failed. Cached quotes may be shown.')
    st.link_button('Revolut exchange',REVOLUT_FX_URL); st.link_button('Revolut transfers',REVOLUT_TRANSFER_URL); st.link_button('Monzo official converter',MONZO_URL)

def alerts(rates,errors,s):
    st.info('Strict quotes only. Checks run while this page is open; no background notifications.')
    enabled=st.toggle('Enable target monitoring',key='en_alert_enabled')
    target=st.number_input('Target CNY/GBP',min_value=.01,max_value=100.,value=8.75,step=.01,key='en_target_'+str(s['is_sell']))
    if not enabled:return
    r=evaluate_target([r for r in rates if r['银行'] not in errors],s['is_sell'],s['amount'],target)
    if r is None: st.warning('No strict candidate.'); return
    st.metric('Current candidate',f'{r["current"]:.5f}'); st.caption(bank(r['bank'])); st.metric('Gap to target',f'{r["gap"]:.5f}')
    if r['reached']: st.success('Target reached (before fees).')
    else: st.info('Target not reached.')

def render_english(page,rates,errors,s):
    if page=='市场概览': overview(rates,errors,s)
    elif page=='银行比价': comparison(rates,errors,s)
    elif page=='换汇计算': costs(rates,s)
    elif page=='历史趋势': history(s)
    elif page=='数据监控': quality(rates,errors)
    elif page=='数字金融': digital(s)
    elif page=='汇率提醒': alerts(rates,errors,s)
