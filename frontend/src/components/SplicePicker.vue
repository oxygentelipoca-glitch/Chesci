<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, shallowRef, watch } from 'vue'
import { listSpliceSources } from '../api/chemistry.js'
import UiIcon from './UiIcon.vue'

const props = defineProps({
  dataset: { type: String, required: true }, busy: Boolean,
  retained: { type: Array, default: () => [] },
})
const adopted = computed(() => new Map(props.retained.map((r, i) => [r.id, i + 1])))
const emit = defineEmits(['submit', 'import', 'demo', 'ready'])
const form = defineModel()
const sources = shallowRef([])
const pending = ref(true)
const failure = ref('')
const truncated = ref(false)
const a = ref('')
const b = ref('')
const start = ref('')
const target = ref('')
const joint = ref('')
const hops = ref(5)
let cancelled = false
onBeforeUnmount(() => { cancelled = true })

const left = computed(() => sources.value.find(p => p.id === a.value))
const right = computed(() => sources.value.find(p => p.id === b.value))
const papers = computed(() => [left.value, right.value])
const shared = computed(() => {
  const inputs = new Set(right.value?.inputs)
  return (left.value?.outputs || []).filter(n => inputs.has(n))
})
const joints = computed(() => shared.value.filter(n => n !== start.value && n !== target.value))

// Put endpoint names first, but allow taking a shorter prefix or suffix as well.
function endpoints(paper, key, other) {
  if (!paper) return []
  const inner = new Set(paper.records.flatMap(r => r[other]))
  return [...new Set(paper.records.flatMap(r => r[key]))].sort((x, y) => Number(inner.has(x)) - Number(inner.has(y)))
}
const starts = computed(() => endpoints(left.value, 'reactants', 'products').filter(n => n.length <= 200))
const targets = computed(() => endpoints(right.value, 'products', 'reactants').filter(n => n.length <= 500))
function choose(id, side) {
  if (side === 0) {
    a.value = id
    start.value = starts.value[0] || ''
  } else {
    b.value = id
    target.value = targets.value[0] || ''
  }
  joint.value = ''
}
function swap() {
  const previous = a.value
  choose(b.value, 0)
  choose(previous, 1)
}
function caption(paper) {
  const identity = paper.doi || (paper.id.startsWith('pdf:') ? paper.id.slice(4, 12) : '')
  return [paper.title, paper.file && !paper.title.includes(paper.file) && paper.file, identity].filter(Boolean).join(' · ')
}
watch(joints, list => {
  if (!list.includes(joint.value)) joint.value = ''
})
const request = computed(() => {
  if (!left.value || !right.value || !joints.value.length || !target.value || target.value === start.value) return null
  return {
    query: target.value, starting_material: start.value || undefined, max_hops: hops.value,
    splice: { source_a: a.value, source_b: b.value, intermediate: joint.value || undefined },
  }
})
watch(request, value => { form.value = value }, { immediate: true })

async function load() {
  pending.value = true
  failure.value = ''
  try {
    const result = await listSpliceSources(props.dataset)
    if (cancelled) return
    sources.value = result.sources
    truncated.value = result.truncated
    if (sources.value.length >= 2) {
      const first = sources.value[0]
      const outputs = new Set(first.outputs)
      const other = sources.value.find(p => p !== first && p.inputs.some(n => outputs.has(n)))
      choose(first.id, 0)
      choose((other || sources.value[1]).id, 1)
      await nextTick()
      if (!cancelled && props.dataset === 'example') emit('ready')
    }
  } catch (e) {
    failure.value = e.response?.data?.message || '论文来源加载失败，请重试。'
  } finally {
    pending.value = false
  }
}
onMounted(load)
</script>

