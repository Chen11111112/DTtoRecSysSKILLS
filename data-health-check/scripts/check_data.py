"""資料健檢腳本：印出資料的客觀統計，供 AI 判斷資料問題。

用法：
    python check_data.py <資料檔路徑> [--target 欄位] [--date 欄位]

支援 CSV、Excel（.xlsx/.xls，多張工作表會合併）、Parquet。
"""
import argparse
import sys

import pandas as pd


def load(path: str) -> pd.DataFrame:
    lower = path.lower()
    if lower.endswith((".xlsx", ".xls")):
        sheets = pd.read_excel(path, sheet_name=None)
        print(f"Excel 工作表：{list(sheets.keys())}（已合併）")
        return pd.concat(sheets.values(), ignore_index=True)
    if lower.endswith(".parquet"):
        return pd.read_parquet(path)
    for enc in ("utf-8", "utf-8-sig", "big5", "cp950", "latin-1"):
        try:
            return pd.read_csv(path, encoding=enc, low_memory=False)
        except UnicodeDecodeError:
            continue
    sys.exit("無法讀取檔案：請確認編碼或格式")


def section(title: str) -> None:
    print(f"\n===== {title} =====")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("path")
    p.add_argument("--target", help="要預測的欄位（選填）")
    p.add_argument("--date", help="日期欄位（選填，未指定會自動偵測）")
    args = p.parse_args()

    df = load(args.path)
    pd.set_option("display.width", 200)
    pd.set_option("display.max_columns", 50)

    section("基本資訊")
    print(f"筆數：{len(df):,}　欄位數：{df.shape[1]}")
    print("\n前 5 筆：")
    print(df.head().to_string())

    section("欄位型態與缺值")
    info = pd.DataFrame({
        "型態": df.dtypes.astype(str),
        "缺值數": df.isna().sum(),
        "缺值比例%": (df.isna().mean() * 100).round(2),
        "不重複值數": df.nunique(),
    })
    print(info.to_string())

    section("重複資料")
    print(f"完全重複的列：{df.duplicated().sum():,}")

    section("常數欄位（只有一種值，通常沒有資訊）")
    const = [c for c in df.columns if df[c].nunique(dropna=True) <= 1]
    print(const or "無")

    num = df.select_dtypes("number")
    if not num.empty:
        section("數字欄位統計")
        print(num.describe().T.round(2).to_string())

        section("負數與零的數量")
        print(pd.DataFrame({"負數": (num < 0).sum(), "零": (num == 0).sum()}).to_string())

        section("極端值（超出 1.5 倍四分位距）")
        q1, q3 = num.quantile(0.25), num.quantile(0.75)
        iqr = q3 - q1
        out = ((num < q1 - 1.5 * iqr) | (num > q3 + 1.5 * iqr)).sum()
        print(out.to_string())

        section("可能是編號卻被存成數字的欄位")
        suspects = []
        for c in num.columns:
            s = num[c].dropna()
            name_hint = any(k in c.lower() for k in ("id", "code", "編號", "代碼"))
            if s.empty:
                continue
            is_int_float = s.dtype.kind == "f" and (s % 1 == 0).all()
            if name_hint or (is_int_float and s.nunique() > 0.5 * len(s)):
                suspects.append(f"{c}（型態 {s.dtype}，範例 {s.iloc[0]}）")
        print(suspects or "無")

    obj = df.select_dtypes(exclude=["number", "datetime"])
    date_cols = list(df.select_dtypes("datetime").columns)
    if args.date and args.date in df.columns and args.date not in date_cols:
        date_cols.append(args.date)
    for c in obj.columns:
        if c in date_cols:
            continue
        sample = obj[c].dropna().astype(str).head(200)
        if len(sample) and pd.to_datetime(sample, errors="coerce").notna().mean() > 0.9:
            date_cols.append(c)

    text_cols = [c for c in obj.columns if c not in date_cols]
    if text_cols:
        section("文字欄位的常見值（前 5 名）")
        for c in text_cols:
            print(f"\n[{c}]")
            print(obj[c].value_counts(dropna=False).head(5).to_string())

    if date_cols:
        section("日期欄位")
        for c in date_cols:
            d = pd.to_datetime(df[c], errors="coerce")
            print(f"{c}：{d.min()} ～ {d.max()}，無法解析 {d.isna().sum():,} 筆，型態 {df[c].dtype}")
            per_month = d.dt.to_period("M").value_counts().sort_index()
            print("最後 3 個月的筆數：")
            print(per_month.tail(3).to_string())

    if args.target:
        section(f"目標欄位：{args.target}")
        if args.target not in df.columns:
            print("找不到這個欄位")
        else:
            t = df[args.target]
            if t.nunique() <= 20:
                print("類別分布：")
                print(t.value_counts(normalize=True).round(3).to_string())
            else:
                print(t.describe().round(2).to_string())
            if not num.empty and args.target in num.columns:
                corr = num.corr(numeric_only=True)[args.target].drop(args.target).abs().sort_values(ascending=False)
                print("\n與目標相關係數絕對值最高的欄位（過高可能是資料洩漏）：")
                print(corr.head(5).round(3).to_string())


if __name__ == "__main__":
    main()
