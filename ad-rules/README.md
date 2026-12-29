# ad-rules
Safari用の広告ブロックのルールを、毎日作って配る所。

- 配る場所：このリポジトリのReleases「ad-rules」（`manifest.json`・`ads.json.z`・`track.json.z`）
- 作り方：`.github/workflows/ad-rules.yml`（毎日1回）。EasyList・EasyPrivacyに `japan.txt` を足し、Safariの部品で読めるかを確かめてから配る
- 日本のサイトの直しは `japan.txt` に1行足すだけ。手で今すぐ配るには、Actionsの「ad rules」を手動で実行する

## 出典と許諾
[EasyList・EasyPrivacy](https://easylist.to/)（The EasyList authors）を、[CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) のもとで使い、Safari用の形に変換しています。変換したルールと `japan.txt` も同じ許諾です。
