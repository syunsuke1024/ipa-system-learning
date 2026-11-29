# IPA システム領域：問題集・成績スキーマ v1

## 新規の問題集JSON

最上位オブジェクトは、`bank_version`（**全問題集で新規の識別子**）、`questions`（1〜500問）を持ちます。`display_name`、`source_notice`、`audit_status` は任意です。

各 `questions[]` に以下の項目が必要です。

| 項目 | 形式・意味 |
|---|---|
| `question_id` | 問題ID。1問題集内で一意。再利用・無断の変更は禁止 |
| `question_version` | 問題版（例 `1.0.0`） |
| `section` | `A1`、`A2`、`B` のいずれか |
| `major` / `minor` | 大分類・小分類 |
| `difficulty` | 基礎・標準・応用など |
| `stem` | 問題文 |
| `case` | 任意の業務事例本文 |
| `options` | 4選択肢の文字列配列 |
| `answer` | `A`、`B`、`C`、`D` のどれか |
| `why` | 正答根拠の固有解説 |
| `optionNotes` | 4選択肢の個別評価（4要素の文字列配列） |
| `depth` | 技術的背景の固有解説 |
| `application` | 実務応用・障害・判断の固有解説 |

実際の完成した例は `catalog/2026-11-22-quality15.json` を参照してください。

問題集を同じ `bank_version` で上書きすると履歴の対応が崩れるため、内容変更は**別の `bank_version`** として登録します。アプリは既存版と異なる内容を受け付けません。

## 公開カタログJSON

`catalog/manifest.json` に `schema_version: "ipa-study-catalog-manifest-v1"` と `banks: [{"file": "catalog/<file>.json", "bank_version": "...", "audit_status": "..."}]` を指定します。ファイルパスはリポジトリルート相対です。公開カタログはHTTP/HTTPS配信時に読まれ、ローカルfile起動では自動読込しません。

## 成績JSON

エクスポートの `schema_version` は `ipa-unified-study-1`。`banks`、`records`、`attempts`、`schedule` などが入ります。

`records[]` は次の情報を1問単位で持ちます。

`record_id`, `attempt_id`, `bank_version`, `question_id`, `question_version`, `section`, `major`, `minor`, `difficulty`, `answer`, `correct`, `unknown`, `mode`, `is_first_seen`, `answered_at`, `submitted_at`, `answer_date`, `elapsed_seconds`

- `answer` の `?` は「わからない」であり、`unknown:true,correct:false` です。
- `is_first_seen` は同じ問題集・問題ID・問題版の初回解答ならtrueです。
- `attempts[]` は科目別のセット提出結果を表します。
- 同じ `record_id` の重複は除外します。成績本文が異なる場合は取込みを拒否します。
- 同じ問題集の答案や正答をHTML側から参照できるため、公開問題集の正答は技術的には閲覧可能です。UIには採点前表示しません。
- 学習記録には個人の学習履歴が含まれます。公開GitHubリポジトリへ記録JSONをアップロードしないでください。

## 旧データとの互換性

- `ipa-study-records-1`：旧15問アプリの成績バックアップ。`records` と `attempts` を維持し、既存の重複を除外。
- `ipa-pds-95-revised-v2`：旧95問v2の`state`ラッパーを含むJSON。採点済みセットを旧メタデータに照らして成績に変換。問題集そのものは自動で演習登録しません。
- 記録元が別オリジン／端末の場合は、ユーザーがJSONをエクスポートして新アプリへインポートする必要があります。


## Google Sheetsクラウド成績ログ v1

Googleユーザーがブラウザから初回接続時に作成する非公開の台帳（他の全Google Sheetsへのアクセスではなく `drive.file` OAuth）。

- `Config!A1:B1` = `schema_version` / `ipa-study-cloud-log-v1`。異なる台帳への誤書込みを防ぐ。
- `LearningLog!A1:T1` = `kind,id,attempt_id,bank_version,question_id,question_version,section,major,minor,difficulty,answer,correct,unknown,mode,is_first_seen,answered_at,submitted_at,answer_date,elapsed_seconds,payload_json`。
- `kind=RECORD`：各問題別の変更不能な記録を1行で保存。末尾 `payload_json` は成績JSONと同一の完全レコード。
- `kind=ATTEMPT`：科目別セット採点履歴を1行で保存。末尾JSONに`total`/`correct`/`unknown`等が入る。
- Google Sheets API `values.append` / `RAW` / `INSERT_ROWS` で未同期行のみ追記。同期時には全件を再取得しID重複を除外。重複IDの不整合を検出したら同期中断。
- ローカル `localStorage` のキー `ipa-system-unified-study-v1` は維持。Client IDとSheet IDは別の設定キーに保存し、アクセストークンは永続化しない。
- Google Sheetsの共有権限は所有者の設定に従う。Google認証に成功しても閲覧権限が無いシートへは同期しない。

