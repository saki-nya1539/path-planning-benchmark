#!/usr/bin/env bash
# Create the initial labels and issues on GitHub with the gh CLI.
# Usage (from the repository root, after `gh auth login`):
#   bash scripts/create_issues.sh
set -euo pipefail

gh label create algorithm   --color 1d76db --description "経路計画アルゴリズムの実装" --force
gh label create benchmark   --color 5319e7 --description "計測・比較・集計"           --force
gh label create viz         --color fbca04 --description "可視化・アプリ"             --force
gh label create docs        --color 0e8a16 --description "ドキュメント"               --force
gh label create "good first issue" --color 7057ff --force

issue () {  # issue "title" "labels" "body"
  gh issue create --title "$1" --label "$2" --body "$3"
}

issue "A* プランナーを実装する" "enhancement,algorithm" "$(cat <<'EOF'
## やること
`src/pathbench/planners/astar.py` に A* を実装し、レジストリに登録する。

- 8近傍移動（`GridMap.neighbors` を使う。角のすり抜けは禁止済み）
- ヒューリスティックはオクタイル距離
- `expanded` にはオープンリストから取り出したノード数を入れる

## 完了条件
- [ ] `tests/test_planner_contract.py` が全シナリオで通る
- [ ] 最短距離が正しいことを確かめる個別テストを追加
- [ ] CI が green
EOF
)"

issue "Dijkstra プランナーを実装する" "enhancement,algorithm,good first issue" "$(cat <<'EOF'
## やること
`planners/dijkstra.py` に Dijkstra 法を実装する（A* のヒューリスティックを 0 にしたものと同じ結果になる）。

## 完了条件
- [ ] 契約テストが通る
- [ ] 経路長が A* と一致することをテストで確認
- [ ] `expanded` が A* 以上になることをテストで確認（ヒューリスティックの効果）
EOF
)"

issue "RRT プランナーを実装する" "enhancement,algorithm" "$(cat <<'EOF'
## やること
`planners/rrt.py` に RRT を実装する。

- 連続座標で動作。サンプリングは `GridMap.sample_free`、衝突判定は `GridMap.segment_free`
- パラメータ: `step_size`, `goal_sample_rate`, `max_iter`, `seed`
- 到達不能なら `max_iter` で打ち切り `success=False`

## 完了条件
- [ ] 契約テストが通る（seed 固定で再現性あり）
- [ ] 同じ seed なら同じ経路になるテスト
EOF
)"

issue "RRT* プランナーを実装する" "enhancement,algorithm" "$(cat <<'EOF'
## やること
`planners/rrt_star.py` に RRT* を実装する（RRT の実装を再利用できる構造にする）。

- 近傍半径内での親の付け替え（choose parent）と再配線（rewire）

## 完了条件
- [ ] 契約テストが通る
- [ ] 同じ seed・同じ反復回数で、経路長が RRT 以下になることを確認
EOF
)"

issue "PRM プランナーを実装する" "enhancement,algorithm" "$(cat <<'EOF'
## やること
`planners/prm.py` に PRM（Probabilistic Roadmap）を実装する。

- サンプル数 `n_samples`、接続半径 or k近傍
- ロードマップ上の探索は Dijkstra / A*

## 完了条件
- [ ] 契約テストが通る
EOF
)"

issue "ベンチマークを複数 seed で回して平均・標準偏差を出す" "enhancement,benchmark" "$(cat <<'EOF'
## やること
サンプリング系はばらつきがあるので、`benchmark.run` に試行回数を指定できるようにし、
成功率・経路長・計算時間の平均と標準偏差を集計する。

## 完了条件
- [ ] `python -m pathbench.benchmark --trials 20` で集計表が出る
- [ ] 集計関数のテスト
EOF
)"

issue "結果を可視化する（経路の重ね描き・指標の棒グラフ）" "enhancement,viz" "$(cat <<'EOF'
## やること
matplotlib で
- 各シナリオ上に全プランナーの経路を重ねて描く
- 経路長・計算時間・滑らかさを棒グラフで比較
を `docs/images/` に PNG 出力するスクリプトを作る。
EOF
)"

issue "Streamlit で比較アプリを作る" "enhancement,viz" "$(cat <<'EOF'
## やること
`app.py` に Streamlit アプリを作る。
- 地図（シナリオ / ランダム生成）とアルゴリズムを選択
- 経路を重ねて表示し、指標を表で比較
- Streamlit Community Cloud にデプロイして README にリンク
EOF
)"

issue "README にベンチマーク結果と考察を載せる" "docs" "$(cat <<'EOF'
## やること
全アルゴリズムが揃った段階で、結果表・画像・考察（どの場面でどの手法が向くか）を README に追記する。
EOF
)"

echo "done."
