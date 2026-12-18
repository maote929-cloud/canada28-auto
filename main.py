
import json
import urllib.request
from collections import Counter
from pathlib import Path

API = "https://jnd28-yc.com/api/recent?limit=200"
HISTORY_FILE = Path("history.json")

def fetch_data():
    req = urllib.request.Request(
        API,
        headers={"Accept": "application/json",
                 "User-Agent": "Mozilla/5.0"}
    )
    with urllib.request.urlopen(req, timeout=20) as response:
        data = json.loads(response.read().decode("utf-8"))

    if isinstance(data, list):
        return data

    for key in ("data", "records", "list", "results"):
        if isinstance(data.get(key), list):
            return data[key]

    raise ValueError("无法识别网站返回的数据格式")

def get_value(item, *keys):
    for key in keys:
        if key in item and item[key] is not None:
            return item[key]
    return None

def classify(item):
    value = get_value(
        item, "canada28_result", "sum", "result", "total"
    )
    if value is None:
        nums = [
            get_value(item, "canada28_num1", "num1"),
            get_value(item, "canada28_num2", "num2"),
            get_value(item, "canada28_num3", "num3")
        ]
        value = sum(int(x) for x in nums)

    value = int(value)
    size = "大" if value >= 14 else "小"
    parity = "单" if value % 2 else "双"
    return size + parity, value

def main():
    records = fetch_data()
    results = []

    for item in records:
        try:
            group, total = classify(item)
            results.append({
                "期号": get_value(item, "draw_number", "issue"),
                "和值": total,
                "组合": group
            })
        except Exception:
            continue

    if not results:
        raise ValueError("没有读取到有效开奖记录")

    results = results[:200]
    counts = Counter(x["组合"] for x in results)

    old = []
    if HISTORY_FILE.exists():
        old = json.loads(HISTORY_FILE.read_text("utf-8"))

    known = {str(x["期号"]) for x in old}
    for item in results:
        if item["期号"] is not None and str(item["期号"]) not in known:
            old.append(item)

    old = old[-200:]
    HISTORY_FILE.write_text(
        json.dumps(old, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print("读取成功，共", len(results), "期")
    print("最近200期组合统计：")
    for group in ("大单", "大双", "小单", "小双"):
        print(group, counts[group], "次")

    print("最新一期：", results[0])
    
if __name__ == "__main__":
    main()
