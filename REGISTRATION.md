# Appelio掲載申請と審査 / App submission and review

## 申請
[掲載申請](https://appelio.github.io/submit/)から、アプリ名、アプリ直リンク、トップページ、説明を申請。マニュアル・キーワードは任意。トップページとアプリURLが同じでもよい。GitHubアカウントが必要。掲載・閲覧は無料。

## 運営のチェック（申請者の自己申告とは独立）
- URL: 公開HTTPS、リンク先が存在し、別サイトへの不審な誘導がない。
- 実用性: 直リンクでブラウザ内の実機能を確認。宣伝のみ・ダウンロード専用・リンク集は不可。
- 掲載範囲: ゲーム・学習・技術・生活など、楽しめる・役立つWebアプリを中心に掲載。礼拝・宗教活動・布教を主目的とするアプリは掲載対象外。宗教への言及だけで除外せず、文化・歴史・学術・一般用途は対象。すべての宗教に同じ基準を適用し、危険性の判定とは区別する。
- 広告: 利用を妨げる全面広告・繰り返しポップアップ・広告だらけのページは不可。
- 危険性: まず [Google Safe Browsing のサイトステータス](https://transparencyreport.google.com/safe-browsing/search)等で全URLを確認。ブラウザ警告、不審なダウンロード、フィッシング、個人情報や権限の不自然な要求があれば拒否・保留。警告を無視しない。安全の完全保証はしない。
- その他: 権利侵害や詐欺、悪質な誘導、違法な内容などは不可。
- トップページ・マニュアルも内容と安全性の兆候を確認。確認不能なら保留。
- 重複・説明文の妥当性も確認。理由・確認日を記録。

## 登録データ
`registered-apps.json` の `apps` に次の形式で記録。pending/rejected は公開されない。approved は全項目 pass と日付・根拠がなければビルドで拒否。
```json
{
  "id": "sample",
  "status": "pending",
  "name": "Sample",
  "url": "https://example.org/app/",
  "homepage": "https://example.org/",
  "manual": "",
  "description": "ブラウザで使えるツール",
  "topics": ["tool"],
  "review": {
    "url_reachable": "pending",
    "browser_function": "pending",
    "not_promotion": "pending",
    "reputation_check": "pending",
    "advertising": "pending",
    "other_abuse": "pending",
    "links_checked": "pending",
    "date": "",
    "evidence": ""
  }
}
```
実確認後、各項目を pass / fail / pending に更新。全 pass のときのみ status=approved にする。懸念ありは rejected、判断不能は pending。
`blocked` 配列に `{"repo":"owner/repository","reason":"公開除外理由"}` または `{"url":"https://example.org/app/","reason":"公開除外理由"}` を追加すると、自動収集・手動登録を検索とSEOから除外する。機密情報は公開リポジトリに書かない。

## GitHub自動収集
既存のHTML・URL・アプリらしさの確認に、明らかな広告過多/強制遷移の兆候を検出する静的ヒューリスティックを追加。自動収集は実行やマルウェアスキャンを行わず、審査済みとは表示しない。報告・見直しにより掲載を止められる。外部申請URLは自動クローラーで取得・実行せず、人の審査で確認する。


宗教活動向けの自動除外は、用途に特化したトピックと説明中の具体的な礼拝支援機能が一致した場合に限定する。曖昧な場合は運営の個別判断とし、必要に応じて blocked に記録する。
