# path-planning-benchmark

![CI](https://github.com/saki-nya1539/path-planning-benchmark/actions/workflows/ci.yml/badge.svg)

A*・Dijkstra・RRT・RRT*・PRM を **同じ地図・同じ条件** で走らせ、
経路長・計算時間・滑らかさを比較するベンチマークです。

## 進捗

| アルゴリズム | 種類 | 状態 |
|---|---|---|
| A* | グラフ探索 | ✅ #1 |
| Dijkstra | グラフ探索 | ✅ #2 |
| RRT | サンプリング | ✅ #3 |
| RRT* | サンプリング | ✅ #4 |
| PRM | サンプリング | ✅ #5 |

後処理: shortcut smoothing ✅ #14

## 比較する指標

| 指標 | 意味 |
|---|---|
| `success` | 経路が見つかったか |
| `length` | 経路長（セル単位） |
| `turning_rad` | 向きの変化量の合計（小さいほど滑らか） |
| `expanded` | 展開ノード数 / サンプル数 |
| `time_ms` | 計算時間 |

## シナリオ
30×30 の地図を 4 種類用意しています（`src/pathbench/scenarios.py`）。

- `open`: 障害物なし
- `wall_with_gap`: 中央の壁に隙間が 1 つ
- `corridors`: 互い違いの壁でできた蛇行通路
- `random_25pct`: 障害物率 25% のランダム地図（到達可能性を保証）

## 結果
30 回の試行（乱数を使うプランナーは seed 0〜29）の集計です。数値は [docs/results/summary.csv](docs/results/summary.csv)、作成条件は [docs/results/README.md](docs/results/README.md) にあります。考察は #9 でまとめます。

### 経路の重ね描き（seed 0）
地図の灰色が障害物、● が始点、★ が終点です。左が平滑化なし、右が shortcut smoothing をかけた経路です。

| | 平滑化なし | 平滑化あり（+shortcut） |
|---|---|---|
| corridors | ![corridors](docs/images/paths_corridors.png) | ![corridors shortcut](docs/images/paths_corridors_shortcut.png) |
| random_25pct | ![random_25pct](docs/images/paths_random_25pct.png) | ![random_25pct shortcut](docs/images/paths_random_25pct_shortcut.png) |

### 経路長（平均 ± 標準偏差）
斜線の棒が平滑化あり（+shortcut）です。色はプランナーごとに全部の図で同じです。

![path length](docs/images/bars_length.png)

### 計算時間（time_ms の中央値、対数軸）
![time](docs/images/bars_time_ms.png)

成功率・turning_rad の図と、ほかのシナリオの経路は [docs/images/](docs/images/) にあります。

## 使い方
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest
python -m pathbench.benchmark --csv results.csv
python -m pathbench.benchmark --trials 30 --summary-csv summary.csv   # 平均・標準偏差

# 図の作成（matplotlib が必要）
pip install -e ".[plot]"     # 図だけ。アプリも使うなら ".[plot,app]"（= ".[viz]"）
python -m pathbench.plot --summary docs/results/summary.csv --out docs/images
```

## アプリ
Streamlit で、地図とプランナーを選んでその場で経路を比べたり、
[docs/results/summary.csv](docs/results/summary.csv) の計測結果をシナリオごとに見たりできます。

Demo: (準備中)

```bash
pip install -e ".[plot,app]"
streamlit run app.py          # ブラウザで http://localhost:8501 が開く
```

- **Planner playground**: サイドバーで地図（標準シナリオ 4 つ、または障害物率と seed を指定した random）、
  プランナー（複数可）、seed、パラメータ（Parameters）を選び、**Run** を押すと経路の重ね描きと指標の表が出ます。
  押すまでは計算しません。
- **Benchmark results**: 保存済みの summary.csv を読んで表示するだけで、計算はしません。

![Planner playground](docs/images/app_playground.png)

![Benchmark results](docs/images/app_benchmark.png)

## 構成
```
src/pathbench/
  grid_map.py       # 占有格子地図・近傍・衝突判定
  planners/
    base.py         # Planner の共通インターフェース
    __init__.py     # レジストリ（登録すると自動でテスト・計測対象に）
  metrics.py        # 経路長・滑らかさ
  scenarios.py      # 比較用の標準地図
  benchmark.py      # 全プランナー × 全シナリオを実行
  plot.py           # 経路の重ね描き・指標の棒グラフ
app.py              # Streamlit アプリ
requirements.txt    # Streamlit Community Cloud 用（.[plot,app] を入れる）
tests/
  test_planner_contract.py   # 全プランナー共通のテスト
```

## 開発の流れ
Issue → ブランチ → PR → CI → マージ。詳しくは [CONTRIBUTING.md](CONTRIBUTING.md)。
