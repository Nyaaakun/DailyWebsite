<script setup lang="ts">
import AccountSheet from '../components/AccountSheet.vue'
import Icon from '../components/Icon.vue'
import { user } from '../composables/useAuth'

const shield = 'M12 3 4 6v6c0 4.5 3.4 8.2 8 9 4.6-.8 8-4.5 8-9V6l-8-3Z'
const ICONS = {
  stored: 'M4 6c0-1.7 3.6-3 8-3s8 1.3 8 3-3.6 3-8 3-8-1.3-8-3Zm0 0v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3',
  use: 'M5 12.5 10 17l9-10',
  share: 'M7 11V8a5 5 0 0 1 10 0v3M5 11h14v10H5z',
  delete: 'M5 7h14M10 7V4h4v3M7 7l1 13h8l1-13',
  copyright: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18ZM14.5 10a3 3 0 1 0 0 4',
  warn: 'M12 8v5m0 3.5v.01M10.3 3.9 2.6 17.2A2 2 0 0 0 4.3 20h15.4a2 2 0 0 0 1.7-2.8L13.7 3.9a2 2 0 0 0-3.4 0Z',
}
</script>

<template>
  <AccountSheet
    title="隱私權政策"
    :icon="shield"
    :back-to="user ? '/account' : '/login'"
    :back-label="user ? '返回帳號' : '回到登入頁'"
  >
    <template #subtitle>
      <p class="text-sm text-muted">最後更新：2026 年 12 月 24 日</p>
    </template>

    <p class="text-[15px]">Daily 是私人網站，只有管理者允許的 Google 帳號能登入。</p>

    <!-- The four things a user most needs to know, before any detail. -->
    <div class="mt-4 rounded-lg bg-accent-soft p-4">
      <p class="font-semibold text-accent">重點</p>
      <ul class="mt-2 space-y-1.5 text-[15px]">
        <li class="ok"><strong>不會</strong>取得你的 Google 密碼，也<strong>不會</strong>讀取 Gmail、雲端硬碟等資料。</li>
        <li class="ok">資料<strong>不出售、不做廣告、不給其他人</strong>。</li>
        <li class="ok">追蹤<strong>只有你看得到</strong>；管理者只看得到你訂閱了哪幾種 email 和最後登入時間。</li>
        <li class="ok">評分會和其他人一起算成<strong>平均分數</strong>，別人看不到你個人給幾分；但<strong>評分人數很少時可能被推算出來</strong>。</li>
        <li class="ok">隨時可以<strong>自己刪除帳號</strong>，資料立即永久刪除。</li>
      </ul>
    </div>

    <section class="mt-6 border-t border-line pt-5">
      <h2 class="flex items-center gap-2 font-semibold"><Icon :d="ICONS.stored" :size="18" class="text-accent" />會存的資料</h2>
      <dl class="mt-3 space-y-2.5 text-[15px]">
        <div>
          <dt class="font-semibold">Google 帳號</dt>
          <dd class="text-muted">email、名稱、頭像網址（只要求 <code>openid</code>、<code>email</code>、<code>profile</code>）</dd>
        </div>
        <div>
          <dt class="font-semibold">登入狀態</dt>
          <dd class="text-muted">瀏覽器裡的 session cookie，<strong class="text-fg">90 天沒使用就失效</strong></dd>
        </div>
        <div>
          <dt class="font-semibold">你的操作</dt>
          <dd class="text-muted">追蹤的動畫和 ACG 項目、評分、email 訂閱設定</dd>
        </div>
        <div>
          <dt class="font-semibold">回報問題</dt>
          <dd class="text-muted">
            內容會<strong class="text-fg">連同你的 email、所在頁面和瀏覽器版本</strong>寄給管理者；資料庫只記送出時間，用來限制次數
          </dd>
        </div>
        <div>
          <dt class="font-semibold">安全紀錄</dt>
          <dd class="text-muted">登入失敗或異常請求時，記下<strong class="text-fg">嘗試的 email 和來源 IP</strong>，用來通知管理者</dd>
        </div>
      </dl>
    </section>

    <section class="mt-6 border-t border-line pt-5">
      <h2 class="flex items-center gap-2 font-semibold"><Icon :d="ICONS.use" :size="18" class="text-accent" />用途</h2>
      <ul class="mt-2 space-y-1.5 text-[15px]">
        <li class="dot">確認你在允許名單上</li>
        <li class="dot">保存追蹤和評分，換裝置也看得到</li>
        <li class="dot">把所有使用者的評分算成平均，顯示在作品資訊卡</li>
        <li class="dot">你<strong>有訂閱</strong>才寄每日新聞、追番提醒和 ACG 提醒</li>
      </ul>
    </section>

    <section class="mt-6 border-t border-line pt-5">
      <h2 class="flex items-center gap-2 font-semibold"><Icon :d="ICONS.share" :size="18" class="text-accent" />存放與傳送</h2>
      <p class="mt-2 text-[15px]">
        網站在 <strong>Vercel</strong>，資料庫在 <strong>Neon</strong>，通知信由 <strong>Gmail</strong> 寄出。這些服務只負責存放和傳送。
      </p>
      <p class="mt-2 text-[15px]">
        新聞、動畫和 ACG 的圖片會直接從原網站載入，那些網站會看到你的 <strong>IP 位址</strong>，但不會知道你在本站的帳號或瀏覽的頁面。
      </p>
    </section>

    <section class="mt-6 border-t border-line pt-5">
      <h2 class="flex items-center gap-2 font-semibold"><Icon :d="ICONS.delete" :size="18" class="text-accent" />取消與刪除</h2>
      <ul class="mt-2 space-y-1.5 text-[15px]">
        <li class="dot"><strong>取消訂閱</strong>：新聞、動畫、ACG 頁上方，或帳號頁的「訂閱一覽」。</li>
        <li class="dot">
          <strong>刪除帳號</strong>：點右上角頭像 →「刪除帳號」→ 輸入「刪除」。帳號、追蹤、評分、訂閱和登入紀錄<strong>立即永久刪除</strong>，並移出允許名單。
        </li>
        <li class="dot">
          <strong>移除授權</strong>：到 Google 帳戶的「第三方應用程式和服務」移除 Daily。
        </li>
      </ul>
      <p class="mt-3 flex gap-2 rounded-md bg-today-soft px-3.5 py-2.5 text-[15px]">
        <Icon :d="ICONS.warn" :size="18" class="mt-0.5 shrink-0 text-today" />
        <span>已寄出的<strong>回報信不會跟著刪除</strong>，需要的話請管理者刪除。</span>
      </p>
    </section>

    <section class="mt-6 border-t border-line pt-5">
      <h2 class="flex items-center gap-2 font-semibold"><Icon :d="ICONS.copyright" :size="18" class="text-accent" />內容來源與著作權</h2>
      <ul class="mt-2 space-y-1.5 text-[15px]">
        <li class="dot">新聞、動畫簡介和 ACG 資訊是依公開來源整理的，每則都附原始連結；內容<strong>僅供參考，以原始來源為準</strong>。</li>
        <li class="dot">圖片直接從原網站載入，本站<strong>不儲存</strong>；文章、圖片的著作權屬於原權利人。</li>
        <li class="dot">本站是私人、非營利網站，和各作品官方、新聞媒體沒有關係。</li>
        <li class="dot">
          權利人如果認為本站有不當使用，請填寫<RouterLink to="/copyright" class="font-medium text-accent underline underline-offset-4">著作權與內容移除申請</RouterLink>，我們確認後會盡快移除或修正。
        </li>
        <li class="dot">申請表單會收到<strong>你填的姓名、email、內容和來源 IP</strong>，只用來處理這次申請，處理完<strong>一年後刪除</strong>。</li>
      </ul>
    </section>
  </AccountSheet>
</template>

<style scoped>
.dot,
.ok {
  position: relative;
  padding-left: 1.5rem;
}
.dot::before {
  content: '';
  position: absolute;
  top: 0.7em;
  left: 0.375rem;
  width: 0.375rem;
  height: 0.375rem;
  border-radius: 9999px;
  background: color-mix(in srgb, var(--accent) 50%, transparent);
}
.ok::before {
  content: '✓';
  position: absolute;
  left: 0.125rem;
  color: var(--accent);
  font-weight: 700;
}
</style>
