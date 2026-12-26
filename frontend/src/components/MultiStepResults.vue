<script setup>
import { computed, onBeforeUnmount, ref } from 'vue'
import { getLaboratory } from '../api/chemistry.js'
import { getStoredUser } from '../api/auth.js'
import ConstraintEvidence from './ConstraintEvidence.vue'
import PaperLinks from './PaperLinks.vue'
import UiIcon from './UiIcon.vue'
import ReactionMap from './ReactionMap.vue'
import { paperLinks, pdfEvidenceLines, sourceLocation } from '../utils/routeEvidence.js'
import { conditions, labels, pathFilters, pathMarkdown, showYield, warning } from '../utils/pathReport.js'

const props = defineProps({
  result: { type: Object, required: true },
  outdated: Boolean,
})
defineEmits(['direct', 'example', 'library', 'select'])
const selected = ref(0)
const path = computed(() => props.result.routes[selected.value])
const sources = computed(() => path.value?.splice || props.result.splice)
const screen = computed(() => props.result.screening)
const example = computed(() => props.result.dataset === 'example')
const selection = computed(() => props.result.routes.map(item => {
  if (item.yield_status && item.yield_status === item.status && item.status !== 'met') {
    return item.status === 'conflict' ? '估算总收率下界未达标' : '无法确认总收率达标'
  }
  const step = item.segments.findIndex(s => s.status === item.status)
  if (item.status === 'unfiltered') return '未设置实验室条件'
  if (item.status === 'met') return step < 0 ? '估算总收率达标' : '各段均符合所设条件'
  if (step < 0) return '需核对路线条件'
  const check = item.segments[step].checks.find(c => c.status === item.status)
  const reason = check?.requirement.split(' ')[0] || '条件'
  return '第 ' + (step + 1) + ' 段' + reason + (item.status === 'conflict' ? '不符' : '待核对')
}))

const verifying = ref(false)
const exportError = ref('')
const staleProfile = ref(false)
const owner = getStoredUser()?.user_id
let disposed = false
onBeforeUnmount(() => { disposed = true })

async function exportPath() {
  const result = props.result
  const current = path.value
  if (!current || props.outdated || verifying.value || staleProfile.value) return
  exportError.value = ''
  // Another tab can change the inventory while these results remain open.
  if (result.profile) {
    verifying.value = true
    try {
      const saved = await getLaboratory()
      if (disposed || props.result !== result || props.outdated || path.value !== current) return
      if (!saved || !owner || owner !== getStoredUser()?.user_id ||
          saved.revision !== result.profile.revision || saved.name !== result.profile.name) {
        staleProfile.value = true
        exportError.value = '当前账号或实验室档案已更改。请刷新页面并重新匹配，再导出报告。'
        return
      }
    } catch {
      exportError.value = '未能核对实验室档案，报告尚未导出。请检查网络和登录状态后重试。'
      return
    } finally {
      verifying.value = false
    }
  }
  const blob = new Blob([pathMarkdown(result, current)], { type: 'text/markdown;charset=utf-8' })
  const link = document.createElement('a')
  link.href = URL.createObjectURL(blob)
  link.download = 'ChemFinder-' + (path.value.contains_example ? '模拟-' : '') + (path.value.junction ? '论文拼接-' : '多步路线-') + path.value.segments.map(s => s.id).join('-') + '.md'
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 1000)
}
</script>

