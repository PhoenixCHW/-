import pandas as pd
import requests
import time
import pyperclip  # 新增：剪貼簿套件
from datetime import datetime, timedelta

def get_twse_ohlc_stocks():
    target_date = datetime.now()
    
    if target_date.hour < 14 or (target_date.hour == 14 and target_date.minute < 30):
        target_date -= timedelta(days=1)

    final_df = None
    date_str_found = ""

    for _ in range(10):
        date_str = target_date.strftime("%Y%m%d")
        url = f"https://www.twse.com.tw/exchangeReport/MI_INDEX?response=json&date={date_str}&date={date_str}&type=ALL"
        
        try:
            print(f"🔍 嘗試抓取 {date_str}...")
            response = requests.get(url, timeout=15)
            data = response.json()

            if data.get('stat') == 'OK':
                target_table = None
                for table in data.get('tables', []):
                    if "證券代號" in table.get('fields', []):
                        target_table = table
                        break
                
                if target_table:
                    df = pd.DataFrame(target_table['data'], columns=target_table['fields'])
                    df = df[['證券代號', '證券名稱', '成交股數', '開盤價', '最高價', '最低價', '收盤價', '漲跌(+/-)', '漲跌價差']]
                    df.columns = ['證券代號', '證券名稱', '成交股數', '開盤價', '最高價', '最低價', '收盤價', '漲跌(+/-)', '漲跌價差']
                    
                    for col in ['成交股數', '開盤價', '最高價', '最低價', '收盤價', '漲跌價差']:
                        df[col] = df[col].astype(str).str.replace(',', '').replace('--', '0')
                        df[col] = pd.to_numeric(df[col], errors='coerce')

                    def fix_change(row):
                        sign = str(row['漲跌(+/-)'])
                        val = row['漲跌價差']
                        if 'red' in sign or '+' in sign: return val
                        if 'green' in sign or '-' in sign: return -val
                        return val
                    
                    df['實際漲跌'] = df.apply(fix_change, axis=1)
                    df['漲幅%'] = (df['實際漲跌'] / (df['收盤價'] - df['實際漲跌'])) * 100
                    
                    strong_stocks = df[
                        (df['成交股數'] > 5000000) & 
                        (df['漲幅%'] > 3)
                    ].copy()

                    final_df = strong_stocks.sort_values(by='成交股數', ascending=False)
                    date_str_found = date_str
                    break
            
            target_date -= timedelta(days=1)
            time.sleep(1)
            
        except Exception as e:
            print(f"解析出錯: {e}")
            target_date -= timedelta(days=1)

    return final_df, date_str_found

# --- 執行並處理結果 ---
result_df, found_date = get_twse_ohlc_stocks()

if result_df is not None:
    # 格式化輸出
    output = result_df.head(15).copy()
    output['漲幅%'] = output['漲幅%'].map('{:.2f}%'.format)
    output['張數'] = (output['成交股數'] / 1000).astype(int)
    display_cols = ['證券代號', '證券名稱', '開盤價', '最高價', '最低價', '收盤價', '漲跌價差', '漲幅%', '張數']
    
    table_text = output[display_cols].to_string(index=False)
    
    # 建立要給 Gemini 的完整文字內容
    full_content = f"這是 {found_date} 的台股盤後 OHLC 數據。\n"
    full_content += "請擔任我的當沖指揮官，分析以下標的的 K 棒型態，並提供明天的多空劇本：\n\n"
    full_content += table_text
    
    # --- 自動複製到剪貼簿 ---
    pyperclip.copy(full_content)
    
    print(f"\n✅ 成功獲取 {found_date} 數據")
    print("-" * 85)
    print(table_text)
    print("-" * 85)
    print("🚀 【已自動複製到剪貼簿！】請直接到 Gem 視窗貼上 (Command+V)。")
else:
    print("❌ 找不到有效的交易數據。")