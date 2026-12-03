# メジロ式練習サイト：Rustエンジンとの最終検収 v2

## 今回の改善（前回パッケージとの差）

以前の検査器は `translate(stroke, state, false)` のみ呼び出していたため、**コマンド辞書を無効にした状態**で評価していました。RustのAPI仕様では `false` はPloverの上位コマンド辞書の下にある手続き型辞書の比較用です。実際の入力経路の検査には不十分でした。

新版では、同じ状態で **`include_commands=true`（実行時相当）と `false`（手続き型辞書）を両方評価**して記録します。操作キーを文字列との一致として誤判定しません。

元データ257,930件のうち、**同一ストローク・母音状態・正解の重複190件**は実行回数から除き、**257,740件**で検査します。元データは `data/inputs.tsv` としてそのまま保持。HTMLの問題自体を削ったわけではありません。

## 実行（Windows / Rust 1.88+）

フォルダ内でPowerShellを起動し、次を実行してください。

```powershell
./run_audit.ps1
```

PowerShellスクリプトの制限がある場合は、次を個別に実行できます。

```powershell
py -3 tools/preflight.py
cargo test --offline --features reverse
cargo run --offline --release --bin audit -- data/inputs_unique.tsv reports/results.csv
py -3 tools/summarize_audit.py reports/results.csv
```

Rust標準ライブラリのみ。Pythonは事前検査と集計に使用。`--features reverse` では逆引きの単体テストも実施します。Rustテストが通らなければ、照合結果を完成判定に使わないでください。

## 判定区分

| status | 意味 | 次の扱い |
| --- | --- | --- |
| MATCH_BOTH | 通常の辞書・手続き辞書とも期待文字列に一致 | 合格候補 |
| MATCH_RUNTIME_ONLY | 実行時の辞書のみ一致 | 合格候補。違いを記録 |
| MATCH_PROCEDURAL_ONLY | 手続き辞書のみ一致 | 要確認。実際には先に別規則が選ばれる |
| RUNTIME_KEY_OR_CONTROL | キー操作または操作リクエスト | 文字列だけでは正否を判定できない |
| MISMATCH | 双方の読みが不一致 | 修正が必要 |
| BOTH_ERROR | 両経路とも変換に失敗 | 入力またはRustソースの調査 |
| STATE_ERROR / INPUT_ERROR | 状態や入力が無効 | 検査設定を修正 |

`reports/results.csv` は全結果、`reports/summary.csv` はカテゴリ別集計、`reports/needs_review.csv` は判定別の先頭20例です。後者は**全件の不一致表ではない**ため、全件には results.csv を使います。

## この検査で合格を宣言できないもの

- 直前入力の文法状態による助詞や後置書き換え。`State::with_vowel()` は母音だけを指定し、Sessionの履歴は持ちません。
- 複数ストロークによる文章や `Session` の後置書き換え。
- ユーザーが独自に登録した辞書の上書き。
- 操作キーを含む行（テキストではなくKey/Requestを確認すること）。
- 動的な逆引き候補の網羅性。これは別に `reverse::lookup()` を使用する必要があります。

これらは単打検収の合格とは別の検収項目です。

**このパッケージはテストを自動で実行するコードと入力を用意したものです。ChatGPT実行環境ではRust/Cargoが見つからないため、Rust本体による照合はまだ走らせていません。**


## v3: Session/Postfixと合否ゲートを追加

- `data/postfix_official.tsv`：最新版ソースの `tests/postfix.rs` に記載された公式期待出力14件。
- `src/bin/audit_session.rs`：`Session::process` → `acknowledge` → erase/insert の順に処理し、**最終文字列**を照合します。
- `reports/session_results.csv`：公式例の全件照合結果。
- `tools/acceptance_gate.py`：単打 **257,740条件** と連続入力 **14件** の行数・不一致・操作系の保留を含めて合否判定します。Rust未実行なら合格とは表示しません。

### Rust未実行の制限

本パッケージのRustコードはコンパイラ未導入環境では検査できません。単打と14件のセッション検査が合格しても、動的逆引きの網羅性、より広い文脈状態、HTML画面操作は別の検収項目です。

## v4: 文字列とキー操作の検収を分離

前版では257,740条件すべてを文字列一致として合格させようとしていましたが、52件はコマンドカテゴリであり、Rustではキー操作／制御要求を返します。正しい実装も不合格になり得るため修正しました。

- `data/reserved_expected.tsv`: `rules.rs` の `command()` 50件と `control()` 2件の期待値（文字列、`Request`、`Key`）をソースから抽出。HTMLの表示ラベルも追跡。
- `src/bin/audit_commands.rs`: Rust実行時の `Translation` をテキスト・`Request`・キー操作で照合。
- `tools/acceptance_gate.py`: 単打文字列257,688件、予約操作52件、Session14件を別々に判定。
- `run_audit.ps1`: コマンド照合を追加。

**検査器の実行が未完了なら「合格」と判断しません。** rustc/Cargoは本環境に存在せず、取得先のDNS解決も失敗しました。v4のRustコンパイル・実行は未確認です。