<template>
  <div class="splice-picker">
    <p v-if="pending" role="status">正在整理可用的论文和反应记录…</p>
    <p v-else-if="failure" role="alert">{{ failure }} <button class="action" @click="load">重试</button></p>
    <div v-else-if="sources.length < 2" class="waiting">
      <div>
        <h2>用两篇论文拼出一条候选路线</h2>
        <p>当前有 {{ sources.length }} 个可用来源。导入并校对两篇论文，系统会找出前篇产物与后篇原料中同名的物质。</p>
        <div class="controls"><button class="action primary" @click="emit('import')">导入论文 PDF</button>
          <button class="action" @click="emit('demo')">试用拼接示例</button></div>
      </div>
      <div class="sketch"><span>论文 A · 前段</span><UiIcon name="arrow" /><b>共同中间体</b><UiIcon name="arrow" /><span>论文 B · 后段</span></div>
    </div>
    <template v-else>
      <div class="papers">
        <section v-for="(paper, i) in papers" :key="i" :class="{ suffix: i }">
          <label>
            <span class="paper-title"><b>{{ i ? 'B' : 'A' }}</b>{{ i ? '后段来源' : '前段来源' }}</span>
            <select :aria-label="i ? '论文 B' : '论文 A'" :value="paper.id" :disabled="busy" @change="choose($event.target.value, i)">
              <option v-for="p in sources" :key="p.id" :value="p.id" :disabled="p.id === papers[1-i].id">{{ caption(p) }}</option>
            </select>
          </label>
          <details :key="paper.id">
            <summary>查看原文反应 · {{ paper.records.length }} 条<template v-if="adopted.size">，已选 {{ paper.records.filter(r => adopted.has(r.id)).length }} 条</template></summary>
            <p v-for="r in paper.records" :key="r.id">
              <strong v-if="adopted.size" :class="{ kept: adopted.has(r.id) }">{{ adopted.has(r.id) ? '第 ' + adopted.get(r.id) + ' 段' : '未采用' }}</strong>
              <small>#{{ r.id }} <template v-if="r.source_page">· 第 {{ r.source_page }} 页</template></small>
              {{ r.reactants.join(' + ') }} → {{ r.products.join(' + ') }}
            </p>
          </details>
        </section>
        <button class="swap action" type="button" aria-label="交换论文 A 和 B" title="交换前后来源" :disabled="busy" @click="swap"><UiIcon name="swap" /></button>
      </div>
      <div class="inputs">
        <label>起始原料<select aria-label="起始原料" v-model="start" :disabled="busy">
          <option value="">不限起点</option><option v-for="n in starts" :key="n">{{ n }}</option>
        </select></label>
        <label>衔接点<select aria-label="衔接点" v-model="joint" :disabled="busy || !joints.length">
          <option value="">{{ joints.length ? '自动比较（' + joints.length + ' 个衔接点）' : '暂无可用衔接点' }}</option>
          <option v-for="n in joints" :key="n">{{ n }}</option>
        </select></label>
        <label>目标产物<select aria-label="目标产物" v-model="target" :disabled="busy">
          <option v-for="n in targets" :key="n">{{ n }}</option>
        </select></label>
        <label>总段数上限<select aria-label="总段数上限" v-model.number="hops" :disabled="busy"><option v-for="n in [2,3,4,5]" :key="n" :value="n">{{ n }} 段</option></select></label>
        <button class="action primary" :disabled="busy || !request" @click="emit('submit')"><UiIcon name="route" />拼接路线</button>
      </div>
      <p v-if="!shared.length" class="hint" role="status">没有找到 A 产物与 B 原料之间的同名物质。可交换前后来源，或检查原文的命名和局部编号。</p>
      <p v-else-if="!request" class="hint" role="status">请重新选择起点和目标，衔接点必须在两者之间。</p>
      <p v-else class="guide">保留 A 到衔接点为止的反应，再接上 B 从衔接点出发的反应。仅匹配完整名称，不将论文内编号视为同一物质。</p>
      <p v-if="dataset !== 'example' && (!left.doi || !right.doi)" class="hint">有来源缺少 DOI，按导入文件区分。请确认两份记录不是同一篇论文。</p>
    </template>
    <p v-if="truncated" class="hint">已达到读取上限，列表可能不完整。</p>
  </div>
</template>

<style scoped>
.splice-picker { font-size:13px; color:var(--text-light); overflow-wrap:anywhere }
.papers,.inputs,.waiting { display:grid; align-items:start; grid-template-columns:repeat(2,minmax(0,1fr)); gap:56px; position:relative }
.papers section,.sketch { --accent:#314fbe; background:#f4f7ff; padding:13px 16px; border-radius:10px; min-width:0 }
.papers .suffix { --accent:#077760; background:#f0f9f6 }
label { font-weight:600; color:#3e506c; display:flex; flex-direction:column; min-width:0; gap:6px }
.paper-title,.controls,.sketch { display:flex; gap:9px; align-items:center }
.paper-title,summary { color:var(--accent) }
.paper-title b { color:white; background:var(--accent); width:21px; border-radius:6px; text-align:center }
select { padding:6px 10px; font-size:14px; min-width:0; width:100%; border:1px solid #cfdaeb; background:white; border-radius:7px; height:40px; text-overflow:ellipsis; cursor:pointer; color:var(--text); font-weight:500 }
details { margin-top:8px; font-size:12px; max-height:185px; overflow:auto }
summary { cursor:pointer; width:fit-content }
details p { margin-top:7px }
details strong { display:inline-block; font-size:11px; font-weight:550; min-width:42px; color:#5b6c85; text-align:center; margin-right:6px }
details .kept { background:var(--accent); border-radius:5px; color:white }
small { font-size:12px; margin-right:6px }
.swap { position:absolute; left:50%; top:43px; transform:translateX(-50%); border-radius:50%; padding:8px; min-height:36px }
.inputs { margin:16px 0 11px; gap:13px; grid-template-columns:repeat(3,minmax(0,1fr)) 106px auto; align-items:end }
.guide,.hint { font-size:12px }
.hint { color:var(--warning); margin-top:6px }
.waiting { align-items:center; gap:20px; padding-block:11px }
h2 { font-weight:650; color:var(--text); margin-bottom:8px }
.controls { flex-wrap:wrap; margin-top:15px }
.sketch { justify-content:center; min-height:144px; text-align:center; font-weight:600; color:var(--primary); background-image:radial-gradient(#d6e2ff .75px,transparent 1px); background-size:14px 14px }
.sketch b { background:white; padding:9px; border:1px solid var(--border); color:var(--text); border-radius:8px }
.sketch span:last-child { color:#077760 }
@media(max-width:1050px){
  .inputs { grid-template-columns:repeat(3,minmax(0,1fr)) }
  .inputs button { grid-column:span 2 }
  .waiting { grid-template-columns:1fr }
}
@media(max-width:680px){
  .papers,.inputs { grid-template-columns:1fr 1fr; gap:12px }
  .papers section,.inputs label:not(:last-of-type) { grid-column:1/-1 }
  .inputs button { grid-column:2; padding-inline:5px }
  .papers section { padding:10px 12px }
  .swap { position:static; transform:rotate(90deg); grid-row:2; grid-column:1/-1; justify-self:center; margin-block:-14px; z-index:1 }
  .sketch { font-size:12px; gap:4px; padding:6px; min-height:110px }
}
</style>
