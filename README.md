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

## 使い方
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest
python -m pathbench.benchmark --csv results.csv
```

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
tests/
  test_planner_contract.py   # 全プランナー共通のテスト
```

## 開発の流れ
Issue → ブランチ → PR → CI → マージ。詳しくは [CONTRIBUTING.md](CONTRIBUTING.md)。
