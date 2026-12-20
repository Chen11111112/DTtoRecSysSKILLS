# 〖DT到RecSys〗Skill 包

四個 Skill 都採用 Agent Skills 格式，每個資料夾就是一個 Skill，可以安裝到 Cline、ChatGPT、Claude 等支援 Skill 的工具。

| 資料夾 | Skill | 對應講義 | 給 AI 什麼 |
| --- | --- | --- | --- |
| project-ml-check | 專題 ML 評估 | 第二章 | 專題題目或構想 |
| data-health-check | 資料健檢 | 第二章 | 資料檔（CSV、Excel、Parquet） |
| cluster-persona | 分群命名 | 第三章 | 各群的特徵平均值與人數 |
| model-result-explain | 模型結果解讀 | 第三、四章 | 模型分數與基準線分數 |

資料健檢會執行 `scripts/check_data.py`，需要 Python 與 pandas（讀 Excel 另需 openpyxl）。
