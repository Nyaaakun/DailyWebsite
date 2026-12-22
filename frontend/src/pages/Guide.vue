<template>
  <div class="max-w-[40rem] leading-relaxed">
    <RouterLink to="/account" class="mb-4 inline-block text-sm text-muted hover:text-accent">← 返回帳號</RouterLink>
    <h1 class="font-serif text-2xl font-semibold">使用說明</h1>

    <h2 class="mt-6 font-semibold">首頁</h2>
    <p class="mt-1 text-[15px]">
      上方的跑馬燈會輪流顯示今天的新聞、你追蹤的動畫更新和本週的 ACG 項目，按一下可以進到對應的頁面。
    </p>

    <h2 class="mt-5 font-semibold">新聞</h2>
    <ul class="mt-1 list-disc space-y-1 pl-5 text-[15px]">
      <li>每天整理國際和科技新聞各 5 篇，每篇有完整內容、觀點分析和資料來源。</li>
      <li>文章頁的「朗讀」會把文章唸出來。下方的播放器可以暫停、調整速度，打開「連續播放」會接著唸下一篇。</li>
    </ul>

    <h2 class="mt-5 font-semibold">動畫</h2>
    <ul class="mt-1 list-disc space-y-1 pl-5 text-[15px]">
      <li>週期表依星期列出動畫，反灰的作品沒有出現在那一天最近一次的更新裡。</li>
      <li>點作品可以看簡介、台灣觀看平台，也可以「追蹤」和評 1～5 星。追蹤的作品有藍色左框，也會列在「追蹤清單」。</li>
      <li>用「搜尋動畫」可以找到作品直接追蹤。</li>
    </ul>

    <h2 class="mt-5 font-semibold">ACG</h2>
    <ul class="mt-1 list-disc space-y-1 pl-5 text-[15px]">
      <li>列出近期的動畫電影、遊戲、書、活動、演唱會和周邊，可以用分類、地區篩選。</li>
      <li>有售票日期的項目，在開賣那天也會出現一次，標「開賣」。</li>
      <li>跟你追蹤的動畫有關的項目，會標「你追蹤的動畫」。</li>
      <li>按鈴鐺「追蹤」的項目，在開賣、開始（或多天活動最後一天）的前一天會寄提醒信。</li>
    </ul>

    <h2 class="mt-5 font-semibold">Email 通知</h2>
    <p class="mt-1 text-[15px]">
      新聞、動畫、ACG 頁上方各有「訂閱 email」按鈕，各自獨立。新聞是每天的摘要，動畫是你追蹤的作品更新，ACG 是你追蹤的項目提醒。再按一次「已訂閱」就會取消。
    </p>

    <h2 class="mt-5 font-semibold">其他</h2>
    <ul class="mt-1 list-disc space-y-1 pl-5 text-[15px]">
      <li>右上角可以切換亮色和暗色。</li>
      <li>手機瀏覽器選「加到主畫面」，就能像 App 一樣打開。</li>
      <li>登入會一直保持，常用會自動延長。追蹤、評分和訂閱只有你自己看得到。</li>
      <li>點右上角的頭像可以回報問題或刪除帳號。</li>
    </ul>
  </div>
</template>