<template>
  <section class="paths" aria-label="多步合成结果">
    <p v-if="outdated" class="notice" role="status">输入已修改。上次检索：{{ result.starting_material || '不限起点' }} → {{ result.query }}，{{ pathFilters(result.filters) }}。请重新查找后再导出。</p>
    <p v-if="result.truncated" class="notice">已达到检索上限，只展示部分结果。</p>
    <div v-if="screen" class="screen box">
      <div class="counts" role="status">
        <span v-if="result.profile">{{ result.profile.name }} · 版本 {{ result.profile.revision }}</span>
        <b>已核对 {{ screen.examined }} 条组合</b><span>{{ screen.sources }} 个可用来源</span>
        <span class="badge met">匹配 {{ result.total }}</span>
        <span class="badge conflict">冲突 {{ screen.conflict }}</span>
        <span class="badge unknown">证据不足 {{ screen.unknown }}</span>
      </div>
      <details v-if="screen.reasons.length" :open="!path">
        <summary>为什么排除其他组合？</summary>
        <p v-for="r in screen.reasons" :key="r.requirement + r.status">
          {{ r.count }} 条 · {{ labels[r.status] }} · {{ r.requirement }}<template v-if="r.example">（记录示例：{{ r.example }}）</template>
        </p>
        <small>每条组合仅统计一项主要原因。只核对已填条件，未核实设备性能、实际用量和全部操作要求。</small>
      </details>
    </div>
    <div v-if="!path && screen" class="box empty">
      <UiIcon name="route" :size="30" />
      <h3>{{ result.truncated ? '已检查的范围内没有匹配' : '没有符合已填条件的跨论文路线' }}</h3>
      <p v-if="screen.sources < 2">需要至少两篇不同的可用文献。请导入并校对论文，或试用拼接示例。</p>
      <p v-else-if="!screen.examined">未找到可衔接的两篇论文，请核对起点、目标名称和总段数上限。</p>
      <p v-else>没有组合通过全部要求。请核对上方排除原因，缺少记录的路线不会被自动采用。</p>
    </div>
    <div v-else-if="!path && result.splice" class="box empty">
      <UiIcon name="route" :size="30" />
      <h3>没有找到符合要求的拼接路线</h3>
      <p>虽然存在同名物质，但从所选起点到目标没有找到 {{ result.max_hops }} 段以内的连续路径。请尝试其他衔接点或增加段数上限。</p>
    </div>
    <div v-else-if="!path" class="box empty">
      <UiIcon name="route" :size="30" />
      <h3>未找到 2 至 {{ result.max_hops }} 段的连续路线</h3>
      <p v-if="result.direct_count">有 {{ result.direct_count }} 条直接反应记录，但不能串成多步反应。</p>
      <p v-if="result.precursors.length">已知上游原料：{{ result.precursors.join('、') }}。请核对名称、放宽段数或导入能连接这些原料的反应。</p>
      <p v-else>没有与这个产物名匹配的可用记录。请核对完整名称或导入相关 PDF。</p>
      <button v-if="!example && result.direct_count" class="action" @click="$emit('direct')">返回直接反应</button>
      <button v-if="!example" class="action" @click="$emit('example')">试用模拟数据</button>
      <button v-else class="action" @click="$emit('library')">使用当前反应库</button>
    </div>

    <div v-else class="path-grid">
      <aside>
        <h2>候选路线 <span>{{ result.routes.length < result.total ? result.routes.length + ' / ' : '' }}{{ result.total }}</span></h2>
        <div class="choices" role="group" aria-label="选择路线">
          <button v-for="(candidate, i) in result.routes" :key="i" class="choice"
            :aria-pressed="i === selected" @click="selected = i; $emit('select', i)">
            <span class="row">
              <b>路线 {{ i+1 }}</b>
              <span class="badge" :class="candidate.status">{{ labels[candidate.status] }}</span>
            </span>
            <b v-if="candidate.junction" class="cut-label">衔接点 · {{ candidate.junction.intermediate }}</b>
            <span v-if="candidate.splice" class="via">{{ candidate.splice.source_a.title }} → {{ candidate.splice.source_b.title }}</span>
            <span class="via">{{ candidate.compounds.join(' → ') }}</span>
            <span class="metric">
              <strong>{{ showYield(candidate.yield_range) }}</strong>
              <span>估算总收率</span>
            </span>
            <span class="reason">{{ selection[i] }}</span>
            <span v-if="!example && candidate.contains_example" class="flag">含内置模拟记录</span>
          </button>
        </div>
        <details class="sorting">
          <summary><UiIcon name="info" :size="15" /> 路线如何排序？</summary>
          <p>先比较冲突和证据不足的项数，再优先展示段数较少、估算收率下限较高的路线。</p>
        </details>
      </aside>

      <article :key="selected" class="box details" aria-live="polite">
        <header class="row detail-head">
          <div class="heading">
            <h2>路线 {{ selected+1 }}</h2>
            <span class="hops">{{ path.segments.length }} 段反应</span>
            <span v-if="example" class="sample">模拟数据</span>
          </div>
          <button class="action export" :disabled="outdated || verifying || staleProfile" :aria-busy="verifying" @click="exportPath"><UiIcon name="export" :size="16" />{{ verifying ? '核对档案中…' : '导出路线报告' }}</button>
        </header>
        <p v-if="exportError" class="notice" role="alert">{{ exportError }}</p>
        <p v-if="!example && path.contains_example" class="notice">此路径含内置模拟记录，只供演示，不是实验依据。</p>
        <div v-if="path.junction" class="joined">
          <section>
            <strong>A · 前 {{ path.junction.split_after }} 段</strong>
            <small>{{ sources.source_a.title }}</small>
            <b>{{ path.compounds.slice(0, path.junction.split_after).join(' → ') }}</b>
          </section>
          <div class="link"><UiIcon name="arrow" :size="17" /><span><small>衔接点</small>{{ path.junction.intermediate }}</span><UiIcon name="arrow" :size="17" /></div>
          <section>
            <strong>B · 后 {{ path.segments.length - path.junction.split_after }} 段</strong>
            <small>{{ sources.source_b.title }}</small>
            <b>{{ path.compounds.slice(path.junction.split_after + 1).join(' → ') }}</b>
          </section>
        </div>
        <div v-else class="map">
          <ReactionMap :compounds="path.compounds" :segments="path.segments" />
        </div>
        <div class="estimate">
          <span>估算总收率</span><strong>{{ showYield(path.yield_range) }}</strong>
          <span v-if="path.yield_status" class="badge" :class="path.yield_status">{{ labels[path.yield_status] }}</span>
          <span v-if="path.yield_range" class="calc">{{ path.segments.map(s => /[-–~±]/.test(s.yield_) ? '(' + s.yield_ + ')' : s.yield_).join(' × ') }}（非实测）</span>
          <span v-else class="calc">收率缺失、格式不明或记录包含多个产物</span>
        </div>
        <div class="records">
          <div class="record-title">
            <h3>分段核对</h3>
            <span>{{ pathFilters(result.filters) === '未设置' ? '未设置筛选条件' : pathFilters(result.filters) }}</span>
          </div>
          <details v-for="(s, i) in path.segments" :key="s.id" class="segment">
            <summary>
              <span class="num" :class="{ suffix: s.side === 'B' }">{{ i+1 }}</span>
              <span class="reaction"><b>{{ s.input }} → {{ s.output }}</b><small><template v-if="s.side">论文 {{ s.side }} · </template>反应 #{{ s.id }}<template v-if="s.source_page"> · 第 {{ s.source_page }} 页</template></small></span>
              <span class="fields"><b>{{ s.yield_ || '收率未知' }}</b><small>{{ conditions(s) }}</small></span>
              <span class="badge" :class="s.status">{{ labels[s.status] }}</span>
              <UiIcon name="down" :size="16" />
            </summary>
            <div class="evidence">
              <p v-if="s.other_inputs.length" class="flag">还需核对的原料：{{ s.other_inputs.join('、') }}</p>
              <p v-if="s.products.length > 1">原记录产物：{{ s.products.join('、') }}</p>
              <ConstraintEvidence v-if="s.checks.length" :checks="s.checks" />
              <p><UiIcon name="file" :size="15" /> {{ sourceLocation(s) }}</p>
              <PaperLinks :links="paperLinks(s)" />
              <p v-for="(line, j) in pdfEvidenceLines(s)" :key="j">{{ line }}</p>
            </div>
          </details>
        </div>
        <p v-if="path.junction" class="footnote"><UiIcon name="info" :size="16" />
          {{ example ? '本示例全部为模拟数据。' : '' }}<template v-if="screen">只核对已填限制，不代表设备和库存完备。</template>这是跨论文拼接候选，并非原文验证的完整路线。请核对衔接物的结构、立体构型、盐型、纯度与条件兼容性。
        </p>
        <p v-else class="footnote"><UiIcon name="info" :size="16" />{{ example ? '本案例的收率与条件均为模拟值，仅用于演示。展开各段可查看记录依据。' : warning }}</p>
      </article>
    </div>
  </section>
