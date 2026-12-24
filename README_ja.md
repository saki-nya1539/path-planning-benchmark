# path-planning-benchmark

[![CI](https://github.com/saki-nya1539/path-planning-benchmark/actions/workflows/ci.yml/badge.svg)](https://github.com/saki-nya1539/path-planning-benchmark/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12-blue)

A*・Dijkstra・RRT・RRT*・PRM を **同じ地図・同じ条件** で走らせ、経路長・計算時間・滑らかさを比較するベンチマークです。

[English](README.md) | **日本語**

![corridors の経路（seed 0）](docs/images/paths_corridors.png)

## 主な結果
数字はすべて [docs/results/summary.csv](docs/results/summary.csv) と [docs/results/raw.csv](docs/results/raw.csv)（プランナー・地図ごとに30試行）から計算しています。

- **この地図では A\*+shortcut が実用的**: 時間の中央値は 0.31〜8.78 ms で RRT\* の 32〜228倍速く、経路は最短のプランナーより最大でも 3.7% 長いだけです（corridors）。
- **RRT\* は A\* より短い経路を見つける**: 障害物のある3つの地図で、平均 5.8〜12.2% 短くなりました（90試行中89試行）。A\* が最短なのは8方向の格子の経路の中だけだからです。
- **ヒューリスティックが効くのは開けた地図だけ**: A\* の展開数は、`open` では Dijkstra の 1/31.9 ですが、`corridors` では 1/1.08 にとどまります。
- **shortcut の効果が大きいのは RRT**: RRT の経路は 12.9〜19.8% 短くなりますが、RRT\* は 0.4〜1.9% だけです。
- **PRM（サンプル数500、k = 10）は狭い通路で失敗する**: 成功率は `wall_with_gap` で 66.7%、`random_25pct` で 60.0% です。ほかのプランナーは全試行で成功しました。

## アルゴリズム
| アルゴリズム | 種類 | 最適性 | 完全性 | 既定のパラメータ |
|---|---|---|---|---|
| A\* | 8方向の格子上のグラフ探索（octile 距離のヒューリスティック） | 格子の経路の中で最短（ヒューリスティックが許容的なため） | 格子上で完全（格子の経路があれば必ず見つける） | `heuristic_weight=1.0` |
| Dijkstra | 8方向の格子上のグラフ探索（ヒューリスティックなし） | 格子の経路の中で最短 | 格子上で完全 | — |
| RRT | サンプリング: 連続空間で木を1本伸ばす | 最短ではない | 確率的に完全（ここでは `max_iter` で打ち切り） | `step_size=1.0`, `goal_sample_rate=0.1`, `max_iter=20000` |
| RRT\* | RRT に、k 近傍での親の選び直し（choose parent）と再配線（rewire）を加えたもの | 漸近的に最適（極限での性質。ここでは最初の解から `extra_iter` 回で止める） | 確率的に完全（`max_iter` で打ち切り） | RRT と同じものに加えて `rewire_radius=3.0`, `k=⌈2e·ln n⌉`, `extra_iter=500` |
| PRM | サンプリング: 空き点を k 近傍でつないだロードマップを A\* で探索 | ロードマップの上で最短なだけ | `n_samples` → ∞ で確率的に完全 | `n_samples=500`, `k=10` |

格子の斜め移動は、隣り合う縦・横の2マスがどちらも空いているときだけ許します（角をすり抜けない）。乱数を使うプランナーは `seed` を受け取ります。

### shortcut smoothing（後処理）
`astar+shortcut`・`rrt+shortcut`・`rrt_star+shortcut`・`prm+shortcut` は、プランナーの計画のあとに、乱数を使わない貪欲な短絡化（string pulling、[`smoothing.py`](src/pathbench/smoothing.py)）をかけます。各点から、衝突しない直線でつなげる最も遠い点へ跳びます。結果は元の経路より長くならず（三角不等式）、元の点を間引いたものになります。平滑化の時間は `time_ms` に含まれ、`smooth_ms` としても記録します。

## 実験条件
- **地図**: 30×30 の地図4種（[`scenarios.py`](src/pathbench/scenarios.py)）。始点 (1, 1)、終点 (28, 28)。
  - `open`: 障害物なし
  - `wall_with_gap`: 中央の壁に1マスの隙間が1つ
  - `corridors`: 互い違いの壁でできた蛇行通路
  - `random_25pct`: 障害物率 25% のランダム地図（到達可能性を保証）
- **指標**:

  | 指標 | 意味 |
  |---|---|
  | `success` | 経路が見つかったか |
  | `length` | 経路長（セル単位） |
  | `turning_rad` | 向きの変化量（ラジアン）の絶対値の合計（小さいほど滑らか） |
  | `expanded` | 展開ノード数 / サンプル数 |
  | `time_ms` | `plan()` 1回の計算時間（PRM はロードマップの構築を含む） |

- **試行**: プランナー・地図ごとに30回。地図は固定し（`random_25pct` も1回だけ生成）、変えるのはプランナーの seed だけです（RRT・RRT\*・PRM は seed 0〜29）。A\* と Dijkstra も、時間のばらつきを測るため30回実行します。
- **集計**: 経路の指標は成功した試行だけで平均し、時間はすべての試行で集計します。標準偏差は標本標準偏差です。
- **計測環境**: Python 3.14.0（numpy 2.5.5）、Windows 11、13th Gen Intel Core i5-1335U、ベンチマークを並列に走らせず1プロセスで実行。コマンド、日付、計測の手順は [docs/results/README.md](docs/results/README.md) にあります。

## 結果
### 結果の表（自動生成）
[docs/results/summary.csv](docs/results/summary.csv) から `python -m pathbench.report --update README.md README_ja.md` で作っています。この部分と CSV が食い違うとテストが失敗します。

<!-- results:start -->

**シナリオ: `open`**

| プランナー | 成功率 | 経路長（平均 ± 標準偏差） | turning_rad（平均） | time_ms（中央値） |
|---|---:|---:|---:|---:|
| `astar` | 100.0% | 38.18 ± 0.00 | 0.00 | 0.30 |
| `astar+shortcut` | 100.0% | 38.18 ± 0.00 | 0.00 | 0.31 |
| `dijkstra` | 100.0% | 38.18 ± 0.00 | 0.00 | 6.25 |
| `prm` | 100.0% | 39.70 ± 0.55 | 5.37 | 86.6 |
| `prm+shortcut` | 100.0% | 38.18 ± 0.00 | 0.00 | 88.7 |
| `rrt` | 100.0% | 45.14 ± 1.86 | 23.64 | 3.77 |
| `rrt+shortcut` | 100.0% | 38.18 ± 0.00 | 0.00 | 3.83 |
| `rrt_star` | 100.0% | 38.94 ± 0.37 | 2.88 | 70.5 |
| `rrt_star+shortcut` | 100.0% | 38.18 ± 0.00 | 0.00 | 68.1 |

**シナリオ: `wall_with_gap`**

| プランナー | 成功率 | 経路長（平均 ± 標準偏差） | turning_rad（平均） | time_ms（中央値） |
|---|---:|---:|---:|---:|
| `astar` | 100.0% | 45.21 ± 0.00 | 4.71 | 2.48 |
| `astar+shortcut` | 100.0% | 42.32 ± 0.00 | 0.95 | 2.89 |
| `dijkstra` | 100.0% | 45.21 ± 0.00 | 3.93 | 4.26 |
| `prm` | 66.7% | 44.01 ± 0.91 | 6.22 | 84.3 |
| `prm+shortcut` | 66.7% | 42.38 ± 0.61 | 1.09 | 86.9 |
| `rrt` | 100.0% | 52.44 ± 2.88 | 28.23 | 12.6 |
| `rrt+shortcut` | 100.0% | 42.08 ± 0.21 | 0.93 | 12.4 |
| `rrt_star` | 100.0% | 42.58 ± 0.58 | 3.55 | 93.3 |
| `rrt_star+shortcut` | 100.0% | 41.96 ± 0.17 | 0.92 | 90.5 |

**シナリオ: `corridors`**

| プランナー | 成功率 | 経路長（平均 ± 標準偏差） | turning_rad（平均） | time_ms（中央値） |
|---|---:|---:|---:|---:|
| `astar` | 100.0% | 95.80 ± 0.00 | 17.28 | 4.42 |
| `astar+shortcut` | 100.0% | 91.20 ± 0.00 | 8.25 | 8.78 |
| `dijkstra` | 100.0% | 95.80 ± 0.00 | 13.35 | 4.14 |
| `prm` | 90.0% | 96.52 ± 2.11 | 18.73 | 91.8 |
| `prm+shortcut` | 90.0% | 92.30 ± 1.58 | 8.38 | 88.2 |
| `rrt` | 100.0% | 118.00 ± 3.79 | 81.83 | 172.8 |
| `rrt+shortcut` | 100.0% | 96.19 ± 1.73 | 8.83 | 176.3 |
| `rrt_star` | 100.0% | 88.31 ± 0.40 | 11.23 | 705.4 |
| `rrt_star+shortcut` | 100.0% | 87.97 ± 0.39 | 7.95 | 764.4 |

**シナリオ: `random_25pct`**

| プランナー | 成功率 | 経路長（平均 ± 標準偏差） | turning_rad（平均） | time_ms（中央値） |
|---|---:|---:|---:|---:|
| `astar` | 100.0% | 47.21 ± 0.00 | 25.13 | 1.48 |
| `astar+shortcut` | 100.0% | 41.75 ± 0.00 | 6.59 | 3.69 |
| `dijkstra` | 100.0% | 47.21 ± 0.00 | 23.56 | 3.90 |
| `prm` | 60.0% | 49.55 ± 4.15 | 17.07 | 77.1 |
| `prm+shortcut` | 60.0% | 47.35 ± 4.36 | 10.75 | 79.7 |
| `rrt` | 100.0% | 52.29 ± 4.27 | 34.09 | 52.1 |
| `rrt+shortcut` | 100.0% | 45.53 ± 3.05 | 9.77 | 56.5 |
| `rrt_star` | 100.0% | 41.48 ± 1.66 | 6.63 | 247.8 |
| `rrt_star+shortcut` | 100.0% | 41.27 ± 1.55 | 5.27 | 283.0 |

<!-- results:end -->

### 経路の重ね描き（seed 0）
灰色が障害物、● が始点、★ が終点です。左が平滑化なし、右が shortcut smoothing をかけた経路です。

| 地図 | 平滑化なし | 平滑化あり（+shortcut） |
|---|---|---|
| corridors | ![corridors](docs/images/paths_corridors.png) | ![corridors shortcut](docs/images/paths_corridors_shortcut.png) |
| random_25pct | ![random_25pct](docs/images/paths_random_25pct.png) | ![random_25pct shortcut](docs/images/paths_random_25pct_shortcut.png) |

ほかの地図の経路は [docs/images/](docs/images/) にあります。

### グラフ
斜線の棒が平滑化あり（+shortcut）です。色はプランナーごとに全部の図で同じです。

| 経路長（平均 ± 標準偏差） | time_ms（中央値、対数軸） |
|---|---|
| ![path length](docs/images/bars_length.png) | ![time](docs/images/bars_time_ms.png) |

| 成功率 | turning_rad（平均） |
|---|---|
| ![success rate](docs/images/bars_success_rate.png) | ![turning_rad](docs/images/bars_turning_rad.png) |

## 考察
### 1. ヒューリスティックの効果
A\* と Dijkstra はどの地図でも同じ長さの経路を返します（どちらも格子上で最短）。しかし、展開数の差は地図によって大きく違います。

| 地図 | A\* の展開数 | Dijkstra の展開数 | Dijkstra / A\* | time_ms の中央値（A\* / Dijkstra） |
|---|---:|---:|---:|---|
| open | 28 | 893 | 31.9倍 | 0.30 / 6.25 |
| wall_with_gap | 317 | 617 | 1.9倍 | 2.48 / 4.26 |
| corridors | 610 | 660 | 1.08倍 | 4.42 / 4.14 |
| random_25pct | 230 | 680 | 3.0倍 | 1.48 / 3.90 |

`open` では octile 距離が実際の距離と一致するので、A\* はゴールへまっすぐ進みます。`corridors` では壁のせいで経路が直線から大きく外れ、ヒューリスティックが残りの距離を大きく見積もり不足するため、A\* も Dijkstra とほぼ同じ数のノードを展開します。この地図では A\* の時間の中央値が Dijkstra より約 0.3 ms 長くなりました（4.42 ms と 4.14 ms）。ただし、この差はどちらの時間の標準偏差（0.34 ms と 0.54 ms）よりも小さいので、ヒューリスティックの計算の分ではなく計測のばらつきである可能性があります。同じ長さの経路が複数あるときの選び方が違うため、`turning_rad` は異なります（`corridors` で 17.28 と 13.35）。

### 2. 格子と連続空間の違い
A\* が最短なのは、8方向の格子の移動でできた経路（45度刻みの向きだけ）の中だけです。RRT\* は連続空間で任意の角度に進めます。

- `open` では (1, 1) から (28, 28) への直線がそのまま格子の斜めの経路（38.18）なので、A\* が本当に最短で、RRT\* は 2.0% 長くなります（38.94）。30試行で RRT\* が A\* より短くなったことはありません。
- 障害物のある地図では RRT\* の方が短くなります。`wall_with_gap` で 5.8%（30/30試行）、`corridors` で 7.8%（30/30）、`random_25pct` で 12.2%（29/30）です。

### 3. 後処理の効果
| 地図 | A\* | A\*+shortcut | RRT\* | RRT\*+shortcut | time_ms の中央値（A\*+shortcut / RRT\*） |
|---|---:|---:|---:|---:|---|
| open | 38.18 | 38.18 | 38.94 | 38.18 | 0.31 / 70.5（228倍） |
| wall_with_gap | 45.21 | 42.32 | 42.58 | 41.96 | 2.89 / 93.3（32倍） |
| corridors | 95.80 | 91.20 | 88.31 | 87.97 | 8.78 / 705.4（80倍） |
| random_25pct | 47.21 | 41.75 | 41.48 | 41.27 | 3.69 / 247.8（67倍） |

（経路長は30試行の平均）

- shortcut をかけると、A\* は RRT\* に近づきます。A\*+shortcut は `open` と `wall_with_gap` で RRT\* より短く、ほかの地図でも長いのは最大 3.3% で、しかも 32〜228倍速いです。
- **`corridors` で RRT\* が勝つ理由**: shortcut は元の経路の点しか使えず、A\* の点はマス目の中心です。壁の端を回り込むのに最適な点は一般にマス目の中心からずれているので、A\*+shortcut には少し長い折れ線が残ります（91.20 と 88.31）。RRT\* は連続空間にノードを置き、再配線で磨きます。
- 平滑化の効果は RRT で最も大きく（12.9〜19.8% 短縮）、RRT\* で最も小さい（0.4〜1.9%）です。RRT\* の経路は再配線の時点ですでにまっすぐになっているためです。RRT\*+shortcut は `wall_with_gap`・`corridors`・`random_25pct` で最短でした。
- 平滑化は軽い処理です（`smooth_ms` の中央値は最大 4.49 ms）。ただし A\* 本体と比べると無視できず、`corridors` では 3.71 ms かかり、A\* の時間の中央値がほぼ2倍になります（4.42 → 8.78 ms）。A\* の経路は1マスごとに点があり、shortcut は各点から最も遠い点の順に線分を調べるためです。

### 4. 狭い通路
PRM は空き領域を一様にサンプリングするので、1マスの隙間の中にサンプルが置かれることはまれです。

| 地図 | open | wall_with_gap | corridors | random_25pct |
|---|---:|---:|---:|---:|
| PRM の成功率 | 100.0% | 66.7% | 90.0% | 60.0% |
| 失敗した試行 | 0/30 | 10/30 | 3/30 | 12/30 |

サンプル数を増やしても解決しません。ほかの設定での30 seed 中の失敗件数（[PR #19](https://github.com/saki-nya1539/path-planning-benchmark/pull/19) の計測。CSV には含まれません）:

| n_samples / k | open | wall_with_gap | corridors | random_25pct |
|---|---:|---:|---:|---:|
| 500 / 10（既定） | 0 | 10 | 3 | 12 |
| 500 / 15 | 0 | 6 | 0 | 11 |
| 800 / 10 | 0 | 10 | 1 | 6 |
| 1000 / 10 | 0 | 7 | 1 | 6 |
| 1000 / 15 | 0 | 6 | 0 | 1 |
| 1500 / 10 | 0 | 7 | 0 | 3 |
| 1500 / 15 | 0 | 5 | 0 | 2 |
| 2000 / 15 | 0 | 3 | 0 | 0 |

サンプル数を4倍にし k = 15 にしても、`wall_with_gap` では30回中3回失敗し、ロードマップの構築は毎回遅くなります。RRT と RRT\* は全試行で成功しました。木はすでに到達した場所から少しずつ伸び、ゴールの方へ引き寄せられる（`goal_sample_rate=0.1`）ためです。狭い通路向けのサンプリング（bridge test）は [#18](https://github.com/saki-nya1539/path-planning-benchmark/issues/18) で扱います。既定値は変えず、失敗を調整で隠さずに成功率として記録しました。なお、PRM の経路の指標は成功した試行、つまり解きやすい seed だけの平均です。

### 5. ばらつきと時間の測り方
- **平均と中央値のずれ**: RRT と RRT\* の時間は右に裾の長い分布です。`random_25pct` の RRT\* は平均 346.2 ms、中央値 247.8 ms（標準偏差 274.5 ms、最大 1259.4 ms）です。一部は本当の差（反復が多く必要な seed がある）で、一部は計測のばらつきです。
- **採用した回にもばらつきが見える**: `rrt_star` と `rrt_star+shortcut` は seed ごとにまったく同じ計画をします（全試行で `expanded` が同じ）。`corridors` での平滑化の時間は中央値 3.02 ms だけです。それでも時間の平均は 739.3 ms と 1012.6 ms で、seed 22 では 709 ms と 2327 ms でした。中央値（705.4 ms と 764.4 ms）はずっと近い値です。そのため、この README では時間を中央値で比べています。
- **手順**: 30試行のベンチマークを3回実行し、3回目を採用しました（[PR #22](https://github.com/saki-nya1539/path-planning-benchmark/pull/22)、[docs/results/README.md](docs/results/README.md)）。3回目は次の2つの検査を満たしました。平滑化なし・ありの組で、time_ms の中央値の差から smooth_ms の中央値を引いた値が、平滑化なしの中央値の 15% + 2 ms 以内であること。どの行も、ほかの2回の両方から 30% 以上外れていないこと。時間以外の列は3回とも完全に同じでした。
- 経路長・成功率・`expanded` は seed だけで決まります。`time_ms` は PC の状態で変わるので、同じ条件で測った値どうしで比べてください。

### 使い分け
| 状況 | おすすめ | 理由（このベンチマークより） |
|---|---|---|
| 小さな2次元の格子地図で、速さ重視 | A\* | 中央値 0.30〜4.42 ms、成功率 100%、結果が毎回同じ |
| 短く滑らかな経路を、速く | A\*+shortcut | 中央値 8.78 ms 以下。最短のプランナーより長いのは最大 3.7% |
| 最短の経路がほしく、時間に余裕がある | RRT\*+shortcut | `wall_with_gap`・`corridors`・`random_25pct` で最短。中央値 68〜764 ms |
| 同じ地図で何度も計画する | PRM（ロードマップを使い回す） | 時間のほとんどは構築（中央値 76〜90 ms）で、ロードマップ上の A\* の探索は中央値 0.44〜0.92 ms。このベンチマークでは毎回構築し直している |
| 狭い通路が多い | A\*、RRT、RRT\*（一様サンプリングの PRM は避ける） | PRM の成功率は `wall_with_gap` と `random_25pct` で 60〜67%。ほかは 100% |
| 格子を作りにくい連続空間・高次元の空間 | RRT / RRT\*（+shortcut） | 格子が要らない。ただしここでは未検証（このベンチマークの地図はすべて2次元の格子） |

## 限界
- **Python での実装**: 時間の絶対値は C++ よりずっと大きく、numpy の恩恵の受け方もプランナーごとに違うため、別の言語ではプランナーどうしの比も変わりえます。
- **小さな地図**: 30×30 の地図4種だけです。大きな地図では順位が変わる可能性があります。
- **1台の PC での計測**: 時間はすべて1台のノート PC で測りました。考察で書いたばらつきがあります。
- **8方向の移動のみ**: A\* と Dijkstra は、4方向や任意角度の移動を使いません。
- **ロボットの運動の制約は考えていない**: ロボットは大きさ・向き・最小回転半径・動力学のない点として扱っています。`turning_rad` は滑らかさの目安にすぎません。

## 今後の課題
- プロファイリングで RRT の遅さの原因を調べる（[#15](https://github.com/saki-nya1539/path-planning-benchmark/issues/15)）。
- 狭い通路に対応するため、PRM に bridge test のサンプリングを加える（[#18](https://github.com/saki-nya1539/path-planning-benchmark/issues/18)）。
- Theta\* などの任意角度の格子探索を加える。`corridors` で A\*+shortcut や RRT\* と競えるはずです。
- 大きな地図で試す。
- プランナーを自律移動ロボットのシミュレータに組み込む。

## このプロジェクトで学んだこと
- **開発の流れ**: 最初の雛形のあとは、すべての変更が Issue → ブランチ → PR → CI → Squash and merge を通りました（[CONTRIBUTING.md](CONTRIBUTING.md)、最初の PR は [PR #10](https://github.com/saki-nya1539/path-planning-benchmark/pull/10)）。`main` のルールセットでは、PR を必須にし、force push と削除を禁止し、`lint`・`test (3.10)`・`test (3.11)`・`test (3.12)` を必須チェックにしています。`app` のジョブもすべての PR で実行しますが、必須チェックには入れていません。
- **最適化の前に計測する**: [#13](https://github.com/saki-nya1539/path-planning-benchmark/issues/13) は「衝突判定が RRT の遅さの原因」という前提でしたが、計測するとベクトル化しても RRT の時間はほとんど変わらず（線分が短いため）、速くなったのは長い線分だけでした（長さ10で約2.7倍、[PR #16](https://github.com/saki-nya1539/path-planning-benchmark/pull/16) の計測）。変更は PRM や RRT\* のために残し、RRT の調査は [#15](https://github.com/saki-nya1539/path-planning-benchmark/issues/15) に移しました。
- **テストが誤りを検出できるかを確かめる**: わざと誤った実装に差し替えて、テストで不一致が出ることを確認しました（[PR #16](https://github.com/saki-nya1539/path-planning-benchmark/pull/16)）。RRT\* の再配線が実際に起き、保存したコストがすべて正しいままであることも確認しました（[PR #17](https://github.com/saki-nya1539/path-planning-benchmark/pull/17)）。
- **不利な結果も隠さない**: PRM は既定値では狭い通路で失敗しましたが、既定値を調整して隠さず、成功率として記録しました（[PR #19](https://github.com/saki-nya1539/path-planning-benchmark/pull/19)）。
- **公平な比較の設計**: 地図は固定してプランナーの seed だけを変え（[PR #20](https://github.com/saki-nya1539/path-planning-benchmark/pull/20)）、shortcut はサンプリング系だけでなく A\* にもかけました（[PR #21](https://github.com/saki-nya1539/path-planning-benchmark/pull/21)）。
- **計測の信頼性**: ベンチマークを3回実行し、検査の基準を決めて公開する回を選びました（[PR #22](https://github.com/saki-nya1539/path-planning-benchmark/pull/22)）。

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

# README の結果の表
python -m pathbench.report --update README.md README_ja.md
```

## アプリ
Streamlit で、地図とプランナーを選んでその場で経路を比べたり、[docs/results/summary.csv](docs/results/summary.csv) の計測結果を地図ごとに見たりできます。

```bash
pip install -e ".[plot,app]"
streamlit run app.py          # ブラウザで http://localhost:8501 が開く
```

- **Planner playground**: サイドバーで地図（標準の地図4つ、または障害物率と seed を指定した `random`）、プランナー（複数可）、seed、パラメータ（Parameters）を選び、**Run** を押すと経路の重ね描きと指標の表が出ます。押すまでは計算しません。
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
    smoothed.py     # <name>+shortcut のラッパー
  metrics.py        # 経路長・滑らかさ
  smoothing.py      # shortcut smoothing
  scenarios.py      # 比較用の標準地図
  benchmark.py      # 全プランナー × 全地図を実行
  plot.py           # 経路の重ね描き・指標の棒グラフ
  report.py         # README の結果の表
app.py              # Streamlit アプリ
requirements.txt    # アプリの実行に必要なもの（.[plot,app] を入れる）
docs/results/       # 30試行の結果（summary.csv、raw.csv）と計測の条件
docs/images/        # 図とアプリのスクリーンショット
tests/
  test_planner_contract.py   # 全プランナー共通のテスト
README.md, README_ja.md   # README（英語版・日本語版）
```

## 開発の流れ
Issue → ブランチ → PR → CI → マージ。詳しくは [CONTRIBUTING.md](CONTRIBUTING.md)。
