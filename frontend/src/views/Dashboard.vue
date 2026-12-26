<script setup>
import { onMounted, ref } from 'vue'
import { getStats, getExtractionLogs } from '../api/chemistry.js'
import UiIcon from '../components/UiIcon.vue'
import { useRouter } from 'vue-router'
const router = useRouter()
const start = ref('')
const target = ref('')
function search() {
  if (target.value) router.push({path:'/route-planning',query:{target:target.value,start:start.value || undefined}})
}

const stats = ref(null)
const logs = ref(null)
const statsError = ref(false)
const logsError = ref(false)
const statusLabels = { success:'已完成', failed:'失败', partial:'部分完成', pending:'等待处理' }
const metrics = [['反应记录', 'reactions'], ['反应图式', 'schemes'], ['来源文献', 'literatures']]
const tools = [
  { icon:'filter', name:'实验室自动拼接', path:'/route-planning?mode=lab', detail:'按实验室档案筛选两篇论文中可以衔接的片段' },
  { icon:'layers', name:'跨论文拼接', path:'/route-planning?mode=splice', detail:'选择两篇论文，按共同中间体衔接前后两段' },
  { icon:'route', name:'多步合成', path:'/route-planning?mode=multi', detail:'按中间产物串联反应，逐段核对条件和出处' },
  { icon:'graph', name:'知识图谱', path:'/knowledge-graph', detail:'沿化合物节点追踪反应关系' },
  { icon:'book', name:'文献检索', path:'/literature', detail:'在本地记录或学术索引中查找来源' },
  { icon:'flask', name:'实验助手', path:'/experiment', detail:'依据反应数据整理实验方案草案' },
]
onMounted(() => {
  getStats().then(data => { stats.value = data }).catch(() => { statsError.value = true })
  getExtractionLogs({ limit:5 }).then(data => { logs.value = data.items || [] }).catch(() => { logsError.value = true })
})
</script>
<template>
  <MainLayout>
    <header class="page-intro">
      <h1>研究工作台</h1>
      <RouterLink class="action primary" to="/route-planning"><UiIcon name="route" />规划新路线</RouterLink>
    </header>
    <section class="case">
      <div>
        <p class="case-label"><UiIcon name="database" :size="17" /> 文献反应库</p>
        <h2>合成路线检索</h2>
        <p class="case-copy">从目标产物出发，比较记录中的反应条件与收率。</p>
        <RouterLink class="primary-link" to="/route-planning?import=pdf">导入 PDF</RouterLink>
        <RouterLink class="plain-link" to="/route-planning?mode=multi">多步合成 <UiIcon name="arrow" :size="17" /></RouterLink>
      </div>
      <form class="search-card" @submit.prevent="search">
        <label>起始原料 <small>选填</small><input v-model.trim="start" placeholder="输入原料名称" /></label>
        <label>目标产物<input required v-model.trim="target" placeholder="输入名称、结构或 CAS 号" /></label>
        <button class="action primary" :disabled="!target">检索路线 <UiIcon name="arrow" :size="17" /></button>
      </form>
    </section>
    <div class="bench">
      <section class="records"><h2><UiIcon name="database" /> 反应数据库</h2>
        <dl class="metrics"><div v-for="[label,key] in metrics" :key="key"><dt>{{ label }}</dt><dd>{{ stats?.[key]?.toLocaleString() ?? '—' }}</dd></div></dl>
        <p v-if="statsError" class="muted">暂时无法读取数据库统计。</p>
        <h3>最近提取批次</h3>
        <p v-if="logsError" class="muted">暂时无法读取提取记录。</p>
        <p v-else-if="!logs" class="muted">正在读取提取记录…</p>
        <p v-else-if="!logs.length" class="muted">暂无提取记录。可在路线规划页导入第一份 PDF。</p>
        <ul v-else><li v-for="t in logs" :key="t.id ?? t.batch_number"><strong>批次 {{ t.batch_number }}</strong><span><b :class="t.status">{{ statusLabels[t.status] || t.status }}</b>{{ t.reactions_found }} 条反应</span><time>{{ t.created_at?.slice(0,10) }}</time></li></ul>
      </section>
      <section class="tools">
        <h2>研究工具</h2>
        <RouterLink v-for="tool in tools" :key="tool.path" :to="tool.path">
          <span class="mark"><UiIcon :name="tool.icon" :size="21" /></span>
          <span><strong>{{ tool.name }}</strong><small>{{ tool.detail }}</small></span>
          <UiIcon name="arrow" :size="17" />
        </RouterLink>
      </section>
    </div>
  </MainLayout>
