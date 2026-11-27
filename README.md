# 失序紀元 The Broken Era

單機優先的策略經營 RPG。玩家從大崩壞後的灰燼邊城開始，在城鎮中探索、治理並逐步重建帝國。

GitHub Pages 展示頁包含一個可行走的第一人稱城鎮原型，並由 GitHub Actions 自動發布 `site/` 目錄。完整桌面版以 Python/Pygame 開發；瀏覽器原型使用原生 HTML Canvas，可直接體驗探索與基本治理循環。

展示網站：[https://310109-koko.github.io/the-broken-era/](https://310109-koko.github.io/the-broken-era/)

## 執行

```powershell
python -m pip install -r requirements.txt
python main.py
```

## 瀏覽器原型操作

- 按住滑鼠左鍵拖曳可轉動視角；視角不會鎖住游標，方便隨時點選側欄操作。
- 使用 W/A/S/D 行走和橫移；方向鍵左右可轉向。手機上可用畫面左下方的方向鍵。
- 走近城民按 E 交談，或從右側城中人物清單查看他們的建議。
- 使用「發布王室法令」鼓舞民心，或「巡視中央市集」取得金幣、了解商會狀況。
- 點選「查看糧倉帳冊」讀取與國庫同步的存糧；在第一人稱場景走近糧倉木門，按 E 開門進入儲糧間，再按 E 關門。
- 點選「查看帝國疆域」或按 M 查看王都、農地、市集與兵營的分布。
- 按「結束今日」推進日期；每天結算城民糧食消耗、農田收成、木材生產與金幣維護。
- 右上角和側欄會同步顯示國庫，帝國紀事會記錄你的行動。

## 模型測試

```powershell
python -m unittest discover -s tests -v
python -m compileall -q src tests
```

## 開發階段

1. 基本架構、主選單與地圖（目前）
2. 人口、資源、建築與每日結算
3. NPC、國家與外交（目前核心系統已接通）
4. 事件、科技與經濟
5. 存讀檔、平衡調整與介面優化
