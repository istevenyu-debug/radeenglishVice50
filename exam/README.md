# 61–70 正式小考

與練習站分開部署。從本目錄執行以下指令，Python 3、Node.js 24、OpenSSL 及 Python Playwright Chromium 用於測試。測試只使用 localhost 的記憶體 SQLite，請使用獨立測試碼。

```sh
tmp=$(mktemp -d)
openssl rand -hex 24 > "$tmp/token"
python build.py "$tmp/token" "$tmp/site.zip"
cp test.py local.mjs "$tmp/"
cd "$tmp"
python -m zipfile -e site.zip .
mv _worker.js _worker.mjs
openssl req -x509 -newkey rsa:2048 -nodes -keyout local.key -out local.crt -subj /CN=localhost -days 1
node local.mjs &
pid=$!
python test.py token
kill "$pid"
```

正式建置時，將第一個參數設成外部私密檔案的路徑，檔案只含至少 24 字元的高強度隨機教師專用碼，限英數、底線與連字號。僅雜湊進入 Worker。將第二個參數指定的 ZIP 上傳 Cloudflare Pages，正式環境的 DB 綁定 D1。教師登入頁位於 /teacher。換碼須重新建置及部署。不可提交專用碼或正式資料。

此卷使用固定的 20 格順序，收件後請勿改變題目、答案或順序。另開新卷應使用新的資料表或獨立資料庫。班級與座號僅用來識別繳交紀錄，無法驗證學生本人。
