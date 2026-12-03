# Mejiro Engine 検収を実行する方法

現環境に Rust がなくても、GitHub Actions の Ubuntu で**実際のエンジンをコンパイルして検収**できます。
このZIP内には12月版エンジン、テスト入力、照合コード、練習HTMLを含めています。

1. GitHubで**プライベートリポジトリ**を新規作成します（公開する必要はありません）。
2. このZIPを解凍し、`.github` フォルダーを含めた内容をリポジトリのルートにコミットします。
3. GitHubの **Actions** → **Mejiro Engine full acceptance** → **Run workflow** を実行します。
4. 完了した実行の **Artifacts** にある `mejiro-acceptance-results` を取得します。
5. `acceptance_gates.csv` を確認し、全部 `PASS` の場合だけテストを通過したと判断します。失敗したら `results.csv` 等の不一致行を修正して再実行します。

**注意:** GitHub実行はまだ行っていません。GitHub Actionsの実行によって初めてRust本体の一致が確定します。現在のHTMLは暫定版であり、検証後にHTMLを修正して再検収する必要があります。

## 検収の対象
- 単打データ 257,740（コマンドを含む）
- コマンド/制御 52
- Session連続入力 14
- `cargo test --offline --features reverse`

## ブロッカーと設計上の注意
- `audit` は `State::with_vowel()` による状態指定を使用します。前打鍵からの実再現とは区別します。
- 14例は公式テストから抽出された部分集合であり、全種類の連続打鍵を網羅したという意味ではありません。
- Rust逆引きとHTMLの検索を全件比較する処理はこのワークフローに含まれていません。これは別の残作業です。
- 本ワークフローはまず元のRustコードと検収器を実行し、失敗時はレポートを保存します。失敗を無視して `PASS` と表示することはありません。
