# GYMLOG Development Guide

GYMLOG の開発・ビルド・リリースに関する情報です。アプリ利用者向けの説明は [README.md](README.md) を参照してください。

## 技術構成

GYMLOG は Capacitor を利用した Android アプリです。アプリ本体は `www/index.html` にあり、Android WebView 内でローカル実行されます。

- App ID: `com.wassanborn72.gymlog`
- App name: `GYMLOG`
- Current version: `1.3.0`
- Web directory: `www`
- Capacitor: 8.x
- Android プロジェクトはビルド時に生成

GitHub Pages、Service Worker、Web App Manifest などの PWA 用構成は使用していません。

## リポジトリ構成

```text
training-log/
├─ www/
│  └─ index.html
├─ assets/
│  └─ icon.svg
├─ capacitor.config.json
├─ package.json
├─ README.md
├─ DEVELOPMENT.md
└─ .github/
   └─ workflows/
      └─ android-apk.yml
```

## ローカル開発

Node.js が利用できる環境では、以下のコマンドで Android プロジェクトを生成・同期できます。

```bash
npm install
npx cap add android
npx cap sync android
npx cap open android
```

アプリ本体の変更は基本的に `www/` 以下で行います。

## データ保存

トレーニングデータは WebView の localStorage に保存しています。

内部ストレージキー `ironlog-v1` は旧名称から引き継いだデータ形式との互換性維持のため、そのまま使用しています。表示上のアプリ名は GYMLOG です。

バックアップは JSON 形式でエクスポート・インポートできます。

### 種目メモ・履歴・タイマー

- 種目共通メモは既存の `exercises[].notes` を使用します。記録画面と種目編集画面から編集でき、シートの高さなどを次回以降も参照できます。日付ごとのメモではなく、過去の履歴にメモのスナップショットは追加しません。
- 履歴画面は日付別と種目別を切り替えられます。種目別では `exerciseId` で記録をまとめ、名称変更後も同じ種目の履歴を表示します。ID のない古い記録は保存された種目名でまとめます。履歴データ自体は変更しません。
- レストタイマーは全画面で下部ナビゲーションの上に固定表示します。時間設定は開閉式で、`ResizeObserver` により表示の高さに合わせてコンテンツ下部の余白とトースト位置を調整します。Android の safe area を含めて配置します。
- `drafts` のない旧バックアップを復元した場合は空の下書きを補完します。保存キー、App ID、バックアップのバージョンは維持します。

変更時は既存データの読み込み、メモ保存後の再読み込み、名称変更前の種目別履歴、タイマーの開始・一時停止・設定、旧バックアップの復元を確認してください。画面幅 320 / 360 / 412px と safe area のある表示で、タイマー・ナビゲーション・最下部の操作が重ならないことも確認します。Android 実機と署名済み APK / AAB の確認はリリース前に別途必要です。

上記のブラウザ確認は、Python の Playwright と `/usr/bin/chromium` がある環境で、リポジトリのルートから `python tests/check_ui.py` を実行できます。Android WebView の実機確認を代替するものではありません。

## Android リリース

GitHub Actions の **Build Android Release** を手動実行すると、署名済み APK / AAB を生成します。

現在の出力ファイル:

- `GYMLOG-v1.3.0.apk`: Android 端末への直接インストール用
- `GYMLOG-v1.3.0.aab`: Google Play 配布用

ビルド完了後、Actions artifact に保存するとともに GitHub Release に公開します。

## 署名

リリースビルドには以下の GitHub Actions Repository Secrets が必要です。

```text
GYMLOG_KEYSTORE_BASE64
GYMLOG_KEYSTORE_PASSWORD
GYMLOG_KEY_ALIAS
GYMLOG_KEY_PASSWORD
```

署名用 `.jks`、Base64 化した鍵、パスワードなどの秘密情報はリポジトリへコミットしないでください。

同じ App ID のアプリを将来アップデートするには同じ署名鍵が必要です。キーストアと認証情報は、GitHub とは別の安全な場所にもバックアップしてください。

## GitHub Actions

ワークフロー:

```text
.github/workflows/android-apk.yml
```

**Build Android Release** は次の処理を行います。

1. Node.js / Java 環境を準備
2. Capacitor Android プロジェクトを生成
3. Android アイコンを生成
4. Web アプリを同期
5. Repository Secrets から署名鍵を復元
6. versionCode / versionName と release signing を設定
7. APK / AAB を release build
8. Actions artifact を保存
9. GitHub Release に APK / AAB を公開

## バージョン更新時

新しいバージョンをリリースする際は、少なくとも Android の `versionCode`、`versionName`、生成ファイル名、GitHub Release のタグ・タイトル、および README のバージョン表記を更新してください。

現在はこれらの一部をワークフロー内で指定しています。


## v1.1.0 のリリース確認

versionCode は 2、versionName は 1.1.0 です。package.json、README、生成ファイル名、Release タグ／タイトルを揃えています。README は利用者向けに限定し、技術構成・署名・検証はこの文書で管理します。main 反映後に `gh workflow run android-apk.yml --ref main` を実行します。公開前に APK の App ID・バージョン・署名、AAB の署名、両方に含まれる HTML を検証し、v1.0.0 と署名証明書を比較します。公開後はタグのコミット、添付ファイル、README のリンクを確認します。実機での更新・キーボード・システムナビゲーションの確認は別途必要です。