</template>

<style scoped>
.screen { padding:14px 19px; margin-bottom:16px; color:var(--text-light); font-size:13px }
.counts { display:flex; flex-wrap:wrap; align-items:center; gap:9px 14px }
.counts b { color:var(--text); font-size:15px }
.screen details { margin-top:7px }
.screen summary { color:var(--primary); width:fit-content }
.screen summary::before { content:'▸ '; }
.screen details[open] summary::before { content:'▾ '; }
.screen p { margin-top:5px }
.screen small { display:block; margin-top:5px; font-size:12px }
.paths { overflow-wrap:anywhere }
.path-grid { display:grid; grid-template-columns:clamp(235px,23vw,282px) minmax(0,1fr); gap:22px; align-items:start }
.box,.choice { border:1px solid var(--border); border-radius:14px; background:white; box-shadow:var(--shadow) }
.row,.heading,.record-title,.estimate,.metric { display:flex; align-items:center; gap:10px; flex-wrap:wrap }
.row,.record-title { justify-content:space-between }
h2,h3 { font-weight:650; color:var(--text); font-size:17px; line-height:1.4 }
aside h2 { display:flex; gap:10px; align-items:center; margin:2px 0 13px }
aside h2 span { color:#485b7b; background:#e5ebf5; font-size:13px; padding:2px 8px; border-radius:7px }
.choices { display:grid; gap:12px; max-height:75vh; overflow:auto; padding:0 2px 3px 0 }
.choice { display:grid; text-align:left; padding:15px 17px; gap:7px; color:var(--text); cursor:pointer; border-radius:11px }
.choice:hover { border-color:#92a6ed }
.choice[aria-pressed=true] { border-color:var(--primary); box-shadow:inset 0 0 0 .5px var(--primary); background:#f5f8ff }
.choice .row b { font-size:15px; font-weight:650 }
.choice[aria-pressed=true] .row b { color:var(--primary) }
.via,.metric,.reason,.sorting,.calc,.record-title span,.footnote,.hops { font-size:12px; color:var(--text-light) }
.via { line-height:1.6; font-size:13px }
.metric { gap:7px; align-items:baseline }
.metric strong,.estimate strong { font-size:20px; font-weight:650; letter-spacing:-.55px; color:var(--text) }
.reason { display:block; text-align:left }
.sorting { padding:11px 5px }
.sorting p { margin-top:6px }
.badge,.sample { font-size:12px; font-weight:600; line-height:1.6; padding:2px 9px; border-radius:6px; white-space:nowrap; justify-self:end; display:inline-flex; align-items:center; gap:6px }
.badge::before { content:""; width:6px; height:6px; background:currentColor; border-radius:50% }
.met { color:#087254; background:#def6ec }
.unknown { color:#925202; background:#fff1d6 }
.conflict { color:#b32e40; background:#ffe8ec }
.unfiltered { color:#526580; background:#edf1f7 }
.flag { color:var(--warning); font-size:12px }
.sample { background:#f1efff; color:#6745a9 }
.notice { color:#7d4804; background:#fff3da; font-size:13px; padding:10px 16px; border-radius:9px; margin-bottom:12px }
.empty { padding:30px; text-align:center }
.empty > svg { color:var(--primary); margin-bottom:12px }
.empty p { color:var(--text-light); margin:6px auto; max-width:42em }
.empty button { margin:12px 4px 0 }
.details { --inset:23px; min-width:0; overflow:hidden }
.detail-head { padding:17px var(--inset) }
.detail-head h2 { font-size:19px }
.export { min-height:35px; font-size:13px; padding:7px 12px }
.hops { font-size:13px; padding-left:10px; border-left:1px solid var(--border) }
.map { margin:0 var(--inset); padding:14px 2% 18px; border-radius:10px; background-color:#f6f9ff; background-image:radial-gradient(#d9e3f6 .85px,transparent 1px); background-size:16px 16px; color:#1c335a }
.cut-label { color:var(--primary); font-size:13px; font-weight:600 }
.joined { display:grid; grid-template-columns:minmax(0,1fr) minmax(110px,auto) minmax(0,1fr); align-items:stretch; margin:0 var(--inset); gap:9px }
.joined section { background:#f2f6ff; padding:13px; border-radius:10px; display:flex; flex-direction:column; gap:3px; color:#294dbd }
.joined section:last-child,.num.suffix { background:#eaf8f4; color:#08725a }
.joined small { display:block; font-size:12px; color:var(--text-light) }
.joined b { color:var(--text); font-size:14px; margin-top:5px; font-weight:600 }
.link { display:flex; align-items:center; justify-content:center; gap:6px; font-size:14px; font-weight:650; text-align:center; color:var(--primary); max-width:185px }
.link small { font-weight:500 }
@media(max-width:1150px) and (min-width:931px), (max-width:650px) {
  .joined { grid-template-columns:1fr }
  .link { margin:auto; max-width:100% }
  .link svg { transform:rotate(90deg) }
}
.estimate { margin:0 var(--inset); padding:14px 0; color:var(--text-light); font-size:13px; border-bottom:1px solid var(--border) }
.estimate strong { color:var(--primary); font-size:21px }
.calc { margin-left:auto }
.records { margin:0 var(--inset) }
.record-title { padding:18px 0 10px }
.record-title h3 { font-size:15px }
.segment + .segment { border-top:1px solid #edf0f6 }
summary { list-style:none; cursor:pointer }
summary::-webkit-details-marker { display:none }
.segment summary { display:grid; grid-template-columns:27px minmax(0,1.2fr) minmax(0,1fr) 91px 16px; gap:12px; align-items:center; font-size:14px; padding:13px 0 }
.segment summary:hover b,.segment[open] summary b { color:var(--primary) }
.segment[open] summary svg { transform:rotate(180deg) }
.num { display:grid; place-items:center; color:#304fc0; background:#edf2ff; font-size:13px; font-weight:650; width:27px; height:27px; border-radius:50% }
.segment b,.segment small { display:block }
.segment b { font-weight:600 }
.segment small { font-size:12px; color:var(--text-light); margin-top:2px }
.evidence { background:#f7f9fd; padding:10px 16px; border-radius:8px; color:#465878; font-size:13px; margin-bottom:13px; overflow-wrap:anywhere }
.evidence p { margin:6px 0 }
.footnote { display:flex; align-items:flex-start; gap:8px; margin-top:6px; padding:14px var(--inset); border-top:1px solid #edf0f6 }
.footnote svg { margin-top:2px }
@media(max-width:1180px){
  .path-grid { grid-template-columns:230px minmax(0,1fr); gap:15px }
  .details { --inset:17px }
  .segment summary { gap:8px; grid-template-columns:27px minmax(0,1fr) minmax(0,.8fr) auto 16px }
}
@media(max-width:930px){
  .path-grid { grid-template-columns:minmax(0,1fr); gap:12px }
  .choices { display:flex; overflow-x:auto; padding:2px; scroll-snap-type:x proximity }
  .choice { flex:0 0 max(220px,calc((100% - 24px)/3)); scroll-snap-align:start; padding:12px; gap:5px }
  .sorting { padding:6px 2px 0 }
  .metric strong { font-size:17px }
}
@media(max-width:580px){
  .details { --inset:14px }
  .heading,.row { gap:6px }
  .export { padding:6px 8px }
  .detail-head h2 { font-size:16px }
  .hops { display:none }
  .map { padding:12px 4px }
  .segment summary { grid-template-columns:24px minmax(0,1fr) auto 15px; gap:7px }
  .fields { grid-row:2; grid-column:2/-1; display:flex; gap:9px; flex-wrap:wrap; align-items:center }
  .segment small { margin:0 }
  .num { width:23px; height:23px }
  .calc { flex-basis:100% }
}
</style>
