<script setup lang="ts">
import LogoMark from '../components/LogoMark.vue'
</script>

<template>
  <article class="mx-auto mt-[6vh] max-w-[36rem] leading-relaxed">
    <LogoMark :size="40" />
    <h1 class="mt-4 font-serif text-2xl font-bold md:text-3xl">隱私權政策</h1>
    <p class="mt-1 text-sm text-muted">Daily（每日新聞與動畫更新）｜最後更新：2026 年 12 月 22 日</p>

    <p class="mt-6">
      Daily 是私人使用的網站，只有管理者加入允許名單的 Google 帳號可以登入。這份說明列出網站會存哪些資料、怎麼使用。
    </p>

    <h2 class="mt-8 font-serif text-lg font-semibold">會存的資料</h2>
    <ul class="mt-2 list-disc space-y-1.5 pl-5">
      <li>Google 帳號的 email、名稱和頭像網址（登入時由 Google 提供，只要求 <code>openid</code>、<code>email</code>、<code>profile</code>）</li>
      <li>登入狀態：瀏覽器裡的一個 session cookie，90 天沒使用就失效</li>
      <li>你在網站上的操作：追蹤的動畫和 ACG 項目、評分、email 訂閱設定</li>
      <li>回報問題：內容會連同你的 email、所在頁面和瀏覽器版本寄給管理者；資料庫只記錄送出的時間，用來限制每天的次數</li>
      <li>安全紀錄：登入失敗或異常請求時，會記下嘗試登入的 email 和來源 IP，用來通知管理者</li>
    </ul>
    <p class="mt-3">網站不會取得你的 Google 密碼，也不會讀取你的 Gmail、雲端硬碟或其他 Google 資料。</p>

    <h2 class="mt-8 font-serif text-lg font-semibold">用途</h2>
    <ul class="mt-2 list-disc space-y-1.5 pl-5">
      <li>確認你是允許名單上的使用者</li>
      <li>保存你的追蹤清單和評分，讓你在不同裝置上看到同樣的內容</li>
      <li>你訂閱後，寄送每日新聞摘要和追番提醒到你的 email</li>
    </ul>

    <h2 class="mt-8 font-serif text-lg font-semibold">分享與保存</h2>
    <p class="mt-2">
      資料不會出售、不會用於廣告，也不會提供給其他人。網站架設在 Vercel，資料庫使用 Neon，通知信透過 Gmail 寄出；這些服務只負責存放和傳送資料。
    </p>

    <h2 class="mt-8 font-serif text-lg font-semibold">刪除資料</h2>
    <p class="mt-2">
      可以隨時在新聞、動畫或 ACG 頁取消訂閱。想刪除帳號，點右上角的頭像，在「刪除帳號」輸入「刪除」確認，帳號、追蹤、評分、訂閱和登入紀錄會立即從資料庫永久刪除，也會從允許名單移除。已經寄給管理者的回報信不會自動刪除，需要的話可以請管理者刪除。你也可以到 Google 帳戶的「第三方應用程式和服務」移除 Daily 的存取權。
    </p>

    <p class="mt-10 text-sm">
      <RouterLink to="/login" class="text-accent underline-offset-4 hover:underline">回到登入頁</RouterLink>
    </p>
  </article>
</template>
