# 開発の進め方

このリポジトリは **Issue → ブランチ → PR → CI → マージ** の流れで開発します。
`main` には直接 push しません（GitHub のブランチ保護で禁止します）。

## 1. Issue を選ぶ / 作る
やることは必ず Issue にします。テンプレート（機能追加 / バグ報告）を使ってください。

## 2. ブランチを切る
ブランチ名は `種類/Issue番号-短い説明` にします。

| 種類 | 用途 | 例 |
|---|---|---|
| `feat` | 機能・アルゴリズム追加 | `feat/1-astar` |
| `fix` | バグ修正 | `fix/12-rrt-timeout` |
| `docs` | ドキュメント | `docs/9-readme-results` |
| `test` / `refactor` / `ci` | その他 | `ci/15-coverage` |

```bash
git switch main
git pull
git switch -c feat/1-astar
```

## 3. 実装してコミット
コミットメッセージは [Conventional Commits](https://www.conventionalcommits.org/ja/) 形式にします。

```
feat(astar): add A* planner with octile heuristic (#1)
test(astar): check optimal length on a known map
```

push する前にローカルで確認します。

```bash
ruff check . && ruff format --check .
pytest
```

図のテスト（`tests/test_plot.py`）は matplotlib がないと飛ばされます。図の処理を変えたときは、
`pip install -e ".[dev,plot]"` で matplotlib も入れてから `pytest` を実行してください。
オプション依存は `plot`（図）、`app`（アプリ）、`viz`（両方）の3つです。

## 4. PR を出す
```bash
git push -u origin feat/1-astar
gh pr create --fill        # または GitHub の画面から
```
PR 本文に `Closes #1` と書くと、マージ時に Issue が自動でクローズされます。

## 5. CI が green になったらマージ
- GitHub Actions が lint（ruff）とテスト（Python 3.10〜3.12）を実行します
- 全部 green になったら **Squash and merge**
- マージ後はブランチを削除し、ローカルを更新します

```bash
git switch main && git pull && git branch -d feat/1-astar
```

## 新しいプランナーの追加方法
1. `src/pathbench/planners/<name>.py` に `Planner` を継承したクラスを作る
2. `@register` を付け、`name = "<name>"` を設定する
3. `src/pathbench/planners/__init__.py` の末尾の import 群に `import pathbench.planners.<name>  # noqa: E402,F401` を追加する（ruff の並び順チェックがあるので、アルファベット順の位置に入れる。`ruff check --fix` で自動で並べ替えられる）

これだけで契約テスト（`tests/test_planner_contract.py`）とベンチマークの対象に自動で入ります。
