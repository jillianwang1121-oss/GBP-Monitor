import math
import pandas as pd
import streamlit as st

st.set_page_config(page_title='GBP Monitor | 汇英通', page_icon='💷', layout='wide')
st.sidebar.title('£ GBP Monitor')
en = st.sidebar.radio('Language / 语言', ['中文', 'English']) == 'English'
def t(zh, eng):
    return eng if en else zh

pages = [t('市场概览','Market overview'),t('银行比价','Bank comparison'),t('换汇计算','FX calculator'),t('历史趋势','Historical trends'),t('数据监控','Data quality'),t('数字金融','Digital banking'),t('汇率提醒','Rate alerts')]
page = st.sidebar.radio(t('功能导航','Workspace'), pages)
amount = st.sidebar.number_input(t('英镑金额','GBP amount'), min_value=1.0, value=5000.0)
direction = st.sidebar.radio(t('换汇方向','Direction'), ['GBP → CNY','CNY → GBP'])
names = [t('示例银行','Sample bank') + ' ' + str(i) for i in range(1,13)]
rates = pd.DataFrame({'Bank':names,'Buy': [round(8.65 + i*.003,4) for i in range(12)],'Sell':[round(8.72+i*.003,4) for i in range(12)]})
sell = direction == 'GBP → CNY'
rates['Rate'] = rates['Buy' if sell else 'Sell']
rates['CNY'] = (rates.Rate * amount).round(2)
rates = rates.sort_values('Rate',ascending=not sell)
st.title(page)
st.info(t('公开作品集演示 · 全部为合成模拟数据，不代表实时汇率。','Public portfolio demo · All rates are synthetic examples, not live quotations.'))
if page == pages[0]:
    a,b,c=st.columns(3)
    a.metric(t('示例机构','Sample institutions'),12)
    b.metric(t('最优模拟汇率','Best sample rate'),f'{rates.Rate.iloc[0]:.4f}')
    c.metric(t('预计人民币','Estimated CNY'),f'¥{rates.CNY.iloc[0]:,.2f}')
    st.bar_chart(rates.set_index('Bank').Rate)
elif page == pages[1]:
    st.dataframe(rates, hide_index=True)
    st.download_button('CSV',rates.to_csv(index=False),'synthetic-rates.csv')
elif page == pages[2]:
    bank=st.selectbox(t('选择机构','Choose institution'),names)
    fee=st.number_input(t('固定费用 GBP','Fixed fee GBP'),min_value=0.,max_value=float(amount),value=0.)
    rate=float(rates.loc[rates.Bank==bank,'Rate'].iloc[0])
    st.metric(t('估算人民币金额','Estimated CNY amount'),f'¥{((amount-fee) if sell else (amount+fee))*rate:,.2f}')
elif page == pages[3]:
    days=st.slider(t('模拟历史天数','Sample history days'),7,30,14)
    dates=pd.date_range(end=pd.Timestamp.today().normalize(),periods=days)
    st.line_chart(pd.DataFrame({'Rate':[8.67+.04*math.sin(i/3) for i in range(days)]},index=dates))
elif page == pages[4]:
    st.dataframe(pd.DataFrame({'Bank':names,'Status':['Synthetic']*12,'Freshness':['Demo']*12}),hide_index=True)
elif page == pages[5]:
    st.markdown(t('数字金融参考入口','Digital finance reference links'))
    st.link_button('Revolut','https://www.revolut.com/')
    st.link_button('Monzo','https://monzo.com/')
else:
    target=st.number_input(t('模拟目标汇率','Sample target rate'),value=8.68,step=.01)
    reached=rates.Rate.iloc[0]>=target if sell else rates.Rate.iloc[0]<=target
    st.metric(t('模拟提醒','Simulated alert'),t('已达到','Reached') if reached else t('未达到','Not reached'))
st.caption('GBP Monitor V3.0 · Portfolio demo · Synthetic data only')
