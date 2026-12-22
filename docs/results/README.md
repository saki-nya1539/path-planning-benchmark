# ベンチマーク結果

| ファイル | 内容 |
|---|---|
| `summary.csv` | プランナー × シナリオごとの集計（成功率、経路長・turning_rad の平均と標準偏差、time_ms の平均・標準偏差・中央値、expanded の平均） |
| `raw.csv` | 1回の試行ごとの生の結果（`trial`、`seed`、`build_ms` / `query_ms` / `smooth_ms` を含む） |

`docs/images/` の棒グラフは `summary.csv` から作っています（`python -m pathbench.plot`）。

## 作成条件

| 項目 | 値 |
|---|---|
| 作成日 | 2026-12-22 |
| コマンド | `python -m pathbench.benchmark --trials 30 --summary-csv docs/results/summary.csv --csv docs/results/raw.csv` |
| 試行回数 | 30（乱数を使うプランナーは seed 0〜29。A* / Dijkstra も同じ回数実行） |
| プランナー | astar, astar+shortcut, dijkstra, prm, prm+shortcut, rrt, rrt+shortcut, rrt_star, rrt_star+shortcut（すべて既定のパラメータ） |
| Python | 3.14.0（numpy 2.5.5） |
| OS | Windows 11 |
| CPU | 13th Gen Intel Core i5-1335U（10コア / 12スレッド） |
| 実行方法 | 他の処理と並行させず1プロセスで実行（所要 129 秒） |

### 計測のやり直しについて
同じコマンドを3回実行し、3回目の結果を採用しました。1回目と2回目は、計測中にバックグラウンドの処理で PC が一時的に遅くなり、一部のプランナーの時間だけが大きくなっていました。

- 1回目: rrt_star+shortcut の corridors の試行 7〜23 だけ、1回の反復あたりの時間が約2.5倍になった
- 2回目: astar / astar+shortcut の時間が、ほかの回の約2倍になった

3回目は次の2つの検査をどちらも満たしました。

- 平滑化なし・ありの組で、time_ms の中央値の差が smooth_ms とほぼ一致する
- どの行も、ほかの2回の両方から 30% 以上外れていない

時間以外の列（success、length、turning_rad、expanded）は、3回とも完全に同じでした。

経路長・成功率・expanded は seed が同じなら環境によらず同じ値になります。
time_ms（と build_ms / query_ms / smooth_ms）は PC の状態で変わるので、比べるときは同じ条件で測った値どうしで比べてください。