</template>
<style scoped>
.search-card { display:grid; gap:14px; padding:22px; color:var(--text); border-radius:14px; background:#fff; box-shadow:0 5px 25px #04163733 }
.search-card label {font-size:14px;font-weight:600}
.search-card small {color:var(--text-light);font-weight:400}
.search-card input {display:block;width:100%;padding:10px 12px;font:inherit;font-weight:400;color:inherit;border:1px solid var(--border);border-radius:8px;margin-top:5px}
.search-card button {justify-content:center}
.page-intro { display:flex; align-items:center; justify-content:space-between; gap:10px }
.case { display:grid; grid-template-columns:1fr 1fr; align-items:center; gap:3%; padding:clamp(26px,3.2vw,49px); background:#152e6d radial-gradient(#304e92 .8px, transparent 1px) 0 0 /21px 21px; color:white; border-radius:16px }
.case-label { color:#c7dafe; font-size:14px; font-weight:550; margin-bottom:10px }
.case h2 { font-size:clamp(27px,2.85vw,43px); line-height:1.3; letter-spacing:-.045em; font-weight:650 }
.case-copy { color:#e2ecff; margin:11px 0 25px; line-height:1.8 }
.primary-link { color:#193ea7; background:#fff; padding:10px 17px }
.primary-link:hover { background:#dde7ff }
.plain-link { display:inline-flex; align-items:center; gap:5px; color:#e8efff; margin-left:19px; min-height:40px; font-weight:550 }
.plain-link:hover { color:white; text-decoration:underline }
.case-scheme { padding-left:4%; border-left:1px solid #4664a0 }
.bench { margin-top:24px; display:grid; grid-template-columns:minmax(0,1.27fr) minmax(0,1fr); gap:22px; align-items:start }
.bench section { background:#fff; border:1px solid var(--border); border-radius:14px; padding:23px 25px; box-shadow:var(--shadow) }
.bench h2 { font-size:18px; margin-bottom:15px; font-weight:650 }
.bench h2 svg { color:var(--primary); vertical-align:-3px }
.metrics { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); padding:19px 0; background:var(--bg); border-radius:9px }
.metrics div { padding:0 16px; border-left:1px solid var(--border) }
.metrics div:first-child { border:0 }
dt,small,.muted,li span,time { color:var(--text-light); font-size:13px }
dd { font-size:29px; font-weight:650; line-height:1.2; margin-top:5px }
h3 { margin:24px 0 8px; font-size:15px }
ul { list-style:none }
li { display:flex; gap:18px; align-items:baseline; flex-wrap:wrap; padding:13px 0; font-size:14px }
li + li,.tools a + a { border-top:1px solid #e8edf6 }
li b { font-size:12px; font-weight:500; padding:3px 7px; background:#f2f5fd; border-radius:5px; margin-right:10px }
b.success { color:var(--success); background:#e2f6ed }
b.failed { color:var(--danger); background:#fff0f0 }
time { margin-left:auto; font-size:12px }
.tools a { display:grid; grid-template-columns:auto 1fr auto; gap:13px; align-items:center; padding:14px 3px; color:var(--text) }
.tools strong,.tools small { display:block }
.tools strong { font-size:15px; font-weight:600 }
.tools small { margin-top:3px }
.mark { background:var(--primary-pale); color:var(--primary); display:grid; place-items:center; width:39px; height:39px; border-radius:10px }
.tools a:nth-of-type(2) .mark { color:#047c77; background:#e0f6f2 }
.tools a:nth-of-type(3) .mark { color:#7148b4; background:#f1eaff }
.tools a:nth-of-type(4) .mark { color:#955207; background:#fff1d9 }
.tools a>svg { color:#7b8bab }
.tools a:hover,.tools a:hover>svg { color:var(--primary) }
@media(max-width:960px){ .bench section { padding:18px } .bench { gap:15px } .case { padding:26px } .metrics div { padding:0 11px } }
@media(max-width:780px){
  .case,.bench { grid-template-columns:1fr }
  .case { gap:20px; padding:23px }
  .case-copy { margin:8px 0 15px }
  .case-scheme { padding:14px 0 0; border-left:0; border-top:1px solid #4964a7; max-width:440px }
  .bench { margin-top:15px }
  .plain-link { margin-left:12px; font-size:13px }
  .primary-link { padding:9px 12px; font-size:13px }
  li { gap:8px }
  time { margin:0 }
}
</style>
