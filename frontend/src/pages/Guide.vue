<script setup lang="ts">
import AccountSheet from '../components/AccountSheet.vue'
import Icon from '../components/Icon.vue'
import { accountIcons, featureByKey, homeIcon } from '../features'

const SECTIONS = [
  {
    title: '首頁',
    icon: homeIcon,
    items: ['列出最新一天的國際和科技新聞、你追蹤的動畫更新和本週的 ACG 項目。點新聞標題可以直接讀那一篇，點動畫的宣傳圖會直接打開那部作品的資訊卡，點 ACG 項目或圖片會開官網（沒有官網就開來源網站），點卡片下方的連結到對應的頁面。'],
  },
  {
    title: '新聞',
    icon: featureByKey('news')?.icon ?? '',
    items: [
      '每天整理國際和科技新聞各 5 篇，每篇有內容整理、觀點分析和資料來源。新聞保留一年。',
      '上方的搜尋欄可以用關鍵字找一年內的新聞，會比對標題、摘要和內文。',
      '文章頁的「朗讀」會把文章唸出來。下方的播放器可以暫停、調整速度，打開「連續播放」會接著唸下一篇。',
    ],
  },
  {
    title: '動畫',
    icon: featureByKey('anime')?.icon ?? '',
    items: [
      '週期表依星期列出動畫，顏色變淡的作品沒有出現在那一天最近一次的更新裡。',
      '點作品可以看簡介、台灣觀看平台，也可以「追蹤」和評 1～5 星，還能看到所有使用者的平均評分。追蹤的作品是淺藍底、左邊有藍色邊條，也會列在「追蹤清單」。',
      '用「搜尋動畫」可以找到作品直接追蹤。',
      '打開動畫頁會先看到「當季動畫」，列出這一季開播或 30 天內有更新的作品，最近更新的排在前面。',
      '「全部作品」依開播季度列出曾經匯入的所有作品（包含週期表已經隱藏的），同一季最近更新的排在前面。',
    ],
  },
  {
    title: 'ACG',
    icon: featureByKey('acg')?.icon ?? '',
    items: [
      '列出近期的動畫電影、遊戲、書、活動、演唱會和周邊，可以用分類、地區篩選。',
      '平常只列出還沒結束的項目。搜尋欄可以找名稱、地點、相關作品等，旁邊的日期欄可以找某段時間內的項目；搜尋時也會找到一年內已結束的項目。',
      '有售票日期的項目，在開賣那天也會出現一次，標「開賣」。',
      '跟你追蹤的動畫有關的項目，會標「你追蹤的動畫」。',
      '按鈴鐺「追蹤」的項目，在開賣、開始（或多天活動最後一天）的前一天會寄提醒信。',
    ],
  },
  {
    title: 'Email 通知',
    icon: accountIcons.subscriptions,
    items: [
      '新聞、動畫、ACG 頁上方各有「訂閱 email」按鈕，各自獨立；帳號頁的「訂閱一覽」可以一次看全部。',
      '新聞是每天的摘要，動畫是你追蹤的作品更新（都沒更新那天不寄），ACG 是你追蹤的項目提醒。再按一次「已訂閱」就會取消。',
    ],
  },
  {
    title: '其他',
    icon: 'M12 8v.01M11 12h1v5h1M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18Z',
    items: [
      '右上角可以切換亮色和暗色。',
      '手機瀏覽器選「加到主畫面」，就能像 App 一樣打開。',
      '登入會一直保持，常用會自動延長。追蹤只有你自己看得到；評分會和其他人一起算成平均顯示，看不到個人給幾分（評分人數很少時可能被推算出來）。',
      '點右上角的頭像可以回報問題或刪除帳號。',
    ],
  },
]
</script>

<template>
  <AccountSheet title="使用說明" :icon="accountIcons.guide">
    <section v-for="s in SECTIONS" :key="s.title" class="border-b border-line pb-5 not-first:pt-5 last:border-b-0 last:pb-0">
      <h2 class="flex items-center gap-2 font-semibold">
        <Icon :d="s.icon" :size="18" class="text-accent" />{{ s.title }}
      </h2>
      <ul class="mt-2 space-y-1.5 text-[15px]">
        <li v-for="(t, i) in s.items" :key="i" class="relative pl-6 before:absolute before:top-[0.7em] before:left-1.5 before:size-1.5 before:rounded-full before:bg-accent/50">
          {{ t }}
        </li>
      </ul>
    </section>
  </AccountSheet>
</template>