## メニュー構造と前回コピー（v1.2.0）

- 新規メニューの `templates[].exercises` は `exerciseId`・`name`・`part` のみを保存し、セット数・重量・単位・回数・一時的なエントリIDを含めません。呼び出し時は新しいIDと空の3セット（kg）を生成します。旧メニューの `sets` は呼び出し時に無視し、旧履歴や旧メニューを破壊的に書き換えません。
- 既存の `drafts[date]` の配列形式を維持し、追加フィールド `draftTemplates[date]` に使用中のメニュー `{id,name}` または `null` を保存します。日付切り替え・再起動・JSONバックアップでメニューの文脈を維持します。
- メニュー使用時の履歴に `templateId` と `templateName` を追加します。「前回の重量・回数」は、対象日より前で同じ `templateId` の直近の履歴を選び、その中の種目をコピーします。直近のメニュー記録に種目がなければ、さらに古い記録や別メニューへフォールバックしません。
- 種目は `exerciseId` で照合し、IDがない旧記録のみ名称で照合します。メニュー名が同じでもIDが違うメニューは別として扱います。旧履歴にメニュー関連付けを推測で追加しません。
- メニュー未使用時は種目ごとの前回記録を使います。重複していた `data-copy-ex` ボタンは削除し、`data-copy-prev` に一本化しました。「前回メニュー」による記録全体のコピーでは、コピー元にメニュー情報がある場合は引き継ぎます。
- 文字の基本サイズを14pxに調整し、操作ボタンは最小高さ44pxを維持します。セット入力は重量・単位・回数を独立したグリッド列にし、単位欄に64pxを確保しました。ボタンのラベルは分割せず、ボタンのまとまりを必要に応じて折り返します。safe area・固定タイマー・下部ナビゲーションの余白を維持します。
- 数値／単位の入力変更では保存のみ行います。フォーカスを外す際の再描画で入力イベントが再入するのを避け、セット追加・コピー等の構造変更時に描画します。

検証: `python tests/check_ui.py` と `python tests/check_templates.py`。後者はメニューごとのコピー、同名メニュー、旧メニュー、旧履歴、下書きの日付切り替え、JSON書き出し・復元、320／360／412px の単位欄とボタン、保存ボタンと固定タイマーの配置を確認します。

v1.2.0 のリリースは `versionCode 3`、`versionName 1.2.0`。ワークフロー内の出力名・Releaseタグ・タイトルとREADMEを同じバージョンに揃え、v1.1.0との署名証明書の一致も公開前に検証します。


## v1.3.0：複数メニュー・セット入力

- 種目エントリに `templateId` / `templateName` を保持し、同日・複数メニューの所属を区別します。履歴には `templates: [{id,name}]` と従来どおり `exercises` を保存します。1メニューだけの場合は旧形式の `templateId` / `templateName` も残します。
- `drafts[date]` は配列のまま維持し、`draftMenus[date]` にメニュー一覧を保存します。新フィールドのない旧下書きは `draftTemplates[date]` から所属を読み取ります。`draftMenus` が既にある場合、メニューのない手動追加種目には所属を付けません。旧履歴は読み取り時に旧トップレベルのメニュー情報を参照し、破壊的に移行しません。
- 同一メニューIDは重複して追加しません。同じ種目が別メニューに含まれる場合は独立したエントリを保持し、コピー元は所属メニューIDと種目IDで照合します。メニュー内の同じ種目の重複は出現順でも照合します。前回のメニュー記録にない種目をさらに古い記録から補いません。
- 日付別の単位指定を `draftUnits[date]` に種目ID（ない旧種目は名称）で保存します。明示的な変更時に同日の同種目すべてへ適用し、追加セット・追加メニュー・前回コピーにも指定済み単位を優先します。前回値を初めてコピーする場合はコピー元の単位を採用します。数値は換算しません。過去の保存済み履歴は編集対象日を保存し直さない限り変更しません。
- 上のセットからのコピーは `weight` または `reps` のみ変更し、空欄・0もそのままコピーします。
- 数値入力のDOM順に連番tabIndexを設定し、Enter／Tabを重量→回数→次の重量へ進めます。Shift+Tabは逆順です。各入力に `enterkeyhint` を指定し、最終欄ではdoneを使います。単位・メモなどは数値入力の後のキーボード順にも残し、タップ操作も維持します。実機IMEのNext動作は別途確認が必要です。
- 入力はinputイベントで直ちに下書き保存し、フォーカス移動時に文字を失わないようにしています。App ID、ironlog-v1、JSONバックアップversion 1、署名方式は維持します。

`python tests/check_multi_menus.py` を追加しました。従来の2本と合わせて、ActionsのverifyジョブでPlaywright / Chromiumを使い、複数メニューの追加・履歴・前回値、上の行コピー、入力順、単位変更・再起動・日付分離、旧データ、バックアップ、狭い画面の表示を確認します。環境にchromiumがない場合はPlaywright同梱ブラウザを使います。

### ビルド・公開

v1.3.0はversionCode 4、versionName 1.3.0です。PR時はverifyのみ実行します。mainのpackage.json変更時はverify成功後に既存のRepository Secretsを使ったreleaseジョブを実行し、v1.2.0と署名が一致することを確認してAPK/AABを公開します。従来のworkflow_dispatchもmainで使用できます。新規ブラウザテストが成功するまで署名・公開処理は開始しません。
