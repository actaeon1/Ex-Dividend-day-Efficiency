import pandas as pd
import yfinance as yf
import json
import re
from datetime import datetime, timedelta

'Jsonl File path'
# อ่านข้อมูลไฟล์ Jsonl
with open(r'D:\eff_market\dividends_formatted.jsonl', encoding='utf-8') as f:
    content = f.read()
content = re.sub(r',\s*\n', '\n', content)


xd_stocks = [json.loads(line) for line in content.splitlines() if line.strip()]
df = pd.DataFrame(xd_stocks)



results = []

for _, row in df.iterrows():

    xd_date  = row["วันก่อน XD"]  # วันก่อน XD (Close Price)
    post_xd_date = row["วัน XD"]  # วันหลัง XD (Open/Current Price)

    ticker   = row["ticker"]
    name     = row["name"]
    dividend = row["dividend"]

    try:

        data = yf.Ticker(ticker)


        xd_dt    = datetime.strptime(xd_date, "%Y-%m-%d")
        start_dt = (xd_dt - timedelta(days=7)).strftime("%Y-%m-%d")  # ← ย้อนหลัง 7 กันวันหยุด
        end_dt   = (xd_dt + timedelta(days=3)).strftime("%Y-%m-%d")  # ← +1 เพราะ yfinance exclusive



        hist = yf.download(
            ticker,
            start=start_dt,
            end=end_dt,
            auto_adjust=False,
            progress=False,
        )
        pre_xd_open     = hist["Open"].iloc[0].item()   # .iloc[0].item() เผื่ออยากเทส timeframe อื่นๆ
        xd_close = hist["Close"].iloc[0].item()    

        if hist.empty or len(hist) < 1: 
            raise ValueError("ข้อมูลไม่เพียงพอ")

    except Exception as e:
        print(f"  [!] {name}: ไม่สามารถดึงข้อมูลได้ ({e})" )



    #CALCULATION LOGIC



    # ส่วนต่างราคา: ราคาเปลี่ยนเท่าไหร่เทียบ xd
    price_change = xd_close - pre_xd_open     # บวก = ราคาขึ้น

    # ประสิทธิภาพการลงของราคาเทียบกับปันผล (% ของปันผล)
    # 0 = ราคาลงเท่ากับปันผลพอดี (ตามทฤษฎี)
    # + = ราคาขึ้นหลังปันผล 
    # - = ราคาลงมากกว่าปันผล 
    delta = price_change +  dividend  
    Result = ((delta) / dividend) * 100

    
    if Result > 0:
        verdict_detail = f" ต่าง {(delta):.2f} บาท"   #abs = absolute
    elif Result == 0:
        verdict_detail = f" Eff = 100%"
    else :
        verdict_detail = f" ต่าง {(delta):.2f} บาท "

    results.append({
        "วัน XD" : xd_date,
        "หุ้น":               name,
        "ปันผล (บาท)":        dividend,
        "ราคา pre_xd ":    round(pre_xd_open,  2),  # round( , 2 ) = ปักเป็นทศนิยม 2 ตำแหน่ง
        "ราคา xd ":      round(xd_close,  2),
        "ราคาเปลี่ยน (บาท)":      round(price_change,   2),
        "ต่างจากทฤษฎี":   round(Result,    2),
        "สรุป":               verdict_detail,
    })


# OUTPUT 

result_df = pd.DataFrame(results)
result_df.to_csv("Result_xd_analysis.csv", index=False, encoding='utf-8-sig') # บันทึกผลเป็นไฟล์ CSV


print("\n" + "=" * 80)
print("    DIVIDEND IMPACT ANALYSIS  " )
print("=" * 80)

display_cols = ["วัน XD", "หุ้น", "ปันผล (บาท)", "ราคา pre_xd ",
                "ราคา xd"   , "ราคาเปลี่ยน (บาท)" , "ต่างจากทฤษฎี", "สรุป" ]

print(result_df[display_cols].to_string(index=False))