備考：複数端末で同時に同じ記録IDを送った場合、クラウド台帳に重複行が発生する可能性がある（読込み時に同一内容を重複排除）。同一IDの内容が異なればエラーとする。

## 通常学習の分割採点（追加仕様）

- 95問の学習モードは `studyPages[bank_version + '::' + section]` の0始まりの現在セット番号をローカルに記録する。旧保存データに存在しない場合は第1セットから始める。
- `attempts[]` は科目別の採点記録のまま維持し、95問の分割採点時に任意フィールド `study_block_index`（0始まり）と `study_block_count`（科目全体のセット数）を付加する。`records[]` にも任意で `study_block_index` を付加する。既存必須項目・同一性判定・Google Sheetsの列順は変更しない。
- A-1は10問×6、A-2は8・8・7、Bは4問×3の計12セット。1セットごとに採点し、12件のATTEMPTと95件のRECORDを追記する。再演習では当該セットのみ新しいIDで追記する。
- 本番模試（`mode=mock`）の採点仕様には影響を与えない。旧方式の一括採点履歴も保持し、分割セットの採点済み状態には自動割当しない。

## 95問専用への画面整理

- 公開カタログは95問セットに限定。旧15問の原本・監査はGitHub上に保持し、公開アプリからの選択・受験・成績参照を停止する。
- ブラウザの既存データは95問セットの `bank_version` を持つ問題別記録と採点セットのみ残す。保存キー `ipa-system-unified-study-v1` と `ipa-study-cloud-log-v1` は変更しない。
- クラウド同期は95問セットの記録のみ照合する。過去15問記録を再追加しない。既存Google Sheetsの行削除はアプリ外でデータ照合してから行う。
- ダッシュボードは95問セット別に1セットの得点を示し、複数セットの通算正答率を表示しない。

## 95問公開前の必須分割契約

- 公開カタログの全問題集はA-1=60、A-2=23、B=12の95問固定。学習モードは6+3+3の計12採点セット（10×6、8+8+7、4×3）。
- 本番模試は同じ単位でページを表示するが、`mode=mock` の成績保存は最終提出時の95問題別記録＋3科目別採点セットのまま維持する。模試のページ移動は答案 `mockSessions[bank_version].pageByPhase` に保存し、途中採点は行わない。旧保存データでこのフィールドが欠ける場合は各段階の第1ページから再開する。
- `tools/verify_catalog.py` の95問構成ゲートと `tests/test_all_public_banks_pagination.py` の全公開問題集のUI動作確認を両方通してから公開する。

## 講義復習管理（ReviewLog v1）

非公開の同じGoogle Sheetsに任意のタブ ReviewLog を置く。A1:I1 は `review_id,bank_version,question_id,question_version,reviewed_at,status,assessment,topics,remaining`。全列文字列、日時はタイムゾーン付きISO 8601、status は in_progress / completed。講義担当者が新規IDで追記する。ブラウザは読み取り専用で、既存台帳にタブがない場合は従来同期を継続する。新規台帳にはヘッダを作成する。localStorage とバックアップの任意 reviews 配列に保持し、同一ID同一内容を重複排除、内容不一致を拒否する。問題集・ID・版の完全一致で過去誤答と対応付け、講義完了後の最新回答が誤答なら再復習、翌日以降（日本時間）の正答なら定着確認済み。それ以外は講義完了のまま。講義記録は得点に含めない。個人の講義記録は公開リポジトリに入れない。

講義の記録時刻と再演習の提出時刻は日本時間の暦日で比較する。再演習ボタンは既存の科目・分割セットを開くものであり、問題単独の新規採点方式を導入しない。既存セットの再演習ボタンから開始する。ブラウザからReviewLogへ書き込むことはなく、講義開始・完了は講義担当のチャットが台帳を確認して追記する。同期済みの講義履歴はバックアップにも含む。
