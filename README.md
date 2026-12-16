# Scratch 通知観測所

Scratch アカウント **Unnkodayo810** の通知を48時間自動計測するプロジェクトです。

## 機能
- GitHub Actions が約5分ごとに通知を確認（ブラウザを閉じても計測）
- 初回実行時点の通知を基準値として登録し、過去分を新着に混ぜない
- 48時間の新着通知累計と現在の未読数を記録
- 通知を送ったユーザーのランキング TOP 5
- iPad / スマートフォン対応ダッシュボード（index.html）

## 初回設定
1. GitHub の **Settings → Secrets and variables → Actions** を開く
2. **New repository secret** を押す
3. Name に `SCRATCH_X_TOKEN`、Secret に自分のScratchセッショントークンを設定
4. **Actions** タブで **Scratch Notification Tracker** を選び、**Run workflow** を1回実行

トークンはパスワードではありませんが、アカウントにアクセスできる重要な秘密情報です。絶対に公開したり、コードに直接書いたりしないでください。漏れた場合はScratchからログアウトしてセッションを更新してください。

## ダッシュボード公開
GitHub の **Settings → Pages** で、Build and deployment を **Deploy from a branch**、Branch を **main**、Folder を **/(root)** にして Save します。公開URLは通常 `https://ogkanera1-dotcom.github.io/Omyyy-pcccccccc/` です。

初回実行時に計測開始時刻が記録され、そこから48時間で終了します。スケジュール実行は終了後も起動しますが、計測済みデータは変更しません。
